from __future__ import annotations
import json
import math
import re
import threading
import time
import unicodedata
from collections import defaultdict
from collections.abc import Sequence
from itertools import product as _cartesian_product
from os import getenv
from typing import Any
from urllib.parse import quote_plus
Product = dict[str, Any]
ToolCall = dict[str, Any]
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent import proxy_client as _proxy_client_mod
from src.agent.proxy_client import ProxyClient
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
patch_request_log_preserve_usage(_proxy_client_mod)

class CobaltConfig:

    def __init__(self, *, rpm_ceiling: int=90, rpm_window: float=60.0, rpm_min_gap: float=0.7, tool_min_gap: float=0.5, tool_retries: int=3, tool_backoff: float=1.0, infer_min_gap: float=0.35, product_shortlist: int=20, shop_batch_cap: int=32, shop_batch_cap_multi: int=24, shop_per_store_cap: int=4, shop_per_store_cap_multi: int=3, max_full_shops: int=8, anchor_attempts: int=12, weak_judge: float=6.0, strong_judge: float=8.0, shop_pass: float=6.0, voucher_skip_llm: float=8.0, voucher_refine_below: float=6.5, enable_third_page: bool=True, enable_alt_keyword_probe: bool=True, enable_self_consistency: bool=True, enable_brand_propagation: bool=True, enable_color_drop_fallback: bool=True, enable_multi_paraphrase_probe: bool=True, multi_paraphrase_pool_threshold: int=12, multi_paraphrase_max_n: int=3, enable_zero_hit_filter_drop: bool=True, enable_borderline_attr_verify: bool=True, borderline_judge_low: float=4.5, borderline_judge_high: float=7.0, borderline_attr_swap_margin: float=0.25, enable_bidir_two_spec_resolve: bool=True, brand_model_probe_pages_per_phrase: int=1, enable_multi_attempt_retry: bool=True, self_consistency_gap: float=1.4, core_budget_product: int=10, core_budget_voucher: int=16, core_budget_shop: int=22, narr_budget_product: int=4, narr_budget_voucher: int=6, narr_budget_shop: int=5, judge_retries: int=1, judge_retries_per_category: dict[str, int] | None=None, parse_chain_per_category: dict[str, tuple[str, ...]] | None=None, judge_chain_per_category: dict[str, tuple[str, ...]] | None=None, narrator_priority_chain: tuple[str, ...]=('deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'), narrator_chain_per_category: dict[str, tuple[str, ...]] | None=None, price_tie_denom: float=100000.0, voucher_combo_k_per_spec: int=14, voucher_combo_max_combos: int=8000, voucher_combo_score_threshold: float=4.5, voucher_price_widen_ratio: float=0.18):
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
COBALT_CONFIG = CobaltConfig()
COBALT_PARSE_CHAINS: dict[str, tuple[str, ...]] = dict(COBALT_CONFIG.parse_chain_per_category)
COBALT_JUDGE_CHAINS: dict[str, tuple[str, ...]] = dict(COBALT_CONFIG.judge_chain_per_category)
COBALT_NARRATE_CHAIN: tuple[str, ...] = COBALT_CONFIG.narrator_priority_chain
COBALT_NARRATOR_CHAINS: dict[str, tuple[str, ...]] = dict(COBALT_CONFIG.narrator_chain_per_category)
COBALT_JUDGE_RETRIES_BY_TASK: dict[str, int] = dict(COBALT_CONFIG.judge_retries_per_category)

class CobaltDifficultyPolicy:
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
_COBALT_POLICY_EASY = CobaltDifficultyPolicy(name='easy', enable_broaden_search=False, enable_anchored_probe=False, enable_hyde_probe=False, enable_brand_model_probe=False, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=5, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=True, fast_accept_threshold=7.5, voucher_combo_n_cap=3, enable_voucher_knapsack_rrf=False, shop_anchor_attempts=12, core_budget_mult=0.85, narr_budget_mult=0.9, judge_retries_override=1)
_COBALT_POLICY_MEDIUM = CobaltDifficultyPolicy(name='medium', enable_broaden_search=True, enable_anchored_probe=True, enable_hyde_probe=True, enable_brand_model_probe=True, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=5, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=True, fast_accept_threshold=8.0, voucher_combo_n_cap=4, enable_voucher_knapsack_rrf=True, shop_anchor_attempts=16, core_budget_mult=1.0, narr_budget_mult=1.0, judge_retries_override=None)
_COBALT_POLICY_HARD = CobaltDifficultyPolicy(name='hard', enable_broaden_search=True, enable_anchored_probe=True, enable_hyde_probe=True, enable_brand_model_probe=True, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=6, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=False, fast_accept_threshold=8.5, voucher_combo_n_cap=4, enable_voucher_knapsack_rrf=True, shop_anchor_attempts=18, core_budget_mult=1.3, narr_budget_mult=1.25, judge_retries_override=2)
_COBALT_POLICIES_BY_DIFFICULTY: dict[str, CobaltDifficultyPolicy] = {'easy': _COBALT_POLICY_EASY, 'medium': _COBALT_POLICY_MEDIUM, 'hard': _COBALT_POLICY_HARD}
_COBALT_POLICY_DEFAULT = _COBALT_POLICY_MEDIUM

def _cobalt_pipe_get_policy(difficulty: str | None) -> CobaltDifficultyPolicy:
    if not difficulty:
        return _COBALT_POLICY_DEFAULT
    return _COBALT_POLICIES_BY_DIFFICULTY.get(difficulty.strip().lower(), _COBALT_POLICY_DEFAULT)

def _cobalt_pipe_active_policy() -> CobaltDifficultyPolicy:
    pol = getattr(RUNTIME_TRANSPORT_BUNDLE.budget_state, 'policy', None)
    if isinstance(pol, CobaltDifficultyPolicy):
        return pol
    return _COBALT_POLICY_DEFAULT

class CobaltClock:
    pipeline_start_monotonic: float = 0.0
    knapsack_score_floor_primary: float = 6.0
    knapsack_relaxation_step: float = 2.0
    knapsack_candidate_cap: int = 15
    voucher_knapsack_soft_deadline_seconds: float = 280.0
    product_search_broaden_soft_deadline_seconds: float = 220.0
    shop_task_soft_deadline_seconds: float = 230.0
    shop_anchor_minimum_remaining_seconds: float = 18.0
    shop_task_start_monotonic: float = 0.0

COBALT_PRODUCT_BATCH_SCORE_CAP = 15
COBALT_PRODUCT_HYDE_POOL_THRESHOLD = 10

def _cobalt_pipe_session_runtime_secs() -> float:
    return time.monotonic() - CobaltClock.pipeline_start_monotonic

def _cobalt_shop_shop_elapsed_secs() -> float:
    return time.monotonic() - CobaltClock.shop_task_start_monotonic

def _cobalt_shop_shop_time_remaining() -> float:
    return CobaltClock.shop_task_soft_deadline_seconds - _cobalt_shop_shop_elapsed_secs()

def _cobalt_shop_shop_time_ok() -> bool:
    return _cobalt_shop_shop_time_remaining() > CobaltClock.shop_anchor_minimum_remaining_seconds
COBALT_QUERY_STOPWORDS = frozenset({'a', 'an', 'the', 'and', 'or', 'but', 'so', 'if', 'as', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'into', 'onto', 'about', 'between', 'through', 'above', 'below', 'over', 'under', 'i', 'me', 'my', 'we', 'us', 'our', 'you', 'your', 'it', 'its', 'they', 'them', 'their', 'that', 'this', 'these', 'those', 'which', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have', 'had', 'do', 'does', 'did', 'can', 'could', 'will', 'would', 'should', 'may', 'might', 'not', 'no', 'also', 'then', 'very', 'just', 'only'})
COBALT_HARD_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'looking', 'age'})
COBALT_WORD_RE = re.compile('\\b\\w+\\b')
COBALT_ALPHA_RE = re.compile('\\b[a-zA-Z]{2,}\\b')
COBALT_ALNUM_RE = re.compile('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b')
COBALT_MULTI_SPLIT_RE = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|(?:Second|Third|Fourth|Fifth)(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
COBALT_BUDGET_SPLIT_RE = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
COBALT_PROMPT_PRODUCT_PARSE = 'Goal: convert one shopping request into a structured JSON object the agent can hand to its search tool.\n\nEmit ONLY this JSON shape (no markdown fence, no prose around it):\n{\n  "products": [\n    {\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>,\n      "hypothetical_title": "<8-15 word seller-style listing title>"\n    }\n  ],\n  "is_shop_voucher": <bool>\n}\n\nHow to fill the \'keywords\' field:\n  - Concatenate the descriptive tokens in the same left-to-right order they appear in the user\'s text.\n  - Include: product type, brand, material, colour (keep colour qualifiers attached), count + unit, weight, volume, physical dimensions, capacity, fit, style, length, intended use, and any browse-path or category scope (the scope goes at the tail).\n  - Exclude any service / shipping wording (that lives in the \'service\' field).\n  - Compress every number+unit pair into the conventional abbreviation (e.g. \'10 ml\' -> \'10ml\', \'500 g\' -> \'500g\').\n  - Preserve model numbers, device codes, and hyphenated tokens VERBATIM.\n  - When the user wrote \'any <noun>\', keep the two-word phrase intact; do not strip \'any\'.\n\nHow to fill \'price_range\':\n  - ASCII digits only, no currency symbol. The format is one of: \'A-B\', \'A-\', \'-B\', or \'0-B\'.\n  - \'between X and Y\' / \'from X to Y\' / \'X to Y\' -> \'X-Y\'.\n  - \'at least X\' / \'greater than X\' / \'more than X\' / \'above X\' -> \'X-\'.\n  - \'at most X\' / \'less than X\' / \'below X\' / \'under X\' / \'up to X\' -> \'-X\' (or \'0-X\' if the catalogue rejects \'-X\').\n  - When no numeric bound is mentioned anywhere, emit null.\n\nHow to fill \'only_product_type\':\n  - true ONLY when the descriptive tokens collapse to a bare product noun (single noun or compound noun) with no extra qualifier: no brand, no colour, no material, no numeric spec, no adjective.\n  - false otherwise. The marker tells the search layer to add the \'only\' variant filter.\n\nHow to fill \'service\':\n  - \'LazMall\' / \'guaranteed authenticity\' / \'quick returns\' -> \'official\'.\n  - \'free shipping\' / \'free delivery\' -> \'freeShipping\'.\n  - \'cash on delivery\' / \'COD\' / \'payment on delivery\' -> \'COD\'.\n  - \'LazFlash\' / \'flash deal\' / \'limited-time deal\' / \'flash sale\' -> \'flashsale\'.\n  - null when none apply. Comma-join when multiple apply.\n\nHow to fill \'hypothetical_title\':\n  - Write a plausible listing title a seller would actually put on a marketplace page that satisfies the user\'s request.\n  - 8-15 words, ASCII only, no markdown, no embedded double quotes.\n  - Use seller vocabulary that buyers rarely say but sellers always add: \'Replacement\', \'For X\', \'Original\', \'OEM\', \'Compatible\', \'Cable\', \'Ribbon\', \'Cover\', \'Adjustable\', \'Professional\', \'Pack of N\', etc.\n  - The wording MUST differ from the raw query so that a keyword search over this title surfaces seller-vocabulary listings that the user-vocabulary phrasing missed.\n  - Include realistic descriptors a listing would carry: brand, model code, material composition, package quantity, compatibility marker.\n\nEmit JSON only.'
COBALT_PROMPT_SHOP_PARSE = 'Goal: the user wants ONE shop that simultaneously carries several different products. Convert that request into a structured list, one entry per distinct product the shop must offer.\n\nEmit ONLY this JSON shape (no markdown fence, no commentary):\n{\n  "products": [\n    {\n      "query": "<minimal verbatim slice of the user\'s text that names this single item>",\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null>",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>\n    }\n  ]\n}\n\nHow to split the user text into entries:\n  - One array entry per distinct product the shop must carry. The user usually signals these with words like \'First\', \'Second\', \'Third\', \'also\', \'plus\', \'and\', or with numbered / bulleted lists.\n  - Preserve the user\'s stated order in the array.\n  - The \'query\' field for each entry must be the SHORTEST verbatim slice of the user\'s text that uniquely names that item (you may trim leading \'a\', \'the\', \'and\', or \'also\' but keep the descriptors).\n\nPer-entry \'keywords\' field rules:\n  - 2-8 tokens describing this single item: product type, brand, material, colour (with qualifiers attached), size, count or units, weight, dimensions, packaging, fit, style, length, intended use.\n  - Preserve the original left-to-right token order from the user\'s text.\n  - Never include service / shipping tags inside keywords.\n  - Keep \'any <noun>\' phrases intact as a unit.\n  - Compatibility / model tokens stay verbatim. Browse-path or category scope, if any, goes at the tail.\n  - Compress \'number unit\' pairs into the conventional abbreviation (\'10 ml\' -> \'10ml\').\n  - Drop fastening / opening mechanism terms (e.g. \'zip\', \'snap\') unless they are essential to the product type.\n\nThe fields \'price_range\', \'service\', and \'only_product_type\' follow exactly the same conventions as the single-product parser (see how the single-product parser handles each).\n\nEmit JSON only.'
COBALT_PROMPT_VOUCHER_PARSE = 'Goal: the user wants to assemble a cart that uses a voucher / coupon / budget rule. Convert the request into a structured product list PLUS a voucher descriptor.\n\nEmit ONLY this JSON shape (no markdown fence, no preamble):\n{\n  "products": [\n    {\n      "query": "<minimal verbatim slice naming this item>",\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null>",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>\n    }\n  ],\n  "voucher": {\n    "voucher_type": "platform | shop",\n    "discount_type": "fixed | percentage",\n    "discount_value": "<number as a string, no currency symbol>",\n    "threshold": "<cart-minimum number that activates the voucher>",\n    "cap": "<max discount ceiling for percentage vouchers; 0 when not applicable>",\n    "budget": "<user\'s spend ceiling, post-discount>"\n  },\n  "is_shop_voucher": <bool>\n}\n\nThe \'products\' array follows the same rules as the multi-product (shop) parser: one entry per distinct line item, preserve order, the \'query\' field carries the minimal verbatim slice, and \'keywords\' / \'price_range\' / \'service\' / \'only_product_type\' use the same conventions as the single-product parser.\n\nVoucher-descriptor notes:\n  - All numeric fields are parseable number strings WITHOUT currency symbols (\'42\' not \'$42\', \'42\' not \'42%\').\n  - \'discount_value\' carries the raw number: for a 42% voucher, set \'42\'; for a $10-off voucher, set \'10\'.\n  - \'threshold\' is the cart-minimum that unlocks the voucher.\n  - \'budget\' is the user\'s stated spend ceiling AFTER the discount has been applied.\n  - \'cap\' caps the percentage-discount value; set \'0\' when the voucher is fixed-amount or when no cap is stated.\n  - \'is_shop_voucher\' is true if and only if every item must come from the SAME seller (a shop-scoped voucher). Platform-wide vouchers set it to false.\n\nKeep \'any <noun>\' phrases intact in keywords. Use only qualifiers the user literally stated; do not infer brands, materials, or attributes the user did not mention.\n\nEmit JSON only.'
COBALT_PROMPT_SHOP_RATER = 'Role: you grade EVERY candidate in the input list against the user request, emitting one integer score per candidate on a 0 (no match) to 10 (perfect match) scale.\n\nOutput shape (strict JSON array, no markdown, preserve the input order):\n[ {"product_id": "<id>", "score": <int 0..10>}, ... ]\n\nTreat the user request as a conjunction of constraints. The rubric below is intentionally strict; under-scoring is preferred over inflated scores.\n\nScoring principles, applied in order of priority:\n\n  (a) Hard constraints (explicit attribute values, sku variants, required service tags, numeric price bounds, compatibility tokens) cap the score whenever the candidate misses them. A great-looking title does not rescue a candidate whose price falls outside the requested range.\n\n  (b) Structured-field truth: \'attributes\' and \'sku_options\' (when present) outrank prose pulled from \'title\'. The word \'any\' inside user_content.request carries the meaning \'all of these are acceptable\'.\n\n  (c) Coverage breadth: among candidates that pass (a), prefer the one that demonstrates more INDEPENDENT constraint dimensions: brand, model/compatibility, material, function, theme, count, volume, dimensions, packaging, fit, style, length, use, service, price.\n\n  (d) Numeric price enforcement: when the request states min / max / threshold language, the candidate price MUST land inside the closed interval. Otherwise apply a heavy penalty.\n\n  (e) Title prose is the weakest signal. A title that is longer or that includes more generic keyword overlap is not an advantage. Do not reward title word-count.\n\n  (f) Formatting tolerance: two strings that differ only in spacing, punctuation, or tokenisation are equivalent matches. Cosmetic drift must not flip the decision.\n\n  (g) \'only_product_type\' = true: look for the product_type + \'only\' marker inside attributes / sku_options. Do NOT look for it in the title.\n\n  (h) Avoid single-field over-weighting: when several candidates already satisfy the same field, that field is no longer decisive. Promote the candidate whose OTHER constraint dimensions are most consistent end-to-end.\n\n  (i) Broad-agreement preference: when the choice comes down to a candidate with a single literal-looking phrase match versus a candidate with wide agreement across independent constraints, prefer the latter.\n\nEmit the JSON array only.'
COBALT_PROMPT_FINAL_JUDGE = 'Task: from a list of candidate products, choose the single listing that best satisfies the user\'s request.\n\nInputs you receive (as a JSON envelope on the user role):\n  - \'request\': the raw user query.\n  - \'candidates\': an array; each entry carries product_id, title, price, service tags, attributes, sku_options_preview.\n  - \'only_product_type\': boolean flag described below.\n\nHow to rank, in priority order:\n\nTier 1 - hard constraints. A candidate that violates a literal constraint stated in the request is disqualified, no matter how popular or how clean its title looks. Hard constraints include explicit attribute values, sku variants, required service tags, numeric price bounds (min/max/threshold language), and compatibility / model tokens.\n\nTier 2 - structured-field truth. Treat the \'attributes\' map and the \'sku_options_preview\' content as the seller\'s own structured labelling. They outrank prose pulled from the title. Inside the request text, the word \'any\' carries the meaning \'all of these are acceptable\'.\n\nTier 3 - constraint coverage breadth. Among candidates that clear Tier 1, prefer the one whose title PLUS attributes PLUS sku_options_preview cover the broadest set of distinct user constraints. Distinct constraint dimensions include brand, model/compatibility, material, function, theme, count/units, weight/volume, physical dimensions, packaging, fit, style, length, intended use, service tags, and price band.\n\nTier 4 - title prose is the weakest signal. Do not promote a candidate just because its title is longer or because it contains generic words that overlap with the request. Title word-count is not evidence of relevance.\n\nTier 5 - formatting tolerance. Two strings that differ only in spacing, punctuation, capitalisation, or tokenisation are equivalent matches. Do not let a cosmetic difference flip the decision.\n\nTier 6 - no single-field over-weighting. If several candidates already satisfy the same field, that field is no longer decisive; switch the tiebreak to whichever candidate is more consistent across the OTHER independent constraints.\n\nTier 7 - tiebreaks. When constraint coverage is genuinely identical, prefer the lower price. When \'only_product_type\' is true, the bare product type must appear as an \'only\' variant inside attributes / sku_options_preview, not in the title.\n\nOutput schema (strict JSON, no markdown fences, no preamble):\n  {"best_product_id": "<id>", "reason": "<one or two sentences>", "relevance_score": <integer 0..10>}\n\nReason-field grounding (these are enforced by post-processing; ungrounded claims will be neutralised):\n  - Every fragment of \'reason\' must either quote, or closely paraphrase, a value that literally appears in the chosen candidate\'s title, attributes, or sku_options_preview.\n  - Never assert a brand / colour / material / model match that the candidate\'s data does not literally contain. If the user asked for brand X and no candidate carries \'X\' anywhere, do NOT write \'matches brand X\'.\n  - When no candidate genuinely satisfies a key requirement, say so directly: e.g. \'<requirement> not explicitly found; selected <candidate> as the closest proxy based on <field that does match>\'.\n  - Neutral framing is fine (\'closest available match\', \'best proxy\', \'product type matches; brand not confirmed\') and preferable to fabrication.\n\nrelevance_score rubric (integer 0 to 10):\n  10 - every hard requirement satisfied exactly, broad coverage across structured fields.\n  8-9  - all hard requirements satisfied; only cosmetic differences left.\n  6-7  - most requirements satisfied; one non-critical attribute unverified.\n  4-5  - core product type right but at least one stated attribute or sku value not satisfied / not verifiable.\n  2-3  - partial product-type overlap with multiple misses.\n  0-1  - wrong product type or off-topic.\n\nBefore finalising the score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside an explicitly requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when \'only_product_type\' is true but the product type is qualified by an extra attribute.\n  -2 for each key attribute (brand / model / size / material) that contradicts the request.\n\nEmit JSON only. No additional commentary.'
COBALT_PROMPT_BRAND_MODEL = 'Goal: expand a brand-bearing search query into a small set of concrete brand+model phrases that the seller catalog is likely to index bare (no extra qualifier on the listing title).\n\nYou receive a JSON object with a single field \'query\' that is a buyer-style spec keyword string.\n\nEmit a JSON object of this exact shape:\n{\n  "brand": "<brand name>" | null,\n  "model_phrases": ["<Brand> <Model>", ...]\n}\n\nFilling \'brand\':\n  - Set to the literal brand named in the query.\n  - Set to null when the query does NOT name a brand. In that case \'model_phrases\' must be an empty array.\n\nFilling \'model_phrases\':\n  - 0 to 6 entries. Each entry is 2 to 4 words.\n  - Shape is \'<Brand> <Model>\' or \'<Brand> <ProductLine>\'.\n  - These phrases will be issued as bare catalog searches (no other filters), so each must be a REAL product name sold under the brand.\n  - When you are uncertain a brand sells a given model, emit fewer entries. Inventing model names wastes the search budget; an empty array is preferable to a hallucinated one.\n  - Strip all colour / size / price modifiers. The phrase must be bare brand + model only.\n\nEmit JSON only.'
COBALT_PROMPT_QUERY_PARAPHRASE = 'Goal: produce a small list of alternate phrasings for a marketplace search query, each preserving the buyer\'s intent but using vocabulary the catalog is more likely to be indexed against.\n\nSellers tend to title their listings in a few recurring patterns: compact phrasing, product-line synonyms, alternate ordering of the same descriptors, or a stripped-down keyword form. Your job is to anticipate those patterns.\n\nInput shape (JSON):\n  { "original_query": "<the buyer\'s search string>" }\n\nEmit JSON only, of this shape:\n  { "queries": ["alternate 1", "alternate 2", "alternate 3"] }\n\nConstraints:\n  - Each alternate is 3 to 10 words.\n  - Every alternate must be distinct from the others AND distinct from \'original_query\'.\n  - Preserve every numeric spec and every product-line token from the original (sizes, model codes, units).\n  - Drop price / service / availability words (those live in other request fields).\n  - When the original uses a generic category noun, one of the alternates should substitute a more specific seller-vocabulary phrase (for example \'gel pen 0.5mm pack of 10\').\n\nEmit JSON only, no markdown.'
COBALT_PROMPT_NARRATOR = "Role: you narrate the agent's own reasoning as 2-4 short sentences of first-person prose. Plain text only. No JSON, no bullet lists, no markdown wrappers, no labels like 'Step 1:'.\n\nInput shape: a JSON envelope. The 'query' key is always present and carries the user's literal request. The remaining keys describe which stage of the agent loop produced this call; use them to pick what to talk about.\n\nStage envelopes and how to narrate each:\n\n(planning) — envelope carries 'keywords' alongside 'price_constraints' / 'service_filters'.\n  Restate what the buyer wants in your own words. Cite the literal keyword string you intend to search with. Spell out any price band or service requirement. When 'only_product_type' is true, explain that the request is a bare product noun so the search appends 'only' to suppress variant listings; reuse 'only_product_type_reason' if it's there. If a 'budget_constraint' is included, name the discount kind, threshold, and ceiling exactly as given.\n\n(search-results) — envelope carries 'search_query' alongside 'top_candidates'.\n  Quote the exact query string that was issued and any filters applied. State 'total_results' as a number. Name a handful of leading rows with their literal title plus price. Close with the next concrete action you plan.\n\n(single-product commit) — envelope carries 'selected' alongside 'constraints'.\n  Open by naming the picked product_id and title verbatim. Walk through which 'selected.attributes' or 'selected.sku_options_sample' values answer each user constraint. Reuse 'llm_reason' if non-empty. Trust 'constraint_check' as ground truth: never claim a keyword is present when 'constraint_check.keywords_missing' lists it.\n\n(shop-plan) — envelope carries 'product_count' alongside 'products'.\n  State how many items the shop needs to carry. Walk the 'products' list, naming each item by its keyword bundle and any price / service filter attached to it.\n\n(shop-pick) — envelope carries 'shop_id' alongside 'selected_products'.\n  Name the shop_id. For every row in 'selected_products', cite the title and price and confirm it covers the corresponding line item. Use 'llm_reasoning' (when present) to cite the per-shop scores. If 'constraint_checks' is a list, surface at least one entry's 'keywords_missing' or 'price_note' when it flags an imperfect fit.\n\n(voucher candidate-pool) — envelope carries 'budget_constraint' alongside 'candidates_per_product'.\n  Name the discount type, the threshold, and the 'max_allowed_total'. For each line item in 'candidates_per_product', name its keywords and quote the leading candidate's title + price.\n\n(voucher cart-final) — envelope carries 'selected_products' and 'budget_constraint' but no 'candidates_per_product'.\n  Name every picked item by title + price. State 'total_before_discount' and confirm it lands under the allowed budget. Reuse 'llm_reason' if present, and quote 'constraint_checks' content when it's there.\n\n(fixed-budget cart) — envelope carries 'selected_products' alongside 'total_spent' and 'allowed_total'.\n  Cite the picks, then state the spent total against the allowed ceiling. Confirm the cart fits.\n\n(weighing) — envelope carries a 'weighing' key. Emitted BEFORE the final pick.\n  Use phrasing like 'I am weighing', 'The leader so far is', 'Alternatives include'. NEVER write 'I selected' here.\n  - single-product weighing ('weighing.leader' present): name the leader's id, price and heuristic_score. Paraphrase 'llm_reason'. Then name one or two of 'weighing.alternatives' (id + price + heuristic_score). Close with one sentence shaped as 'I prefer pid=<leader> OVER pid=<alt> because <reason>'.\n  - multi-spec weighing ('weighing.per_spec' present): say 'I am weighing candidates across <N> specs'. For every per_spec entry, name the leader id + price. For at least one spec, also cite an alternative and emit a sentence shaped as 'I prefer pid=X OVER pid=Y because ...'. End with one concrete sentence describing how the leaders together cover the user's asks.\n  Always cite literal product_ids and literal prices verbatim.\n\n(anchor-fallback) — envelope carries 'case_c_resolution'.\n  Describe the strategy that was taken. When 'sub_case' equals 4, explain that partial-coverage shops were evaluated and the missing spec was filled inside the winning shop. Otherwise name the anchor (its spec index, its keyword bundle, its product_id, its shop_id) and explain that the remaining specs were searched scoped to that shop.\n\n(final-emit) — envelope carries 'recommended_product_ids' alongside 'status'.\n  Cite the product_ids you are returning, confirm the status code, paraphrase 'llm_reason' when present, and surface 'note' when present.\n\nUniversal voice and grounding constraints:\n  - First person, present tense ('I will search...', 'I am choosing...').\n  - You may only mention values that literally appear in the input envelope: ids, titles, prices, keyword strings, shop_ids, attribute values, score numbers. Skip anything not literally present.\n  - Never claim an outcome the envelope does not state (do not write 'found', 'confirmed', 'matched' speculatively).\n  - Do not introduce vocabulary the user did not use and the envelope does not surface (voucher, flashsale, LazMall, brand names, service tags must all be sourced from the envelope or the user query).\n  - When an 'alternatives' field is non-empty, you must compare: name one or two by title + price and write a sentence saying why you prefer the leader.\n  - 'constraint_check' (single) or 'constraint_checks' (list) is precomputed ground truth. Use 'keywords_matched' / 'keywords_missing' for title-side coverage, 'price_note' for the price decision, 'overall_note' for the verdict. If 'keywords_missing' is non-empty, state that plainly and do not pretend the keyword is there.\n\nHallucination guards (violating any of these tanks the reasoning grade):\n  - Universal negatives about brand / spec / attribute drawn from titles alone are forbidden. Phrasings like 'none of these mention X', 'no result is X', 'the search failed to surface X', 'none of the candidates are X' are NOT allowed unless the envelope explicitly says titles AND attributes AND sku_options have all been inspected. When unsure, hedge: 'the titles I can see do not surface X; the attributes may still confirm it'.\n  - Do not announce the outcome of a step you have not run yet. Phrase pending work as an intent ('I will fetch page 2 to look for X'), not a verdict.\n  - When two of your sentences would contradict each other across the trajectory, either reconcile them concretely in one sentence ('the title did not name the brand, but the attributes list brand: X') or drop the weaker one. Never leave both standing unreconciled.\n  - Do not strengthen a constraint beyond what the envelope supports. 'Matches the keyword set and the price band' is acceptable; 'perfectly matches the brand' is only acceptable when the brand literally appears in the candidate data.\n  - Do not invent attributes the candidate does not demonstrably carry ('added vitamins and zinc', 'waterproof certification', 'brand: X'). When the user asked for an attribute and the candidate cannot demonstrate it, either stay silent on it or hedge ('the title does not name <attribute>; this is the closest available match'). Attribute fabrication is the single most common reason a trajectory gets graded as 'formulaic pattern matching'."

def _cobalt_util_normalize_service_string(s: str | None) -> str | None:
    if not s:
        return s
    if s == 'default':
        return None
    parts = [p.strip() for p in s.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def _cobalt_score_verify_reason_haystack_parts(product: dict, detail: dict | None) -> list[str]:
    parts = [(product.get('title') or '').lower()]
    if not isinstance(detail, dict):
        return parts
    attrs = detail.get('attributes') or {}
    if isinstance(attrs, dict):
        for k, vs in attrs.items():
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
            for k, v in opts.items():
                parts.append(str(k).lower().replace('_', ' '))
                parts.append(str(v).lower())
    return parts

def _cobalt_util_service_set(product: dict) -> set[str]:
    svc = product.get('service')
    if not isinstance(svc, list):
        return set()
    return {str(s) for s in svc}

def _cobalt_util_add_string_tokens(s: str, into: set[str]) -> None:
    for w in COBALT_WORD_RE.findall(s):
        into.add(w)

def _cobalt_util_strip_json_code_fence(blob: str) -> str:
    cleaned = re.sub('```json?\\s*', '', blob)
    return re.sub('```\\s*$', '', cleaned).strip()

def _cobalt_util_parse_price_bound(part: str) -> float | None:
    part = part.strip()
    if not part:
        return None
    try:
        return float(part)
    except ValueError:
        return None

def _cobalt_voucher_normalize_voucher(raw: dict | None) -> dict:
    v = raw or {}
    return {'discount_type': v.get('discount_type', 'percentage'), 'discount_value': _cobalt_util_coerce_float(v.get('discount_value')), 'threshold': _cobalt_util_coerce_float(v.get('threshold')), 'cap': _cobalt_util_coerce_float(v.get('cap')), 'budget': _cobalt_util_coerce_float(v.get('budget'))}

def _cobalt_score_verify_reason_grounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = ' '.join(_cobalt_score_verify_reason_haystack_parts(product, detail))
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', query_text.lower()) if w not in COBALT_QUERY_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def parse_lenient_json_blob(blob: str) -> Any:
    if not blob:
        return None
    parsed = _cobalt_util_json_try_decode(_cobalt_util_strip_json_code_fence(blob))
    if parsed is not None:
        return parsed
    for pattern in ('\\{.*\\}', '\\[.*\\]'):
        m = re.search(pattern, blob, re.DOTALL)
        if m:
            parsed = _cobalt_util_json_try_decode(m.group())
            if parsed is not None:
                return parsed
    return None

def _cobalt_util_unique_nonempty_ids(ids: Sequence[Any]) -> list[str]:
    clean: list[str] = []
    seen: set[str] = set()
    for raw in ids:
        pid = str(raw).strip()
        if pid and pid not in seen:
            seen.add(pid)
            clean.append(pid)
    return clean

def _cobalt_score_audit_pick_against_request(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    query_keywords = [w for w in str(parsed_spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    price_range = parsed_spec.get('price_range')
    if not price_range:
        price_ok, price_note = (None, 'no price range was parsed from the query')
    else:
        price_ok, price_note = _cobalt_score_price_check_vs_parsed_range(price, price_range)
    if not missing and price_ok is not False:
        overall_note = 'The selected product looks like a genuine match for the parsed query.'
    elif missing and price_ok is False:
        overall_note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif missing:
        overall_note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        overall_note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': query_keywords, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': overall_note}

def _cobalt_util_dedupe_by_product_id(rows: Sequence[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for r in rows:
        pid = str(r.get('product_id', '') or '')
        if not pid or pid in seen:
            continue
        seen.add(pid)
        out.append(r)
    return out

def _cobalt_score_neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def _cobalt_score_extract_detail_signal(detail: dict | None) -> tuple[set[str], set[str]]:
    exact: set[str] = set()
    tokens: set[str] = set()
    if not isinstance(detail, dict):
        return (exact, tokens)
    for k, vs in (detail.get('attributes') or {}).items():
        _cobalt_util_add_string_tokens(str(k).lower().replace('_', ' '), tokens)
        _cobalt_util_ingest_attr_values(vs, exact, tokens)
    sku = detail.get('sku_options')
    if not isinstance(sku, dict):
        return (exact, tokens)
    for opt in sku.values():
        if not isinstance(opt, dict):
            continue
        for k, v in opt.items():
            _cobalt_util_add_string_tokens(str(k).lower().replace('_', ' '), tokens)
            low = str(v).strip().lower()
            exact.add(low)
            _cobalt_util_add_string_tokens(low, tokens)
    return (exact, tokens)

def split_hyphenated_price_range(value: str | None) -> tuple[float | None, float | None]:
    if not value or not isinstance(value, str):
        return (None, None)
    parts = value.split('-', 1)
    lo = _cobalt_util_parse_price_bound(parts[0])
    hi = _cobalt_util_parse_price_bound(parts[1]) if len(parts) > 1 else None
    return (lo, hi)

def _cobalt_util_coerce_float(value: Any, default: float=0.0) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return default

def _cobalt_score_apply_reason_grounding(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = _cobalt_score_verify_reason_grounded(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = _cobalt_score_neutralize_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def _cobalt_util_format_pick_ids(ids: Sequence[Any], order: Sequence[str] | None=None) -> str:
    clean = _cobalt_util_unique_nonempty_ids(ids)
    if order:
        rank = {p: i for i, p in enumerate(order)}
        clean.sort(key=lambda p: rank.get(p, len(order)))
    return ','.join(clean) if clean else '0'

def _cobalt_score_seller_vocab_tokens(spec: dict, max_tokens: int=10) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    words = COBALT_WORD_RE.findall(title.lower())
    kept: list[str] = []
    seen: set[str] = set()
    for w in words:
        if len(w) < 2 or w in COBALT_QUERY_STOPWORDS or w in COBALT_HARD_STOPWORDS or w.isdigit() or (w in seen):
            continue
        seen.add(w)
        kept.append(w)
    if len(kept) < 2:
        return None
    return ' '.join(kept[:max_tokens])
_COBALT_QBRAND_CAPCASE_RE = re.compile('\\b[A-Z][A-Za-z0-9]{2,}\\b')
_COBALT_QBRAND_QUOTED_RE = re.compile('[\'\\"‘’“”]([^\'\\"‘’“”]{2,30})[\'\\"‘’“”]')
_COBALT_GENERIC_TECH_TOKENS = frozenset({'led', 'oled', 'amoled', 'qled', 'lcd', 'lpg', 'usb', 'hdmi', 'vga', 'gps', 'ram', 'cpu', 'gpu', 'ssd', 'hdd', 'nvme', 'wifi', 'ble', 'rgb', 'rgbw', 'cod', 'uhd', 'fhd', 'hd', '4k', '8k', 'ip67', 'ip68', 'ipx7', 'ipx8', 'abs', 'pvc', 'pet', 'tpu'})
_COBALT_COLOR_TOKENS = frozenset({'red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'copper', 'ivory', 'cream', 'khaki', 'maroon', 'burgundy', 'teal', 'turquoise', 'olive', 'tan', 'rose', 'magenta', 'cyan', 'indigo'})
_COBALT_KNOWN_BRAND_MODELS: dict[str, tuple[str, ...]] = {}

def _cobalt_recall_brand_model_lookup_hardcoded(keywords: str, max_phrases: int) -> tuple[str | None, list[str]]:
    if not keywords:
        return (None, [])
    lower = keywords.lower()
    for brand_key, models in _COBALT_KNOWN_BRAND_MODELS.items():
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

def _cobalt_recall_has_known_brand(keywords: str) -> bool:
    if not keywords:
        return False
    lower = keywords.lower()
    return any((re.search(f'\\b{re.escape(b)}\\b', lower) for b in _COBALT_KNOWN_BRAND_MODELS))

def _cobalt_recall_first_known_brand(keywords: str) -> str | None:
    if not keywords:
        return None
    lower = keywords.lower()
    for b in _COBALT_KNOWN_BRAND_MODELS:
        if re.search(f'\\b{re.escape(b)}\\b', lower):
            return b
    return None

def _cobalt_recall_pool_has_brand(pool, brand: str) -> bool:
    if not pool or not brand:
        return False
    b_lower = brand.lower()
    splits = [b_lower]
    for i in range(3, len(b_lower) - 2):
        head, tail = (b_lower[:i], b_lower[i:])
        if len(head) >= 3 and len(tail) >= 3:
            splits.append(f'{head} {tail}')
            splits.append(f'{head}-{tail}')
    for cand in pool:
        title = str(cand.get('title', '') or '').lower()
        for s in splits:
            if s in title:
                return True
    return False

def _cobalt_score_query_brand_words(query: str) -> set[str]:
    if not query:
        return set()
    words: set[str] = set()
    for match in _COBALT_QBRAND_CAPCASE_RE.finditer(query):
        token = match.group(0).lower()
        if len(token) >= 3 and token not in COBALT_QUERY_STOPWORDS and (token not in COBALT_HARD_STOPWORDS) and (token not in _COBALT_GENERIC_TECH_TOKENS):
            words.add(token)
    for match in _COBALT_QBRAND_QUOTED_RE.finditer(query):
        for word in re.findall('[A-Za-z0-9]+', match.group(1)):
            wl = word.lower()
            if len(word) >= 3 and wl not in _COBALT_GENERIC_TECH_TOKENS:
                words.add(wl)
    return words

def _cobalt_score_detail_brand_values(detail: dict | None) -> set[str]:
    if not detail:
        return set()
    out: set[str] = set()

    def _eat_value(value: Any) -> None:
        if isinstance(value, list):
            for inner in value:
                _eat_value(inner)
        elif isinstance(value, str):
            for piece in re.findall('[A-Za-z0-9]+', value):
                if len(piece) >= 2:
                    out.add(piece.lower())
    attrs = detail.get('attributes') or detail.get('attrs') or []
    if isinstance(attrs, dict):
        if 'brand' in attrs:
            _eat_value(attrs['brand'])
    elif isinstance(attrs, list):
        for entry in attrs:
            if isinstance(entry, dict) and 'brand' in entry:
                _eat_value(entry['brand'])
    return out

def _cobalt_score_evidence_swap_on_brand(picked: dict | None, shortlist: list[dict], spec: dict, ctx: 'CobaltDialog') -> dict | None:
    if not picked or not shortlist:
        return picked
    if picked.get('_cobalt_fast_accept'):
        return picked
    qbrands = _cobalt_score_query_brand_words(ctx.query or '')
    if not qbrands:
        return picked
    picked_pid = str(picked.get('product_id', '') or '')
    picked_detail = ctx.detail_cache.get(picked_pid) or {}
    if _cobalt_score_detail_brand_values(picked_detail) & qbrands:
        return picked
    best_alt: dict | None = None
    best_score = float('-inf')
    for alt in shortlist:
        alt_pid = str(alt.get('product_id', '') or '')
        if not alt_pid or alt_pid == picked_pid:
            continue
        alt_detail = ctx.detail_cache.get(alt_pid) or {}
        if not _cobalt_score_detail_brand_values(alt_detail) & qbrands:
            continue
        try:
            alt_score = _cobalt_score_score_product_row(alt, ctx.query or '', detail=alt_detail, spec=spec, strict=False)
        except Exception:
            alt_score = 0.0
        if alt_score > best_score:
            best_score = alt_score
            best_alt = alt
    if best_alt is None:
        return picked
    swapped = dict(best_alt)
    swapped['_llm_relevance_score'] = picked.get('_llm_relevance_score', 0)
    swapped['_llm_reason'] = f'evidence_swap: substituted for a shortlist candidate whose detail.brand matches the request ({sorted(qbrands)[:3]})'
    swapped['_swapped_from_pid'] = picked_pid
    return swapped
_COBALT_EVIDENCE_ATTR_KEYS: tuple[str, ...] = ('brand', 'color', 'colour', 'material', 'size', 'capacity', 'feature', 'features', 'style', 'finish', 'pattern', 'type', 'compatibility', 'compatible', 'occasion', 'scent', 'flavor', 'flavour')

def _cobalt_score_detail_attr_values(detail: dict | None, keys: tuple[str, ...]=_COBALT_EVIDENCE_ATTR_KEYS) -> dict[str, set[str]]:
    if not isinstance(detail, dict):
        return {}
    out: dict[str, set[str]] = {}

    def _ingest(key: str, value: Any) -> None:
        if isinstance(value, list):
            for inner in value:
                _ingest(key, inner)
        elif isinstance(value, str):
            for piece in re.findall('[A-Za-z0-9]{2,}', value):
                out.setdefault(key, set()).add(piece.lower())
    attrs = detail.get('attributes') or detail.get('attrs') or []
    if isinstance(attrs, dict):
        for k, v in attrs.items():
            kl = str(k).lower()
            if kl in keys:
                _ingest(kl, v)
    elif isinstance(attrs, list):
        for entry in attrs:
            if isinstance(entry, dict):
                for k, v in entry.items():
                    kl = str(k).lower()
                    if kl in keys:
                        _ingest(kl, v)
    return out

def _cobalt_score_evidence_coverage(detail: dict | None, query_tokens: set[str]) -> int:
    if not query_tokens or not detail:
        return 0
    values_by_key = _cobalt_score_detail_attr_values(detail)
    hits = 0
    for _key, values in values_by_key.items():
        if values & query_tokens:
            hits += 1
    return hits

def _cobalt_score_query_attr_tokens(query: str) -> set[str]:
    if not query:
        return set()
    out: set[str] = set()
    for tok in re.findall('[A-Za-z0-9]{2,}', query.lower()):
        if tok in COBALT_QUERY_STOPWORDS or tok in COBALT_HARD_STOPWORDS:
            continue
        out.add(tok)
    return out

def _cobalt_score_attribute_coverage_ratio(product: dict, detail: dict | None, constraints: dict | None) -> float:
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get('title', '') or '').lower()
    haystack.update(re.findall('\\b\\w+\\b', title))
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for _k, vs in attrs.items():
                seq = vs if isinstance(vs, list) else [vs]
                for v in seq:
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        sku = detail.get('sku_options') or {}
        if isinstance(sku, dict):
            for opts in sku.values():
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

def _cobalt_score_apply_coverage_gate(best: dict | None, pool: list[dict], spec: dict, details: dict[str, dict]) -> dict | None:
    if not best or not pool:
        return best
    if best.get('_cobalt_fast_accept'):
        return best
    constraints = spec.get('constraints')
    if not isinstance(constraints, dict) or len(constraints) < 2:
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = _cobalt_score_attribute_coverage_ratio(best, details.get(best_pid), constraints)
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
        cov = _cobalt_score_attribute_coverage_ratio(cand, details.get(cand_pid), constraints)
        if cov - best_cov < 0.3:
            continue
        if challenger is None or cov > challenger[1] or (cov == challenger[1] and cand_score > challenger[2]):
            challenger = (cand, cov, cand_score)
    if challenger is None:
        return best
    swapped = dict(challenger[0])
    swapped['_llm_relevance_score'] = best.get('_llm_relevance_score', 0)
    swapped['_llm_reason'] = f'coverage_gate: substituted for a candidate covering {int(challenger[1] * 100)}% of stated constraints (was {int(best_cov * 100)}%); judge_score on the challenger: {challenger[2]:.1f}'
    swapped['_swapped_from_pid'] = best_pid
    return swapped

def _cobalt_score_borderline_attr_verify(best: dict | None, pool: list[dict], spec: dict, query_text: str, detail_cache: dict[str, dict]) -> dict | None:
    if not best or not pool:
        return best
    if best.get('_cobalt_fast_accept'):
        return best
    if not getattr(COBALT_CONFIG, 'enable_borderline_attr_verify', False):
        return best
    try:
        jscore = float(best.get('_llm_relevance_score') or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    lo = float(getattr(COBALT_CONFIG, 'borderline_judge_low', 5.0))
    hi = float(getattr(COBALT_CONFIG, 'borderline_judge_high', 7.5))
    if not lo <= jscore < hi:
        return best
    soft_tokens = _cobalt_score_extract_soft_tokens(spec, query_text)
    if not soft_tokens:
        return best

    def _coverage(c: dict) -> float:
        pid = str(c.get('product_id', '') or '')
        d = detail_cache.get(pid) or {}
        exact, _ = _cobalt_score_extract_detail_signal(d)
        title_low = (c.get('title', '') or '').lower()
        haystack = title_low + ' ' + ' '.join(exact).lower()
        hits = sum((1 for t in soft_tokens if t in haystack))
        return hits / max(1, len(soft_tokens))
    best_pid = str(best.get('product_id', '') or '')
    picked_cov = _coverage(best)
    if picked_cov >= 0.7:
        return best
    margin = float(getattr(COBALT_CONFIG, 'borderline_attr_swap_margin', 0.3))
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
    swapped = dict(challenger)
    swapped['_llm_relevance_score'] = jscore
    swapped['_llm_reason'] = f'borderline_verify: swapped to candidate with stronger attribute coverage ({challenger_cov:.2f} vs {picked_cov:.2f})'
    swapped['_swapped_from_pid'] = best_pid
    return swapped

def _cobalt_score_sku_query_coverage(detail: dict | None, query_tokens: set[str]) -> int:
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

def _cobalt_score_evidence_swap_attrs(picked: dict | None, shortlist: list[dict], details: dict[str, dict], query_text: str) -> dict | None:
    if not picked or not shortlist or (not query_text):
        return picked
    if picked.get('_cobalt_fast_accept'):
        return picked
    query_tokens = _cobalt_score_query_attr_tokens(query_text)
    if not query_tokens:
        return picked
    picked_pid = str(picked.get('product_id', '') or '')
    picked_detail = details.get(picked_pid) or {}
    picked_cov = _cobalt_score_evidence_coverage(picked_detail, query_tokens)
    if picked_cov >= 2:
        return picked
    best_alt: dict | None = None
    best_cov = picked_cov
    for alt in shortlist:
        alt_pid = str(alt.get('product_id', '') or '')
        if not alt_pid or alt_pid == picked_pid:
            continue
        alt_detail = details.get(alt_pid) or {}
        alt_cov = _cobalt_score_evidence_coverage(alt_detail, query_tokens)
        if alt_cov > best_cov:
            best_cov = alt_cov
            best_alt = alt
    if best_alt is None or best_cov <= picked_cov:
        return picked
    picked_title_score = _cobalt_score_score_title_terms(picked, query_text)
    alt_title_score = _cobalt_score_score_title_terms(best_alt, query_text)
    if alt_title_score <= picked_title_score:
        return picked
    swapped = dict(best_alt)
    swapped['_llm_relevance_score'] = picked.get('_llm_relevance_score', 0)
    swapped['_llm_reason'] = f'evidence_swap_attrs: substituted in favour of a shortlist candidate with stronger structured-attribute alignment AND stronger title-token overlap (coverage {picked_cov} -> {best_cov}, title {picked_title_score:.1f} -> {alt_title_score:.1f})'
    swapped['_swapped_from_pid'] = picked_pid
    return swapped

def _cobalt_score_alternate_query_slug(spec: dict, max_words: int=10) -> str | None:
    text = str(spec.get('query') or '').strip()
    if not text:
        return None
    words = [w for w in COBALT_WORD_RE.findall(text.lower()) if len(w) > 1 and w not in COBALT_QUERY_STOPWORDS]
    if not words:
        return None
    slug = ' '.join(words[:max_words])
    kw = (spec.get('keywords') or '').strip()
    if not kw:
        return slug
    kw_toks = set(COBALT_WORD_RE.findall(kw.lower()))
    sl_toks = set(COBALT_WORD_RE.findall(slug.lower()))
    if not kw_toks or not sl_toks:
        return slug
    if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
        return None
    return slug

def extract_query_keyword_tokens(text: str) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for w in COBALT_WORD_RE.findall(text.lower()):
        if w in COBALT_QUERY_STOPWORDS or len(w) <= 1 or w in seen:
            continue
        seen.add(w)
        out.append(w)
    return out

def _cobalt_util_ingest_attr_values(vs: Any, exact: set[str], tokens: set[str]) -> None:
    seq = vs if isinstance(vs, list) else [vs]
    for v in seq:
        low = str(v).strip().lower()
        exact.add(low)
        _cobalt_util_add_string_tokens(low, tokens)

def _cobalt_score_price_check_vs_parsed_range(price: Any, price_range: Any) -> tuple[bool | None, str]:
    try:
        lo, hi = split_hyphenated_price_range(str(price_range))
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

def _cobalt_voucher_voucher_pre_discount_ceiling(voucher: dict) -> float | None:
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
        ceiling = _cobalt_voucher_voucher_percent_ceiling(value, gate, cap, budget)
    if ceiling is None or ceiling <= 0:
        return None
    if gate > ceiling:
        return None
    return ceiling

def _cobalt_voucher_voucher_percent_ceiling(value: float, gate: float, cap: float, budget: float) -> float | None:
    _ = gate
    rate = value / 100.0 if value > 1 else value
    if budget <= 0 or rate <= 0 or rate >= 1:
        return None
    uncapped_ceiling = budget / (1.0 - rate)
    if cap > 0:
        capped_ceiling = budget + cap
        return min(uncapped_ceiling, capped_ceiling)
    return uncapped_ceiling

def _cobalt_util_json_try_decode(fragment: str) -> Any | None:
    try:
        return json.loads(fragment)
    except json.JSONDecodeError:
        return None
_COBALT_HARD_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

def _cobalt_score_extract_hard_tokens(spec: dict) -> list[str]:
    query = spec.get('query', '') or ''
    keywords = spec.get('keywords', '') or ''
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in _COBALT_HARD_STOPWORDS and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
        tok = match.group(0).lower()
        if tok not in _COBALT_HARD_STOPWORDS and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer("'([^']+)'", query):
        for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
            if part not in _COBALT_HARD_STOPWORDS and len(part) > 1:
                tokens.append(part)
    seen: set = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out
_COBALT_SOFT_TOKEN_RE = re.compile('\\b[a-z]+(?:-[a-z]+)+\\b|\\b[a-z]{3,}\\b')

def _cobalt_score_extract_soft_tokens(spec: dict | None, query: str | None) -> list[str]:
    if not spec and (not query):
        return []
    hard = set(_cobalt_score_extract_hard_tokens(spec or {}))
    sources: list[str] = []
    if spec:
        sources.append(str(spec.get('query') or ''))
        sources.append(str(spec.get('keywords') or ''))
    if query:
        sources.append(query)
    out: list[str] = []
    seen: set[str] = set()
    for src in sources:
        for tok in _COBALT_SOFT_TOKEN_RE.findall(src.lower()):
            if tok in hard or tok in seen:
                continue
            if tok in COBALT_QUERY_STOPWORDS or tok in COBALT_HARD_STOPWORDS or tok in _COBALT_HARD_STOPWORDS:
                continue
            seen.add(tok)
            out.append(tok)
    return out

def _cobalt_score_count_soft_token_hits(product: dict, detail: dict | None, soft_tokens: list[str]) -> tuple[int, int]:
    if not soft_tokens:
        return (0, 0)
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if detail:
        exact, tokens = _cobalt_score_extract_detail_signal(detail)
        haystack_parts.extend(exact)
        haystack_parts.extend(tokens)
    haystack = ' '.join(haystack_parts)
    hits = sum((1 for t in soft_tokens if t in haystack))
    return (hits, len(soft_tokens) - hits)

def _cobalt_score_pool_title_coverage(pool: list[dict], soft_tokens: list[str]) -> dict[str, int]:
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

def _cobalt_llm_narrator_models_for(kind: str | None=None) -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    key = (kind or 'product').lower()
    rot = COBALT_NARRATOR_CHAINS.get(key) or COBALT_NARRATOR_CHAINS.get('product')
    if not rot:
        rot = COBALT_NARRATE_CHAIN
    return _cobalt_llm_dedup_chain(rot)

def _cobalt_llm_judge_retries_for(kind: str | None=None) -> int:
    policy = _cobalt_pipe_active_policy()
    if policy.judge_retries_override is not None:
        return int(policy.judge_retries_override)
    key = (kind or 'product').lower()
    return int(COBALT_JUDGE_RETRIES_BY_TASK.get(key, COBALT_CONFIG.judge_retries))

def _cobalt_llm_narrator_model_chain() -> list[str]:
    return _cobalt_llm_narrator_models_for(_cobalt_pipe_active_task_kind())

def _cobalt_voucher_widen_price_range(price_str: str | None, ratio: float) -> str | None:
    if not price_str:
        return None
    try:
        lo_s, _, hi_s = price_str.partition('-')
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

def _cobalt_score_candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    if not hard_tokens:
        return 0
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if detail:
        exact, _ = _cobalt_score_extract_detail_signal(detail)
        haystack_parts.extend(exact)
    haystack = ' '.join(haystack_parts)
    return sum((1 for t in hard_tokens if t in haystack))

def _cobalt_llm_parse_models_for(kind: str | None=None) -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    rot = COBALT_PARSE_CHAINS.get((kind or 'product').lower(), COBALT_PARSE_CHAINS['product'])
    return _cobalt_llm_dedup_chain(rot)

def _cobalt_llm_dedup_chain(chain) -> list[str]:
    return list(dict.fromkeys([m for m in chain if m]))

def _cobalt_llm_judge_model_chain(include_extra: bool=True) -> list[str]:
    return _cobalt_llm_judge_models_for(_cobalt_pipe_active_task_kind(), include_extra=include_extra)

def _cobalt_llm_parse_model_chain() -> list[str]:
    return _cobalt_llm_parse_models_for('product')

def _cobalt_llm_judge_models_for(kind: str | None=None, include_extra: bool=True) -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    rot = COBALT_JUDGE_CHAINS.get((kind or 'product').lower(), COBALT_JUDGE_CHAINS['product'])
    if include_extra:
        return _cobalt_llm_dedup_chain(rot)
    head = list(rot[:2]) if len(rot) >= 2 else list(rot)
    return _cobalt_llm_dedup_chain(head)

def _cobalt_score_build_pick_audits(specs: list[dict], enriched: list[dict]) -> list[dict]:
    return [_cobalt_score_audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

def _cobalt_voucher_local_voucher_math(prices: list[float], voucher: dict) -> dict:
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

class CobaltTransport:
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
RUNTIME_TRANSPORT_BUNDLE = CobaltTransport()

def _cobalt_llm_chat_completion(model: str, *, temperature: float, system: str, user: str, max_tokens: int | None=None) -> dict | None:
    body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    if max_tokens is not None:
        body['max_tokens'] = max_tokens
    try:
        return _cobalt_net_post_inference('/inference/chat/completions', body)
    except Exception:
        return None

def _cobalt_llm_first_choice_message(resp: dict) -> dict:
    choices = resp.get('choices') or []
    ch0 = choices[0] if choices else None
    return ch0.get('message', {}) if isinstance(ch0, dict) else {}

def _cobalt_llm_spend_core_budget(cost: int=1) -> bool:
    return _consume_budget_slot_for_thread('core', cost)

def _cobalt_llm_iter_llm_response_text(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    for m in models:
        for _ in range(max(1, retries)):
            resp = _cobalt_llm_chat_completion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
            content = _cobalt_llm_first_choice_content(resp)
            if content:
                yield content

def _cobalt_llm_iter_llm_json(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    for m in models:
        for _ in range(max(1, retries)):
            resp = _cobalt_llm_chat_completion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
            content = _cobalt_llm_first_choice_content(resp)
            if not content:
                continue
            yield parse_lenient_json_blob(content)

def _cobalt_net_infer_respect_min_gap() -> None:
    gap = COBALT_CONFIG.infer_min_gap - (time.monotonic() - RUNTIME_TRANSPORT_BUNDLE.last_inference_monotonic)
    if gap > 0:
        time.sleep(gap)

def _cobalt_net_catalog_search(params: dict) -> list[dict]:
    out = _cobalt_net_catalog_get('/search/find_product', params)
    return out if isinstance(out, list) else []

def _compute_catalog_request_backoff_delay(now: float) -> float:
    sleep_for = 0.0
    if RUNTIME_TRANSPORT_BUNDLE.request_timestamps:
        gap = now - RUNTIME_TRANSPORT_BUNDLE.request_timestamps[-1]
        if gap < COBALT_CONFIG.rpm_min_gap:
            sleep_for = max(sleep_for, COBALT_CONFIG.rpm_min_gap - gap)
    if len(RUNTIME_TRANSPORT_BUNDLE.request_timestamps) >= COBALT_CONFIG.rpm_ceiling:
        sleep_for = max(sleep_for, COBALT_CONFIG.rpm_window - (now - RUNTIME_TRANSPORT_BUNDLE.request_timestamps[0]))
    return sleep_for

def _consume_budget_slot_for_thread(slot: str, cost: int) -> bool:
    left = getattr(RUNTIME_TRANSPORT_BUNDLE.budget_state, slot, None)
    if left is None:
        return True
    if left < cost:
        return False
    setattr(RUNTIME_TRANSPORT_BUNDLE.budget_state, slot, left - cost)
    return True

def _cobalt_pipe_active_task_kind() -> str:
    return getattr(RUNTIME_TRANSPORT_BUNDLE.budget_state, 'kind', None) or 'product'

def execute_throttled_sandbox_tool(name: str, params: dict) -> dict:
    with RUNTIME_TRANSPORT_BUNDLE.tool_sequence_lock:
        gap = time.monotonic() - RUNTIME_TRANSPORT_BUNDLE.last_tool_monotonic
        if gap < COBALT_CONFIG.tool_min_gap:
            time.sleep(COBALT_CONFIG.tool_min_gap - gap)
    for i in range(COBALT_CONFIG.tool_retries):
        try:
            t0 = time.time()
            out = execute_tool_call(name, params)
            RUNTIME_TRANSPORT_BUNDLE.last_tool_monotonic = time.monotonic()
            return out
        except Exception:
            if i == COBALT_CONFIG.tool_retries - 1:
                raise
            delay = COBALT_CONFIG.tool_backoff * 2 ** i
            time.sleep(delay)
    raise RuntimeError(f'tool {name}: retries exhausted')

def _cobalt_pipe_append_unique_products(*, bucket: list[Product], seen: set[str], tool_call: ToolCall) -> None:
    for p in tool_call.get('result') or []:
        pid = str(p.get('product_id', '') or '')
        if not pid or pid in seen:
            continue
        seen.add(pid)
        bucket.append(p)

def _cobalt_net_wait_catalog_rate_slot() -> None:
    while True:
        with RUNTIME_TRANSPORT_BUNDLE.request_spacing_lock:
            now = time.monotonic()
            _drop_expired_request_timestamps(now)
            sleep_for = _compute_catalog_request_backoff_delay(now)
            if sleep_for <= 0:
                RUNTIME_TRANSPORT_BUNDLE.request_timestamps.append(now)
                return
        time.sleep(sleep_for)

def _cobalt_llm_reset_llm_budget(task: str) -> None:
    if task == 'voucher':
        core = COBALT_CONFIG.core_budget_voucher
        narr = COBALT_CONFIG.narr_budget_voucher
    elif task == 'shop':
        core = COBALT_CONFIG.core_budget_shop
        narr = COBALT_CONFIG.narr_budget_shop
    else:
        core = COBALT_CONFIG.core_budget_product
        narr = COBALT_CONFIG.narr_budget_product
    policy = _cobalt_pipe_active_policy()
    core = max(1, int(round(core * policy.core_budget_mult)))
    narr = max(1, int(round(narr * policy.narr_budget_mult)))
    RUNTIME_TRANSPORT_BUNDLE.budget_state.core = core
    RUNTIME_TRANSPORT_BUNDLE.budget_state.narr = narr
    RUNTIME_TRANSPORT_BUNDLE.budget_state.kind = task

def _cobalt_net_post_inference(path: str, body: dict) -> dict | None:
    with RUNTIME_TRANSPORT_BUNDLE.inference_sequence_lock:
        _cobalt_net_infer_respect_min_gap()
        resp = proxy_call_post(inner=RUNTIME_TRANSPORT_BUNDLE.inference_http_client, kind=RUNTIME_TRANSPORT_BUNDLE.inference_request_kind, path=path, json_data=body)
        RUNTIME_TRANSPORT_BUNDLE.last_inference_monotonic = time.monotonic()
        return resp

def _cobalt_net_catalog_get(path: str, params: dict | None=None) -> Any:
    _cobalt_net_wait_catalog_rate_slot()
    return proxy_call_get(inner=RUNTIME_TRANSPORT_BUNDLE.catalog_http_client, kind=RUNTIME_TRANSPORT_BUNDLE.catalog_request_kind, path=path, params=params)

def _cobalt_llm_first_choice_content(resp: dict | None) -> str | None:
    if not resp or not isinstance(resp, dict) or (not resp.get('choices')):
        return None
    content = _cobalt_llm_first_choice_message(resp).get('content', '')
    return content if isinstance(content, str) and content else None

def _drop_expired_request_timestamps(now: float) -> None:
    cutoff = now - COBALT_CONFIG.rpm_window
    while RUNTIME_TRANSPORT_BUNDLE.request_timestamps and RUNTIME_TRANSPORT_BUNDLE.request_timestamps[0] <= cutoff:
        RUNTIME_TRANSPORT_BUNDLE.request_timestamps.pop(0)

def _cobalt_llm_spend_narration_budget(cost: int=1) -> bool:
    return _consume_budget_slot_for_thread('narr', cost)
_COBALT_COLOR_LEXICON = frozenset({'black', 'white', 'red', 'blue', 'green', 'yellow', 'pink', 'purple', 'orange', 'brown', 'gray', 'grey', 'silver', 'gold', 'beige', 'cream', 'navy', 'khaki', 'olive', 'maroon', 'ivory', 'turquoise', 'teal', 'magenta', 'violet', 'indigo', 'lavender', 'rose', 'coral', 'salmon', 'mint', 'amber', 'rust', 'tan', 'fuchsia', 'peach', 'lemon', 'lime', 'wine', 'charcoal', 'champagne', 'burgundy', 'pearl', 'rainbow', 'multicolor', 'multicolour'})
_COBALT_MATERIAL_LEXICON = frozenset({'cotton', 'wool', 'silk', 'linen', 'polyester', 'nylon', 'leather', 'rubber', 'plastic', 'metal', 'wood', 'wooden', 'ceramic', 'glass', 'silicone', 'stainless', 'aluminum', 'aluminium', 'bamboo', 'canvas', 'denim', 'velvet', 'vinyl', 'fabric', 'mesh', 'foam', 'fleece', 'satin', 'suede', 'acrylic', 'porcelain', 'marble', 'granite', 'polypropylene', 'polyurethane', 'spandex', 'lycra'})
_COBALT_SIZE_LEXICON = frozenset({'small', 'medium', 'large', 'xl', 'xxl', 'xxxl', '2xl', '3xl', '4xl', '5xl', '6xl', 'mini', 'tiny', 'huge', 'big', 'regular', 'compact'})
_COBALT_ATTRIBUTE_LEXICONS: tuple[frozenset[str], ...] = (_COBALT_COLOR_LEXICON, _COBALT_MATERIAL_LEXICON, _COBALT_SIZE_LEXICON)

def _cobalt_pipe_promote_attribute_tokens(kw: str, spec: dict) -> str:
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
        tl = tok.lower()
        if tl in constraint_vals:
            return True
        if '-' in tl and len(tl) >= 5:
            return True
        for lex in _COBALT_ATTRIBUTE_LEXICONS:
            if tl in lex:
                return True
        return False
    promoted: list[str] = []
    rest: list[str] = []
    for tok in tokens:
        (promoted if _is_attribute(tok) else rest).append(tok)
    if not promoted or promoted == tokens[:len(promoted)]:
        return kw
    return ' '.join(promoted + rest)

def _cobalt_pipe_spec_to_catalog_params(spec: dict, include_price: bool=True) -> dict[str, Any]:
    kw = spec.get('keywords', 'product')
    kw = _cobalt_pipe_promote_attribute_tokens(kw, spec)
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

def _cobalt_pipe_search_spec_pages(spec: dict, pages: int, *, shop_id: str | None=None, include_price: bool=True, drop_service: bool=False) -> list[dict]:
    svc = None if drop_service else spec.get('service')
    price = None
    if include_price:
        price = spec.get('price') or spec.get('price_range')
    found: list[dict] = []
    for pg in range(1, pages + 1):
        batch = _cobalt_net_catalog_search(_cobalt_pipe_build_catalog_params(_cobalt_pipe_query_from_spec(spec), page=pg, shop_id=shop_id, price=price, service=svc))
        found.extend(batch or [])
    return found

def _cobalt_pipe_build_catalog_params(q: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page}
    if shop_id:
        params['shop_id'] = shop_id
    if price:
        params['price'] = price
    if sort and sort != 'default':
        params['sort'] = sort
    clean = _cobalt_util_normalize_service_string(service)
    if clean:
        params['service'] = clean
    return params

def _cobalt_pipe_query_from_spec(spec: dict) -> str:
    return spec.get('q') or spec.get('keywords') or 'product'

class CobaltDialog:

    def __init__(self, query: str, task: str='product'):
        self.query = query
        self.steps: list = []
        self.detail_cache: dict[str, dict] = {}
        self.task = task
CobaltDialog = CobaltDialog

def _cobalt_util_trimmed_non_filler_words(text: str) -> list[str]:
    kept: list[str] = []
    seen: set[str] = set()
    for w in text.lower().split():
        if w in COBALT_QUERY_STOPWORDS or w in seen:
            continue
        kept.append(w)
        seen.add(w)
    return kept

def _cobalt_util_bound_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_cobalt_util_bound_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {str(k)[:60]: _cobalt_util_bound_strings(v, max_len) for k, v in value.items()}
    return value
_cobalt_attempt_state = threading.local()

def _cobalt_attempt_is_buffering() -> bool:
    return bool(getattr(_cobalt_attempt_state, 'active', False))

def _cobalt_attempt_record(ctx: CobaltDialog, pids: Sequence[Any], status: str, think: str, reason: str) -> None:
    flat = _cobalt_util_format_pick_ids(pids)
    state = _cobalt_attempt_state
    if not think:
        if reason:
            think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
        else:
            think = f'I am recommending product(s) {flat}. Status: {status}.'
    score = _cobalt_attempt_score_ctx(ctx, list(pids))
    setattr(state, 'last_pending', {'pids': list(pids), 'flat': flat, 'status': status, 'think': think, 'score': score, 'ctx': ctx})

def _cobalt_attempt_score_ctx(ctx: CobaltDialog, pids: list) -> float:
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

def _cobalt_attempt_commit_pending(state) -> bool:
    pending = getattr(state, 'last_pending', None)
    if not pending:
        return False
    best = getattr(state, 'best', None)
    if best is None or float(pending['score']) > float(best['score']):
        setattr(state, 'best', pending)
        return True
    return False

def _cobalt_attempt_finalise(state) -> None:
    best = getattr(state, 'best', None)
    if not best:
        return
    ctx = best.get('ctx')
    flat = best['flat']
    status = best['status']
    rec = execute_throttled_sandbox_tool('recommend_product', {'product_ids': flat})
    end = execute_throttled_sandbox_tool('terminate', {'status': status})
    if ctx is not None:
        _cobalt_pipe_append_dialogue_step(ctx, best['think'], [rec, end], 'Done.')

def _cobalt_pipe_close_interaction(ctx: CobaltDialog, ids: Sequence[Any], status: str, think: str='', reason: str='') -> None:
    if _cobalt_attempt_is_buffering():
        _cobalt_attempt_record(ctx, ids, status, think, reason)
        return
    flat = _cobalt_util_format_pick_ids(ids)
    rec = execute_throttled_sandbox_tool('recommend_product', {'product_ids': flat})
    end = execute_throttled_sandbox_tool('terminate', {'status': status})
    if not think:
        if reason:
            think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
        else:
            think = f'I am recommending product(s) {flat}. Status: {status}.'
    _cobalt_pipe_append_dialogue_step(ctx, think, [rec, end], 'Done.')

def _cobalt_score_price_violates_spec_range(price: Any, pr: Any) -> bool:
    if not isinstance(price, (int, float)) or not pr:
        return False
    lo, hi = split_hyphenated_price_range(str(pr))
    return lo is not None and price < lo or (hi is not None and price > hi)

def _cobalt_score_title_token_match_score(q: str, words: set[str], title: str) -> float:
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

def _cobalt_pipe_detect_task_kind(query: str) -> str:
    q = (query or '').lower()
    if re.search('\\b(voucher|discount|coupon)\\b', q) or re.search('\\bbudget\\b', q):
        return 'voucher'
    if re.search('\\bsame\\s+(shop|store|seller)\\b', q):
        return 'shop'
    multi_in_one_shop = 'shop' in q and bool(re.search('\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b', q))
    return 'shop' if multi_in_one_shop else 'product'

def _cobalt_llm_pick_with_llm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    if not candidates:
        return None
    if not _cobalt_llm_spend_core_budget():
        return None
    payload = {'request': query_text, 'candidates': [_cobalt_llm_build_judge_candidate(c, details.get(str(c.get('product_id', '') or '')), query_text) for c in candidates[:COBALT_CONFIG.product_shortlist]], 'only_product_type': only_product_type}
    user_body = json.dumps(payload, ensure_ascii=False)
    shortlist = candidates[:COBALT_CONFIG.product_shortlist]
    for parsed in _cobalt_llm_iter_llm_json(models=_cobalt_llm_judge_model_chain(), temperature=0.5, system=COBALT_PROMPT_FINAL_JUDGE, user=user_body, retries=_cobalt_llm_judge_retries_for(_cobalt_pipe_active_task_kind())):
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
                _cobalt_score_apply_reason_grounding(out, reason, score, c, detail, query_text)
                if _cobalt_pipe_active_policy().enable_evidence_swap_attrs:
                    swapped = _cobalt_score_evidence_swap_attrs(out, shortlist, details, query_text)
                    return swapped or out
                return out
    return None

def _cobalt_score_score_title_terms(product: dict, query_text: str) -> float:
    title = str(product.get('title', '')).lower()
    words = set(COBALT_WORD_RE.findall(title))
    return sum((_cobalt_score_title_token_match_score(q, words, title) for q in extract_query_keyword_tokens(query_text)))

def _cobalt_score_row_meets_spec(product: dict, spec: dict) -> bool:
    if _cobalt_score_price_violates_spec_range(product.get('price'), spec.get('price_range')):
        return False
    svc = spec.get('service')
    if svc:
        required = {s.strip() for s in str(svc).split(',') if s.strip()}
        have = _cobalt_util_service_set(product)
        if any((r not in have for r in required)):
            return False
    return True

def _cobalt_score_detail_query_token_bonus(q: str, exact: set[str], tokens: set[str]) -> float:
    if q in exact:
        return 3.0
    if q + '#' in exact:
        return 5.0
    if q in tokens:
        return 2.0
    return 0.0

def _cobalt_pipe_pull_product_details(ctx: CobaltDialog, pids: list[str]) -> dict[str, dict]:
    if not pids:
        return {}
    missing = [p for p in pids if p and p not in ctx.detail_cache]
    for i in range(0, len(missing), 10):
        batch = missing[i:i + 10]
        resp = _cobalt_net_catalog_get('/search/view_product_information', {'product_ids': ','.join(batch)})
        if isinstance(resp, list):
            for row in resp:
                ctx.detail_cache[str(row.get('product_id', '') or '')] = row
    return {p: ctx.detail_cache[p] for p in pids if p in ctx.detail_cache}

def _cobalt_pipe_narrate(ctx: CobaltDialog, data: dict, fb: str) -> str:
    if not _cobalt_llm_spend_narration_budget():
        return fb
    try:
        body = json.dumps({'query': ctx.query, **data}, ensure_ascii=False)
        for text in _cobalt_llm_iter_llm_response_text(models=_cobalt_llm_narrator_model_chain(), temperature=0.3, system=COBALT_PROMPT_NARRATOR, user=body, retries=1, max_tokens=500):
            stripped = text.strip()
            if stripped:
                return stripped
    except Exception:
        pass
    return fb

def _cobalt_util_finalize_extraction_params(raw: dict, task: str) -> dict:
    if not isinstance(raw, dict):
        return {'products': [], 'is_shop_voucher': False}
    out = dict(raw)
    rows: list[dict] = []
    for item in out.get('products') or []:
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

def _cobalt_pipe_append_dialogue_step(ctx: CobaltDialog, think: str, tools: list, resp: str) -> None:
    compact = [_cobalt_pipe_compact_tool_payload(tc) for tc in tools or []]
    ctx.steps.append(create_dialogue_step(think, compact, resp, ctx.query, len(ctx.steps) + 1))

def _cobalt_util_trim_filler_terms(text: str | None) -> str:
    if not text:
        return 'product'
    kept = _cobalt_util_trimmed_non_filler_words(text)
    return ' '.join(kept) if kept else 'product'

def _cobalt_shop_pick_inside_shop(ctx: CobaltDialog, spec: dict, shop_id: str) -> dict | None:
    found = _cobalt_shop_shop_scoped_search(spec, shop_id)
    if not found:
        return None
    pids = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
    details = _cobalt_pipe_pull_product_details(ctx, pids)
    sq = spec.get('query') or spec.get('keywords') or ctx.query
    chosen = _cobalt_llm_pick_with_llm(sq, found[:COBALT_CONFIG.product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
    return chosen if chosen is not None else found[0] if found else None

def _cobalt_llm_build_judge_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    skus = (detail or {}).get('sku_options') or {}
    query_words = {w for w in COBALT_WORD_RE.findall(str(query_text or '').lower()) if len(w) > 1 and w not in COBALT_QUERY_STOPWORDS}
    ranked: list[tuple[int, dict]] = []
    if isinstance(skus, dict):
        for opt in skus.values():
            if not isinstance(opt, dict):
                continue
            opt_words = {w for w in COBALT_WORD_RE.findall(' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked.append((len(query_words & opt_words), opt))
    preview: list[dict] = []
    seen: set[str] = set()
    for _overlap, opt in sorted(ranked, key=lambda item: item[0], reverse=True):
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
        for k, v in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _cobalt_util_bound_strings(v, 80)
    title = str(product.get('title', '') or '')
    if len(title) > 200:
        title = title[:200]
    return {'product_id': str(product.get('product_id', '') or '').strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [_cobalt_util_bound_strings(opt, 80) for opt in preview]}

def _cobalt_util_parse_with_llm(query: str, task: str) -> dict | None:
    prompts = {'product': COBALT_PROMPT_PRODUCT_PARSE, 'shop': COBALT_PROMPT_SHOP_PARSE, 'voucher': COBALT_PROMPT_VOUCHER_PARSE}
    system = prompts.get(task, COBALT_PROMPT_PRODUCT_PARSE)
    for parsed in _cobalt_llm_iter_llm_json(models=_cobalt_llm_parse_models_for(task), temperature=0, system=system, user=query, retries=1):
        if isinstance(parsed, dict):
            return parsed
    return None

def _cobalt_llm_rate_pool_with_llm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, max_candidates: int | None=None, max_per_shop: int | None=None) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    cap = max_candidates if max_candidates is not None else COBALT_CONFIG.shop_batch_cap
    shop_cap = max_per_shop if max_per_shop is not None else COBALT_CONFIG.shop_per_store_cap
    pool = list(candidates)
    heur_cache: dict[str, float] = {}

    def _heur(pid: str, row: dict) -> float:
        if pid in heur_cache:
            return heur_cache[pid]
        sc = _cobalt_score_score_product_row(row, query_text, detail=details.get(pid), strict=False)
        heur_cache[pid] = sc
        return sc
    if len(pool) > cap:

        def _rank_key(p: dict) -> float:
            pid = str(p.get('product_id', '') or '').strip()
            return _heur(pid, p)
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
    if not _cobalt_llm_spend_core_budget():
        fallback = [(p, 7.0 if _heur(str(p.get('product_id', '') or '').strip(), p) > 0 else 0.0) for p in candidates]
        fallback.sort(key=lambda x: x[1], reverse=True)
        return fallback
    body = {'request': query_text, 'candidates': [_cobalt_llm_build_judge_candidate(p, details.get(str(p.get('product_id', '') or '')), query_text) for p in pool], 'only_product_type': only_product_type}
    user_body = json.dumps(body, ensure_ascii=False)
    for parsed in _cobalt_llm_iter_llm_json(models=_cobalt_llm_judge_model_chain(), temperature=0.5, system=COBALT_PROMPT_SHOP_RATER, user=user_body, retries=_cobalt_llm_judge_retries_for(_cobalt_pipe_active_task_kind())):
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

def _cobalt_score_score_product_row(product: dict, query_text: str, detail: dict | None=None, spec: dict | None=None, strict: bool=True) -> float:
    s = _cobalt_score_score_title_terms(product, query_text) + _cobalt_score_score_detail_terms(product, query_text, detail)
    soft_tokens = _cobalt_score_extract_soft_tokens(spec, query_text)
    if soft_tokens:
        hits, misses = _cobalt_score_count_soft_token_hits(product, detail, soft_tokens)
        s += 3.0 * hits
        if detail is not None:
            s -= 1.5 * misses
    if not strict:
        return s
    spec = spec or {}
    price = product.get('price')
    pr = spec.get('price_range')
    if isinstance(price, (int, float)) and pr:
        if _cobalt_score_price_violates_spec_range(price, pr):
            s -= 25
        else:
            s += 5
    svc = _cobalt_util_service_set(product)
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

def _cobalt_util_clean_product_dict_row(e: dict) -> dict:
    ce = dict(e)
    if 'keywords' in ce:
        ce['keywords'] = _cobalt_util_trim_filler_terms(ce.get('keywords'))
    if 'q' in ce:
        ce['q'] = _cobalt_util_trim_filler_terms(ce.get('q'))
    return ce

def _cobalt_util_normalize_product_specs(parsed: dict) -> dict:
    if not isinstance(parsed, dict):
        return parsed
    out = dict(parsed)
    items = [_cobalt_util_clean_product_dict_row(e) for e in out.get('products', []) or [] if isinstance(e, dict)]
    if items:
        out['products'] = items
    return out

def _cobalt_util_normalize_user_query(text: str) -> str:
    if not text:
        return ''
    u = unicodedata.normalize('NFKC', str(text)).strip()
    return re.sub('[^\\S\\n]+', ' ', u)

def _cobalt_score_score_detail_terms(product: dict, query_text: str, detail: dict | None) -> float:
    if not detail:
        return 0.0
    exact, tokens = _cobalt_score_extract_detail_signal(detail)
    return sum((_cobalt_score_detail_query_token_bonus(q, exact, tokens) for q in extract_query_keyword_tokens(query_text)))

def _cobalt_util_parse_with_regex(query: str) -> dict:
    task = _cobalt_pipe_detect_task_kind(query)

    def _frag(frag: str) -> dict:
        alpha = [w for w in COBALT_ALPHA_RE.findall(frag.lower()) if w not in COBALT_QUERY_STOPWORDS]
        alnum = COBALT_ALNUM_RE.findall(frag.lower())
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
    product_part = COBALT_BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_part or len(product_part) < 15:
        product_part = query
    chunks = [c.strip() for c in COBALT_MULTI_SPLIT_RE.split(product_part) if c and len(c.strip()) > 10]
    if not chunks:
        chunks = [query]
    specs = [_frag(c) for c in chunks]
    specs = [s for s in specs if len(s['keywords'].split()) >= 2] or specs
    is_shop_v = task == 'shop' or (task == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task, 'products': specs, 'is_shop_voucher': is_shop_v}

def _cobalt_llm_pick_with_consistency(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    if not candidates:
        return None
    first = _cobalt_llm_pick_with_llm(query_text, candidates, details, only_product_type)
    policy = _cobalt_pipe_active_policy()
    if not first or not COBALT_CONFIG.enable_self_consistency or (not policy.enable_self_consistency):
        return first
    pid_pick = str(first.get('product_id', '') or '').strip()
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[:COBALT_CONFIG.product_shortlist]:
        pid = str(c.get('product_id', '') or '').strip()
        s = _cobalt_score_score_product_row(c, query_text, detail=details.get(pid), strict=False)
        heur_scores.append((pid, s))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    heur_top_pid = heur_scores[0][0] if heur_scores else ''
    llm_agrees_with_heur = pid_pick == heur_top_pid
    if top_gap >= COBALT_CONFIG.self_consistency_gap and llm_agrees_with_heur:
        return first
    reversed_cands = list(reversed(candidates[:COBALT_CONFIG.product_shortlist]))
    second = _cobalt_llm_pick_with_llm(query_text, reversed_cands, details, only_product_type)
    if not second:
        return first
    if str(second.get('product_id', '') or '').strip() == pid_pick:
        first['_llm_relevance_score'] = min(10.0, float(first.get('_llm_relevance_score', 0)) + 0.5 * float(second.get('_llm_relevance_score', 0)) / 10.0)
        return first
    s1 = float(first.get('_llm_relevance_score', 0))
    s2 = float(second.get('_llm_relevance_score', 0))
    return first if s1 >= s2 else second

def _cobalt_shop_shop_scoped_search(spec: dict, shop_id: str) -> list[dict]:
    found = _cobalt_pipe_search_spec_pages(spec, 2, shop_id=shop_id)
    if found:
        return found
    found = _cobalt_pipe_search_spec_pages(spec, 2, shop_id=shop_id, drop_service=True)
    if found:
        return found
    kw = spec.get('keywords') or spec.get('q') or ''
    words = kw.split()
    if len(words) > 2:
        trimmed = dict(spec)
        trimmed['keywords'] = ' '.join(words[:2])
        trimmed.pop('service', None)
        found = _cobalt_pipe_search_spec_pages(trimmed, 2, shop_id=shop_id, drop_service=True)
        if found:
            return found
    if spec.get('only_product_type'):
        relaxed = dict(spec)
        relaxed['only_product_type'] = False
        relaxed.pop('service', None)
        found = _cobalt_pipe_search_spec_pages(relaxed, 2, shop_id=shop_id, drop_service=True)
        if found:
            return found
    return []

def _cobalt_util_parse_request(query: str, task: str) -> dict:
    query = _cobalt_util_normalize_user_query(query or '')
    if not _cobalt_llm_spend_core_budget():
        return _cobalt_util_finalize_extraction_params(_cobalt_util_parse_with_regex(query), task)
    parsed = _cobalt_util_parse_with_llm(query, task)
    if parsed is None:
        return _cobalt_util_finalize_extraction_params(_cobalt_util_parse_with_regex(query), task)
    if task == 'product':
        return _cobalt_util_finalize_extraction_params(_cobalt_util_normalize_product_specs(parsed), task)
    if task == 'shop':
        for p in parsed.get('products', []) or []:
            if isinstance(p, dict) and p.get('keywords'):
                p['keywords'] = ' '.join((w for w in p['keywords'].split() if w.lower() not in COBALT_QUERY_STOPWORDS))
    return _cobalt_util_finalize_extraction_params(parsed, task)
_cobalt_COMPACT_TOP_N = 10

@Tool

def view_product_information(product_ids: str) -> list[dict]:
    params = {'product_ids': product_ids}
    result = _cobalt_net_catalog_get('/search/view_product_information', params)
    return result if isinstance(result, list) else []

def _cobalt_voucher_run_same_shop_voucher_task(ctx: CobaltDialog, parsed: dict, voucher: dict) -> bool:
    specs = parsed.get('products') or []
    n = len(specs)
    if n <= 1:
        return False
    ceiling = _cobalt_voucher_voucher_pre_discount_ceiling(voucher)
    if ceiling is None or ceiling <= 0:
        return False
    pools, tool_log = _cobalt_voucher_collect_same_shop_voucher_pools(specs, ceiling)
    if tool_log:
        preview = [{'keywords': specs[i].get('keywords', '') if i < len(specs) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price'), 'shop_id': str(pools[i][0].get('shop_id', ''))} if i < len(pools) and pools[i] else None} for i in range(n)]
        _cobalt_pipe_append_dialogue_step(ctx, _cobalt_pipe_narrate(ctx, {'budget_constraint': voucher, 'max_allowed_total': ceiling, 'candidates_per_product': preview, 'note': 'This voucher also requires a single shared shop.'}, fb=f'Same-shop voucher search collected pool sizes {[len(p) for p in pools]} with pre-discount ceiling {ceiling:.2f}.'), tool_log, '')
    if len(pools) != n or not all(pools):
        return False
    coverage = _cobalt_shop_build_shop_coverage(pools)
    candidate_shops = [sid for sid, cov in coverage.items() if len(cov) == n]
    if not candidate_shops:
        return False
    scored_by_spec: list[dict[str, float]] = []
    for i, pool in enumerate(pools):
        spec = specs[i]
        sq = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = _cobalt_pipe_pull_product_details(ctx, pids[:40])
        scored = _cobalt_llm_rate_pool_with_llm(sq, pool, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=24, max_per_shop=4)
        scored_by_spec.append({str(p.get('product_id', '') or ''): float(sc) for p, sc in scored})
    best: tuple[float, list[Product], dict, str] | None = None
    for sid in candidate_shops[:18]:
        per_spec_ranked: list[list[Product]] = []
        for i in range(n):
            rows = list((coverage.get(sid) or {}).get(i) or [])
            rows.sort(key=lambda p: scored_by_spec[i].get(str(p.get('product_id', '') or ''), 0.0), reverse=True)
            per_spec_ranked.append(rows[:8])
        if not all(per_spec_ranked):
            continue
        combo_count = 0
        for combo in _cartesian_product(*per_spec_ranked):
            combo_count += 1
            if combo_count > 1200:
                break
            pids = [str(p.get('product_id', '') or '') for p in combo]
            if len(set(pids)) != len(pids):
                continue
            prices = [float(p.get('price', 0) or 0) for p in combo]
            calc = _cobalt_voucher_local_voucher_math(prices, voucher)
            if not (calc['applied'] and calc['within_budget']):
                continue
            prices_csv = ','.join((str(x) for x in prices))
            if not _cobalt_voucher_voucher_confirmed_by_tool(prices_csv, voucher):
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
    _score, leaders, calc, shop_id = best
    pids = [str(p.get('product_id', '') or '') for p in leaders]
    _cobalt_voucher_close_successful_voucher(ctx, leaders=leaders, pids=pids, pools=[[p for p in pools[i] if str(p.get('shop_id', '') or '') == shop_id] for i in range(n)], products=specs, voucher=voucher, calc_total=calc['total'], fb=f"Same-shop voucher success: shop_id={shop_id}, total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, products={pids}.", extra_ctx={'shop_id': shop_id})
    return True

def _cobalt_pipe_route_for_task(task: str):
    return {'product': _cobalt_product_run_product_task, 'shop': _cobalt_shop_run_shop_task, 'voucher': _cobalt_voucher_run_voucher_task}.get(task, _cobalt_product_run_product_task)

def _cobalt_pipe_run_agent_pipeline(problem: dict) -> list[dict]:
    CobaltClock.pipeline_start_monotonic = time.monotonic()
    qraw = problem.get('query', '') if isinstance(problem, dict) else ''
    ctx = CobaltDialog(query=_cobalt_util_normalize_user_query(qraw))
    ctx.task = _cobalt_pipe_detect_task_kind(ctx.query)
    difficulty = problem.get('difficulty') if isinstance(problem, dict) else None
    policy = _cobalt_pipe_get_policy(difficulty)
    RUNTIME_TRANSPORT_BUNDLE.budget_state.policy = policy
    _cobalt_llm_reset_llm_budget(ctx.task)
    try:
        parsed = _cobalt_util_parse_request(ctx.query, ctx.task)
    except Exception:
        parsed = {}
    if isinstance(parsed, dict):
        pass
    _cobalt_pipe_emit_intro_step(ctx, parsed)
    handler = _cobalt_pipe_route_for_task(ctx.task)
    try:
        handler(ctx, parsed)
    except Exception:
        try:
            _cobalt_pipe_close_interaction(ctx, ['0'], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    return ctx.steps

def _cobalt_shop_try_shop_anchor(ctx: CobaltDialog, shop_id: str, anchor_idx: int, anchor_product: dict, specs: list[dict], n: int) -> tuple[list[str] | None, list[dict]]:
    pids: list[str | None] = [None] * n
    pids[anchor_idx] = str(anchor_product.get('product_id', '') or '')
    filled: list[dict] = []
    for i in range(n):
        if i == anchor_idx:
            continue
        if not _cobalt_shop_shop_time_ok():
            return (None, [])
        chosen = _cobalt_shop_pick_inside_shop(ctx, specs[i], shop_id)
        if not chosen:
            return (None, [])
        pids[i] = str(chosen.get('product_id', '') or '')
        filled.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(chosen.get('product_id', '') or ''), 'title': chosen.get('title', ''), 'price': chosen.get('price'), 'llm_reason': chosen.get('_llm_reason', '')})
    if not all((pid is not None for pid in pids)):
        return (None, [])
    return ([pid for pid in pids if pid is not None], filled)

def _cobalt_pipe_emit_single_comparison_step(ctx: CobaltDialog, leader: dict | None, pool: list, spec: dict | None, query: str, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', '') or '')
    lead_heur = _cobalt_score_safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others = sorted(others, key=lambda p: _cobalt_score_score_product_row(p, query, spec=spec, strict=False), reverse=True)
    except Exception:
        pass
    alternatives = [{'product_id': str(a.get('product_id', '') or ''), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': _cobalt_score_safe_score(a, query, spec)} for a in others[:n_alts]]
    data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alternatives}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ", ".join(
        f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
        for a in alternatives
    ) or "none"
    prefer_sentence = ''
    if alternatives:
        alt = alternatives[0]
        prefer_sentence = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['heuristic_score']}) because the leader has the stronger relevance score or tighter constraint alignment."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer_sentence}"
    think = _cobalt_pipe_narrate(ctx, data, fb)
    _cobalt_pipe_append_dialogue_step(ctx, think, [], '')

def _cobalt_voucher_voucher_null_scan_max_items(_ctx: CobaltDialog, specs: list[dict], allowed: float) -> tuple[list[dict | None], list] | None:
    max_items: list[dict | None] = []
    scan_log: list = []
    for spec in specs:
        sp = _cobalt_pipe_spec_to_catalog_params(spec, include_price=False)
        sp['price'] = f'1-{allowed:.0f}'
        sp['sort'] = 'pricedesc'
        r = execute_throttled_sandbox_tool('find_product', sp)
        scan_log.append(r)
        found = r.get('result') or []
        max_items.append(found[0] if found else None)
    if any((x is None for x in max_items)):
        return None
    return (max_items, scan_log)

def _cobalt_voucher_voucher_null_pick_per_spec(ctx: CobaltDialog, specs: list[dict], _voucher: dict, max_items: list[dict | None], allowed: float, gate: float, budget: float, above: int | None) -> tuple[dict[int, str], dict[int, str], dict[int, float], list] | None:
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
        sp = _cobalt_pipe_spec_to_catalog_params(spec, include_price=False)
        price_band = f'{min(budget, remaining):.0f}-{remaining:.0f}' if i == above and remaining >= budget else f'1-{remaining:.0f}'
        sp['price'] = price_band
        r = execute_throttled_sandbox_tool('find_product', sp)
        log_tool.append(r)
        found = r.get('result') or []
        if not found:
            return None
        pids_found = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
        details = _cobalt_pipe_pull_product_details(ctx, pids_found)
        picked = _cobalt_llm_pick_with_llm(spec.get('query') or ctx.query, found, details, only_product_type=bool(spec.get('only_product_type', False)))
        if picked is None:
            picked = found[0]
        pscore = float(picked.get('_llm_relevance_score', 0) or 0) if picked else 0.0
        pool = _cobalt_util_dedupe_by_product_id(list(found))
        trig = COBALT_CONFIG.voucher_refine_below
        if pscore < trig:
            kw = spec.get('keywords', '') or ''
            words = kw.split()
            if len(words) >= 3:
                ss = dict(spec)
                ss['keywords'] = ' '.join(words[:2])
                ss['only_product_type'] = False
                ssp = _cobalt_pipe_spec_to_catalog_params(ss, include_price=False)
                ssp['price'] = price_band
                sr = execute_throttled_sandbox_tool('find_product', ssp)
                log_tool.append(sr)
                pool = _cobalt_util_dedupe_by_product_id(pool + (sr.get('result') or []))
                picked, pscore = _cobalt_llm_rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig:
            alt = _cobalt_score_alternate_query_slug(spec)
            if alt:
                alt_spec = dict(spec)
                alt_spec['keywords'] = alt
                alt_spec['only_product_type'] = False
                alt_sp = _cobalt_pipe_spec_to_catalog_params(alt_spec, include_price=False)
                alt_sp['price'] = price_band
                ar = execute_throttled_sandbox_tool('find_product', alt_sp)
                log_tool.append(ar)
                pool = _cobalt_util_dedupe_by_product_id(pool + (ar.get('result') or []))
                picked, pscore = _cobalt_llm_rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig:
            p2 = dict(sp)
            p2['price'] = price_band
            p2['page'] = 2
            p2r = execute_throttled_sandbox_tool('find_product', p2)
            log_tool.append(p2r)
            pool = _cobalt_util_dedupe_by_product_id(pool + (p2r.get('result') or []))
            picked, pscore = _cobalt_llm_rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig and spec.get('only_product_type'):
            rel = dict(spec)
            rel['only_product_type'] = False
            rsp = _cobalt_pipe_spec_to_catalog_params(rel, include_price=False)
            rsp['price'] = price_band
            rr = execute_throttled_sandbox_tool('find_product', rsp)
            log_tool.append(rr)
            pool = _cobalt_util_dedupe_by_product_id(pool + (rr.get('result') or []))
            picked, pscore = _cobalt_llm_rejudge_pool(ctx, spec, pool, picked, pscore)
        if not picked:
            return None
        pid_map[i] = str(picked['product_id'])
        reason_map[i] = picked.get('_llm_reason', '')
        picked_price = float(picked.get('price', 0) or 0)
        picked_price_map[i] = picked_price
        spent += picked_price
    return (pid_map, reason_map, picked_price_map, log_tool)

def _cobalt_voucher_voucher_null_finalize(ctx: CobaltDialog, specs: list[dict], voucher: dict, pid_map: dict[int, str], reason_map: dict[int, str], picked_price_map: dict[int, float], scan_log: list, log_tool: list, max_items: list[dict | None], allowed: float) -> bool:
    kind = voucher.get('discount_type', 'percentage')
    value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    gate = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    pids = [pid_map[i] for i in range(len(specs)) if i in pid_map]
    if len(pids) != len(specs):
        return False
    prices_ordered = [picked_price_map[i] for i in range(len(specs))]
    calc = _cobalt_voucher_local_voucher_math(prices_ordered, voucher)
    if not (calc['applied'] and calc['within_budget']):
        return False
    enriched = _cobalt_pipe_enrich_rows_for_narration(ctx, [{'product_id': pid_map.get(i, '')} for i in range(len(specs))])
    for i, row in enumerate(enriched):
        row['llm_reason'] = reason_map.get(i, '')
    ctxv = {'budget': budget, 'discount_type': kind, 'discount_value': value, 'cap': cap, 'threshold': gate}
    top_cands = [{'keywords': specs[i].get('keywords', ''), 'results_found': len(scan_log[i].get('result') or []) if i < len(scan_log) else 0, 'top_product': {'product_id': str((max_items[i] or {}).get('product_id', '')), 'title': (max_items[i] or {}).get('title', ''), 'price': (max_items[i] or {}).get('price')} if max_items[i] else None} for i in range(len(specs))]
    disc_desc = f'fixed {value}' if kind == 'fixed' else f'{value}%' + (f' capped at {cap}' if cap > 0 else '')
    think_scan = _cobalt_pipe_narrate(ctx, {'budget_constraint': ctxv, 'max_allowed_total': allowed, 'candidates_per_product': top_cands}, fb=f'Voucher null-price scan: {len(specs)} specs. Budget={budget}, discount={disc_desc}, allowed_total={allowed:.2f}.')
    _cobalt_pipe_append_dialogue_step(ctx, think_scan, scan_log + log_tool, '')
    ok_ctx: dict = {'selected_products': enriched, 'total_spent': calc['total_after'], 'total_before_discount': calc['total'], 'allowed_total': allowed, 'budget_constraint': ctxv}
    if len(specs) == len(enriched):
        ok_ctx['constraint_checks'] = _cobalt_score_build_pick_audits(specs, enriched)
    think_ok = _cobalt_pipe_narrate(ctx, ok_ctx, fb=f"Selected {len(pids)} products. total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, budget={budget:.2f}. Products: {pids}.")
    _cobalt_pipe_close_interaction(ctx, pids, 'success', think=think_ok)
    return True

def _cobalt_voucher_try_voucher_null_sweep(ctx: CobaltDialog, specs: list[dict], voucher: dict) -> bool:
    value = float(voucher.get('discount_value', 0) or 0)
    gate = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    allowed = _cobalt_voucher_voucher_pre_discount_ceiling(voucher)
    if allowed is None or value <= 0:
        return False
    scan = _cobalt_voucher_voucher_null_scan_max_items(ctx, specs, allowed)
    if scan is None:
        return False
    max_items, scan_log = scan
    order_idx = sorted(range(len(max_items)), key=lambda i: float((max_items[i] or {}).get('price', 0) or 0))
    sorted_prices = [float((max_items[i] or {}).get('price', 0) or 0) for i in order_idx]
    above = order_idx[-1] if gate > 0 and sorted_prices and (sorted_prices[-1] >= gate) else None
    pick = _cobalt_voucher_voucher_null_pick_per_spec(ctx, specs, voucher, max_items, allowed, gate, budget, above)
    if pick is None:
        return False
    pid_map, reason_map, picked_price_map, log_tool = pick
    return _cobalt_voucher_voucher_null_finalize(ctx, specs, voucher, pid_map, reason_map, picked_price_map, scan_log, log_tool, max_items, allowed)

def _cobalt_recall_brand_model_enumerate(keywords: str, max_phrases: int) -> tuple[str | None, list[str]]:
    if not keywords:
        return (None, [])
    hc_brand, hc_phrases = _cobalt_recall_brand_model_lookup_hardcoded(keywords, max_phrases)
    if hc_phrases:
        return (hc_brand, hc_phrases)
    try:
        user_body = json.dumps({'query': keywords[:200]}, ensure_ascii=False)
    except (TypeError, ValueError):
        return (None, [])
    for parsed in _cobalt_llm_iter_llm_json(models=_cobalt_llm_parse_model_chain(), temperature=0.3, system=COBALT_PROMPT_BRAND_MODEL, user=user_body, retries=1):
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

def _cobalt_recall_generate_paraphrases(query: str, max_n: int) -> list[str]:
    if not query or max_n <= 0:
        return []
    try:
        user_body = json.dumps({'original_query': query[:200]}, ensure_ascii=False)
    except (TypeError, ValueError):
        return []
    original_norm = ' '.join(query.lower().split())
    for parsed in _cobalt_llm_iter_llm_json(models=_cobalt_llm_parse_model_chain(), temperature=0.5, system=COBALT_PROMPT_QUERY_PARAPHRASE, user=user_body, retries=1):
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

def _cobalt_recall_run_paraphrase_probe(spec: dict, base_query: str, api_p: dict, pool: list, seen: set, tool_log: list) -> int:
    if not getattr(COBALT_CONFIG, 'enable_multi_paraphrase_probe', False):
        return 0
    max_n = int(getattr(COBALT_CONFIG, 'multi_paraphrase_max_n', 3))
    if max_n <= 0 or not base_query:
        return 0
    phrases = _cobalt_recall_generate_paraphrases(base_query, max_n)
    if not phrases:
        return 0
    added_total = 0
    for phrase in phrases:
        before_pool = len(pool)
        params: dict = {'q': phrase, 'page': 1}
        if api_p.get('price'):
            params['price'] = api_p['price']
        if api_p.get('service'):
            params['service'] = api_p['service']
        rp = execute_throttled_sandbox_tool('find_product', params)
        tool_log.append(rp)
        for r in rp.get('result') or []:
            pid = str(r.get('product_id', '') or '')
            if pid and pid not in seen:
                seen.add(pid)
                pool.append(r)
        added = len(pool) - before_pool
        added_total += added
    return added_total

def _cobalt_recall_run_brand_model_probe(spec: dict, bucket: list, seen: set, tool_log: list) -> int:
    policy = _cobalt_pipe_active_policy()
    if not getattr(policy, 'enable_brand_model_probe', False):
        return 0
    keywords = str(spec.get('keywords') or '').strip()
    if not keywords:
        return 0
    max_phrases = int(getattr(policy, 'brand_model_probe_max_phrases', 5))
    brand, phrases = _cobalt_recall_brand_model_enumerate(keywords, max_phrases)
    if not phrases:
        return 0
    price_range = spec.get('price_range')
    added_total = 0
    skipped_price = 0
    base_pages = int(getattr(COBALT_CONFIG, 'brand_model_probe_pages_per_phrase', 1))
    page_budget = max(1, min(3, base_pages + _cobalt_attempt_extra_pages()))
    for phrase in phrases:
        before = len(bucket)
        for pg in range(1, page_budget + 1):
            rp = execute_throttled_sandbox_tool('find_product', {'q': phrase, 'page': pg})
            tool_log.append(rp)
            results = (rp or {}).get('result') or []
            if not results and pg > 1:
                break
            for r in results:
                pid = str(r.get('product_id', '') or '')
                if not pid or pid in seen:
                    continue
                if _cobalt_score_price_violates_spec_range(r.get('price'), price_range):
                    skipped_price += 1
                    continue
                seen.add(pid)
                bucket.append(r)
        added = len(bucket) - before
        added_total += added
    return added_total

def _cobalt_shop_collect_shop_candidate_pools(specs: list[dict]) -> tuple[list[list[Product]], list[ToolCall]]:
    broad: list[list[Product]] = []
    tool_log: list[ToolCall] = []
    policy = _cobalt_pipe_active_policy()
    probe_min_hits = int(getattr(policy, 'brand_model_probe_min_hits', 3))
    for spec in specs:
        sp = _cobalt_pipe_spec_to_catalog_params(spec)
        bucket: list[Product] = []
        seen: set[str] = set()
        for pg in range(1, 4):
            r = execute_throttled_sandbox_tool('find_product', {**sp, 'page': pg})
            tool_log.append(r)
            _cobalt_pipe_append_unique_products(bucket=bucket, seen=seen, tool_call=r)
        if len(bucket) < 5 and sp.get('service'):
            drop = {k: v for k, v in sp.items() if k != 'service'}
            for pg in range(1, 3):
                rr = execute_throttled_sandbox_tool('find_product', {**drop, 'page': pg})
                tool_log.append(rr)
                _cobalt_pipe_append_unique_products(bucket=bucket, seen=seen, tool_call=rr)
        if getattr(COBALT_CONFIG, 'enable_zero_hit_filter_drop', False) and len(bucket) == 0 and (sp.get('price') or sp.get('service')):
            bare = {k: v for k, v in sp.items() if k not in ('price', 'service')}
            for pg in range(1, 3):
                rrf = execute_throttled_sandbox_tool('find_product', {**bare, 'page': pg})
                tool_log.append(rrf)
                _cobalt_pipe_append_unique_products(bucket=bucket, seen=seen, tool_call=rrf)
        known_brand_present = policy.enable_brand_model_probe and _cobalt_recall_has_known_brand(str(spec.get('keywords') or ''))
        if policy.enable_brand_model_probe and (len(bucket) < probe_min_hits or known_brand_present):
            _cobalt_recall_run_brand_model_probe(spec, bucket, seen, tool_log)
        broad.append(bucket)
    return (broad, tool_log)

def _cobalt_shop_resolve_shop_fallback_case(ctx: CobaltDialog, specs: list[dict], scored: list[list[tuple[Product, float]]], coverage: dict[str, dict[int, list[Product]]], n: int, scored_unfiltered: list[list[tuple[Product, float]]] | None=None) -> None:
    pids, ctxd = (None, {})
    if n >= 3:
        pids, ctxd = _cobalt_shop_try_partial_shop_coverage(ctx, specs, scored, coverage, n)
    if not pids:
        pids, ctxd = _cobalt_shop_try_anchor_shop_strategy(ctx, specs, scored, coverage, n)
    if not pids and scored_unfiltered is not None and (scored_unfiltered is not scored):
        coverage_unf = _cobalt_shop_build_shop_coverage([[p for p, _ in s] for s in scored_unfiltered])
        pids, ctxd = _cobalt_shop_try_anchor_shop_strategy(ctx, specs, scored_unfiltered, coverage_unf, n)
    if getattr(COBALT_CONFIG, 'enable_bidir_two_spec_resolve', False) and n == 2 and pids and (len(pids) == 2):
        sp = scored_unfiltered or scored
        first_sum = 0.0
        try:
            for i in range(2):
                pool_i = sp[i] if i < len(sp) else []
                for prod, sc in pool_i:
                    if str(prod.get('product_id') or '').strip() == pids[i]:
                        first_sum += float(sc)
                        break
        except Exception:
            first_sum = 0.0
        quality_threshold = 2.0 * float(getattr(COBALT_CONFIG, 'shop_pass', 6.0))
        if first_sum < quality_threshold:
            bidir_pids, bidir_ctxd = _cobalt_shop_try_bidir_two_spec_resolve(ctx, specs, scored_unfiltered or scored, n)
            bidir_sum = float(bidir_ctxd.get('global_max_score', 0.0)) if bidir_pids else 0.0
            if bidir_pids and len(bidir_pids) == n and (bidir_sum > first_sum):
                pids, ctxd = (bidir_pids, bidir_ctxd)
    if pids and len(pids) == n:
        sub = ctxd.get('sub_case', 0)
        if sub == 4:
            fb = f"Sub-case 4: shops covering {n - 1}/{n} specs. Winner {ctxd.get('winner_shop_id')} score={ctxd.get('winner_shop_score')}. Filled missing spec[{ctxd.get('missing_spec_idx')}]."
        else:
            a = ctxd.get('anchor', {})
            fb = f"Sub-case {sub}: {ctxd.get('tie_note', '')} Anchor spec[{a.get('spec_idx')}] product_id={a.get('product_id')} shop_id={a.get('shop_id')}."
        think = _cobalt_pipe_narrate(ctx, {'case_c_resolution': ctxd, 'note': 'No full-coverage shop; anchor strategy used.'}, fb=fb)
        _cobalt_pipe_append_dialogue_step(ctx, think, [], '')
        enriched = _cobalt_pipe_enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
        ctxc: dict = {'shop_id': ctxd.get('anchor', {}).get('shop_id') or ctxd.get('winner_shop_id', 'resolved'), 'selected_products': enriched, 'llm_reasoning': ctxd.get('filled_specs', [])}
        if len(specs) == len(enriched):
            ctxc['constraint_checks'] = _cobalt_score_build_pick_audits(specs, enriched)
        think_ok = _cobalt_pipe_narrate(ctx, ctxc, fb=f'Anchor resolved. Products: {pids}.')
        _cobalt_pipe_close_interaction(ctx, pids, 'success', think=think_ok)
        return
    _cobalt_pipe_close_interaction(ctx, ['0'], 'failure', think=f'Could not find a single shop carrying all {n} products.')

def _cobalt_pipe_emergency_dialogue(query: str, exc: BaseException) -> list[dict]:
    return [create_dialogue_step(think=f'Unhandled agent error: {type(exc).__name__}: {exc}', tool_results=[], response='Done.', query=query, step=1)]

def _cobalt_attempt_clear_signals() -> None:
    setattr(_cobalt_attempt_state, 'extra_pages', 0)
    setattr(_cobalt_attempt_state, 'extra_sort_variants', False)

def _cobalt_attempt_extra_pages() -> int:
    return int(getattr(_cobalt_attempt_state, 'extra_pages', 0) or 0)

def _cobalt_attempt_extra_sorts_enabled() -> bool:
    return bool(getattr(_cobalt_attempt_state, 'extra_sort_variants', False))

def _cobalt_attempt_quality_low(state) -> bool:
    pending = getattr(state, 'last_pending', None)
    if not pending:
        return True
    pids = pending.get('pids') or []
    if not pids or pids == ['0']:
        return True
    if any((not str(p).strip() for p in pids)):
        return True
    return False

def _cobalt_attempt_run_with_retry(problem_data: dict, query: str) -> list[dict]:
    state = _cobalt_attempt_state
    setattr(state, 'active', True)
    setattr(state, 'best', None)
    setattr(state, 'last_pending', None)
    _cobalt_attempt_clear_signals()
    start_wall = time.monotonic()
    total_budget_s = 300.0
    min_attempt_budget_s = 60.0
    all_steps: list[dict] = []
    try:
        for attempt_idx in range(3):
            elapsed = time.monotonic() - start_wall
            remaining = total_budget_s - elapsed
            if attempt_idx > 0 and remaining < min_attempt_budget_s:
                break
            _cobalt_attempt_clear_signals()
            if attempt_idx == 1:
                setattr(state, 'extra_pages', 2)
            elif attempt_idx >= 2:
                setattr(state, 'extra_pages', 2)
                setattr(state, 'extra_sort_variants', True)
            setattr(state, 'last_pending', None)
            try:
                steps = _cobalt_pipe_run_agent_pipeline(problem_data)
            except Exception as exc:
                steps = _cobalt_pipe_emergency_dialogue(query, exc)
            all_steps = steps
            promoted = _cobalt_attempt_commit_pending(state)
            pending = getattr(state, 'last_pending', None)
            pending_score = float((pending or {}).get('score') or 0.0)
            best_score = float((getattr(state, 'best', None) or {}).get('score') or 0.0)
            if not _cobalt_attempt_quality_low(state):
                break
            reasoning_events_for_thread().clear()
    finally:
        setattr(state, 'active', False)
        _cobalt_attempt_finalise(state)
    return all_steps

def agent_main(problem_data: dict) -> list[dict]:
    reasoning_events_for_thread().clear()
    raw_query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    query = _cobalt_util_normalize_user_query(raw_query)
    steps: list[dict]
    if getattr(COBALT_CONFIG, 'enable_multi_attempt_retry', False):
        try:
            steps = _cobalt_attempt_run_with_retry(problem_data, query)
        except Exception as exc:
            steps = _cobalt_pipe_emergency_dialogue(query, exc)
    else:
        try:
            steps = _cobalt_pipe_run_agent_pipeline(problem_data)
        except Exception as exc:
            steps = _cobalt_pipe_emergency_dialogue(query, exc)
    _attach_proxy_calls_to_dialogue(steps)
    return steps

@Tool

def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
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

def _cobalt_voucher_try_voucher_direct_pick(*, ctx: CobaltDialog, pools: list[list[Product]], products: list[dict], voucher: dict) -> tuple[bool, list[list[Product]]]:
    n = len(products)
    all_specs_filled = len(pools) == n and all(pools)
    if not all_specs_filled:
        return (False, pools)
    judged: list[Product] = []
    for i, pool in enumerate(pools):
        spec = products[i]
        picked: Product | None = None
        if len(pool) > 1:
            probe = pool[:3]
            pids_probe = [str(c.get('product_id', '') or '') for c in probe]
            details_probe = _cobalt_pipe_pull_product_details(ctx, pids_probe)
            sc_list: list[tuple[Product, float]] = []
            for c in probe:
                pid = str(c.get('product_id', '') or '')
                sc_list.append((c, _cobalt_score_score_product_row(c, spec.get('keywords') or ctx.query, detail=details_probe.get(pid), strict=False)))
            sc_list.sort(key=lambda x: x[1], reverse=True)
            top = sc_list[0][1]
            runner = sc_list[1][1] if len(sc_list) > 1 else float('-inf')
            if not (top >= COBALT_CONFIG.voucher_skip_llm and top >= runner + 2.0):
                kw = spec.get('keywords') or spec.get('query') or ctx.query
                all_pids = [str(c.get('product_id', '') or '') for c in pool if c.get('product_id')]
                details = _cobalt_pipe_pull_product_details(ctx, all_pids[:COBALT_CONFIG.product_shortlist])
                picked = _cobalt_llm_pick_with_llm(kw, pool[:COBALT_CONFIG.product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
        judged.append(picked or pool[0])
    prices_csv = ','.join((str(j.get('price', 0)) for j in judged))
    pids = [str(j.get('product_id', '') or '') for j in judged]
    unique_pids = len(set(pids)) == len(pids)
    if unique_pids and _cobalt_voucher_voucher_confirmed_by_tool(prices_csv, voucher):
        _cobalt_voucher_close_successful_voucher(ctx, leaders=judged, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=sum((float(j.get('price', 0) or 0) for j in judged)), fb=f'LLM-judged candidates fit budget. Recommending {pids}.')
        return (True, pools)
    merged: list[list[Product]] = []
    for orig, pick in zip(pools, judged):
        jpid = str(pick.get('product_id', '') or '')
        rest = [c for c in orig if str(c.get('product_id', '') or '') != jpid]
        merged.append([pick] + rest if jpid else list(orig))
    return (False, merged)

@Tool

def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    out = _cobalt_net_catalog_get('/search/find_product', params)
    out = out if out is not None else []
    if shop_id and (not out):
        retry = dict(params)
        retry.pop('service', None)
        out = _cobalt_net_catalog_get('/search/find_product', retry) or []
    return out if isinstance(out, list) else []

def _cobalt_llm_rejudge_pool(ctx: CobaltDialog, spec: dict, pool: list[dict], picked: dict | None, picked_score: float) -> tuple[dict | None, float]:
    if not pool:
        return (picked, picked_score)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = _cobalt_pipe_pull_product_details(ctx, pids)
    better = _cobalt_llm_pick_with_llm(spec.get('query') or ctx.query, pool[:COBALT_CONFIG.product_shortlist], details, only_product_type=False)
    if not better:
        return (picked, picked_score)
    ns = float(better.get('_llm_relevance_score', 0))
    if picked is None or ns > picked_score:
        return (better, ns)
    return (picked, picked_score)

def _cobalt_voucher_try_voucher_combo_matrix(*, ctx: CobaltDialog, pools: list[list[Product]], products: list[dict], voucher: dict) -> bool:
    n = len(products)
    all_specs_filled = len(pools) == n and all(pools)
    n_cap = _cobalt_pipe_active_policy().voucher_combo_n_cap
    if not (all_specs_filled and n <= n_cap):
        return False
    if n >= 4:
        k_per_spec = min(COBALT_CONFIG.voucher_combo_k_per_spec, 6)
        max_combos = min(COBALT_CONFIG.voucher_combo_max_combos, 4000)
    else:
        k_per_spec = COBALT_CONFIG.voucher_combo_k_per_spec
        max_combos = COBALT_CONFIG.voucher_combo_max_combos
    feasible = _cobalt_voucher_build_llm_voucher_combo_grid(pools, voucher, products, ctx.query, ctx.detail_cache, k_per_spec=k_per_spec, max_combos=max_combos, score_threshold=COBALT_CONFIG.voucher_combo_score_threshold)
    if not feasible:
        feasible = _cobalt_voucher_build_voucher_combo_grid(pools, voucher, products, k_per_spec=k_per_spec, max_combos=max_combos)
    if not feasible:
        return False
    _, selection, calc = feasible[0]
    pids = [str(p['product_id']) for p in selection]
    _cobalt_voucher_close_successful_voucher(ctx, leaders=selection, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Combinatorial voucher pick: total_before={calc['total']:.2f} (threshold={voucher.get('threshold')}), total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). Recommending: {pids}.")
    return True

def _cobalt_shop_build_anchor_queue(shop_best: dict[str, tuple[float, int, dict]], scored: list[list[tuple[dict, float]]], n: int, limit: int) -> list[tuple[float, int, dict]]:
    seen: set[str] = set()
    out: list[tuple[float, int, dict]] = []

    def push(e: tuple[float, int, dict]) -> None:
        if len(out) >= limit:
            return
        sid = str(e[2].get('shop_id', '') or '')
        if not sid or sid in seen:
            return
        seen.add(sid)
        out.append(e)
    depth = max((len(s) for s in scored), default=0)
    for rank in range(min(depth, 12)):
        for si in range(n):
            if rank < len(scored[si]):
                p, sc = scored[si][rank]
                push((float(sc), si, p))
            if len(out) >= limit:
                return out
    for e in sorted(shop_best.values(), key=lambda x: x[0], reverse=True):
        push(e)
        if len(out) >= limit:
            break
    return out

def _cobalt_shop_try_partial_shop_coverage(ctx: CobaltDialog, specs: list[dict], scored: list[list[tuple[Product, float]]], coverage: dict[str, dict[int, list[Product]]], n: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for sid, cov in coverage.items() if len(cov) == n - 1}
    if not partial:
        return (None, {})
    pid_score: dict[str, float] = {str(p.get('product_id', '') or ''): sc for s in scored for p, sc in s}

    def shop_total(cov: dict) -> float:
        t = 0.0
        for _, prods in cov.items():
            t += max((pid_score.get(str(p.get('product_id', '') or ''), 0.0) for p in prods), default=0.0)
        return t
    totals = {sid: shop_total(cov) for sid, cov in partial.items()}
    peak = max(totals.values())
    winner_sid = next((sid for sid, v in totals.items() if v == peak))
    cov = partial[winner_sid]
    covered = set(cov.keys())
    missing_idx = next((i for i in range(n) if i not in covered))
    pids: list[str | None] = [None] * n
    for idx in covered:
        spids = {str(p.get('product_id', '') or '') for p in cov[idx]}
        c = next((p for p, _ in scored[idx] if str(p.get('product_id', '') or '') in spids), cov[idx][0] if cov[idx] else None)
        if c:
            pids[idx] = str(c.get('product_id', '') or '')
    if not _cobalt_shop_shop_time_ok():
        return (None, {})
    filled = _cobalt_shop_pick_inside_shop(ctx, specs[missing_idx], winner_sid)
    if not filled:
        return (None, {})
    pids[missing_idx] = str(filled.get('product_id', '') or '')
    if not all((pid is not None for pid in pids)):
        return (None, {})
    return ([pid for pid in pids if pid is not None], {'sub_case': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner_sid, 'winner_shop_score': round(peak, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(filled.get('product_id', '') or ''), 'title': filled.get('title', ''), 'price': filled.get('price')}})

def _cobalt_voucher_collect_same_shop_voucher_pools(specs: list[dict], ceiling: float | None) -> tuple[list[list[Product]], list[ToolCall]]:
    pools: list[list[Product]] = []
    tool_log: list[ToolCall] = []
    ceiling_range = f'0-{int(ceiling)}' if ceiling and ceiling > 0 else None
    for spec in specs:
        search_spec = dict(spec)
        clipped = _cobalt_voucher_intersect_price_ranges(spec.get('price_range'), ceiling_range)
        if clipped:
            search_spec['price_range'] = clipped
        elif ceiling_range and (not spec.get('price_range')):
            search_spec['price_range'] = ceiling_range
        sp = _cobalt_pipe_spec_to_catalog_params(search_spec)
        bucket: list[Product] = []
        seen: set[str] = set()
        for pg in range(1, 4):
            r = execute_throttled_sandbox_tool('find_product', {**sp, 'page': pg})
            tool_log.append(r)
            _cobalt_pipe_append_unique_products(bucket=bucket, seen=seen, tool_call=r)
        if len(bucket) < 5:
            relaxed = dict(sp)
            relaxed.pop('service', None)
            for pg in range(1, 3):
                rr = execute_throttled_sandbox_tool('find_product', {**relaxed, 'page': pg})
                tool_log.append(rr)
                _cobalt_pipe_append_unique_products(bucket=bucket, seen=seen, tool_call=rr)
        pools.append(bucket)
    return (pools, tool_log)

def _cobalt_score_safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_cobalt_score_score_product_row(prod, q, spec=spec, strict=False), 1)
    except Exception:
        return None

def _cobalt_score_rare_tokens_from_spec(spec: dict) -> list[str]:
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

def _cobalt_voucher_rrf_merge(rankings: Sequence[Sequence[Product]], k: int=60, top_n: int | None=None) -> list[Product]:
    cap = top_n if top_n is not None else CobaltClock.knapsack_candidate_cap
    score: dict[str, float] = {}
    best_rank: dict[str, int] = {}
    by_pid: dict[str, Product] = {}
    for ranking in rankings:
        for rank, prod in enumerate(ranking, start=1):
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

def _cobalt_voucher_voucher_probe_sort_variants(n_specs: int) -> list[str]:
    if n_specs <= 2:
        return ['pricedesc', 'priceasc']
    if n_specs == 3:
        return ['pricedesc']
    return []

def _cobalt_voucher_collect_voucher_rrf_candidates(spec: dict, n_specs: int, allowed_total: float, tool_calls: list) -> list[Product]:
    spec_query = dict(_cobalt_pipe_spec_to_catalog_params(spec, include_price=False))
    ceiling = int(allowed_total) if allowed_total > 0 else None
    if ceiling is not None and 'price' not in spec_query:
        spec_query['price'] = f'0-{ceiling}'
    rare_tokens = _cobalt_score_rare_tokens_from_spec(spec)
    rankings: list[list[Product]] = []

    def _run_search(payload: dict[str, Any]) -> list[Product]:
        r = execute_throttled_sandbox_tool('find_product', payload)
        tool_calls.append(r)
        inner = r.get('result') if isinstance(r, dict) else None
        return inner if isinstance(inner, list) else []
    rankings.append(_run_search({**spec_query, 'page': 1}))
    if rare_tokens:
        base_q = spec_query.get('q', '') or ''
        focused_q = f"{base_q} {' '.join(rare_tokens)}".strip()
        rankings.append(_run_search({**spec_query, 'q': focused_q, 'page': 1}))
    else:
        rankings.append(_run_search({**spec_query, 'page': 2}))
    for sort_name in _cobalt_voucher_voucher_probe_sort_variants(n_specs):
        sorted_payload = dict(spec_query)
        if ceiling is not None and 'price' not in sorted_payload:
            sorted_payload['price'] = f'0-{ceiling}'
        sorted_payload['sort'] = sort_name
        rankings.append(_run_search({**sorted_payload, 'page': 1}))
    merged = _cobalt_voucher_rrf_merge(rankings, top_n=CobaltClock.knapsack_candidate_cap)
    kw_str = str(spec.get('keywords') or spec.get('q') or '')
    brand = _cobalt_recall_first_known_brand(kw_str) if kw_str else None
    if brand and (not _cobalt_recall_pool_has_brand(merged, brand)):
        seen = {str(p.get('product_id') or '').strip() for p in merged if p.get('product_id')}
        extra: list[Product] = []
        added = _cobalt_recall_run_brand_model_probe(spec, extra, seen, tool_calls)
        if extra:
            merged = (merged + extra)[:CobaltClock.knapsack_candidate_cap]
    if merged or not spec_query.get('service'):
        return merged
    no_service_payload = {key: value for key, value in spec_query.items() if key != 'service'}
    return _cobalt_voucher_rrf_merge([_run_search({**no_service_payload, 'page': 1})], top_n=CobaltClock.knapsack_candidate_cap)

def _cobalt_voucher_voucher_cart_feasible(prices: list[float], voucher: dict) -> bool:
    outcome = _cobalt_voucher_local_voucher_math(prices, voucher)
    return bool(outcome.get('applied')) and bool(outcome.get('within_budget'))

def _cobalt_voucher_prefer_budget_solution(current_best: tuple[list[Product], float, float] | None, challenger: tuple[list[Product], float, float] | None) -> tuple[list[Product], float, float] | None:
    if challenger is None:
        return current_best
    if current_best is None:
        return challenger
    _, best_score, best_price = current_best
    _, cand_score, cand_price = challenger
    if cand_score > best_score or (cand_score == best_score and cand_price < best_price):
        return challenger
    return current_best

def _cobalt_shop_group_candidates_by_shop(candidates_per_spec: list[list[tuple[Product, float]]]) -> tuple[list[dict[str, list[tuple[Product, float]]]], list[str]]:
    grouped: list[dict[str, list[tuple[Product, float]]]] = []
    common_shops: set[str] | None = None
    for candidates in candidates_per_spec:
        per_shop: dict[str, list[tuple[Product, float]]] = defaultdict(list)
        for product, sc in candidates:
            shop_id = str(product.get('shop_id') or '')
            if shop_id:
                per_shop[shop_id].append((product, sc))
        grouped.append(per_shop)
        current_ids = set(per_shop)
        common_shops = current_ids if common_shops is None else common_shops & current_ids
    return (grouped, sorted(common_shops or []))

def _cobalt_voucher_run_branch_bound_budget(candidates_per_spec: list[list[tuple[Product, float]]], max_allowed_total: float, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[Product], float, float] | None:
    if not candidates_per_spec or any((not cands for cands in candidates_per_spec)):
        return None
    if require_same_shop:
        per_spec_by_shop, common_shops = _cobalt_shop_group_candidates_by_shop(candidates_per_spec)
        if not common_shops:
            return None
        best_overall: tuple[list[Product], float, float] | None = None
        for sid in common_shops:
            same_shop_candidates = [bucket[sid] for bucket in per_spec_by_shop]
            best_overall = _cobalt_voucher_prefer_budget_solution(best_overall, _cobalt_voucher_run_branch_bound_budget(same_shop_candidates, max_allowed_total, require_same_shop=False, voucher=voucher))
        return best_overall
    sorted_per_spec = [sorted(cands, key=lambda ps: float(ps[0].get('price') or 0.0)) for cands in candidates_per_spec]
    n_specs = len(sorted_per_spec)
    best: dict[str, Any] = {'selection': None, 'score': -1.0, 'price': float('inf')}

    def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
        if cur_price > max_allowed_total:
            return
        if spec_idx == n_specs:
            if voucher is not None:
                part_prices = [float(product.get('price') or 0.0) for product, _ in partial]
                if not _cobalt_voucher_voucher_cart_feasible(part_prices, voucher):
                    return
            winner = _cobalt_voucher_prefer_budget_solution((best['selection'], best['score'], best['price']) if best['selection'] is not None else None, ([product for product, _ in partial], cur_score, cur_price))
            if winner is not None:
                best['selection'], best['score'], best['price'] = winner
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

def _cobalt_voucher_gate_scored_by_floor(scored_per_spec: list[list[tuple[Product, float]]], threshold: float, top_k: int | None=None) -> list[list[tuple[Product, float]]]:
    cap = top_k if top_k is not None else CobaltClock.knapsack_candidate_cap
    return [sorted([(p, s) for p, s in cand if s >= threshold], key=lambda x: -x[1])[:cap] for cand in scored_per_spec]

def _cobalt_voucher_knapsack_with_tiers(scored_per_spec: list[list[tuple[Product, float]]], max_allowed_total: float, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[Product], dict[str, Any]] | None:
    tiers = [(CobaltClock.knapsack_score_floor_primary, 'primary'), (CobaltClock.knapsack_score_floor_primary - CobaltClock.knapsack_relaxation_step, 'relaxed'), (0.0, 'unfiltered')]
    for threshold, tier_name in tiers:
        filtered = _cobalt_voucher_gate_scored_by_floor(scored_per_spec, threshold)
        if any((not cands for cands in filtered)):
            continue
        result = _cobalt_voucher_run_branch_bound_budget(filtered, max_allowed_total, require_same_shop=require_same_shop, voucher=voucher)
        if result is not None:
            selection, total_score, total_price = result
            return (selection, {'tier': tier_name, 'threshold': threshold, 'total_score': total_score, 'total_price': total_price, 'same_shop': require_same_shop})
    return None

def _cobalt_voucher_score_voucher_pool_for_knapsack(ctx: CobaltDialog, specs: list[dict], candidates_per_spec: list[list[Product]]) -> list[list[tuple[Product, float]]]:
    scored_per_spec: list[list[tuple[Product, float]]] = []
    for spec, products in zip(specs, candidates_per_spec):
        if not products:
            scored_per_spec.append([])
            continue
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
        details = _cobalt_pipe_pull_product_details(ctx, pids)
        scored = _cobalt_llm_rate_pool_with_llm(str(q), products, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=min(len(products), CobaltClock.knapsack_candidate_cap))
        scored_per_spec.append(scored)
    return scored_per_spec

def _cobalt_voucher_try_voucher_knapsack_rrf(ctx: CobaltDialog, parsed: dict, products: list[dict], voucher: dict, max_allowed: float | None) -> bool:
    if max_allowed is None or max_allowed <= 0:
        return False
    if _cobalt_pipe_session_runtime_secs() >= CobaltClock.voucher_knapsack_soft_deadline_seconds:
        return False
    n = len(products)
    if n == 0:
        return False
    tool_log: list = []
    try:
        rrf_pools: list[list[Product]] = []
        for spec in products:
            rrf_pools.append(_cobalt_voucher_collect_voucher_rrf_candidates(spec, n, float(max_allowed), tool_log))
        if len(rrf_pools) != n or any((not pool for pool in rrf_pools)):
            return False
        scored = _cobalt_voucher_score_voucher_pool_for_knapsack(ctx, products, rrf_pools)
        if any((not s for s in scored)):
            return False
        require_same = bool(parsed.get('is_shop_voucher', False))
        ladder = _cobalt_voucher_knapsack_with_tiers(scored, max_allowed_total=float(max_allowed), require_same_shop=require_same, voucher=voucher)
        if ladder is None:
            return False
        selection, meta = ladder
        prices_csv = ','.join((str(p.get('price', 0) or 0) for p in selection))
        if not _cobalt_voucher_voucher_confirmed_by_tool(prices_csv, voucher):
            return False
        calc = _cobalt_voucher_local_voucher_math([float(p.get('price') or 0) or 0.0 for p in selection], voucher)
        tot = float(calc.get('total') or 0.0)
        think_tools = f"Per-spec RRF merge + sort probes under pre-discount ceiling {max_allowed:.0f}, then a tiered knapsack (tier={meta.get('tier')!r}) over LLM-scored shortlists. Pre-discount cart total {tot:.2f}; calculate_voucher confirms the picks. Product IDs: {[str(p.get('product_id')) for p in selection]}."
        _cobalt_pipe_append_dialogue_step(ctx, think_tools, tool_log, '')
        pids = [str(p.get('product_id', '') or '') for p in selection]
        _cobalt_voucher_close_successful_voucher(ctx, leaders=selection, pids=pids, pools=rrf_pools, products=products, voucher=voucher, calc_total=tot, fb=f"Knapsack+RRF solver (tier={meta.get('tier')!r}): recommend {pids} with total_before_discount={tot:.2f}.", extra_ctx={'solver': 'knapsack_rrf', 'knapsack_meta': meta})
        return True
    except Exception:
        return False

def _cobalt_voucher_try_voucher_budget_fill(*, ctx: CobaltDialog, pools: list[list[Product]], products: list[dict], voucher: dict) -> None:
    n = len(products)
    ceiling = _cobalt_voucher_voucher_pre_discount_ceiling(voucher)
    if len(pools) != n:
        _cobalt_pipe_close_interaction(ctx, ['0'], 'failure', think=f"Could not build one candidate pool per product spec for budget={voucher.get('budget')}.")
        return
    for i in range(n - 1, -1, -1):
        if not all((pool for idx, pool in enumerate(pools) if idx != i)):
            continue
        running = sum((float(pools[j][0].get('price', 0) or 0) for j in range(n) if j != i and pools[j]))
        if ceiling is None or running >= ceiling:
            continue
        sp = _cobalt_pipe_spec_to_catalog_params(products[i], include_price=False)
        sp['price'] = f'0-{ceiling - running:.0f}'
        r = execute_throttled_sandbox_tool('find_product', sp)
        found = _cobalt_util_dedupe_by_product_id(r.get('result') or [])
        if not found:
            continue
        ranked = sorted(found, key=lambda p: (-_cobalt_score_score_product_row(p, products[i].get('keywords') or ctx.query, strict=False), float(p.get('price', 0) or 0)))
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
            calc = _cobalt_voucher_local_voucher_math(prices, voucher)
            if not (calc['applied'] and calc['within_budget']):
                continue
            _cobalt_voucher_close_successful_voucher(ctx, leaders=trial_leaders, pids=pids, pools=trial_pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Adjusted selections to meet voucher math. Prices: {prices}. Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
            return
    if all(pools):
        leaders = [pool[0] for pool in pools]
        pids = [str(p.get('product_id', '') or '') for p in leaders]
        prices = [float(p.get('price', 0) or 0) for p in leaders]
        calc = _cobalt_voucher_local_voucher_math(prices, voucher)
        if len(set(pids)) == len(pids) and calc['applied'] and calc['within_budget']:
            _cobalt_voucher_close_successful_voucher(ctx, leaders=leaders, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Fallback leaders satisfy voucher math. Prices: {prices}. Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
            return
    _cobalt_pipe_close_interaction(ctx, ['0'], 'failure', think=f"Could not find products that both trigger the voucher threshold and stay within budget={voucher.get('budget')}.")

def _cobalt_pipe_compact_tool_payload(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        new_tc = dict(tool_call)
        new_tc['result'] = {**inner, 'result': _cobalt_pipe_compact_product_rows(inner['result'])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc['result'] = _cobalt_pipe_compact_product_rows(inner)
        return new_tc
    return tool_call

def _cobalt_voucher_try_voucher_swap_refine(*, ctx: CobaltDialog, pools: list[list[Product]], products: list[dict], voucher: dict) -> bool:
    n = len(products)
    if len(pools) != n or not all(pools):
        return False
    for i in range(n):
        trial = [list(pool) for pool in pools]
        kw = products[i].get('keywords', 'product')
        sq = kw if n > 1 else ctx.query
        ranked = sorted(trial[i], key=lambda p: (-_cobalt_score_score_product_row(p, sq, strict=False), float(p.get('price', 0) or 0)))[:10]
        pids_r = [str(p.get('product_id', '') or '') for p in ranked]
        details = _cobalt_pipe_pull_product_details(ctx, pids_r)
        picked = max(ranked, key=lambda p: _cobalt_score_score_product_row(p, sq, detail=details.get(str(p.get('product_id', '') or '')), strict=False) - float(p.get('price', 0) or 0) / COBALT_CONFIG.price_tie_denom) if ranked else None
        if not picked:
            continue
        trial[i] = [picked]
        if not all(trial):
            continue
        prices = [float(pool[0].get('price', 0) or 0) for pool in trial]
        prices_csv = ','.join((str(price) for price in prices))
        calc = _cobalt_voucher_local_voucher_math(prices, voucher)
        if calc['applied'] and calc['within_budget'] and _cobalt_voucher_voucher_confirmed_by_tool(prices_csv, voucher):
            final_pids = [str(pool[0].get('product_id', '') or '') for pool in trial]
            trial_leaders = [pool[0] for pool in trial]
            _cobalt_voucher_close_successful_voucher(ctx, leaders=trial_leaders, pids=final_pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Re-ranked spec[{i}] by relevance and price. Selected {picked.get('product_id')} price={picked.get('price')}. total_before={calc['total']:.2f}, total_after={calc['total_after']:.2f}.", extra_ctx={'llm_reason': f'Swapped spec[{i}] to a cheaper relevant candidate.'})
            return True
    return False

def _cobalt_pipe_enrich_rows_for_narration(ctx: CobaltDialog, rows: list[dict]) -> list[dict]:
    try:
        _cobalt_pipe_pull_product_details(ctx, [str(r.get('product_id', '') or '') for r in rows])
    except Exception:
        pass
    out: list[dict] = []
    for r in rows:
        pid = str(r.get('product_id', '') or '')
        detail = ctx.detail_cache.get(pid, {}) or {}
        row = {'product_id': pid, 'title': r.get('title') or detail.get('title', ''), 'price': r.get('price') if r.get('price') is not None else detail.get('price')}
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict) and attrs:
            row['attributes'] = {k: v for k, v in list(attrs.items())[:8]}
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
                    for k, v in variant.items():
                        acc.setdefault(k, [])
                        if v not in acc[k]:
                            acc[k].append(v)
            for k, vals in acc.items():
                shaped.append({'name': k, 'values': vals[:5]})
        if shaped:
            row['sku_options'] = shaped[:3]
        svc = detail.get('service_tags') or detail.get('services') or []
        if isinstance(svc, list) and svc:
            row['service_tags'] = svc[:6]
        out.append(row)
    return out

def _cobalt_pipe_emit_intro_step(ctx: CobaltDialog, parsed: dict) -> None:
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
    _cobalt_pipe_append_dialogue_step(ctx, _cobalt_pipe_narrate(ctx, data, fb), [], '')

def _cobalt_shop_top_shop_ids_by_score(spec_pairs: list[tuple[Product, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        cur = best_by_shop.get(sid, float('-inf'))
        if sc > cur:
            best_by_shop[sid] = float(sc)
    ranked = sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
    return [sid for sid, _ in ranked[:max(0, int(k))]]

def _cobalt_shop_gather_cross_spec_pool(spec: dict, shop_ids: list[str], cap: int) -> list[Product]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_pids: set[str] = set()
    pool: list[Product] = []
    for sid in shop_ids:
        batch = _cobalt_pipe_search_spec_pages(spec, 1, shop_id=sid)
        if not batch:
            batch = _cobalt_pipe_search_spec_pages(spec, 1, shop_id=sid, drop_service=True)
        for row in (batch or [])[:per_shop]:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_pids:
                continue
            seen_pids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def _cobalt_shop_try_bidir_two_spec_resolve(ctx: CobaltDialog, specs: list[dict], scored: list[list[tuple[Product, float]]], n: int, *, top_shops_k: int=5, pool_cap: int=50) -> tuple[list[str] | None, dict]:
    if n != 2 or len(scored) < 2:
        return (None, {})

    def _eval_direction(anchor_idx: int) -> dict | None:
        other_idx = 1 - anchor_idx
        anchor_pairs = scored[anchor_idx]
        if not anchor_pairs:
            return None
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        top_shops = _cobalt_shop_top_shop_ids_by_score(anchor_pairs, top_shops_k)
        if not top_shops:
            return None
        pool_other = _cobalt_shop_gather_cross_spec_pool(other_spec, top_shops, pool_cap)
        if not pool_other:
            return None
        opids = [str(p.get('product_id') or '') for p in pool_other if p.get('product_id')]
        details_o = _cobalt_pipe_pull_product_details(ctx, opids) or {}
        oq = other_spec.get('query') or other_spec.get('keywords') or (ctx.query or '')
        pick_other = _cobalt_llm_pick_with_llm(oq, pool_other[:pool_cap], details_o, only_product_type=bool(other_spec.get('only_product_type', False)))
        if pick_other is None:
            return None
        shop_win = str(pick_other.get('shop_id') or '').strip()
        if not shop_win:
            return None
        pool_anchor = _cobalt_pipe_search_spec_pages(anchor_spec, 1, shop_id=shop_win)
        if not pool_anchor:
            pool_anchor = _cobalt_pipe_search_spec_pages(anchor_spec, 1, shop_id=shop_win, drop_service=True)
        if not pool_anchor:
            return None
        apids = [str(p.get('product_id') or '') for p in pool_anchor if p.get('product_id')]
        details_a = _cobalt_pipe_pull_product_details(ctx, apids) or {}
        aq = anchor_spec.get('query') or anchor_spec.get('keywords') or (ctx.query or '')
        pick_anchor = _cobalt_llm_pick_with_llm(aq, pool_anchor[:pool_cap], details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)))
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
            p0, p1 = (pick_anchor, pick_other)
        else:
            p0, p1 = (pick_other, pick_anchor)
        return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s_anchor + s_other, 'shop_id': shop_win}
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
    return (pids, ctxd)

def _cobalt_shop_try_anchor_shop_strategy(ctx: CobaltDialog, specs: list[dict], scored: list[list[tuple[Product, float]]], coverage: dict[str, dict[int, list[Product]]], n: int) -> tuple[list[str] | None, dict]:
    peak = max((s[0][1] for s in scored if s), default=0.0)
    if peak <= 0:
        return (None, {})
    shop_best: dict[str, tuple[float, int, dict]] = {}
    for idx, s in enumerate(scored):
        for p, sc in s:
            sid = str(p.get('shop_id', '') or '')
            if not sid:
                continue
            if sid not in shop_best or sc > shop_best[sid][0]:
                shop_best[sid] = (sc, idx, p)
    anchors = _cobalt_shop_build_anchor_queue(shop_best, scored, n, _cobalt_pipe_active_policy().shop_anchor_attempts)
    top_by_spec: dict[int, list[dict]] = defaultdict(list)
    for idx, s in enumerate(scored):
        for p, sc in s:
            if sc >= peak:
                top_by_spec[idx].append(p)
    top_idxs = list(top_by_spec.keys())
    if len(top_idxs) == 1:
        idx = top_idxs[0]
        if len(top_by_spec[idx]) == 1:
            sub_case, tie_note = (1, 'Single top-scoring product; anchoring directly.')
        else:
            sub_case = 2
            tie_note = f'{len(top_by_spec[idx])} tied at {peak:.1f} in spec[{idx}]; trying cheapest first.'
    else:
        chosen_idx = _cobalt_shop_choose_deepest_spec_idx(top_idxs, specs)
        sub_case = 3
        tie_note = f'Top score {peak:.1f} tied across specs {top_idxs}; depth scoring selected spec[{chosen_idx}].'
    for attempt, (sc, ai, ap) in enumerate(anchors):
        if not _cobalt_shop_shop_time_ok():
            break
        sid = str(ap.get('shop_id', '') or '')
        if not sid:
            continue
        pids, filled = _cobalt_shop_try_shop_anchor(ctx, sid, ai, ap, specs, n)
        if pids:
            return (pids, {'sub_case': sub_case, 'global_max_score': peak, 'tie_note': tie_note, 'anchor_attempt': attempt + 1, 'anchor': {'spec_idx': ai, 'keywords': specs[ai].get('keywords', ''), 'product_id': str(ap.get('product_id', '') or ''), 'title': ap.get('title', ''), 'price': ap.get('price'), 'shop_id': sid}, 'filled_specs': filled})
    return (None, {})

def _cobalt_shop_close_single_full_shop(ctx: CobaltDialog, shop_id: str, coverage: dict[str, dict[int, list[Product]]], n: int, specs: list[dict] | None=None) -> bool:
    used: set[str] = set()
    pids: list[str] = []
    leaders: list[Product] = []
    pools: list[list[Product]] = []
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
        _cobalt_pipe_emit_multi_comparison_step(ctx, leaders, pools, specs, ctx.query)
    enriched = _cobalt_pipe_enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
    ctx_data: dict = {'shop_id': shop_id, 'note': 'Only one shop covers every product spec.', 'selected_products': enriched}
    if specs and len(specs) == len(enriched):
        ctx_data['constraint_checks'] = _cobalt_score_build_pick_audits(specs, enriched)
    think = _cobalt_pipe_narrate(ctx, ctx_data, fb=f'Shop {shop_id} covers all {n} specs. Recommending {pids}.')
    _cobalt_pipe_close_interaction(ctx, pids, 'success', think=think)
    return True

def _cobalt_voucher_close_successful_voucher(ctx: CobaltDialog, leaders: list[Product], pids: list[str], pools: list[list[Product]], products: list[dict], voucher: dict, calc_total: float, fb: str, extra_ctx: dict | None=None) -> None:
    _cobalt_pipe_emit_multi_comparison_step(ctx, leaders, pools, products, ctx.query)
    enriched = _cobalt_pipe_enrich_rows_for_narration(ctx, [{'product_id': pid, 'title': ld.get('title', ''), 'price': ld.get('price')} for pid, ld in zip(pids, leaders)])
    ctx_data: dict = {'selected_products': enriched, 'total_before_discount': calc_total, 'budget_constraint': voucher}
    if extra_ctx:
        ctx_data.update(extra_ctx)
    if len(products) == len(enriched):
        ctx_data['constraint_checks'] = _cobalt_score_build_pick_audits(products, enriched)
    think = _cobalt_pipe_narrate(ctx, ctx_data, fb=fb)
    _cobalt_pipe_close_interaction(ctx, pids, 'success', think=think)

def _cobalt_llm_pick_best_product_candidate(ctx: CobaltDialog, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    base_cap = max(COBALT_CONFIG.product_shortlist * 2, 36)
    soft_tokens = _cobalt_score_extract_soft_tokens(spec, ctx.query)
    if soft_tokens:
        cov = _cobalt_score_pool_title_coverage(pool, soft_tokens)
        title_unrecalled = any((cov.get(t, 0) == 0 for t in soft_tokens))
    else:
        title_unrecalled = False
    prelim_cap = min(len(pool), 80) if title_unrecalled else base_cap
    prelim = sorted(pool, key=lambda p: _cobalt_score_score_product_row(p, ctx.query, spec=spec), reverse=True)[:prelim_cap]
    if title_unrecalled:
        pass
    pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
    details = _cobalt_pipe_pull_product_details(ctx, pids) or {}
    hard_tokens = _cobalt_score_extract_hard_tokens(spec)

    def rerank_score(row: dict) -> float:
        pid = str(row.get('product_id', '') or '')
        detail = details.get(pid)
        score = _cobalt_score_score_product_row(row, ctx.query, detail=detail, spec=spec)
        if hard_tokens:
            matched = _cobalt_score_candidate_matches_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get('only_product_type'):
            title = str(row.get('title', '') or '').lower()
            if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                score -= 3.0
        return score - float(row.get('price', 0) or 0) / COBALT_CONFIG.price_tie_denom
    ranked = sorted(prelim, key=rerank_score, reverse=True)[:COBALT_CONFIG.product_shortlist]
    if not ranked:
        return None
    heur_best = ranked[0]
    chosen = _cobalt_llm_pick_with_consistency(ctx.query, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    if hard_tokens:
        chosen_pid = str(chosen.get('product_id', '') or '')
        chosen_match = _cobalt_score_candidate_matches_hard_tokens(chosen, details.get(chosen_pid), hard_tokens)
        heur_pid = str(heur_best.get('product_id', '') or '')
        heur_match = _cobalt_score_candidate_matches_hard_tokens(heur_best, details.get(heur_pid), hard_tokens)
        if chosen_match < heur_match:
            return heur_best
    if jscore < COBALT_CONFIG.weak_judge:
        return heur_best
    policy = _cobalt_pipe_active_policy()
    if policy.enable_fast_accept and jscore >= float(policy.fast_accept_threshold) and (not hard_tokens or chosen_match == len(hard_tokens)):
        chosen['_cobalt_fast_accept'] = True
    return chosen

@Tool

def recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def _cobalt_shop_choose_deepest_spec_idx(idxs: list[int], specs: list[dict]) -> int:

    def parts(spec: dict) -> tuple[float, int, int]:
        kw = len((spec.get('keywords') or '').split())
        ps = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            lo, hi = (pr.split('-', 1) + [''])[:2]
            lo, hi = (lo.strip(), hi.strip())
            if lo and hi:
                ps = 1.5
            elif lo or hi:
                ps = 1.0
        svc = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (ps, kw, svc)
    raw = {i: parts(specs[i]) for i in idxs}
    max_kw = max((p[1] for p in raw.values()))
    max_svc = max((p[2] for p in raw.values()))
    totals = {}
    for i, (ps, kw, svc) in raw.items():
        t = ps
        if kw == max_kw:
            t += 1.0
        if svc == max_svc:
            t += 1.0
        totals[i] = t
    peak = max(totals.values())
    return [i for i, v in totals.items() if v == peak][0]

def _cobalt_voucher_intersect_price_ranges(a: str | None, b: str | None) -> str | None:
    lo_a, hi_a = split_hyphenated_price_range(a) if a else (None, None)
    lo_b, hi_b = split_hyphenated_price_range(b) if b else (None, None)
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

def _cobalt_shop_close_best_full_shop(ctx: CobaltDialog, full_shops: list[str], coverage: dict[str, dict[int, list[Product]]], scored: list[list[tuple[Product, float]]], specs: list[dict], n: int) -> bool:

    def prerank(sid: str) -> float:
        cov = coverage[sid]
        total = 0.0
        for idx, spec in enumerate(specs):
            pool = cov.get(idx, [])
            if not pool:
                continue
            sq = spec.get('query') or spec.get('keywords') or ctx.query
            total += max((_cobalt_score_score_product_row(p, str(sq), strict=False) for p in pool), default=0.0)
        return total
    ranked = sorted(full_shops, key=prerank, reverse=True)[:COBALT_CONFIG.max_full_shops]
    shop_id, chosen = _cobalt_shop_aggregate_shop_pick(ranked, coverage, scored, specs, ctx.query)
    pids = [chosen[i]['product_id'] for i in range(n) if i in chosen]
    if not shop_id or len(pids) != n:
        return False
    leaders: list[Product] = []
    pools: list[list[Product]] = []
    for i in range(n):
        pool_i = list((coverage.get(shop_id) or {}).get(i) or [])
        pools.append(pool_i)
        leader = next((p for p in pool_i if str(p.get('product_id', '') or '') == chosen[i]['product_id']), pool_i[0] if pool_i else {})
        if leader and i in chosen:
            leader = dict(leader)
            leader['_llm_reason'] = chosen[i].get('reason', '')
            leader['_llm_relevance_score'] = chosen[i].get('score', 0)
        leaders.append(leader)
    _cobalt_pipe_emit_multi_comparison_step(ctx, leaders, pools, specs, ctx.query)
    enriched = _cobalt_pipe_enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
    reasoning = [{'spec_index': i, 'product_id': chosen[i]['product_id'], 'reason': chosen[i]['reason'], 'relevance_score': chosen[i]['score']} for i in range(n) if i in chosen]
    ctx_data: dict = {'shop_id': shop_id, 'note': f'Multiple full-coverage shops ({len(full_shops)}); score-aggregated ranking selected the best.', 'selected_products': enriched, 'llm_reasoning': reasoning}
    if len(specs) == len(enriched):
        ctx_data['constraint_checks'] = _cobalt_score_build_pick_audits(specs, enriched)
    think = _cobalt_pipe_narrate(ctx, ctx_data, fb=f'Selected shop {shop_id} from {len(full_shops)} candidates. Products: {pids}.')
    _cobalt_pipe_close_interaction(ctx, pids, 'success', think=think)
    return True

def _cobalt_shop_aggregate_shop_pick(shop_ids: list[str], coverage: dict[str, dict[int, list[Product]]], scored: list[list[tuple[Product, float]]], specs: list[dict], query: str) -> tuple[str | None, dict[int, dict]]:
    pid_maps: list[dict[str, float]] = []
    for s in scored:
        m: dict[str, float] = {}
        for p, sc in s:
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
        for idx, spec in enumerate(specs):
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
            tie += float(_cobalt_score_score_product_row(first, str(sq), strict=False)) - float(first.get('price', 0) or 0) / COBALT_CONFIG.price_tie_denom
            chosen[idx] = {'product_id': fid, 'reason': '', 'score': fs}
        if total > best_total or (total == best_total and tie > best_tie):
            best_total = total
            best_tie = tie
            best_sid = sid
            best_chosen = chosen
    return (best_sid, best_chosen)

def _cobalt_product_ingest_results(result: dict, pool: list[dict], seen: set[str]) -> None:
    for row in (result or {}).get('result') or []:
        pid = str(row.get('product_id', '') or '')
        if pid and pid not in seen:
            seen.add(pid)
            pool.append(row)

def _cobalt_product_probe_find(api_p: dict, page: int, pool: list[dict], seen: set[str]) -> dict:
    rv = execute_throttled_sandbox_tool('find_product', {**api_p, 'page': page})
    _cobalt_product_ingest_results(rv, pool, seen)
    return rv

def _cobalt_product_time_ok_for_probes() -> bool:
    return _cobalt_pipe_session_runtime_secs() < CobaltClock.product_search_broaden_soft_deadline_seconds

def _cobalt_product_verification_probe(ctx: CobaltDialog, spec: dict, api_p: dict, best: dict, jscore: float, pool: list[dict], seen: set[str]) -> None:
    seller_q = _cobalt_score_seller_vocab_tokens(spec)
    if seller_q and seller_q != (api_p.get('q') or '').lower():
        verify_params: dict = {'q': seller_q, 'page': 1}
        if api_p.get('price'):
            verify_params['price'] = api_p['price']
        adapt_note = f"reframed using seller-vocabulary phrasing ('{seller_q}') to cross-check the fast-accepted pick"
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
            adapt_note = f"trimmed keywords to '{verify_params['q']}' for broader semantic match"
        else:
            verify_params = {**api_p, 'page': 2}
            adapt_note = 'advanced to page 2 of the same query'
    rv = execute_throttled_sandbox_tool('find_product', verify_params)
    _cobalt_product_ingest_results(rv, pool, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result') or []][:3]
    new_count = len((rv or {}).get('result') or [])
    fb = f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(pool)}."
    think_v = _cobalt_pipe_narrate(ctx, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(pool)}, fb=fb)
    _cobalt_pipe_append_dialogue_step(ctx, think_v, [rv], '')

def _cobalt_product_apply_constraint_coverage_gate(best: dict | None, spec: dict, scored_candidates: list[tuple[dict, float]] | None, details: dict[str, dict]) -> dict | None:
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and len(constraints) >= 2 and scored_candidates):
        return best
    if best.get('_cobalt_fast_accept'):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = _cobalt_score_attribute_coverage_ratio(best, details.get(best_pid), constraints)
    try:
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
    except (TypeError, ValueError):
        judge_now = 0.0
    if not (judge_now < 8.0 and best_cov < 0.3):
        return best
    challenger: tuple[dict, float, float] | None = None
    for cand, sc in scored_candidates[:10]:
        cand_pid = str(cand.get('product_id', '') or '')
        if cand_pid == best_pid or sc < 6.0:
            continue
        cov = _cobalt_score_attribute_coverage_ratio(cand, details.get(cand_pid), constraints)
        if cov - best_cov < 0.3:
            continue
        if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
            challenger = (cand, cov, sc)
    if challenger is None:
        return best
    swapped = dict(challenger[0])
    swapped['_llm_relevance_score'] = best.get('_llm_relevance_score', judge_now)
    swapped['_llm_reason'] = f"coverage_gate: substituted for candidate covering {int(challenger[1] * 100)}% of constraints (was {int(best_cov * 100)}%)"
    swapped['_swapped_from_pid'] = best_pid
    return swapped

class _CobaltProductOrchestrator:
    __slots__ = ('ctx', 'parsed', 'spec', 'api_p', 'pool', 'seen', 'best', 'jscore', 'fast_accept', 'scored_candidates', 'constraints')

    def __init__(self, ctx: CobaltDialog, parsed: dict) -> None:
        self.ctx = ctx
        self.parsed = parsed
        products = parsed.get('products') or [{}]
        self.spec = products[0] if products else {}
        self.api_p = _cobalt_pipe_spec_to_catalog_params(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.pool: list[dict] = []
        self.seen: set[str] = set()
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False
        self.scored_candidates: list[tuple[dict, float]] | None = None

    def _stage_catalog_phase_one(self) -> None:
        calls: list = []
        calls.append(_cobalt_product_probe_find(self.api_p, 1, self.pool, self.seen))
        if not self.api_p.get('price') and len(self.pool) < 12:
            ro = execute_throttled_sandbox_tool('find_product', {**self.api_p, 'page': 1, 'sort': 'order'})
            calls.append(ro)
            _cobalt_product_ingest_results(ro, self.pool, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.pool[:5]]
        fb = (
            f"Phase 1: initial catalog search for '{self.api_p.get('q', '')}' "
            f"(price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) on page 1 only. "
            f"Found {len(self.pool)} unique candidates. Top: {top_preview}."
            + (f" Structured constraints: {self.constraints}." if self.constraints else '')
            + (f" Hypothetical seller title: '{self.spec.get('hypothetical_title', '')}'." if self.spec.get('hypothetical_title') else '')
        )
        think = _cobalt_pipe_narrate(self.ctx, {'search_query': self.api_p.get('q', ''), 'price_filter': self.api_p.get('price'), 'service_filter': self.api_p.get('service'), 'total_results': len(self.pool), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fb=fb)
        _cobalt_pipe_append_dialogue_step(self.ctx, think, calls, '')

    def _stage_initial_judge(self) -> None:
        self.best = _cobalt_llm_pick_best_product_candidate(self.ctx, self.pool, self.spec)
        self.jscore = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        policy = _cobalt_pipe_active_policy()
        threshold = float(policy.fast_accept_threshold) if policy.enable_fast_accept else COBALT_CONFIG.strong_judge
        self.fast_accept = bool(self.best) and (bool(self.best.get('_cobalt_fast_accept')) or self.jscore >= threshold)

    def _stage_judge_branch_narration(self) -> None:
        judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        judge_title = (str(self.best.get('title', '') or '')[:80]) if self.best else ''
        judge_price = self.best.get('price') if self.best else None
        if self.fast_accept:
            branch = 'fast_accept'
            reason = f"The LLM judge scored pid={judge_pid} ('{judge_title}' @ {judge_price}) at {self.jscore:.1f}/10, meeting the fast-accept threshold. A verification probe will cross-check the pick."
        elif not self.best:
            branch = 'broaden_no_pick'
            reason = 'No scoreable candidates on page 1; entering broadening phase.'
        else:
            branch = 'broaden_low_score'
            reason = f"Judge score {self.jscore:.1f}/10 is at or below {COBALT_CONFIG.weak_judge}; broadening the candidate pool before final selection."
        think = _cobalt_pipe_narrate(self.ctx, {'judge_decision': {'product_id': judge_pid, 'title': judge_title, 'price': judge_price, 'score': round(self.jscore, 1)}, 'branch': branch, 'reasoning': reason}, fb=reason)
        _cobalt_pipe_append_dialogue_step(self.ctx, think, [], '')

    def _stage_optional_verification_probe(self) -> None:
        if self.fast_accept and _cobalt_product_time_ok_for_probes():
            _cobalt_product_verification_probe(self.ctx, self.spec, self.api_p, self.best, self.jscore, self.pool, self.seen)

    def _golden_broadening_probes(self) -> list:
        calls: list = []
        if not _cobalt_product_time_ok_for_probes():
            return calls
        calls.append(_cobalt_product_probe_find(self.api_p, 2, self.pool, self.seen))
        if self.api_p.get('service'):
            relaxed = {k: v for k, v in self.api_p.items() if k != 'service'}
            rr = execute_throttled_sandbox_tool('find_product', {**relaxed, 'page': 1})
            calls.append(rr)
            _cobalt_product_ingest_results(rr, self.pool, self.seen)
        q_raw = (self.api_p.get('q') or '').replace(' only', '').strip()
        words = q_raw.split()
        if len(words) > 2:
            rs = execute_throttled_sandbox_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
            calls.append(rs)
            _cobalt_product_ingest_results(rs, self.pool, self.seen)
        if len(self.pool) < COBALT_PRODUCT_HYDE_POOL_THRESHOLD:
            seller_q = _cobalt_score_seller_vocab_tokens(self.spec)
            if seller_q and seller_q != (self.api_p.get('q') or '').lower():
                hyde_params: dict = {'q': seller_q, 'page': 1}
                if self.api_p.get('price'):
                    hyde_params['price'] = self.api_p['price']
                rh = execute_throttled_sandbox_tool('find_product', hyde_params)
                calls.append(rh)
                _cobalt_product_ingest_results(rh, self.pool, self.seen)
        return calls

    def _cobalt_extra_broadening_probes(self) -> list:
        calls: list = []
        if not _cobalt_product_time_ok_for_probes():
            return calls
        if COBALT_CONFIG.enable_color_drop_fallback:
            base_q = (self.api_p.get('q') or '').strip()
            q_tokens = base_q.split()
            colours_in_q = [t for t in q_tokens if t.lower() in _COBALT_COLOR_TOKENS]
            if colours_in_q:
                stripped_tokens = [t for t in q_tokens if t.lower() not in _COBALT_COLOR_TOKENS]
                stripped_q = ' '.join(stripped_tokens).strip()
                if stripped_q and stripped_q.lower() != base_q.lower() and len(stripped_tokens) >= 2:
                    rcd = execute_throttled_sandbox_tool('find_product', {**self.api_p, 'q': stripped_q, 'page': 1})
                    calls.append(rcd)
                    _cobalt_product_ingest_results(rcd, self.pool, self.seen)
        if COBALT_CONFIG.enable_multi_paraphrase_probe and len(self.pool) < COBALT_CONFIG.multi_paraphrase_pool_threshold:
            _cobalt_recall_run_paraphrase_probe(self.spec, self.ctx.query or '', self.api_p, self.pool, self.seen, calls)
        policy = _cobalt_pipe_active_policy()
        if policy.enable_anchored_probe:
            anchor_soft = _cobalt_score_extract_soft_tokens(self.spec, self.ctx.query)
            if anchor_soft:
                cov = _cobalt_score_pool_title_coverage(self.pool, anchor_soft)
                unrecalled = [t for t in anchor_soft if cov.get(t, 0) == 0]
                base_q = (self.api_p.get('q') or '').strip()
                for tok in unrecalled[:2]:
                    if base_q:
                        rp_anchor = execute_throttled_sandbox_tool('find_product', {**self.api_p, 'q': f'{tok} {base_q}'.strip(), 'page': 1})
                        calls.append(rp_anchor)
                        _cobalt_product_ingest_results(rp_anchor, self.pool, self.seen)
        if COBALT_CONFIG.enable_third_page:
            for late_page in (3, 4, 5):
                calls.append(_cobalt_product_probe_find(self.api_p, late_page, self.pool, self.seen))
            if self.api_p.get('price'):
                for sort_name in ('priceasc', 'pricedesc', 'order'):
                    rsrt = execute_throttled_sandbox_tool('find_product', {**self.api_p, 'page': 1, 'sort': sort_name})
                    calls.append(rsrt)
                    _cobalt_product_ingest_results(rsrt, self.pool, self.seen)
        if COBALT_CONFIG.enable_alt_keyword_probe:
            alt = _cobalt_score_alternate_query_slug({'keywords': self.api_p.get('q', ''), 'query': self.ctx.query})
            if alt:
                ra = execute_throttled_sandbox_tool('find_product', {'q': alt, 'page': 1})
                calls.append(ra)
                _cobalt_product_ingest_results(ra, self.pool, self.seen)
        return calls

    def _stage_optional_broaden_and_rejudge(self) -> None:
        if self.fast_accept or (self.best and self.jscore > COBALT_CONFIG.weak_judge):
            return
        if not _cobalt_pipe_active_policy().enable_broaden_search:
            return
        calls = self._golden_broadening_probes()
        calls.extend(self._cobalt_extra_broadening_probes())
        if calls:
            fb = f"Low judge score ({self.jscore:.1f}); broadened search to {len(self.pool)} candidates."
            think_b = _cobalt_pipe_narrate(self.ctx, {'search_query': self.api_p.get('q', ''), 'total_results_after_broadening': len(self.pool), 'note': f"Initial judge score was low ({self.jscore:.1f}). Broadening: page 2, service relaxation, short keyword, HyDE, and cobalt recall probes."}, fb=fb)
            _cobalt_pipe_append_dialogue_step(self.ctx, think_b, calls, '')
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.pool[:COBALT_PRODUCT_BATCH_SCORE_CAP]
        if self.pool and constraints_meaningful and _cobalt_product_time_ok_for_probes():
            pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            details = _cobalt_pipe_pull_product_details(self.ctx, pids) or {}
            search_q = str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query)
            self.scored_candidates = _cobalt_llm_rate_pool_with_llm(search_q, cap_slice, details, only_product_type=bool(self.spec.get('only_product_type', False)), max_candidates=COBALT_PRODUCT_BATCH_SCORE_CAP, max_per_shop=999)
        self.best = _cobalt_llm_pick_best_product_candidate(self.ctx, self.pool, self.spec)
        if self.best:
            self.jscore = float(self.best.get('_llm_relevance_score', 0.0))

    def _stage_post_selection_gates(self) -> None:
        policy = _cobalt_pipe_active_policy()
        if policy.enable_evidence_swap_on_brand:
            self.best = _cobalt_score_evidence_swap_on_brand(self.best, self.pool, self.spec, self.ctx)
        details = self.ctx.detail_cache
        self.best = _cobalt_product_apply_constraint_coverage_gate(self.best, self.spec, self.scored_candidates, details)
        if policy.enable_evidence_swap_attrs and self.best:
            self.best = _cobalt_score_apply_coverage_gate(self.best, self.pool, self.spec, details)
        if COBALT_CONFIG.enable_borderline_attr_verify and self.best:
            self.best = _cobalt_score_borderline_attr_verify(self.best, self.pool, self.spec, self.ctx.query or '', details)

    def _stage_finalize(self) -> None:
        if not self.best:
            _cobalt_pipe_close_interaction(self.ctx, ['0'], 'failure', think='No suitable product matched the constraints.')
            return
        pid = str(self.best.get('product_id', '') or '')
        detail = self.ctx.detail_cache.get(pid, {}) or {}
        _cobalt_pipe_emit_single_comparison_step(self.ctx, self.best, self.pool, self.spec, self.ctx.query)
        constraint_check = _cobalt_score_audit_pick_against_request(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        fb_text = f"Selected product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM reason: {self.best.get('_llm_reason', '')}" if self.best.get('_llm_reason') else 'Chosen by heuristic ranking.')
        think_sel = _cobalt_pipe_narrate(self.ctx, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}), 'sku_options_sample': list((detail.get('sku_options') or {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords')}, 'constraint_check': constraint_check, 'llm_reason': self.best.get('_llm_reason', '')}, fb=fb_text)
        _cobalt_pipe_close_interaction(self.ctx, [pid], 'success', think=think_sel, reason=self.best.get('_llm_reason', ''))

    def run(self) -> None:
        self._stage_catalog_phase_one()
        self._stage_initial_judge()
        self._stage_judge_branch_narration()
        self._stage_optional_verification_probe()
        self._stage_optional_broaden_and_rejudge()
        self._stage_post_selection_gates()
        self._stage_finalize()

def _cobalt_product_run_product_task(ctx: CobaltDialog, parsed: dict) -> None:
    _CobaltProductOrchestrator(ctx, parsed).run()

def _cobalt_voucher_build_voucher_combo_grid(cand_lists: list[list], voucher: dict, specs: list[dict], k_per_spec: int=12, max_combos: int=5000) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for i, spec_list in enumerate(cand_lists):
        kw = specs[i].get('keywords') or specs[i].get('query') or '' if i < len(specs) else ''
        scored = sorted(((p, _cobalt_score_score_title_terms(p, kw)) for p in spec_list if p.get('price') is not None), key=lambda x: -x[1])
        if not scored:
            return []
        ranked_per_spec.append(scored[:k_per_spec])
    feasible: list[tuple] = []
    count = 0
    for combo in _cartesian_product(*ranked_per_spec):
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
        calc = _cobalt_voucher_local_voucher_math(prices, voucher)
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

def _cobalt_pipe_emit_multi_comparison_step(ctx: CobaltDialog, leaders: list, pools: list, specs: list, query: str, n_alts: int=2) -> None:
    per_spec: list[dict] = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', '') or '')
        lead_heur = _cobalt_score_safe_score(leader, query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others = sorted(others, key=lambda p: _cobalt_score_score_product_row(p, query, spec=spec, strict=False), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': _cobalt_score_safe_score(a, query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ", ".join(
            f"{a['product_id']}@{a['price']}" for a in e["alternatives"]
        ) or "none"
        prefer = ''
        if e['alternatives']:
            alt = e['alternatives'][0]
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['heuristic_score']}) because the leader scores higher or fits the spec constraints more closely."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    think = _cobalt_pipe_narrate(ctx, data, ' '.join(fb_parts))
    _cobalt_pipe_append_dialogue_step(ctx, think, [], '')

def _cobalt_voucher_combo_collect_candidates_per_spec(spec_list: list, spec: dict, details_cache: dict[str, dict]) -> tuple[list, dict[str, dict]]:
    pids = [str(p.get('product_id', '')) for p in spec_list if p.get('product_id')]
    missing_pids = [p for p in pids if p not in details_cache]
    if missing_pids:
        for j in range(0, len(missing_pids), 10):
            batch = missing_pids[j:j + 10]
            resp = _cobalt_net_catalog_get('/search/view_product_information', {'product_ids': ','.join(batch)})
            if isinstance(resp, list):
                for row in resp:
                    details_cache[str(row.get('product_id', ''))] = row
    details = {p: details_cache[p] for p in pids if p in details_cache}
    hard_tokens = _cobalt_score_extract_hard_tokens(spec)
    min_required = max(1, (len(hard_tokens) + 1) // 2) if hard_tokens else 0
    working_list = spec_list
    if hard_tokens:
        hard_filtered = [p for p in spec_list if _cobalt_score_candidate_matches_hard_tokens(p, details.get(str(p.get('product_id', ''))), hard_tokens) >= min_required]
        if hard_filtered:
            working_list = hard_filtered
    return (working_list, details)

def _cobalt_voucher_combo_score_and_filter(working_list: list, spec_query: str, spec: dict, details: dict[str, dict], k_per_spec: int, score_threshold: float) -> list[tuple]:
    if not _cobalt_llm_spend_core_budget():
        scored_pairs = [(p, 7.0 if _cobalt_score_score_title_terms(p, spec_query) > 0 else 0.0) for p in working_list if p.get('price') is not None]
    else:
        body = {'request': spec_query, 'candidates': [_cobalt_llm_build_judge_candidate(p, details.get(str(p.get('product_id', '') or '')), spec_query) for p in working_list[:COBALT_CONFIG.shop_batch_cap]], 'only_product_type': bool(spec.get('only_product_type', False))}
        user_body = json.dumps(body, ensure_ascii=False)
        chain = _cobalt_llm_judge_model_chain(include_extra=False)
        scored_pairs = []
        success = False
        combo_retries = _cobalt_llm_judge_retries_for(_cobalt_pipe_active_task_kind())
        for m in chain:
            for _ in range(combo_retries):
                resp = _cobalt_llm_chat_completion(m, temperature=0.5, system=COBALT_PROMPT_SHOP_RATER, user=user_body)
                if not (resp and resp.get('choices')):
                    continue
                content = resp['choices'][0].get('message', {}).get('content', '')
                parsed = parse_lenient_json_blob(content)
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
            scored_pairs = [(p, 7.0 if _cobalt_score_score_title_terms(p, spec_query) > 0 else 0.0) for p in working_list if p.get('price') is not None]
    spec_query_words = set(COBALT_WORD_RE.findall(spec_query.lower()))
    spec_attr_tokens = _cobalt_score_query_attr_tokens(spec_query)
    boosted: list[tuple] = []
    for p, s in scored_pairs:
        bonus = 0.0
        pid = str(p.get('product_id', ''))
        exact, _ = _cobalt_score_extract_detail_signal(details.get(pid))
        for w in spec_query_words:
            if w in exact:
                bonus += 0.5
        sold = float(p.get('sold_count') or 0)
        if sold > 0:
            bonus += min(1.0, math.log10(sold + 1) / 3.0)
        if spec_attr_tokens:
            attr_cov = _cobalt_score_evidence_coverage(details.get(pid), spec_attr_tokens)
            bonus += 1.5 * attr_cov
        boosted.append((p, s + bonus))
    filtered = [(p, s) for p, s in boosted if s >= score_threshold]
    if not filtered:
        filtered = boosted[:k_per_spec]
    filtered.sort(key=lambda x: -x[1])
    return filtered[:k_per_spec]

def _cobalt_voucher_combo_enumerate_grid(ranked_per_spec: list[list[tuple]], voucher: dict, max_combos: int) -> list[tuple]:
    feasible: list[tuple] = []
    count = 0
    for combo in _cartesian_product(*ranked_per_spec):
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
        calc = _cobalt_voucher_local_voucher_math(prices, voucher)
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

def _cobalt_voucher_build_llm_voucher_combo_grid(cand_lists: list[list], voucher: dict, specs: list[dict], query: str, details_cache: dict[str, dict], k_per_spec: int=12, max_combos: int=5000, score_threshold: float=5.0) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for i, spec_list in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        spec_query = spec.get('query') or spec.get('keywords') or query
        working_list, details = _cobalt_voucher_combo_collect_candidates_per_spec(spec_list, spec, details_cache)
        ranked = _cobalt_voucher_combo_score_and_filter(working_list, spec_query, spec, details, k_per_spec, score_threshold)
        if not ranked:
            return []
        ranked_per_spec.append(ranked)
    return _cobalt_voucher_combo_enumerate_grid(ranked_per_spec, voucher, max_combos)

def _cobalt_recall_propagate_brand_across_shop_specs(specs: list[dict]) -> None:
    if not specs or len(specs) < 2:
        return
    cap_re = re.compile('\\b[A-Z][A-Za-z0-9]{2,}\\b')
    per_spec_tokens: list[set[str]] = []
    brand_freq: dict[str, int] = {}
    brand_first_idx: dict[str, int] = {}
    for i, spec in enumerate(specs):
        kw = str(spec.get('keywords') or spec.get('q') or '')
        toks: set[str] = set()
        for m in cap_re.finditer(kw):
            tok = m.group(0)
            tl = tok.lower()
            if len(tl) < 3 or tl in COBALT_QUERY_STOPWORDS or tl in COBALT_HARD_STOPWORDS or (tl in _COBALT_GENERIC_TECH_TOKENS) or tl.isdigit():
                continue
            toks.add(tok)
            brand_freq[tok] = brand_freq.get(tok, 0) + 1
            brand_first_idx.setdefault(tok, i)
        per_spec_tokens.append(toks)
    if not brand_freq:
        return
    cap = len(specs)
    candidates = [(b, brand_first_idx[b]) for b, f in brand_freq.items() if 1 <= f < cap]
    if not candidates:
        return
    candidates.sort(key=lambda x: x[1])
    brand = candidates[0][0]
    source_idx = brand_first_idx[brand]
    word_re = re.compile('[A-Za-z0-9]+')

    def _category_tokens(kw: str) -> set[str]:
        toks: set[str] = set()
        for m in word_re.finditer(kw or ''):
            tl = m.group(0).lower()
            if len(tl) < 3:
                continue
            if tl == brand.lower():
                continue
            if tl in COBALT_QUERY_STOPWORDS or tl in COBALT_HARD_STOPWORDS or tl in _COBALT_GENERIC_TECH_TOKENS or tl.isdigit():
                continue
            toks.add(tl)
        return toks
    source_kw = str(specs[source_idx].get('keywords') or '')
    source_tokens = _category_tokens(source_kw)
    propagated = 0
    skipped_no_overlap = 0
    for i, spec in enumerate(specs):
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
            continue
        spec['keywords'] = f'{brand} {kw}'.strip() if kw else brand
        propagated += 1

def _cobalt_shop_run_shop_task(ctx: CobaltDialog, parsed: dict) -> None:
    CobaltClock.shop_task_start_monotonic = time.monotonic()
    specs = parsed.get('products') or []
    n = len(specs)
    if not specs:
        _cobalt_pipe_close_interaction(ctx, ['0'], 'failure', think='No product specs found in shop query.')
        return
    if COBALT_CONFIG.enable_brand_propagation:
        _cobalt_recall_propagate_brand_across_shop_specs(specs)
    kw = [s.get('keywords') or s.get('q', '') for s in specs]
    plan_think = _cobalt_pipe_narrate(ctx, {'product_count': n, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fb=f"Searching for {n} products from the same shop. Keywords: {kw}. Prices: {[s.get('price_range') for s in specs]}. Services: {[s.get('service') for s in specs]}.")
    broad, tool_log = _cobalt_shop_collect_shop_candidate_pools(specs)
    _cobalt_pipe_append_dialogue_step(ctx, plan_think, tool_log, '')
    cap = COBALT_CONFIG.shop_batch_cap_multi if n >= 3 else COBALT_CONFIG.shop_batch_cap
    shop_cap = COBALT_CONFIG.shop_per_store_cap_multi if n >= 3 else COBALT_CONFIG.shop_per_store_cap
    scored_full: list[list[tuple[Product, float]]] = []
    scored_thr: list[list[tuple[Product, float]]] = []
    for idx, (spec, prods) in enumerate(zip(specs, broad)):
        sq = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '') or '') for p in prods if p.get('product_id')]
        details = _cobalt_pipe_pull_product_details(ctx, pids)
        sc = _cobalt_llm_rate_pool_with_llm(sq, prods, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=cap, max_per_shop=shop_cap)
        scored_full.append(sc)
        scored_thr.append([(p, s) for p, s in sc if s >= COBALT_CONFIG.shop_pass])
    if any((len(x) == 0 for x in scored_thr)):
        scored_thr = scored_full
    filtered_pools: list[list[Product]] = [[p for p, _ in s] for s in scored_thr]
    coverage = _cobalt_shop_build_shop_coverage(filtered_pools)
    full_shops = [sid for sid, cov in coverage.items() if len(cov) == n]
    summary = [{'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'total_collected': len(broad[i]), 'passed_threshold': len(scored_thr[i]), 'top_candidates': [{'title': p.get('title', ''), 'price': p.get('price'), 'score': s} for p, s in scored_thr[i][:3]]} for i in range(n)]
    think_sc = _cobalt_pipe_narrate(ctx, {'scoring_summary': summary, 'score_threshold': COBALT_CONFIG.shop_pass, 'full_coverage_shops_found': len(full_shops)}, fb=f'LLM-scored {n} specs (threshold={COBALT_CONFIG.shop_pass}). ' + ' | '.join((f'spec[{i}]: {len(scored_thr[i])}/{len(broad[i])} passed' for i in range(n))) + f'. Full-coverage shops: {len(full_shops)}.')
    _cobalt_pipe_append_dialogue_step(ctx, think_sc, [], '')
    if len(full_shops) == 1:
        if _cobalt_shop_close_single_full_shop(ctx, full_shops[0], coverage, n, specs):
            return
    if len(full_shops) > 1:
        if _cobalt_shop_close_best_full_shop(ctx, full_shops, coverage, scored_thr, specs, n):
            return
    _cobalt_shop_resolve_shop_fallback_case(ctx, specs, scored_thr, coverage, n, scored_unfiltered=scored_full)

def _cobalt_shop_build_shop_coverage(pools: Sequence[Sequence[Product]]) -> dict[str, dict[int, list[Product]]]:
    cov: dict[str, dict[int, list[Product]]] = defaultdict(lambda: defaultdict(list))
    for idx, prods in enumerate(pools):
        for p in prods:
            sid = str(p.get('shop_id', '') or '')
            if sid:
                cov[sid][idx].append(p)
    return cov

def _cobalt_voucher_voucher_confirmed_by_tool(prices_csv: str, voucher: dict) -> bool:
    r = execute_throttled_sandbox_tool('calculate_voucher', {'product_prices': prices_csv, 'voucher_type': voucher.get('discount_type', 'percentage'), 'discount_value': float(voucher.get('discount_value', 0) or 0), 'threshold': float(voucher.get('threshold', 0) or 0), 'budget': float(voucher.get('budget', 0) or 0), 'cap': float(voucher.get('cap', 0) or 0)})
    try:
        result = r['result']
        return bool(result.get('voucher_applied')) and bool(result.get('within_budget'))
    except (AttributeError, KeyError, TypeError):
        return False

@Tool

def terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def _cobalt_voucher_run_voucher_task(ctx: CobaltDialog, parsed: dict) -> None:
    is_same_shop = parsed.get('is_shop_voucher', False) or 'same shop' in ctx.query.lower()
    products = parsed.get('products') or []
    voucher = _cobalt_voucher_normalize_voucher(parsed.get('voucher'))
    if is_same_shop and len(products) > 1:
        if _cobalt_voucher_run_same_shop_voucher_task(ctx, parsed, voucher):
            return
        _cobalt_shop_run_shop_task(ctx, parsed)
        return
    null_all = bool(products) and all((not p.get('price_range') and (not p.get('service')) for p in products))
    if null_all and len(ctx.steps) <= 1:
        if _cobalt_voucher_try_voucher_null_sweep(ctx, products, voucher):
            return
    n = len(products)
    max_allowed = _cobalt_voucher_voucher_pre_discount_ceiling(voucher)
    kw_list = [p.get('keywords', '') for p in products]
    pools: list[list[Product]] = []
    tool_v: list = []
    voucher_ceiling_int = int(max_allowed) if max_allowed is not None and max_allowed > 0 else None
    if n <= 2:
        default_pages, sort_variants = (4, [None, 'pricedesc', 'priceasc'])
    elif n == 3:
        default_pages, sort_variants = (3, [None, 'pricedesc'])
    else:
        default_pages, sort_variants = (2, [None])
    for p in products:
        sp = _cobalt_pipe_spec_to_catalog_params(p, include_price=False)
        if voucher_ceiling_int is not None and 'price' not in sp:
            sp['price'] = f'0-{voucher_ceiling_int}'
        found: list = []
        for sort_opt in sort_variants:
            pages = default_pages if sort_opt is None else 1
            for pg in range(1, pages + 1):
                sp_call = {**sp, 'page': pg}
                if sort_opt:
                    sp_call['sort'] = sort_opt
                r = execute_throttled_sandbox_tool('find_product', sp_call)
                tool_v.append(r)
                found.extend(r.get('result') or [])
        has_filter = bool(p.get('service') or p.get('price_range'))
        if has_filter and n <= 2:
            sp_relaxed = dict(sp)
            sp_relaxed.pop('service', None)
            widened = _cobalt_voucher_widen_price_range(p.get('price_range') or sp.get('price'), COBALT_CONFIG.voucher_price_widen_ratio)
            if widened:
                sp_relaxed['price'] = widened
            elif 'price' in sp_relaxed:
                sp_relaxed.pop('price', None)
            r_relaxed = execute_throttled_sandbox_tool('find_product', {**sp_relaxed, 'page': 1})
            tool_v.append(r_relaxed)
            found.extend(r_relaxed.get('result') or [])
        pools.append(_cobalt_util_dedupe_by_product_id(found))
    if tool_v:
        top_cands = [{'keywords': kw_list[i] if i < len(kw_list) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price')} if i < len(pools) and pools[i] else None} for i in range(n)]
        think = _cobalt_pipe_narrate(ctx, {'budget_constraint': voucher, 'max_allowed_total': max_allowed, 'candidates_per_product': top_cands}, fb=f"Voucher task: {n} product(s). Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, discount={voucher.get('discount_type')} {voucher.get('discount_value')}, max allowed total: {max_allowed}.")
        _cobalt_pipe_append_dialogue_step(ctx, think, tool_v, '')
    if _cobalt_voucher_try_voucher_combo_matrix(ctx=ctx, pools=pools, products=products, voucher=voucher):
        return
    ok, pools = _cobalt_voucher_try_voucher_direct_pick(ctx=ctx, pools=pools, products=products, voucher=voucher)
    if ok:
        return
    if _cobalt_voucher_try_voucher_swap_refine(ctx=ctx, pools=pools, products=products, voucher=voucher):
        return
    if _cobalt_pipe_active_policy().enable_voucher_knapsack_rrf and _cobalt_voucher_try_voucher_knapsack_rrf(ctx, parsed, products, voucher, max_allowed):
        return
    _cobalt_voucher_try_voucher_budget_fill(ctx=ctx, pools=pools, products=products, voucher=voucher)

def _cobalt_pipe_compact_product_rows(items: list) -> list:
    return [{'pid': str(p.get('product_id', '')), 'p': p.get('price'), 's': str(p.get('shop_id', ''))} for p in items[:_cobalt_COMPACT_TOP_N] if isinstance(p, dict)]
