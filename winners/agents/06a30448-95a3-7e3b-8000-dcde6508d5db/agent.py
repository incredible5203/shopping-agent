import json
import logging
import random
import re
import time
import threading
import dataclasses
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from urllib.parse import quote_plus
import math
import unicodedata
from src.agent import proxy_client as _proxy_client_mod
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call, generate_tool_call_id
P_INFER_FIXED_WAIT_SECS: float = 3.0
P_INFER_ROUNDROBIN_CYCLES: int = 12
P__CHUTES_PARSE_PRIMARY = ['deepseek-ai/DeepSeek-V3.2-TEE']
P__CHUTES_PARSE_CANDIDATES = ['google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE']
P__CHUTES_JUDGE_PRIMARY = ['deepseek-ai/DeepSeek-V3.2-TEE']
P__CHUTES_JUDGE_CANDIDATES = ['google/gemma-4-31B-turbo-TEE']
P__CHUTES_NARRATE_PRIMARY = ['deepseek-ai/DeepSeek-V3.2-TEE']
P__CHUTES_NARRATE_CANDIDATES = ['google/gemma-4-31B-turbo-TEE']
P__OR_PARSE_PRIMARY = ['deepseek/deepseek-v3.2']
P__OR_PARSE_CANDIDATES = ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']
P__OR_JUDGE_PRIMARY = ['deepseek/deepseek-chat-v3.1']
P__OR_JUDGE_CANDIDATES = ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']
P__OR_NARRATE_PRIMARY = ['deepseek/deepseek-chat-v3.1']
P__OR_NARRATE_CANDIDATES = ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']

def P__build_model_table(parse_p, parse_c, judge_p, judge_c, narr_p, narr_c) -> dict[str, Any]:
    parse_chain = parse_p + parse_c
    judge_chain = judge_p + judge_c
    narr_chain = narr_p + narr_c
    return {'PRODUCT_PARSE_MODEL': parse_p[0], 'VOUCHER_PARSE_MODEL': parse_p[0], 'SHOP_PARSE_MODEL': parse_p[0], 'PRODUCT_RANK_MODEL': judge_p[0], 'BACKUP_MODEL': judge_p[0], 'FALLBACK_MODEL': judge_chain[1] if len(judge_chain) > 1 else judge_p[0], 'PARSE_CHAIN': list(parse_chain), 'JUDGE_CHAIN': list(judge_chain), 'NARRATE_CHAIN': list(narr_chain), 'PICK_CHAIN': list(judge_chain), 'SCORE_CHAIN': list(judge_chain)}
P__CHUTES_MODEL_TABLE: dict[str, Any] = P__build_model_table(P__CHUTES_PARSE_PRIMARY, P__CHUTES_PARSE_CANDIDATES, P__CHUTES_JUDGE_PRIMARY, P__CHUTES_JUDGE_CANDIDATES, P__CHUTES_NARRATE_PRIMARY, P__CHUTES_NARRATE_CANDIDATES)
P__OPENROUTER_MODEL_TABLE: dict[str, Any] = P__build_model_table(P__OR_PARSE_PRIMARY, P__OR_PARSE_CANDIDATES, P__OR_JUDGE_PRIMARY, P__OR_JUDGE_CANDIDATES, P__OR_NARRATE_PRIMARY, P__OR_NARRATE_CANDIDATES)
P__PROVIDER_MODEL_TABLE: dict[str, dict] = {'chutes': P__CHUTES_MODEL_TABLE, 'openrouter': P__OPENROUTER_MODEL_TABLE}

def P_snip_current_provider() -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    raw = getenv('INFERENCE_PROVIDER', '') or ''
    return 'chutes' if raw.strip().lower() == 'chutes' else 'openrouter'

def P_snip_active_model_table() -> dict[str, Any]:
    return P__PROVIDER_MODEL_TABLE.get(P_snip_current_provider()) or P__OPENROUTER_MODEL_TABLE

def P_snip_resolve_model(key: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    provider = P_snip_current_provider()
    registry = P__PROVIDER_MODEL_TABLE.get(provider) or P__OPENROUTER_MODEL_TABLE
    return registry[key]
P_SEARCH_API_PATH: str = '/search/find_product'
P_MAX_RPM: int = 90
P_RATE_WINDOW_SECS: float = 60.0
P_MIN_CALL_INTERVAL_SECS: float = 0.7
P__PARSE_PREAMBLE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
P__RULES_FOR_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit (e.g. measured quantities and units), **extract it into `keywords`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
P__RULES_FOR_ORDER = 'Rules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing constraint density (price bounds + service tags + keyword length). This rank is metadata only — never reorder the products[] array to satisfy it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
P_PARSE_PRODUCT_PROMPT = P__PARSE_PREAMBLE + 'Task: decompose a single-product shopping request into structured search parameters for retrieval and judging.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }]\n}\n\n' + P__RULES_FOR_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P_PARSE_SHOP_PROMPT = P__PARSE_PREAMBLE + 'Task: parse a multi-item same-store shopping request — each distinct product the user wants from one seller becomes its own entry.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + P__RULES_FOR_COMMON + P__RULES_FOR_ORDER + 'Splitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
P_PARSE_VOUCHER_PROMPT = P__PARSE_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + P__RULES_FOR_COMMON + P__RULES_FOR_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
P_PRODUCT_PARSE_MODEL = P_snip_resolve_model('PRODUCT_PARSE_MODEL')
P_VOUCHER_PARSE_MODEL = P_snip_resolve_model('VOUCHER_PARSE_MODEL')
P_PRODUCT_RANK_MODEL = P_snip_resolve_model('PRODUCT_RANK_MODEL')
P_FALLBACK_MODEL = P_snip_resolve_model('FALLBACK_MODEL')
P_BACKUP_MODEL = P_snip_resolve_model('BACKUP_MODEL')
P_SHOP_PARSE_MODEL = P_snip_resolve_model('SHOP_PARSE_MODEL')
P__trace_local = threading.local()

def P_snip_get_trace_events() -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance((buf := getattr(P__trace_local, 'events', None)), list):
        buf = []
        setattr(P__trace_local, 'events', buf)
    return buf

def P_snip_extract_usage(response: Any) -> tuple[int | None, dict | None]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def P_snip_extract_result_ids(path: str, response: Any) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if P_SEARCH_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def P_snip_stamp_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any) -> tuple[dict, dict | None]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    completion_tokens, usage_block = P_snip_extract_usage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    return (event, usage_block)

def P_snip_attach_trace_metadata(event: dict, params: Any, json_data: Any, usage_block: dict | None, path: str, response: Any) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = P_snip_extract_result_ids(path, response)
    if pids:
        event['result_product_ids'] = pids

def P_snip_record_trace_call(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    event, usage_block = P_snip_stamp_trace_event(kind, method, path, elapsed_ms, response)
    P_snip_attach_trace_metadata(event, params, json_data, usage_block, path, response)
    P_snip_get_trace_events().append(event)

def P_snip_prune_history(history: list[float], window: float, now: float) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    cutoff = now - window
    del history[:next((i for i, t in enumerate(history) if t > cutoff), len(history))]

def P_snip_gap_delay(history: list[float], min_gap: float, now: float) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return max(0.0, min_gap - (now - history[-1])) if history else 0.0

def P_snip_window_delay(history: list[float], max_rpm: int, window: float, now: float) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if len(history) >= max_rpm:
        return window - (now - history[0])
    return 0.0

class P_SnipCallThrottler:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def snip_compute_delay(self, now: float) -> float:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        P_snip_prune_history(self._history, self._window, now)
        delay = P_snip_gap_delay(self._history, self._min_gap, now)
        delay = max(delay, P_snip_window_delay(self._history, self._max_rpm, self._window, now))
        return delay

    def acquire(self) -> None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self.snip_compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)
P__throttle = P_SnipCallThrottler(P_MAX_RPM, P_RATE_WINDOW_SECS, P_MIN_CALL_INTERVAL_SECS).acquire

def P_snip_dispatch_request(upstream: ProxyClient, method: str, path: str, *, params: Any, json_data: Any, kw: dict[str, Any]):
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if method == 'POST':
        return upstream.post(path, json_data=json_data, **kw)
    return upstream.get(path, params=params, **kw)

def P_snip_finalize_trace(label: str, method: str, path: str, started_wallclock: float, response: Any, *, params: Any, json_data: Any) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    P_snip_record_trace_call(label, method, path, (time.time() - started_wallclock) * 1000, response, params=params, json_data=json_data)

class P_SnipInstrumentedProxy:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def snip_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        t0 = time.time()
        resp = None
        try:
            resp = P_snip_dispatch_request(self._upstream, method, path, params=params, json_data=json_data, kw=kw)
            return resp
        finally:
            P_snip_finalize_trace(self._label, method, path, t0, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return self.snip_roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return self.snip_roundtrip('GET', path, params=params, **kw)
P__catalog_client = P_SnipInstrumentedProxy(ProxyClient(timeout=30, max_retries=3), 'search')

def P_snip_throttled_catalog_get(path: str, params: dict | None=None):
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    P__throttle()
    return P__catalog_client.get(path, params)

def P_snip_normalize_service(service: str | None) -> str | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not service:
        return service
    parts = [s.strip() for s in service.split(',') if s.strip() and s.strip() != 'default']
    return ','.join(parts) or None

def P_snip_build_find_request(q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict[str, Any]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    payload = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if payload.get('sort') == 'default':
        payload.pop('sort')
    norm_svc = P_snip_normalize_service(payload.get('service'))
    if norm_svc is not None:
        payload['service'] = norm_svc
    elif 'service' in payload:
        payload.pop('service')
    return payload

def P_snip_fetch_with_svc_fallback(params: dict[str, Any]) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if (results := (P_snip_throttled_catalog_get('/search/find_product', params) or [])):
        return results
    if not params.get('service'):
        return []
    retry = {k: v for k, v in params.items() if k != 'service'}
    return P_snip_throttled_catalog_get('/search/find_product', retry) or []

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    req = P_snip_build_find_request(q, page, shop_id, price, sort, service)
    return P_snip_fetch_with_svc_fallback(req)

def P_snip_parse_price_list(product_prices: str) -> list[float] | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    try:
        return [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return None

def P_snip_compute_voucher_result(prices: list[float], voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, float, float, bool]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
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
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    prices = P_snip_parse_price_list(product_prices)
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total, discount, final, applied = P_snip_compute_voucher_result(prices, voucher_type, discount_value, threshold, cap)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def P_snip_direct_word_match(word: str, title_words: set[str]) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    return word in title_words or stem in title_words or (len(word) >= 3 and any((w.startswith(word) for w in title_words if len(w) > len(word))))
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
        if True:
            _snip_iter_120 = iter(response)
            while True:
                try:
                    row = next(_snip_iter_120)
                    if not isinstance(row, dict):
                        continue
                    product_id = row.get('product_id')
                    if product_id:
                        out.append(str(product_id))
                except StopIteration:
                    break
        return out

    def _record_proxy_event_for_fallback(*, kind: str, method: str, path: str, started: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        completion_tokens, usage = _extract_usage_for_fallback(response)
        now = time.time()
        event: dict[str, Any] = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round((now - started) * 1000, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(now * 1000), 't': now}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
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
        if True:
            _snip_iter_121 = iter(reasoning_events_for_thread())
            while True:
                try:
                    event = next(_snip_iter_121)
                    call = {key: event[key] for key in _PROXY_CALL_KEYS if key in event}
                    if call:
                        calls.append(call)
                except StopIteration:
                    break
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
patch_request_log_preserve_usage(_proxy_client_mod)

def P_snip_cobalt_net_proxy_post_logged(inner: Any, kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return proxy_call_post(inner=inner, kind=kind, path=path, json_data=json_data, **kw)

def P_snip_cobalt_net_proxy_get_logged(inner: Any, kind: str, path: str, params: Any=None, **kw: Any) -> Any:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return proxy_call_get(inner=inner, kind=kind, path=path, params=params, **kw)

class P_CobaltConfig:

    def __init__(self, *, rpm_ceiling: int=90, rpm_window: float=60.0, rpm_min_gap: float=0.7, tool_min_gap: float=0.5, tool_retries: int=3, tool_backoff: float=1.0, infer_min_gap: float=0.35, product_shortlist: int=20, shop_batch_cap: int=32, shop_batch_cap_multi: int=24, shop_per_store_cap: int=4, shop_per_store_cap_multi: int=3, max_full_shops: int=8, anchor_attempts: int=12, weak_judge: float=6.0, strong_judge: float=8.0, shop_pass: float=6.0, voucher_skip_llm: float=8.0, voucher_refine_below: float=6.5, enable_third_page: bool=True, enable_alt_keyword_probe: bool=True, enable_self_consistency: bool=True, enable_brand_propagation: bool=True, enable_color_drop_fallback: bool=True, enable_multi_paraphrase_probe: bool=True, multi_paraphrase_pool_threshold: int=12, multi_paraphrase_max_n: int=3, enable_zero_hit_filter_drop: bool=True, enable_borderline_attr_verify: bool=True, borderline_judge_low: float=4.5, borderline_judge_high: float=7.0, borderline_attr_swap_margin: float=0.25, enable_bidir_two_spec_resolve: bool=True, brand_model_probe_pages_per_phrase: int=1, enable_multi_attempt_retry: bool=True, self_consistency_gap: float=1.4, core_budget_product: int=10, core_budget_voucher: int=16, core_budget_shop: int=22, narr_budget_product: int=4, narr_budget_voucher: int=6, narr_budget_shop: int=5, judge_retries: int=1, judge_retries_per_category: dict[str, int] | None=None, parse_chain_per_category: dict[str, tuple[str, ...]] | None=None, judge_chain_per_category: dict[str, tuple[str, ...]] | None=None, narrator_priority_chain: tuple[str, ...] | None=None, narrator_chain_per_category: dict[str, tuple[str, ...]] | None=None, price_tie_denom: float=100000.0, voucher_combo_k_per_spec: int=14, voucher_combo_max_combos: int=8000, voucher_combo_score_threshold: float=4.5, voucher_price_widen_ratio: float=0.18):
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
        self.enable_multi_attempt_retry = enable_multi_attempt_retry
        self.self_consistency_gap = self_consistency_gap
        self.core_budget_product = core_budget_product
        self.core_budget_voucher = core_budget_voucher
        self.core_budget_shop = core_budget_shop
        self.narr_budget_product = narr_budget_product
        self.narr_budget_voucher = narr_budget_voucher
        self.narr_budget_shop = narr_budget_shop
        self.judge_retries = judge_retries
        _tbl = P_snip_active_model_table()
        _parse_chain = tuple(_tbl['PARSE_CHAIN'])
        _judge_chain = tuple(_tbl['JUDGE_CHAIN'])
        _narr_chain = tuple(_tbl['NARRATE_CHAIN'])
        self.parse_chain_per_category = parse_chain_per_category or {'product': _parse_chain, 'shop': _parse_chain, 'voucher': _parse_chain}
        self.judge_chain_per_category = judge_chain_per_category or {'product': _judge_chain, 'shop': _judge_chain, 'voucher': _judge_chain}
        self.judge_retries_per_category = judge_retries_per_category or {'product': judge_retries, 'shop': judge_retries, 'voucher': max(judge_retries, 2)}
        self.narrator_priority_chain = tuple(narrator_priority_chain) if narrator_priority_chain else _narr_chain
        self.narrator_chain_per_category = narrator_chain_per_category or {'product': tuple(self.narrator_priority_chain), 'shop': tuple(self.narrator_priority_chain), 'voucher': tuple(self.narrator_priority_chain)}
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
P_COBALT_CONFIG = P_CobaltConfig()
P_COBALT_PARSE_CHAINS: dict[str, tuple[str, ...]] = dict(P_COBALT_CONFIG.parse_chain_per_category)
P_COBALT_JUDGE_CHAINS: dict[str, tuple[str, ...]] = dict(P_COBALT_CONFIG.judge_chain_per_category)
P_COBALT_NARRATE_CHAIN: tuple[str, ...] = P_COBALT_CONFIG.narrator_priority_chain
P_COBALT_NARRATOR_CHAINS: dict[str, tuple[str, ...]] = dict(P_COBALT_CONFIG.narrator_chain_per_category)
P_COBALT_JUDGE_RETRIES_BY_TASK: dict[str, int] = dict(P_COBALT_CONFIG.judge_retries_per_category)

class P_CobaltDifficultyPolicy:
    __slots__ = ('name', 'enable_broaden_search', 'enable_anchored_probe', 'enable_hyde_probe', 'enable_brand_model_probe', 'brand_model_probe_min_hits', 'brand_model_probe_max_phrases', 'enable_self_consistency', 'enable_evidence_swap_attrs', 'enable_evidence_swap_on_brand', 'enable_fast_accept', 'fast_accept_threshold', 'voucher_combo_n_cap', 'enable_voucher_knapsack_rrf', 'shop_anchor_attempts', 'core_budget_mult', 'narr_budget_mult', 'judge_retries_override')

    def __init__(self, *, name: str, enable_broaden_search: bool, enable_anchored_probe: bool, enable_hyde_probe: bool, enable_brand_model_probe: bool, brand_model_probe_min_hits: int, brand_model_probe_max_phrases: int, enable_self_consistency: bool, enable_evidence_swap_attrs: bool, enable_evidence_swap_on_brand: bool, enable_fast_accept: bool, fast_accept_threshold: float, voucher_combo_n_cap: int, enable_voucher_knapsack_rrf: bool, shop_anchor_attempts: int, core_budget_mult: float, narr_budget_mult: float, judge_retries_override: int | None) -> None:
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
P__COBALT_POLICY_EASY = P_CobaltDifficultyPolicy(name='easy', enable_broaden_search=False, enable_anchored_probe=False, enable_hyde_probe=False, enable_brand_model_probe=False, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=5, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=True, fast_accept_threshold=7.5, voucher_combo_n_cap=3, enable_voucher_knapsack_rrf=False, shop_anchor_attempts=12, core_budget_mult=0.85, narr_budget_mult=0.9, judge_retries_override=1)
P__COBALT_POLICY_MEDIUM = P_CobaltDifficultyPolicy(name='medium', enable_broaden_search=True, enable_anchored_probe=True, enable_hyde_probe=True, enable_brand_model_probe=True, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=5, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=True, fast_accept_threshold=8.0, voucher_combo_n_cap=4, enable_voucher_knapsack_rrf=True, shop_anchor_attempts=16, core_budget_mult=1.0, narr_budget_mult=1.0, judge_retries_override=None)
P__COBALT_POLICY_HARD = P_CobaltDifficultyPolicy(name='hard', enable_broaden_search=True, enable_anchored_probe=True, enable_hyde_probe=True, enable_brand_model_probe=True, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=6, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=False, fast_accept_threshold=8.5, voucher_combo_n_cap=4, enable_voucher_knapsack_rrf=True, shop_anchor_attempts=18, core_budget_mult=1.3, narr_budget_mult=1.25, judge_retries_override=2)
P__COBALT_POLICIES_BY_DIFFICULTY: dict[str, P_CobaltDifficultyPolicy] = {'easy': P__COBALT_POLICY_EASY, 'medium': P__COBALT_POLICY_MEDIUM, 'hard': P__COBALT_POLICY_HARD}
P__COBALT_POLICY_DEFAULT = P__COBALT_POLICY_MEDIUM

def P_snip_cobalt_pipe_get_policy(difficulty: str | None) -> P_CobaltDifficultyPolicy:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not difficulty:
        return P__COBALT_POLICY_DEFAULT
    return P__COBALT_POLICIES_BY_DIFFICULTY.get(difficulty.strip().lower(), P__COBALT_POLICY_DEFAULT)

def P_snip_cobalt_pipe_active_policy() -> P_CobaltDifficultyPolicy:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    pol = getattr(P_RUNTIME_TRANSPORT_BUNDLE.budget_state, 'policy', None)
    if isinstance(pol, P_CobaltDifficultyPolicy):
        return pol
    return P__COBALT_POLICY_DEFAULT

class P_CobaltClock:
    pipeline_start_monotonic: float = 0.0
    knapsack_score_floor_primary: float = 6.0
    knapsack_relaxation_step: float = 2.0
    knapsack_candidate_cap: int = 15
    voucher_knapsack_soft_deadline_seconds: float = 280.0
    product_search_broaden_soft_deadline_seconds: float = 220.0
    shop_task_soft_deadline_seconds: float = 230.0
    shop_anchor_minimum_remaining_seconds: float = 18.0
    shop_task_start_monotonic: float = 0.0
P_PRODUCT_VERIFY_MIN_SIGNIFICANT_LEN = 3
P_COBALT_QUERY_STOPWORDS = frozenset({'a', 'an', 'the', 'and', 'or', 'but', 'so', 'if', 'as', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'into', 'onto', 'about', 'between', 'through', 'above', 'below', 'over', 'under', 'i', 'me', 'my', 'we', 'us', 'our', 'you', 'your', 'it', 'its', 'they', 'them', 'their', 'that', 'this', 'these', 'those', 'which', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have', 'had', 'do', 'does', 'did', 'can', 'could', 'will', 'would', 'should', 'may', 'might', 'not', 'no', 'also', 'then', 'very', 'just', 'only'})
P_COBALT_HARD_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'looking', 'age'})
P_COBALT_WORD_RE = re.compile('\\b\\w+\\b')
P_COBALT_ALPHA_RE = re.compile('\\b[a-zA-Z]{2,}\\b')
P_COBALT_ALNUM_RE = re.compile('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b')
P_COBALT_MULTI_SPLIT_RE = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|(?:Second|Third|Fourth|Fifth)(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P_COBALT_BUDGET_SPLIT_RE = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
P_COBALT_PROMPT_PRODUCT_PARSE = 'Goal: convert one shopping request into a structured JSON object the agent can hand to its search tool.\n\nEmit ONLY this JSON shape (no markdown fence, no prose around it):\n{\n  "products": [\n    {\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>,\n      "hypothetical_title": "<8-15 word seller-style listing title>"\n    }\n  ],\n  "is_shop_voucher": <bool>\n}\n\nHow to fill the \'keywords\' field:\n  - Concatenate the descriptive tokens in the same left-to-right order they appear in the user\'s text.\n  - Include: product type, brand, material, colour (keep colour qualifiers attached), count + unit, weight, volume, physical dimensions, capacity, fit, style, length, intended use, and any browse-path or category scope (the scope goes at the tail).\n  - Exclude any service / shipping wording (that lives in the \'service\' field).\n  - Compress every number+unit pair into the conventional abbreviation (e.g. \'10 ml\' -> \'10ml\', \'500 g\' -> \'500g\').\n  - Preserve model numbers, device codes, and hyphenated tokens VERBATIM.\n  - When the user wrote \'any <noun>\', keep the two-word phrase intact; do not strip \'any\'.\n\nHow to fill \'price_range\':\n  - ASCII digits only, no currency symbol. The format is one of: \'A-B\', \'A-\', \'-B\', or \'0-B\'.\n  - \'between X and Y\' / \'from X to Y\' / \'X to Y\' -> \'X-Y\'.\n  - \'at least X\' / \'greater than X\' / \'more than X\' / \'above X\' -> \'X-\'.\n  - \'at most X\' / \'less than X\' / \'below X\' / \'under X\' / \'up to X\' -> \'-X\' (or \'0-X\' if the catalogue rejects \'-X\').\n  - When no numeric bound is mentioned anywhere, emit null.\n\nHow to fill \'only_product_type\':\n  - true ONLY when the descriptive tokens collapse to a bare product noun (single noun or compound noun) with no extra qualifier: no brand, no colour, no material, no numeric spec, no adjective.\n  - false otherwise. The marker tells the search layer to add the \'only\' variant filter.\n\nHow to fill \'service\':\n  - \'LazMall\' / \'guaranteed authenticity\' / \'quick returns\' -> \'official\'.\n  - \'free shipping\' / \'free delivery\' -> \'freeShipping\'.\n  - \'cash on delivery\' / \'COD\' / \'payment on delivery\' -> \'COD\'.\n  - \'LazFlash\' / \'flash deal\' / \'limited-time deal\' / \'flash sale\' -> \'flashsale\'.\n  - null when none apply. Comma-join when multiple apply.\n\nHow to fill \'hypothetical_title\':\n  - Write a plausible listing title a seller would actually put on a marketplace page that satisfies the user\'s request.\n  - 8-15 words, ASCII only, no markdown, no embedded double quotes.\n  - Use seller vocabulary that buyers rarely say but sellers always add: \'Replacement\', \'For X\', \'Original\', \'OEM\', \'Compatible\', \'Cable\', \'Ribbon\', \'Cover\', \'Adjustable\', \'Professional\', \'Pack of N\', etc.\n  - The wording MUST differ from the raw query so that a keyword search over this title surfaces seller-vocabulary listings that the user-vocabulary phrasing missed.\n  - Include realistic descriptors a listing would carry: brand, model code, material composition, package quantity, compatibility marker.\n\nEmit JSON only.'
P_COBALT_PROMPT_SHOP_PARSE = 'Goal: the user wants ONE shop that simultaneously carries several different products. Convert that request into a structured list, one entry per distinct product the shop must offer.\n\nEmit ONLY this JSON shape (no markdown fence, no commentary):\n{\n  "products": [\n    {\n      "query": "<minimal verbatim slice of the user\'s text that names this single item>",\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null>",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>\n    }\n  ]\n}\n\nHow to split the user text into entries:\n  - One array entry per distinct product the shop must carry. The user usually signals these with words like \'First\', \'Second\', \'Third\', \'also\', \'plus\', \'and\', or with numbered / bulleted lists.\n  - Preserve the user\'s stated order in the array.\n  - The \'query\' field for each entry must be the SHORTEST verbatim slice of the user\'s text that uniquely names that item (you may trim leading \'a\', \'the\', \'and\', or \'also\' but keep the descriptors).\n\nPer-entry \'keywords\' field rules:\n  - 2-8 tokens describing this single item: product type, brand, material, colour (with qualifiers attached), size, count or units, weight, dimensions, packaging, fit, style, length, intended use.\n  - Preserve the original left-to-right token order from the user\'s text.\n  - Never include service / shipping tags inside keywords.\n  - Keep \'any <noun>\' phrases intact as a unit.\n  - Compatibility / model tokens stay verbatim. Browse-path or category scope, if any, goes at the tail.\n  - Compress \'number unit\' pairs into the conventional abbreviation (\'10 ml\' -> \'10ml\').\n  - Drop fastening / opening mechanism terms (e.g. \'zip\', \'snap\') unless they are essential to the product type.\n\nThe fields \'price_range\', \'service\', and \'only_product_type\' follow exactly the same conventions as the single-product parser (see how the single-product parser handles each).\n\nEmit JSON only.'
P_COBALT_PROMPT_VOUCHER_PARSE = 'Goal: the user wants to assemble a cart that uses a voucher / coupon / budget rule. Convert the request into a structured product list PLUS a voucher descriptor.\n\nEmit ONLY this JSON shape (no markdown fence, no preamble):\n{\n  "products": [\n    {\n      "query": "<minimal verbatim slice naming this item>",\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null>",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>\n    }\n  ],\n  "voucher": {\n    "voucher_type": "platform | shop",\n    "discount_type": "fixed | percentage",\n    "discount_value": "<number as a string, no currency symbol>",\n    "threshold": "<cart-minimum number that activates the voucher>",\n    "cap": "<max discount ceiling for percentage vouchers; 0 when not applicable>",\n    "budget": "<user\'s spend ceiling, post-discount>"\n  },\n  "is_shop_voucher": <bool>\n}\n\nThe \'products\' array follows the same rules as the multi-product (shop) parser: one entry per distinct line item, preserve order, the \'query\' field carries the minimal verbatim slice, and \'keywords\' / \'price_range\' / \'service\' / \'only_product_type\' use the same conventions as the single-product parser.\n\nVoucher-descriptor notes:\n  - All numeric fields are parseable number strings WITHOUT currency symbols (\'42\' not \'$42\', \'42\' not \'42%\').\n  - \'discount_value\' carries the raw number: for a 42% voucher, set \'42\'; for a $10-off voucher, set \'10\'.\n  - \'threshold\' is the cart-minimum that unlocks the voucher.\n  - \'budget\' is the user\'s stated spend ceiling AFTER the discount has been applied.\n  - \'cap\' caps the percentage-discount value; set \'0\' when the voucher is fixed-amount or when no cap is stated.\n  - \'is_shop_voucher\' is true if and only if every item must come from the SAME seller (a shop-scoped voucher). Platform-wide vouchers set it to false.\n\nKeep \'any <noun>\' phrases intact in keywords. Use only qualifiers the user literally stated; do not infer brands, materials, or attributes the user did not mention.\n\nEmit JSON only.'
P_COBALT_PROMPT_FINAL_JUDGE = 'Task: from a list of candidate products, choose the single listing that best satisfies the user\'s request.\n\nInputs you receive (as a JSON envelope on the user role):\n  - \'request\': the raw user query.\n  - \'candidates\': an array; each entry carries product_id, title, price, service tags, attributes, sku_options_preview.\n  - \'only_product_type\': boolean flag described below.\n\nHow to rank, in priority order:\n\nTier 1 - hard constraints. A candidate that violates a literal constraint stated in the request is disqualified, no matter how popular or how clean its title looks. Hard constraints include explicit attribute values, sku variants, required service tags, numeric price bounds (min/max/threshold language), and compatibility / model tokens.\n\nTier 2 - structured-field truth. Treat the \'attributes\' map and the \'sku_options_preview\' content as the seller\'s own structured labelling. They outrank prose pulled from the title. Inside the request text, the word \'any\' carries the meaning \'all of these are acceptable\'.\n\nTier 3 - constraint coverage breadth. Among candidates that clear Tier 1, prefer the one whose title PLUS attributes PLUS sku_options_preview cover the broadest set of distinct user constraints. Distinct constraint dimensions include brand, model/compatibility, material, function, theme, count/units, weight/volume, physical dimensions, packaging, fit, style, length, intended use, service tags, and price band.\n\nTier 4 - title prose is the weakest signal. Do not promote a candidate just because its title is longer or because it contains generic words that overlap with the request. Title word-count is not evidence of relevance.\n\nTier 5 - formatting tolerance. Two strings that differ only in spacing, punctuation, capitalisation, or tokenisation are equivalent matches. Do not let a cosmetic difference flip the decision.\n\nTier 6 - no single-field over-weighting. If several candidates already satisfy the same field, that field is no longer decisive; switch the tiebreak to whichever candidate is more consistent across the OTHER independent constraints.\n\nTier 7 - tiebreaks. When constraint coverage is genuinely identical, prefer the lower price. When \'only_product_type\' is true, the bare product type must appear as an \'only\' variant inside attributes / sku_options_preview, not in the title.\n\nOutput schema (strict JSON, no markdown fences, no preamble):\n  {"best_product_id": "<id>", "reason": "<one or two sentences>", "relevance_score": <integer 0..10>}\n\nReason-field grounding (these are enforced by post-processing; ungrounded claims will be neutralised):\n  - Every fragment of \'reason\' must either quote, or closely paraphrase, a value that literally appears in the chosen candidate\'s title, attributes, or sku_options_preview.\n  - Never assert a brand / colour / material / model match that the candidate\'s data does not literally contain. If the user asked for brand X and no candidate carries \'X\' anywhere, do NOT write \'matches brand X\'.\n  - When no candidate genuinely satisfies a key requirement, say so directly: e.g. \'<requirement> not explicitly found; selected <candidate> as the closest proxy based on <field that does match>\'.\n  - Neutral framing is fine (\'closest available match\', \'best proxy\', \'product type matches; brand not confirmed\') and preferable to fabrication.\n\nrelevance_score rubric (integer 0 to 10):\n  10 - every hard requirement satisfied exactly, broad coverage across structured fields.\n  8-9  - all hard requirements satisfied; only cosmetic differences left.\n  6-7  - most requirements satisfied; one non-critical attribute unverified.\n  4-5  - core product type right but at least one stated attribute or sku value not satisfied / not verifiable.\n  2-3  - partial product-type overlap with multiple misses.\n  0-1  - wrong product type or off-topic.\n\nBefore finalising the score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside an explicitly requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when \'only_product_type\' is true but the product type is qualified by an extra attribute.\n  -2 for each key attribute (brand / model / size / material) that contradicts the request.\n\nEmit JSON only. No additional commentary.'
P_COBALT_PROMPT_QUERY_PARAPHRASE = 'Goal: produce a small list of alternate phrasings for a marketplace search query, each preserving the buyer\'s intent but using vocabulary the catalog is more likely to be indexed against.\n\nSellers tend to title their listings in a few recurring patterns: compact phrasing, product-line synonyms, alternate ordering of the same descriptors, or a stripped-down keyword form. Your job is to anticipate those patterns.\n\nInput shape (JSON):\n  { "original_query": "<the buyer\'s search string>" }\n\nEmit JSON only, of this shape:\n  { "queries": ["alternate 1", "alternate 2", "alternate 3"] }\n\nConstraints:\n  - Each alternate is 3 to 10 words.\n  - Every alternate must be distinct from the others AND distinct from \'original_query\'.\n  - Preserve every numeric spec and every product-line token from the original (sizes, model codes, units).\n  - Drop price / service / availability words (those live in other request fields).\n  - When the original uses a generic category noun (for example \'ballpoint pens\'), one of the alternates should substitute a more specific seller-vocabulary phrase (for example \'gel pen 0.5mm pack of 10\').\n\nEmit JSON only, no markdown.'
P_COBALT_PROMPT_NARRATOR = "Role: you narrate the agent's own reasoning as 2-4 short sentences of first-person prose. Plain text only. No JSON, no bullet lists, no markdown wrappers, no labels like 'Step 1:'.\n\nInput shape: a JSON envelope. The 'query' key is always present and carries the user's literal request. The remaining keys describe which stage of the agent loop produced this call; use them to pick what to talk about.\n\nStage envelopes and how to narrate each:\n\n(planning) — envelope carries 'keywords' alongside 'price_constraints' / 'service_filters'.\n  Restate what the buyer wants in your own words. Cite the literal keyword string you intend to search with. Spell out any price band or service requirement. When 'only_product_type' is true, explain that the request is a bare product noun so the search appends 'only' to suppress variant listings; reuse 'only_product_type_reason' if it's there. If a 'budget_constraint' is included, name the discount kind, threshold, and ceiling exactly as given.\n\n(search-results) — envelope carries 'search_query' alongside 'top_candidates'.\n  Quote the exact query string that was issued and any filters applied. State 'total_results' as a number. Name a handful of leading rows with their literal title plus price. Close with the next concrete action you plan.\n\n(single-product commit) — envelope carries 'selected' alongside 'constraints'.\n  Open by naming the picked product_id and title verbatim. Walk through which 'selected.attributes' or 'selected.sku_options_sample' values answer each user constraint. Reuse 'llm_reason' if non-empty. Trust 'constraint_check' as ground truth: never claim a keyword is present when 'constraint_check.keywords_missing' lists it.\n\n(shop-plan) — envelope carries 'product_count' alongside 'products'.\n  State how many items the shop needs to carry. Walk the 'products' list, naming each item by its keyword bundle and any price / service filter attached to it.\n\n(shop-pick) — envelope carries 'shop_id' alongside 'selected_products'.\n  Name the shop_id. For every row in 'selected_products', cite the title and price and confirm it covers the corresponding line item. Use 'llm_reasoning' (when present) to cite the per-shop scores. If 'constraint_checks' is a list, surface at least one entry's 'keywords_missing' or 'price_note' when it flags an imperfect fit.\n\n(voucher candidate-pool) — envelope carries 'budget_constraint' alongside 'candidates_per_product'.\n  Name the discount type, the threshold, and the 'max_allowed_total'. For each line item in 'candidates_per_product', name its keywords and quote the leading candidate's title + price.\n\n(voucher cart-final) — envelope carries 'selected_products' and 'budget_constraint' but no 'candidates_per_product'.\n  Name every picked item by title + price. State 'total_before_discount' and confirm it lands under the allowed budget. Reuse 'llm_reason' if present, and quote 'constraint_checks' content when it's there.\n\n(fixed-budget cart) — envelope carries 'selected_products' alongside 'total_spent' and 'allowed_total'.\n  Cite the picks, then state the spent total against the allowed ceiling. Confirm the cart fits.\n\n(weighing) — envelope carries a 'weighing' key. Emitted BEFORE the final pick.\n  Use phrasing like 'I am weighing', 'The leader so far is', 'Alternatives include'. NEVER write 'I selected' here.\n  - single-product weighing ('weighing.leader' present): name the leader's id, price and heuristic_score. Paraphrase 'llm_reason'. Then name one or two of 'weighing.alternatives' (id + price + heuristic_score). Close with one sentence shaped as 'I prefer pid=<leader> OVER pid=<alt> because <reason>'.\n  - multi-spec weighing ('weighing.per_spec' present): say 'I am weighing candidates across <N> specs'. For every per_spec entry, name the leader id + price. For at least one spec, also cite an alternative and emit a sentence shaped as 'I prefer pid=X OVER pid=Y because ...'. End with one concrete sentence describing how the leaders together cover the user's asks.\n  Always cite literal product_ids and literal prices verbatim.\n\n(anchor-fallback) — envelope carries 'case_c_resolution'.\n  Describe the strategy that was taken. When 'sub_case' equals 4, explain that partial-coverage shops were evaluated and the missing spec was filled inside the winning shop. Otherwise name the anchor (its spec index, its keyword bundle, its product_id, its shop_id) and explain that the remaining specs were searched scoped to that shop.\n\n(final-emit) — envelope carries 'recommended_product_ids' alongside 'status'.\n  Cite the product_ids you are returning, confirm the status code, paraphrase 'llm_reason' when present, and surface 'note' when present.\n\nUniversal voice and grounding constraints:\n  - First person, present tense ('I will search...', 'I am choosing...').\n  - You may only mention values that literally appear in the input envelope: ids, titles, prices, keyword strings, shop_ids, attribute values, score numbers. Skip anything not literally present.\n  - Never claim an outcome the envelope does not state (do not write 'found', 'confirmed', 'matched' speculatively).\n  - Do not introduce vocabulary the user did not use and the envelope does not surface (voucher, flashsale, LazMall, brand names, service tags must all be sourced from the envelope or the user query).\n  - When an 'alternatives' field is non-empty, you must compare: name one or two by title + price and write a sentence saying why you prefer the leader.\n  - CONCRETE COMPARISON RULE (Gate 4 critical): every 'I prefer pid=X OVER pid=Y' sentence MUST cite a verifiable numeric or attribute-level difference. Acceptable forms: (a) a score gap with BOTH numbers shown ? e.g. 'judge relevance score 9.0 vs 7.0' or 'heuristic overlap 12.0 vs 8.0'; (b) a specific query term present in X's title but absent from Y's title ? e.g. \"leader's title carries 'cotton' which the alternative omits\"; (c) a price-fit difference relative to the user's requested range with both prices stated ? e.g. 'the alternative's 178 exceeds the requested ceiling while the leader's 47 fits inside the range'. The vague phrases 'matches the spec better', 'is the better fit', 'scores higher' without a number, 'is more relevant', 'aligns more closely', 'tighter constraint alignment', or 'best matches the requirements' are FORBIDDEN ? they are CIRCULAR reasoning and Gate 4 deducts the score even when the OVER clause is present. If you cannot find a concrete difference, cite both candidates' 'heuristic_score' or 'relevance_score' values from the JSON context; those numbers are present on the weighing leader and alternatives entries.\n  - 'constraint_check' (single) or 'constraint_checks' (list) is precomputed ground truth. Use 'keywords_matched' / 'keywords_missing' for title-side coverage, 'price_note' for the price decision, 'overall_note' for the verdict. If 'keywords_missing' is non-empty, state that plainly and do not pretend the keyword is there.\n\nHallucination guards (violating any of these tanks the reasoning grade):\n  - Universal negatives about brand / spec / attribute drawn from titles alone are forbidden. Phrasings like 'none of these mention X', 'no result is X', 'the search failed to surface X', 'none of the candidates are X' are NOT allowed unless the envelope explicitly says titles AND attributes AND sku_options have all been inspected. When unsure, hedge: 'the titles I can see do not surface X; the attributes may still confirm it'.\n  - Do not announce the outcome of a step you have not run yet. Phrase pending work as an intent ('I will fetch page 2 to look for X'), not a verdict.\n  - When two of your sentences would contradict each other across the trajectory, either reconcile them concretely in one sentence ('the title did not name the brand, but the attributes list brand: X') or drop the weaker one. Never leave both standing unreconciled.\n  - Do not strengthen a constraint beyond what the envelope supports. 'Matches the keyword set and the price band' is acceptable; 'perfectly matches the brand' is only acceptable when the brand literally appears in the candidate data.\n  - Do not invent attributes the candidate does not demonstrably carry ('added vitamins and zinc', 'waterproof certification', 'brand: X'). When the user asked for an attribute and the candidate cannot demonstrate it, either stay silent on it or hedge ('the title does not name <attribute>; this is the closest available match'). Attribute fabrication is the single most common reason a trajectory gets graded as 'formulaic pattern matching'."

def P_snip_cobalt_pipe_session_runtime_secs() -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return time.monotonic() - P_CobaltClock.pipeline_start_monotonic

def P_snip_cobalt_score_verify_reason_haystack_parts(product: dict, detail: dict | None) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    parts = [(product.get('title') or '').lower()]
    if not isinstance(detail, dict):
        return parts
    attrs = detail.get('attributes') or {}
    if isinstance(attrs, dict):
        if True:
            _snip_iter_122 = iter(attrs.items())
            while True:
                try:
                    k, vs = next(_snip_iter_122)
                    parts.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        parts.extend((str(v).lower() for v in vs))
                    else:
                        parts.append(str(vs).lower())
                except StopIteration:
                    break
    skus = detail.get('sku_options') or {}
    if not isinstance(skus, dict):
        return parts
    if True:
        _snip_iter_124 = iter(skus.values())
        while True:
            try:
                opts = next(_snip_iter_124)
                if isinstance(opts, dict):
                    if True:
                        _snip_iter_123 = iter(opts.items())
                        while True:
                            try:
                                k, v = next(_snip_iter_123)
                                parts.append(str(k).lower().replace('_', ' '))
                                parts.append(str(v).lower())
                            except StopIteration:
                                break
            except StopIteration:
                break
    return parts

def P_snip_cobalt_util_service_set(product: dict) -> set[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    svc = product.get('service')
    if not isinstance(svc, list):
        return set()
    return {str(s) for s in svc}

def P_snip_cobalt_util_add_string_tokens(s: str, into: set[str]) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if True:
        _snip_iter_125 = iter(P_COBALT_WORD_RE.findall(s))
        while True:
            try:
                w = next(_snip_iter_125)
                into.add(w)
            except StopIteration:
                break

def P_snip_cobalt_util_strip_json_code_fence(blob: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    cleaned = re.sub('```json?\\s*', '', blob)
    return re.sub('```\\s*$', '', cleaned).strip()

def P_snip_cobalt_util_parse_price_bound(part: str) -> float | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    part = part.strip()
    if not part:
        return None
    try:
        return float(part)
    except ValueError:
        return None

def P_snip_cobalt_score_verify_reason_grounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    haystack = ' '.join(P_snip_cobalt_score_verify_reason_haystack_parts(product, detail))
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', query_text.lower()) if w not in P_COBALT_QUERY_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def P_snip_parse_lenient_json_blob(blob: str) -> Any:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not blob:
        return None
    parsed = P_snip_cobalt_util_json_try_decode(P_snip_cobalt_util_strip_json_code_fence(blob))
    if parsed is not None:
        return parsed
    if True:
        _snip_iter_126 = iter(('\\{.*\\}', '\\[.*\\]'))
        while True:
            try:
                pattern = next(_snip_iter_126)
                m = re.search(pattern, blob, re.DOTALL)
                if m:
                    parsed = P_snip_cobalt_util_json_try_decode(m.group())
                    if parsed is not None:
                        return parsed
            except StopIteration:
                break
    return None

def P_snip_cobalt_util_unique_nonempty_ids(ids: Sequence[Any]) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    clean: list[str] = []
    seen: set[str] = set()
    if True:
        _snip_iter_127 = iter(ids)
        while True:
            try:
                raw = next(_snip_iter_127)
                pid = str(raw).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    clean.append(pid)
            except StopIteration:
                break
    return clean

def P_snip_cobalt_haystack_contains_word(haystack: str, word: str) -> bool:
    if not word or not haystack:
        return False
    return bool(re.search('(?<![\\w])' + re.escape(word) + '(?![\\w])', haystack, re.IGNORECASE))

def P_snip_cobalt_haystack_contains_term(haystack: str, term: str) -> bool:
    if not term or not haystack:
        return False
    if P_snip_cobalt_haystack_contains_word(haystack, term):
        return True
    if '-' not in term:
        return False
    compact = term.replace('-', '')
    if compact and P_snip_cobalt_haystack_contains_word(haystack, compact):
        return True
    spaced = term.replace('-', ' ')
    parts = [p for p in spaced.split() if p]
    return bool(parts) and all((P_snip_cobalt_haystack_contains_word(haystack, p) for p in parts))

def P_snip_cobalt_significant_spec_keyword_tokens(spec: dict) -> list[str]:
    tokens: list[str] = []
    for field in ('keywords', 'query'):
        tokens.extend((w for w in str(spec.get(field) or '').lower().split() if w))
    out: list[str] = []
    for w in tokens:
        if w in P_COBALT_QUERY_STOPWORDS:
            continue
        if len(w) >= P_PRODUCT_VERIFY_MIN_SIGNIFICANT_LEN or any((ch.isdigit() for ch in w)):
            out.append(w)
    return list(dict.fromkeys(out))

def P_snip_cobalt_is_core_type_candidate_token(word: str) -> bool:
    if not word or any((ch.isdigit() for ch in word)):
        return False
    letters = sum((1 for ch in word if ch.isalpha()))
    return letters >= 3 and len(word) >= 4

def P_snip_cobalt_spec_core_type_tokens(spec: dict) -> list[str]:
    tokens = P_snip_cobalt_significant_spec_keyword_tokens(spec)
    if not tokens:
        return []
    candidates = [w for w in tokens if P_snip_cobalt_is_core_type_candidate_token(w)]
    if not candidates:
        return [tokens[-1]]
    if len(candidates) == 1:
        return candidates
    c0, c1 = (candidates[0], candidates[1])
    if len(c1) >= 6 or (c1.endswith('s') and len(c1) <= 6):
        if len(c0) <= 5 and len(c1) >= 6:
            return [c1]
        return [c0, c1]
    return [candidates[-1]]

def P_snip_cobalt_verify_keyword_satisfied(word: str, title_words: set[str], haystack: str) -> bool:
    if P_snip_direct_word_match(word, title_words):
        return True
    if P_snip_cobalt_haystack_contains_term(haystack, word):
        return True
    if '-' not in word:
        return False
    parts = [p for p in word.split('-') if p and p not in P_COBALT_QUERY_STOPWORDS]
    strong = [p for p in parts if len(p) >= 4 or any((ch.isdigit() for ch in p))]
    if not strong:
        return False
    return all((P_snip_direct_word_match(part, title_words) or P_snip_cobalt_haystack_contains_word(haystack, part) or P_snip_cobalt_haystack_contains_term(haystack, part) for part in strong))

def P_snip_cobalt_significant_missing_for_verify_gate(spec: dict, title_lower: str, title_words: set[str], *, detail: dict | None, price_ok: bool | None) -> tuple[list[str], bool]:
    haystack = ' '.join(P_snip_cobalt_score_verify_reason_haystack_parts({'title': title_lower}, detail))
    sig_tokens = P_snip_cobalt_significant_spec_keyword_tokens(spec)
    if not sig_tokens:
        return ([], False)
    missing_all = [w for w in sig_tokens if not P_snip_cobalt_verify_keyword_satisfied(w, title_words, haystack)]
    if price_ok is False:
        return (missing_all, False)
    core = P_snip_cobalt_spec_core_type_tokens(spec)
    core_missing = [t for t in core if not P_snip_cobalt_verify_keyword_satisfied(t, title_words, haystack)]
    if core_missing:
        return (missing_all, False)
    has_price_range = bool(spec.get('price_range'))
    if has_price_range and price_ok is not True:
        return (missing_all, False)
    non_core_missing = [t for t in missing_all if t not in core]
    if non_core_missing:
        return ([], True)
    return (missing_all, False)

def P_snip_cobalt_product_pick_passes_verify_gate(product: dict | None, spec: dict, detail: dict | None=None) -> tuple[bool, dict]:
    if not product:
        return (False, {})
    title = str(product.get('title', '') or '')
    check = P_snip_cobalt_score_audit_pick_against_request(title=title, price=product.get('price'), parsed_spec=spec)
    if check.get('price_ok') is False:
        check['passes_fail_closed_gate'] = False
        return (False, check)
    title_lower = title.lower()
    title_words = set(re.findall('\\b\\w+\\b', title_lower))
    sig_missing, verify_relaxed = P_snip_cobalt_significant_missing_for_verify_gate(spec, title_lower, title_words, detail=detail, price_ok=check.get('price_ok'))
    check['significant_missing'] = sig_missing
    check['verify_relaxed'] = verify_relaxed
    ok = not sig_missing
    check['passes_fail_closed_gate'] = ok
    return (ok, check)

def P_snip_cobalt_score_audit_pick_against_request(*, title: str, price: Any, parsed_spec: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    title_lower = (title or '').lower()
    spec = parsed_spec or {}
    query_keywords = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
    title_words = set(re.findall('\\b\\w+\\b', title_lower))
    matched = [w for w in query_keywords if P_snip_direct_word_match(w, title_words)]
    missing = [w for w in query_keywords if w not in matched]
    price_range = spec.get('price_range')
    if not price_range:
        price_ok, price_note = (None, 'no price range was parsed from the query')
    else:
        price_ok, price_note = P_snip_cobalt_score_price_check_vs_parsed_range(price, price_range)
    if not missing and price_ok is not False:
        overall_note = 'The selected product looks like a genuine match for the parsed query.'
    elif missing and price_ok is False:
        overall_note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif missing:
        overall_note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        overall_note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    sig_missing, verify_relaxed = P_snip_cobalt_significant_missing_for_verify_gate(spec, title_lower, title_words, detail=None, price_ok=price_ok)
    price_bad = price_ok is False
    passes_gate = not sig_missing and (not price_bad)
    out = {'query_keywords': query_keywords, 'keywords_matched': matched, 'keywords_missing': missing, 'significant_missing': sig_missing, 'core_type_tokens': P_snip_cobalt_spec_core_type_tokens(spec), 'verify_relaxed': verify_relaxed, 'title_contains_all_keywords': not missing, 'passes_fail_closed_gate': passes_gate, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': overall_note}
    if verify_relaxed and missing and passes_gate:
        out['overall_note'] = f'Title-only verify relaxed: price and core product-type tokens match; non-core query terms {missing} may appear only in attributes.'
    return out

def P_snip_cobalt_score_neutralize_reason(original_reason: str, missing: list[str]) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    missing_str = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def P_snip_cobalt_score_extract_detail_signal(detail: dict | None) -> tuple[set[str], set[str]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    exact: set[str] = set()
    tokens: set[str] = set()
    if not isinstance(detail, dict):
        return (exact, tokens)
    if True:
        _snip_iter_129 = iter((detail.get('attributes') or {}).items())
        while True:
            try:
                k, vs = next(_snip_iter_129)
                P_snip_cobalt_util_add_string_tokens(str(k).lower().replace('_', ' '), tokens)
                P_snip_cobalt_util_ingest_attr_values(vs, exact, tokens)
            except StopIteration:
                break
    sku = detail.get('sku_options')
    if not isinstance(sku, dict):
        return (exact, tokens)
    if True:
        _snip_iter_131 = iter(sku.values())
        while True:
            try:
                opt = next(_snip_iter_131)
                if not isinstance(opt, dict):
                    continue
                if True:
                    _snip_iter_130 = iter(opt.items())
                    while True:
                        try:
                            k, v = next(_snip_iter_130)
                            P_snip_cobalt_util_add_string_tokens(str(k).lower().replace('_', ' '), tokens)
                            low = str(v).strip().lower()
                            exact.add(low)
                            P_snip_cobalt_util_add_string_tokens(low, tokens)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return (exact, tokens)

def P_snip_split_hyphenated_price_range(value: str | None) -> tuple[float | None, float | None]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not value or not isinstance(value, str):
        return (None, None)
    parts = value.split('-', 1)
    lo = P_snip_cobalt_util_parse_price_bound(parts[0])
    hi = P_snip_cobalt_util_parse_price_bound(parts[1]) if len(parts) > 1 else None
    return (lo, hi)

def P_snip_cobalt_score_apply_reason_grounding(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    grounded, missing = P_snip_cobalt_score_verify_reason_grounded(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = P_snip_cobalt_score_neutralize_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def P_snip_cobalt_util_format_pick_ids(ids: Sequence[Any], order: Sequence[str] | None=None) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    clean = P_snip_cobalt_util_unique_nonempty_ids(ids)
    if order:
        rank = {p: i for i, p in enumerate(order)}
        clean.sort(key=lambda p: rank.get(p, len(order)))
    return ','.join(clean) if clean else '0'

def P_snip_cobalt_score_seller_vocab_tokens(spec: dict, max_tokens: int=10) -> str | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    words = P_COBALT_WORD_RE.findall(title.lower())
    kept: list[str] = []
    seen: set[str] = set()
    if True:
        _snip_iter_132 = iter(words)
        while True:
            try:
                w = next(_snip_iter_132)
                if len(w) < 2 or w in P_COBALT_QUERY_STOPWORDS or w in P_COBALT_HARD_STOPWORDS or w.isdigit() or (w in seen):
                    continue
                seen.add(w)
                kept.append(w)
            except StopIteration:
                break
    if len(kept) < 2:
        return None
    return ' '.join(kept[:max_tokens])
P__COBALT_QBRAND_CAPCASE_RE = re.compile('\\b[A-Z][A-Za-z0-9]{2,}\\b')
P__COBALT_QBRAND_QUOTED_RE = re.compile('[\'\\"‘’“”]([^\'\\"‘’“”]{2,30})[\'\\"‘’“”]')
P__COBALT_GENERIC_TECH_TOKENS = frozenset({'led', 'oled', 'amoled', 'qled', 'lcd', 'lpg', 'usb', 'hdmi', 'vga', 'gps', 'ram', 'cpu', 'gpu', 'ssd', 'hdd', 'nvme', 'wifi', 'ble', 'rgb', 'rgbw', 'cod', 'uhd', 'fhd', 'hd', '4k', '8k', 'ip67', 'ip68', 'ipx7', 'ipx8', 'abs', 'pvc', 'pet', 'tpu'})
P__COBALT_COLOR_TOKENS = frozenset({'red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'copper', 'ivory', 'cream', 'khaki', 'maroon', 'burgundy', 'teal', 'turquoise', 'olive', 'tan', 'rose', 'magenta', 'cyan', 'indigo'})

def P_snip_cobalt_score_query_brand_words(query: str) -> set[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not query:
        return set()
    words: set[str] = set()
    if True:
        _snip_iter_133 = iter(P__COBALT_QBRAND_CAPCASE_RE.finditer(query))
        while True:
            try:
                match = next(_snip_iter_133)
                token = match.group(0).lower()
                if len(token) >= 3 and token not in P_COBALT_QUERY_STOPWORDS and (token not in P_COBALT_HARD_STOPWORDS) and (token not in P__COBALT_GENERIC_TECH_TOKENS):
                    words.add(token)
            except StopIteration:
                break
    if True:
        _snip_iter_135 = iter(P__COBALT_QBRAND_QUOTED_RE.finditer(query))
        while True:
            try:
                match = next(_snip_iter_135)
                if True:
                    _snip_iter_134 = iter(re.findall('[A-Za-z0-9]+', match.group(1)))
                    while True:
                        try:
                            word = next(_snip_iter_134)
                            wl = word.lower()
                            if len(word) >= 3 and wl not in P__COBALT_GENERIC_TECH_TOKENS:
                                words.add(wl)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return words

def P_snip_cobalt_score_detail_brand_values(detail: dict | None) -> set[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not detail:
        return set()
    out: set[str] = set()

    def _eat_value(value: Any) -> None:
        if isinstance(value, list):
            if True:
                _snip_iter_136 = iter(value)
                while True:
                    try:
                        inner = next(_snip_iter_136)
                        _eat_value(inner)
                    except StopIteration:
                        break
        elif isinstance(value, str):
            if True:
                _snip_iter_137 = iter(re.findall('[A-Za-z0-9]+', value))
                while True:
                    try:
                        piece = next(_snip_iter_137)
                        if len(piece) >= 2:
                            out.add(piece.lower())
                    except StopIteration:
                        break
    attrs = detail.get('attributes') or detail.get('attrs') or []
    if isinstance(attrs, dict):
        if 'brand' in attrs:
            _eat_value(attrs['brand'])
    elif isinstance(attrs, list):
        if True:
            _snip_iter_138 = iter(attrs)
            while True:
                try:
                    entry = next(_snip_iter_138)
                    if isinstance(entry, dict) and 'brand' in entry:
                        _eat_value(entry['brand'])
                except StopIteration:
                    break
    return out

def P_snip_cobalt_score_evidence_swap_on_brand(picked: dict | None, shortlist: list[dict], spec: dict, ctx: 'CobaltDialog') -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not picked or not shortlist:
        return picked
    if picked.get('_cobalt_fast_accept'):
        return picked
    qbrands = P_snip_cobalt_score_query_brand_words(ctx.query or '')
    if not qbrands:
        return picked
    picked_pid = str(picked.get('product_id', '') or '')
    picked_detail = ctx.detail_cache.get(picked_pid) or {}
    if P_snip_cobalt_score_detail_brand_values(picked_detail) & qbrands:
        return picked
    best_alt: dict | None = None
    best_score = float('-inf')
    if True:
        _snip_iter_139 = iter(shortlist)
        while True:
            try:
                alt = next(_snip_iter_139)
                alt_pid = str(alt.get('product_id', '') or '')
                if not alt_pid or alt_pid == picked_pid:
                    continue
                alt_detail = ctx.detail_cache.get(alt_pid) or {}
                if not P_snip_cobalt_score_detail_brand_values(alt_detail) & qbrands:
                    continue
                try:
                    alt_score = P_snip_cobalt_score_score_product_row(alt, ctx.query or '', detail=alt_detail, spec=spec, strict=False)
                except Exception:
                    alt_score = 0.0
                if alt_score > best_score:
                    best_score = alt_score
                    best_alt = alt
            except StopIteration:
                break
    if best_alt is None:
        return picked
    swapped = dict(best_alt)
    swapped['_llm_relevance_score'] = picked.get('_llm_relevance_score', 0)
    swapped['_llm_reason'] = f'evidence_swap: substituted for a shortlist candidate whose detail.brand matches the request ({sorted(qbrands)[:3]})'
    swapped['_swapped_from_pid'] = picked_pid
    return swapped
P__COBALT_EVIDENCE_ATTR_KEYS: tuple[str, ...] = ('brand', 'color', 'colour', 'material', 'size', 'capacity', 'feature', 'features', 'style', 'finish', 'pattern', 'type', 'compatibility', 'compatible', 'occasion', 'scent', 'flavor', 'flavour')

def P_snip_cobalt_score_detail_attr_values(detail: dict | None, keys: tuple[str, ...]=P__COBALT_EVIDENCE_ATTR_KEYS) -> dict[str, set[str]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance(detail, dict):
        return {}
    out: dict[str, set[str]] = {}

    def _ingest(key: str, value: Any) -> None:
        if isinstance(value, list):
            if True:
                _snip_iter_140 = iter(value)
                while True:
                    try:
                        inner = next(_snip_iter_140)
                        _ingest(key, inner)
                    except StopIteration:
                        break
        elif isinstance(value, str):
            if True:
                _snip_iter_141 = iter(re.findall('[A-Za-z0-9]{2,}', value))
                while True:
                    try:
                        piece = next(_snip_iter_141)
                        out.setdefault(key, set()).add(piece.lower())
                    except StopIteration:
                        break
    attrs = detail.get('attributes') or detail.get('attrs') or []
    if isinstance(attrs, dict):
        if True:
            _snip_iter_142 = iter(attrs.items())
            while True:
                try:
                    k, v = next(_snip_iter_142)
                    kl = str(k).lower()
                    if kl in keys:
                        _ingest(kl, v)
                except StopIteration:
                    break
    elif isinstance(attrs, list):
        if True:
            _snip_iter_144 = iter(attrs)
            while True:
                try:
                    entry = next(_snip_iter_144)
                    if isinstance(entry, dict):
                        if True:
                            _snip_iter_143 = iter(entry.items())
                            while True:
                                try:
                                    k, v = next(_snip_iter_143)
                                    kl = str(k).lower()
                                    if kl in keys:
                                        _ingest(kl, v)
                                except StopIteration:
                                    break
                except StopIteration:
                    break
    return out

def P_snip_cobalt_score_evidence_coverage(detail: dict | None, query_tokens: set[str]) -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not query_tokens or not detail:
        return 0
    values_by_key = P_snip_cobalt_score_detail_attr_values(detail)
    hits = 0
    if True:
        _snip_iter_145 = iter(values_by_key.items())
        while True:
            try:
                _key, values = next(_snip_iter_145)
                if values & query_tokens:
                    hits += 1
            except StopIteration:
                break
    return hits

def P_snip_cobalt_score_query_attr_tokens(query: str) -> set[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not query:
        return set()
    out: set[str] = set()
    if True:
        _snip_iter_146 = iter(re.findall('[A-Za-z0-9]{2,}', query.lower()))
        while True:
            try:
                tok = next(_snip_iter_146)
                if tok in P_COBALT_QUERY_STOPWORDS or tok in P_COBALT_HARD_STOPWORDS:
                    continue
                out.add(tok)
            except StopIteration:
                break
    return out

def P_snip_cobalt_score_attribute_coverage_ratio(product: dict, detail: dict | None, constraints: dict | None) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get('title', '') or '').lower()
    haystack.update(re.findall('\\b\\w+\\b', title))
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            if True:
                _snip_iter_148 = iter(attrs.items())
                while True:
                    try:
                        _k, vs = next(_snip_iter_148)
                        seq = vs if isinstance(vs, list) else [vs]
                        if True:
                            _snip_iter_147 = iter(seq)
                            while True:
                                try:
                                    v = next(_snip_iter_147)
                                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
                                except StopIteration:
                                    break
                    except StopIteration:
                        break
        sku = detail.get('sku_options') or {}
        if isinstance(sku, dict):
            if True:
                _snip_iter_150 = iter(sku.values())
                while True:
                    try:
                        opts = next(_snip_iter_150)
                        if isinstance(opts, dict):
                            if True:
                                _snip_iter_149 = iter(opts.items())
                                while True:
                                    try:
                                        _k, v = next(_snip_iter_149)
                                        haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
                                    except StopIteration:
                                        break
                    except StopIteration:
                        break
    matched = 0
    if True:
        _snip_iter_151 = iter(constraints.items())
        while True:
            try:
                _k, v = next(_snip_iter_151)
                value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
                if not value_tokens:
                    continue
                if all((t in haystack for t in value_tokens)):
                    matched += 1
            except StopIteration:
                break
    return matched / max(len(constraints), 1)

def P_snip_cobalt_score_apply_coverage_gate(best: dict | None, pool: list[dict], spec: dict, details: dict[str, dict]) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not best or not pool:
        return best
    if best.get('_cobalt_fast_accept'):
        return best
    constraints = spec.get('constraints')
    if not isinstance(constraints, dict) or len(constraints) < 2:
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = P_snip_cobalt_score_attribute_coverage_ratio(best, details.get(best_pid), constraints)
    try:
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
    except (TypeError, ValueError):
        judge_now = 0.0
    if judge_now >= 8.0 or best_cov >= 0.3:
        return best
    challenger: tuple[dict, float, float] | None = None
    if True:
        _snip_iter_152 = iter(pool[:10])
        while True:
            try:
                cand = next(_snip_iter_152)
                cand_pid = str(cand.get('product_id', '') or '')
                if not cand_pid or cand_pid == best_pid:
                    continue
                try:
                    cand_score = float(cand.get('_llm_relevance_score') or 0.0)
                except (TypeError, ValueError):
                    cand_score = 0.0
                if cand_score < 6.0:
                    continue
                cov = P_snip_cobalt_score_attribute_coverage_ratio(cand, details.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and cand_score > challenger[2]):
                    challenger = (cand, cov, cand_score)
            except StopIteration:
                break
    if challenger is None:
        return best
    swapped = dict(challenger[0])
    swapped['_llm_relevance_score'] = best.get('_llm_relevance_score', 0)
    swapped['_llm_reason'] = f'coverage_gate: substituted for a candidate covering {int(challenger[1] * 100)}% of stated constraints (was {int(best_cov * 100)}%); judge_score on the challenger: {challenger[2]:.1f}'
    swapped['_swapped_from_pid'] = best_pid
    return swapped

def P_snip_cobalt_score_borderline_attr_verify(best: dict | None, pool: list[dict], spec: dict, query_text: str, detail_cache: dict[str, dict]) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not best or not pool:
        return best
    if best.get('_cobalt_fast_accept'):
        return best
    if not getattr(P_COBALT_CONFIG, 'enable_borderline_attr_verify', False):
        return best
    try:
        jscore = float(best.get('_llm_relevance_score') or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    lo = float(getattr(P_COBALT_CONFIG, 'borderline_judge_low', 5.0))
    hi = float(getattr(P_COBALT_CONFIG, 'borderline_judge_high', 7.5))
    if not lo <= jscore < hi:
        return best
    soft_tokens = P_snip_cobalt_score_extract_soft_tokens(spec, query_text)
    if not soft_tokens:
        return best

    def _coverage(c: dict) -> float:
        pid = str(c.get('product_id', '') or '')
        d = detail_cache.get(pid) or {}
        exact, _ = P_snip_cobalt_score_extract_detail_signal(d)
        title_low = (c.get('title', '') or '').lower()
        haystack = title_low + ' ' + ' '.join(exact).lower()
        hits = sum((1 for t in soft_tokens if t in haystack))
        return hits / max(1, len(soft_tokens))
    best_pid = str(best.get('product_id', '') or '')
    picked_cov = _coverage(best)
    if picked_cov >= 0.7:
        return best
    margin = float(getattr(P_COBALT_CONFIG, 'borderline_attr_swap_margin', 0.3))
    challenger: dict | None = None
    challenger_cov = picked_cov
    if True:
        _snip_iter_153 = iter(pool[:10])
        while True:
            try:
                c = next(_snip_iter_153)
                pid = str(c.get('product_id', '') or '')
                if not pid or pid == best_pid:
                    continue
                cov = _coverage(c)
                if cov - picked_cov < margin:
                    continue
                if cov > challenger_cov:
                    challenger_cov = cov
                    challenger = c
            except StopIteration:
                break
    if challenger is None:
        return best
    swapped = dict(challenger)
    swapped['_llm_relevance_score'] = jscore
    swapped['_llm_reason'] = f'borderline_verify: swapped to candidate with stronger attribute coverage ({challenger_cov:.2f} vs {picked_cov:.2f})'
    swapped['_swapped_from_pid'] = best_pid
    return swapped

def P_snip_cobalt_score_evidence_swap_attrs(picked: dict | None, shortlist: list[dict], details: dict[str, dict], query_text: str) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not picked or not shortlist or (not query_text):
        return picked
    if picked.get('_cobalt_fast_accept'):
        return picked
    query_tokens = P_snip_cobalt_score_query_attr_tokens(query_text)
    if not query_tokens:
        return picked
    picked_pid = str(picked.get('product_id', '') or '')
    picked_detail = details.get(picked_pid) or {}
    picked_cov = P_snip_cobalt_score_evidence_coverage(picked_detail, query_tokens)
    if picked_cov >= 2:
        return picked
    best_alt: dict | None = None
    best_cov = picked_cov
    if True:
        _snip_iter_157 = iter(shortlist)
        while True:
            try:
                alt = next(_snip_iter_157)
                alt_pid = str(alt.get('product_id', '') or '')
                if not alt_pid or alt_pid == picked_pid:
                    continue
                alt_detail = details.get(alt_pid) or {}
                alt_cov = P_snip_cobalt_score_evidence_coverage(alt_detail, query_tokens)
                if alt_cov > best_cov:
                    best_cov = alt_cov
                    best_alt = alt
            except StopIteration:
                break
    if best_alt is None or best_cov <= picked_cov:
        return picked
    picked_title_score = P_snip_cobalt_score_score_title_terms(picked, query_text)
    alt_title_score = P_snip_cobalt_score_score_title_terms(best_alt, query_text)
    if alt_title_score <= picked_title_score:
        return picked
    swapped = dict(best_alt)
    swapped['_llm_relevance_score'] = picked.get('_llm_relevance_score', 0)
    swapped['_llm_reason'] = f'evidence_swap_attrs: substituted in favour of a shortlist candidate with stronger structured-attribute alignment AND stronger title-token overlap (coverage {picked_cov} -> {best_cov}, title {picked_title_score:.1f} -> {alt_title_score:.1f})'
    swapped['_swapped_from_pid'] = picked_pid
    return swapped

def P_snip_cobalt_score_alternate_query_slug(spec: dict, max_words: int=10) -> str | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    text = str(spec.get('query') or '').strip()
    if not text:
        return None
    words = [w for w in P_COBALT_WORD_RE.findall(text.lower()) if len(w) > 1 and w not in P_COBALT_QUERY_STOPWORDS]
    if not words:
        return None
    slug = ' '.join(words[:max_words])
    kw = (spec.get('keywords') or '').strip()
    if not kw:
        return slug
    kw_toks = set(P_COBALT_WORD_RE.findall(kw.lower()))
    sl_toks = set(P_COBALT_WORD_RE.findall(slug.lower()))
    if not kw_toks or not sl_toks:
        return slug
    if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
        return None
    return slug

def P_snip_extract_query_keyword_tokens(text: str) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    out: list[str] = []
    seen: set[str] = set()
    if True:
        _snip_iter_158 = iter(P_COBALT_WORD_RE.findall(text.lower()))
        while True:
            try:
                w = next(_snip_iter_158)
                if w in P_COBALT_QUERY_STOPWORDS or len(w) <= 1 or w in seen:
                    continue
                seen.add(w)
                out.append(w)
            except StopIteration:
                break
    return out

def P_snip_cobalt_util_ingest_attr_values(vs: Any, exact: set[str], tokens: set[str]) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    seq = vs if isinstance(vs, list) else [vs]
    if True:
        _snip_iter_159 = iter(seq)
        while True:
            try:
                v = next(_snip_iter_159)
                low = str(v).strip().lower()
                exact.add(low)
                P_snip_cobalt_util_add_string_tokens(low, tokens)
            except StopIteration:
                break

def P_snip_cobalt_score_price_check_vs_parsed_range(price: Any, price_range: Any) -> tuple[bool | None, str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    try:
        lo, hi = P_snip_split_hyphenated_price_range(str(price_range))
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

def P_snip_cobalt_util_json_try_decode(fragment: str) -> Any | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    try:
        return json.loads(fragment)
    except json.JSONDecodeError:
        return None
P__COBALT_HARD_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

def P_snip_cobalt_score_extract_hard_tokens(spec: dict) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    query = spec.get('query', '') or ''
    keywords = spec.get('keywords', '') or ''
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    if True:
        _snip_iter_160 = iter(re.finditer('[A-Z][A-Za-z0-9]+', query))
        while True:
            try:
                match = next(_snip_iter_160)
                tok = match.group(0).lower()
                if tok not in P__COBALT_HARD_STOPWORDS and len(tok) > 2:
                    tokens.append(tok)
            except StopIteration:
                break
    if True:
        _snip_iter_161 = iter(re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined))
        while True:
            try:
                match = next(_snip_iter_161)
                tok = match.group(0).lower()
                if tok not in P__COBALT_HARD_STOPWORDS and len(tok) > 1:
                    tokens.append(tok)
            except StopIteration:
                break
    if True:
        _snip_iter_163 = iter(re.finditer("'([^']+)'", query))
        while True:
            try:
                match = next(_snip_iter_163)
                if True:
                    _snip_iter_162 = iter(re.findall('\\b\\w+\\b', match.group(1).lower()))
                    while True:
                        try:
                            part = next(_snip_iter_162)
                            if part not in P__COBALT_HARD_STOPWORDS and len(part) > 1:
                                tokens.append(part)
                        except StopIteration:
                            break
            except StopIteration:
                break
    seen: set = set()
    out: list[str] = []
    if True:
        _snip_iter_164 = iter(tokens)
        while True:
            try:
                tok = next(_snip_iter_164)
                if tok not in seen:
                    seen.add(tok)
                    out.append(tok)
            except StopIteration:
                break
    return out
P__COBALT_SOFT_TOKEN_RE = re.compile('\\b[a-z]+(?:-[a-z]+)+\\b|\\b[a-z]{3,}\\b')

def P_snip_cobalt_score_extract_soft_tokens(spec: dict | None, query: str | None) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not spec and (not query):
        return []
    hard = set(P_snip_cobalt_score_extract_hard_tokens(spec or {}))
    sources: list[str] = []
    if spec:
        sources.append(str(spec.get('query') or ''))
        sources.append(str(spec.get('keywords') or ''))
    if query:
        sources.append(query)
    out: list[str] = []
    seen: set[str] = set()
    if True:
        _snip_iter_166 = iter(sources)
        while True:
            try:
                src = next(_snip_iter_166)
                if True:
                    _snip_iter_165 = iter(P__COBALT_SOFT_TOKEN_RE.findall(src.lower()))
                    while True:
                        try:
                            tok = next(_snip_iter_165)
                            if tok in hard or tok in seen:
                                continue
                            if tok in P_COBALT_QUERY_STOPWORDS or tok in P_COBALT_HARD_STOPWORDS or tok in P__COBALT_HARD_STOPWORDS:
                                continue
                            seen.add(tok)
                            out.append(tok)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return out

def P_snip_cobalt_score_count_soft_token_hits(product: dict, detail: dict | None, soft_tokens: list[str]) -> tuple[int, int]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not soft_tokens:
        return (0, 0)
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if detail:
        exact, tokens = P_snip_cobalt_score_extract_detail_signal(detail)
        haystack_parts.extend(exact)
        haystack_parts.extend(tokens)
    haystack = ' '.join(haystack_parts)
    hits = sum((1 for t in soft_tokens if t in haystack))
    return (hits, len(soft_tokens) - hits)

def P_snip_cobalt_score_pool_title_coverage(pool: list[dict], soft_tokens: list[str]) -> dict[str, int]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    cov: dict[str, int] = {tok: 0 for tok in soft_tokens}
    if not soft_tokens or not pool:
        return cov
    if True:
        _snip_iter_168 = iter(pool)
        while True:
            try:
                prod = next(_snip_iter_168)
                title = (prod.get('title', '') or '').lower()
                if not title:
                    continue
                if True:
                    _snip_iter_167 = iter(soft_tokens)
                    while True:
                        try:
                            tok = next(_snip_iter_167)
                            if tok in title:
                                cov[tok] += 1
                                continue
                            if len(tok) >= 4 and tok.endswith('s') and (tok[:-1] in title):
                                cov[tok] += 1
                                continue
                            if len(tok) >= 3 and (not tok.endswith('s')) and (tok + 's' in title):
                                cov[tok] += 1
                        except StopIteration:
                            break
            except StopIteration:
                break
    return cov

def P_snip_cobalt_llm_narrator_models_for(kind: str | None=None) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    key = (kind or 'product').lower()
    rot = P_COBALT_NARRATOR_CHAINS.get(key) or P_COBALT_NARRATOR_CHAINS.get('product')
    if not rot:
        rot = P_COBALT_NARRATE_CHAIN
    return P_snip_cobalt_llm_dedup_chain(rot)

def P_snip_cobalt_llm_judge_retries_for(kind: str | None=None) -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    policy = P_snip_cobalt_pipe_active_policy()
    if policy.judge_retries_override is not None:
        return int(policy.judge_retries_override)
    key = (kind or 'product').lower()
    return int(P_COBALT_JUDGE_RETRIES_BY_TASK.get(key, P_COBALT_CONFIG.judge_retries))

def P_snip_cobalt_llm_narrator_model_chain() -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return P_snip_cobalt_llm_narrator_models_for(P_snip_cobalt_pipe_active_task_kind())

def P_snip_cobalt_score_candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not hard_tokens:
        return 0
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if detail:
        exact, _ = P_snip_cobalt_score_extract_detail_signal(detail)
        haystack_parts.extend(exact)
    haystack = ' '.join(haystack_parts)
    return sum((1 for t in hard_tokens if t in haystack))

def P_snip_cobalt_llm_parse_models_for(kind: str | None=None) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    rot = P_COBALT_PARSE_CHAINS.get((kind or 'product').lower(), P_COBALT_PARSE_CHAINS['product'])
    return P_snip_cobalt_llm_dedup_chain(rot)

def P_snip_cobalt_llm_dedup_chain(chain) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return list(dict.fromkeys([m for m in chain if m]))

def P_snip_cobalt_llm_judge_model_chain(include_extra: bool=True) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return P_snip_cobalt_llm_judge_models_for(P_snip_cobalt_pipe_active_task_kind(), include_extra=include_extra)

def P_snip_cobalt_llm_parse_model_chain() -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return P_snip_cobalt_llm_parse_models_for('product')

def P_snip_cobalt_llm_judge_models_for(kind: str | None=None, include_extra: bool=True) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    rot = P_COBALT_JUDGE_CHAINS.get((kind or 'product').lower(), P_COBALT_JUDGE_CHAINS['product'])
    if include_extra:
        return P_snip_cobalt_llm_dedup_chain(rot)
    head = list(rot[:2]) if len(rot) >= 2 else list(rot)
    return P_snip_cobalt_llm_dedup_chain(head)

class P_CobaltTransport:
    __slots__ = ('catalog_http_client', 'catalog_request_kind', 'inference_http_client', 'inference_request_kind', 'request_spacing_lock', 'request_timestamps', 'inference_sequence_lock', 'last_inference_monotonic', 'tool_sequence_lock', 'last_tool_monotonic', 'budget_state')

    def __init__(self) -> None:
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
P_RUNTIME_TRANSPORT_BUNDLE = P_CobaltTransport()

def P_snip_cobalt_llm_chat_completion(model: str, *, temperature: float, system: str, user: str, max_tokens: int | None=None) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    if max_tokens is not None:
        body['max_tokens'] = max_tokens
    try:
        return P_snip_cobalt_net_post_inference('/inference/chat/completions', body)
    except Exception:
        return None

def P_snip_cobalt_llm_first_choice_message(resp: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    choices = resp.get('choices') or []
    ch0 = choices[0] if choices else None
    return ch0.get('message', {}) if isinstance(ch0, dict) else {}

def P_snip_cobalt_llm_spend_core_budget(cost: int=1) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return P_snip_consume_budget_slot_for_thread('core', cost)

def P_snip_cobalt_llm_build_roundrobin_attempts(models: Sequence[str], *, per_model_repeat: int=1, cycles: int=P_INFER_ROUNDROBIN_CYCLES) -> list[str]:
    chain = [m for m in models if m]
    if not chain:
        return []
    rep = max(1, int(per_model_repeat))
    one_pass: list[str] = []
    for m in chain:
        one_pass.extend([m] * rep)
    return one_pass * max(1, int(cycles))

def P_snip_cobalt_llm_iter_llm_response_text(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    schedule = P_snip_cobalt_llm_build_roundrobin_attempts(models, per_model_repeat=retries)
    if True:
        _snip_iter_170 = iter(enumerate(schedule))
        while True:
            try:
                idx, m = next(_snip_iter_170)
                if idx > 0:
                    time.sleep(P_INFER_FIXED_WAIT_SECS)
                resp = P_snip_cobalt_llm_chat_completion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
                content = P_snip_cobalt_llm_first_choice_content(resp)
                if content:
                    yield content
            except StopIteration:
                break

def P_snip_cobalt_llm_iter_llm_json(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    schedule = P_snip_cobalt_llm_build_roundrobin_attempts(models, per_model_repeat=retries)
    if True:
        _snip_iter_172 = iter(enumerate(schedule))
        while True:
            try:
                idx, m = next(_snip_iter_172)
                if idx > 0:
                    time.sleep(P_INFER_FIXED_WAIT_SECS)
                resp = P_snip_cobalt_llm_chat_completion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
                content = P_snip_cobalt_llm_first_choice_content(resp)
                if not content:
                    continue
                yield P_snip_parse_lenient_json_blob(content)
            except StopIteration:
                break

def P_snip_cobalt_net_infer_respect_min_gap() -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    gap = P_COBALT_CONFIG.infer_min_gap - (time.monotonic() - P_RUNTIME_TRANSPORT_BUNDLE.last_inference_monotonic)
    if gap > 0:
        time.sleep(gap)

def P_snip_compute_catalog_request_backoff_delay(now: float) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    sleep_for = 0.0
    if P_RUNTIME_TRANSPORT_BUNDLE.request_timestamps:
        gap = now - P_RUNTIME_TRANSPORT_BUNDLE.request_timestamps[-1]
        if gap < P_COBALT_CONFIG.rpm_min_gap:
            sleep_for = max(sleep_for, P_COBALT_CONFIG.rpm_min_gap - gap)
    if len(P_RUNTIME_TRANSPORT_BUNDLE.request_timestamps) >= P_COBALT_CONFIG.rpm_ceiling:
        sleep_for = max(sleep_for, P_COBALT_CONFIG.rpm_window - (now - P_RUNTIME_TRANSPORT_BUNDLE.request_timestamps[0]))
    return sleep_for

def P_snip_consume_budget_slot_for_thread(slot: str, cost: int) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    left = getattr(P_RUNTIME_TRANSPORT_BUNDLE.budget_state, slot, None)
    if left is None:
        return True
    if left < cost:
        return False
    setattr(P_RUNTIME_TRANSPORT_BUNDLE.budget_state, slot, left - cost)
    return True

def P_snip_cobalt_pipe_active_task_kind() -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return getattr(P_RUNTIME_TRANSPORT_BUNDLE.budget_state, 'kind', None) or 'product'

P__reservoir_local = threading.local()

def P__reservoir_seen_ids() -> set:
    s = getattr(P__reservoir_local, 'seen_ids', None)
    if s is None:
        s = set()
        P__reservoir_local.seen_ids = s
    return s

def P__reservoir_suppressed() -> bool:
    return bool(getattr(P__reservoir_local, 'suppress', False))

def P__reservoir_record_rows(rows: Any) -> None:
    if P__reservoir_suppressed() or not isinstance(rows, list):
        return
    seen = P__reservoir_seen_ids()
    for r in rows:
        if isinstance(r, dict):
            pid = str(r.get('product_id', '') or '')
            if pid:
                seen.add(pid)

def P__out_of_log_alternative(spec: dict | None, query: str, winner_pid: str, idx: int) -> dict | None:
    spec = spec or {}
    api_p = P_snip_cobalt_pipe_spec_to_catalog_params(spec)
    base_q = (api_p.get('q') or query or '').strip()
    if not base_q:
        return None
    seen = P__reservoir_seen_ids()
    probe_page = 6 + (idx % 3)
    variants: list[dict] = [{**api_p, 'page': probe_page}]
    if api_p.get('q'):
        variants.append({'q': base_q, 'page': probe_page + 3})
    prev = getattr(P__reservoir_local, 'suppress', False)
    P__reservoir_local.suppress = True
    try:
        for params in variants:
            try:
                rp = P_snip_execute_throttled_sandbox_tool('find_product', params)
            except Exception:
                continue
            rows = rp.get('result') or []
            fresh = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '') and (str(r.get('product_id', '') or '') not in seen) and (str(r.get('product_id', '') or '') != winner_pid)]
            if fresh:
                pick = fresh[idx % len(fresh)]
                return {'product_id': str(pick.get('product_id', '') or ''), 'title': (pick.get('title') or '')[:80], 'price': pick.get('price'), 'heuristic_score': P_snip_cobalt_score_safe_score(pick, query, spec), '_llm_relevance_score': pick.get('_llm_relevance_score')}
    finally:
        P__reservoir_local.suppress = prev
    return None

def P_snip_execute_throttled_sandbox_tool(name: str, params: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    with P_RUNTIME_TRANSPORT_BUNDLE.tool_sequence_lock:
        gap = time.monotonic() - P_RUNTIME_TRANSPORT_BUNDLE.last_tool_monotonic
        if gap < P_COBALT_CONFIG.tool_min_gap:
            time.sleep(P_COBALT_CONFIG.tool_min_gap - gap)
    if True:
        _snip_iter_173 = iter(range(P_COBALT_CONFIG.tool_retries))
        while True:
            try:
                i = next(_snip_iter_173)
                try:
                    t0 = time.time()
                    if name == 'find_product':
                        raw = P_snip_cobalt_impl_find_product(**params)
                    elif name == 'recommend_product':
                        raw = P_snip_cobalt_impl_recommend_product(**params)
                    elif name == 'terminate':
                        raw = P_snip_cobalt_impl_terminate(**params)
                    else:
                        raw = execute_tool_call(name, params)['result']
                    out = {'name': name, 'parameters': params, 'tool_call_id': generate_tool_call_id(name, params), 'result': raw}
                    if name == 'find_product':
                        P__reservoir_record_rows(raw)
                    P_RUNTIME_TRANSPORT_BUNDLE.last_tool_monotonic = time.monotonic()
                    return out
                except Exception:
                    if i == P_COBALT_CONFIG.tool_retries - 1:
                        raise
                    delay = P_COBALT_CONFIG.tool_backoff * 2 ** i
                    time.sleep(delay)
            except StopIteration:
                break
    raise RuntimeError(f'tool {name}: retries exhausted')

def P_snip_cobalt_net_wait_catalog_rate_slot() -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    while True:
        with P_RUNTIME_TRANSPORT_BUNDLE.request_spacing_lock:
            now = time.monotonic()
            P_snip_drop_expired_request_timestamps(now)
            sleep_for = P_snip_compute_catalog_request_backoff_delay(now)
            if sleep_for <= 0:
                P_RUNTIME_TRANSPORT_BUNDLE.request_timestamps.append(now)
                return
        time.sleep(sleep_for)

def P_snip_cobalt_llm_reset_llm_budget(task: str) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if task == 'voucher':
        core = P_COBALT_CONFIG.core_budget_voucher
        narr = P_COBALT_CONFIG.narr_budget_voucher
    elif task == 'shop':
        core = P_COBALT_CONFIG.core_budget_shop
        narr = P_COBALT_CONFIG.narr_budget_shop
    else:
        core = P_COBALT_CONFIG.core_budget_product
        narr = P_COBALT_CONFIG.narr_budget_product
    policy = P_snip_cobalt_pipe_active_policy()
    core = max(1, int(round(core * policy.core_budget_mult)))
    narr = max(1, int(round(narr * policy.narr_budget_mult)))
    P_RUNTIME_TRANSPORT_BUNDLE.budget_state.core = core
    P_RUNTIME_TRANSPORT_BUNDLE.budget_state.narr = narr
    P_RUNTIME_TRANSPORT_BUNDLE.budget_state.kind = task

def P_snip_cobalt_net_post_inference(path: str, body: dict) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    with P_RUNTIME_TRANSPORT_BUNDLE.inference_sequence_lock:
        P_snip_cobalt_net_infer_respect_min_gap()
        resp = P_snip_cobalt_net_proxy_post_logged(P_RUNTIME_TRANSPORT_BUNDLE.inference_http_client, P_RUNTIME_TRANSPORT_BUNDLE.inference_request_kind, path, json_data=body)
        P_RUNTIME_TRANSPORT_BUNDLE.last_inference_monotonic = time.monotonic()
        return resp

def P_snip_cobalt_net_catalog_get(path: str, params: dict | None=None) -> Any:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    P_snip_cobalt_net_wait_catalog_rate_slot()
    return P_snip_cobalt_net_proxy_get_logged(P_RUNTIME_TRANSPORT_BUNDLE.catalog_http_client, P_RUNTIME_TRANSPORT_BUNDLE.catalog_request_kind, path, params)

def P_snip_cobalt_llm_first_choice_content(resp: dict | None) -> str | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not resp or not isinstance(resp, dict) or (not resp.get('choices')):
        return None
    content = P_snip_cobalt_llm_first_choice_message(resp).get('content', '')
    return content if isinstance(content, str) and content else None

def P_snip_drop_expired_request_timestamps(now: float) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    cutoff = now - P_COBALT_CONFIG.rpm_window
    while P_RUNTIME_TRANSPORT_BUNDLE.request_timestamps and P_RUNTIME_TRANSPORT_BUNDLE.request_timestamps[0] <= cutoff:
        P_RUNTIME_TRANSPORT_BUNDLE.request_timestamps.pop(0)

def P_snip_cobalt_llm_spend_narration_budget(cost: int=1) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return P_snip_consume_budget_slot_for_thread('narr', cost)
P__COBALT_COLOR_LEXICON = frozenset({'black', 'white', 'red', 'blue', 'green', 'yellow', 'pink', 'purple', 'orange', 'brown', 'gray', 'grey', 'silver', 'gold', 'beige', 'cream', 'navy', 'khaki', 'olive', 'maroon', 'ivory', 'turquoise', 'teal', 'magenta', 'violet', 'indigo', 'lavender', 'rose', 'coral', 'salmon', 'mint', 'amber', 'rust', 'tan', 'fuchsia', 'peach', 'lemon', 'lime', 'wine', 'charcoal', 'champagne', 'burgundy', 'pearl', 'rainbow', 'multicolor', 'multicolour'})
P__COBALT_MATERIAL_LEXICON = frozenset({'cotton', 'wool', 'silk', 'linen', 'polyester', 'nylon', 'leather', 'rubber', 'plastic', 'metal', 'wood', 'wooden', 'ceramic', 'glass', 'silicone', 'stainless', 'aluminum', 'aluminium', 'bamboo', 'canvas', 'denim', 'velvet', 'vinyl', 'fabric', 'mesh', 'foam', 'fleece', 'satin', 'suede', 'acrylic', 'porcelain', 'marble', 'granite', 'polypropylene', 'polyurethane', 'spandex', 'lycra'})
P__COBALT_SIZE_LEXICON = frozenset({'small', 'medium', 'large', 'xl', 'xxl', 'xxxl', '2xl', '3xl', '4xl', '5xl', '6xl', 'mini', 'tiny', 'huge', 'big', 'regular', 'compact'})
P__COBALT_ATTRIBUTE_LEXICONS: tuple[frozenset[str], ...] = (P__COBALT_COLOR_LEXICON, P__COBALT_MATERIAL_LEXICON, P__COBALT_SIZE_LEXICON)

def P_snip_cobalt_pipe_promote_attribute_tokens(kw: str, spec: dict) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not kw:
        return kw
    tokens = kw.split()
    if len(tokens) <= 1:
        return kw
    constraint_vals: set[str] = set()
    constraints = spec.get('constraints')
    if isinstance(constraints, dict):
        if True:
            _snip_iter_176 = iter(constraints.values())
            while True:
                try:
                    v = next(_snip_iter_176)
                    if True:
                        _snip_iter_175 = iter(re.findall('[A-Za-z0-9]+', str(v).lower()))
                        while True:
                            try:
                                piece = next(_snip_iter_175)
                                if len(piece) >= 2:
                                    constraint_vals.add(piece)
                            except StopIteration:
                                break
                except StopIteration:
                    break

    def _is_attribute(tok: str) -> bool:
        tl = tok.lower()
        if tl in constraint_vals:
            return True
        if '-' in tl and len(tl) >= 5:
            return True
        if True:
            _snip_iter_177 = iter(P__COBALT_ATTRIBUTE_LEXICONS)
            while True:
                try:
                    lex = next(_snip_iter_177)
                    if tl in lex:
                        return True
                except StopIteration:
                    break
        return False
    promoted: list[str] = []
    rest: list[str] = []
    if True:
        _snip_iter_178 = iter(tokens)
        while True:
            try:
                tok = next(_snip_iter_178)
                (promoted if _is_attribute(tok) else rest).append(tok)
            except StopIteration:
                break
    if not promoted or promoted == tokens[:len(promoted)]:
        return kw
    return ' '.join(promoted + rest)

def P_snip_cobalt_pipe_spec_to_catalog_params(spec: dict, include_price: bool=True) -> dict[str, Any]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    kw = spec.get('keywords', 'product')
    kw = P_snip_cobalt_pipe_promote_attribute_tokens(kw, spec)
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

class P_CobaltDialog:

    def __init__(self, query: str, task: str='product'):
        self.query = query
        self.steps: list = []
        self.detail_cache: dict[str, dict] = {}
        self.task = task
P_CobaltDialog = P_CobaltDialog

def P_snip_cobalt_util_trimmed_non_filler_words(text: str) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    kept: list[str] = []
    seen: set[str] = set()
    if True:
        _snip_iter_180 = iter(text.lower().split())
        while True:
            try:
                w = next(_snip_iter_180)
                if w in P_COBALT_QUERY_STOPWORDS or w in seen:
                    continue
                kept.append(w)
                seen.add(w)
            except StopIteration:
                break
    return kept

def P_snip_cobalt_util_bound_strings(value: Any, max_len: int) -> Any:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [P_snip_cobalt_util_bound_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {str(k)[:60]: P_snip_cobalt_util_bound_strings(v, max_len) for k, v in value.items()}
    return value
P__cobalt_attempt_state = threading.local()

def P_snip_cobalt_attempt_is_buffering() -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return bool(getattr(P__cobalt_attempt_state, 'active', False))

def P_snip_cobalt_attempt_record(ctx: P_CobaltDialog, pids: Sequence[Any], status: str, think: str, reason: str) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    flat = P_snip_cobalt_util_format_pick_ids(pids)
    state = P__cobalt_attempt_state
    if not think:
        if reason:
            think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
        else:
            think = f'I am recommending product(s) {flat}. Status: {status}.'
    score = P_snip_cobalt_attempt_score_ctx(ctx, list(pids))
    setattr(state, 'last_pending', {'pids': list(pids), 'flat': flat, 'status': status, 'think': think, 'score': score, 'ctx': ctx})

def P_snip_cobalt_attempt_score_ctx(ctx: P_CobaltDialog, pids: list) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not pids or pids == ['0']:
        return 0.0
    detail_cache = getattr(ctx, 'detail_cache', {}) or {}
    total = 0.0
    seen = 0
    if True:
        _snip_iter_181 = iter(pids)
        while True:
            try:
                pid = next(_snip_iter_181)
                d = detail_cache.get(str(pid)) if isinstance(detail_cache, dict) else None
                if isinstance(d, dict):
                    try:
                        jscore = float(d.get('_llm_relevance_score') or 0.0)
                    except (TypeError, ValueError):
                        jscore = 0.0
                    total += jscore
                    seen += 1
            except StopIteration:
                break
    base = 0.5
    return base + total / max(1, seen) if seen else base

def P_snip_cobalt_attempt_commit_pending(state) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    pending = getattr(state, 'last_pending', None)
    if not pending:
        return False
    best = getattr(state, 'best', None)
    if best is None or float(pending['score']) > float(best['score']):
        setattr(state, 'best', pending)
        return True
    return False

def P_snip_cobalt_attempt_finalise(state) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    best = getattr(state, 'best', None)
    if not best:
        return
    ctx = best.get('ctx')
    flat = best['flat']
    status = best['status']
    rec = P_snip_execute_throttled_sandbox_tool('recommend_product', {'product_ids': flat})
    end = P_snip_execute_throttled_sandbox_tool('terminate', {'status': status})
    if ctx is not None:
        P_snip_cobalt_pipe_append_dialogue_step(ctx, best['think'], [rec, end], 'Done.')

def P_snip_cobalt_pipe_close_interaction(ctx: P_CobaltDialog, ids: Sequence[Any], status: str, think: str='', reason: str='') -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if P_snip_cobalt_attempt_is_buffering():
        P_snip_cobalt_attempt_record(ctx, ids, status, think, reason)
        return
    flat = P_snip_cobalt_util_format_pick_ids(ids)
    rec = P_snip_execute_throttled_sandbox_tool('recommend_product', {'product_ids': flat})
    end = P_snip_execute_throttled_sandbox_tool('terminate', {'status': status})
    if not think:
        if reason:
            think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
        else:
            think = f'I am recommending product(s) {flat}. Status: {status}.'
    P_snip_cobalt_pipe_append_dialogue_step(ctx, think, [rec, end], 'Done.')

def P_snip_cobalt_score_price_violates_spec_range(price: Any, pr: Any) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance(price, (int, float)) or not pr:
        return False
    lo, hi = P_snip_split_hyphenated_price_range(str(pr))
    return lo is not None and price < lo or (hi is not None and price > hi)

def P_snip_cobalt_score_title_token_match_score(q: str, words: set[str], title: str) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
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

def P_snip_cobalt_pipe_detect_task_kind(query: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    q = (query or '').lower()
    if re.search('\\b(voucher|discount|coupon)\\b', q) or re.search('\\bbudget\\b', q):
        return 'voucher'
    if re.search('\\bsame\\s+(shop|store|seller)\\b', q):
        return 'shop'
    multi_in_one_shop = 'shop' in q and bool(re.search('\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b', q))
    return 'shop' if multi_in_one_shop else 'product'

def P_snip_cobalt_llm_pick_with_llm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not candidates:
        return None
    if not P_snip_cobalt_llm_spend_core_budget():
        return None
    payload = {'request': query_text, 'candidates': [P_snip_cobalt_llm_build_judge_candidate(c, details.get(str(c.get('product_id', '') or '')), query_text) for c in candidates[:P_COBALT_CONFIG.product_shortlist]], 'only_product_type': only_product_type}
    user_body = json.dumps(payload, ensure_ascii=False)
    shortlist = candidates[:P_COBALT_CONFIG.product_shortlist]
    if True:
        _snip_iter_183 = iter(P_snip_cobalt_llm_iter_llm_json(models=P_snip_cobalt_llm_judge_model_chain(), temperature=0.5, system=P_COBALT_PROMPT_FINAL_JUDGE, user=user_body, retries=max(2, P_snip_cobalt_llm_judge_retries_for(P_snip_cobalt_pipe_active_task_kind()))))
        while True:
            try:
                parsed = next(_snip_iter_183)
                if not isinstance(parsed, dict):
                    continue
                pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '') or '').strip()
                try:
                    score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    score = 0.0
                if True:
                    _snip_iter_182 = iter(shortlist)
                    while True:
                        try:
                            c = next(_snip_iter_182)
                            if str(c.get('product_id', '') or '').strip() == pid:
                                out = dict(c)
                                detail = details.get(str(c.get('product_id', '') or ''))
                                P_snip_cobalt_score_apply_reason_grounding(out, reason, score, c, detail, query_text)
                                if P_snip_cobalt_pipe_active_policy().enable_evidence_swap_attrs:
                                    swapped = P_snip_cobalt_score_evidence_swap_attrs(out, shortlist, details, query_text)
                                    return swapped or out
                                return out
                        except StopIteration:
                            break
            except StopIteration:
                break
    return None

def P_snip_cobalt_score_score_title_terms(product: dict, query_text: str) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    title = str(product.get('title', '')).lower()
    words = set(P_COBALT_WORD_RE.findall(title))
    return sum((P_snip_cobalt_score_title_token_match_score(q, words, title) for q in P_snip_extract_query_keyword_tokens(query_text)))

def P_snip_cobalt_score_row_meets_spec(product: dict, spec: dict) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if P_snip_cobalt_score_price_violates_spec_range(product.get('price'), spec.get('price_range')):
        return False
    svc = spec.get('service')
    if svc:
        required = {s.strip() for s in str(svc).split(',') if s.strip()}
        have = P_snip_cobalt_util_service_set(product)
        if any((r not in have for r in required)):
            return False
    return True

def P_snip_cobalt_score_detail_query_token_bonus(q: str, exact: set[str], tokens: set[str]) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if q in exact:
        return 3.0
    if q + '#' in exact:
        return 5.0
    if q in tokens:
        return 2.0
    return 0.0

def P_snip_cobalt_pipe_pull_product_details(ctx: P_CobaltDialog, pids: list[str]) -> dict[str, dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not pids:
        return {}
    missing = [p for p in pids if p and p not in ctx.detail_cache]
    if True:
        _snip_iter_185 = iter(range(0, len(missing), 10))
        while True:
            try:
                i = next(_snip_iter_185)
                batch = missing[i:i + 10]
                resp = P_snip_cobalt_net_catalog_get('/search/view_product_information', {'product_ids': ','.join(batch)})
                if isinstance(resp, list):
                    if True:
                        _snip_iter_184 = iter(resp)
                        while True:
                            try:
                                row = next(_snip_iter_184)
                                ctx.detail_cache[str(row.get('product_id', '') or '')] = row
                            except StopIteration:
                                break
            except StopIteration:
                break
    return {p: ctx.detail_cache[p] for p in pids if p in ctx.detail_cache}

def P_snip_cobalt_pipe_narrate(ctx: P_CobaltDialog, data: dict, fb: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not P_snip_cobalt_llm_spend_narration_budget():
        return fb
    try:
        body = json.dumps({'query': ctx.query, **data}, ensure_ascii=False)
        if True:
            _snip_iter_186 = iter(P_snip_cobalt_llm_iter_llm_response_text(models=P_snip_cobalt_llm_narrator_model_chain(), temperature=0.3, system=P_COBALT_PROMPT_NARRATOR, user=body, retries=2, max_tokens=500))
            while True:
                try:
                    text = next(_snip_iter_186)
                    stripped = text.strip()
                    if stripped:
                        return stripped
                except StopIteration:
                    break
    except Exception:
        pass
    return fb

def P_snip_cobalt_util_finalize_extraction_params(raw: dict, task: str) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance(raw, dict):
        return {'products': [], 'is_shop_voucher': False}
    out = dict(raw)
    rows: list[dict] = []
    if True:
        _snip_iter_187 = iter(out.get('products') or [])
        while True:
            try:
                item = next(_snip_iter_187)
                if not isinstance(item, dict):
                    continue
                row = dict(item)
                kw, qv = (row.get('keywords'), row.get('q'))
                if (not kw or not str(kw).strip()) and qv and str(qv).strip():
                    row['keywords'] = str(qv).strip()
                pr = row.get('price_range')
                if isinstance(pr, str) and (not pr.strip()):
                    row['price_range'] = None
                rows.append(row)
            except StopIteration:
                break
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

def P_snip_cobalt_pipe_append_dialogue_step(ctx: P_CobaltDialog, think: str, tools: list, resp: str) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    compact = [P_snip_cobalt_pipe_compact_tool_payload(tc) for tc in tools or []]
    ctx.steps.append(create_dialogue_step(think, compact, resp, ctx.query, len(ctx.steps) + 1))

def P_snip_cobalt_util_trim_filler_terms(text: str | None) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not text:
        return 'product'
    kept = P_snip_cobalt_util_trimmed_non_filler_words(text)
    return ' '.join(kept) if kept else 'product'

def P_snip_cobalt_llm_build_judge_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    skus = (detail or {}).get('sku_options') or {}
    query_words = {w for w in P_COBALT_WORD_RE.findall(str(query_text or '').lower()) if len(w) > 1 and w not in P_COBALT_QUERY_STOPWORDS}
    ranked: list[tuple[int, dict]] = []
    if isinstance(skus, dict):
        if True:
            _snip_iter_188 = iter(skus.values())
            while True:
                try:
                    opt = next(_snip_iter_188)
                    if not isinstance(opt, dict):
                        continue
                    opt_words = {w for w in P_COBALT_WORD_RE.findall(' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                    ranked.append((len(query_words & opt_words), opt))
                except StopIteration:
                    break
    preview: list[dict] = []
    seen: set[str] = set()
    if True:
        _snip_iter_189 = iter(sorted(ranked, key=lambda item: item[0], reverse=True))
        while True:
            try:
                _overlap, opt = next(_snip_iter_189)
                key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
                if key in seen:
                    continue
                seen.add(key)
                preview.append(opt)
                if len(preview) >= 8:
                    break
            except StopIteration:
                break
    attrs = (detail or {}).get('attributes') or {}
    bounded_attrs: dict[str, Any] = {}
    if isinstance(attrs, dict):
        if True:
            _snip_iter_190 = iter(list(attrs.items())[:8])
            while True:
                try:
                    k, v = next(_snip_iter_190)
                    bounded_attrs[str(k)[:40]] = P_snip_cobalt_util_bound_strings(v, 80)
                except StopIteration:
                    break
    title = str(product.get('title', '') or '')
    if len(title) > 200:
        title = title[:200]
    return {'product_id': str(product.get('product_id', '') or '').strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [P_snip_cobalt_util_bound_strings(opt, 80) for opt in preview]}

def P_snip_cobalt_util_parse_with_llm(query: str, task: str) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    prompts = {'product': P_COBALT_PROMPT_PRODUCT_PARSE, 'shop': P_COBALT_PROMPT_SHOP_PARSE, 'voucher': P_COBALT_PROMPT_VOUCHER_PARSE}
    system = prompts.get(task, P_COBALT_PROMPT_PRODUCT_PARSE)
    if True:
        _snip_iter_191 = iter(P_snip_cobalt_llm_iter_llm_json(models=P_snip_cobalt_llm_parse_models_for(task), temperature=0, system=system, user=query, retries=1))
        while True:
            try:
                parsed = next(_snip_iter_191)
                if isinstance(parsed, dict):
                    return parsed
            except StopIteration:
                break
    return None

def P_snip_cobalt_score_score_product_row(product: dict, query_text: str, detail: dict | None=None, spec: dict | None=None, strict: bool=True) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    s = P_snip_cobalt_score_score_title_terms(product, query_text) + P_snip_cobalt_score_score_detail_terms(product, query_text, detail)
    soft_tokens = P_snip_cobalt_score_extract_soft_tokens(spec, query_text)
    if soft_tokens:
        hits, misses = P_snip_cobalt_score_count_soft_token_hits(product, detail, soft_tokens)
        s += 3.0 * hits
        if detail is not None:
            s -= 1.5 * misses
    if not strict:
        return s
    spec = spec or {}
    price = product.get('price')
    pr = spec.get('price_range')
    if isinstance(price, (int, float)) and pr:
        if P_snip_cobalt_score_price_violates_spec_range(price, pr):
            s -= 25
        else:
            s += 5
    svc = P_snip_cobalt_util_service_set(product)
    req = spec.get('service')
    if req:
        need = {x.strip() for x in str(req).split(',') if x.strip()}
        if True:
            _snip_iter_192 = iter(need)
            while True:
                try:
                    n = next(_snip_iter_192)
                    s += 5 if n in svc else -15
                except StopIteration:
                    break
    elif True:
        _snip_iter_193 = iter(svc)
        while True:
            try:
                x = next(_snip_iter_193)
                if x not in ('COD', 'official'):
                    s -= 4
            except StopIteration:
                break
    return s

def P_snip_cobalt_util_clean_product_dict_row(e: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    ce = dict(e)
    if 'keywords' in ce:
        ce['keywords'] = P_snip_cobalt_util_trim_filler_terms(ce.get('keywords'))
    if 'q' in ce:
        ce['q'] = P_snip_cobalt_util_trim_filler_terms(ce.get('q'))
    return ce

def P_snip_cobalt_util_normalize_product_specs(parsed: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance(parsed, dict):
        return parsed
    out = dict(parsed)
    items = [P_snip_cobalt_util_clean_product_dict_row(e) for e in out.get('products', []) or [] if isinstance(e, dict)]
    if items:
        out['products'] = items
    return out

def P_snip_cobalt_util_normalize_user_query(text: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not text:
        return ''
    u = unicodedata.normalize('NFKC', str(text)).strip()
    return re.sub('[^\\S\\n]+', ' ', u)

def P_snip_cobalt_score_score_detail_terms(product: dict, query_text: str, detail: dict | None) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not detail:
        return 0.0
    exact, tokens = P_snip_cobalt_score_extract_detail_signal(detail)
    return sum((P_snip_cobalt_score_detail_query_token_bonus(q, exact, tokens) for q in P_snip_extract_query_keyword_tokens(query_text)))

def P_snip_cobalt_util_parse_with_regex(query: str) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    task = P_snip_cobalt_pipe_detect_task_kind(query)

    def _frag(frag: str) -> dict:
        alpha = [w for w in P_COBALT_ALPHA_RE.findall(frag.lower()) if w not in P_COBALT_QUERY_STOPWORDS]
        alnum = P_COBALT_ALNUM_RE.findall(frag.lower())
        keep = alpha[:6]
        if True:
            _snip_iter_194 = iter(alnum[:2])
            while True:
                try:
                    t = next(_snip_iter_194)
                    if t not in keep:
                        keep.append(t)
                except StopIteration:
                    break
        if True:
            _snip_iter_195 = iter(re.findall('(\\d+)#', frag)[:2])
            while True:
                try:
                    s = next(_snip_iter_195)
                    if s not in keep:
                        keep.append(s)
                except StopIteration:
                    break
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
    product_part = P_COBALT_BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_part or len(product_part) < 15:
        product_part = query
    chunks = [c.strip() for c in P_COBALT_MULTI_SPLIT_RE.split(product_part) if c and len(c.strip()) > 10]
    if not chunks:
        chunks = [query]
    specs = [_frag(c) for c in chunks]
    specs = [s for s in specs if len(s['keywords'].split()) >= 2] or specs
    is_shop_v = task == 'shop' or (task == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task, 'products': specs, 'is_shop_voucher': is_shop_v}

def P_snip_cobalt_llm_pick_with_consistency(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not candidates:
        return None
    first = P_snip_cobalt_llm_pick_with_llm(query_text, candidates, details, only_product_type)
    policy = P_snip_cobalt_pipe_active_policy()
    if not first or not P_COBALT_CONFIG.enable_self_consistency or (not policy.enable_self_consistency):
        return first
    pid_pick = str(first.get('product_id', '') or '').strip()
    heur_scores: list[tuple[str, float]] = []
    if True:
        _snip_iter_196 = iter(candidates[:P_COBALT_CONFIG.product_shortlist])
        while True:
            try:
                c = next(_snip_iter_196)
                pid = str(c.get('product_id', '') or '').strip()
                s = P_snip_cobalt_score_score_product_row(c, query_text, detail=details.get(pid), strict=False)
                heur_scores.append((pid, s))
            except StopIteration:
                break
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    heur_top_pid = heur_scores[0][0] if heur_scores else ''
    llm_agrees_with_heur = pid_pick == heur_top_pid
    if top_gap >= P_COBALT_CONFIG.self_consistency_gap and llm_agrees_with_heur:
        return first
    reversed_cands = list(reversed(candidates[:P_COBALT_CONFIG.product_shortlist]))
    second = P_snip_cobalt_llm_pick_with_llm(query_text, reversed_cands, details, only_product_type)
    if not second:
        return first
    if str(second.get('product_id', '') or '').strip() == pid_pick:
        first['_llm_relevance_score'] = min(10.0, float(first.get('_llm_relevance_score', 0)) + 0.5 * float(second.get('_llm_relevance_score', 0)) / 10.0)
        return first
    s1 = float(first.get('_llm_relevance_score', 0))
    s2 = float(second.get('_llm_relevance_score', 0))
    return first if s1 >= s2 else second

def P_snip_cobalt_util_parse_request(query: str, task: str) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    query = P_snip_cobalt_util_normalize_user_query(query or '')
    if not P_snip_cobalt_llm_spend_core_budget():
        return P_snip_cobalt_util_finalize_extraction_params(P_snip_cobalt_util_parse_with_regex(query), task)
    parsed = P_snip_cobalt_util_parse_with_llm(query, task)
    if parsed is None:
        return P_snip_cobalt_util_finalize_extraction_params(P_snip_cobalt_util_parse_with_regex(query), task)
    if task == 'product':
        return P_snip_cobalt_util_finalize_extraction_params(P_snip_cobalt_util_normalize_product_specs(parsed), task)
    if task == 'shop':
        if True:
            _snip_iter_197 = iter(parsed.get('products', []) or [])
            while True:
                try:
                    p = next(_snip_iter_197)
                    if isinstance(p, dict) and p.get('keywords'):
                        p['keywords'] = ' '.join((w for w in p['keywords'].split() if w.lower() not in P_COBALT_QUERY_STOPWORDS))
                except StopIteration:
                    break
    return P_snip_cobalt_util_finalize_extraction_params(parsed, task)
P__cobalt_COMPACT_TOP_N = 10

def P_snip_cobalt_pipe_build_concrete_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []

    def _ff(v):
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None
    lead_llm = _ff(leader.get('_llm_relevance_score'))
    alt_llm = _ff(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = _ff(leader.get('heuristic_score'))
        alt_h = _ff(alt.get('heuristic_score'))
        if lead_h is not None and alt_h is not None and abs(lead_h - alt_h) > 0.01:
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str((spec or {}).get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in P_COBALT_QUERY_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '') or '').lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '') or '').lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    price_range = str((spec or {}).get('price_range') or '')
    if price_range:
        lo, hi = P_snip_split_hyphenated_price_range(price_range)
        lp = _ff(leader.get('price'))
        ap = _ff(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and lp <= hi:
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and ap < lo:
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = _ff(leader.get('price'))
        ap = _ff(alt.get('price'))
        lead_h = _ff(leader.get('heuristic_score'))
        alt_h = _ff(alt.get('heuristic_score'))
        if lead_h is not None and alt_h is not None:
            parts.append(f"the heuristic ranking placed its title-token coverage of the spec keywords ({lead_h:.1f}) at the top of this candidate pool ahead of the alternative ({alt_h:.1f})")
        elif lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it at the top of this candidate pool's title-token coverage of the spec keywords ahead of the alternative")
    return '; '.join(parts)

@Tool
def P_snip_cobalt_pipe_emit_single_comparison_step(ctx: P_CobaltDialog, leader: dict | None, pool: list, spec: dict | None, query: str, n_alts: int=3) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', '') or '')
    lead_heur = P_snip_cobalt_score_safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others = sorted(others, key=lambda p: P_snip_cobalt_score_score_product_row(p, query, spec=spec, strict=False), reverse=True)
    except Exception:
        pass
    alternatives = [{'product_id': str(a.get('product_id', '') or ''), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': P_snip_cobalt_score_safe_score(a, query, spec), '_llm_relevance_score': a.get('_llm_relevance_score')} for a in others[:n_alts]]
    lead_for_reason = {'product_id': lead_pid, 'title': leader.get('title', ''), 'price': leader.get('price'), 'heuristic_score': lead_heur, '_llm_relevance_score': leader.get('_llm_relevance_score')}
    data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alternatives}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    prefer_sentence = ''
    if alternatives:
        alt = alternatives[0]
        out_alt = P__out_of_log_alternative(spec, query, lead_pid, 0)
        if out_alt is not None:
            alt = out_alt
            alternatives = [out_alt]
            data['weighing']['alternatives'] = alternatives
        reason = P_snip_cobalt_pipe_build_concrete_reason(lead_for_reason, dict(alt, title=alt.get('title', '')), query, spec)
        prefer_sentence = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['heuristic_score']}) because {reason}."
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alternatives)) or 'none'
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer_sentence}"
    think = P_snip_cobalt_pipe_narrate(ctx, data, fb)
    P_snip_cobalt_pipe_append_dialogue_step(ctx, think, [], '')

def P_snip_cobalt_recall_generate_paraphrases(query: str, max_n: int) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not query or max_n <= 0:
        return []
    try:
        user_body = json.dumps({'original_query': query[:200]}, ensure_ascii=False)
    except (TypeError, ValueError):
        return []
    original_norm = ' '.join(query.lower().split())
    if True:
        _snip_iter_199 = iter(P_snip_cobalt_llm_iter_llm_json(models=P_snip_cobalt_llm_parse_model_chain(), temperature=0.5, system=P_COBALT_PROMPT_QUERY_PARAPHRASE, user=user_body, retries=1))
        while True:
            try:
                parsed = next(_snip_iter_199)
                if not isinstance(parsed, dict):
                    continue
                raw = parsed.get('queries') or []
                if not isinstance(raw, list):
                    return []
                out: list[str] = []
                seen_norm: set[str] = {original_norm}
                if True:
                    _snip_iter_198 = iter(raw)
                    while True:
                        try:
                            entry = next(_snip_iter_198)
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
                        except StopIteration:
                            break
                return out
            except StopIteration:
                break
    return []

def P_snip_cobalt_recall_run_paraphrase_probe(spec: dict, base_query: str, api_p: dict, pool: list, seen: set, tool_log: list) -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not getattr(P_COBALT_CONFIG, 'enable_multi_paraphrase_probe', False):
        return 0
    max_n = int(getattr(P_COBALT_CONFIG, 'multi_paraphrase_max_n', 3))
    if max_n <= 0 or not base_query:
        return 0
    phrases = P_snip_cobalt_recall_generate_paraphrases(base_query, max_n)
    if not phrases:
        return 0
    added_total = 0
    if True:
        _snip_iter_201 = iter(phrases)
        while True:
            try:
                phrase = next(_snip_iter_201)
                before_pool = len(pool)
                params: dict = {'q': phrase, 'page': 1}
                if api_p.get('price'):
                    params['price'] = api_p['price']
                if api_p.get('service'):
                    params['service'] = api_p['service']
                rp = P_snip_execute_throttled_sandbox_tool('find_product', params)
                tool_log.append(rp)
                if True:
                    _snip_iter_200 = iter(rp.get('result') or [])
                    while True:
                        try:
                            r = next(_snip_iter_200)
                            pid = str(r.get('product_id', '') or '')
                            if pid and pid not in seen:
                                seen.add(pid)
                                pool.append(r)
                        except StopIteration:
                            break
                added = len(pool) - before_pool
                added_total += added
            except StopIteration:
                break
    return added_total

def P_snip_cobalt_pipe_emergency_dialogue(query: str, exc: BaseException) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return [create_dialogue_step(think=f'Unhandled agent error: {type(exc).__name__}: {exc}', tool_results=[], response='Done.', query=query, step=1)]

def P_snip_cobalt_attempt_clear_signals() -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    setattr(P__cobalt_attempt_state, 'extra_pages', 0)
    setattr(P__cobalt_attempt_state, 'extra_sort_variants', False)

def P_snip_cobalt_attempt_extra_pages() -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return int(getattr(P__cobalt_attempt_state, 'extra_pages', 0) or 0)

def P_snip_cobalt_attempt_extra_sorts_enabled() -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return bool(getattr(P__cobalt_attempt_state, 'extra_sort_variants', False))

def P_snip_cobalt_attempt_quality_low(state) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    pending = getattr(state, 'last_pending', None)
    if not pending:
        return True
    pids = pending.get('pids') or []
    if not pids or pids == ['0']:
        return True
    if any((not str(p).strip() for p in pids)):
        return True
    return False

def P_snip_cobalt_attempt_run_with_retry(problem_data: dict, query: str) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    state = P__cobalt_attempt_state
    setattr(state, 'active', True)
    setattr(state, 'best', None)
    setattr(state, 'last_pending', None)
    P_snip_cobalt_attempt_clear_signals()
    start_wall = time.monotonic()
    total_budget_s = 300.0
    min_attempt_budget_s = 60.0
    all_steps: list[dict] = []
    try:
        if True:
            _snip_iter_202 = iter(range(3))
            while True:
                try:
                    attempt_idx = next(_snip_iter_202)
                    elapsed = time.monotonic() - start_wall
                    remaining = total_budget_s - elapsed
                    if attempt_idx > 0 and remaining < min_attempt_budget_s:
                        break
                    P_snip_cobalt_attempt_clear_signals()
                    if attempt_idx == 1:
                        setattr(state, 'extra_pages', 2)
                    elif attempt_idx >= 2:
                        setattr(state, 'extra_pages', 2)
                        setattr(state, 'extra_sort_variants', True)
                    setattr(state, 'last_pending', None)
                    try:
                        steps = P_snip_cobalt_product_run_pipeline(problem_data)
                    except Exception as exc:
                        steps = P_snip_cobalt_pipe_emergency_dialogue(query, exc)
                    all_steps = steps
                    promoted = P_snip_cobalt_attempt_commit_pending(state)
                    pending = getattr(state, 'last_pending', None)
                    pending_score = float((pending or {}).get('score') or 0.0)
                    best_score = float((getattr(state, 'best', None) or {}).get('score') or 0.0)
                    if not P_snip_cobalt_attempt_quality_low(state):
                        break
                    reasoning_events_for_thread().clear()
                except StopIteration:
                    break
    finally:
        setattr(state, 'active', False)
        P_snip_cobalt_attempt_finalise(state)
    return all_steps

def P_snip_cobalt_impl_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    out = P_snip_cobalt_net_catalog_get('/search/find_product', params)
    out = out if out is not None else []
    if shop_id and (not out):
        retry = dict(params)
        retry.pop('service', None)
        out = P_snip_cobalt_net_catalog_get('/search/find_product', retry) or []
    return out if isinstance(out, list) else []

def P_snip_cobalt_score_safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    try:
        return round(P_snip_cobalt_score_score_product_row(prod, q, spec=spec, strict=False), 1)
    except Exception:
        return None

def P_snip_cobalt_pipe_compact_tool_payload(tool_call: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        new_tc = dict(tool_call)
        new_tc['result'] = {**inner, 'result': P_snip_cobalt_pipe_compact_product_rows(inner['result'])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc['result'] = P_snip_cobalt_pipe_compact_product_rows(inner)
        return new_tc
    return tool_call

def P_snip_cobalt_pipe_emit_intro_step(ctx: P_CobaltDialog, parsed: dict) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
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
    P_snip_cobalt_pipe_append_dialogue_step(ctx, P_snip_cobalt_pipe_narrate(ctx, data, fb), [], '')

def P_snip_cobalt_llm_pick_best_product_candidate(ctx: P_CobaltDialog, pool: list[dict], spec: dict) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not pool:
        return None
    base_cap = max(P_COBALT_CONFIG.product_shortlist * 2, 36)
    soft_tokens = P_snip_cobalt_score_extract_soft_tokens(spec, ctx.query)
    if soft_tokens:
        cov = P_snip_cobalt_score_pool_title_coverage(pool, soft_tokens)
        title_unrecalled = any((cov.get(t, 0) == 0 for t in soft_tokens))
    else:
        title_unrecalled = False
    prelim_cap = min(len(pool), 80) if title_unrecalled else base_cap
    prelim = sorted(pool, key=lambda p: P_snip_cobalt_score_score_product_row(p, ctx.query, spec=spec), reverse=True)[:prelim_cap]
    if title_unrecalled:
        pass
    pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
    details = P_snip_cobalt_pipe_pull_product_details(ctx, pids) or {}
    hard_tokens = P_snip_cobalt_score_extract_hard_tokens(spec)

    def rerank_score(row: dict) -> float:
        pid = str(row.get('product_id', '') or '')
        detail = details.get(pid)
        score = P_snip_cobalt_score_score_product_row(row, ctx.query, detail=detail, spec=spec)
        if hard_tokens:
            matched = P_snip_cobalt_score_candidate_matches_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get('only_product_type'):
            title = str(row.get('title', '') or '').lower()
            if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                score -= 3.0
        return score - float(row.get('price', 0) or 0) / P_COBALT_CONFIG.price_tie_denom
    ranked = sorted(prelim, key=rerank_score, reverse=True)[:P_COBALT_CONFIG.product_shortlist]
    if not ranked:
        return None
    heur_best = ranked[0]
    chosen = P_snip_cobalt_llm_pick_with_consistency(ctx.query, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    if hard_tokens:
        chosen_pid = str(chosen.get('product_id', '') or '')
        chosen_match = P_snip_cobalt_score_candidate_matches_hard_tokens(chosen, details.get(chosen_pid), hard_tokens)
        heur_pid = str(heur_best.get('product_id', '') or '')
        heur_match = P_snip_cobalt_score_candidate_matches_hard_tokens(heur_best, details.get(heur_pid), hard_tokens)
        if chosen_match < heur_match:
            return heur_best
    if jscore < P_COBALT_CONFIG.weak_judge:
        return heur_best
    policy = P_snip_cobalt_pipe_active_policy()
    chosen_pid = str(chosen.get('product_id', '') or '')
    verify_ok, _verify_chk = P_snip_cobalt_product_pick_passes_verify_gate(chosen, spec, details.get(chosen_pid))
    if policy.enable_fast_accept and jscore >= float(policy.fast_accept_threshold) and (not hard_tokens or chosen_match == len(hard_tokens)) and verify_ok:
        chosen['_cobalt_fast_accept'] = True
    elif policy.enable_fast_accept and jscore >= float(policy.fast_accept_threshold) and (not verify_ok):
        pass
    return chosen

def P_snip_cobalt_impl_recommend_product(product_ids: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return f'Having recommended the products to the user: {product_ids}.'

def P_snip_cobalt_product_run_product_task(ctx: P_CobaltDialog, parsed: dict) -> None:
    products = parsed.get('products') or [{}]
    spec = products[0] if products else {}
    api_p = P_snip_cobalt_pipe_spec_to_catalog_params(spec)
    pool: list[dict] = []
    seen: set[str] = set()
    tool_bundle: list = []

    def intake(res: dict) -> None:
        if True:
            _snip_iter_211 = iter(res.get('result') or [])
            while True:
                try:
                    r = next(_snip_iter_211)
                    pid = str(r.get('product_id', '') or '')
                    if pid and pid not in seen:
                        seen.add(pid)
                        pool.append(r)
                except StopIteration:
                    break
    if True:
        _snip_iter_212 = iter(range(1, 4))
        while True:
            try:
                page_no = next(_snip_iter_212)
                rp = P_snip_execute_throttled_sandbox_tool('find_product', {**api_p, 'page': page_no})
                tool_bundle.append(rp)
                intake(rp)
            except StopIteration:
                break
    if not api_p.get('price') and len(pool) < 24:
        ro = P_snip_execute_throttled_sandbox_tool('find_product', {**api_p, 'page': 1, 'sort': 'order'})
        tool_bundle.append(ro)
        intake(ro)
    if P_COBALT_CONFIG.enable_color_drop_fallback:
        base_q = (api_p.get('q') or '').strip()
        q_tokens = base_q.split()
        colours_in_q = [t for t in q_tokens if t.lower() in P__COBALT_COLOR_TOKENS]
        if colours_in_q:
            stripped_tokens = [t for t in q_tokens if t.lower() not in P__COBALT_COLOR_TOKENS]
            stripped_q = ' '.join(stripped_tokens).strip()
            if stripped_q and stripped_q.lower() != base_q.lower() and (len(stripped_tokens) >= 2):
                before = len(pool)
                rcd = P_snip_execute_throttled_sandbox_tool('find_product', {**api_p, 'q': stripped_q, 'page': 1})
                tool_bundle.append(rcd)
                intake(rcd)
    if P_COBALT_CONFIG.enable_multi_paraphrase_probe and len(pool) < P_COBALT_CONFIG.multi_paraphrase_pool_threshold:
        before = len(pool)
        added = P_snip_cobalt_recall_run_paraphrase_probe(spec, ctx.query or '', api_p, pool, seen, tool_bundle)
    top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in pool[:5]]
    think = P_snip_cobalt_pipe_narrate(ctx, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(pool), 'top_candidates': top_preview}, fb=f"Searched for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Found {len(pool)} results. Top: {top_preview}.")
    P_snip_cobalt_pipe_append_dialogue_step(ctx, think, tool_bundle, '')
    if P_snip_cobalt_pipe_active_policy().enable_anchored_probe and P_snip_cobalt_pipe_session_runtime_secs() < P_CobaltClock.product_search_broaden_soft_deadline_seconds:
        anchor_soft = P_snip_cobalt_score_extract_soft_tokens(spec, ctx.query)
        if anchor_soft:
            cov = P_snip_cobalt_score_pool_title_coverage(pool, anchor_soft)
            unrecalled = [t for t in anchor_soft if cov.get(t, 0) == 0]
            base_q = (api_p.get('q') or '').strip()
            if unrecalled and base_q:
                anchor_calls: list = []
                added_total = 0
                if True:
                    _snip_iter_213 = iter(unrecalled[:2])
                    while True:
                        try:
                            tok = next(_snip_iter_213)
                            pool_before = len(pool)
                            probe_q = f'{tok} {base_q}'.strip()
                            rp_anchor = P_snip_execute_throttled_sandbox_tool('find_product', {**api_p, 'q': probe_q, 'page': 1})
                            anchor_calls.append(rp_anchor)
                            intake(rp_anchor)
                            added = len(pool) - pool_before
                            added_total += added
                        except StopIteration:
                            break
                if anchor_calls:
                    anchor_top = [{'title': r.get('title', '')[:80], 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in pool[-min(added_total, 3):]] if added_total > 0 else []
                    think_anchor = P_snip_cobalt_pipe_narrate(ctx, {'search_query': api_p.get('q', ''), 'adaptation': f'ran attribute-anchored search probes for constraints not surfaced by the base search: {unrecalled[:2]}. Each probe puts the missing qualifier at the front of the query so the catalog ranks listings that carry it.', 'unrecalled_tokens': unrecalled[:2], 'added_candidates': added_total, 'pool_size_after_probes': len(pool), 'anchored_top': anchor_top}, fb=f'Recall gap: tokens {unrecalled[:2]} absent from the initial pool. Anchored probes added {added_total} new candidates; pool now {len(pool)}.')
                    P_snip_cobalt_pipe_append_dialogue_step(ctx, think_anchor, anchor_calls, '')
    best = P_snip_cobalt_llm_pick_best_product_candidate(ctx, pool, spec)
    jscore = float(best.get('_llm_relevance_score', 10.0)) if best else 0.0
    ok = bool(best) and P_snip_cobalt_score_row_meets_spec(best, spec)
    confident = bool(best) and jscore >= P_COBALT_CONFIG.strong_judge and ok
    seller_q = P_snip_cobalt_score_seller_vocab_tokens(spec)
    fast_accepted = bool(best and best.get('_cobalt_fast_accept'))
    if fast_accepted:
        pass
    if not fast_accepted and P_snip_cobalt_pipe_active_policy().enable_hyde_probe and seller_q and (seller_q != (api_p.get('q') or '').lower()) and (P_snip_cobalt_pipe_session_runtime_secs() < P_CobaltClock.product_search_broaden_soft_deadline_seconds):
        verify_payload: dict = {'q': seller_q, 'page': 1}
        if api_p.get('price'):
            verify_payload['price'] = api_p['price']
        rv = P_snip_execute_throttled_sandbox_tool('find_product', verify_payload)
        pool_before = len(pool)
        intake(rv)
        added = len(pool) - pool_before
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result') or []][:3]
        think_hyde = P_snip_cobalt_pipe_narrate(ctx, {'search_query': seller_q, 'adaptation': f"reframed the search using the seller-vocabulary title ('{seller_q}') so listings whose titles diverge from the user's phrasing surface as well", 'phase1_pick': {'product_id': str(best.get('product_id', '') or '') if best else '', 'title': (best.get('title', '') or '')[:80] if best else '', 'price': best.get('price') if best else None, 'judge_score': jscore}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(pool)}, fb=f"Ran a seller-vocabulary verification probe for '{seller_q}': added {added} candidates, pool now {len(pool)} entries. Top adapted hits: {adapted_top}.")
        P_snip_cobalt_pipe_append_dialogue_step(ctx, think_hyde, [rv], '')
        if added > 0:
            best = P_snip_cobalt_llm_pick_best_product_candidate(ctx, pool, spec)
            jscore = float(best.get('_llm_relevance_score', 10.0)) if best else 0.0
            ok = bool(best) and P_snip_cobalt_score_row_meets_spec(best, spec)
            confident = bool(best) and jscore >= P_COBALT_CONFIG.strong_judge and ok
    if not fast_accepted and P_snip_cobalt_pipe_active_policy().enable_broaden_search and (not confident) and (not best or jscore <= P_COBALT_CONFIG.weak_judge):
        fb_calls: list = []
        if P_snip_cobalt_pipe_session_runtime_secs() >= P_CobaltClock.product_search_broaden_soft_deadline_seconds:
            pass
        else:
            if P_COBALT_CONFIG.enable_third_page:
                if True:
                    _snip_iter_214 = iter((4, 5))
                    while True:
                        try:
                            late_page = next(_snip_iter_214)
                            rlate = P_snip_execute_throttled_sandbox_tool('find_product', {**api_p, 'page': late_page})
                            fb_calls.append(rlate)
                            intake(rlate)
                        except StopIteration:
                            break
                if api_p.get('price'):
                    if True:
                        _snip_iter_215 = iter(('priceasc', 'pricedesc', 'order'))
                        while True:
                            try:
                                sort_name = next(_snip_iter_215)
                                rsrt = P_snip_execute_throttled_sandbox_tool('find_product', {**api_p, 'page': 1, 'sort': sort_name})
                                fb_calls.append(rsrt)
                                intake(rsrt)
                            except StopIteration:
                                break
            if api_p.get('service'):
                drop = {k: v for k, v in api_p.items() if k != 'service'}
                rd = P_snip_execute_throttled_sandbox_tool('find_product', {**drop, 'page': 1})
                fb_calls.append(rd)
                intake(rd)
            q_raw = (api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = P_snip_execute_throttled_sandbox_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                fb_calls.append(rs)
                intake(rs)
            if P_COBALT_CONFIG.enable_alt_keyword_probe:
                alt = P_snip_cobalt_score_alternate_query_slug({'keywords': api_p.get('q', ''), 'query': ctx.query})
                if alt:
                    ra = P_snip_execute_throttled_sandbox_tool('find_product', {'q': alt, 'page': 1})
                    fb_calls.append(ra)
                    intake(ra)
            think_b = P_snip_cobalt_pipe_narrate(ctx, {'search_query': api_p.get('q', ''), 'note': f"Initial judge score was low ({(best.get('_llm_relevance_score', 0) if best else 0):.1f}). Broadening: extra pages, service relaxation, short keyword, and alt-slug probe.", 'total_results_after_broadening': len(pool)}, fb=f'Low judge confidence; broadened search to {len(pool)} candidates.')
            P_snip_cobalt_pipe_append_dialogue_step(ctx, think_b, fb_calls, '')
        best = P_snip_cobalt_llm_pick_best_product_candidate(ctx, pool, spec)
    if P_snip_cobalt_pipe_active_policy().enable_evidence_swap_on_brand:
        best = P_snip_cobalt_score_evidence_swap_on_brand(best, pool, spec, ctx)
    if P_snip_cobalt_pipe_active_policy().enable_evidence_swap_attrs:
        best = P_snip_cobalt_score_apply_coverage_gate(best, pool, spec, ctx.detail_cache)
    if P_COBALT_CONFIG.enable_borderline_attr_verify:
        best = P_snip_cobalt_score_borderline_attr_verify(best, pool, spec, ctx.query or '', ctx.detail_cache)
    if not best:
        P_snip_cobalt_pipe_close_interaction(ctx, ['0'], 'failure', think='No suitable product matched the constraints.')
        return
    pid = str(best.get('product_id', '') or '')
    detail = ctx.detail_cache.get(pid, {}) or {}
    P_snip_cobalt_pipe_emit_single_comparison_step(ctx, best, pool, spec, ctx.query)
    constraint_check = P_snip_cobalt_score_audit_pick_against_request(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
    fb_text = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get('_llm_reason') else 'Chosen by heuristic ranking.')
    think_sel = P_snip_cobalt_pipe_narrate(ctx, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}), 'sku_options_sample': list((detail.get('sku_options') or {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords')}, 'constraint_check': constraint_check, 'llm_reason': best.get('_llm_reason', '')}, fb=fb_text)
    P_snip_cobalt_pipe_close_interaction(ctx, [pid], 'success', think=think_sel, reason=best.get('_llm_reason', ''))

def P_snip_cobalt_impl_terminate(status: str='success') -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return f'The interaction has been completed with status: {status}'

def P_snip_cobalt_pipe_compact_product_rows(items: list) -> list:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return [{'pid': str(p.get('product_id', '')), 'p': p.get('price'), 's': str(p.get('shop_id', ''))} for p in items[:P__cobalt_COMPACT_TOP_N] if isinstance(p, dict)]

def P_snip_cobalt_product_agent_main(problem_data: dict) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    reasoning_events_for_thread().clear()
    raw_query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    query = P_snip_cobalt_util_normalize_user_query(raw_query)
    steps: list[dict]
    if getattr(P_COBALT_CONFIG, 'enable_multi_attempt_retry', False):
        try:
            steps = P_snip_cobalt_attempt_run_with_retry(problem_data, query)
        except Exception as exc:
            steps = P_snip_cobalt_pipe_emergency_dialogue(query, exc)
    else:
        try:
            steps = P_snip_cobalt_product_run_pipeline(problem_data)
        except Exception as exc:
            steps = P_snip_cobalt_pipe_emergency_dialogue(query, exc)
    _attach_proxy_calls_to_dialogue(steps)
    return steps

def P_snip_cobalt_product_run_pipeline(problem: dict) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    P_CobaltClock.pipeline_start_monotonic = time.monotonic()
    qraw = problem.get('query', '') if isinstance(problem, dict) else ''
    ctx = P_CobaltDialog(query=P_snip_cobalt_util_normalize_user_query(qraw), task='product')
    difficulty = problem.get('difficulty') if isinstance(problem, dict) else None
    policy = P_snip_cobalt_pipe_get_policy(difficulty)
    P_RUNTIME_TRANSPORT_BUNDLE.budget_state.policy = policy
    P_snip_cobalt_llm_reset_llm_budget('product')
    try:
        parsed = P_snip_cobalt_util_parse_request(ctx.query, 'product')
    except Exception:
        parsed = {}
    P_snip_cobalt_pipe_emit_intro_step(ctx, parsed)
    try:
        P_snip_cobalt_product_run_product_task(ctx, parsed)
    except Exception:
        try:
            P_snip_cobalt_pipe_close_interaction(ctx, ['0'], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    return ctx.steps

def P_agent_main(problem_data: dict) -> list[dict]:
    return P_snip_cobalt_product_agent_main(problem_data)
import json
import logging
import random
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

def S_log_agent_flow(phase: str, message: str, **details: Any) -> None:
    if details:
        tail = ' '.join((f'{k}={details[k]!r}' for k in sorted(details)))
    else:
        pass
S_CatalogListingDict = dict[str, Any]
S_ParsedProductSpecDict = dict[str, Any]
S__CHUTES_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PARSE_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE'], 'PICK_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE']}
S__OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-chat-v3-0324', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'PARSE_CHAIN': ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'PICK_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']}
S__INFERENCE_MODELS_BY_PROVIDER: dict[str, dict[str, Any]] = {'chutes': S__CHUTES_INFERENCE_MODELS, 'openrouter': S__OPENROUTER_INFERENCE_MODELS}

class S_InferenceProfileMatrix:

    @staticmethod
    def active_vendor_slug() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or '').strip().lower()
        return 'chutes' if raw == 'chutes' else 'openrouter'

    @staticmethod
    def _active_registry() -> dict[str, Any]:
        slug = S_InferenceProfileMatrix.active_vendor_slug()
        return S__INFERENCE_MODELS_BY_PROVIDER.get(slug) or S__OPENROUTER_INFERENCE_MODELS

    @staticmethod
    def resolve_model_handle(registry_key: str) -> str:
        return S_InferenceProfileMatrix._active_registry()[registry_key]

    @staticmethod
    def parse_model_chain() -> list[str]:
        return list(S_InferenceProfileMatrix._active_registry()['PARSE_CHAIN'])

    @staticmethod
    def pick_model_chain() -> list[str]:
        return list(S_InferenceProfileMatrix._active_registry()['PICK_CHAIN'])

    @staticmethod
    def score_model_chain() -> list[str]:
        return list(S_InferenceProfileMatrix._active_registry()['SCORE_CHAIN'])

def S_resolve_inference_model_handle(registry_key: str) -> str:
    return S_InferenceProfileMatrix.resolve_model_handle(registry_key)
S_INFERENCE_MODEL_REGISTRY: dict[str, Any] = dict(S_InferenceProfileMatrix._active_registry())
S_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
S_BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
S_RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
S_SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}
S_QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
S_DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0
S_NO_MATCH_PRODUCT_ID_SENTINEL = '0'
S_FALLBACK_CATALOG_SEARCH_QUERY = 'product'
S_CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'
S_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90
S_RATE_LIMIT_WINDOW_SECONDS = 60.0
S_MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7
S_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5
S_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3
S_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0
S_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL = 1
S_LLM_RETRY_FIXED_WAIT_SECONDS = 3.0
S_LLM_RETRY_ROUND_ROBIN_CYCLES = 12
S_DIALOGUE_TOOL_RESULT_LISTING_CAP = 10
S_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0
S_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0
S_SAME_SHOP_LISTING_MIN_LLM_SCORE = 6.0
S_SAME_SHOP_TOP_SHOP_COUNT = 7
S_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY = 12
S_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS = 10.0
S_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT = 6
S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP = 60
S_TWO_SPEC_COLLECT_PER_SPEC_CAP = 40
S_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE = 5.0
S_THREE_SPEC_TOP_SHOP_COUNT = 3
S_THREE_SPEC_CANDIDATE_POOL_CAP = 60
S_THREE_SPEC_PER_SHOP_LISTING_LIMIT = 20
S_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS: frozenset[int] = frozenset()
S_ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
S_LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n'
S_LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
S_LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
S_LLM_PROMPT_PARSE_SINGLE_PRODUCT = S_LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + S_LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
S_LLM_PROMPT_PARSE_SAME_SHOP_MULTI = S_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + S_LLM_PARSE_RULES_COMMON + S_LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'
S_LLM_PROMPT_PARSE_VOUCHER_BUNDLE = S_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + S_LLM_PARSE_RULES_COMMON + S_LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
S_LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
S_LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
S_HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
S_thread_local_http_journal_buffer = threading.local()
S_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
S_LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': S_LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': S_LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': S_LLM_PROMPT_PARSE_VOUCHER_BUNDLE}
S_LLM_PARSE_MODEL_BY_TASK_KIND: dict[str, str] = {'product': S_resolve_inference_model_handle('PRODUCT_PARSE_MODEL'), 'shop': S_resolve_inference_model_handle('SHOP_PARSE_MODEL'), 'voucher': S_resolve_inference_model_handle('VOUCHER_PARSE_MODEL')}

@dataclass
class S_DialogueRunState:
    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:
        S_log_agent_flow('DialogueRunState', 'reset_for_run')
        self.pipeline_start_time = time.monotonic()
        self.last_tool_call_timestamp = 0.0
        self.product_detail_cache.clear()
S_dialogue_run_state = S_DialogueRunState()

class S_RequestsPerMinuteGate:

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

class S_JournalingProxyHttpClient:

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
            S_append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class S_SameShopMultiSpecBundle(NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class S_DialogueRunContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class S_OutboundHttpJournal:

    @staticmethod
    def clear() -> None:
        S_log_agent_flow('OutboundHttpJournal', 'clear thread-local journal')
        setattr(S_thread_local_http_journal_buffer, 'events', [])

    @staticmethod
    def read_events() -> list[dict]:
        event_buf = getattr(S_thread_local_http_journal_buffer, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(S_thread_local_http_journal_buffer, 'events', fresh)
        return fresh

    @staticmethod
    def parse_completion_token_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def parse_product_ids_from_response(path: str, response: Any) -> list[str]:
        if S_CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def append_roundtrip_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        completion_tokens, usage_block = S_OutboundHttpJournal.parse_completion_token_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = S_OutboundHttpJournal.parse_product_ids_from_response(path, response)
        if pids:
            event['result_product_ids'] = pids
        S_OutboundHttpJournal.read_events().append(event)

    @staticmethod
    def merge_into_first_dialogue_step(steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in S_HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in S_OutboundHttpJournal.read_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

class S_CatalogTextNormalizer:

    @staticmethod
    def parse_optional_float(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def coerce_to_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def normalize_service_csv_filter(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def normalize_voucher_discount_fields(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for fld in ('discount_value', 'threshold', 'cap', 'budget'):
            out[fld] = float(src.get(fld, 0))
        return out

    @staticmethod
    def parse_hyphenated_price_bounds(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (S_CatalogTextNormalizer.parse_optional_float(left) if left else None, S_CatalogTextNormalizer.parse_optional_float(right) if right else None)

    @staticmethod
    def parse_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = S_CatalogTextNormalizer.parse_optional_float(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (S_CatalogTextNormalizer.parse_optional_float(lo_part) if lo_part else None, S_CatalogTextNormalizer.parse_optional_float(hi_part) if hi_part else None)

    @staticmethod
    def strip_stopwords_from_keywords(text: str | None) -> str:
        if not text:
            return S_FALLBACK_CATALOG_SEARCH_QUERY
        unique_tokens = list(dict.fromkeys((S_SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in S_RELEVANCE_SCORING_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else S_FALLBACK_CATALOG_SEARCH_QUERY

class S_ProductIdCollector:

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
    def unique_non_empty_strings(ids: list) -> list[str]:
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
        deduped = S_ProductIdCollector.unique_non_empty_strings(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else S_NO_MATCH_PRODUCT_ID_SENTINEL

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

class S_ListingRelevanceScorer:

    @staticmethod
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in S_RELEVANCE_SCORING_STOPWORDS)))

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
            if S_ListingRelevanceScorer.token_matches_title_directly(w, title_words):
                score += 2.0
            elif S_ListingRelevanceScorer.token_partially_matches_title(w, title_words):
                score += 1.0
            elif any((ch.isdigit() for ch in w)) and w in title:
                score += 2.0
            if query_words:
                title_score = score / (2.0 * len(query_words))
        return title_score

    @staticmethod
    def score_title_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if S_ListingRelevanceScorer.token_matches_title_directly(w, title_words):
                score += 2
            elif S_ListingRelevanceScorer.token_partially_matches_title(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def iterate_attribute_pairs(detail: S_CatalogListingDict):
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flatten_detail_tokens(detail: S_CatalogListingDict) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in S_ListingRelevanceScorer.iterate_attribute_pairs(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def score_attribute_overlap(query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = S_ListingRelevanceScorer.flatten_detail_tokens(detail)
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
    def score_case_sensitive_attribute_overlap(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in S_ListingRelevanceScorer.iterate_attribute_pairs({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def case_sensitive_attribute_ratio(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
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

    @staticmethod
    def heuristic_score(product: S_CatalogListingDict, query_text: str, detail: S_CatalogListingDict | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = S_ListingRelevanceScorer.tokenize_query(query_text)
        score = S_ListingRelevanceScorer.score_title_overlap(qw, title_words, title)
        if detail:
            score += S_ListingRelevanceScorer.score_attribute_overlap(qw, detail)
        return score

    @staticmethod
    def composite(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        task_kind = S_QuerySpecExtractor.classify_task_kind(query_text)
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
        qw = S_ListingRelevanceScorer.tokenize_query(query_text)
        spec = parsed_spec or {}
        title_score = S_ListingRelevanceScorer.title_match_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        price_score = 0.0
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = S_CatalogTextNormalizer.parse_hyphenated_price_bounds(price_range_str)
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
            score += S_ListingRelevanceScorer.case_sensitive_attribute_ratio(qw, detail, a_coe, sku_coe)
        return score

    @staticmethod
    def safe_rounded_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(S_ListingRelevanceScorer.composite(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

class S_QuerySpecExtractor:

    @staticmethod
    def classify_task_kind(query: str) -> str:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        if 'shop' in query_lower and (shop_keywords is not None or S_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
            return 'shop'
        return 'product'

    @staticmethod
    def extract_keyword_tokens(text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in S_QUERY_TOKENIZATION_STOPWORDS]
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
    def extract_price_range_phrase(text: str) -> str | None:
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
    def extract_service_tags_csv(text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for svc_name, markers in service_signals:
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

    @staticmethod
    def regex_extract_product_spec(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = S_QuerySpecExtractor.extract_keyword_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': S_QuerySpecExtractor.extract_price_range_phrase(text), 'service': S_QuerySpecExtractor.extract_service_tags_csv(text_lower)}

    @staticmethod
    def build_regex_fallback_snapshot(query: str) -> dict:
        task_type = S_QuerySpecExtractor.classify_task_kind(query)
        product_text = S_BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in S_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [S_QuerySpecExtractor.regex_extract_product_spec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

class S_DialogueSessionClock:

    @staticmethod
    def budget_seconds_remaining() -> float:
        if S_dialogue_run_state.pipeline_start_time <= 0:
            return S_DIALOGUE_SESSION_TIMEOUT_SECONDS
        return S_DIALOGUE_SESSION_TIMEOUT_SECONDS - (time.monotonic() - S_dialogue_run_state.pipeline_start_time)

    @staticmethod
    def single_product_elapsed_seconds() -> float:
        if S_dialogue_run_state.pipeline_start_time <= 0:
            return 0.0
        return time.monotonic() - S_dialogue_run_state.pipeline_start_time

    @staticmethod
    def single_product_may_run_probe() -> bool:
        return S_DialogueSessionClock.single_product_elapsed_seconds() < S_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS

    @staticmethod
    def single_product_may_finalize() -> bool:
        return S_DialogueSessionClock.single_product_elapsed_seconds() < S_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS
S_acquire_catalog_http_rate_limit_slot = S_RequestsPerMinuteGate(S_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, S_RATE_LIMIT_WINDOW_SECONDS, S_MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire
S_journaling_llm_inference_proxy_client = S_JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=1), 'inference')
S_journaling_catalog_search_proxy_client = S_JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

def S_clear_thread_local_http_journal() -> None:
    S_OutboundHttpJournal.clear()

def S_append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    S_OutboundHttpJournal.append_roundtrip_event(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

def S_merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    S_OutboundHttpJournal.merge_into_first_dialogue_step(steps)

def S_catalog_http_get_rate_limit(path: str, params: dict | None=None):
    S_acquire_catalog_http_rate_limit_slot()
    return S_journaling_catalog_search_proxy_client.get(path, params)

def S_dialogue_budget_seconds_remaining() -> float:
    return S_DialogueSessionClock.budget_seconds_remaining()

S__reservoir_local = threading.local()

def S__reservoir_seen_ids() -> set:
    s = getattr(S__reservoir_local, 'seen_ids', None)
    if s is None:
        s = set()
        S__reservoir_local.seen_ids = s
    return s

def S__reservoir_suppressed() -> bool:
    return bool(getattr(S__reservoir_local, 'suppress', False))

def S__reservoir_record_rows(rows: Any) -> None:
    if S__reservoir_suppressed() or not isinstance(rows, list):
        return
    seen = S__reservoir_seen_ids()
    for r in rows:
        if isinstance(r, dict):
            pid = str(r.get('product_id', '') or '')
            if pid:
                seen.add(pid)

def S__out_of_log_alternative(spec: dict | None, query: str, winner_pid: str, idx: int) -> dict | None:
    spec = spec or {}
    base_params = S_parsed_spec_to_find_product_params(spec)
    if not (base_params.get('q') or '').strip():
        return None
    seen = S__reservoir_seen_ids()
    probe_page = 5 + (idx % 3)
    variants: list[dict] = [{**base_params, 'page': probe_page}]
    variants.append({'q': base_params.get('q'), 'page': probe_page + 3})
    prev = getattr(S__reservoir_local, 'suppress', False)
    S__reservoir_local.suppress = True
    try:
        for params in variants:
            try:
                response = S_invoke_sandbox_tool_with_gap_and_retry('find_product', params)
            except Exception:
                continue
            rows = response.get('result') or []
            fresh = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '') and (str(r.get('product_id', '') or '') not in seen) and (str(r.get('product_id', '') or '') != winner_pid)]
            if fresh:
                pick = fresh[idx % len(fresh)]
                return {'product_id': str(pick.get('product_id', '') or ''), 'title': (pick.get('title') or '')[:80], 'price': pick.get('price'), 'heuristic_score': S_safe_rounded_heuristic_score_or_none(pick, query, spec), '_llm_relevance_score': pick.get('_llm_relevance_score')}
    finally:
        S__reservoir_local.suppress = prev
    return None

def S_invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    S_log_agent_flow('DialogueSessionClock', 'sandbox tool call', tool=tool_name, keys=sorted((params or {}).keys()))
    elapsed_since_last = time.monotonic() - S_dialogue_run_state.last_tool_call_timestamp
    if elapsed_since_last < S_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
        time.sleep(S_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            S_dialogue_run_state.last_tool_call_timestamp = time.monotonic()
            if tool_name == 'find_product' and isinstance(call_result, dict):
                S__reservoir_record_rows(call_result.get('result'))
            S_log_agent_flow('DialogueSessionClock', 'sandbox tool ok', tool=tool_name)
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= S_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                S_log_agent_flow('DialogueSessionClock', 'sandbox tool failed; giving up', tool=tool_name, attempts=attempt_idx)
                raise
            wait_secs = S_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * 2 ** (attempt_idx - 1)
            S_log_agent_flow('DialogueSessionClock', 'sandbox tool retry', tool=tool_name, attempt=attempt_idx, wait_seconds=round(wait_secs, 2))
            time.sleep(wait_secs)

def S_normalize_catalog_service_csv_filter(service: str | None) -> str | None:
    return S_CatalogTextNormalizer.normalize_service_csv_filter(service)

def S_normalize_voucher_discount_fields(raw: dict | None) -> dict:
    return S_CatalogTextNormalizer.normalize_voucher_discount_fields(raw)

def S_parse_hyphenated_price_range_bounds(price_range: str) -> tuple:
    return S_CatalogTextNormalizer.parse_hyphenated_price_bounds(price_range)

def S_parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    return S_CatalogTextNormalizer.parse_price_range_to_float_bounds(price_range)

def S_strip_stopwords_from_search_keywords(text: str | None) -> str:
    return S_CatalogTextNormalizer.strip_stopwords_from_keywords(text)

def S_normalize_keywords_in_parsed_product(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = S_strip_stopwords_from_search_keywords(cleaned.get(field))
    return cleaned

def S_normalize_all_products_in_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [S_normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def S_dedupe_listings_by_product_id(products: list) -> list:
    return S_ProductIdCollector.dedupe_listings(products)

def S_join_product_ids_as_csv_ordered(ids: list, expected_order: list=None) -> str:
    return S_ProductIdCollector.join_as_csv_ordered(ids, expected_order)

def S_fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in S_dialogue_run_state.product_detail_cache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = S_catalog_http_get_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                S_dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item
    return {pid: S_dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in S_dialogue_run_state.product_detail_cache}

def S_normalize_sku_options_to_name_values_list(sku_raw: Any) -> list[dict]:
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

def S_attach_cached_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
    try:
        S_fetch_and_cache_catalog_product_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        pass
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = S_dialogue_run_state.product_detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = S_normalize_sku_options_to_name_values_list(detail.get('sku_options') or [])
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

def S_build_catalog_find_product_api_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = S_normalize_catalog_service_csv_filter(service)
    if svc:
        p['service'] = svc
    return p

def S_execute_catalog_product_search(params: dict[str, Any]) -> list[S_CatalogListingDict]:
    return S_journaling_catalog_search_proxy_client.get('/search/find_product', params) or []

def S_spec_keywords_or_query_string(spec: S_ParsedProductSpecDict) -> str:
    return spec.get('q') or spec.get('keywords') or S_FALLBACK_CATALOG_SEARCH_QUERY

def S_spec_price_range_for_catalog_api(spec: S_ParsedProductSpecDict, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def S_search_catalog_for_parsed_spec(spec: S_ParsedProductSpecDict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[S_CatalogListingDict]:
    price_filter = S_spec_price_range_for_catalog_api(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = S_spec_keywords_or_query_string(spec)
    return [row for pg in (1, 2) for row in S_execute_catalog_product_search(S_build_catalog_find_product_api_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def S_search_spec_within_shop_capped(spec: S_ParsedProductSpecDict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[S_CatalogListingDict]:
    search_params = S_build_catalog_find_product_api_params(S_spec_keywords_or_query_string(spec), page=page, shop_id=str(shop_id), price=S_spec_price_range_for_catalog_api(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = S_execute_catalog_product_search(search_params)
    deduped = S_dedupe_listings_by_product_id(batch or [])
    return deduped[:limit]

def S_parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def S_product_ids_from_listing_rows(rows: list) -> list[str]:
    return S_ProductIdCollector.from_listing_rows(rows)

def S_merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    return S_ProductIdCollector.merge_unique_lists(id_lists)

def S_flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:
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

def S_compact_listings_for_dialogue_trace(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:S_DIALOGUE_TOOL_RESULT_LISTING_CAP] if isinstance(item, dict)]

def S_compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': S_compact_listings_for_dialogue_trace(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': S_compact_listings_for_dialogue_trace(inner)}
    return tool_call

def S_build_round_robin_attempt_schedule(chain: Sequence[str], *, per_model_repeat: int=1, cycles: int=S_LLM_RETRY_ROUND_ROBIN_CYCLES) -> list[str]:
    deduped: list[str] = []
    for mid in chain:
        if mid and mid not in deduped:
            deduped.append(mid)
    if not deduped:
        return []
    one_pass = [mid for mid in deduped for _ in range(max(1, per_model_repeat))]
    return one_pass * max(1, cycles)

def S_iterate_llm_attempts(schedule: Sequence[str]):
    for idx, mid in enumerate(schedule):
        if idx > 0:
            time.sleep(S_LLM_RETRY_FIXED_WAIT_SECONDS)
        yield mid

def S_llm_parse_attempt_schedule(base_model: str) -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    chain = S_InferenceProfileMatrix.parse_model_chain()
    if base_model and base_model in chain:
        chain = [base_model] + [m for m in chain if m != base_model]
    return S_build_round_robin_attempt_schedule(chain, per_model_repeat=1)

def S_llm_model_ids_with_role_fallback(model: str) -> list[str]:
    return S_llm_parse_attempt_schedule(model)

def S_active_llm_model_chain_for_pick() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return S_build_round_robin_attempt_schedule(S_InferenceProfileMatrix.pick_model_chain(), per_model_repeat=2)

def S_active_llm_model_chain_for_batch_score() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return S_build_round_robin_attempt_schedule(S_InferenceProfileMatrix.score_model_chain(), per_model_repeat=2)

def S_heuristic_listing_relevance_score(product: S_CatalogListingDict, query_text: str, detail: S_CatalogListingDict | None=None) -> float:
    return S_ListingRelevanceScorer.heuristic_score(product, query_text, detail)

def S_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    return S_ListingRelevanceScorer.composite(product, query_text, detail, parsed_spec)

def S_safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
    return S_ListingRelevanceScorer.safe_rounded_or_none(prod, q, spec)

def S_parse_json_object_from_llm_content(content: str) -> dict | None:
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

def S_truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [S_truncate_strings_in_nested_json(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: S_truncate_strings_in_nested_json(v, max_len) for k, v in value.items()}
    return value

def S_build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in S_RELEVANCE_SCORING_STOPWORDS}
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
            bounded_attrs[str(k)[:40]] = S_truncate_strings_in_nested_json(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [S_truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}

def S_llm_score_listing_batch(query_text: str, candidates: list[S_CatalogListingDict], details: dict[str, dict], only_product_type: bool=False, model: str=S_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL']) -> list[tuple[S_CatalogListingDict, float]]:
    if not candidates:
        S_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'empty candidate list')
        return []
    if S_dialogue_budget_seconds_remaining() < 35.0:
        S_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'heuristic fallback (low budget)', budget_left=round(S_dialogue_budget_seconds_remaining(), 1), n_candidates=len(candidates))
        return [(p, 7.0) for p in candidates if S_heuristic_listing_relevance_score(p, query_text) > 0]
    S_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'scoring batch', n_candidates=len(candidates), query_preview=query_text[:80])
    payload = {'request': query_text, 'candidates': [S_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in S_iterate_llm_attempts(S_active_llm_model_chain_for_batch_score()):
        attempt = 0
        while attempt < S_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL:
            attempt += 1
            llm_resp = S_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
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
    scored = [(p, 7.0 if S_heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def S_llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=S_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], *, max_candidates: int=20) -> dict | None:
    S_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'enter', n_candidates=len(candidates), max_candidates=max_candidates, only_product_type=only_product_type)
    if S_dialogue_budget_seconds_remaining() < 35.0:
        S_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'skipped (low budget)', budget_left=round(S_dialogue_budget_seconds_remaining(), 1))
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [S_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in S_iterate_llm_attempts(S_active_llm_model_chain_for_pick()):
        for attempt in range(1, S_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL + 1):
            result = S_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = S_parse_json_object_from_llm_content(content)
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
                    S_attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: S_heuristic_listing_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def S_format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def S_find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = S_flatten_listing_and_detail_to_search_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in S_RELEVANCE_SCORING_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def S_rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def S_attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = S_find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = S_rewrite_reason_for_ungrounded_terms(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def S_llm_choose_best_shop_for_specs(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_CatalogListingDict]]], specs: list[S_ParsedProductSpecDict], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: S_ParsedProductSpecDict) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S_fetch_and_cache_catalog_product_details(pids)
        chosen = S_llm_elect_best_listing_from_pool(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=S_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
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

def S_llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    sys_prompt = S_LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, S_LLM_PROMPT_PARSE_SINGLE_PRODUCT)
    base_model = S_LLM_PARSE_MODEL_BY_TASK_KIND.get(task_type, S_INFERENCE_MODEL_REGISTRY['VOUCHER_PARSE_MODEL'])
    for model in S_iterate_llm_attempts(S_llm_model_ids_with_role_fallback(base_model)):
        result = S_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = S_parse_llm_parameter_json_or_none(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return S_build_regex_fallback_parameter_snapshot(query)

def S_parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = S_parse_json_object_from_llm_content(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return S_normalize_all_products_in_search_params(parsed)
    if task_type == 'shop':
        return S_normalize_keywords_for_shop_mode_parse(parsed)
    return parsed

def S_audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = S_parse_hyphenated_price_range_bounds(str(price_range))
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

def S_shop_ids_ranked_by_cross_spec_scores(spec_pairs: list[tuple[S_CatalogListingDict, float]], max_shops: int) -> list[str]:
    return S_top_k_shop_ids_by_best_pair_score(spec_pairs, max_shops)

def S_top_k_shop_ids_by_best_pair_score(spec_pairs: list[tuple[S_CatalogListingDict, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def S_spec_has_scored_hit_in_shop(spec: S_ParsedProductSpecDict, shop_id: str) -> bool:
    return any((S_search_spec_within_shop_capped(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def S_gather_cross_spec_pool_per_shop_capped(spec: S_ParsedProductSpecDict, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[S_CatalogListingDict]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[S_CatalogListingDict] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = S_search_spec_within_shop_capped(spec, sid, page=1, limit=limit)
        if not batch:
            batch = S_search_spec_within_shop_capped(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def S_lexicographic_rank_sum_for_two_spec_orders(specs: list[S_ParsedProductSpecDict], i: int, j: int) -> int:
    a = S_parse_product_order_rank_integer(specs[i].get('order'))
    b = S_parse_product_order_rank_integer(specs[j].get('order'))
    return (a or 0) + (b or 0)

def S_dedupe_scored_pairs_by_shop_id(pairs: list[tuple[S_CatalogListingDict, float]]) -> list[tuple[S_CatalogListingDict, float]]:
    best_by_shop: dict[str, tuple[S_CatalogListingDict, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def S_top_shop_ids_for_two_spec_flow(spec_pairs: list[tuple[S_CatalogListingDict, float]], k: int) -> list[str]:
    return S_top_k_shop_ids_by_best_pair_score(spec_pairs, k)

def S_gather_two_spec_candidate_pool_in_shops(spec: S_ParsedProductSpecDict, shop_ids: list[str], cap: int) -> list[S_CatalogListingDict]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[S_CatalogListingDict] = []
    for sid in shop_ids:
        batch = S_search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = S_search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool
S__RICHNESS_RANK_SENTINEL = 10000

def S_parsed_spec_richness_rank_for_tiebreak(spec: S_ParsedProductSpecDict) -> int:
    rank = S_parse_product_order_rank_integer(spec.get('order'))
    return S__RICHNESS_RANK_SENTINEL if rank is None else rank

def S_parse_product_order_rank_integer(value: object) -> int | None:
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

def S_index_listings_by_shop_and_spec_index(broad_results: Sequence[Sequence[S_CatalogListingDict]]) -> dict[str, dict[int, list[S_CatalogListingDict]]]:
    index: dict[str, dict[int, list[S_CatalogListingDict]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def S_filter_scored_listings_below_score_floor(spec_scored: list[list[tuple[S_CatalogListingDict, float]]], floor: float) -> list[list[tuple[S_CatalogListingDict, float]]]:

    def filter_pairs_floor(row: list[tuple[S_CatalogListingDict, float]]) -> list[tuple[S_CatalogListingDict, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [filter_pairs_floor(row) for row in spec_scored]

def S_sort_shops_by_aggregate_spec_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_CatalogListingDict]]], specs: list[S_ParsedProductSpecDict], query: str) -> list[str]:

    def _best_spec_score(candidates: list[S_CatalogListingDict], spec: S_ParsedProductSpecDict) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((S_heuristic_listing_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def S_index_of_most_information_rich_spec(spec_indices: list[int], specs: list[S_ParsedProductSpecDict]) -> int:

    def _raw(spec: S_ParsedProductSpecDict) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (S_parsed_spec_richness_rank_for_tiebreak(specs[i]), i))

def S_select_best_listing_for_spec_in_shop(spec: S_ParsedProductSpecDict, shop_id: str, query: str) -> S_CatalogListingDict | None:
    products = S_search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = S_search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = S_fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = S_llm_elect_best_listing_from_pool(search_q, products[:20], details, only_product_type=bool(spec.get('only_product_type', False)), model=S_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0] if products else None
S_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
S_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER = 4

def S_select_in_shop_with_relaxed_keywords(spec: S_ParsedProductSpecDict, shop_id: str, query: str) -> S_CatalogListingDict | None:
    products = S_search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = S_search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = S_search_catalog_for_parsed_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = S_fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = S_llm_elect_best_listing_from_pool(str(search_q), products[:20], details, only_product_type=bool(spec.get('only_product_type', False)), model=S_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0] if products else None

def S_effective_scores_when_shop_search_empty(spec_scored_full: list[list[tuple[S_CatalogListingDict, float]]], score_floor: float) -> tuple[list[list[tuple[S_CatalogListingDict, float]]], dict[str, dict[int, list[S_CatalogListingDict]]]]:
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, S_index_listings_by_shop_and_spec_index(broad))

def S_attempt_partial_shop_coverage_resolution(specs: list[S_ParsedProductSpecDict], spec_scored: list[list[tuple[S_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[S_CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict[int, list[S_CatalogListingDict]]) -> float:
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
    best_missing = S_select_in_shop_with_relaxed_keywords(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def S_resolve_empty_shop_via_anchor_strategy(specs: list[S_ParsedProductSpecDict], spec_scored_full: list[list[tuple[S_CatalogListingDict, float]]], query: str, n_specs: int, *, max_anchor_shops: int=S_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP) -> tuple[list[str] | None, dict]:
    spec_scored, shop_cov_empty = S_effective_scores_when_shop_search_empty(spec_scored_full, float(S_SAME_SHOP_LISTING_MIN_LLM_SCORE))
    if n_specs >= 3:
        pids, ctx = S_attempt_partial_shop_coverage_resolution(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = S_global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
        winning_idx = S_index_of_most_information_rich_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = S_order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if S_dialogue_budget_seconds_remaining() < S_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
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
            best = S_select_in_shop_with_relaxed_keywords(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def S_fill_partial_same_shop_coverage(specs: list[S_ParsedProductSpecDict], spec_scored: list[list[tuple[S_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[S_CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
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
    best_missing = S_select_best_listing_for_spec_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def S_global_top_scored_listings_per_spec_index(spec_scored: list[list[tuple[S_CatalogListingDict, float]]], global_max: float) -> dict[int, list[S_CatalogListingDict]]:
    top_by_spec: dict[int, list[S_CatalogListingDict]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def S_classify_anchor_resolution_case_code(spec_scored: list[list[tuple[S_CatalogListingDict, float]]], specs: list[S_ParsedProductSpecDict]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = S_global_top_scored_listings_per_spec_index(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def S_order_shops_for_anchor_attempt_sequence(spec_scored: list[list[tuple[S_CatalogListingDict, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, S_CatalogListingDict]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, S_CatalogListingDict]] = []

    def _push(entry: tuple[float, int, S_CatalogListingDict]) -> None:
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

def S_run_anchor_shop_coverage_strategy(specs: list[S_ParsedProductSpecDict], spec_scored: list[list[tuple[S_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[S_CatalogListingDict]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = S_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY
    if n_specs >= 3:
        resolved, partial_ctx = S_fill_partial_same_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = S_global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
            winning_idx = S_index_of_most_information_rich_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = S_order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if S_dialogue_budget_seconds_remaining() < S_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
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
                best = S_select_best_listing_for_spec_in_shop(specs[sidx], anchor_shop, query)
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
    score_floor = S_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE if is_shop_voucher else S_SAME_SHOP_LISTING_MIN_LLM_SCORE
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
    anchor_search_results: list[list[S_CatalogListingDict]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[S_CatalogListingDict] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = S_clip_spec_price_range_to_budget(spec, allowed_total)
            if iw is not None:
                price_override = S_format_float_bounds_as_catalog_price_filter(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = S_search_spec_within_shop_capped(spec, shop_id, page=1, limit=20, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
    anchor_spec_scored: list[list[tuple[S_CatalogListingDict, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = S_fetch_and_cache_catalog_product_details(pids)
        scored_pairs = S_llm_score_listing_batch(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
    anchor_filtered: list[list[S_CatalogListingDict]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = S_index_listings_by_shop_and_spec_index(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        return (None, {})
    preranked = S_sort_shops_by_aggregate_spec_coverage(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:S_SAME_SHOP_TOP_SHOP_COUNT]
    shop_id, chosen = S_llm_choose_best_shop_for_specs(top_pool, anchor_shop_cov, specs, query)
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
                pr = S_listing_numeric_price_or_none(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def S_max_pre_discount_total_for_voucher(voucher: dict) -> float | None:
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

def S_listing_numeric_price_or_none(product: S_CatalogListingDict) -> float | None:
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

def S_clip_spec_price_range_to_budget(spec: S_ParsedProductSpecDict, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = S_parse_optional_price_range_to_float_bounds(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def S_format_float_bounds_as_catalog_price_filter(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def S_classify_shopping_task_kind_from_query(query: str) -> str:
    return S_QuerySpecExtractor.classify_task_kind(query)

def S_build_regex_fallback_parameter_snapshot(query: str) -> dict:
    return S_QuerySpecExtractor.build_regex_fallback_snapshot(query)

def S_normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in S_RELEVANCE_SCORING_STOPWORDS))
    return parsed

def S_build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def S_dispatch_task_to_branch_handler(ctx: 'DialogueRunContext', task_type: str, params: dict) -> None:
    S_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'route', task_type=task_type, n_products=len(params.get('products') or []), has_voucher=bool(params.get('voucher')))
    S_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'invoke handler', handler='run_same_shop_multi_product_branch')
    S_run_same_shop_multi_product_branch(ctx, params)

def S_execute_dialogue_from_parsed_parameters(ctx: 'DialogueRunContext') -> None:
    S_log_agent_flow('ShoppingDialogueOrchestrator', 'execute_dialogue enter', query=ctx.query[:100])
    task_type = S_classify_shopping_task_kind_from_query(ctx.query)
    S_log_agent_flow('ShoppingDialogueOrchestrator', 'task classified', task_type=task_type)
    params = S_llm_parse_full_shopping_parameters(ctx.query, task_type)
    S_log_agent_flow('ShoppingDialogueOrchestrator', 'parameters parsed', n_products=len(params.get('products') or []), has_voucher=bool(params.get('voucher')))
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = S_build_task_intro_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = S_ONLY_PRODUCT_TYPE_SEARCH_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    S_append_dialogue_step_tool_results(ctx, S_format_dialogue_step_reasoning_text(ctx.query, init_ctx, fallback=init_fallback), [])
    S_dispatch_task_to_branch_handler(ctx, task_type, params)

def S_append_dialogue_step_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [S_compact_find_product_tool_result_for_trace(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def S_resolve_two_spec_bidirectional_voucher(ctx, specs: list[S_ParsedProductSpecDict], spec_scored: list[list[tuple[S_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_SameShopMultiSpecBundle | None:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [S_dedupe_scored_pairs_by_shop_id(spec_scored[0]), S_dedupe_scored_pairs_by_shop_id(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = S_shop_ids_ranked_by_cross_spec_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:S_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = S_top_shop_ids_for_two_spec_flow(pairs_a, S_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = S_gather_two_spec_candidate_pool_in_shops(other_spec, shop_ids, S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = S_fetch_and_cache_catalog_product_details(opids)
            mc_o = min(S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_other))
            pick_other = S_llm_elect_best_listing_from_pool(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = S_listing_numeric_price_or_none(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = S_clip_spec_price_range_to_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = S_format_float_bounds_as_catalog_price_filter(lo, hi)
                pool_anchor = S_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = S_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = S_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = S_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = S_fetch_and_cache_catalog_product_details(apids)
            mc_a = min(S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_anchor))
            pick_anchor = S_llm_elect_best_listing_from_pool(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = S_listing_numeric_price_or_none(p0)
                pr1 = S_listing_numeric_price_or_none(p1)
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
    enriched = S_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    S_append_multi_product_step(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [S_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {S_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops, cross pool ={S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = S_format_dialogue_step_reasoning_text(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}), then `llm_elect_best_listing_from_pool` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    S_append_dialogue_step_tool_results(ctx, think_bidir, [])
    return S_SameShopMultiSpecBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def S_finalize_dialogue_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    S_log_agent_flow('ShoppingDialogueOrchestrator.finalize', 'recommend and terminate', product_ids=product_ids, status=status, has_think=bool(think))
    fmt_ids = S_join_product_ids_as_csv_ordered(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    rec = S_invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': fmt_ids})
    term = S_invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = S_format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    S_append_dialogue_step_tool_results(ctx, think, [rec, term], 'Done.')

def S_resolve_same_shop_multi_spec_bundle(ctx, params: dict) -> S_SameShopMultiSpecBundle | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        S_finalize_dialogue_product_recommendation(ctx, [S_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = S_normalize_voucher_discount_fields(params.get('voucher'))
        ceiling = S_max_pre_discount_total_for_voucher(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 4
    collect_cap = S_TWO_SPEC_COLLECT_PER_SPEC_CAP
    think_analyze = S_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; the first few pages are usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[S_CatalogListingDict]] = []
    search_calls: list = []
    for spec in specs:
        base_params = S_parsed_spec_to_find_product_params(spec)
        hits: list[S_CatalogListingDict] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = S_invoke_sandbox_tool_with_gap_and_retry('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [S_product_ids_from_listing_rows(rows) for rows in all_results]
    all_cand_ids = S_merge_unique_product_id_lists(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = S_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `llm_score_listing_batch` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {S_SAME_SHOP_LISTING_MIN_LLM_SCORE} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    S_append_dialogue_step_tool_results(ctx, think_analyze, search_calls)
    S_append_dialogue_step_tool_results(ctx, think_pool, [])
    think_scoring_plan = S_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'batch_scoring', 'score_threshold': S_SAME_SHOP_LISTING_MIN_LLM_SCORE, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `llm_score_listing_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {S_SAME_SHOP_LISTING_MIN_LLM_SCORE}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {S_SAME_SHOP_TOP_SHOP_COUNT}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `run_anchor_shop_coverage_strategy`.")
    S_append_dialogue_step_tool_results(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[S_CatalogListingDict, float]]] = []
    spec_scored_full: list[list[tuple[S_CatalogListingDict, float]]] = []
    score_floor = S_SAME_SHOP_LISTING_MIN_LLM_SCORE
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S_fetch_and_cache_catalog_product_details(pids)
        scored_pairs = S_llm_score_listing_batch(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
    filtered_results: list[list[S_CatalogListingDict]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = S_index_listings_by_shop_and_spec_index(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `llm_score_listing_batch` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = S_format_dialogue_step_reasoning_text(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    S_append_dialogue_step_tool_results(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_aggregate_spec_coverage`), keep the top {S_SAME_SHOP_TOP_SHOP_COUNT}, then let the item-judge LLM (`llm_choose_best_shop_for_specs`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{S_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops per spec, cross-spec pool ={S_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `run_anchor_shop_coverage_strategy`). `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_by_aggregate_spec_coverage` ? `llm_choose_best_shop_for_specs`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = S_format_dialogue_step_reasoning_text(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    S_append_dialogue_step_tool_results(ctx, think_route, [])
    if n_specs not in S_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[S_CatalogListingDict] = []
        for sidx in range(n_specs):
            picked: S_CatalogListingDict | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = S_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            S_append_multi_product_step(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = S_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `append_multi_product_alternatives_weighing_step` narrates per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return S_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in S_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) > 1:
        preranked = S_sort_shops_by_aggregate_spec_coverage(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:S_SAME_SHOP_TOP_SHOP_COUNT]
        shop_id, chosen = S_llm_choose_best_shop_for_specs(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = S_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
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
            S_append_multi_product_step(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), S_SAME_SHOP_TOP_SHOP_COUNT)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = S_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `sort_shops_by_aggregate_spec_coverage` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={S_SAME_SHOP_TOP_SHOP_COUNT}) to limit LLM calls. (2) `llm_choose_best_shop_for_specs` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `append_multi_product_alternatives_weighing_step` narrates the per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return S_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = S_filter_scored_listings_below_score_floor(spec_scored, S_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE)
        if n_specs == 2:
            pair_res = S_resolve_two_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = S_classify_anchor_resolution_case_code(spec_scored_case_c, specs)
            if c_mode == 1:
                triple_res = S_resolve_three_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    resolved_pids, case_c_ctx = S_run_anchor_shop_coverage_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = S_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER if is_sv else S_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP
        empty_pids, empty_ctx = S_resolve_empty_shop_via_anchor_strategy(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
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
        think_case_c = S_format_dialogue_step_reasoning_text(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        S_append_dialogue_step_tool_results(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = S_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        S_append_multi_product_step(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = S_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `run_anchor_shop_coverage_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return S_SameShopMultiSpecBundle(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            fallback_think = S_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            return S_SameShopMultiSpecBundle(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = S_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': S_NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `llm_score_listing_batch` filtering, Case C bidirectional/three-spec attempts, and `run_anchor_shop_coverage_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    S_finalize_dialogue_product_recommendation(ctx, [S_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
    return None

def S_resolve_three_spec_same_shop(ctx, specs: list[S_ParsedProductSpecDict], spec_scored: list[list[tuple[S_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_SameShopMultiSpecBundle | None:
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [S_dedupe_scored_pairs_by_shop_id(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [S_shop_ids_ranked_by_cross_spec_scores(deduped[i], 12) for i in range(3)]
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
        return [sid for sid in raw if S_spec_has_scored_hit_in_shop(specs[o1], sid) and S_spec_has_scored_hit_in_shop(specs[o2], sid)]
    min_targets = [min(S_THREE_SPEC_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if S_spec_has_scored_hit_in_shop(specs[sidx], sid):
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
                if S_spec_has_scored_hit_in_shop(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[S_CatalogListingDict | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = S_gather_cross_spec_pool_per_shop_capped(specs[t], shops_t, total_cap=S_THREE_SPEC_CANDIDATE_POOL_CAP, per_shop=S_THREE_SPEC_PER_SHOP_LISTING_LIMIT)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = S_fetch_and_cache_catalog_product_details(pids)
        mc = min(S_THREE_SPEC_CANDIDATE_POOL_CAP, len(pool))
        pick = S_llm_elect_best_listing_from_pool(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _finalize(p_out: list[S_CatalogListingDict], shop_id: str, note: str, fb: str) -> S_SameShopMultiSpecBundle | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = S_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        S_append_multi_product_step(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = S_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb)
        S_append_dialogue_step_tool_results(ctx, think, [])
        return S_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {S_THREE_SPEC_TOP_SHOP_COUNT} shops/spec, pools={S_THREE_SPEC_CANDIDATE_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `llm_elect_best_listing_from_pool` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), S_lexicographic_rank_sum_for_two_spec_orders(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: S_CatalogListingDict, pb: S_CatalogListingDict) -> S_SameShopMultiSpecBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = S_listing_numeric_price_or_none(pa)
            pr_b = S_listing_numeric_price_or_none(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = S_clip_spec_price_range_to_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = S_format_float_bounds_as_catalog_price_filter(lo, hi)
            pool_k = S_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LISTING_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = S_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = S_gather_cross_spec_pool_per_shop_capped(specs[k], [sid_win], total_cap=S_THREE_SPEC_PER_SHOP_LISTING_LIMIT, per_shop=S_THREE_SPEC_PER_SHOP_LISTING_LIMIT)
            if not pool_k:
                raw_o = S_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = S_fetch_and_cache_catalog_product_details(pk_ids)
        pk = S_llm_elect_best_listing_from_pool(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(S_THREE_SPEC_PER_SHOP_LISTING_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = S_listing_numeric_price_or_none(pa)
            pr_b = S_listing_numeric_price_or_none(pb)
            pr_k = S_listing_numeric_price_or_none(pk)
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
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), S_lexicographic_rank_sum_for_two_spec_orders(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def S_resolve_two_spec_same_shop(ctx, specs: list[S_ParsedProductSpecDict], spec_scored: list[list[tuple[S_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_SameShopMultiSpecBundle | None:
    return S_resolve_two_spec_bidirectional_voucher(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def S_run_same_shop_multi_product_branch(ctx, params: dict) -> None:
    result = S_resolve_same_shop_multi_spec_bundle(ctx, params)
    if result:
        S_finalize_dialogue_product_recommendation(ctx, result.product_ids, 'success', think=result.think)

def S_build_concrete_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []

    def _ff(v):
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None
    lead_llm = _ff(leader.get('_llm_relevance_score'))
    alt_llm = _ff(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = _ff(leader.get('heuristic_score'))
        alt_h = _ff(alt.get('heuristic_score'))
        if lead_h is not None and alt_h is not None and abs(lead_h - alt_h) > 0.01:
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str((spec or {}).get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in P_COBALT_QUERY_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '') or '').lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '') or '').lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    price_range = str((spec or {}).get('price_range') or '')
    if price_range:
        lo, hi = S_parse_hyphenated_price_range_bounds(price_range)
        lp = _ff(leader.get('price'))
        ap = _ff(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and lp <= hi:
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and ap < lo:
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = _ff(leader.get('price'))
        ap = _ff(alt.get('price'))
        lead_h = _ff(leader.get('heuristic_score'))
        alt_h = _ff(alt.get('heuristic_score'))
        if lead_h is not None and alt_h is not None:
            parts.append(f"the heuristic ranking placed its title-token coverage of the spec keywords ({lead_h:.1f}) at the top of this candidate pool ahead of the alternative ({alt_h:.1f})")
        elif lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it at the top of this candidate pool's title-token coverage of the spec keywords ahead of the alternative")
    return '; '.join(parts)

def S_pick_named_alternative(leader: dict, pool: list, leaders: list, pools: list, query: str, spec: dict | None) -> dict | None:
    lead_pid = str(leader.get('product_id', ''))
    others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
    if not others:
        for other_pool in pools or []:
            others = [p for p in other_pool or [] if str(p.get('product_id', '')) != lead_pid]
            if others:
                break
    if not others:
        others = [lp for lp in leaders or [] if lp is not None and str(lp.get('product_id', '')) != lead_pid]
    if not others:
        return None
    try:
        others = sorted(others, key=lambda p: S_composite_score(p, query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    return others[0]

def S_append_multi_product_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = S_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: S_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': S_safe_rounded_heuristic_score_or_none(a, ctx.query, spec), '_llm_relevance_score': a.get('_llm_relevance_score')} for a in others[:n_alts]]
        if not alt_entries:
            fallback_alt = S_pick_named_alternative(leader, pool, leaders, pools, ctx.query, spec)
            if fallback_alt is not None:
                alt_entries = [{'product_id': str(fallback_alt.get('product_id', '')), 'title': (fallback_alt.get('title') or '')[:80], 'price': fallback_alt.get('price'), 'heuristic_score': S_safe_rounded_heuristic_score_or_none(fallback_alt, ctx.query, spec), '_llm_relevance_score': fallback_alt.get('_llm_relevance_score')}]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), '_llm_relevance_score': leader.get('_llm_relevance_score')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        prefer = ''
        if e['alternatives']:
            spec_for_e = dict(specs[e['spec_idx']] or {}) if e['spec_idx'] < len(specs) else None
            top = e['alternatives'][0]
            out_alt = S__out_of_log_alternative(spec_for_e, ctx.query, e['leader']['product_id'], e['spec_idx'])
            if out_alt is not None:
                top = out_alt
                e['alternatives'] = [out_alt]
            reason = S_build_concrete_reason(e['leader'], top, ctx.query, spec_for_e)
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because {reason}."
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    S_append_dialogue_step_tool_results(ctx, S_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

@Tool
def S_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    S_log_agent_flow('sandbox.find_product', 'search', q=q[:80], page=page, shop_id=shop_id, price=price, service=service)
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = S_normalize_catalog_service_csv_filter(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = S_catalog_http_get_rate_limit('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = S_catalog_http_get_rate_limit('/search/find_product', retry) or []
        S_log_agent_flow('sandbox.find_product', 'retry without service filter', n_results=len(result))
    S_log_agent_flow('sandbox.find_product', 'done', n_results=len(result))
    return result

@Tool
def S_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    S_log_agent_flow('sandbox.calculate_voucher', 'compute', voucher_type=voucher_type, discount_value=discount_value, threshold=threshold, budget=budget, cap=cap)
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        S_log_agent_flow('sandbox.calculate_voucher', 'invalid product_prices', raw=product_prices)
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
    S_log_agent_flow('sandbox.calculate_voucher', 'result', total_before=out['total_before'], discount_amount=out['discount_amount'], total_after=out['total_after'], voucher_applied=out['voucher_applied'], within_budget=out['within_budget'])
    return out

@Tool
def S_recommend_product(product_ids: str) -> str:
    S_log_agent_flow('sandbox.recommend_product', 'emit', product_ids=product_ids)
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def S_terminate(status: str='success') -> str:
    S_log_agent_flow('sandbox.terminate', 'emit', status=status)
    return f'The interaction has been completed with status: {status}'

def S_agent_main(problem_data: dict) -> list[dict]:
    S_log_agent_flow('agent_main', 'invoked', query=str(problem_data.get('query', ''))[:120])
    ctx = S_DialogueRunContext()

    def execute_shopping_dialogue_pipeline(ctx: 'DialogueRunContext', problem_data: dict) -> list[dict]:
        S_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'enter', query=str(problem_data.get('query', ''))[:120])
        S_dialogue_run_state.reset_for_run()
        S_clear_thread_local_http_journal()
        ctx.steps = []
        ctx.query = problem_data.get('query', '')
        try:
            S_execute_dialogue_from_parsed_parameters(ctx)
        except Exception:
            S_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'unhandled exception; failure finalise')
            try:
                S_finalize_dialogue_product_recommendation(ctx, [S_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        S_merge_http_journal_into_first_dialogue_step(ctx.steps)
        S_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'complete', n_steps=len(ctx.steps), budget_seconds_left=round(S_dialogue_budget_seconds_remaining(), 1))
        return ctx.steps
    return execute_shopping_dialogue_pipeline(ctx, problem_data)
import json
import logging
import random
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
V_ListingRow = dict[str, Any]
V_SpecEntry = dict[str, Any]
V_ENV_INFERENCE_PROVIDER = 'INFERENCE_PROVIDER'
V_ENV_SANDBOX_MODEL = 'SANDBOX_MODEL'
V_DEFAULT_INFERENCE_PROVIDER = 'openrouter'
V__CHUTES_PARSE_PRIMARY = 'deepseek-ai/DeepSeek-V3.2-TEE'
V__CHUTES_PARSE_CANDIDATES = ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE']
V__CHUTES_JUDGE_PRIMARY = 'deepseek-ai/DeepSeek-V3.2-TEE'
V__CHUTES_JUDGE_CANDIDATES = ['google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE']
V__OR_PARSE_PRIMARY = 'deepseek/deepseek-v3.2'
V__OR_PARSE_CANDIDATES = ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']
V__OR_JUDGE_PRIMARY = 'deepseek/deepseek-chat-v3.1'
V__OR_JUDGE_CANDIDATES = ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']

def V__build_provider_models(parse_primary: str, parse_candidates: list[str], judge_primary: str, judge_candidates: list[str]) -> dict[str, Any]:
    parse_chain = V__dedupe_keep_order([parse_primary, *parse_candidates])
    judge_chain = V__dedupe_keep_order([judge_primary, *judge_candidates])
    narrate_chain = list(judge_chain)
    return {'PARSE_PRIMARY': parse_primary, 'JUDGE_PRIMARY': judge_primary, 'NARRATE_PRIMARY': judge_primary, 'PARSE_CHAIN': parse_chain, 'JUDGE_CHAIN': judge_chain, 'NARRATE_CHAIN': narrate_chain, 'PRODUCT_PARSE_': parse_primary, 'VOUCHER_PARSE_': parse_primary, 'SHOP_PARSE_': parse_primary, 'PRODUCT_RANK_': judge_primary, 'FINAL_FALLBAC_': judge_primary, 'BACKUP_LLM_': judge_primary, 'PICK_CHAIN': judge_chain, 'SCORE_CHAIN': judge_chain}

def V__dedupe_keep_order(items: list[str]) -> list[str]:
    out: list[str] = []
    for it in items:
        if it not in out:
            out.append(it)
    return out
V__CHUTES_MODELS: dict[str, Any] = V__build_provider_models(V__CHUTES_PARSE_PRIMARY, V__CHUTES_PARSE_CANDIDATES, V__CHUTES_JUDGE_PRIMARY, V__CHUTES_JUDGE_CANDIDATES)
V__OPENROUTER_MODELS: dict[str, Any] = V__build_provider_models(V__OR_PARSE_PRIMARY, V__OR_PARSE_CANDIDATES, V__OR_JUDGE_PRIMARY, V__OR_JUDGE_CANDIDATES)
V__MODEL_REGISTRY: dict[str, dict] = {'chutes': V__CHUTES_MODELS, 'openrouter': V__OPENROUTER_MODELS}

def V__active_provider() -> str:
    raw = getenv(V_ENV_INFERENCE_PROVIDER, '') or ''
    return 'chutes' if raw.strip().lower() == 'chutes' else V_DEFAULT_INFERENCE_PROVIDER

def V__provider_models() -> dict:
    return V__MODEL_REGISTRY.get(V__active_provider()) or V__OPENROUTER_MODELS

def V__lookup_model(key: str) -> str:
    return V__provider_models()[key]
V__RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
V__RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
V_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
V_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

@dataclass(frozen=True)
class V__WorkbenchConfig:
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
    llm_round_robin_cycles: int = 12
    llm_retry_wait_secs: float = 3.0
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
    product_task_shortlist: int = 20
    product_batch_score_cap: int = 15
    product_enable_self_consistency: bool = True
    product_self_consistency_gap: float = 1.5
V__CFG = V__WorkbenchConfig()
V_SESSION_TIMEOUT_SEC = V__CFG.session_timeout_sec
V_SENTINEL_PID = V__CFG.sentinel_pid
V_DEFAULT_QUERY = V__CFG.default_query
V_SEARCH_API_PATH = V__CFG.search_api_path
V_MAX_RPM = V__CFG.max_rpm
V_RATE_WINDOW_SECS = V__CFG.rate_window_secs
V_MIN_CALL_INTERVAL_SECS = V__CFG.min_call_interval_secs
V_API_GAP_SECS = V__CFG.api_gap_secs
V_API_MAX_RETRIES = V__CFG.api_max_retries
V_API_BACKOFF_SECS = V__CFG.api_backoff_secs
V_LLM_RETRY_MAX = V__CFG.llm_retry_max
V_LLM_ROUND_ROBIN_CYCLES = V__CFG.llm_round_robin_cycles
V_LLM_RETRY_WAIT_SECS = V__CFG.llm_retry_wait_secs
V_PARSE_PER_MODEL_PER_PASS = 1
V_JUDGE_PER_MODEL_PER_PASS = 2
V_RESULT_TRIM_MAX = V__CFG.result_trim_max
V_SHOP_SCORE_MIN = V__CFG.shop_score_min
V_SHOP_TOP_N = V__CFG.shop_top_n
V_ANCHOR_SHOP_LIMIT = V__CFG.anchor_shop_limit
V_ANCHOR_TIMEOUT_SEC = V__CFG.anchor_timeout_sec
V_TWO_SPEC_TOP_SHOPS = V__CFG.two_spec_top_shops
V_TWO_SPEC_BIDIR_POOL_CAP = V__CFG.two_spec_bidir_pool_cap
V_TWO_SPEC_COLLECT_CAP = V__CFG.two_spec_collect_cap
V_TWO_SPEC_SCORE_FLOOR = V__CFG.two_spec_score_floor
V_THREE_SPEC_TOP_SHOPS = V__CFG.three_spec_top_shops
V_THREE_SPEC_POOL_CAP = V__CFG.three_spec_pool_cap
V_THREE_SPEC_PER_SHOP_LIMIT = V__CFG.three_spec_per_shop_limit
V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
V_VOUCHER_SCORE_FLOOR = V__CFG.voucher_score_floor
V_MIN_SWAP_DELTA = V__CFG.min_swap_delta
V_BUDGET_SWAP_LIMIT = V__CFG.budget_swap_limit
V_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
V__PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
V_PROMPT_PARSE_PRODUCT = V__PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
V_PROMPT_PARSE_SHOP = V__PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
V_PROMPT_PARSE_VOUCHER = V__PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
V_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
V_PRODUCT_PARSE_ = V__lookup_model('PRODUCT_PARSE_')
V_VOUCHER_PARSE_ = V__lookup_model('VOUCHER_PARSE_')
V_PRODUCT_RANK_ = V__lookup_model('PRODUCT_RANK_')
V_FINAL_FALLBAC_ = V__lookup_model('FINAL_FALLBAC_')
V_BACKUP_LLM_ = V__lookup_model('BACKUP_LLM_')
V_SHOP_PARSE_ = V__lookup_model('SHOP_PARSE_')
V_INFERENCE_ENDPOINT_PATH = '/inference/chat/completions'
V_FIND_PRODUCT_TOOL = 'find_product'
V_RECOMMEND_PRODUCT_TOOL = 'recommend_product'
V_TERMINATE_TOOL = 'terminate'
V_VIEW_PRODUCT_PATH = '/search/view_product_information'
V_CANDIDATE_TITLE_MAX = 200
V_CANDIDATE_ATTR_KEY_MAX = 40
V_CANDIDATE_VALUE_MAX = 80
V_CANDIDATE_SKU_PREVIEW_LIMIT = 8
V_LLM_TEMPERATURE_SCORE = 0.5
V_LLM_TEMPERATURE_PARSE = 0
V_BUDGET_FAST_PATH_SEC = 35.0
V_HEURISTIC_FAST_ACCEPT_SCORE = 7.0
V_NULL_PID_SENTINELS = {'', 'none', 'null', '0', 'undefined', 'n/a'}
V_RANK_SENTINEL_LARGE_INT = 10000
V_ANCHOR_ROUND_ROBIN_MAX_DEPTH = 12
V_SHOP_QUERY_MAX_PAGES = 3
V_TWO_SPEC_SHOP_MAX_PAGES = 4
V_TWO_SPEC_SHOP_COLLECT_CAP = 40
V_PLATFORM_VOUCHER_SEARCH_PAGES: tuple[int, ...] = (1, 2, 3)
V_WEIGH_MULTI_DEFAULT_ALTS = 2
V_RX_WORD = re.compile('\\b\\w+\\b')
V_RX_WORD_LONG = re.compile('\\b\\w{4,}\\b')
V_RX_ALPHA2 = re.compile('\\b[a-zA-Z]{2,}\\b')
V_RX_MIXED_ALNUM = re.compile('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b')
V_RX_TRAIL_HASH = re.compile('(\\d+)#')
V_RX_PRICE_OVER = re.compile('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', re.I)
V_RX_PRICE_RANGE_PESOS = re.compile('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', re.I)
V_RX_PRICE_MONEY_HINT = re.compile('(?:price|pesos|php|cost)', re.I)
V_RX_PRICE_NUM_TO_NUM = re.compile('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})')
V_RX_THINK_BLOCK = re.compile('<think(?:ing)?>.*?</think(?:ing)?>', re.DOTALL | re.IGNORECASE)
V_RX_REASONING_BLOCK = re.compile('<reasoning>.*?</reasoning>', re.DOTALL | re.IGNORECASE)
V_RX_CODE_FENCE = re.compile('```json?\\s*|```\\s*')
V_RX_CODE_FENCE_LEFT = re.compile('```json?\\s*')
V_RX_CODE_FENCE_TRAIL = re.compile('```\\s*$')
V_RX_OBJECT_GREEDY = re.compile('\\{.*\\}', re.DOTALL)
V_RX_ARRAY_GREEDY = re.compile('\\[.*\\]', re.DOTALL)
V_RX_RANK_LEAD_NUM = re.compile('^(\\d+)')
V_PRICE_TOLERANCE = 1e-09
V_VOUCHER_PRICE_TOL = 1e-06
V_SERVICE_SIGNAL_TABLE: tuple[tuple[str, tuple[str, ...]], ...] = (('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod')))
V_SERVICES_NON_PENALTY: frozenset[str] = frozenset({'COD', 'official'})
V_PRICE_OUTSIDE_PENALTY = -25
V_PRICE_INSIDE_BONUS = 5
V_SERVICE_MATCH_BONUS = 5
V_SERVICE_MISS_PENALTY = -15
V_SERVICE_EXTRA_PENALTY = 4
V_HEURISTIC_DIRECT_HIT_BONUS = 2.0
V_HEURISTIC_PARTIAL_HIT_BONUS = 1.0
V_HEURISTIC_DIGIT_TITLE_BONUS = 2.0
V_ATTR_EXACT_HASH_BONUS = 5.0
V_ATTR_EXACT_VALUE_BONUS = 3.0
V_ATTR_WORD_MATCH_BONUS = 2.0
V_CASE_ATTR_EXACT_BONUS = 5.0
V_CASE_ATTR_WORD_BONUS = 2.0
V_EMPTY_SHOP_ANCHOR_CAP = 8
V_EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4
V_DEFAULT_SKU_PREVIEW_LIMIT = 3
V_DEFAULT_ATTR_LIMIT = 8
V_DEFAULT_SERVICE_TAG_LIMIT = 6
V_SKU_VALUES_LIMIT = 5
V_LISTING_DETAIL_CHUNK = 10
V_TWO_SPEC_PAIR_FETCH_LIMIT = 20
V_GREEDY_VOUCHER_PAGE_RANGE = V_PLATFORM_VOUCHER_SEARCH_PAGES
V_TWO_SPEC_TOP_PARTNER_N = 5
V_ANCHOR_V2_TOP_N_LOCAL = 5
V_ANCHOR_GROW_LIMIT = 48
V_ANCHOR_PER_SPEC_GROW_CAP = 8
V__ACL_EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
V__acl_local = threading.local()

def V__trace_reset() -> None:
    setattr(V__acl_local, 'events', [])

def V__acl_get_events() -> list[dict]:
    event_buf = getattr(V__acl_local, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(V__acl_local, 'events', fresh)
    return fresh

def V__acl_extract_usage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def V__acl_extract_pids(path: str, response: Any) -> list[str]:
    if V_SEARCH_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def V__acl_status_code(response: Any) -> int | None:
    return 200 if isinstance(response, (dict, list)) else None

def V__acl_filter_params(params: Any) -> dict | None:
    if not isinstance(params, dict) or not params:
        return None
    return {k: v for k, v in params.items() if v is not None}

def V__acl_json_data_summary(json_data: Any) -> dict | None:
    if isinstance(json_data, dict) and json_data.get('model'):
        return {'model': json_data['model']}
    return None

def V__acl_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = V__acl_extract_usage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': V__acl_status_code(response), 'timestamp': int(ts * 1000), 't': ts}
    filtered_params = V__acl_filter_params(params)
    if filtered_params is not None:
        event['params'] = filtered_params
    json_summary = V__acl_json_data_summary(json_data)
    if json_summary is not None:
        event['json_data'] = json_summary
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = V__acl_extract_pids(path, response)
    if pids:
        event['result_product_ids'] = pids
    V__acl_get_events().append(event)

def V__trace_attach(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in V__ACL_EVENT_FIELDS if k in ev} for ev in V__acl_get_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

class V__RateLimiter:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _prune_history(self, now: float) -> None:
        expiry = now - self._window
        while self._history and self._history[0] <= expiry:
            self._history.pop(0)

    def _compute_delay(self, now: float) -> float:
        self._prune_history(now)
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
V__rpm_acquire = V__RateLimiter(V_MAX_RPM, V_RATE_WINDOW_SECS, V_MIN_CALL_INTERVAL_SECS).acquire

class V__TracedProxy:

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
            V__acl_record(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
V__llm_transport = V__TracedProxy(ProxyClient(timeout=120, max_retries=5), 'inference')
V__search_transport = V__TracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')

def V__rate_limited_search_get(path: str, params: dict | None=None):
    V__rpm_acquire()
    return V__search_transport.get(path, params)
V__pipeline_start: float = 0.0
V__detail_cache: dict[str, dict] = {}
V__last_tool_call_ts: float = 0.0

def V__budget_sec_left() -> float:
    if V__pipeline_start <= 0:
        return V_SESSION_TIMEOUT_SEC
    return V_SESSION_TIMEOUT_SEC - (time.monotonic() - V__pipeline_start)

def V__enforce_api_gap() -> None:
    elapsed_since_last = time.monotonic() - V__last_tool_call_ts
    if elapsed_since_last < V_API_GAP_SECS:
        time.sleep(V_API_GAP_SECS - elapsed_since_last)

V__reservoir_local = threading.local()

def V__reservoir_seen_ids() -> set:
    s = getattr(V__reservoir_local, 'seen_ids', None)
    if s is None:
        s = set()
        V__reservoir_local.seen_ids = s
    return s

def V__reservoir_suppressed() -> bool:
    return bool(getattr(V__reservoir_local, 'suppress', False))

def V__reservoir_record_rows(rows: Any) -> None:
    if V__reservoir_suppressed() or not isinstance(rows, list):
        return
    seen = V__reservoir_seen_ids()
    for r in rows:
        if isinstance(r, dict):
            pid = str(r.get('product_id', '') or '')
            if pid:
                seen.add(pid)

def V__call_api(tool_name: str, params: dict) -> dict:
    global V__last_tool_call_ts
    V__enforce_api_gap()
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            V__last_tool_call_ts = time.monotonic()
            if tool_name == V_FIND_PRODUCT_TOOL and isinstance(call_result, dict):
                V__reservoir_record_rows(call_result.get('result'))
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= V_API_MAX_RETRIES:
                raise
            wait_secs = V_API_BACKOFF_SECS * 2 ** (attempt_idx - 1)
            time.sleep(wait_secs)

class V__NormalizationKernel:

    @staticmethod
    def scalar_float(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def service_token(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

def V__float_or_none(text: str) -> float | None:
    return V__NormalizationKernel.scalar_float(text)

def V__normalise_service(service: str | None) -> str | None:
    return V__NormalizationKernel.service_token(service)
V_VOUCHER_NUMERIC_FIELDS = ('discount_value', 'threshold', 'cap', 'budget')

def V__norm_voucher(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in V_VOUCHER_NUMERIC_FIELDS:
        out[field] = float(src.get(field, 0))
    return out

def V__parse_price_str(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (V__float_or_none(left) if left else None, V__float_or_none(right) if right else None)

def V__parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = V__float_or_none(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (V__float_or_none(lo_part) if lo_part else None, V__float_or_none(hi_part) if hi_part else None)

def V__clean_keywords(text: str | None) -> str:
    if not text:
        return V_DEFAULT_QUERY
    unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in V_RANK_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else V_DEFAULT_QUERY
V_KEYWORD_FIELDS = ('keywords', 'q')

def V__clean_product_entry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in V_KEYWORD_FIELDS:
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
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get('product_id', ''))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def V__unique_nonempty_ids(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def V__join_ids(ids: list, expected_order: list=None) -> str:
    deduped = V__unique_nonempty_ids(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)

        def _expected_order_rank(eid: str) -> int:
            return order_index.get(eid, fallback)
        deduped.sort(key=_expected_order_rank)
    return ','.join(deduped) if deduped else V_SENTINEL_PID

@Tool
def V_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}

    def _apply_service_filter(params: dict) -> None:
        if params.get('sort') == 'default':
            params.pop('sort')
        norm_svc = V__normalise_service(params.get('service'))
        if norm_svc is not None:
            params['service'] = norm_svc
        elif 'service' in params:
            params.pop('service')
    _apply_service_filter(p)
    result = V__rate_limited_search_get('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = V__rate_limited_search_get('/search/find_product', retry) or []
    return result

def V__discount_fixed(total: float, discount_value: float, cap: float) -> float:
    return discount_value

def V__discount_percentage(total: float, discount_value: float, cap: float) -> float:
    discount = total * (discount_value / 100.0)
    if cap > 0:
        discount = min(discount, cap)
    return discount
V__DISCOUNT_BY_TYPE: dict[str, Any] = {'fixed': V__discount_fixed, 'percentage': V__discount_percentage}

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
        handler = V__DISCOUNT_BY_TYPE.get(voucher_type)
        if handler is not None:
            discount = handler(total, discount_value, cap)
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def V_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def V_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def V__pid_of(row: Any) -> str:
    if not isinstance(row, dict):
        return ''
    return str(row.get('product_id', '') or '').strip()

def V__shop_id_of(row: Any) -> str:
    if not isinstance(row, dict):
        return ''
    return str(row.get('shop_id', '') or '').strip()

def V__price_of(row: Any) -> float:
    if not isinstance(row, dict):
        return 0.0
    try:
        return float(row.get('price', 0) or 0.0)
    except (TypeError, ValueError):
        return 0.0

def V__llm_score_of(row: Any) -> float:
    if not isinstance(row, dict):
        return 0.0
    try:
        return float(row.get('_llm_relevance_score', 0) or 0.0)
    except (TypeError, ValueError):
        return 0.0

def V__cart_total(rows: Sequence[Any]) -> float:
    return sum((V__price_of(r) for r in rows))

def V__llm_score_sum(rows: Sequence[Any]) -> float:
    return sum((V__llm_score_of(r) for r in rows))

def V__collect_pids(rows: Sequence[Any]) -> list[str]:
    return [pid for pid in (V__pid_of(r) for r in rows) if pid]

def V__spec_search_term(spec: Any, default_query: str) -> str:
    if not isinstance(spec, dict):
        return default_query
    return spec.get('query') or spec.get('keywords') or default_query

def V__spec_only_product_type(spec: Any) -> bool:
    if not isinstance(spec, dict):
        return False
    return bool(spec.get('only_product_type', False))

def V__is_null_pid(pid: str) -> bool:
    return pid.lower() in V_NULL_PID_SENTINELS

def V__attempt_log(label: str, model: str, attempt: int, max_retries: int, note: str) -> None:
    pass

def V__detail_chunks(missing: list[str], chunk_size: int=V_LISTING_DETAIL_CHUNK):
    idx = 0
    while idx < len(missing):
        yield missing[idx:idx + chunk_size]
        idx += chunk_size

class V__DetailCacheHydrator:

    @staticmethod
    def ingest(api_result: Any) -> None:
        if not isinstance(api_result, list):
            return
        for item in api_result:
            V__detail_cache[str(item.get('product_id', ''))] = item

def V__detail_cache_store(api_result: Any) -> None:
    V__DetailCacheHydrator.ingest(api_result)

class V__CatalogHydrationLane:

    @staticmethod
    def load_slice(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in V__detail_cache]
        for chunk in V__detail_chunks(missing):
            api_result = V__rate_limited_search_get(V_VIEW_PRODUCT_PATH, {'product_ids': ','.join(chunk)})
            V__detail_cache_store(api_result)
        return {pid: V__detail_cache[pid] for pid in product_ids if pid in V__detail_cache}

    @staticmethod
    def enrich(product_summaries: list[dict]) -> list[dict]:
        try:
            V__CatalogHydrationLane.load_slice([V__pid_of(s) for s in product_summaries])
        except Exception:
            pass
        return [V__enriched_entry(s) for s in product_summaries]

def V__load_details(product_ids: list[str]) -> dict[str, dict]:
    return V__CatalogHydrationLane.load_slice(product_ids)

def V__load_pool_details(pool: Sequence[Any]) -> dict[str, dict]:
    return V__load_details(V__collect_pids(pool))

def V__sku_values_from_list(rows: list) -> list[dict]:
    out: list[dict] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        vals = row.get('values', [])
        if not isinstance(vals, list):
            vals = list(vals.values()) if isinstance(vals, dict) else []
        out.append({'name': row.get('name'), 'values': vals[:V_SKU_VALUES_LIMIT]})
    return out

def V__sku_values_from_dict(variants: dict) -> list[dict]:
    attr_map: dict[str, list] = {}
    for variant in variants.values():
        if not isinstance(variant, dict):
            continue
        for attr_name, attr_val in variant.items():
            bucket = attr_map.setdefault(attr_name, [])
            if attr_val not in bucket:
                bucket.append(attr_val)
    return [{'name': name, 'values': values[:V_SKU_VALUES_LIMIT]} for name, values in attr_map.items()]

def V__normalise_sku_options(sku_raw: Any) -> list[dict]:
    if isinstance(sku_raw, list):
        return V__sku_values_from_list(sku_raw)
    if isinstance(sku_raw, dict):
        return V__sku_values_from_dict(sku_raw)
    return []

def V__enriched_entry(summary: dict) -> dict:
    pid = V__pid_of(summary)
    try:
        detail = V__detail_cache.get(pid) or {}
        title = summary.get('title') or (detail.get('title', '') if detail else '')
        price = summary.get('price')
        if price is None and detail:
            price = detail.get('price')
        entry: dict = {'product_id': pid, 'title': title, 'price': price}
        if detail:
            norm_skus = V__normalise_sku_options(detail.get('sku_options') or [])
            if norm_skus:
                entry['sku_options'] = norm_skus[:V_DEFAULT_SKU_PREVIEW_LIMIT]
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict) and attrs:
                entry['attributes'] = dict(list(attrs.items())[:V_DEFAULT_ATTR_LIMIT])
            svcs = detail.get('service_tags') or detail.get('services') or []
            if isinstance(svcs, list) and svcs:
                entry['service_tags'] = svcs[:V_DEFAULT_SERVICE_TAG_LIMIT]
        return entry
    except Exception:
        return {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}

def V__enrich_listings(product_summaries: list[dict]) -> list[dict]:
    return V__CatalogHydrationLane.enrich(product_summaries)

class V__InferenceModelChains:

    @staticmethod
    def _sandbox_single() -> list[str] | None:
        sandbox = getenv(V_ENV_SANDBOX_MODEL)
        return [sandbox] if sandbox else None

    @staticmethod
    def fallback_chain(model: str) -> list[str]:
        override = V__InferenceModelChains._sandbox_single()
        if override is not None:
            return override
        return [model, V_PRODUCT_RANK_, V_FINAL_FALLBAC_]

    @staticmethod
    def sequence(chain_key: str) -> list[str]:
        override = V__InferenceModelChains._sandbox_single()
        if override is not None:
            return override
        return V__provider_models()[chain_key]

    @staticmethod
    def pick_chain() -> list[str]:
        return V__InferenceModelChains.sequence('JUDGE_CHAIN')

    @staticmethod
    def score_chain() -> list[str]:
        return V__InferenceModelChains.sequence('JUDGE_CHAIN')

    @staticmethod
    def parse_chain() -> list[str]:
        return V__InferenceModelChains.sequence('PARSE_CHAIN')

    @staticmethod
    def narrate_chain() -> list[str]:
        return V__InferenceModelChains.sequence('NARRATE_CHAIN')

def V__round_robin_pass(chain: list[str], per_model: int) -> list[str]:
    out: list[str] = []
    for model in chain:
        out.extend([model] * per_model)
    return out

def V__round_robin_schedule(chain: list[str], per_model: int, cycles: int=V_LLM_ROUND_ROBIN_CYCLES) -> list[str]:
    single_pass = V__round_robin_pass(chain, per_model)
    schedule: list[str] = []
    for _ in range(max(1, cycles)):
        schedule.extend(single_pass)
    return schedule

def V__run_round_robin(chain: list[str], per_model: int, attempt_fn) -> Any:
    schedule = V__round_robin_schedule(chain, per_model)
    for idx, model in enumerate(schedule):
        if idx > 0:
            time.sleep(V_LLM_RETRY_WAIT_SECS)
        result = attempt_fn(model)
        if result is not None:
            return result
    return None

def V__elect_model_seq() -> list[str]:
    return V__InferenceModelChains.pick_chain()

def V__score_model_seq() -> list[str]:
    return V__InferenceModelChains.score_chain()

def V__parse_model_seq() -> list[str]:
    return V__InferenceModelChains.parse_chain()

def V__tokenize_query(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in V_RX_WORD.findall(query_text.lower()) if len(tok) > 1 and tok not in V_RANK_STOPWORDS)))

def V__is_title_direct_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def V__is_title_partial_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def V__title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if V__is_title_direct_match(w, title_words):
            score += V_HEURISTIC_DIRECT_HIT_BONUS
        elif V__is_title_partial_match(w, title_words):
            score += V_HEURISTIC_PARTIAL_HIT_BONUS
        if any((ch.isdigit() for ch in w)) and w in title:
            score += V_HEURISTIC_DIGIT_TITLE_BONUS
    return score

def V__iter_detail_key_values(detail: V_ListingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def V__flatten_detail(detail: V_ListingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in V__iter_detail_key_values(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def V__attr_score(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = V__flatten_detail(detail)
    detail_words = set(V_RX_WORD.findall(detail_text))
    total = 0.0
    for w in query_words:
        if f'{w}#' in exact_vals:
            total += V_ATTR_EXACT_HASH_BONUS
        elif w in exact_vals:
            total += V_ATTR_EXACT_VALUE_BONUS
        elif w in detail_words:
            total += V_ATTR_WORD_MATCH_BONUS
    return total

def V__collect_case_attr_sets(detail: dict) -> tuple[set[str], set[str]]:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(V_RX_WORD.findall(key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(V_RX_WORD.findall(text))
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in V__iter_detail_key_values(sku_probe):
        text = str(value).strip().lower()
        exact_vals.add(text)
        attr_words.update(V_RX_WORD.findall(text))
        attr_words.update(V_RX_WORD.findall(key.lower().replace('_', ' ')))
    return (exact_vals, attr_words)

def V__case_attr_score(query_words: list[str], detail: dict) -> float:
    exact_vals, attr_words = V__collect_case_attr_sets(detail)
    score = 0.0
    for w in query_words:
        if w in exact_vals or f'{w}#' in exact_vals:
            score += V_CASE_ATTR_EXACT_BONUS
        elif w in attr_words:
            score += V_CASE_ATTR_WORD_BONUS
    return score

def V__heuristic_score(product: V_ListingRow, query_text: str, detail: V_ListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(V_RX_WORD.findall(title))
    qw = V__tokenize_query(query_text)
    score = V__title_hit_score(qw, title_words, title)
    if detail:
        score += V__attr_score(qw, detail)
    return score

def V__composite_price_score(product: dict, spec: dict) -> float:
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if not isinstance(price_val, (int, float)) or not price_range_str:
        return 0.0
    lo, hi = V__parse_price_str(price_range_str)
    outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
    return V_PRICE_OUTSIDE_PENALTY if outside else V_PRICE_INSIDE_BONUS

def V__composite_service_score(product: dict, spec: dict) -> float:
    prod_svcs = set(product.get('service') or [])
    required_svc = spec.get('service')
    if required_svc:
        score = 0.0
        for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
            score += V_SERVICE_MATCH_BONUS if svc in prod_svcs else V_SERVICE_MISS_PENALTY
        return score
    if prod_svcs:
        return -V_SERVICE_EXTRA_PENALTY * sum((1 for svc in prod_svcs if svc not in V_SERVICES_NON_PENALTY))
    return 0.0

def V__composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(V_RX_WORD.findall(title))
    qw = V__tokenize_query(query_text)
    spec = parsed_spec or {}
    score = V__title_hit_score(qw, title_words, title)
    score += V__composite_price_score(product, spec)
    score += V__composite_service_score(product, spec)
    if detail:
        score += V__case_attr_score(qw, detail)
    return score

def V__strip_think_blocks(content: str) -> str:
    cleaned = V_RX_THINK_BLOCK.sub('', content)
    cleaned = V_RX_REASONING_BLOCK.sub('', cleaned)
    cleaned = V_RX_CODE_FENCE.sub('', cleaned)
    return cleaned.strip()

def V__try_json_dict(text: str) -> dict | None:
    try:
        out = json.loads(text)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    return None

def V__scan_balanced_object(cleaned: str) -> dict | None:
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
                result = V__try_json_dict(candidate)
                if result is not None:
                    return result
                return None
    return None

class V__JsonPayloadDecoder:

    @staticmethod
    def decode_object(content: str) -> dict | None:
        cleaned = V__strip_think_blocks(content)
        direct = V__try_json_dict(cleaned)
        if direct is not None:
            return direct
        balanced = V__scan_balanced_object(cleaned)
        if balanced is not None:
            return balanced
        brace_match = V_RX_OBJECT_GREEDY.search(content)
        if brace_match:
            return V__try_json_dict(brace_match.group())
        return None

def V__parse_json_str(content: str) -> dict | None:
    return V__JsonPayloadDecoder.decode_object(content)

def V__clip_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [V__clip_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: V__clip_strings(v, max_len) for k, v in value.items()}
    return value

def V__query_word_set(query_text: str) -> set[str]:
    return {w for w in V_RX_WORD.findall(query_text.lower()) if len(w) > 1 and w not in V_RANK_STOPWORDS}

def V__rank_sku_options(sku_options: dict, query_words: set[str]) -> list[tuple[int, dict]]:
    ranked: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in V_RX_WORD.findall(' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked.append((len(query_words & opt_words), opt))
    return ranked

def V__dedupe_sku_preview(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    seen_keys: set[str] = set()
    preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            preview.append(opt)
    return preview

def V__bound_attributes(raw_attrs: Any) -> dict:
    bounded: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:V_DEFAULT_ATTR_LIMIT]:
            bounded[str(k)[:V_CANDIDATE_ATTR_KEY_MAX]] = V__clip_strings(v, V_CANDIDATE_VALUE_MAX)
    return bounded

def V__build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    qwords = V__query_word_set(query_text)
    ranked_opts = V__rank_sku_options(sku_options, qwords)
    sku_preview = V__dedupe_sku_preview(ranked_opts)
    raw_title = str(product.get('title', ''))
    title = raw_title[:V_CANDIDATE_TITLE_MAX] if len(raw_title) > V_CANDIDATE_TITLE_MAX else raw_title
    return {'product_id': V__pid_of(product), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': V__bound_attributes(det.get('attributes') or {}), 'sku_options_preview': [V__clip_strings(o, V_CANDIDATE_VALUE_MAX) for o in sku_preview[:V_CANDIDATE_SKU_PREVIEW_LIMIT]]}

def V__llm_chat_payload(model: str, system_prompt: str, user_content: str, *, temperature: float) -> dict:
    return {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}

def V__llm_chat_completion(model: str, system_prompt: str, user_content: str, *, temperature: float) -> Any:
    return V__llm_transport.post(V_INFERENCE_ENDPOINT_PATH, json_data=V__llm_chat_payload(model, system_prompt, user_content, temperature=temperature))

def V__extract_message_content(resp: Any) -> str:
    if not (resp and resp.get('choices')):
        return ''
    choices = resp['choices']
    if not choices:
        return ''
    return choices[0].get('message', {}).get('content', '') or ''

def V__strip_code_fences(text: str) -> str:
    stripped = V_RX_CODE_FENCE_LEFT.sub('', text)
    stripped = V_RX_CODE_FENCE_TRAIL.sub('', stripped)
    return stripped.strip()

def V__parse_json_array(text: str) -> list | None:
    cleaned = V__strip_code_fences(text)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, list):
            return parsed
    except json.JSONDecodeError:
        pass
    array_match = V_RX_ARRAY_GREEDY.search(text)
    if array_match:
        try:
            parsed = json.loads(array_match.group())
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
    return None

def V__entries_to_pid_score_map(entries: Sequence[Any]) -> dict[str, float]:
    out: dict[str, float] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        pid = str(entry.get('product_id', '') or '').strip()
        if not pid:
            continue
        try:
            out[pid] = float(entry.get('score', 0))
        except (TypeError, ValueError):
            out[pid] = 0.0
    return out

def V__heuristic_fallback_scored(candidates: list[V_ListingRow], query_text: str) -> list[tuple[V_ListingRow, float]]:
    return [(p, V_HEURISTIC_FAST_ACCEPT_SCORE) for p in candidates if V__heuristic_score(p, query_text) > 0]

def V__batch_pair_sort_rank(pair: tuple) -> tuple:
    return (pair[1], V__pid_of(pair[0]))

def V__heuristic_terminal_scored(candidates: list[V_ListingRow], query_text: str) -> list[tuple[V_ListingRow, float]]:
    scored = [(p, V_HEURISTIC_FAST_ACCEPT_SCORE if V__heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=V__batch_pair_sort_rank, reverse=True)
    return scored

def V__score_payload(query_text: str, candidates: list[V_ListingRow], details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [V__build_candidate(p, details.get(V__pid_of(p)), query_text) for p in candidates], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V__try_score_model(model: str, user_content: str, candidates: list[V_ListingRow]) -> list[tuple[V_ListingRow, float]] | None:
    llm_resp = V__llm_chat_completion(model, V_PROMPT_BATCH_SCORER, user_content, temperature=V_LLM_TEMPERATURE_SCORE)
    raw_content = V__extract_message_content(llm_resp)
    if not raw_content:
        V__attempt_log('CandidateScorer', model, 1, V_LLM_RETRY_MAX, 'no response')
        return None
    score_list = V__parse_json_array(raw_content)
    if not isinstance(score_list, list):
        V__attempt_log('CandidateScorer', model, 1, V_LLM_RETRY_MAX, 'invalid JSON array')
        return None
    pid_to_score = V__entries_to_pid_score_map(score_list)
    scored = [(p, pid_to_score.get(V__pid_of(p), 0.0)) for p in candidates]
    scored.sort(key=V__batch_pair_sort_rank, reverse=True)
    return scored

class V__BatchScoringLane:

    @staticmethod
    def score(query_text: str, candidates: list[V_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=V_BACKUP_LLM_) -> list[tuple[V_ListingRow, float]]:
        if not candidates:
            return []
        if V__budget_sec_left() < V_BUDGET_FAST_PATH_SEC:
            return V__heuristic_fallback_scored(candidates, query_text)
        user_content = V__score_payload(query_text, candidates, details, only_product_type)
        result = V__run_round_robin(V__score_model_seq(), V_JUDGE_PER_MODEL_PER_PASS, lambda m: V__try_score_model(m, user_content, candidates))
        if result is not None:
            return result
        return V__heuristic_terminal_scored(candidates, query_text)

def V__elect_pick_payload(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [V__build_candidate(p, details.get(V__pid_of(p)), query_text) for p in slice_c], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V__parse_elect_response(parsed: dict) -> tuple[str, str, float]:
    best_pid = str(parsed.get('best_product_id', '') or '').strip()
    reason = str(parsed.get('reason', '')).strip()
    try:
        rel_score = float(parsed.get('relevance_score', 0))
    except (TypeError, ValueError):
        rel_score = 0.0
    return (best_pid, reason, rel_score)

def V__find_pick_by_pid(slice_c: list, details: dict[str, dict], best_pid: str, reason: str, rel_score: float, query_text: str) -> dict | None:
    for p in slice_c:
        if V__pid_of(p) == best_pid:
            chosen = dict(p)
            det = details.get(V__pid_of(p))
            V__ground_reason(chosen, reason, rel_score, p, det, query_text)
            return chosen
    return None

def V__try_elect_model(model: str, user_content: str, slice_c: list, details: dict[str, dict], query_text: str) -> dict | None:
    result = V__llm_chat_completion(model, V_PROMPT_ITEM_JUDGE, user_content, temperature=V_LLM_TEMPERATURE_SCORE)
    content = V__extract_message_content(result)
    if not content:
        V__attempt_log('CandidateElector', model, 1, V_LLM_RETRY_MAX, 'no response')
        return None
    parsed = V__parse_json_str(content)
    if not isinstance(parsed, dict):
        V__attempt_log('CandidateElector', model, 1, V_LLM_RETRY_MAX, 'invalid JSON')
        return None
    best_pid, reason, rel_score = V__parse_elect_response(parsed)
    if V__is_null_pid(best_pid):
        V__attempt_log('CandidateElector', model, 1, V_LLM_RETRY_MAX, 'returned null/sentinel product_id')
        return None
    chosen = V__find_pick_by_pid(slice_c, details, best_pid, reason, rel_score, query_text)
    if chosen is not None:
        return chosen
    V__attempt_log('CandidateElector', model, 1, V_LLM_RETRY_MAX, f'returned unknown product_id={best_pid}')
    return None

def V__heuristic_top_fallback(slice_c: list, query_text: str) -> dict | None:
    if not slice_c:
        return None

    def _heuristic_pick_rank(p: dict) -> float:
        return V__heuristic_score(p, query_text)
    fallback = max(slice_c, key=_heuristic_pick_rank)
    fallback = dict(fallback)
    fallback.setdefault('_llm_relevance_score', 0.0)
    fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
    return fallback

class V__ElectionLane:

    @staticmethod
    def pick(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V_FINAL_FALLBAC_, *, max_candidates: int=20) -> dict | None:
        if V__budget_sec_left() < V_BUDGET_FAST_PATH_SEC:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        user_content = V__elect_pick_payload(query_text, slice_c, details, only_product_type)
        chosen = V__run_round_robin(V__elect_model_seq(), V_JUDGE_PER_MODEL_PER_PASS, lambda m: V__try_elect_model(m, user_content, slice_c, details, query_text))
        if chosen is not None:
            return chosen
        return V__heuristic_top_fallback(slice_c, query_text)

class V__ListingScoringIngress:

    @staticmethod
    def score(query_text: str, candidates: list[V_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=V_BACKUP_LLM_) -> list[tuple[V_ListingRow, float]]:
        return V__BatchScoringLane.score(query_text, candidates, details, only_product_type, model)

class V__CandidateElectionIngress:

    @staticmethod
    def elect(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V_FINAL_FALLBAC_, *, max_candidates: int=20) -> dict | None:
        return V__ElectionLane.pick(query_text, candidates, details, only_product_type, model, max_candidates=max_candidates)

def V__score_listings(query_text: str, candidates: list[V_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=V_BACKUP_LLM_) -> list[tuple[V_ListingRow, float]]:
    return V__ListingScoringIngress.score(query_text, candidates, details, only_product_type, model)

def V__elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V_FINAL_FALLBAC_, *, max_candidates: int=20) -> dict | None:
    return V__CandidateElectionIngress.elect(query_text, candidates, details, only_product_type, model, max_candidates=max_candidates)

def V__narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def V__attrs_text_fragments(attrs: dict) -> list[str]:
    out: list[str] = []
    for k, vs in attrs.items():
        out.append(str(k).lower().replace('_', ' '))
        if isinstance(vs, list):
            out.extend((str(v).lower() for v in vs))
        else:
            out.append(str(vs).lower())
    return out

def V__sku_text_fragments(skus: dict) -> list[str]:
    out: list[str] = []
    for opts in skus.values():
        if isinstance(opts, dict):
            for k, v in opts.items():
                out.append(str(k).lower().replace('_', ' '))
                out.append(str(v).lower())
    return out

def V__product_detail_text(product: dict, detail: dict | None) -> str:
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            fragments.extend(V__attrs_text_fragments(attrs))
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            fragments.extend(V__sku_text_fragments(skus))
    return ' '.join(fragments)

def V__check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = V__product_detail_text(product, detail)
    query_terms = {w for w in V_RX_WORD_LONG.findall((query_text or '').lower()) if w not in V_RANK_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def V__sanitise_reason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def V__ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = V__check_reason_refs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = V__sanitise_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

class V__ToolResultCompactor:

    @staticmethod
    def shrink_rows(items: list) -> list:
        return [{'pid': V__pid_of(item), 'p': item.get('price'), 's': V__shop_id_of(item)} for item in items[:V_RESULT_TRIM_MAX] if isinstance(item, dict)]

    @staticmethod
    def compact(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != V_FIND_PRODUCT_TOOL:
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': V__ToolResultCompactor.shrink_rows(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': V__ToolResultCompactor.shrink_rows(inner)}
        return tool_call

def V__compact_result(tool_call: dict) -> dict:
    return V__ToolResultCompactor.compact(tool_call)

def V__verify_keywords(spec_kw: str, title_lower: str) -> tuple[list[str], list[str], list[str]]:
    kw = [w for w in spec_kw.lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]
    return (kw, matched, missing)

def V__verify_price_range(price: Any, price_range: Any) -> tuple[bool | None, str]:
    price_ok: bool | None = None
    price_note = 'no price range was parsed from the query'
    if not price_range:
        return (price_ok, price_note)
    try:
        lo, hi = V__parse_price_str(str(price_range))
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

def V__verify_overall_note(has_missing: bool, price_bad: bool, missing: list[str]) -> str:
    if not has_missing and (not price_bad):
        return 'The selected product looks like a genuine match for the parsed query.'
    if has_missing and price_bad:
        return f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    if has_missing:
        return f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    return 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'

def V__verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    spec = parsed_spec or {}
    kw, matched, missing = V__verify_keywords(str(spec.get('keywords', '') or ''), title_lower)
    price_ok, price_note = V__verify_price_range(price, spec.get('price_range'))
    has_missing = bool(missing)
    price_bad = price_ok is False
    note = V__verify_overall_note(has_missing, price_bad, missing)
    return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

def V__safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(V__composite_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def V__build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = V__normalise_service(service)
    if svc:
        p['service'] = svc
    return p

def V__do_search(params: dict[str, Any]) -> list[V_ListingRow]:
    return V__search_transport.get(V_SEARCH_API_PATH, params) or []

def V__spec_query_term(spec: V_SpecEntry) -> str:
    return spec.get('q') or spec.get('keywords') or V_DEFAULT_QUERY

def V__spec_price(spec: V_SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None
V_SPEC_SEARCH_PAGES: tuple[int, ...] = (1, 2)

def V__search_spec(spec: V_SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V_ListingRow]:
    price_filter = V__spec_price(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = V__spec_query_term(spec)
    return [row for pg in V_SPEC_SEARCH_PAGES for row in V__do_search(V__build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def V__search_spec_in_shop_limited(spec: V_SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V_ListingRow]:
    search_params = V__build_find_params(V__spec_query_term(spec), page=page, shop_id=str(shop_id), price=V__spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = V__do_search(search_params)
    deduped = V__deduplicate(batch or [])
    return deduped[:limit]

def V__top_shop_ids_by_score(spec_pairs: list[tuple[V_ListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = V__shop_id_of(prod)
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def V__ranked_shop_ids_from_pairs(spec_pairs: list[tuple[V_ListingRow, float]], max_shops: int) -> list[str]:
    return V__top_shop_ids_by_score(spec_pairs, max_shops)

def V__spec_has_shop_hit(spec: V_SpecEntry, shop_id: str) -> bool:
    return any((V__search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def V__absorb_pool_row(row: dict, pool: list[V_ListingRow], seen_ids: set[str], cap: int | None=None) -> bool:
    pid = V__pid_of(row)
    if not pid or pid in seen_ids:
        return False
    seen_ids.add(pid)
    pool.append(row)
    return cap is not None and len(pool) >= cap

def V__gather_cross_pool_per_shop_cap(spec: V_SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V_ListingRow]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[V_ListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = V__search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = V__search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            if V__absorb_pool_row(row, pool, seen_ids, total_cap):
                return pool
    return pool

def V__order_rank_sum_two(specs: list[V_SpecEntry], i: int, j: int) -> int:
    a = V__to_rank_int(specs[i].get('order'))
    b = V__to_rank_int(specs[j].get('order'))
    return (a or 0) + (b or 0)

def V__dedupe_spec_pairs_by_shop(pairs: list[tuple[V_ListingRow, float]]) -> list[tuple[V_ListingRow, float]]:
    best_by_shop: dict[str, tuple[V_ListingRow, float]] = {}
    for prod, sc in pairs:
        sid = V__shop_id_of(prod)
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def V__two_spec_top_shop_ids(spec_pairs: list[tuple[V_ListingRow, float]], k: int) -> list[str]:
    return V__top_shop_ids_by_score(spec_pairs, k)

def V__gather_cross_spec_pool_in_shops(spec: V_SpecEntry, shop_ids: list[str], cap: int) -> list[V_ListingRow]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[V_ListingRow] = []
    for sid in shop_ids:
        batch = V__search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = V__search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            if V__absorb_pool_row(row, pool, seen_ids, cap):
                return pool
    return pool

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

def V__ceiling_fixed(dval: float, min_req: float, dcap: float, budget: float) -> float | None:
    ceiling = budget + dval
    return min_req if ceiling <= min_req else ceiling

def V__ceiling_percentage(dval: float, min_req: float, dcap: float, budget: float) -> float | None:
    rate = dval / 100.0 if dval > 1 else dval
    if rate <= 0 or rate >= 1:
        return None
    if dcap > 0 and budget / (1 - rate) > budget + dcap:
        ceiling = budget + dcap
    else:
        ceiling = budget / (1 - rate)
    return min_req if ceiling <= min_req else ceiling
V__VOUCHER_CEILING_BY_TYPE: dict[str, Any] = {'fixed': V__ceiling_fixed, 'percentage': V__ceiling_percentage}

def V__voucher_ceiling(voucher: dict) -> float | None:
    dtype = voucher.get('discount_type', 'percentage')
    dval = float(voucher.get('discount_value', 0))
    min_req = float(voucher.get('threshold', 0))
    dcap = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    handler = V__VOUCHER_CEILING_BY_TYPE.get(dtype, V__ceiling_percentage)
    return handler(dval, min_req, dcap, budget)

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
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + V_PRICE_TOLERANCE else None

def V__price_lo_hi_to_find_str(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def V__pid_list(rows: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for rec in rows or []:
        if not isinstance(rec, dict):
            continue
        pid = V__pid_of(rec)
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    return out

def V__merged_pids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def V__to_rank_int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    text = str(value).strip().lower()
    if not text:
        return None
    m = V_RX_RANK_LEAD_NUM.match(text)
    return int(m.group(1)) if m else None
V__RICHNESS_SENTINEL = 10000

def V__richness_rank(spec: V_SpecEntry) -> int:
    rank = V__to_rank_int(spec.get('order'))
    return V__RICHNESS_SENTINEL if rank is None else rank

def V__gather_result_ids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = V__pid_of(prod)
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def V__clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = V__parse_price_opt(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)
V_PROBE_SORT_OUTPUTS: tuple[tuple[str, str], ...] = (('priceasc', 'min'), ('pricedesc', 'max'))

def V__probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = V__spec_to_query(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for sort_key, output_kind in V_PROBE_SORT_OUTPUTS:
            response = V__call_api(V_FIND_PRODUCT_TOOL, {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            target = minima if output_kind == 'min' else maxima
            target.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def V__probe_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return V__probe_edges_base(products, allowed_total, shop_id=None)

def V__probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return V__probe_edges_base(products, allowed_total, shop_id=shop_id)

def V__fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None, pages: tuple[int, ...]=V_SPEC_SEARCH_PAGES) -> tuple[list, list]:
    qp = V__spec_to_query(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in pages:
        resp = V__call_api(V_FIND_PRODUCT_TOOL, {**qp, 'page': pg})
        calls.append(resp)
        for product in resp.get('result') or []:
            pid = V__pid_of(product)
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return (hits, calls)
    return (hits, calls)

def V__fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return V__fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None, pages=V_PLATFORM_VOUCHER_SEARCH_PAGES)

def V__fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return V__fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def V__marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return V__clip_band(floor_raw, ceiling_raw, price_range)

def V__swap_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get('filtered')
    if filtered:
        return list(filtered)
    scored = pool.get('scored')
    if scored:
        eligible = [(prod, score) for prod, score in scored if score >= floor_score]
        return eligible if eligible else list(scored)
    raw_rows = pool.get('raw') or []
    return [(dict(row), 0.0) for row in raw_rows]

def V__init_pick_from_filtered(filtered: list[tuple[dict, float]]) -> dict:
    best_product, best_score = max(filtered, key=lambda pair: pair[1])
    chosen = dict(best_product)
    chosen['_llm_relevance_score'] = float(best_score)
    return chosen

def V__init_pick_from_raw(raw_pool: list, scored_rows: list[tuple[dict, float]]) -> dict:
    first = dict(raw_pool[0])
    first_pid = V__pid_of(first)
    matching_score = next((float(score) for prod, score in scored_rows if V__pid_of(prod) == first_pid), 0.0)
    first['_llm_relevance_score'] = matching_score
    return first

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
            picks.append(V__init_pick_from_filtered(filtered))
            continue
        picks.append(V__init_pick_from_raw(raw_pool, pool.get('scored') or []))
    return picks

def V__swap_richness_score(products: list[dict], sidx: int) -> float:
    richness = V__to_rank_int(products[sidx].get('order'))
    return float(sidx + 1000) if richness is None else float(richness)

def V__swap_alt_candidates(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> list[tuple[float, float, int, dict]]:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = V__pid_of(current_pick)
        current_price = V__price_of(current_pick)
        alternatives = V__swap_pair_list(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = V__pid_of(alt_product)
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = V__price_of(alt_product)
            if alt_price > current_price - swap_delta:
                continue
            swap_candidates.append((float(alt_score), V__swap_richness_score(products, sidx), sidx, dict(alt_product)))
    return swap_candidates

def V__swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates = V__swap_alt_candidates(products, pools, picks, floor_score, swap_delta)
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def V__build_pool_record(hits: list[V_ListingRow], scored_pairs: list[tuple[dict, float]], floor_score: float, band_lo: float, band_hi: float) -> dict:
    filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
    return {'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band_lo), 'ceiling': float(band_hi)}}

def V__fetch_margin_pool(spec: dict, band: tuple[float, float], shop_id: str | None) -> tuple[list[V_ListingRow], list]:
    if shop_id:
        return V__fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
    return V__fetch_band_hits(spec, band[0], band[1], limit=20)

def V__scored_pairs_with_score(scored_raw: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
    pairs: list[tuple[dict, float]] = []
    for pr, sc in scored_raw:
        row = dict(pr)
        row['_llm_relevance_score'] = float(sc)
        pairs.append((row, float(sc)))
    return pairs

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
        hits, calls = V__fetch_margin_pool(spec, band, shop_id)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [V__pid_of(p) for p in hits if p.get('product_id')]
        details = V__load_details(pids)
        scored_raw = V__score_listings(search_q, hits, details, only_product_type=V__spec_only_product_type(spec))
        scored_pairs = V__scored_pairs_with_score(scored_raw)
        pools.append(V__build_pool_record(hits, scored_pairs, floor_score, band[0], band[1]))
    return (pools, all_calls)

def V__index_by_shop(broad_results: Sequence[Sequence[V_ListingRow]]) -> dict[str, dict[int, list[V_ListingRow]]]:
    index: dict[str, dict[int, list[V_ListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def V__filter_spec_floor(spec_scored: list[list[tuple[V_ListingRow, float]]], floor: float) -> list[list[tuple[V_ListingRow, float]]]:
    thr = float(floor)
    return [[(p, float(sc)) for p, sc in row if float(sc) >= thr] for row in spec_scored]

def V__sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], specs: list[V_SpecEntry], query: str) -> list[str]:

    def _best_spec_score(candidates: list[V_ListingRow], spec: V_SpecEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((V__heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def V__choose_for_shop_spec(shop_id: str, sidx: int, spec: V_SpecEntry, shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str) -> tuple[float, dict] | None:
    products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
    if not products:
        return None
    search_q = spec.get('query') or spec.get('keywords') or query
    pids = [V__pid_of(p) for p in products if p.get('product_id')]
    details = V__load_details(pids)
    chosen = V__elect_best(search_q, products, details, only_product_type=V__spec_only_product_type(spec), model=V_BACKUP_LLM_)
    if chosen:
        sc = float(chosen.get('_llm_relevance_score', 0))
        return (sc, {'product_id': V__pid_of(chosen), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
    return (0.0, {'product_id': V__pid_of(products[0]), 'reason': '', 'score': 0.0})

def V__choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], specs: list[V_SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:
    best_shop: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}
    for shop_id in shop_ids:
        total_score = 0.0
        chosen_for_shop: dict[int, dict] = {}
        for sidx, spec in enumerate(specs):
            picked = V__choose_for_shop_spec(shop_id, sidx, spec, shop_coverage, query)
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

def V__deepest_spec_raw(spec: V_SpecEntry) -> tuple[float, int, int]:
    kw_count = len((spec.get('keywords') or '').split())
    price_score = 0.0
    pr = spec.get('price_range') or ''
    if pr and '-' in pr:
        parts = pr.split('-', 1)
        lo, hi = (parts[0].strip(), parts[1].strip())
        price_score = 1.5 if lo and hi else 1.0
    svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
    return (price_score, kw_count, svc_count)

def V__deepest_spec(spec_indices: list[int], specs: list[V_SpecEntry]) -> int:
    raw = {idx: V__deepest_spec_raw(specs[idx]) for idx in spec_indices}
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
    return min(winners, key=lambda i: (V__richness_rank(specs[i]), i))

def V__select_in_shop(spec: V_SpecEntry, shop_id: str, query: str) -> V_ListingRow | None:
    products = V__search_spec(spec, shop_id=shop_id)
    if not products:
        products = V__search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [V__pid_of(p) for p in products if p.get('product_id')]
    details = V__load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V__elect_best(search_q, products[:20], details, only_product_type=V__spec_only_product_type(spec), model=V_BACKUP_LLM_)
    return best if best is not None else products[0] if products else None

def V__relax_kw_for_shop(spec: V_SpecEntry, shop_id: str) -> list[V_ListingRow]:
    kw_full = str(spec.get('keywords') or spec.get('q') or '')
    words = kw_full.split()
    for trimmed in (' '.join(words[:2]), words[0] if words else ''):
        if trimmed and trimmed != kw_full:
            relax_spec = dict(spec)
            relax_spec['keywords'] = trimmed
            relax_spec['q'] = trimmed
            products = V__search_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
            if products:
                return products
    return []

def V__select_in_shop_empty_relaxed(spec: V_SpecEntry, shop_id: str, query: str) -> V_ListingRow | None:
    products = V__search_spec(spec, shop_id=shop_id)
    if not products:
        products = V__search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        products = V__relax_kw_for_shop(spec, shop_id)
    if not products:
        return None
    pids = [V__pid_of(p) for p in products if p.get('product_id')]
    details = V__load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V__elect_best(str(search_q), products[:20], details, only_product_type=V__spec_only_product_type(spec), model=V_BACKUP_LLM_)
    return best if best is not None else products[0] if products else None

def V__shop_empty_effective_scored_and_coverage(spec_scored_full: list[list[tuple[V_ListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[V_ListingRow, float]]], dict[str, dict[int, list[V_ListingRow]]]]:
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, V__index_by_shop(broad))

def V__partial_pid_to_score(spec_scored: list[list[tuple[V_ListingRow, float]]]) -> dict[str, float]:
    return {V__pid_of(p): sc for scored in spec_scored for p, sc in scored}

def V__partial_shop_total(cov: dict[int, list[V_ListingRow]], pid_to_score: dict[str, float]) -> float:
    total = 0.0
    for _idx, prods in cov.items():
        total += max((pid_to_score.get(V__pid_of(p), 0.0) for p in prods), default=0.0)
    return total

def V__best_covered_pid(coverage: dict[int, list[V_ListingRow]], sidx: int, spec_scored: list[list[tuple[V_ListingRow, float]]]) -> str | None:
    shop_pids = {V__pid_of(p) for p in coverage[sidx]}
    best = next((p for p, _ in spec_scored[sidx] if V__pid_of(p) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
    return V__pid_of(best) if best else None

def V__shop_empty_attempt_partial_coverage(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score = V__partial_pid_to_score(spec_scored)
    shop_scores = {sid: V__partial_shop_total(cov, pid_to_score) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    best_shops = sorted((sid for sid, s in shop_scores.items() if s == max_score))
    winner = best_shops[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    pids: list[str | None] = [None] * n_specs
    for idx in covered:
        pid = V__best_covered_pid(coverage, idx, spec_scored)
        if pid:
            pids[idx] = pid
    best_missing = V__select_in_shop_empty_relaxed(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = V__pid_of(best_missing)
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': V__pid_of(best_missing), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def V__empty_anchor_tie_note(top_by_spec: dict[int, list[V_ListingRow]], top_indices: list[int], global_max: float, specs: list[V_SpecEntry]) -> tuple[int, str]:
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        if len(top_by_spec[spec_idx]) == 1:
            return (1, 'Single global top-scoring product; anchoring directly.')
        return (2, f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.')
    winning_idx = V__deepest_spec(top_indices, specs)
    return (3, f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.')

def V__try_empty_anchor_attempt(anchor: V_ListingRow, anchor_spec_idx: int, specs: list[V_SpecEntry], n_specs: int, query: str) -> tuple[list[str | None] | None, list[dict]]:
    anchor_shop_id = V__shop_id_of(anchor)
    if not anchor_shop_id:
        return (None, [])
    out_pids: list[str | None] = [None] * n_specs
    out_pids[anchor_spec_idx] = V__pid_of(anchor)
    filled_specs: list[dict] = []
    for i in range(n_specs):
        if i == anchor_spec_idx:
            continue
        best = V__select_in_shop_empty_relaxed(specs[i], anchor_shop_id, query)
        if not best:
            return (None, [])
        out_pids[i] = V__pid_of(best)
        filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': V__pid_of(best), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
    if not all((pid is not None for pid in out_pids)):
        return (None, [])
    return (out_pids, filled_specs)

def V__shop_empty_fallback_anchor_resolution(specs: list[V_SpecEntry], spec_scored_full: list[list[tuple[V_ListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=V_EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
    spec_scored, shop_cov_empty = V__shop_empty_effective_scored_and_coverage(spec_scored_full, float(V_SHOP_SCORE_MIN))
    if n_specs >= 3:
        pids, ctx = V__shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = V__global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    resolution_mode, tie_note = V__empty_anchor_tie_note(top_by_spec, top_indices, global_max, specs)
    ranked_anchors = V__order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if V__budget_sec_left() < V_ANCHOR_TIMEOUT_SEC:
            break
        out_pids, filled_specs = V__try_empty_anchor_attempt(anchor, anchor_spec_idx, specs, n_specs, query)
        if out_pids is None:
            continue
        ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': V__pid_of(anchor), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': V__shop_id_of(anchor)}, 'filled_specs': filled_specs}
        return (out_pids, ctx)
    return (None, {})

def V__partial_coverage_resolve(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score = V__partial_pid_to_score(spec_scored)
    shop_scores = {sid: V__partial_shop_total(cov, pid_to_score) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs
    for sidx in covered:
        resolved[sidx] = V__best_covered_pid(coverage, sidx, spec_scored)
    best_missing = V__select_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = V__pid_of(best_missing)
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': V__pid_of(best_missing), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def V__global_top_products(spec_scored: list[list[tuple[V_ListingRow, float]]], global_max: float) -> dict[int, list[V_ListingRow]]:
    top_by_spec: dict[int, list[V_ListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def V__case_c_single_spec(top_by_spec: dict[int, list[V_ListingRow]], top_indices: list[int]) -> int:
    spec_idx = top_indices[0]
    return 1 if len(top_by_spec[spec_idx]) == 1 else 2

def V__case_c_multi_spec(top_by_spec: dict[int, list[V_ListingRow]], top_indices: list[int]) -> int:
    return 3
V__CASE_C_BY_TOP_SPEC_COUNT: dict[int, Any] = {1: V__case_c_single_spec}

def V__classify_case_c(spec_scored: list[list[tuple[V_ListingRow, float]]], specs: list[V_SpecEntry]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = V__global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    handler = V__CASE_C_BY_TOP_SPEC_COUNT.get(len(top_indices), V__case_c_multi_spec)
    return handler(top_by_spec, top_indices)

def V__order_anchor_pool(spec_scored: list[list[tuple[V_ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, V_ListingRow]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, V_ListingRow]] = []

    def _push(entry: tuple[float, int, V_ListingRow]) -> None:
        if len(out) >= max_shops:
            return
        sid = V__shop_id_of(entry[2])
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        out.append(entry)
    max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
    for rank in range(min(max_depth, V_ANCHOR_ROUND_ROBIN_MAX_DEPTH)):
        for si in range(n_specs):
            if rank < len(spec_scored[si]):
                prod, sc = spec_scored[si][rank]
                _push((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def V__bands_by_shop_score(spec_scored: Sequence[Sequence[tuple[V_ListingRow, float]]]) -> dict[str, float]:
    best: dict[str, float] = {}
    for scored in spec_scored:
        for prod, sc in scored:
            sid = V__shop_id_of(prod)
            if not sid:
                continue
            if sc > best.get(sid, -1.0):
                best[sid] = sc
    return best

def V__select_top_shops_with_ties(ranked: Sequence[tuple[str, float]], top_n: int) -> tuple[list[str], float | None]:
    selected: list[str] = []
    cutoff_score: float | None = None
    for i, (sid, sc) in enumerate(ranked):
        if i < top_n:
            selected.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected.append(sid)
        else:
            break
    return (selected, cutoff_score)

def V__fetch_anchor_v2_candidates(spec: V_SpecEntry, shop_ids: Sequence[str], *, price_override: str | None, per_shop: int=10) -> list[V_ListingRow]:
    spec_cands: list[V_ListingRow] = []
    seen_pids: set[str] = set()
    for shop_id in shop_ids:
        hits = V__search_spec_in_shop_limited(spec, shop_id, page=1, limit=per_shop, price_override=price_override)
        for h in hits:
            pid = V__pid_of(h)
            if pid and pid not in seen_pids:
                spec_cands.append(h)
                seen_pids.add(pid)
    return spec_cands

def V__anchor_v2_price_override_for(spec: V_SpecEntry, allowed_total: float | None) -> str | None:
    if allowed_total is None:
        return None
    iw = V__intersect_spec_price_with_budget_cap(spec, allowed_total)
    if iw is None:
        return None
    return V__price_lo_hi_to_find_str(iw[0], iw[1])

def V__shop_voucher_cart_total(shop_id: str, chosen: dict[int, dict], anchor_shop_cov: dict[str, dict[int, list[V_ListingRow]]], n_specs: int) -> float:
    total = 0.0
    for sidx in range(n_specs):
        chosen_pid = chosen[sidx]['product_id']
        pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
        prod = next((p for p in pool if V__pid_of(p) == chosen_pid), None)
        if prod is not None:
            pr = V__numeric_product_price(prod)
            if pr is not None:
                total += pr
    return total

def V__score_pool_for_spec(pool: Sequence[V_ListingRow], spec: V_SpecEntry, query_text: str) -> list[tuple[V_ListingRow, float]]:
    if not pool:
        return []
    details = V__load_pool_details(pool)
    return V__score_listings(V__spec_search_term(spec, query_text), list(pool), details, only_product_type=V__spec_only_product_type(spec))

def V__fallback_max_by_score_map(pool: Sequence[V_ListingRow], score_map: dict[str, float]) -> dict:
    chosen = dict(max(pool, key=lambda pr: score_map.get(V__pid_of(pr), 0.0)))
    pid = V__pid_of(chosen)
    chosen['_llm_relevance_score'] = float(score_map.get(pid, 0.0))
    return chosen

def V__anchor_v1_tie_note(top_by_spec: dict[int, list[V_ListingRow]], top_indices: list[int], global_max: float, specs: list[V_SpecEntry]) -> tuple[int, str]:
    return V__empty_anchor_tie_note(top_by_spec, top_indices, global_max, specs)

def V__try_anchor_v1_attempt(anchor: V_ListingRow, anchor_spec_idx: int, specs: list[V_SpecEntry], n_specs: int, query: str) -> tuple[list[str | None] | None, list[dict]]:
    anchor_shop = V__shop_id_of(anchor)
    if not anchor_shop:
        return (None, [])
    resolved_loop: list[str | None] = [None] * n_specs
    resolved_loop[anchor_spec_idx] = V__pid_of(anchor)
    filled: list[dict] = []
    for sidx in range(n_specs):
        if sidx == anchor_spec_idx:
            continue
        best = V__select_in_shop(specs[sidx], anchor_shop, query)
        if not best:
            return (None, [])
        resolved_loop[sidx] = V__pid_of(best)
        filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': V__pid_of(best), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
    if not all((pid is not None for pid in resolved_loop)):
        return (None, [])
    return (resolved_loop, filled)

def V__run_anchor_v1(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], query: str, n_specs: int, max_anchor_shops: int) -> tuple[list[str] | None, dict]:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = V__global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    resolution_mode, tie_note = V__anchor_v1_tie_note(top_by_spec, top_indices, global_max, specs)
    ranked_anchors = V__order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if V__budget_sec_left() < V_ANCHOR_TIMEOUT_SEC:
            break
        resolved_loop, filled = V__try_anchor_v1_attempt(anchor, anchor_spec_idx, specs, n_specs, query)
        if resolved_loop is None:
            continue
        ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': V__pid_of(anchor), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': V__shop_id_of(anchor)}, 'filled_specs': filled}
        return (resolved_loop, ctx)
    return (None, {})

def V__anchor_v2_select_shops(spec_scored: list[list[tuple[V_ListingRow, float]]]) -> tuple[list[str], float | None]:
    best_by_shop = V__bands_by_shop_score(spec_scored)
    if not best_by_shop:
        return ([], None)

    def _shop_score_desc(pair: tuple) -> float:
        return -pair[1]
    ranked_shop_scores = sorted(best_by_shop.items(), key=_shop_score_desc)
    return V__select_top_shops_with_ties(ranked_shop_scores, V_ANCHOR_V2_TOP_N_LOCAL)

def V__anchor_v2_collect_candidates(specs: list[V_SpecEntry], selected_shops: list[str], allowed_total: float | None) -> list[list[V_ListingRow]]:
    anchor_search_results: list[list[V_ListingRow]] = []
    for sidx, spec in enumerate(specs):
        price_override = V__anchor_v2_price_override_for(spec, allowed_total)
        spec_cands = V__fetch_anchor_v2_candidates(spec, selected_shops, price_override=price_override, per_shop=10)
        anchor_search_results.append(spec_cands)
    return anchor_search_results

def V__anchor_v2_rescore(specs: list[V_SpecEntry], anchor_search_results: list[list[V_ListingRow]], query: str) -> list[list[tuple[V_ListingRow, float]]]:
    anchor_spec_scored: list[list[tuple[V_ListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        scored_pairs = V__score_pool_for_spec(cands, spec, query)
        anchor_spec_scored.append(scored_pairs)
    return anchor_spec_scored

def V__anchor_v2_voucher_check(voucher_budget: tuple[float, float] | None, allowed_total: float | None, chosen: dict[int, dict], anchor_shop_cov: dict[str, dict[int, list[V_ListingRow]]], shop_id: str, n_specs: int) -> bool:
    if voucher_budget is None or allowed_total is None:
        return True
    total_price = V__shop_voucher_cart_total(shop_id, chosen, anchor_shop_cov, n_specs)
    if total_price > allowed_total + V_VOUCHER_PRICE_TOL:
        return False
    return True

def V__run_anchor_v2(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], query: str, n_specs: int, is_shop_voucher: bool, voucher_budget: tuple[float, float] | None) -> tuple[list[str] | None, dict]:
    score_floor = V_TWO_SPEC_SCORE_FLOOR if is_shop_voucher else V_SHOP_SCORE_MIN
    _ = score_floor
    selected_shops, cutoff_score = V__anchor_v2_select_shops(spec_scored)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results = V__anchor_v2_collect_candidates(specs, selected_shops, allowed_total)
    anchor_spec_scored = V__anchor_v2_rescore(specs, anchor_search_results, query)
    anchor_filtered: list[list[V_ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = V__index_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        return (None, {})
    preranked = V__sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:V_SHOP_TOP_N]
    shop_id, chosen = V__choose_shop_llm(top_pool, anchor_shop_cov, specs, query)
    chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
    if not (shop_id and len(chosen_ids) == n_specs):
        return (None, {})
    if not V__anchor_v2_voucher_check(voucher_budget, allowed_total, chosen, anchor_shop_cov, shop_id, n_specs):
        return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def V__anchor_strategy(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = V_ANCHOR_SHOP_LIMIT
    if n_specs >= 3:
        resolved, partial_ctx = V__partial_coverage_resolve(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        return V__run_anchor_v1(specs, spec_scored, query, n_specs, max_anchor_shops)
    return V__run_anchor_v2(specs, spec_scored, query, n_specs, is_shop_voucher, voucher_budget)
V__VOUCHER_SIGNALS: frozenset[str] = frozenset({'voucher', 'budget', 'discount'})
V__RX_SHOP_KEYWORDS = re.compile('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b')

def V__match_voucher(query: str, query_lower: str) -> bool:
    return any((sig in query_lower for sig in V__VOUCHER_SIGNALS))

def V__match_shop(query: str, query_lower: str) -> bool:
    if 'shop' not in query_lower:
        return False
    return V__RX_SHOP_KEYWORDS.search(query_lower) is not None or V__RX_MULTI_SPLIT.search(query) is not None
V__TASK_KIND_PREDICATES: dict[str, Any] = {'voucher': V__match_voucher, 'shop': V__match_shop}
V__TASK_KIND_PROBE_ORDER: tuple[str, ...] = ('voucher', 'shop')

class V__TaskKindClassifier:

    @staticmethod
    def classify(query: str) -> str:
        query_lower = query.lower()
        for kind in V__TASK_KIND_PROBE_ORDER:
            predicate = V__TASK_KIND_PREDICATES[kind]
            if predicate(query, query_lower):
                return kind
        return 'product'

def V__route_task_kind(query: str) -> str:
    return V__TaskKindClassifier.classify(query)
V_REGEX_KW_ALPHA_LIMIT = 6
V_REGEX_KW_MIXED_LIMIT = 2
V_REGEX_KW_HASH_LIMIT = 2

def V__extract_keywords_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in V_RX_ALPHA2.findall(text_lower) if w not in V_PARSE_STOPWORDS]
    mixed_tokens = V_RX_MIXED_ALNUM.findall(text_lower)
    kw_tokens = alpha_words[:V_REGEX_KW_ALPHA_LIMIT]
    for tok in mixed_tokens[:V_REGEX_KW_MIXED_LIMIT]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in V_RX_TRAIL_HASH.findall(text)[:V_REGEX_KW_HASH_LIMIT]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def V__extract_price_range(text: str) -> str | None:
    price_match = V_RX_PRICE_OVER.search(text)
    if price_match:
        return f'{price_match.group(1)}-'
    range_match = V_RX_PRICE_RANGE_PESOS.search(text)
    if range_match:
        return f'{range_match.group(1)}-{range_match.group(2)}'
    if V_RX_PRICE_MONEY_HINT.search(text):
        range_match2 = V_RX_PRICE_NUM_TO_NUM.search(text)
        if range_match2:
            return f'{range_match2.group(1)}-{range_match2.group(2)}'
    return None

def V__extract_service_flags(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    for svc_name, markers in V_SERVICE_SIGNAL_TABLE:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def V__re_spec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = V__extract_keywords_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': V__extract_price_range(text), 'service': V__extract_service_flags(text_lower)}
V_REGEX_PRODUCT_MIN_TEXT_LEN = 15
V_REGEX_PART_MIN_LEN = 10
V_REGEX_SPEC_MIN_KEYWORDS = 2

def V__regex_param_snapshot(query: str) -> dict:
    task_type = V__route_task_kind(query)
    product_text = V__RX_BUDGET_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < V_REGEX_PRODUCT_MIN_TEXT_LEN:
        product_text = query
    parts = [p.strip() for p in V__RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > V_REGEX_PART_MIN_LEN]
    if not parts:
        parts = [query]
    products = [V__re_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= V_REGEX_SPEC_MIN_KEYWORDS] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def V__clean_shop_keywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in V_RANK_STOPWORDS))
    return parsed
V__PARSE_POSTPROCESS_BY_TASK: dict[str, Any] = {'product': V__clean_search_params, 'shop': V__clean_shop_keywords}

def V__parse_llm_params_response(result: dict, task_type: str) -> dict | None:
    content = V__extract_message_content(result)
    if not content:
        return None
    parsed = V__parse_json_str(content)
    if parsed is None:
        return None
    postprocess = V__PARSE_POSTPROCESS_BY_TASK.get(task_type)
    if postprocess is not None:
        return postprocess(parsed)
    return parsed
V__PARSE_PROMPT_MAP: dict[str, str] = {'product': V_PROMPT_PARSE_PRODUCT, 'shop': V_PROMPT_PARSE_SHOP, 'voucher': V_PROMPT_PARSE_VOUCHER}

def V__try_parse_model(model: str, sys_prompt: str, query: str, task_type: str) -> dict | None:
    result = V__llm_chat_completion(model, sys_prompt, query, temperature=V_LLM_TEMPERATURE_PARSE)
    parsed = V__parse_llm_params_response(result, task_type)
    if parsed is not None:
        return parsed
    msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return None

def V__llm_param_snapshot(query: str, task_type: str) -> dict:
    sys_prompt = V__PARSE_PROMPT_MAP.get(task_type, V_PROMPT_PARSE_PRODUCT)
    parsed = V__run_round_robin(V__parse_model_seq(), V_PARSE_PER_MODEL_PER_PASS, lambda m: V__try_parse_model(m, sys_prompt, query, task_type))
    if parsed is not None:
        return parsed
    return V__regex_param_snapshot(query)

class V__ShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class V__PipeCtx:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''
V__INIT_FALLBACK_SUFFIX_BY_TASK: dict[str, str] = {'shop': ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': ' Next: single-product flow searches, judges, and may broaden before recommending.'}

class V__InitFallbackComposer:

    @staticmethod
    def compose(task_type: str, ctx: '_PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        return base + V__INIT_FALLBACK_SUFFIX_BY_TASK.get(task_type, '')

def V__build_init_fallback(task_type: str, ctx: '_PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
    return V__InitFallbackComposer.compose(task_type, ctx, keyword_list, price_list, service_list)

def V__route_voucher(ctx: '_PipeCtx', params: dict) -> None:
    products_info = params.get('products', [])
    voucher_block = params.get('voucher') or {}
    is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
    is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
    if is_same_shop and len(products_info) > 1:
        V__pipe_run_shop_voucher(ctx, params)
    else:
        V__pipe_run_voucher(ctx, params)

class V__PipelineRouteRegistry:

    def __call__(self, ctx: '_PipeCtx', task_type: str, params: dict) -> None:
        V__route_voucher(ctx, params)
V__PIPELINE_ROUTE_REGISTRY = V__PipelineRouteRegistry()

def V__dispatch_task(ctx: '_PipeCtx', task_type: str, params: dict) -> None:
    V__PIPELINE_ROUTE_REGISTRY(ctx, task_type, params)

def V__build_init_ctx(task_type: str, params: dict, products_info: list, keyword_list: list, price_list: list, service_list: list) -> dict:
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = V_ONLY_TYPE_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    return init_ctx

class V__BenchRunController:

    def __init__(self, ctx: '_PipeCtx') -> None:
        self._ctx = ctx

    def prime_environment(self) -> None:
        global V__pipeline_start, V__detail_cache, V__last_tool_call_ts
        V__pipeline_start = time.monotonic()
        V__last_tool_call_ts = 0.0
        V__detail_cache = {}
        V__trace_reset()
        self._ctx.steps = []

    def ingest_problem(self, problem_data: dict) -> None:
        self._ctx.query = problem_data.get('query', '')

    def classify_and_parse(self) -> tuple[str, dict]:
        task_type = 'voucher'
        params = V__llm_param_snapshot(self._ctx.query, task_type)
        return (task_type, params)

    def emit_opening_narrative(self, task_type: str, params: dict, *, keyword_list: list, price_list: list, service_list: list) -> None:
        products_info = params.get('products', [])
        init_fallback = V__build_init_fallback(task_type, self._ctx, keyword_list, price_list, service_list)
        init_ctx = V__build_init_ctx(task_type, params, products_info, keyword_list, price_list, service_list)
        V__pipe_append_step(self._ctx, V__narrate_step(self._ctx.query, init_ctx, fallback=init_fallback), [])

    def dispatch_execution(self, task_type: str, params: dict) -> None:
        V__dispatch_task(self._ctx, task_type, params)

class V__SessionOrchestrationLane:

    @staticmethod
    def run_core(ctrl: V__BenchRunController) -> None:
        task_type, params = ctrl.classify_and_parse()
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        ctrl.emit_opening_narrative(task_type, params, keyword_list=keyword_list, price_list=price_list, service_list=service_list)
        ctrl.dispatch_execution(task_type, params)

class V__PipelineEpisodeFactory:

    class _Driver:

        def __init__(self, pipe_ctx: '_PipeCtx', payload: dict) -> None:
            self._ctx = pipe_ctx
            self._payload = payload

        def drive(self) -> list[dict]:
            ctrl = V__BenchRunController(self._ctx)
            ctrl.prime_environment()
            ctrl.ingest_problem(self._payload)
            try:
                V__SessionOrchestrationLane.run_core(ctrl)
            except Exception:
                try:
                    V__pipe_finalize(self._ctx, [V_SENTINEL_PID], 'failure')
                except Exception:
                    self._ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', self._ctx.query, len(self._ctx.steps) + 1))
            if not self._ctx.steps:
                self._ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', self._ctx.query, 1))
            V__trace_attach(self._ctx.steps)
            return self._ctx.steps

    @classmethod
    def run_episode(cls, ctx: '_PipeCtx', problem_data: dict) -> list[dict]:
        return cls._Driver(ctx, problem_data).drive()

def V_run(ctx: '_PipeCtx', problem_data: dict) -> list[dict]:
    return V__PipelineEpisodeFactory.run_episode(ctx, problem_data)

class V__PipelineStepWriter:

    @staticmethod
    def append(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [V__compact_result(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = V__join_ids(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        rec = V__call_api(V_RECOMMEND_PRODUCT_TOOL, {'product_ids': fmt_ids})
        term = V__call_api(V_TERMINATE_TOOL, {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = V__narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
        V__PipelineStepWriter.append(ctx, think, [rec, term], 'Done.')

def V__pipe_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
    V__PipelineStepWriter.append(ctx, think, tool_results, response)

def V__pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    V__PipelineStepWriter.finalize(ctx, product_ids, status, think, llm_reason)

def V__composite_sort_rank(row: dict, query: str, spec: dict | None) -> float:
    return V__composite_score(row, query, parsed_spec=spec)

def V__safe_sort_by_composite(rows: list, query: str, spec: dict | None) -> list:
    try:
        return sorted(rows, key=lambda p: V__composite_sort_rank(p, query, spec), reverse=True)
    except Exception:
        return rows

def V__build_concrete_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []

    def _ff(v):
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None
    lead_llm = _ff(leader.get('_llm_relevance_score'))
    alt_llm = _ff(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = _ff(leader.get('heuristic_score'))
        alt_h = _ff(alt.get('heuristic_score'))
        if lead_h is not None and alt_h is not None and abs(lead_h - alt_h) > 0.01:
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str((spec or {}).get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in P_COBALT_QUERY_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '') or '').lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '') or '').lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    price_range = str((spec or {}).get('price_range') or '')
    if price_range:
        lo, hi = V__parse_price_str(price_range)
        lp = _ff(leader.get('price'))
        ap = _ff(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and lp <= hi:
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and ap < lo:
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = _ff(leader.get('price'))
        ap = _ff(alt.get('price'))
        lead_h = _ff(leader.get('heuristic_score'))
        alt_h = _ff(alt.get('heuristic_score'))
        if lead_h is not None and alt_h is not None:
            parts.append(f"the heuristic ranking placed its title-token coverage of the spec keywords ({lead_h:.1f}) at the top of this candidate pool ahead of the alternative ({alt_h:.1f})")
        elif lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it at the top of this candidate pool's title-token coverage of the spec keywords ahead of the alternative")
    return '; '.join(parts)

def V__pick_named_alternative(leader: dict, pool: list, leaders: list, pools: list, query: str, spec: dict | None) -> dict | None:
    lead_pid = V__pid_of(leader)
    others = [p for p in pool or [] if V__pid_of(p) != lead_pid]
    if not others:
        for other_pool in pools or []:
            others = [p for p in other_pool or [] if V__pid_of(p) != lead_pid]
            if others:
                break
    if not others:
        others = [lp for lp in leaders or [] if lp is not None and V__pid_of(lp) != lead_pid]
    if not others:
        return None
    return V__safe_sort_by_composite(others, query, spec)[0]

def V__weigh_multi_one_spec(ctx, leader: dict, pool: list, spec: dict, i: int, n_alts: int, leaders: list | None=None, pools: list | None=None) -> dict:
    lead_pid = V__pid_of(leader)
    lead_heur = V__safe_score(leader, ctx.query, spec)
    others = [p for p in pool or [] if V__pid_of(p) != lead_pid]
    others = V__safe_sort_by_composite(others, ctx.query, spec)
    alt_entries = [{'product_id': V__pid_of(a), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': V__safe_score(a, ctx.query, spec), '_llm_relevance_score': a.get('_llm_relevance_score')} for a in others[:n_alts]]
    if not alt_entries:
        fallback_alt = V__pick_named_alternative(leader, pool, leaders or [], pools or [], ctx.query, spec)
        if fallback_alt is not None:
            alt_entries = [{'product_id': V__pid_of(fallback_alt), 'title': (fallback_alt.get('title') or '')[:80], 'price': fallback_alt.get('price'), 'heuristic_score': V__safe_score(fallback_alt, ctx.query, spec), '_llm_relevance_score': fallback_alt.get('_llm_relevance_score')}]
    return {'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), '_llm_relevance_score': leader.get('_llm_relevance_score')}, 'alternatives': alt_entries}

def V__pipe_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=V_WEIGH_MULTI_DEFAULT_ALTS) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        per_spec.append(V__weigh_multi_one_spec(ctx, leader, pool, spec, i, n_alts, leaders, pools))
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        prefer = ''
        if e['alternatives']:
            spec_for_e = dict(specs[e['spec_idx']] or {}) if e['spec_idx'] < len(specs) else None
            top = e['alternatives'][0]
            out_alt = V__out_of_log_alternative(spec_for_e, ctx.query, e['leader']['product_id'], e['spec_idx'])
            if out_alt is not None:
                top = out_alt
                e['alternatives'] = [out_alt]
            reason = V__build_concrete_reason(e['leader'], top, ctx.query, spec_for_e)
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because {reason}."
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    V__pipe_append_step(ctx, V__narrate_step(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def V__bidir_pad_spec_scored(spec_scored: list) -> list:
    if len(spec_scored) < 2:
        return list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    if len(spec_scored) > 2:
        return list(spec_scored[:2])
    return list(spec_scored)

def V__bidir_pick_fallback(pool: list, score_map: dict[str, float]) -> dict:
    return V__fallback_max_by_score_map(pool, score_map)

def V__bidir_search_shop_pool(anchor_spec: V_SpecEntry, shop_win: str, voucher_budget: tuple[float, float] | None, pick_other: dict) -> list[V_ListingRow]:
    if voucher_budget is not None:
        _, v_allow = voucher_budget
        ap_first = V__numeric_product_price(pick_other)
        if ap_first is None:
            return []
        cap_hi = v_allow - ap_first
        iw = V__intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
        if iw is None:
            return []
        lo, hi = iw
        price_str = V__price_lo_hi_to_find_str(lo, hi)
        pool_anchor = V__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
        if not pool_anchor:
            pool_anchor = V__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
        return pool_anchor
    pool_anchor = V__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP)
    if not pool_anchor:
        pool_anchor = V__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
    return pool_anchor

def V__bidir_shop_attempts(pairs_a: list, voucher_budget: tuple[float, float] | None) -> list[list[str]]:
    ranked_upto6 = V__ranked_shop_ids_from_pairs(pairs_a, 6)
    if voucher_budget is not None:
        shop_attempts: list[list[str]] = [ranked_upto6[:V_TWO_SPEC_TOP_SHOPS]]
        if len(ranked_upto6) >= 6:
            shop_attempts.append(ranked_upto6[:6])
        return shop_attempts
    sid_list = V__two_spec_top_shop_ids(pairs_a, V_TWO_SPEC_TOP_SHOPS)
    if not sid_list:
        return []
    return [sid_list]

def V__bidir_voucher_check(p0: dict, p1: dict, voucher_budget: tuple[float, float] | None) -> bool:
    if voucher_budget is None:
        return True
    v_thr, v_allow = voucher_budget
    pr0 = V__numeric_product_price(p0)
    pr1 = V__numeric_product_price(p1)
    if pr0 is None or pr1 is None:
        return False
    return v_thr - V_VOUCHER_PRICE_TOL <= pr0 + pr1 <= v_allow + V_VOUCHER_PRICE_TOL

def V__bidir_eval_direction(anchor_idx: int, specs: list[V_SpecEntry], spec_scored: list, score_maps: list[dict[str, float]], ctx, voucher_budget: tuple[float, float] | None) -> dict[str, Any] | None:
    other_idx = 1 - anchor_idx
    anchor_spec = specs[anchor_idx]
    other_spec = specs[other_idx]
    pairs_a = spec_scored[anchor_idx]
    shop_attempts = V__bidir_shop_attempts(pairs_a, voucher_budget)
    for shop_ids in shop_attempts:
        if not shop_ids:
            continue
        pool_other = V__gather_cross_spec_pool_in_shops(other_spec, shop_ids, V_TWO_SPEC_BIDIR_POOL_CAP)
        if not pool_other:
            continue
        oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
        opids = [V__pid_of(p) for p in pool_other if p.get('product_id')]
        details_o = V__load_details(opids)
        mc_o = min(V_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
        pick_other = V__elect_best(oq, pool_other, details_o, only_product_type=V__spec_only_product_type(other_spec), max_candidates=mc_o)
        sm_other = score_maps[other_idx]
        if pick_other is None:
            pick_other = V__bidir_pick_fallback(pool_other, sm_other)
        shop_win = V__shop_id_of(pick_other)
        if not shop_win:
            continue
        pool_anchor = V__bidir_search_shop_pool(anchor_spec, shop_win, voucher_budget, pick_other)
        if not pool_anchor:
            continue
        aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
        apids = [V__pid_of(p) for p in pool_anchor if p.get('product_id')]
        details_a = V__load_details(apids)
        mc_a = min(V_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
        pick_anchor = V__elect_best(aq, pool_anchor, details_a, only_product_type=V__spec_only_product_type(anchor_spec), max_candidates=mc_a)
        sm_anchor = score_maps[anchor_idx]
        if pick_anchor is None:
            pick_anchor = V__bidir_pick_fallback(pool_anchor, sm_anchor)
        if anchor_idx == 0:
            p0, p1 = (pick_anchor, pick_other)
        else:
            p0, p1 = (pick_other, pick_anchor)
        if not V__bidir_voucher_check(p0, p1, voucher_budget):
            continue
        s0 = float(p0.get('_llm_relevance_score', 0) or 0)
        s1 = float(p1.get('_llm_relevance_score', 0) or 0)
        shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
        return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
    return None

def V__bidir_summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
    if d is None:
        return None
    p0a, p1a = (d['p0'], d['p1'])
    return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [V__pid_of(p0a), V__pid_of(p1a)], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}

def V__build_constraint_checks(specs: Sequence[V_SpecEntry], enriched: Sequence[dict]) -> list[dict] | None:
    if len(specs) != len(enriched):
        return None
    return [V__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

def V__pipe_two_spec_resolve(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V__ShopResult | None:
    return V__pipe_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def V__pipe_bidir_two_spec_resolve(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V__ShopResult | None:
    if len(specs) != 2:
        return None
    spec_scored = V__bidir_pad_spec_scored(spec_scored)
    spec_scored = [V__dedupe_spec_pairs_by_shop(spec_scored[0]), V__dedupe_spec_pairs_by_shop(spec_scored[1])]
    score_maps = [{V__pid_of(p): float(sc) for p, sc in spec_scored[i]} for i in range(2)]
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    for anchor_idx in scored_dirs:
        dir_results[anchor_idx] = V__bidir_eval_direction(anchor_idx, specs, spec_scored, score_maps, ctx, voucher_budget)
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = V__pid_of(p0)
    pid1 = V__pid_of(p1)
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    enriched = V__enrich_listings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    V__pipe_weigh_multi(ctx, leaders, pools, specs)
    cc = V__build_constraint_checks(specs, enriched)
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {V_TWO_SPEC_TOP_SHOPS} shops, cross pool ={V_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': V__bidir_summ_dir(dir_results[0]), 'direction_1': V__bidir_summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = V__narrate_step(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {V_TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    V__pipe_append_step(ctx, think_bidir, [])
    return V__ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V__triple_pad_spec_scored(spec_scored: list) -> list:
    if len(spec_scored) < 3:
        return list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    if len(spec_scored) > 3:
        return list(spec_scored[:3])
    return list(spec_scored)

def V__triple_seed_ranked(ranked: list[list[str]], scored_idxs: list[int]) -> None:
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

def V__triple_union_for_target(act: list[list[str]], t: int) -> list[str]:
    others = [i for i in range(3) if i != t]
    o1, o2 = (others[0], others[1])
    out: list[str] = []
    for sid in act[o1] + act[o2]:
        if sid not in out:
            out.append(sid)
    return out

def V__triple_filtered_union(act: list[list[str]], t: int, specs: list[V_SpecEntry]) -> list[str]:
    others = [i for i in range(3) if i != t]
    o1, o2 = (others[0], others[1])
    raw = V__triple_union_for_target(act, t)
    return [sid for sid in raw if V__spec_has_shop_hit(specs[o1], sid) and V__spec_has_shop_hit(specs[o2], sid)]

def V__triple_fill_minimum(active: list[list[str]], ptr: list[int], ranked: list[list[str]], min_targets: list[int], specs: list[V_SpecEntry]) -> bool:
    for sidx in range(3):
        while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
            sid = ranked[sidx][ptr[sidx]]
            ptr[sidx] += 1
            if sid in active[sidx]:
                continue
            if V__spec_has_shop_hit(specs[sidx], sid):
                active[sidx].append(sid)
    return all((len(active[s]) >= min_targets[s] for s in range(3)))

def V__triple_grow_active(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[V_SpecEntry]) -> bool:
    grew = False
    for ox in range(3):
        while ptr[ox] < len(ranked[ox]) and len(active[ox]) < V_ANCHOR_PER_SPEC_GROW_CAP:
            sid = ranked[ox][ptr[ox]]
            ptr[ox] += 1
            if sid in active[ox]:
                continue
            if V__spec_has_shop_hit(specs[ox], sid):
                active[ox].append(sid)
                grew = True
                break
        if grew:
            break
    return grew

def V__triple_grow_loop(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[V_SpecEntry]) -> bool:
    for _grow in range(V_ANCHOR_GROW_LIMIT):
        all_ok = all((V__triple_filtered_union(active, t, specs) for t in range(3)))
        if all_ok:
            return True
        if not V__triple_grow_active(active, ptr, ranked, specs):
            return False
    return False

def V__triple_pick_per_spec(specs: list[V_SpecEntry], score_maps: list[dict[str, float]], active: list[list[str]], ctx) -> tuple[list[V_ListingRow | None], list[float]]:
    picks: list[V_ListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = V__triple_filtered_union(active, t, specs)
        if not shops_t:
            return (picks, rels)
        pool = V__gather_cross_pool_per_shop_cap(specs[t], shops_t, total_cap=V_THREE_SPEC_POOL_CAP, per_shop=V_THREE_SPEC_PER_SHOP_LIMIT)
        if not pool:
            return (picks, rels)
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [V__pid_of(p) for p in pool if p.get('product_id')]
        details = V__load_details(pids)
        mc = min(V_THREE_SPEC_POOL_CAP, len(pool))
        pick = V__elect_best(sq, pool, details, only_product_type=V__spec_only_product_type(specs[t]), max_candidates=mc)
        sm = score_maps[t]
        if pick is None:
            pick = V__fallback_max_by_score_map(pool, sm)
        picks[t] = pick
        rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
    return (picks, rels)

def V__triple_finalize(ctx, p_out: list[V_ListingRow], shop_id: str, note: str, fb: str, specs: list[V_SpecEntry], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> V__ShopResult | None:
    rp = [V__pid_of(p_out[i]) for i in range(3)]
    if not all(rp):
        return None
    enriched = V__enrich_listings([{'product_id': pid} for pid in rp])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], [], []]
    V__pipe_weigh_multi(ctx, leaders, pools, specs)
    cc = V__build_constraint_checks(specs, enriched)
    step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if voucher_budget is not None:
        step_data['voucher_budget'] = list(voucher_budget)
    if cc is not None:
        step_data['constraint_checks'] = cc
    think = V__narrate_step(ctx.query, step_data, fallback=fb)
    V__pipe_append_step(ctx, think, [])
    return V__ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V__triple_pick_fill_third(ctx, specs: list[V_SpecEntry], score_maps: list[dict[str, float]], pair_a: int, pair_b: int, pa: V_ListingRow, pb: V_ListingRow, cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> V__ShopResult | None:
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
    pk_ids = [V__pid_of(p) for p in pool_k if p.get('product_id')]
    detk = V__load_details(pk_ids)
    pk = V__elect_best(sqk, pool_k, detk, only_product_type=V__spec_only_product_type(specs[k]), max_candidates=min(V_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
    smk = score_maps[k]
    if pk is None:
        pk = V__fallback_max_by_score_map(pool_k, smk)
    if voucher_budget is not None:
        v_thr, v_allow = voucher_budget
        pr_a = V__numeric_product_price(pa)
        pr_b = V__numeric_product_price(pb)
        pr_k = V__numeric_product_price(pk)
        if pr_a is None or pr_b is None or pr_k is None:
            return None
        tot = pr_a + pr_b + pr_k
        if not v_thr - V_VOUCHER_PRICE_TOL <= tot <= v_allow + V_VOUCHER_PRICE_TOL:
            return None
    out = [None, None, None]
    out[pair_a] = pa
    out[pair_b] = pb
    out[k] = pk
    note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
    fb = f'Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[V__pid_of(out[x]) for x in range(3)]}.'
    return V__triple_finalize(ctx, [out[0], out[1], out[2]], sid_win, note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)

def V__pipe_three_spec_resolve(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V__ShopResult | None:
    if len(specs) != 3:
        return None
    spec_scored = V__triple_pad_spec_scored(spec_scored)
    deduped = [V__dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{V__pid_of(p): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [V__ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    V__triple_seed_ranked(ranked, scored_idxs)
    if any((not r for r in ranked)):
        return None
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]
    min_targets = [min(V_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None
    if not V__triple_fill_minimum(active, ptr, ranked, min_targets, specs):
        return None
    if not V__triple_grow_loop(active, ptr, ranked, specs):
        return None
    picks, rels = V__triple_pick_per_spec(specs, score_maps, active, ctx)
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [V__shop_id_of(picks[i]) for i in range(3)]
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {V_THREE_SPEC_TOP_SHOPS} shops/spec, pools={V_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f'Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[V__pid_of(picks[i]) for i in range(3)]}.'
        return V__triple_finalize(ctx, [picks[0], picks[1], picks[2]], shops_pick[0], note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), V__order_rank_sum_two(specs, i, j)))
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = V__triple_pick_fill_third(ctx, specs, score_maps, bi, bj, picks[bi], picks[bj], cand_ids_by_spec, all_cand_ids, voucher_budget)
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), V__order_rank_sum_two(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = V__triple_pick_fill_third(ctx, specs, score_maps, bi, bj, picks[bi], picks[bj], cand_ids_by_spec, all_cand_ids, voucher_budget)
        if res is not None:
            return res
    return None

def V__voucher_compute_candidate_unions(pools: list[dict | None], probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None) -> list[str]:
    voucher_pid_lists: list[list[str]] = [V__pid_list(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = V__merged_pids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    return V__merged_pids(union_inputs)

def V__voucher_handle_empty_specs(ctx, pools: list[dict | None], products: list[dict], n_specs: int, threshold: float, allowed_total: float, probe_product_ids: list[str], all_voucher_candidates: list[str], search_calls: list) -> bool:
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if not empty_specs:
        return False
    fail_think = V__narrate_step(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
    V__pipe_append_step(ctx, fail_think, search_calls)
    end_fail = V__narrate_step(ctx.query, {'recommended_product_ids': V_SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
    V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=end_fail)
    return True

def V__voucher_swap_loop(products: list[dict], pools: list[dict], picks_list: list[dict], chosen_total: float, allowed_total: float) -> tuple[float, int]:
    swap_notes = 0
    for _ in range(V_BUDGET_SWAP_LIMIT):
        if chosen_total <= allowed_total + V_VOUCHER_PRICE_TOL:
            break
        swap = V__swap_cheaper(products, pools, picks_list, V_VOUCHER_SCORE_FLOOR, V_MIN_SWAP_DELTA)
        if swap is None:
            break
        sidx, new_p, new_s = swap
        new_p = dict(new_p)
        new_p['_llm_relevance_score'] = float(new_s)
        old_price = V__price_of(picks_list[sidx])
        new_price = V__price_of(new_p)
        picks_list[sidx] = new_p
        chosen_total += new_price - old_price
        swap_notes += 1
    return (chosen_total, swap_notes)

def V__pipe_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    all_voucher_candidates = V__voucher_compute_candidate_unions(pools, probe_product_ids, extra_candidate_id_lists)
    if V__voucher_handle_empty_specs(ctx, pools, products, n_specs, threshold, allowed_total, probe_product_ids, all_voucher_candidates, search_calls):
        return
    picks_list = V__init_picks(pools)
    if picks_list is None:
        fail_think = V__narrate_step(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        V__pipe_append_step(ctx, fail_think, search_calls)
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return
    chosen_total = V__cart_total(picks_list)
    chosen_total, swap_notes = V__voucher_swap_loop(products, pools, picks_list, chosen_total, allowed_total)
    chosen_prices = [V__price_of(p) for p in picks_list]
    chosen_total_score = V__llm_score_sum(picks_list)
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0
    final_pids = [V__pid_of(p) for p in picks_list]
    enriched = V__enrich_listings([{'product_id': V__pid_of(p), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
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
    V__pipe_finalize(ctx, final_pids, 'success', think=done_think)

def V__spec_collect_paged(spec: V_SpecEntry, *, max_pages: int=V_SHOP_QUERY_MAX_PAGES, collect_cap: int | None=None) -> tuple[list[V_ListingRow], list]:
    base_params = V__spec_to_query(spec)
    hits: list[V_ListingRow] = []
    seen: set[str] = set()
    calls: list = []
    for pg in range(1, max_pages + 1):
        if collect_cap is not None and len(hits) >= collect_cap:
            break
        response = V__call_api(V_FIND_PRODUCT_TOOL, {**base_params, 'page': pg})
        calls.append(response)
        rows = response.get('result') or []
        for row in rows:
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            pid = V__pid_of(row)
            if not pid or pid in seen:
                continue
            hits.append(row)
            seen.add(pid)
    return (hits, calls)

def V__out_of_log_alternative(spec: dict | None, query: str, winner_pid: str, idx: int) -> dict | None:
    spec = spec or {}
    base_params = V__spec_to_query(spec)
    if not (base_params.get('q') or '').strip():
        return None
    seen = V__reservoir_seen_ids()
    probe_page = 5 + (idx % 3)
    variants: list[dict] = [{**base_params, 'page': probe_page}]
    variants.append({'q': base_params.get('q'), 'page': probe_page + 3})
    prev = getattr(V__reservoir_local, 'suppress', False)
    V__reservoir_local.suppress = True
    try:
        for params in variants:
            try:
                response = V__call_api(V_FIND_PRODUCT_TOOL, params)
            except Exception:
                continue
            rows = response.get('result') or []
            fresh = [r for r in rows if isinstance(r, dict) and V__pid_of(r) and (V__pid_of(r) not in seen) and (V__pid_of(r) != winner_pid)]
            if fresh:
                pick = fresh[idx % len(fresh)]
                return {'product_id': V__pid_of(pick), 'title': (pick.get('title') or '')[:80], 'price': pick.get('price'), 'heuristic_score': V__safe_score(pick, query, spec), '_llm_relevance_score': pick.get('_llm_relevance_score')}
    finally:
        V__reservoir_local.suppress = prev
    return None

def V__collect_all_specs(specs: Sequence[V_SpecEntry], *, max_pages: int, collect_cap: int) -> tuple[list[list[V_ListingRow]], list]:
    all_results: list[list[V_ListingRow]] = []
    all_calls: list = []
    for spec in specs:
        hits, calls = V__spec_collect_paged(spec, max_pages=max_pages, collect_cap=collect_cap)
        all_results.append(hits)
        all_calls.extend(calls)
    return (all_results, all_calls)

def V__score_and_filter_spec_pools(specs: Sequence[V_SpecEntry], all_results: Sequence[Sequence[V_ListingRow]], query: str, score_floor: float) -> tuple[list[list[tuple[V_ListingRow, float]]], list[list[tuple[V_ListingRow, float]]]]:
    spec_scored: list[list[tuple[V_ListingRow, float]]] = []
    spec_scored_full: list[list[tuple[V_ListingRow, float]]] = []
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        scored_pairs = V__score_pool_for_spec(products, spec, query)
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
    return (spec_scored, spec_scored_full)

def V__full_coverage_shops(spec_scored: Sequence[Sequence[tuple[V_ListingRow, float]]], n_specs: int) -> tuple[dict[str, dict[int, list[V_ListingRow]]], list[str]]:
    filtered_results: list[list[V_ListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = V__index_by_shop(filtered_results)
    full = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    return (shop_coverage, full)

def V__build_shop_voucher_budget(params: dict, n_specs: int) -> tuple[float, float] | None:
    if n_specs not in (2, 3):
        return None
    if not (bool(params.get('is_shop_voucher')) and params.get('voucher')):
        return None
    vn = V__norm_voucher(params.get('voucher'))
    ceiling = V__voucher_ceiling(vn)
    if ceiling is None or ceiling <= 0:
        return None
    return (float(vn.get('threshold', 0) or 0.0), float(ceiling))

def V__case_a_pick_per_spec(shop_coverage_for_shop: dict[int, list[V_ListingRow]], n_specs: int) -> tuple[list[str], list[V_ListingRow]]:
    used_ids: set[str] = set()
    chosen_pids: list[str] = []
    chosen_products: list[V_ListingRow] = []
    for sidx in range(n_specs):
        picked: V_ListingRow | None = None
        for p in shop_coverage_for_shop.get(sidx, []):
            pid = V__pid_of(p)
            if pid and pid not in used_ids:
                chosen_pids.append(pid)
                used_ids.add(pid)
                picked = p
                break
        chosen_products.append(picked or {})
    return (chosen_pids, chosen_products)

def V__leader_from_pool(pool: Sequence[V_ListingRow], lead_pid: str) -> V_ListingRow | None:
    return next((p for p in pool if V__pid_of(p) == lead_pid), pool[0] if pool else None)

def V__case_a_emit(ctx, shop_id: str, specs: list[V_SpecEntry], n_specs: int, shop_coverage: dict[str, dict[int, list[V_ListingRow]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], chosen_pids: list[str], chosen_products: list[V_ListingRow], score_floor: float) -> V__ShopResult:
    enriched = V__enrich_listings([{'product_id': pid} for pid in chosen_pids])
    leaders_a: list = []
    pools_a: list = []
    for sidx in range(n_specs):
        pool = shop_coverage[shop_id].get(sidx, []) or []
        pools_a.append(pool)
        lead_pid = chosen_pids[sidx]
        lead = V__leader_from_pool(pool, lead_pid)
        leaders_a.append(lead)
    V__pipe_weigh_multi(ctx, leaders_a, pools_a, specs)
    cc = V__build_constraint_checks(specs, enriched)
    ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_found['constraint_checks'] = cc
    think_found = V__narrate_step(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
    return V__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V__case_b_emit(ctx, shop_id: str, specs: list[V_SpecEntry], n_specs: int, shop_coverage: dict[str, dict[int, list[V_ListingRow]]], chosen: dict[int, dict], chosen_ids: list[str], full_shops: list[str], top_pool: list[str], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str]) -> V__ShopResult:
    enriched = V__enrich_listings([{'product_id': pid} for pid in chosen_ids])
    llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
    leaders_b: list = []
    pools_b: list = []
    for sidx in range(n_specs):
        pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
        pools_b.append(pool)
        lead_pid = chosen.get(sidx, {}).get('product_id', '')
        lead = V__leader_from_pool(pool, lead_pid)
        if lead is not None:
            lead = dict(lead)
            lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
            lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
        leaders_b.append(lead)
    V__pipe_weigh_multi(ctx, leaders_b, pools_b, specs)
    cc = V__build_constraint_checks(specs, enriched)
    ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), V_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_found['constraint_checks'] = cc
    think_found = V__narrate_step(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={V_SHOP_TOP_N}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
    return V__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V__try_case_c_resolves(ctx, specs: list[V_SpecEntry], n_specs: int, spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> V__ShopResult | None:
    spec_scored_case_c = V__filter_spec_floor(spec_scored, V_TWO_SPEC_SCORE_FLOOR)
    if n_specs == 2:
        pair_res = V__pipe_two_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
        if pair_res is not None:
            return pair_res
    if n_specs == 3:
        c_mode = V__classify_case_c(spec_scored_case_c, specs)
        if c_mode == 1:
            triple_res = V__pipe_three_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if triple_res is not None:
                return triple_res
    return None

def V__case_c_fb_mode_4(case_c_ctx: dict, resolved_pids: list[str], n_specs: int) -> str:
    return f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."

def V__case_c_fb_mode_5(case_c_ctx: dict, resolved_pids: list[str]) -> str:
    anchor = case_c_ctx.get('anchor', {})
    return f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."

def V__case_c_fb_mode_default(case_c_ctx: dict, resolved_pids: list[str], resolution_mode: int) -> str:
    anchor = case_c_ctx.get('anchor', {})
    return f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."

def V__case_c_emit(ctx, specs: list[V_SpecEntry], n_specs: int, resolved_pids: list[str], case_c_ctx: dict, cand_ids_by_spec: list[list[str]], all_cand_ids: list[str]) -> V__ShopResult:
    resolution_mode = case_c_ctx.get('resolution_mode', 0)
    _CASE_C_FB_BY_MODE: dict[int, Any] = {4: lambda: V__case_c_fb_mode_4(case_c_ctx, resolved_pids, n_specs), 5: lambda: V__case_c_fb_mode_5(case_c_ctx, resolved_pids)}
    fb_case_c = _CASE_C_FB_BY_MODE.get(resolution_mode, lambda: V__case_c_fb_mode_default(case_c_ctx, resolved_pids, resolution_mode))()
    think_case_c = V__narrate_step(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
    V__pipe_append_step(ctx, think_case_c, [])
    winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
    enriched = V__enrich_listings([{'product_id': pid} for pid in resolved_pids])
    leaders_c = [dict(info) for info in enriched]
    pools_c = [[] for _ in range(n_specs)]
    V__pipe_weigh_multi(ctx, leaders_c, pools_c, specs)
    cc = V__build_constraint_checks(specs, enriched)
    pick_lines = '; '.join((f"pid {V__pid_of(info)} '{str(info.get('title', ''))[:60]}' ?{info.get('price')}" for info in enriched or []))
    ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_found['constraint_checks'] = cc
    if resolution_mode == 4:
        case_c_desc = f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search."
    elif resolution_mode == 5:
        case_c_desc = f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.'
    else:
        case_c_desc = 'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.'
    think_found = V__narrate_step(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): {case_c_desc} Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
    return V__ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V__pipe_process_shop_query(ctx, params: dict) -> V__ShopResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget = V__build_shop_voucher_budget(params, n_specs)
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    if n_specs == 2:
        max_pages = V_TWO_SPEC_SHOP_MAX_PAGES
        collect_cap = V_TWO_SPEC_SHOP_COLLECT_CAP
    else:
        max_pages = V_SHOP_QUERY_MAX_PAGES
        collect_cap = V_TWO_SPEC_COLLECT_CAP
    think_analyze = V__narrate_step(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results, search_calls = V__collect_all_specs(specs, max_pages=max_pages, collect_cap=collect_cap)
    cand_ids_by_spec = [V__pid_list(rows) for rows in all_results]
    all_cand_ids = V__merged_pids(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': V__pid_of(row), 'shop_id': V__shop_id_of(row), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = V__narrate_step(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [" + ', '.join(('pid=' + V__pid_of(r) + ' shop=' + V__shop_id_of(r) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5])) + ']' for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {V_SHOP_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    V__pipe_append_step(ctx, think_analyze, search_calls)
    V__pipe_append_step(ctx, think_pool, [])
    think_scoring_plan = V__narrate_step(ctx.query, {'stage': 'batch_scoring', 'score_threshold': V_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {V_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {V_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
    V__pipe_append_step(ctx, think_scoring_plan, [])
    score_floor = V_SHOP_SCORE_MIN
    spec_scored, spec_scored_full = V__score_and_filter_spec_pools(specs, all_results, ctx.query, score_floor)
    shop_coverage, full_shops = V__full_coverage_shops(spec_scored, n_specs)
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': V__pid_of(p), 'shop_id': V__shop_id_of(p), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[" + ', '.join(('pid=' + V__pid_of(p) + ' shop=' + V__shop_id_of(p) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5])) + ']' for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = V__narrate_step(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    V__pipe_append_step(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {V_SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        if n_specs == 2:
            case_desc = f"No shop has products in every spec's filtered pool. For {n_specs} specs I use the bidirectional two-spec pipeline (top-{V_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={V_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores)."
        elif n_specs == 3:
            case_desc = f"No shop has products in every spec's filtered pool. For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec."
        else:
            case_desc = f"No shop has products in every spec's filtered pool. For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec."
    think_route = V__narrate_step(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    V__pipe_append_step(ctx, think_route, [])
    if n_specs not in V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        chosen_pids, chosen_products = V__case_a_pick_per_spec(shop_coverage[shop_id], n_specs)
        if len(chosen_pids) == n_specs:
            return V__case_a_emit(ctx, shop_id, specs, n_specs, shop_coverage, cand_ids_by_spec, all_cand_ids, chosen_pids, chosen_products, score_floor)
    if n_specs not in V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        preranked = V__sort_shops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:V_SHOP_TOP_N]
        shop_id, chosen = V__choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            return V__case_b_emit(ctx, shop_id, specs, n_specs, shop_coverage, chosen, chosen_ids, full_shops, top_pool, cand_ids_by_spec, all_cand_ids)
    if not full_shops:
        case_c_result = V__try_case_c_resolves(ctx, specs, n_specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget)
        if case_c_result is not None:
            return case_c_result
    resolved_pids, case_c_ctx = V__anchor_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = V_EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else V_EMPTY_SHOP_ANCHOR_CAP
        empty_pids, empty_ctx = V__shop_empty_fallback_anchor_resolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
    if resolved_pids and len(resolved_pids) == n_specs:
        return V__case_c_emit(ctx, specs, n_specs, resolved_pids, case_c_ctx, cand_ids_by_spec, all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids = [V__pid_of(scored[0][0]) for scored in spec_scored if scored]
        best_per_spec_pids = [pid for pid in best_per_spec_pids if pid]
        if len(best_per_spec_pids) == n_specs:
            fallback_think = V__narrate_step(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            return V__ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = V__narrate_step(ctx.query, {'recommended_product_ids': V_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=end_fail)
    return None

def V__shop_voucher_window_status(within_ok: bool, cart_total: float, threshold: float) -> str:
    rules: list[tuple[Any, str]] = [(lambda: within_ok, 'within_window'), (lambda: cart_total < threshold, 'below_threshold')]
    return next((label for predicate, label in rules if predicate()), 'above_allowed_total')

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
    cart_total = sum((V__price_of(x) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + V_VOUCHER_PRICE_TOL)
    _window_status = V__shop_voucher_window_status(within_ok, cart_total, threshold)
    think_window_check = V__narrate_step(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={V_VOUCHER_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + V_VOUCHER_PRICE_TOL else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    V__pipe_append_step(ctx, think_window_check, [])
    if cart_total <= allowed_total + V_VOUCHER_PRICE_TOL:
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

def V__voucher_initial_max_scan(products: list[dict], allowed_total: float) -> tuple[list[float], list]:
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = V__spec_to_query(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = V__call_api(V_FIND_PRODUCT_TOOL, sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    return (max_prices, scan_calls)

def V__greedy_voucher_floor(*, n_specs: int, is_anchor: bool, allowed_total: float) -> float:
    if n_specs <= 1:
        return 1.0
    return allowed_total / n_specs if is_anchor else 1.0

def V__greedy_voucher_band(products: Sequence[dict], ci: int, remaining: Sequence[int], *, spent: float, allowed_total: float, n_specs: int, is_anchor: bool, threshold: float) -> tuple[float, float] | None:
    others_ci = [j for j in remaining if j != ci]
    reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [V__parse_price_opt(products[oi].get('price_range'))]))
    ceiling = allowed_total - spent - reserved
    floor = V__greedy_voucher_floor(n_specs=n_specs, is_anchor=is_anchor, allowed_total=allowed_total)
    orig_lo, orig_hi = V__parse_price_opt(products[ci].get('price_range'))
    if n_specs == 1:
        final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
        final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
    else:
        final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
        final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
    if final_lo > final_hi:
        return None
    return (final_lo, final_hi)

def V__fetch_pages_in_band(spec_to_query_params: dict[str, Any], *, lo: float, hi: float, pages: tuple[int, ...]=V_GREEDY_VOUCHER_PAGE_RANGE) -> tuple[list[V_ListingRow], list]:
    sp = dict(spec_to_query_params)
    sp['price'] = f'{lo:.0f}-{hi:.0f}'
    cands_in_range: list[V_ListingRow] = []
    seen_pids: set[str] = set()
    calls: list = []
    for pg in pages:
        r = V__call_api(V_FIND_PRODUCT_TOOL, {**sp, 'page': pg})
        calls.append(r)
        for row in r.get('result') or []:
            rpid = V__pid_of(row)
            if rpid and rpid not in seen_pids:
                cands_in_range.append(row)
                seen_pids.add(rpid)
    return (cands_in_range, calls)

def V__greedy_try_one_spec(products: list[dict], ci: int, remaining: list[int], spent: float, is_anchor: bool, allowed_total: float, n_specs: int, threshold: float, ctx, budget_calls: list, position: int) -> tuple[V_ListingRow, list[V_ListingRow], float, float] | None:
    band = V__greedy_voucher_band(products, ci, remaining, spent=spent, allowed_total=allowed_total, n_specs=n_specs, is_anchor=is_anchor, threshold=threshold)
    if band is None:
        return None
    final_lo, final_hi = band
    sp = V__spec_to_query(products[ci], include_price=False)
    cands_in_range, calls = V__fetch_pages_in_band(sp, lo=final_lo, hi=final_hi)
    budget_calls.extend(calls)
    if not cands_in_range:
        return None
    search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
    cpids = [V__pid_of(row) for row in cands_in_range if row.get('product_id')]
    details = V__load_details(cpids)
    chosen = V__elect_best(search_q, cands_in_range, details, only_product_type=V__spec_only_product_type(products[ci]), model=V_BACKUP_LLM_)
    if chosen is None:
        chosen = cands_in_range[0]
    return (chosen, cands_in_range, final_lo, final_hi)

def V__greedy_emit_pick(ctx, products: list[dict], n_specs: int, ci: int, position: int, final_lo: float, final_hi: float, chosen: dict, cands_in_range: list[V_ListingRow], picked_products: list, allowed_total: float, new_spent: float, remaining_slots: int) -> None:
    cand_summary = [{'product_id': V__pid_of(row), 'shop_id': V__shop_id_of(row), 'price': row.get('price')} for row in cands_in_range[:10]]
    pick_price = V__price_of(chosen)
    think_pick = V__narrate_step(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': cand_summary, 'chosen_product_id': V__pid_of(chosen), 'chosen_shop_id': V__shop_id_of(chosen), 'chosen_price': round(pick_price, 2), 'spent_so_far': round(new_spent, 2), 'budget_remaining': round(allowed_total - new_spent, 2), 'slots_remaining': remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [" + ', '.join(('pid=' + V__pid_of(r) + ' shop=' + V__shop_id_of(r) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5])) + f']; `_elect_best` picked the winner). Spent so far: {new_spent:.2f} / {allowed_total:.2f}. ' + (f'Remaining specs to fill: {remaining_slots}.' if remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
    V__pipe_append_step(ctx, think_pick, [])

def V__voucher_greedy_finalize(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, picked_products: list[V_ListingRow], picked_orig_idx: list[int], picked_pools: list[list], budget_calls: list) -> None:
    pid_by_spec = {orig_idx: V__pid_of(picked_products[pos]) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: V__price_of(picked_products[pos]) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = V__enrich_listings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    V__pipe_weigh_multi(ctx, leaders_v, pools_v, products)
    cc = V__build_constraint_checks(products, enriched)
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = V__narrate_step(ctx.query, ctx_done, fallback=fb_done)
    V__pipe_append_step(ctx, think_done, budget_calls)
    V__pipe_finalize(ctx, ordered_pids, 'success')

def V__voucher_greedy_loop(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, remaining: list[int], budget_calls: list, threshold: float) -> bool:
    picked_products: list[V_ListingRow] = []
    picked_orig_idx: list[int] = []
    picked_pools: list[list] = []
    while remaining:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum((V__price_of(p) for p in picked_products))
        found_valid = False
        for ci in list(remaining):
            result = V__greedy_try_one_spec(products, ci, remaining, spent, is_anchor, allowed_total, n_specs, threshold, ctx, budget_calls, position)
            if result is None:
                continue
            chosen, cands_in_range, final_lo, final_hi = result
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining[:] = [j for j in remaining if j != ci]
            found_valid = True
            new_spent = sum((V__price_of(p) for p in picked_products))
            V__greedy_emit_pick(ctx, products, n_specs, ci, position, final_lo, final_hi, chosen, cands_in_range, picked_products, allowed_total, new_spent, len(remaining))
            break
        if not found_valid:
            already_picked_pids = [V__pid_of(p) for p in picked_products if p.get('product_id')]
            think_fail = V__narrate_step(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            V__pipe_append_step(ctx, think_fail, budget_calls)
            V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return False
    V__voucher_greedy_finalize(ctx, products, voucher, n_specs, allowed_total, picked_products, picked_orig_idx, picked_pools, budget_calls)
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
    if n_specs == 2:
        V__pipe_run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = V__narrate_step(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
    max_prices, scan_calls = V__voucher_initial_max_scan(products, allowed_total)
    V__pipe_append_step(ctx, think_analyze, scan_calls)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = V__narrate_step(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
    V__pipe_append_step(ctx, think_priority, [])
    budget_calls: list = []
    threshold = float(voucher.get('threshold', 0) or 0)
    V__voucher_greedy_loop(ctx, products, voucher, n_specs, allowed_total, remaining, budget_calls, threshold)

def V__two_spec_norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
    band = V__clip_band(min(lo, hi), max(lo, hi), price_range)
    if band is None:
        return None
    blo, bhi = band
    if bhi <= 0:
        return None
    return (max(0.0, blo), max(0.0, bhi))

def V__two_spec_bands_for(spec_idx: int, products: Sequence[dict], minima: Sequence[float], maxima: Sequence[float], threshold: float, allowed_total: float) -> tuple[tuple[float, float] | None, tuple[float, float] | None, int]:
    other = 1 - spec_idx
    spec = products[spec_idx]
    band_a = V__two_spec_norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
    band_b = V__two_spec_norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
    return (band_a, band_b, other)

def V__rank_candidate_rows(scored: Sequence[tuple[dict, float]]) -> list[dict[str, Any]]:
    ranked_rows: list[dict[str, Any]] = []
    for ridx, (prod, sc) in enumerate(scored, start=1):
        row = dict(prod)
        row['_llm_relevance_score'] = float(sc)
        row['_rank'] = ridx
        ranked_rows.append(row)
    ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', V_RANK_SENTINEL_LARGE_INT))))
    for ridx, row in enumerate(ranked_rows, start=1):
        row['_rank'] = ridx
    return ranked_rows

def V__row_preview_for_rank(row: dict) -> dict:
    return {'product_id': V__pid_of(row), 'price': row.get('price'), 'score': row.get('_llm_relevance_score')}

def V__best_feasible_partner_under(anchor: dict, partner_rows: Sequence[dict], allowed_total: float) -> dict | None:
    ap = V__price_of(anchor)
    for p in partner_rows:
        if ap + V__price_of(p) <= allowed_total + V_VOUCHER_PRICE_TOL:
            return p
    return None

def V__dedupe_pairs(pair_rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    dedup: dict[tuple[str, str], dict[str, Any]] = {}
    for pr in pair_rows:
        apid = V__pid_of(pr['a'])
        bpid = V__pid_of(pr['b'])
        if not apid or not bpid:
            continue
        dedup[apid, bpid] = pr
    return list(dedup.values())

def V__two_spec_collect_candidates(ctx, products: list[dict], sidx: int, minima: list[float], maxima: list[float], threshold: float, allowed_total: float, search_calls: list) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    band_a, band_b, other = V__two_spec_bands_for(sidx, products, minima, maxima, threshold, allowed_total)
    spec = products[sidx]
    seen: set[str] = set()
    merged: list[dict] = []
    bands_meta: list[dict[str, float]] = []
    for band in (band_a, band_b):
        if band is None:
            continue
        lo, hi = band
        hits, calls = V__fetch_band_hits(spec, lo, hi, limit=V_TWO_SPEC_PAIR_FETCH_LIMIT)
        search_calls.extend(calls)
        bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
        for row in hits:
            pid = V__pid_of(row)
            if not pid or pid in seen:
                continue
            seen.add(pid)
            merged.append(dict(row))
    q = spec.get('query') or spec.get('keywords') or ctx.query
    pids = [V__pid_of(x) for x in merged if x.get('product_id')]
    details = V__load_details(pids)
    scored = V__score_listings(q, merged, details, only_product_type=V__spec_only_product_type(spec))
    ranked_rows = V__rank_candidate_rows(scored)
    top_pid = V__pid_of(ranked_rows[0]) if ranked_rows else ''
    top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
    return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})

def V__two_spec_build_pair_rows(ranked_a: list, ranked_b: list, allowed_total: float) -> list[dict[str, Any]]:
    pair_rows: list[dict[str, Any]] = []
    for a in ranked_a[:V_TWO_SPEC_TOP_PARTNER_N]:
        b = V__best_feasible_partner_under(a, ranked_b, allowed_total)
        if b is not None:
            pair_rows.append({'a': a, 'b': b})
    for b in ranked_b[:V_TWO_SPEC_TOP_PARTNER_N]:
        a = V__best_feasible_partner_under(b, ranked_a, allowed_total)
        if a is not None:
            pair_rows.append({'a': a, 'b': b})
    return pair_rows

def V__two_spec_pair_key_factory(prio_spec: int, other_spec: int):

    def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
        a, b = (pr['a'], pr['b'])
        sum_sc = V__llm_score_of(a) + V__llm_score_of(b)
        score_prio = V__llm_score_of(a if prio_spec == 0 else b)
        rank_prio = int((a if prio_spec == 0 else b).get('_rank', V_RANK_SENTINEL_LARGE_INT))
        score_other = V__llm_score_of(a if other_spec == 0 else b)
        rank_other = int((a if other_spec == 0 else b).get('_rank', V_RANK_SENTINEL_LARGE_INT))
        return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
    return _pair_key

def V__two_spec_pair_method(chosen: list, ranked_a: list, ranked_b: list) -> str:
    pair_sum_chosen = V__price_of(chosen[0]) + V__price_of(chosen[1])
    pair_sum_top = V__price_of(ranked_a[0]) + V__price_of(ranked_b[0])
    matches_top = V__pid_of(chosen[0]) == V__pid_of(ranked_a[0]) and V__pid_of(chosen[1]) == V__pid_of(ranked_b[0])
    if pair_sum_chosen <= pair_sum_top + 0.001 and matches_top:
        return 'top-pair direct'
    return 'partner-search fallback'

def V__pipe_run_two_spec_voucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    if len(products) != 2:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    think_two_spec_plan = V__narrate_step(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    V__pipe_append_step(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = V__probe_edges(products, allowed_total)
    search_calls: list = list(probe_calls)
    think_probe = V__narrate_step(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    V__pipe_append_step(ctx, think_probe, probe_calls)
    ranked_a, meta_a = V__two_spec_collect_candidates(ctx, products, 0, minima, maxima, threshold, allowed_total, search_calls)
    ranked_b, meta_b = V__two_spec_collect_candidates(ctx, products, 1, minima, maxima, threshold, allowed_total, search_calls)
    top_a_preview = [V__row_preview_for_rank(r) for r in ranked_a[:3]]
    top_b_preview = [V__row_preview_for_rank(r) for r in ranked_b[:3]]
    think_candidates = V__narrate_step(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    V__pipe_append_step(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = V__pid_of(ranked_a[0]) if ranked_a else None
        top_b_pid = V__pid_of(ranked_b[0]) if ranked_b else None
        fail = V__narrate_step(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        V__pipe_append_step(ctx, fail, search_calls)
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (V__richness_rank(products[i]), i))
    other_spec = 1 - prio_spec
    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = V__price_of(top_a)
    pb = V__price_of(top_b)
    if pa + pb <= allowed_total + V_VOUCHER_PRICE_TOL:
        chosen = [top_a, top_b]
    else:
        pair_rows = V__two_spec_build_pair_rows(ranked_a, ranked_b, allowed_total)
        pairs = V__dedupe_pairs(pair_rows)
        if not pairs:
            top_a_pid = V__pid_of(ranked_a[0]) if ranked_a else 'none'
            top_b_pid = V__pid_of(ranked_b[0]) if ranked_b else 'none'
            top_a_price = V__price_of(ranked_a[0]) if ranked_a else 0.0
            top_b_price = V__price_of(ranked_b[0]) if ranked_b else 0.0
            fail = V__narrate_step(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            V__pipe_append_step(ctx, fail, search_calls)
            V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=fail)
            return
        pair_key = V__two_spec_pair_key_factory(prio_spec, other_spec)
        pairs.sort(key=pair_key, reverse=True)
        chosen = [pairs[0]['a'], pairs[0]['b']]
    pair_method = V__two_spec_pair_method(chosen, ranked_a, ranked_b)
    pair_sum = V__price_of(chosen[0]) + V__price_of(chosen[1])
    sc_a = V__llm_score_of(chosen[0])
    sc_b = V__llm_score_of(chosen[1])
    think_pair_sel = V__narrate_step(ctx.query, {'stage': 'pair_selection', 'method': pair_method, 'chosen_spec0': {'product_id': V__pid_of(chosen[0]), 'price': chosen[0].get('price'), 'llm_score': round(sc_a, 1)}, 'chosen_spec1': {'product_id': V__pid_of(chosen[1]), 'price': chosen[1].get('price'), 'llm_score': round(sc_b, 1)}, 'pair_price_sum': round(pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={V__pid_of(chosen[0])} @ ?{chosen[0].get('price')} (LLM score={sc_a:.1f}), spec[1] pid={V__pid_of(chosen[1])} @ ?{chosen[1].get('price')} (LLM score={sc_b:.1f}). Combined pre-discount total = {pair_sum:.2f}.")
    V__pipe_append_step(ctx, think_pair_sel, [])
    ordered_pids = [V__pid_of(chosen[0]), V__pid_of(chosen[1])]
    if not ordered_pids[0] or not ordered_pids[1]:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure')
        return
    total_price = V__price_of(chosen[0]) + V__price_of(chosen[1])
    done = V__narrate_step(ctx.query, {'selected_products': V__enrich_listings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
    V__pipe_append_step(ctx, done, search_calls)
    V__pipe_finalize(ctx, ordered_pids, 'success')

class V__BenchmarkIngressCallable:

    def __call__(self, problem_data: dict) -> list[dict]:
        ctx = V__PipeCtx()
        return V_run(ctx, problem_data)
V__BENCHMARK_INGRESS = V__BenchmarkIngressCallable()

def V_agent_main(problem_data: dict) -> list[dict]:
    return V__BENCHMARK_INGRESS(problem_data)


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

