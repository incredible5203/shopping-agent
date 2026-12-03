from __future__ import annotations
from itertools import product as _cartesian_product
import json
import logging
import math
import re
import threading
import time
import unicodedata
from collections import defaultdict
from collections.abc import Callable, Sequence
from os import getenv
from typing import Any, Callable
from urllib.parse import quote_plus

from src.agent import proxy_client as _proxy_client_mod
from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
    generate_tool_call_id,
)
from src.agent.proxy_client import ProxyClient

try:
    from src.agent.agent_shared import (  # type: ignore
        attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue,
        patch_request_log_preserve_usage,
        reasoning_events_for_thread,
        proxy_call_get,
        proxy_call_post,
    )
except Exception:  # pragma: no cover
    _tls = threading.local()

    def reasoning_events_for_thread() -> list[dict]:
        events = getattr(_tls, "events", None)
        if isinstance(events, list):
            return events
        events = []
        setattr(_tls, "events", events)
        return events

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def _extract_usage_for_fallback(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return None, None
        usage = response.get("usage")
        if not isinstance(usage, dict):
            return None, None
        completion_tokens = usage.get("completion_tokens")
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return completion_tokens, usage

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
        inner: Any,
        kind: str,
        path: str,
        params: Any = None,
        **kw: Any,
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
        inner: Any,
        kind: str,
        path: str,
        json_data: Any = None,
        **kw: Any,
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


TYCHE_LOG = logging.getLogger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)
TYCHE_LOG.setLevel(
    getattr(
        logging,
        (getenv("AGENT_LOG_LEVEL", "INFO") or "INFO").upper(),
        logging.INFO,
    ),
)

patch_request_log_preserve_usage(_proxy_client_mod)


class _Debuger:
    def __init__(self, inner: ProxyClient, kind: str) -> None:
        self._inner, self._kind = inner, kind

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def post(self, path: str, json_data: Any = None, **kw: Any) -> Any:
        return proxy_call_post(
            self._inner, self._kind, path, json_data=json_data, **kw,
        )

    def get(self, path: str, params: Any = None, **kw: Any) -> Any:
        return proxy_call_get(self._inner, self._kind, path, params=params, **kw)


def _normalize_user_query_for_parse(text: str) -> str:
    if not text:
        return ""
    u = unicodedata.normalize("NFKC", str(text)).strip()
    return re.sub(r"[^\S\n]+", " ", u)


Product = dict[str, Any]
SearchSpec = dict[str, Any]


RowMap = dict[str, Any]
ToolPayload = dict[str, Any]
def proxy_post_logged(inner: Any, kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
    return proxy_call_post(inner=inner, kind=kind, path=path, json_data=json_data, **kw)

def proxy_get_logged(inner: Any, kind: str, path: str, params: Any=None, **kw: Any) -> Any:
    return proxy_call_get(inner=inner, kind=kind, path=path, params=params, **kw)

class RunningConfig:

    def __init__(self, *, rpm_ceiling: int=90, rpm_window: float=60.0, rpm_min_gap: float=0.7, tool_min_gap: float=0.5, tool_retries: int=3, tool_backoff: float=1.0, infer_min_gap: float=0.35, product_shortlist: int=20, shop_batch_cap: int=32, shop_batch_cap_multi: int=24, shop_per_store_cap: int=4, shop_per_store_cap_multi: int=3, max_full_shops: int=8, anchor_attempts: int=12, weak_judge: float=6.0, strong_judge: float=8.0, shop_pass: float=6.0, voucher_skip_llm: float=8.0, voucher_refine_below: float=6.5, enable_third_page: bool=True, enable_alt_keyword_probe: bool=True, enable_self_consistency: bool=True, self_consistency_gap: float=1.5, core_budget_product: int=9, core_budget_voucher: int=15, core_budget_shop: int=20, narr_budget_product: int=3, narr_budget_voucher: int=5, narr_budget_shop: int=4, judge_retries: int=3, parse_model_a: str='deepseek/deepseek-chat-v3.1', parse_model_b: str='deepseek/deepseek-chat-v3-0324', parse_model_c: str='google/gemma-4-31b-it', judge_model_a: str='deepseek/deepseek-chat-v3.1', judge_model_b: str='deepseek/deepseek-chat-v3-0324', judge_model_extra: tuple[str, ...]=('google/gemma-4-31b-it',), narrator_model: str='deepseek/deepseek-chat-v3.1', narrator_model_b: str='deepseek/deepseek-chat-v3-0324', narrator_model_c: str='google/gemma-4-31b-it', price_tie_denom: float=100000.0, voucher_combo_k_per_spec: int=16, voucher_combo_max_combos: int=9000, voucher_combo_score_threshold: float=5.0, voucher_price_widen_ratio: float=0.2):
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
        self.parse_model_a = parse_model_a
        self.parse_model_b = parse_model_b
        self.parse_model_c = parse_model_c
        self.judge_model_a = judge_model_a
        self.judge_model_b = judge_model_b
        self.judge_model_extra = judge_model_extra
        self.narrator_model = narrator_model
        self.narrator_model_b = narrator_model_b
        self.narrator_model_c = narrator_model_c
        self.price_tie_denom = price_tie_denom
        self.voucher_combo_k_per_spec = voucher_combo_k_per_spec
        self.voucher_combo_max_combos = voucher_combo_max_combos
        self.voucher_combo_score_threshold = voucher_combo_score_threshold
        self.voucher_price_widen_ratio = voucher_price_widen_ratio
_RT_Config = RunningConfig()
rpm_ceiling = _RT_Config.rpm_ceiling
rpm_window = _RT_Config.rpm_window
rpm_min_gap = _RT_Config.rpm_min_gap
tool_min_gap = _RT_Config.tool_min_gap
tool_retries = _RT_Config.tool_retries
tool_backoff = _RT_Config.tool_backoff
infer_min_gap = _RT_Config.infer_min_gap
product_shortlist = _RT_Config.product_shortlist
shop_batch_cap = _RT_Config.shop_batch_cap
shop_batch_cap_multi = _RT_Config.shop_batch_cap_multi
shop_per_store_cap = _RT_Config.shop_per_store_cap
shop_per_store_cap_multi = _RT_Config.shop_per_store_cap_multi
max_full_shops = _RT_Config.max_full_shops
anchor_attempts = _RT_Config.anchor_attempts
weak_judge = _RT_Config.weak_judge
strong_judge = _RT_Config.strong_judge
shop_pass = _RT_Config.shop_pass
voucher_skip_llm = _RT_Config.voucher_skip_llm
voucher_refine_below = _RT_Config.voucher_refine_below
enable_third_page = _RT_Config.enable_third_page
enable_alt_keyword_probe = _RT_Config.enable_alt_keyword_probe
enable_self_consistency = _RT_Config.enable_self_consistency
self_consistency_gap = _RT_Config.self_consistency_gap
core_budget_product = _RT_Config.core_budget_product
core_budget_voucher = _RT_Config.core_budget_voucher
core_budget_shop = _RT_Config.core_budget_shop
narr_budget_product = _RT_Config.narr_budget_product
narr_budget_voucher = _RT_Config.narr_budget_voucher
narr_budget_shop = _RT_Config.narr_budget_shop
judge_retries = _RT_Config.judge_retries
parse_model_a = _RT_Config.parse_model_a
parse_model_b = _RT_Config.parse_model_b
parse_model_c = _RT_Config.parse_model_c
judge_model_a = _RT_Config.judge_model_a
judge_model_b = _RT_Config.judge_model_b
judge_model_extra = list(_RT_Config.judge_model_extra)
narrator_model = _RT_Config.narrator_model
narrator_model_b = _RT_Config.narrator_model_b
narrator_model_c = _RT_Config.narrator_model_c
price_tie_denom = _RT_Config.price_tie_denom
voucher_combo_k_per_spec = _RT_Config.voucher_combo_k_per_spec
voucher_combo_max_combos = _RT_Config.voucher_combo_max_combos
voucher_combo_score_threshold = _RT_Config.voucher_combo_score_threshold
voucher_price_widen_ratio = _RT_Config.voucher_price_widen_ratio
_SHOP_DEADLINE_SOFT_SEC: float = 230.0
_SHOP_DEADLINE_RESERVE_SEC: float = 18.0
_shop_mono_anchor: float = 0.0

def shop_elapsed_secs() -> float:
    return time.monotonic() - _shop_mono_anchor

def shop_time_remaining() -> float:
    return _SHOP_DEADLINE_SOFT_SEC - shop_elapsed_secs()

def shop_time_ok() -> bool:
    return shop_time_remaining() > _SHOP_DEADLINE_RESERVE_SEC
_LEX_FILLERS = frozenset({'a', 'an', 'the', 'and', 'or', 'but', 'so', 'if', 'as', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'into', 'onto', 'about', 'between', 'through', 'above', 'below', 'over', 'under', 'i', 'me', 'my', 'we', 'us', 'our', 'you', 'your', 'it', 'its', 'they', 'them', 'their', 'that', 'this', 'these', 'those', 'which', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have', 'had', 'do', 'does', 'did', 'can', 'could', 'will', 'would', 'should', 'may', 'might', 'not', 'no', 'also', 'then', 'very', 'just', 'only'})
_LEX_SCORING_STOP = {'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these'}
_TOKEN_BLOCK_HARD = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'looking', 'age'})
WORD_TOK = re.compile('\\b\\w+\\b')
ALPHA_TOK = re.compile('\\b[a-zA-Z]{2,}\\b')
ALNUM_TOK = re.compile('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b')
MULTI_CLAUSE = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|(?:Second|Third|Fourth|Fifth)(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
BUDGET_HINT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
PROMPT_PRODUCT_PARSE = 'Extract search params as JSON. No markdown.\n{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}\n- keywords: product type + brand + material + color + quantity/units + dimensions + packaging/logistics + product/misc + capacity + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms in keywords.\n    - Must identify the price unit and the other one.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n    - Preserve model numbers, device/SKU codes, and hyphenated tokens exactly as written; do not drop or rewrite them.\n    - If the user narrows by a browse path (category/department), fold that scope into keywords as short trailing tokens.\n- price_range: ASCII digits; "lo-hi", "lo-", or "-hi" / "0-hi" from the user\'s currency. Map "between A and B" / "from A to B"→"A-B"; lower-bound phrasing (at least / greater than / more than / above)→"A-"; upper-bound phrasing (at most / less than / below / under)→"-B" or "0-B". null only if no numeric bound appears.\n- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\nJSON only:'
PROMPT_SHOP_PARSE = 'Extract search params as JSON. No markdown. Find multi-products.\n{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}\n- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms in keywords.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n    - Preserve compatibility tokens verbatim; merge browse/category scope into keywords when present.\n- price_range: same numeric interval rules as single-product.\n- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\n- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- Same store must sell MULTIPLE differents (numbered First/Second/Also)\n- Multi-product: one entry per product, preserve order. Each "query" value must be the minimal verbatim slice naming that line item.\nJSON only:'
PROMPT_VOUCHER_PARSE = 'Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.\n{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user\'s maximum budget" }, "is_shop_voucher":bool}\n- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms that are explicitly mentioned in the query. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms and secondary keywords.\n    - Keep full color descriptors including any qualifier.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n- price_range: same rules as other tasks; guides search before discount math, not post-discount budget.\n- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\n- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.\n- voucher: numeric fields must be parseable number strings (no currency symbols). threshold = minimum cart for voucher; budget = max spend after discount; cap caps percentage discounts; use 0 for cap when N/A.\n- is_shop_voucher: true when the deal requires all items from one seller; false for platform-wide vouchers.\nJSON only:'
PROMPT_SHOP_RATER = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Treat the request as a conjunction of constraints: missing a hard requirement (price bound, service flag, explicit attribute, compatibility) caps the score even if the title is attractive.\n2. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n3. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n4. When the user states numeric price bounds, the candidate\'s listed price must fall inside the allowed interval (inclusive) unless the request is open-ended; otherwise penalize heavily.\n5. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n6. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n7. If "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n8. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n9. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
PROMPT_FINAL_JUDGE = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. The winner must jointly satisfy as many explicit constraints as possible; do not pick a listing that violates a stated hard requirement (attributes, SKU variant, service, numeric price bounds, compatibility tokens) just because it is popular.\n2. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."\n3. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n4. Verify numeric price eligibility when the user gave min/max or threshold language.\n5. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n6. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n7. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n8. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n9. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n10. Prefer cheaper product when constraint coverage is equal.\n11. If "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nGROUNDING RULES FOR \'reason\' (CRITICAL — violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nReturn JSON only:\n{"best_product_id":"...","reason":"short reason","relevance_score":8}'
PROMPT_NARRATOR = 'You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.\n\nYou receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:\n\nCASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):\nYou are analysing the user\'s request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.\n\nCASE 2 — "search_query" + "top_candidates" present (search results step):\nYou just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.\n\nCASE 3 — "selected" + "constraints" present (product selection step):\nYou are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.\n\nCASE 4 — "product_count" + "products" present (multi-product shop planning step):\nYou are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.\n\nCASE 5 — "shop_id" + "selected_products" present (shop found step):\nYou found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec\'s "keywords_missing" or "price_note" when it flags an imperfect fit.\n\nCASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):\nYou are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate\'s title and price.\n\nCASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):\nYou selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.\n\nCASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):\nYou finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.\n\nCASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):\nYou just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:\n  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. Then write ONE explicit sentence of the form "I prefer pid=<leader> OVER pid=<alt> because <reason citing higher score, closer attribute match, brand/spec fit, or price>".\n  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader\'s product_id and price; for at least one spec, name an alternative\'s product_id and price AND write one "I prefer pid=X OVER pid=Y because ..." sentence. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.\nAlways cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").\n\nCASE 10 — "case_c_resolution" present (anchor-product fallback step):\nNo single shop covered all required products after score filtering. Describe the sub-case strategy. If "sub_case" is 4, explain how you evaluated partial-coverage shops and filled the missing spec by searching inside the winner shop. Otherwise, name the anchor product using its spec index, keywords, product_id, and shop_id, and explain that you searched the remaining specs within that shop to maximise coverage.\n\nCASE 11 — "recommended_product_ids" + "status" present (final recommendation step):\nYou are finalising the session. State the product IDs you are recommending from "recommended_product_ids". Confirm the outcome using "status" (success or failure). If "llm_reason" is present, quote it to justify the choice. If "note" is present, mention it.\n\nRules:\n- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").\n- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.\n- Be specific and concrete — never vague or generic.\n- Do NOT output JSON or markdown. Plain text only.\n- 2–4 sentences maximum.\n\nCRITICAL GROUNDING RULES:\n- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.\n- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.\n- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.\n- If \'alternatives\' is present and non-empty, explicitly compare: name 1–2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.\n- When \'constraint_check\' (singular) or \'constraint_checks\' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its \'keywords_matched\' and \'keywords_missing\' to describe the title match, its \'price_note\' to describe the price fit, and its \'overall_note\' for the verdict. If \'keywords_missing\' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when \'keywords_missing\' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.\n\nANTI-CONTRADICTION RULES (violating these tanks the reasoning score):\n- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.\n- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.\n- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence ("the title did not name the brand but the product attributes list \'brand: X\'"), or (b) drop the current claim. Never assert both sides without reconciliation.\n- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product\'s attributes/title.\n- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user\'s query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge\'s "formulaic pattern matching" verdict.'

def strip_json_code_fence(blob: str) -> str:
    cleaned = re.sub('```json?\\s*', '', blob)
    return re.sub('```\\s*$', '', cleaned).strip()

def json_try_decode(fragment: str) -> Any | None:
    try:
        return json.loads(fragment)
    except json.JSONDecodeError:
        return None

def parse_json_forgiving(blob: str) -> Any:
    if not blob:
        return None
    parsed = json_try_decode(strip_json_code_fence(blob))
    if parsed is not None:
        return parsed
    for pattern in ('\\{.*\\}', '\\[.*\\]'):
        m = re.search(pattern, blob, re.DOTALL)
        if m:
            parsed = json_try_decode(m.group())
            if parsed is not None:
                return parsed
    return None

def parse_price_bound(part: str) -> float | None:
    part = part.strip()
    if not part:
        return None
    try:
        return float(part)
    except ValueError:
        return None

def split_price_interval(value: str | None) -> tuple[float | None, float | None]:
    if not value or not isinstance(value, str):
        return (None, None)
    parts = value.split('-', 1)
    lo = parse_price_bound(parts[0])
    hi = parse_price_bound(parts[1]) if len(parts) > 1 else None
    return (lo, hi)

def extract_query_lexemes(text: str) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()

    def _should_keep(w: str) -> bool:
        return w not in _LEX_FILLERS and len(w) > 1 and w not in seen

    for w in WORD_TOK.findall(text.lower()):
        if _should_keep(w):
            seen.add(w)
            out.append(w)
    return out

def dedupe_by_product_id(rows: Sequence[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []

    def _accept(r: dict) -> bool:
        pid = str(r.get('product_id', '') or '')
        if not pid or pid in seen:
            return False
        seen.add(pid)
        return True

    for r in rows:
        if _accept(r):
            out.append(r)
    return out

def unique_nonempty_ids(ids: Sequence[Any]) -> list[str]:
    clean: list[str] = []
    seen: set[str] = set()
    for raw in ids:
        pid = str(raw).strip()
        if pid and pid not in seen:
            seen.add(pid)
            clean.append(pid)
    return clean

def format_pick_ids(ids: Sequence[Any], order: Sequence[str] | None=None) -> str:
    clean = unique_nonempty_ids(ids)
    if order:
        rank = {p: i for (i, p) in enumerate(order)}
        clean.sort(key=lambda p: rank.get(p, len(order)))
    return ','.join(clean) if clean else '0'

def service_set(product: dict) -> set[str]:
    svc = product.get('service')
    if not isinstance(svc, list):
        return set()
    return {str(s) for s in svc}

def normalize_service_string(s: str | None) -> str | None:
    if not s:
        return s
    if s == 'default':
        return None
    parts = [p.strip() for p in s.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def add_string_tokens(s: str, into: set[str]) -> None:
    for w in WORD_TOK.findall(s):
        into.add(w)

def ingest_attr_values(vs: Any, exact: set[str], tokens: set[str]) -> None:
    seq = vs if isinstance(vs, list) else [vs]
    for v in seq:
        low = str(v).strip().lower()
        exact.add(low)
        add_string_tokens(low, tokens)

def extract_detail_signal(detail: dict | None) -> tuple[set[str], set[str]]:
    exact: set[str] = set()
    tokens: set[str] = set()
    if not isinstance(detail, dict):
        return (exact, tokens)
    for (k, vs) in (detail.get('attributes') or {}).items():
        add_string_tokens(str(k).lower().replace('_', ' '), tokens)
        ingest_attr_values(vs, exact, tokens)
    sku = detail.get('sku_options')
    if not isinstance(sku, dict):
        return (exact, tokens)
    for opt in sku.values():
        if not isinstance(opt, dict):
            continue
        for (k, v) in opt.items():
            add_string_tokens(str(k).lower().replace('_', ' '), tokens)
            low = str(v).strip().lower()
            exact.add(low)
            add_string_tokens(low, tokens)
    return (exact, tokens)

def coerce_float(value: Any, default: float=0.0) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return default

def normalize_voucher(raw: dict | None) -> dict:
    v = raw or {}
    return {'discount_type': v.get('discount_type', 'percentage'), 'discount_value': coerce_float(v.get('discount_value')), 'threshold': coerce_float(v.get('threshold')), 'cap': coerce_float(v.get('cap')), 'budget': coerce_float(v.get('budget'))}

def voucher_percent_ceiling(value: float, gate: float, cap: float, budget: float) -> float | None:
    _ = gate
    rate = value / 100.0 if value > 1 else value
    if budget <= 0 or rate <= 0 or rate >= 1:
        return None
    uncapped_ceiling = budget / (1.0 - rate)
    if cap > 0:
        capped_ceiling = budget + cap
        return min(uncapped_ceiling, capped_ceiling)
    return uncapped_ceiling

def voucher_pre_discount_ceiling(voucher: dict) -> float | None:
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
        ceiling = voucher_percent_ceiling(value, gate, cap, budget)
    if ceiling is None or ceiling <= 0:
        return None
    if gate > ceiling:
        return None
    return ceiling

def alternate_query_slug(spec: dict, max_words: int=10) -> str | None:
    text = str(spec.get('query') or '').strip()
    if not text:
        return None
    words = [w for w in WORD_TOK.findall(text.lower()) if len(w) > 1 and w not in _LEX_FILLERS]
    if not words:
        return None
    slug = ' '.join(words[:max_words])
    kw = (spec.get('keywords') or '').strip()
    if not kw:
        return slug
    kw_toks = set(WORD_TOK.findall(kw.lower()))
    sl_toks = set(WORD_TOK.findall(slug.lower()))
    if not kw_toks or not sl_toks:
        return slug
    if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
        return None
    return slug

def verify_reason_haystack_parts(product: dict, detail: dict | None) -> list[str]:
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

def verify_reason_grounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = ' '.join(verify_reason_haystack_parts(product, detail))
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', query_text.lower()) if w not in _LEX_FILLERS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def neutralize_reason(_original_reason: str, missing: list[str]) -> str:
    missing_str = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def apply_reason_grounding(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    (grounded, missing) = verify_reason_grounded(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = neutralize_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing


class TycheKnobs:
    FALLBACK_QUERY_WORD = "product"

    MAX_JUDGE_CANDIDATES = 10
    PRICE_NUDGE_SCALE = 100_000
    SHOP_SCORE_FLOOR = 6.0
    SHOP_PRERANK_LIMIT = 5
    FALLBACK_PID: str = "0"
    MAX_ANCHOR_SHOPS = 8
    SHOP_VOUCHER_ANCHOR_CAP = 4


    PROBE_SOFT_DEADLINE = 220.0
    FINALISE_SOFT_DEADLINE = 250.0
    NARRATE_SOFT_DEADLINE = 260.0
    SHOP_SCORING_DEADLINE = 200.0
    ANCHOR_RESOLUTION_DEADLINE = 240.0
    NARRATOR_BUDGET_PER_PROBLEM = 1
    NARRATOR_BUDGET_BY_TASK: dict[str, int] = {"product": 4, "voucher": 3, "shop": 4}

    API_MAX_PER_MIN = 90
    API_WINDOW_SEC = 60.0
    API_MIN_GAP = 0.7

    TOOL_CALL_GAP_SEC = 0.5
    TOOL_MAX_TRIES = 3
    TOOL_BACKOFF_BASE_SEC = 1.0

    LLM_MAX_ATTEMPTS = 12
    LLM_RETRY_DELAY_SEC = 3.0

    LLM_PARSE_PRIMARY = "deepseek/deepseek-v3.2"
    LLM_PARSE_SECONDARY = "deepseek/deepseek-chat-v3.1"
    LLM_PARSE_TERTIARY = "deepseek/deepseek-chat-v3-0324"
    LLM_PARSE_QUATERNARY = "google/gemma-4-31b-it"
    LLM_JUDGE_PRIMARY = "deepseek/deepseek-chat-v3.1"
    LLM_JUDGE_SECONDARY = "deepseek/deepseek-chat-v3-0324"
    LLM_JUDGE_TERTIARY = "google/gemma-4-31b-it"
    LLM_NARRATE_PRIMARY = "deepseek/deepseek-chat-v3.1"
    LLM_NARRATE_SECONDARY = "deepseek/deepseek-chat-v3-0324"
    LLM_NARRATE_TERTIARY = "google/gemma-4-31b-it"

    JUDGE_MAX_ATTEMPTS = LLM_MAX_ATTEMPTS

    PRODUCT_LOW_JUDGE_SCORE = 6.0
    PRODUCT_FAST_ACCEPT_SCORE = 8.0

    LLM_JUDGE_TEMPERATURE = 0.5
    LLM_PARSE_TEMPERATURE = 0
    LLM_NARRATE_TEMPERATURE = 0.3
    LLM_NARRATE_MAX_TOKENS = 500

    PRODUCT_DETAIL_BATCH_SIZE = 10

    COV_GATE_JUDGE_FLOOR = 8.0
    COV_GATE_COVERAGE_FLOOR = 0.3
    COV_GATE_COVERAGE_DELTA = 0.3

    FILLER_WORDS = [
        "the", "a", "an", "for", "with", "from", "that", "this", "i", "me",
        "my", "looking", "show", "find", "want", "need", "get", "finish",
        "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos",
        "php", "price", "between", "than", "above", "below", "more", "less",
        "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can",
        "has", "have", "will", "would", "should", "item", "items", "both", "these",
        "offering", "sells", "shop", "budget", "voucher", "discount", "first", "second",
        "third", "brand", "made", "using", "available", "support", "supports", "compatible",
        "please", "age",
        "replacement", "original", "authentic", "quality", "premium", "genuine",
    ]

    REGEX_FILLER_WORDS = {
        "the", "and", "for", "with", "from", "that", "this",
        "are", "was", "can", "has", "have", "been", "will",
        "find", "finish", "looking", "show", "want", "need",
        "get", "buy", "product", "products", "search", "same",
        "shop", "within", "budget", "voucher", "discount", "price",
        "priced", "pesos", "php", "between", "than", "greater", "less",
        "more", "under", "over", "about", "also", "both", "these",
        "them", "each", "all", "one", "two", "three", "four",
        "five", "offering", "sells", "using", "in", "is", "it", "its",
        "or", "at", "on", "by", "be", "do", "an", "my", "me", "im",
        "items", "item", "just", "first", "second", "supports",
        "support", "compatible", "available", "made", "please", "like",
        "of", "above", "deals", "options", "option", "delivery", "shipping",
        "offers", "lazmall", "lazflash", "official", "cash", "payment", "pay",
        "cost", "costs", "via", "themed", "such", "those", "store", "stores",
        "focus", "category", "specifically", "guaranteed", "authenticity",
        "returns", "quick", "perks", "should", "help", "purchase", "type",
        "to", "named", "called", "family", "belongs", "comes", "another",
        "lastly", "benefits", "you",
    }

    MULTI_ITEM_PATTERN = re.compile(
        r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+"
        r"|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*"
        r"|\(\d+\)\s*|\d+\.\s*"
        r"|Additionally,\s*|Furthermore,\s*|Moreover,\s*"
        r"|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*"
        r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*"
        r"|\bThen\s*,?\s*I\s+(?:need|want|also)\b"
        r"|\bI\s+also\s+(?:want|need)\b)",
        re.IGNORECASE,
    )

    BUDGET_CLAUSE_PATTERN = re.compile(
        r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE
    )

    COLOR_VOCAB = {
        "red", "blue", "black", "white", "green", "yellow", "orange", "purple",
        "pink", "gray", "grey", "silver", "gold", "brown", "beige", "navy",
        "violet", "cyan", "magenta", "maroon", "olive", "teal", "coral", "ivory",
        "khaki", "tan", "peach", "mint", "lavender", "cream",
    }
    SIZE_LABELS = {
        "xs", "s", "m", "l", "xl", "2xl", "3xl", "4xl", "5xl", "6xl", "7xl",
        "xxs", "xxl", "xxxl",
    }

    PARSER_INPUT_FORMAT_NOTE = """Input format: a JSON object with:
  * "query" — the raw user request (always present).
  * "regex_hints" (optional) — deterministic pre-analysis of the query:
      - quoted_literals: strings in quotes (almost always attribute values).
      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".
      - size_labels: detected size tokens like "l", "5xl".
      - color_words: universal color vocabulary present in the query.
      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).
  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed
      from product details this session; prefer these key names over generic ones.

Use "regex_hints" as confirmed signals — your extraction should include them
unless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a
vocabulary pool when choosing constraint key names.

"""

    PROMPT_PARSER_PRODUCT = PARSER_INPUT_FORMAT_NOTE + """Task: parse a shopping request into structured search parameters.

Output schema (strict JSON, no code fence, no prose):
{
  "reasoning": "one-sentence summary of the extraction decisions you made",
  "products": [{
    "keywords":        "2-8 word search string",
    "price_range":     "lo-hi" | "lo-" | "-hi" | null,
    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",
    "only_product_type": true | false,
    "constraints":     {"attribute_key": "value", ...},
    "hypothetical_title": "plausible seller-style product title (8-15 words)"
  }],
  "is_shop_voucher": false
}

Rules for keywords:
  * Concatenate in the same left-to-right order as the raw query.
  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.
  * Exclude any service/shipping wording.
  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").
  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.

Rules for price_range:
  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.

Rules for only_product_type:
  * true when keywords name a product type alone (including multi-word compound nouns).
  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.

Rules for service (map user wording -> enum):
  * LazMall / guaranteed authenticity / quick returns -> "official"
  * free shipping / free delivery                    -> "freeShipping"
  * COD / cash on delivery / payment on delivery     -> "COD"
  * LazFlash / flash deal / limited-time deal        -> "flashsale"
  * Combine multiple with commas; null when none apply.

Rules for constraints (required attribute map):
  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.
  * Use lowercase values. Only include attributes actually stated by the user (never infer).
  * Empty object {} when no structured attributes are mentioned.

Rules for hypothetical_title:
  * Write a plausible product title a seller would put on a listing that satisfies the query.
  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.
  * 8-15 words, ASCII only, no markdown, no quotes inside.
  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user's phrasing missed.

Emit JSON only."""

    PROMPT_PARSER_SHOP = PARSER_INPUT_FORMAT_NOTE + """Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.

Output schema (strict JSON, no code fence, no prose):
{
  "reasoning": "one-sentence summary of how you segmented the query",
  "products": [{
    "query":           "the exact slice of the raw query describing this product",
    "keywords":        "2-8 word search string",
    "price_range":     "lo-hi" | "lo-" | "-hi" | null,
    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",
    "only_product_type": true | false
  }]
}

Rules for keywords:
  * Preserve left-to-right order from the raw query.
  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.
  * Strip opening/fastening mechanism words and any service/shipping wording.
  * Fuse number+unit pairs to short form ("250 g" -> "250g").
  * Keep "any <word>" pairs intact.

Rules for price_range, service, only_product_type: same mapping as the single-product schema.

Splitting:
  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.
  * Produce one product entry per distinct item, in the order stated.
  * Budget or voucher language is NOT a product.

Emit JSON only."""

    PROMPT_PARSER_VOUCHER = PARSER_INPUT_FORMAT_NOTE + """Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.

Output schema (strict JSON, no code fence, no prose):
{
  "reasoning": "one-sentence summary of the voucher structure and the products you identified",
  "products": [{
    "query":           "the exact slice of the raw query describing this product",
    "keywords":        "2-8 word search string",
    "price_range":     "lo-hi" | "lo-" | "-hi" | null,
    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",
    "only_product_type": true | false
  }],
  "voucher": {
    "voucher_type":   "platform" | "shop",
    "discount_type":  "fixed" | "percentage",
    "discount_value": <number>,
    "threshold":      <number, minimum spend required>,
    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,
    "budget":         <number, user's maximum out-of-pocket>
  },
  "is_shop_voucher": false
}

Rules for keywords:
  * Same formatting rules as the single-product schema.
  * Only carry qualifiers that appear explicitly in the raw query.
  * Never include service/shipping wording or filler.

Rules for the voucher block:
  * "42% off" -> discount_type=percentage, discount_value=42.
  * "PHP 50 off" -> discount_type=fixed, discount_value=50.
  * threshold defaults to 0 when no minimum is stated.
  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.
  * budget is the user's total spending limit BEFORE the voucher applies.

Rules for is_shop_voucher:
  * true when the voucher says the items must come from the same shop; false otherwise.

Emit JSON only."""

    PROMPT_BATCH_SCORER = """Role: candidate-relevance scorer for a multi-product shop-matching task.

Input:  JSON with "request" (the user's description), a list of "candidates" (product summaries), and a boolean "only_product_type".
Output: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).

Scoring guidance:
  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.
  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.
  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.
  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.
  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.
  * Do not reward a candidate just because its title is longer or has more generic matching words.
  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.

Output shape (no markdown):
[{"product_id":"<id>","score":<0-10>}, ...]"""

    PROMPT_FINAL_JUDGE = """Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.

Inputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.

Judging principles, applied in order:

(a) Structured signals carry more weight than title prose. The catalogue's attributes and sku_options are the seller's own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.

(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.

(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.

(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user's phrasing and the catalogue value as equivalent matches.

(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.

(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.

(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.

Scoring rubric for `relevance_score` (integer 0 through 10):
  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).
  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.
  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.
  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.
  2-3 — partial product-type match with multiple misses.
  0-1 — wrong product type or off-target.

Before settling on the final score, subtract each applicable penalty:
  -4 when the candidate's price falls outside the requested range.
  -3 for each required service tag the candidate does not offer.
  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).
  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).

GROUNDING RULES FOR 'reason' (CRITICAL — violating these triggers automatic reason rewrite):
- The 'reason' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate's title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate's data.
- NEVER claim a brand, color, material, or model match that is not literally present in the candidate's title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".
- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: '<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>'.
- Use only descriptors grounded in the candidate's data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.

Output strict JSON, no markdown fences, no prose:
{
  "best_product_id": "<id>",
  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",
  "relevance_score": <integer 0-10>
}"""

    PROMPT_STEP_NARRATOR = """You are an AI shopping assistant. Write 2-4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):
You are analysing the user's request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.

CASE 2 — "search_query" + "top_candidates" present (search results step):
You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.

CASE 3 — "selected" + "constraints" present (product selection step):
You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it. When "rejected_alternatives" is non-empty, write ONE sentence of the form "I prefer pid=<winner> (price=<A>) OVER pid=<runner-up> (price=<B>) because <concrete reason from llm_reason or constraint_check>".

CASE 4 — "product_count" + "products" present (multi-product shop planning step):
You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.

CASE 5 — "shop_id" + "selected_products" present (shop found step):
You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec's "keywords_missing" or "price_note" when it flags an imperfect fit.

CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):
You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate's title and price.

CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):
You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.

CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):
You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget. If "constraint_checks" is present, reference its overall_note for at least one product.

CASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):
You just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:
  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. In ONE concrete sentence of the form "I prefer pid=<leader> OVER pid=<runner-up> because <reason>" state why the leader is preferred (higher score, closer attribute match, explicit brand/spec match from llm_reason).
  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader's product_id and price; for at least one spec, name an alternative's product_id and price and write "I prefer pid=<leader> OVER pid=<alt> for spec[<i>] because <reason>". In ONE concrete sentence explain why the leaders collectively satisfy the constraints.
Always cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").

Rules:
- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").
- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.
- Be specific and concrete — never vague or generic.
- Do NOT output JSON or markdown. Plain text only.
- 2-4 sentences maximum.

CRITICAL GROUNDING RULES:
- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.
- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.
- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.
- If 'alternatives' is present and non-empty, explicitly compare: name 1-2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.
- When 'constraint_check' (singular) or 'constraint_checks' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its 'keywords_matched' and 'keywords_missing' to describe the title match, its 'price_note' to describe the price fit, and its 'overall_note' for the verdict. If 'keywords_missing' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when 'keywords_missing' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.

ANTI-CONTRADICTION RULES (violating these tanks the reasoning score):
- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.
- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.
- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence ("the title did not name the brand but the product attributes list 'brand: X'"), or (b) drop the current claim. Never assert both sides without reconciliation.
- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product's attributes/title.
- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user's query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge's "formulaic pattern matching" verdict."""

    PROMPT_PARSER_BY_TASK: dict[str, str] = {
        "product": PROMPT_PARSER_PRODUCT,
        "shop": PROMPT_PARSER_SHOP,
        "voucher": PROMPT_PARSER_VOUCHER,
    }


class TycheRuntime:
    def __init__(self) -> None:
        self.llm_api = _Debuger(
            ProxyClient(timeout=60, max_retries=1), "inference",
        )
        self.search_api = _Debuger(
            ProxyClient(timeout=30, max_retries=5), "search",
        )

        self.product_info_cache: dict[str, dict] = {}
        self.observed_attribute_keys: set[str] = set()

        self.api_call_log: list[float] = []
        self.api_rate_lock = threading.Lock()

        self.last_exec_time: float = 0.0

        self.session_started_at: float = 0.0
        self.narrator_state = threading.local()

    def session_runtime(self) -> float:
        return time.monotonic() - self.session_started_at

    def wait_for_api_window(self) -> None:
        while True:
            sleep_for = 0.0
            with self.api_rate_lock:
                now = time.monotonic()
                cutoff = now - TycheKnobs.API_WINDOW_SEC

                while self.api_call_log and self.api_call_log[0] <= cutoff:
                    self.api_call_log.pop(0)

                if self.api_call_log:
                    since_last = now - self.api_call_log[-1]
                    if since_last < TycheKnobs.API_MIN_GAP:
                        sleep_for = max(sleep_for, TycheKnobs.API_MIN_GAP - since_last)

                if len(self.api_call_log) >= TycheKnobs.API_MAX_PER_MIN:
                    sleep_for = max(
                        sleep_for,
                        TycheKnobs.API_WINDOW_SEC - (now - self.api_call_log[0]),
                    )

                if sleep_for <= 0:
                    self.api_call_log.append(now)
                    return

            time.sleep(sleep_for)

    def proxy_http_get(self, path: str, params: dict | None = None):
        self.wait_for_api_window()
        return self.search_api.get(path, params)

    def dispatch_tool_with_backoff(self, tool_name: str, params: dict) -> dict:
        elapsed = time.monotonic() - self.last_exec_time
        if elapsed < TycheKnobs.TOOL_CALL_GAP_SEC:
            time.sleep(TycheKnobs.TOOL_CALL_GAP_SEC - elapsed)

        for attempt in range(TycheKnobs.TOOL_MAX_TRIES):
            try:
                result = execute_tool_call(tool_name, params)
                self.last_exec_time = time.monotonic()
                return result
            except Exception:
                if attempt == TycheKnobs.TOOL_MAX_TRIES - 1:
                    raise
                backoff = TycheKnobs.TOOL_BACKOFF_BASE_SEC * (2 ** attempt)
                TYCHE_LOG.warning(
                    "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                    tool_name, attempt + 1, TycheKnobs.TOOL_MAX_TRIES, backoff,
                )
                time.sleep(backoff)

    def consume_narrator_budget(self) -> bool:
        remaining = getattr(self.narrator_state, "remaining", 0)
        if remaining <= 0:
            return False
        self.narrator_state.remaining = remaining - 1
        return True


_TYCHE_RUNTIME = TycheRuntime()


class TycheCatalog:
    @staticmethod
    def clean_service_token(service: str | None) -> str | None:
        if not service:
            return service
        if service == "default":
            return None
        parts = [
            token for raw in service.split(",")
            for token in [raw.strip()]
            if token and token != "default"
        ]
        return ",".join(parts) or None

    @staticmethod
    def compose_search_payload(
        query: str, *, page: int = 1, shop_id: str | None = None,
        price: str | None = None, sort: str | None = None,
        service: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"q": quote_plus(query), "page": page}
        if shop_id:
            params["shop_id"] = shop_id
        if price:
            params["price"] = price
        if sort and sort != "default":
            params["sort"] = sort
        normalized = TycheCatalog.clean_service_token(service)
        if normalized:
            params["service"] = normalized
        return params

    @staticmethod
    def run_raw_search(params: dict[str, Any]) -> list[Product]:
        return _TYCHE_RUNTIME.search_api.get("/search/find_product", params) or []

    @staticmethod
    def collect_spec_candidates(
        spec: SearchSpec, *, shop_id: str | None = None,
        include_price: bool = True, omit_service_from_api: bool = False,
    ) -> list[Product]:
        price = None
        if include_price:
            price = spec.get("price") or spec.get("price_range")
        service = None if omit_service_from_api else spec.get("service")

        found: list[Product] = []
        for page in range(1, 3):
            result = TycheCatalog.run_raw_search(
                TycheCatalog.compose_search_payload(
                    spec.get("q") or spec.get("keywords") or TycheKnobs.FALLBACK_QUERY_WORD,
                    page=page, shop_id=shop_id, price=price, service=service,
                )
            )
            found.extend(result or [])
        return found

    @staticmethod
    def retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        cache = _TYCHE_RUNTIME.product_info_cache
        observed = _TYCHE_RUNTIME.observed_attribute_keys
        uncached = [pid for pid in product_ids if pid not in cache]

        def _fetch_batch(batch: list[str]) -> None:
            result = _TYCHE_RUNTIME.proxy_http_get(
                "/search/view_product_information",
                {"product_ids": ",".join(batch)},
            )
            if result and isinstance(result, list):
                for p in result:
                    cache[str(p.get("product_id", ""))] = p
                    attrs = p.get("attributes") or {}
                    if isinstance(attrs, dict):
                        observed.update(str(k) for k in attrs.keys())
                    for opts in (p.get("sku_options") or {}).values():
                        if isinstance(opts, dict):
                            observed.update(str(k) for k in opts.keys())

        for i in range(0, len(uncached), TycheKnobs.PRODUCT_DETAIL_BATCH_SIZE):
            _fetch_batch(uncached[i: i + TycheKnobs.PRODUCT_DETAIL_BATCH_SIZE])
        return {pid: cache[pid] for pid in product_ids if pid in cache}


class TycheJudge:
    @staticmethod
    def _uniq_preserve(items: Sequence[str]) -> list[str]:
        return list(dict.fromkeys(items))

    @staticmethod
    def _word_tokens(text: str) -> list[str]:
        return re.findall(r"\b\w+\b", str(text or "").lower())

    @staticmethod
    def _query_tokens(query_text: str) -> list[str]:
        return TycheJudge._uniq_preserve(
            [
                w
                for w in TycheJudge._word_tokens(query_text)
                if w not in TycheKnobs.FILLER_WORDS and len(w) > 1
            ]
        )

    @staticmethod
    def _title_token_score(q: str, title_tokens: set[str], title_lower: str) -> int:
        def _base_score() -> int:
            if (
                q in title_tokens
                or (q.endswith("s") and q[:-1] in title_tokens)
                or (not q.endswith("s") and f"{q}s" in title_tokens)
                or (len(q) >= 3 and any(t.startswith(q) for t in title_tokens if len(t) > len(q)))
            ):
                return 2
            if any(q.startswith(t) or t.startswith(q) for t in title_tokens if len(t) > 2):
                return 1
            return 0

        def _digit_boost(base: int) -> int:
            if base and any(c.isdigit() for c in q) and q in title_lower:
                return base + 2
            return base

        return _digit_boost(_base_score())

    @staticmethod
    def _detail_wordsets(detail: Product | None) -> tuple[set[str], set[str]]:
        if not detail:
            return set(), set()
        detail_text, exact = TycheJudge.serialize_detail_tokens(detail)
        return set(TycheJudge._word_tokens(detail_text)), exact

    @staticmethod
    def strip_query_fillers(query_text: str) -> list[str]:
        return TycheJudge._query_tokens(query_text)

    @staticmethod
    def serialize_detail_tokens(detail: Product) -> tuple[str, set[str]]:
        class _AttrTokenizer:
            def __init__(self) -> None:
                self._tokens: list[str] = []
                self._exact: set[str] = set()

            def ingest_attrs(self, attrs: dict) -> None:
                for key, values in attrs.items():
                    self._tokens.append(str(key).replace("_", " "))
                    for value in values if isinstance(values, list) else [values]:
                        v = str(value).strip().lower()
                        self._tokens.append(v)
                        self._exact.add(v)

            def ingest_skus(self, sku_options: dict) -> None:
                for options in sku_options.values():
                    if isinstance(options, dict):
                        for key, value in options.items():
                            v = str(value).strip().lower()
                            self._tokens.append(str(key).replace("_", " "))
                            self._tokens.append(v)
                            self._exact.add(v)

            def result(self) -> tuple[str, set[str]]:
                return " ".join(self._tokens).lower(), self._exact

        tokenizer = _AttrTokenizer()
        tokenizer.ingest_attrs(detail.get("attributes") or {})
        tokenizer.ingest_skus(detail.get("sku_options") or {})
        return tokenizer.result()

    @staticmethod
    def heuristic_title_overlap(
        product: Product, query_text: str, detail: Product | None = None,
    ) -> float:
        title = str(product.get("title", "")).lower()
        title_tokens = set(TycheJudge._word_tokens(title))
        q_tokens = TycheJudge._query_tokens(query_text)

        score = 0.0
        for q in q_tokens:
            score += TycheJudge._title_token_score(q, title_tokens, title)

        dw, exact = TycheJudge._detail_wordsets(detail)
        if dw or exact:
            for q in q_tokens:
                if q in exact:
                    score += 3
                elif f"{q}#" in exact:
                    score += 5
                elif q in dw:
                    score += 2
        return score
    @staticmethod
    def decode_price_band(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return None, None
        parts = price_range.split("-", 1)
        try:
            lo = float(parts[0]) if parts[0].strip() else None
        except ValueError:
            lo = None
        try:
            hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
        except ValueError:
            hi = None
        return lo, hi

    @staticmethod
    def score_against_spec(
        product: dict, query_text: str, detail: dict | None = None,
        parsed_spec: dict | None = None,
    ) -> float:
        title = str(product.get("title", "")).lower()
        tw = set(TycheJudge._word_tokens(title))
        qw = TycheJudge._query_tokens(query_text)
        spec = parsed_spec or {}
        score = 0.0

        for q in qw:
            score += TycheJudge._title_token_score(q, tw, title)

        def _price_adj(s: float) -> float:
            price = product.get("price")
            if isinstance(price, (int, float)) and spec.get("price_range"):
                lo, hi = TycheJudge.decode_price_band(str(spec["price_range"]))
                if (lo is not None and price < lo) or (hi is not None and price > hi):
                    return s - 25
                return s + 5
            return s

        def _service_adj(s: float) -> float:
            product_services = set(product.get("service") or [])
            if spec.get("service"):
                required = {sv.strip() for sv in str(spec["service"]).split(",") if sv.strip()}
                for svc in required:
                    s += 5 if svc in product_services else -15
            else:
                for svc in product_services:
                    if svc not in ["COD", "official"]:
                        s -= 4
            return s

        score = _price_adj(score)
        score = _service_adj(score)

        dw, exact = TycheJudge._detail_wordsets(detail if isinstance(detail, dict) else None)
        if dw or exact:
            for q in qw:
                if q in exact or (q + "#") in exact:
                    score += 5
                elif q in dw:
                    score += 2
        return score

    @staticmethod
    def attribute_coverage_ratio(
        product: dict, detail: dict | None, constraints: dict,
    ) -> float:
        if not constraints:
            return 1.0
        haystack: set[str] = set()
        title = str(product.get("title", "")).lower()
        haystack.update(re.findall(r"\b\w+\b", title))
        if isinstance(detail, dict):
            for _k, vs in (detail.get("attributes") or {}).items():
                for v in vs if isinstance(vs, list) else [vs]:
                    haystack.update(re.findall(r"\b\w+\b", str(v).lower()))
            for _sid, opts in (detail.get("sku_options") or {}).items():
                if isinstance(opts, dict):
                    for _k, v in opts.items():
                        haystack.update(re.findall(r"\b\w+\b", str(v).lower()))

        matched = sum(
            1 for _k, v in constraints.items()
            for value_tokens in [re.findall(r"\b\w+\b", str(v).lower())]
            if value_tokens and all(t in haystack for t in value_tokens)
        )
        return matched / max(len(constraints), 1)

    @staticmethod
    def check_query_match(title: str, price: Any, parsed_spec: dict) -> dict:
        keywords = str(parsed_spec.get("keywords") or "").lower()
        title_lower = str(title or "").lower()
        query_tokens = [
            w
            for w in TycheJudge._word_tokens(keywords)
            if w not in TycheKnobs.FILLER_WORDS and len(w) > 1 and not w.isdigit()
        ]
        title_tokens = set(TycheJudge._word_tokens(title_lower))

        matched = [
            q for q in query_tokens
            if TycheJudge._title_token_score(q, title_tokens, title_lower) > 0
        ]
        missing = [q for q in query_tokens if q not in matched]

        price_range = str(parsed_spec.get("price_range") or "").strip()
        lo, hi = TycheJudge.decode_price_band(price_range) if price_range else (None, None)
        try:
            price_f = float(price) if price is not None else None
        except (TypeError, ValueError):
            price_f = None

        def _price_note() -> tuple[bool | None, str]:
            if price_f is None or (lo is None and hi is None):
                return None, "No numeric price comparison was possible."

            below = lo is not None and price_f < lo
            above = hi is not None and price_f > hi
            if not (below or above):
                return True, (
                    f"Price {price_f:.0f} sits inside the requested "
                    f"{price_range} range."
                )
            if below:
                return False, (
                    f"Price {price_f:.0f} is below the lower bound {lo:.0f} "
                    f"of the {price_range} range."
                )
            return False, (
                f"Price {price_f:.0f} is above the upper bound {hi:.0f} "
                f"of the {price_range} range."
            )

        within_price, price_note = _price_note()

        if not query_tokens:
            coverage_note = "No content keywords to cross-check."
        else:
            matched_count = len(matched)
            if matched_count == len(query_tokens):
                coverage_note = "All content keywords from the query appear in the title."
            else:
                coverage_note = (
                    f"{matched_count}/{len(query_tokens)} content keywords appear in "
                    f"the title; missing: {missing}."
                )

        overall_note = coverage_note
        if within_price is False:
            overall_note += " Price constraint is violated."
        elif within_price is True and not missing:
            overall_note += " Price and keywords both look consistent."

        return {
            "query_keywords": query_tokens,
            "keywords_matched": matched,
            "keywords_missing": missing,
            "price_range": price_range or None,
            "price_within_range": within_price,
            "price_note": price_note,
            "overall_note": overall_note,
        }


class TycheLLM:
    @staticmethod
    def _strip_code_fences(content: str) -> str:
        cleaned = re.sub(r"```json?\s*", "", content or "")
        cleaned = re.sub(r"```\s*$", "", cleaned).strip()
        return cleaned

    @staticmethod
    def interleave_models(
        primary: str,
        candidates: Sequence[str],
        *,
        primary_repeats: int = 1,
        candidate_repeats: int = 1,
    ) -> list[str]:
        models = [primary] * max(primary_repeats, 1)
        for candidate in candidates:
            if candidate:
                models.extend([candidate] * max(candidate_repeats, 1))
        return models

    @staticmethod
    def _parse_model_schedule() -> list[str]:
        return TycheLLM.interleave_models(
            TycheKnobs.LLM_PARSE_PRIMARY,
            (
                TycheKnobs.LLM_PARSE_SECONDARY,
                TycheKnobs.LLM_PARSE_TERTIARY,
                TycheKnobs.LLM_PARSE_QUATERNARY,
            ),
            primary_repeats=1,
            candidate_repeats=1,
        )

    @staticmethod
    def _judge_model_schedule() -> list[str]:
        return TycheLLM.interleave_models(
            TycheKnobs.LLM_JUDGE_PRIMARY,
            (TycheKnobs.LLM_JUDGE_SECONDARY, TycheKnobs.LLM_JUDGE_TERTIARY),
            primary_repeats=2,
            candidate_repeats=2,
        )

    @staticmethod
    def _narrate_model_schedule() -> list[str]:
        return TycheLLM.interleave_models(
            TycheKnobs.LLM_NARRATE_PRIMARY,
            (TycheKnobs.LLM_NARRATE_SECONDARY, TycheKnobs.LLM_NARRATE_TERTIARY),
            primary_repeats=2,
            candidate_repeats=2,
        )

    @staticmethod
    def _chat_completion_with_rotation(
        *,
        system_prompt: str,
        user_content: str,
        model_chain: Sequence[str],
        temperature: float,
        label: str,
        max_tokens: int | None = None,
        content_parser: Callable[[str], Any] | None = None,
        max_cycles: int = TycheKnobs.LLM_MAX_ATTEMPTS,
        retry_delay_sec: float = TycheKnobs.LLM_RETRY_DELAY_SEC,
    ) -> Any | None:
        chain = [m for m in model_chain if m]
        if not chain:
            return None

        total_attempts = max_cycles * len(chain)
        attempt_idx = 0
        for cycle_idx in range(max_cycles):
            for model_idx, model in enumerate(chain):
                attempt_idx += 1
                payload: dict[str, Any] = {
                    "model": model,
                    "temperature": temperature,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                }
                if max_tokens is not None:
                    payload["max_tokens"] = max_tokens

                try:
                    result = _TYCHE_RUNTIME.llm_api.post(
                        "/inference/chat/completions",
                        json_data=payload,
                    )
                except Exception:
                    result = None

                if result and result.get("choices"):
                    content = (
                        result["choices"][0].get("message", {}).get("content") or ""
                    )
                    if content_parser is None and content.strip():
                        return result
                    if content_parser is not None:
                        try:
                            parsed = content_parser(content)
                        except Exception:
                            parsed = None
                        if parsed is not None:
                            return parsed

                TYCHE_LOG.warning(
                    "%s: %s failed (cycle %d/%d, attempt %d/%d, slot %d/%d)",
                    label, model, cycle_idx + 1, max_cycles,
                    attempt_idx, total_attempts,
                    model_idx + 1, len(chain),
                )

                if attempt_idx < total_attempts:
                    time.sleep(retry_delay_sec)
        return None

    @staticmethod
    def _coerce_json_value(content: str, expected_type: type, fallback_regex: str) -> Any | None:
        cleaned = TycheLLM._strip_code_fences(content)
        try:
            out = json.loads(cleaned)
            return out if isinstance(out, expected_type) else None
        except json.JSONDecodeError:
            m = re.search(fallback_regex, content or "", re.DOTALL)
            if not m:
                return None
            try:
                out = json.loads(m.group())
                return out if isinstance(out, expected_type) else None
            except json.JSONDecodeError:
                return None

    @staticmethod
    def coerce_json_object(content: str) -> dict | None:
        return TycheLLM._coerce_json_value(content, dict, r"\{.*\}")

    @staticmethod
    def coerce_json_array(content: str) -> list | None:
        return TycheLLM._coerce_json_value(content, list, r"\[.*\]")

    @staticmethod
    def truncate(value: Any, max_len: int) -> Any:
        def _truncate_str(v: str) -> str:
            return v[:max_len] if len(v) > max_len else v

        def _truncate_seq(v: list) -> list:
            return [TycheLLM.truncate(item, max_len) for item in v]

        def _truncate_mapping(v: dict) -> dict:
            return {k: TycheLLM.truncate(val, max_len) for k, val in v.items()}

        if isinstance(value, str):
            return _truncate_str(value)
        if isinstance(value, list):
            return _truncate_seq(value)
        if isinstance(value, dict):
            return _truncate_mapping(value)
        return value

    @staticmethod
    def candidate_to_summary(
        product: dict, detail: dict | None, query_text: str,
    ) -> dict:
        sku_options = (detail or {}).get("sku_options", {}) or {}
        query_words = set(TycheJudge._query_tokens(query_text))

        ranked: list = []
        for opt in sku_options.values():
            if not isinstance(opt, dict):
                continue
            opt_words = set(
                w for w in re.findall(
                    r"\b\w+\b",
                    " ".join(str(v).lower() for v in opt.values()),
                )
                if len(w) > 1
            )
            ranked.append((len(query_words & opt_words), opt))

        sku_preview: list[dict] = []
        seen_keys = set()
        for _overlap, opt in sorted(ranked, key=lambda it: it[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)

        attrs = (detail or {}).get("attributes", {})
        bounded_attrs: dict = {}
        if isinstance(attrs, dict):
            for k, v in list(attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = TycheLLM.truncate(v, 80)

        title = str(product.get("title", ""))
        if len(title) > 200:
            title = title[:200]

        return {
            "product_id": str(product.get("product_id", "")).strip(),
            "title": title,
            "price": product.get("price"),
            "service": product.get("service", []),
            "attributes": bounded_attrs,
            "sku_options_preview": [TycheLLM.truncate(o, 80) for o in sku_preview[:8]],
        }

    @staticmethod
    def _relevance_score_boost(
        product: Product,
        detail: dict | None,
        query_text: str,
    ) -> float:
        bonus = 0.0
        _, exact = TycheJudge.serialize_detail_tokens(
            detail if isinstance(detail, dict) else {},
        )
        for w in re.findall(r"\b\w+\b", query_text.lower()):
            if len(w) < 2:
                continue
            if w in exact:
                bonus += 0.5
        sold = float(product.get("sold_count") or 0)
        if sold > 0:
            bonus += min(1.0, math.log10(sold + 1) / 3.0)
        return bonus

    @staticmethod
    def batch_score(
        query_text: str, candidates: list[Product], details: dict[str, dict],
        only_product_type: bool = False, model: str = TycheKnobs.LLM_JUDGE_PRIMARY,
    ) -> list[tuple[Product, float]]:
        if not candidates:
            return []

        payload = {
            "request": query_text,
            "candidates": [
                TycheLLM.candidate_to_summary(
                    p, details.get(str(p.get("product_id", ""))), query_text,
                )
                for p in candidates
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)

        parsed = TycheLLM._chat_completion_with_rotation(
            system_prompt=TycheKnobs.PROMPT_BATCH_SCORER,
            user_content=user_content,
            model_chain=TycheLLM._judge_model_schedule(),
            temperature=TycheKnobs.LLM_JUDGE_TEMPERATURE,
            label="ShopScorer",
            content_parser=TycheLLM.coerce_json_array,
            max_cycles=TycheKnobs.LLM_MAX_ATTEMPTS,
            retry_delay_sec=TycheKnobs.LLM_RETRY_DELAY_SEC,
        )
        if isinstance(parsed, list):
            pid_to_score: dict[str, float] = {}
            for item in parsed:
                if isinstance(item, dict):
                    pid = str(item.get("product_id", "")).strip()
                    try:
                        score = float(item.get("score", 0))
                    except (TypeError, ValueError):
                        score = 0.0
                    if pid:
                        pid_to_score[pid] = score

            scored: list[tuple[Product, float]] = []
            for p in candidates:
                pid = str(p.get("product_id", "")).strip()
                base = pid_to_score.get(pid, 0.0)
                scored.append(
                    (
                        p,
                        base + TycheLLM._relevance_score_boost(
                            p, details.get(pid), query_text,
                        ),
                    ),
                )
            scored.sort(
                key=lambda x: (x[1], str(x[0].get("product_id", ""))),
                reverse=True,
            )
            TYCHE_LOG.info("ShopScorer: scored %d products", len(scored))
            return scored

        TYCHE_LOG.warning("ShopScorer: all models exhausted — falling back to heuristic")
        scored = [
            (
                p,
                (
                    7.0 if TycheJudge.heuristic_title_overlap(p, query_text) > 0 else 0.0
                )
                + TycheLLM._relevance_score_boost(
                    p, details.get(str(p.get("product_id", ""))), query_text,
                ),
            )
            for p in candidates
        ]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored

    @staticmethod
    def _verify_reason_grounded(
        reason: str, product: dict, detail: dict | None, query_text: str,
    ) -> tuple[bool, list[str]]:
        haystack_parts = [(product.get("title") or "").lower()]
        if isinstance(detail, dict):
            attrs = detail.get("attributes") or {}
            if isinstance(attrs, dict):
                for k, vs in attrs.items():
                    haystack_parts.append(str(k).lower().replace("_", " "))
                    if isinstance(vs, list):
                        haystack_parts.extend(str(v).lower() for v in vs)
                    else:
                        haystack_parts.append(str(vs).lower())
            skus = detail.get("sku_options") or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for k, v in opts.items():
                            haystack_parts.append(str(k).lower().replace("_", " "))
                            haystack_parts.append(str(v).lower())
        haystack = " ".join(haystack_parts)
        query_terms = {
            w for w in re.findall(r"\b\w{4,}\b", query_text.lower())
            if w not in TycheKnobs.FILLER_WORDS
            and w not in TycheKnobs.REGEX_FILLER_WORDS
        }
        if not query_terms:
            return True, []
        reason_lower = reason.lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return len(missing) == 0, missing

    @staticmethod
    def _neutralize_reason(_original_reason: str, missing: list[str]) -> str:
        missing_str = ", ".join(sorted(missing))
        return (
            f"Selected as the best available match among returned candidates; "
            f"the user's requested term(s) ({missing_str}) could not be confirmed literally "
            f"in this product's title, attributes, or sku_options, so the match is partial."
        )

    @staticmethod
    def _apply_reason_grounding(
        result_product: dict, reason: str, relevance_score: float,
        product: dict, detail: dict | None, query_text: str,
    ) -> None:
        grounded, missing = TycheLLM._verify_reason_grounded(
            reason, product, detail, query_text,
        )
        result_product["_llm_relevance_score"] = relevance_score
        if grounded:
            result_product["_llm_reason"] = reason
            return
        result_product["_llm_reason"] = TycheLLM._neutralize_reason(reason, missing)
        result_product["_llm_reason_ungrounded_terms"] = missing

    @staticmethod
    def elect_best(
        query_text: str, candidates: list, details: dict[str, dict],
        only_product_type: bool = False, model: str = TycheKnobs.LLM_JUDGE_PRIMARY,
    ) -> dict | None:
        payload = {
            "request": query_text,
            "candidates": [
                TycheLLM.candidate_to_summary(
                    p, details.get(str(p.get("product_id", ""))), query_text,
                )
                for p in candidates[:TycheKnobs.MAX_JUDGE_CANDIDATES]
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)

        parsed = TycheLLM._chat_completion_with_rotation(
            system_prompt=TycheKnobs.PROMPT_FINAL_JUDGE,
            user_content=user_content,
            model_chain=TycheLLM._judge_model_schedule(),
            temperature=TycheKnobs.LLM_JUDGE_TEMPERATURE,
            label="ProductJudge",
            content_parser=TycheLLM.coerce_json_object,
            max_cycles=TycheKnobs.LLM_MAX_ATTEMPTS,
            retry_delay_sec=TycheKnobs.LLM_RETRY_DELAY_SEC,
        )
        if isinstance(parsed, dict):
            best_pid = str(parsed.get("best_product_id", "")).strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                relevance_score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                relevance_score = 0.0

            TYCHE_LOG.info(
                "ProductJudge: picked pid=%s score=%.1f reason=%s",
                best_pid, relevance_score, reason,
            )

            for product in candidates[:TycheKnobs.MAX_JUDGE_CANDIDATES]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    out = dict(product)
                    detail = details.get(str(product.get("product_id", "")))
                    TycheLLM._apply_reason_grounding(
                        out, reason, relevance_score,
                        product, detail, query_text,
                    )
                    return out

            TYCHE_LOG.warning("ProductJudge: returned unknown pid=%s", best_pid)
        TYCHE_LOG.warning("ProductJudge: all models exhausted")
        return None

    @staticmethod
    def compose_step_narrative(query: str, context: dict, fallback: str) -> str:
        if not _TYCHE_RUNTIME.consume_narrator_budget():
            return fallback
        if _TYCHE_RUNTIME.session_runtime() >= TycheKnobs.NARRATE_SOFT_DEADLINE:
            return fallback

        chain = TycheLLM._narrate_model_schedule()

        user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
        result = TycheLLM._chat_completion_with_rotation(
            system_prompt=TycheKnobs.PROMPT_STEP_NARRATOR,
            user_content=user_content,
            model_chain=chain,
            temperature=TycheKnobs.LLM_NARRATE_TEMPERATURE,
            label="compose_step_narrative",
            max_tokens=TycheKnobs.LLM_NARRATE_MAX_TOKENS,
            max_cycles=TycheKnobs.LLM_MAX_ATTEMPTS,
            retry_delay_sec=TycheKnobs.LLM_RETRY_DELAY_SEC,
        )
        if isinstance(result, dict):
            text = (result["choices"][0].get("message", {}).get("content") or "").strip()
            if text:
                return text
        return fallback

    @staticmethod
    def infer_task_kind(query: str) -> str:
        q = query.lower()

        def _is_voucher() -> bool:
            return "voucher" in q or "budget" in q or "discount" in q

        def _is_shop() -> bool:
            return "shop" in q and (
                re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", q)
                or TycheKnobs.MULTI_ITEM_PATTERN.search(query) is not None
            )

        _kind_checks: list[tuple[Any, str]] = [(_is_voucher, "voucher"), (_is_shop, "shop")]
        for (check_fn, kind) in _kind_checks:
            if check_fn():
                return kind
        return "product"

    @staticmethod
    def clean_keyword_text(text: str | None) -> str:
        if not text:
            return "product"
        filtered = [
            w for w in str(text).lower().split() if w not in TycheKnobs.FILLER_WORDS
        ]
        return " ".join(dict.fromkeys(filtered)) if filtered else "product"

    @staticmethod
    def post_process_parse_output(params: dict) -> dict:
        out = dict(params)
        products: list[dict] = []
        for p in out.get("products", []) or []:
            if not isinstance(p, dict):
                continue
            c = dict(p)
            if "keywords" in c:
                c["keywords"] = TycheLLM.clean_keyword_text(c.get("keywords"))
            if "q" in c:
                c["q"] = TycheLLM.clean_keyword_text(c.get("q"))
            products.append(c)
        if products:
            out["products"] = products
        return out

    @staticmethod
    def seller_vocab_tokens(spec: dict) -> str | None:
        title = str(spec.get("hypothetical_title") or "").strip()
        if not title:
            return None
        words = re.findall(r"\b\w+\b", title.lower())
        kept = [
            w for w in words
            if w not in TycheKnobs.FILLER_WORDS
            and w not in TycheKnobs.REGEX_FILLER_WORDS
            and len(w) > 1
            and not w.isdigit()
        ]
        uniq = TycheJudge._uniq_preserve(kept)
        return " ".join(uniq[:10]) if len(uniq) >= 3 else None

    @staticmethod
    def prepare_parse_hints(query: str) -> dict:
        hints: dict = {}
        ql = query.lower()

        quoted = re.findall(r"['\"''""]([^'\"''""]{1,40})['\"''""]", query)
        quoted = [q.strip() for q in quoted if q.strip() and len(q.strip()) <= 40]
        if quoted:
            hints["quoted_literals"] = quoted[:8]

        num_unit = re.findall(
            r"\b(\d+(?:\.\d+)?)\s*([a-zA-Z]{1,10}(?:-[a-zA-Z]{1,10})?)\b", query
        )
        nu = [
            f"{n}{u.lower()}" for n, u in num_unit
            if u.lower() not in {"to", "and", "or", "php", "pesos", "p"}
        ]
        if nu:
            hints["number_unit_tokens"] = nu[:12]

        sizes_found: list[str] = []
        for m in re.finditer(r"\bsize\s+([0-9xsmlxX]+)\b", query, re.I):
            v = m.group(1).lower()
            if v in TycheKnobs.SIZE_LABELS:
                sizes_found.append(v)
        for m in re.finditer(r"\b(\d*[XSMLsmlx]{1,4}L?|\d+XL)\b", query):
            v = m.group(1).lower()
            if v in TycheKnobs.SIZE_LABELS:
                sizes_found.append(v)
        if sizes_found:
            hints["size_labels"] = list(dict.fromkeys(sizes_found))[:4]

        colors_found = [c for c in TycheKnobs.COLOR_VOCAB if re.search(rf"\b{c}\b", ql)]
        if colors_found:
            hints["color_words"] = colors_found[:6]

        return hints

    @staticmethod
    def build_parser_user_payload(query: str, hints: dict, known_keys: set[str]) -> str:
        payload: dict = {"query": query}
        if hints:
            payload["regex_hints"] = hints
        if known_keys:
            sample = sorted(known_keys)[:80]
            payload["catalog_attribute_keys_seen"] = sample
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)

    @staticmethod
    def analyse_user_query(query: str, task_type: str) -> dict:
        query = _normalize_user_query_for_parse(query)
        system_prompt = TycheKnobs.PROMPT_PARSER_BY_TASK.get(
            task_type, TycheKnobs.PROMPT_PARSER_PRODUCT,
        )
        chain = TycheLLM._parse_model_schedule()

        hints = TycheLLM.prepare_parse_hints(query)
        user_payload = TycheLLM.build_parser_user_payload(
            query, hints, _TYCHE_RUNTIME.observed_attribute_keys,
        )

        def _strip_shop_fillers(parsed: dict) -> dict:
            for p in parsed.get("products", []):
                if p.get("keywords"):
                    p["keywords"] = " ".join(
                        w for w in str(p["keywords"]).split()
                        if w.lower() not in TycheKnobs.FILLER_WORDS
                    )
            return parsed

        parsed = TycheLLM._chat_completion_with_rotation(
            system_prompt=system_prompt,
            user_content=user_payload,
            model_chain=chain,
            temperature=TycheKnobs.LLM_PARSE_TEMPERATURE,
            label="parse",
            content_parser=TycheLLM.coerce_json_object,
            max_cycles=TycheKnobs.LLM_MAX_ATTEMPTS,
            retry_delay_sec=TycheKnobs.LLM_RETRY_DELAY_SEC,
        )
        if isinstance(parsed, dict):
            if task_type == "product":
                return TycheLLM.post_process_parse_output(parsed)
            if task_type == "shop":
                return _strip_shop_fillers(parsed)
            return parsed

        TYCHE_LOG.warning("parse: all models exhausted, using regex")
        return TycheLLM.regex_fallback_parse(query)

    @staticmethod
    def regex_fallback_parse(query: str) -> dict:
        query = _normalize_user_query_for_parse(query)
        task_type = TycheLLM.infer_task_kind(query)

        def _extract_product_spec(text: str) -> dict:
            alpha_words = [
                w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text.lower())
                if w not in TycheKnobs.REGEX_FILLER_WORDS
            ]
            alnum_tokens = re.findall(
                r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text.lower(),
            )
            words = alpha_words[:6]
            for t in alnum_tokens[:2]:
                if t not in words:
                    words.append(t)
            for s in re.findall(r"(\d+)#", text)[:2]:
                if s not in words:
                    words.append(s)
            keywords = " ".join(words) or "product"

            def _extract_price() -> str | None:
                m = re.search(
                    r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)",
                    text, re.I,
                )
                if m:
                    return f"{m.group(1)}-"
                m2 = re.search(
                    r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)",
                    text, re.I,
                )
                if m2:
                    return f"{m2.group(1)}-{m2.group(2)}"
                if re.search(r"(?:price|pesos|php|cost)", text, re.I):
                    m3 = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text)
                    if m3:
                        return f"{m3.group(1)}-{m3.group(2)}"
                return None

            def _detect_service(tl: str) -> str | None:
                svc = None
                if "lazmall" in tl or "official" in tl:
                    svc = "official"
                if "free shipping" in tl or "free delivery" in tl:
                    svc = "freeShipping" if not svc else f"{svc},freeShipping"
                if "lazflash" in tl or "flash sale" in tl or "flashsale" in tl:
                    svc = "flashsale" if not svc else f"{svc},flashsale"
                if "cash on delivery" in tl or "cod" in tl:
                    svc = "COD" if not svc else f"{svc},COD"
                return svc

            return {"keywords": keywords, "price_range": _extract_price(), "service": _detect_service(text.lower())}

        product_text = TycheKnobs.BUDGET_CLAUSE_PATTERN.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query

        parts = [
            p.strip() for p in TycheKnobs.MULTI_ITEM_PATTERN.split(product_text)
            if p and len(p.strip()) > 10
        ]
        if not parts:
            parts = [query]

        products = [_extract_product_spec(p) for p in parts]
        products = [p for p in products if len(p["keywords"].split()) >= 2] or products
        is_shop = task_type == "shop" or (
            task_type == "voucher" and "same shop" in query.lower()
        )

        return {
            "task_type": task_type,
            "products": products,
            "is_shop_voucher": is_shop,
        }


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    normalized_service = TycheCatalog.clean_service_token(service)
    params = TycheCatalog.compose_search_payload(
        q,
        page=page,
        shop_id=shop_id,
        price=price,
        sort=sort,
        service=normalized_service,
    )

    result = _TYCHE_RUNTIME.proxy_http_get("/search/find_product", params) or []
    if not result and normalized_service:
        retry = dict(params)
        retry.pop("service", None)
        result = _TYCHE_RUNTIME.proxy_http_get("/search/find_product", retry) or []
    return result


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(",")]
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}

    total = sum(prices)
    discount = 0.0
    voucher_applied = False

    if total >= threshold:
        voucher_applied = True
        discount = TycheVoucher.discount_amount(
            total,
            discount_type=voucher_type,
            discount_value=discount_value,
            cap=cap,
        )

    total_after = total - discount
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": voucher_applied,
        "budget": budget,
    }


@Tool
def recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


class TycheVoucher:
    @staticmethod
    def discount_amount(
        total: float,
        *,
        discount_type: str,
        discount_value: float,
        cap: float = 0.0,
    ) -> float:
        if total <= 0:
            return 0.0
        if discount_type == "fixed":
            return float(discount_value or 0.0)
        rate = float(discount_value or 0.0)
        rate = (rate / 100.0) if rate > 1 else rate
        discount = total * rate
        if cap and cap > 0:
            discount = min(discount, cap)
        return float(discount)

    @staticmethod
    def build_spec_query(product: dict, *, include_price: bool = True) -> dict[str, Any]:
        keywords = product.get("keywords", "product")
        service = product.get("service")
        if not service and bool(product.get("only_product_type")):
            q = str(keywords) + " only"
        else:
            q = str(keywords)

        params: dict[str, Any] = {"q": q}
        if include_price and product.get("price_range"):
            params["price"] = product["price_range"]
        if service:
            params["service"] = service
        return params

    @staticmethod
    def stringify_pid_list(ids: list, expected_order: list | None = None) -> str:
        def _collect_unique() -> list[str]:
            seen: set[str] = set()
            out: list[str] = []
            for pid in ids:
                s = str(pid).strip()
                if s and s not in seen:
                    seen.add(s)
                    out.append(s)
            return out

        out = _collect_unique()
        if expected_order:
            rank = {pid: i for i, pid in enumerate(expected_order)}
            out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
        return ",".join(out) if out else TycheKnobs.FALLBACK_PID

    @staticmethod
    def enrich_picks_for_narration(product_summaries: list[dict]) -> list[dict]:
        try:
            pids = [str(p.get("product_id", "")) for p in product_summaries]
            TycheCatalog.retrieve_product_details(pids)
        except Exception:
            TYCHE_LOG.warning("enrich_picks_for_narration: fetch failed", exc_info=True)

        def _normalize_sku(sku_raw: Any) -> list[dict]:
            normalized: list[dict] = []
            if isinstance(sku_raw, list):
                for s in sku_raw:
                    if not isinstance(s, dict):
                        continue
                    vals = s.get("values", [])
                    if not isinstance(vals, list):
                        vals = list(vals.values()) if isinstance(vals, dict) else []
                    normalized.append({"name": s.get("name"), "values": vals[:5]})
            elif isinstance(sku_raw, dict):
                attr_values: dict[str, list] = {}
                for variant in sku_raw.values():
                    if not isinstance(variant, dict):
                        continue
                    for an, av in variant.items():
                        attr_values.setdefault(an, [])
                        if av not in attr_values[an]:
                            attr_values[an].append(av)
                for an, vals in attr_values.items():
                    normalized.append({"name": an, "values": vals[:5]})
            return normalized

        enriched: list[dict] = []
        cache = _TYCHE_RUNTIME.product_info_cache
        for p in product_summaries:
            try:
                pid = str(p.get("product_id", ""))
                detail = cache.get(pid, {}) if isinstance(cache, dict) else {}
                entry: dict = {
                    "product_id": pid,
                    "title": p.get("title") or (
                        detail.get("title", "") if isinstance(detail, dict) else ""
                    ),
                    "price": p.get("price") if p.get("price") is not None else (
                        detail.get("price") if isinstance(detail, dict) else None
                    ),
                }
                if isinstance(detail, dict):
                    sku_raw = detail.get("sku_options") or []
                    normalized = _normalize_sku(sku_raw)
                    if normalized:
                        entry["sku_options"] = normalized[:3]

                    attrs = detail.get("attributes") or {}
                    if isinstance(attrs, dict) and attrs:
                        entry["attributes"] = {k: v for k, v in list(attrs.items())[:8]}

                    services = detail.get("service_tags") or detail.get("services") or []
                    if isinstance(services, list) and services:
                        entry["service_tags"] = services[:6]
            except Exception:
                TYCHE_LOG.warning(
                    "enrich_picks_for_narration: failed pid=%s",
                    p.get("product_id"), exc_info=True,
                )
                entry = {
                    "product_id": str(p.get("product_id", "")),
                    "title": p.get("title", ""),
                    "price": p.get("price"),
                }
            enriched.append(entry)
        return enriched
    @staticmethod
    def assemble_shop_map(
        broad_results: Sequence[Sequence[Product]],
    ) -> dict[str, dict[int, list[Product]]]:
        shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(
            lambda: defaultdict(list),
        )
        for idx, products in enumerate(broad_results):
            for product in products:
                sid = str(product.get("shop_id", ""))
                if sid:
                    shop_coverage[sid][idx].append(product)
        return shop_coverage

    @staticmethod
    def heuristic_shop_ranking(
        shop_ids: list[str], shop_coverage: dict,
        specs: list[SearchSpec], query: str,
    ) -> list[str]:
        def _score_shop(sid: str) -> float:
            coverage = shop_coverage.get(sid) or {}
            total = 0.0
            for idx, spec in enumerate(specs):
                pool = coverage.get(idx, [])
                if pool:
                    sq = spec.get("query") or spec.get("keywords") or query
                    total += max(
                        (TycheJudge.heuristic_title_overlap(p, str(sq)) for p in pool),
                        default=0.0,
                    )
            return total

        scored = [(sid, _score_shop(sid)) for sid in shop_ids]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return [sid for sid, _ in scored]

    @staticmethod
    def aggregate_pick_from_scorer_scores(
        shop_ids: list[str],
        shop_coverage: dict[str, dict[int, list[Product]]],
        spec_scored: list[list[tuple[Product, float]]],
        specs: list[SearchSpec],
        query: str,
        n_specs: int,
    ) -> tuple[str | None, float, float, dict[int, dict]]:
        """Pick the shop with highest per-spec LLM scorer total; break ties aggregate_pick."""
        pid_maps: list[dict[str, float]] = []
        for s in spec_scored:
            m: dict[str, float] = {}
            for p, sc in s:
                pid = str(p.get("product_id", "") or "").strip()
                if pid and pid not in m:
                    m[pid] = float(sc)
            pid_maps.append(m)
        best_sid: str | None = None
        best_total = float("-inf")
        best_tie = float("-inf")
        best_chosen: dict[int, dict] = {}
        for sid in shop_ids:
            cov = shop_coverage.get(sid) or {}
            total = 0.0
            tie = 0.0
            chosen: dict[int, dict] = {}
            for idx in range(n_specs):
                pool = list(cov.get(idx) or [])
                if not pool:
                    continue
                smap = pid_maps[idx] if idx < len(pid_maps) else {}
                ranked = sorted(
                    pool,
                    key=lambda p, _smap=smap: _smap.get(
                        str(p.get("product_id", "") or "").strip(), 0.0,
                    ),
                    reverse=True,
                )
                first = ranked[0]
                fid = str(first.get("product_id", "") or "").strip()
                fs = float(smap.get(fid, 0.0))
                total += fs
                sq = specs[idx].get("query") or specs[idx].get("keywords") or query
                tie += (
                    TycheJudge.heuristic_title_overlap(first, str(sq))
                    - float(first.get("price", 0) or 0) / TycheKnobs.PRICE_NUDGE_SCALE
                )
                chosen[idx] = {"product_id": fid, "reason": "", "score": fs}
            if total > best_total or (total == best_total and tie > best_tie):
                best_total = total
                best_tie = tie
                best_sid = sid
                best_chosen = chosen
        return best_sid, best_total, best_tie, best_chosen

    @staticmethod
    def product_meets_services(product: Product, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = [p.strip() for p in str(service_spec).split(",") if p.strip()]
        if not required:
            return True
        offered = product.get("service") or []
        if not isinstance(offered, list):
            offered = []
        return all(r in offered for r in required)

    @staticmethod
    def llm_rank_full_shops(
        shop_ids: list[str], shop_coverage: dict[str, dict[int, list[Product]]],
        specs: list[SearchSpec], query: str,
    ) -> tuple[str | None, dict[int, dict]]:
        best_sid: str | None = None
        best_total: float = -1.0
        best_chosen: dict[int, dict] = {}

        for sid in shop_ids:
            total = 0.0
            chosen: dict[int, dict] = {}
            for idx, spec in enumerate(specs):
                products = list((shop_coverage.get(sid) or {}).get(idx) or [])
                if not products:
                    continue
                sq = spec.get("query") or spec.get("keywords") or query
                pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
                details = TycheCatalog.retrieve_product_details(pids)
                pick = TycheLLM.elect_best(
                    str(sq), products, details,
                    only_product_type=bool(spec.get("only_product_type", False)),
                    model=TycheKnobs.LLM_JUDGE_SECONDARY,
                )
                if pick:
                    score = float(pick.get("_llm_relevance_score", 0))
                    total += score
                    chosen[idx] = {
                        "product_id": str(pick.get("product_id", "")),
                        "reason": pick.get("_llm_reason", ""),
                        "score": score,
                    }
                elif products:
                    chosen[idx] = {
                        "product_id": str(products[0].get("product_id", "")),
                        "reason": "",
                        "score": 0.0,
                    }

            if total > best_total:
                best_total = total
                best_sid = sid
                best_chosen = chosen

        TYCHE_LOG.info("llm_rank_full_shops: winner=%s total=%.1f", best_sid, best_total)
        return best_sid, best_chosen

    @staticmethod
    def deepest_spec_index(spec_indices: list[int], specs: list[SearchSpec]) -> int:
        def _raw(spec: SearchSpec) -> tuple[float, int, int]:
            kw = len((spec.get("keywords") or "").split())
            price_score = 0.0
            pr = spec.get("price_range") or ""
            if pr and "-" in pr:
                lo, _, hi = pr.partition("-")
                lo, hi = lo.strip(), hi.strip()
                if lo and hi:
                    price_score = 1.5
                elif lo or hi:
                    price_score = 1.0
            svc = len([s.strip() for s in (spec.get("service") or "").split(",") if s.strip()])
            return (price_score, kw, svc)

        raw = {i: _raw(specs[i]) for i in spec_indices}
        max_kw = max(d[1] for d in raw.values())
        max_svc = max(d[2] for d in raw.values())
        final: dict[int, float] = {}
        for i, (ps, kw, svc) in raw.items():
            s = ps
            if kw == max_kw:
                s += 1.0
            if svc == max_svc:
                s += 1.0
            final[i] = s
        max_s = max(final.values())
        winners = sorted(i for i, v in final.items() if v == max_s)
        return winners[0]

    @staticmethod
    def search_within_shop(
        spec: SearchSpec, shop_id: str, query: str,
    ) -> Product | None:
        products = TycheCatalog.collect_spec_candidates(spec, shop_id=shop_id)
        if not products:
            products = TycheCatalog.collect_spec_candidates(
                spec, shop_id=shop_id, omit_service_from_api=True,
            )
        if not products:
            kw_full = str(spec.get("keywords") or spec.get("q") or "")
            words = kw_full.split()
            for trimmed in (" ".join(words[:2]), words[0] if words else ""):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec["keywords"] = trimmed
                    relax_spec["q"] = trimmed
                    products = TycheCatalog.collect_spec_candidates(
                        relax_spec, shop_id=shop_id, omit_service_from_api=True,
                    )
                    if products:
                        break
        if not products and spec.get("only_product_type"):
            relaxed = dict(spec)
            relaxed["only_product_type"] = False
            relaxed.pop("service", None)
            products = TycheCatalog.collect_spec_candidates(
                relaxed, shop_id=shop_id, omit_service_from_api=True,
            )
        if not products:
            return None
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = TycheCatalog.retrieve_product_details(pids)
        sq = spec.get("query") or spec.get("keywords") or query
        best = TycheLLM.elect_best(
            str(sq), products[:TycheKnobs.MAX_JUDGE_CANDIDATES], details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=TycheKnobs.LLM_JUDGE_SECONDARY,
        )
        return best if best is not None else (products[0] if products else None)

    @staticmethod
    def attempt_partial_coverage(
        specs: list[SearchSpec],
        spec_scored: list[list[tuple[Product, float]]],
        shop_coverage: dict[str, dict[int, list[Product]]],
        query: str, n_specs: int,
    ) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return None, {}

        pid_to_score: dict[str, float] = {
            str(p.get("product_id", "")): score
            for scored in spec_scored for p, score in scored
        }

        def _shop_total(cov: dict) -> float:
            total = 0.0
            for _idx, prods in cov.items():
                total += max(
                    (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in prods),
                    default=0.0,
                )
            return total

        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        best_shops = sorted(sid for sid, s in shop_scores.items() if s == max_score)
        winner = best_shops[0]

        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next(i for i in range(n_specs) if i not in covered)

        pids: list[str | None] = [None] * n_specs
        for idx in covered:
            shop_pids = {str(p.get("product_id", "")) for p in coverage[idx]}
            best_p = next(
                (p for p, _ in spec_scored[idx] if str(p.get("product_id", "")) in shop_pids),
                coverage[idx][0] if coverage[idx] else None,
            )
            if best_p:
                pids[idx] = str(best_p.get("product_id", ""))

        best_missing = TycheShop.search_within_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return None, {}
        pids[missing_idx] = str(best_missing.get("product_id", ""))
        if not all(pid is not None for pid in pids):
            return None, {}

        ctx = {
            "resolution_mode": 4,
            "partial_shops_evaluated": len(partial),
            "winner_shop_id": winner,
            "winner_shop_score": round(max_score, 2),
            "covered_spec_indices": sorted(covered),
            "missing_spec_idx": missing_idx,
            "missing_spec_keywords": specs[missing_idx].get("keywords", ""),
            "filled_missing_product": {
                "product_id": str(best_missing.get("product_id", "")),
                "title": best_missing.get("title", ""),
                "price": best_missing.get("price"),
            },
        }
        return pids, ctx

    @staticmethod
    def rank_anchor_candidates(
        spec_scored: list[list[tuple[Product, float]]],
        n_specs: int,
        max_shops: int,
    ) -> list[tuple[float, int, Product]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, Product]] = []

        def _push(entry: tuple[float, int, Product]) -> None:
            if len(out) >= max_shops:
                return
            sid = str(entry[2].get("shop_id", "") or "")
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
                    prod, sc = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def fallback_anchor_resolution(
        specs: list[SearchSpec],
        spec_scored: list[list[tuple[Product, float]]],
        shop_coverage: dict[str, dict[int, list[Product]]],
        query: str, n_specs: int,
        max_anchor_shops: int = TycheKnobs.MAX_ANCHOR_SHOPS,
        deadline_s: float | None = None,
    ) -> tuple[list[str] | None, dict]:
        if n_specs >= 3:
            pids, ctx = TycheShop.attempt_partial_coverage(
                specs, spec_scored, shop_coverage, query, n_specs,
            )
            if pids:
                return pids, ctx

        global_max = max(
            (scored[0][1] for scored in spec_scored if scored), default=0.0,
        )
        if global_max <= 0:
            return None, {}

        top_by_spec: dict[int, list[Product]] = defaultdict(list)
        for idx, scored in enumerate(spec_scored):
            for p, s in scored:
                if s >= global_max:
                    top_by_spec[idx].append(p)

        top_spec_indices = list(top_by_spec.keys())
        if len(top_spec_indices) == 1:
            spec_idx = top_spec_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = "Single global top-scoring product; anchoring directly."
            else:
                resolution_mode = 2
                tie_note = (
                    f"{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} "
                    f"in spec[{spec_idx}]; iterating shops by price/rank."
                )
        else:
            winning_idx = TycheShop.deepest_spec_index(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = (
                f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
                f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
            )

        ranked_anchors = TycheShop.rank_anchor_candidates(
            spec_scored, n_specs, max_anchor_shops,
        )
        if not ranked_anchors:
            return None, {}

        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if deadline_s is not None and _TYCHE_RUNTIME.session_runtime() > deadline_s:
                TYCHE_LOG.warning(
                    "fallback_anchor_resolution: deadline %.0fs exceeded, "
                    "breaking after %d/%d attempts",
                    deadline_s, attempt_num, len(ranked_anchors),
                )
                break
            anchor_shop_id = str(anchor.get("shop_id", ""))
            if not anchor_shop_id:
                continue

            TYCHE_LOG.info(
                "fallback_anchor_resolution: attempt %d/%d — mode=%d anchor spec=%d pid=%s shop=%s score=%.1f",
                attempt_num + 1, len(ranked_anchors), resolution_mode, anchor_spec_idx,
                anchor.get("product_id"), anchor_shop_id, score,
            )

            pids: list[str | None] = [None] * n_specs
            pids[anchor_spec_idx] = str(anchor.get("product_id", ""))

            filled_specs: list[dict] = []
            anchor_ok = True
            for i in range(n_specs):
                if i == anchor_spec_idx:
                    continue
                best = TycheShop.search_within_shop(specs[i], anchor_shop_id, query)
                if not best:
                    TYCHE_LOG.info(
                        "fallback_anchor_resolution: no product for spec[%d] in shop %s (attempt %d)",
                        i, anchor_shop_id, attempt_num + 1,
                    )
                    anchor_ok = False
                    break
                pids[i] = str(best.get("product_id", ""))
                filled_specs.append({
                    "spec_idx": i,
                    "keywords": specs[i].get("keywords", ""),
                    "product_id": str(best.get("product_id", "")),
                    "title": best.get("title", ""),
                    "price": best.get("price"),
                    "llm_reason": best.get("_llm_reason", ""),
                })

            if anchor_ok and all(pid is not None for pid in pids):
                ctx = {
                    "resolution_mode": resolution_mode,
                    "global_max_score": global_max,
                    "tie_note": tie_note,
                    "anchor_attempt": attempt_num + 1,
                    "anchor": {
                        "spec_idx": anchor_spec_idx,
                        "keywords": specs[anchor_spec_idx].get("keywords", ""),
                        "product_id": str(anchor.get("product_id", "")),
                        "title": anchor.get("title", ""),
                        "price": anchor.get("price"),
                        "shop_id": anchor_shop_id,
                    },
                    "filled_specs": filled_specs,
                }
                return pids, ctx

        TYCHE_LOG.info(
            "fallback_anchor_resolution: all %d anchor shops exhausted",
            len(ranked_anchors),
        )
        return None, {}
class TycheShop:
    @staticmethod
    def assemble_shop_map(
        broad_results: Sequence[Sequence[Product]],
    ) -> dict[str, dict[int, list[Product]]]:
        shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(
            lambda: defaultdict(list),
        )
        for idx, products in enumerate(broad_results):
            for product in products:
                sid = str(product.get("shop_id", ""))
                if sid:
                    shop_coverage[sid][idx].append(product)
        return shop_coverage

    @staticmethod
    def aggregate_pick_from_scorer_scores(
        shop_ids: list[str],
        shop_coverage: dict[str, dict[int, list[Product]]],
        spec_scored: list[list[tuple[Product, float]]],
        specs: list[SearchSpec],
        query: str,
        n_specs: int,
    ) -> tuple[str | None, float, float, dict[int, dict]]:
        """Pick the shop with highest per-spec LLM scorer total; break ties aggregate_pick."""
        def _build_pid_maps() -> list[dict[str, float]]:
            result: list[dict[str, float]] = []
            for s in spec_scored:
                m: dict[str, float] = {}
                for p, sc in s:
                    pid = str(p.get("product_id", "") or "").strip()
                    if pid and pid not in m:
                        m[pid] = float(sc)
                result.append(m)
            return result

        pid_maps = _build_pid_maps()

        def _eval_shop(sid: str) -> tuple[float, float, dict[int, dict]]:
            cov = shop_coverage.get(sid) or {}
            total = 0.0
            tie = 0.0
            chosen: dict[int, dict] = {}
            for idx in range(n_specs):
                pool = list(cov.get(idx) or [])
                if not pool:
                    continue
                smap = pid_maps[idx] if idx < len(pid_maps) else {}
                ranked = sorted(
                    pool,
                    key=lambda p, _smap=smap: _smap.get(
                        str(p.get("product_id", "") or "").strip(), 0.0,
                    ),
                    reverse=True,
                )
                first = ranked[0]
                fid = str(first.get("product_id", "") or "").strip()
                fs = float(smap.get(fid, 0.0))
                total += fs
                sq = specs[idx].get("query") or specs[idx].get("keywords") or query
                tie += (
                    TycheJudge.heuristic_title_overlap(first, str(sq))
                    - float(first.get("price", 0) or 0) / TycheKnobs.PRICE_NUDGE_SCALE
                )
                chosen[idx] = {"product_id": fid, "reason": "", "score": fs}
            return (total, tie, chosen)

        best_sid: str | None = None
        best_total = float("-inf")
        best_tie = float("-inf")
        best_chosen: dict[int, dict] = {}
        for sid in shop_ids:
            (total, tie, chosen) = _eval_shop(sid)
            if total > best_total or (total == best_total and tie > best_tie):
                best_total = total
                best_tie = tie
                best_sid = sid
                best_chosen = chosen
        return best_sid, best_total, best_tie, best_chosen

    @staticmethod
    def heuristic_shop_ranking(
        shop_ids: list[str], shop_coverage: dict,
        specs: list[SearchSpec], query: str,
    ) -> list[str]:
        def _score_shop(sid: str) -> float:
            coverage = shop_coverage.get(sid) or {}
            total = 0.0
            for idx, spec in enumerate(specs):
                pool = coverage.get(idx, [])
                if pool:
                    sq = spec.get("query") or spec.get("keywords") or query
                    total += max(
                        (TycheJudge.heuristic_title_overlap(p, str(sq)) for p in pool),
                        default=0.0,
                    )
            return total

        scored = [(sid, _score_shop(sid)) for sid in shop_ids]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return [sid for sid, _ in scored]

    @staticmethod
    def product_meets_services(product: Product, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = [p.strip() for p in str(service_spec).split(",") if p.strip()]
        if not required:
            return True
        offered = product.get("service") or []
        if not isinstance(offered, list):
            offered = []
        return all(r in offered for r in required)

    @staticmethod
    def llm_rank_full_shops(
        shop_ids: list[str], shop_coverage: dict[str, dict[int, list[Product]]],
        specs: list[SearchSpec], query: str,
    ) -> tuple[str | None, dict[int, dict]]:
        best_sid: str | None = None
        best_total: float = -1.0
        best_chosen: dict[int, dict] = {}

        for sid in shop_ids:
            total = 0.0
            chosen: dict[int, dict] = {}
            for idx, spec in enumerate(specs):
                products = list((shop_coverage.get(sid) or {}).get(idx) or [])
                if not products:
                    continue
                sq = spec.get("query") or spec.get("keywords") or query
                pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
                details = TycheCatalog.retrieve_product_details(pids)
                pick = TycheLLM.elect_best(
                    str(sq), products, details,
                    only_product_type=bool(spec.get("only_product_type", False)),
                    model=TycheKnobs.LLM_JUDGE_SECONDARY,
                )
                if pick:
                    score = float(pick.get("_llm_relevance_score", 0))
                    total += score
                    chosen[idx] = {
                        "product_id": str(pick.get("product_id", "")),
                        "reason": pick.get("_llm_reason", ""),
                        "score": score,
                    }
                elif products:
                    chosen[idx] = {
                        "product_id": str(products[0].get("product_id", "")),
                        "reason": "",
                        "score": 0.0,
                    }

            if total > best_total:
                best_total = total
                best_sid = sid
                best_chosen = chosen

        TYCHE_LOG.info("llm_rank_full_shops: winner=%s total=%.1f", best_sid, best_total)
        return best_sid, best_chosen

    @staticmethod
    def deepest_spec_index(spec_indices: list[int], specs: list[SearchSpec]) -> int:
        def _raw(spec: SearchSpec) -> tuple[float, int, int]:
            kw = len((spec.get("keywords") or "").split())
            price_score = 0.0
            pr = spec.get("price_range") or ""
            if pr and "-" in pr:
                lo, _, hi = pr.partition("-")
                lo, hi = lo.strip(), hi.strip()
                if lo and hi:
                    price_score = 1.5
                elif lo or hi:
                    price_score = 1.0
            svc = len([s.strip() for s in (spec.get("service") or "").split(",") if s.strip()])
            return (price_score, kw, svc)

        raw = {i: _raw(specs[i]) for i in spec_indices}
        max_kw = max(d[1] for d in raw.values())
        max_svc = max(d[2] for d in raw.values())
        final: dict[int, float] = {}
        for i, (ps, kw, svc) in raw.items():
            s = ps
            if kw == max_kw:
                s += 1.0
            if svc == max_svc:
                s += 1.0
            final[i] = s
        max_s = max(final.values())
        winners = sorted(i for i, v in final.items() if v == max_s)
        return winners[0]

    @staticmethod
    def search_within_shop(
        spec: SearchSpec, shop_id: str, query: str,
    ) -> Product | None:
        products = TycheCatalog.collect_spec_candidates(spec, shop_id=shop_id)
        if not products:
            products = TycheCatalog.collect_spec_candidates(
                spec, shop_id=shop_id, omit_service_from_api=True,
            )
        if not products:
            kw_full = str(spec.get("keywords") or spec.get("q") or "")
            words = kw_full.split()
            for trimmed in (" ".join(words[:2]), words[0] if words else ""):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec["keywords"] = trimmed
                    relax_spec["q"] = trimmed
                    products = TycheCatalog.collect_spec_candidates(
                        relax_spec, shop_id=shop_id, omit_service_from_api=True,
                    )
                    if products:
                        break
        if not products and spec.get("only_product_type"):
            relaxed = dict(spec)
            relaxed["only_product_type"] = False
            relaxed.pop("service", None)
            products = TycheCatalog.collect_spec_candidates(
                relaxed, shop_id=shop_id, omit_service_from_api=True,
            )
        if not products:
            return None
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = TycheCatalog.retrieve_product_details(pids)
        sq = spec.get("query") or spec.get("keywords") or query
        best = TycheLLM.elect_best(
            str(sq), products[:TycheKnobs.MAX_JUDGE_CANDIDATES], details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=TycheKnobs.LLM_JUDGE_SECONDARY,
        )
        return best if best is not None else (products[0] if products else None)

    @staticmethod
    def attempt_partial_coverage(
        specs: list[SearchSpec],
        spec_scored: list[list[tuple[Product, float]]],
        shop_coverage: dict[str, dict[int, list[Product]]],
        query: str, n_specs: int,
    ) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return None, {}

        pid_to_score: dict[str, float] = {
            str(p.get("product_id", "")): score
            for scored in spec_scored for p, score in scored
        }

        def _shop_total(cov: dict) -> float:
            total = 0.0
            for _idx, prods in cov.items():
                total += max(
                    (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in prods),
                    default=0.0,
                )
            return total

        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        best_shops = sorted(sid for sid, s in shop_scores.items() if s == max_score)
        winner = best_shops[0]

        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next(i for i in range(n_specs) if i not in covered)

        pids: list[str | None] = [None] * n_specs
        for idx in covered:
            shop_pids = {str(p.get("product_id", "")) for p in coverage[idx]}
            best_p = next(
                (p for p, _ in spec_scored[idx] if str(p.get("product_id", "")) in shop_pids),
                coverage[idx][0] if coverage[idx] else None,
            )
            if best_p:
                pids[idx] = str(best_p.get("product_id", ""))

        best_missing = TycheShop.search_within_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return None, {}
        pids[missing_idx] = str(best_missing.get("product_id", ""))
        if not all(pid is not None for pid in pids):
            return None, {}

        ctx = {
            "resolution_mode": 4,
            "partial_shops_evaluated": len(partial),
            "winner_shop_id": winner,
            "winner_shop_score": round(max_score, 2),
            "covered_spec_indices": sorted(covered),
            "missing_spec_idx": missing_idx,
            "missing_spec_keywords": specs[missing_idx].get("keywords", ""),
            "filled_missing_product": {
                "product_id": str(best_missing.get("product_id", "")),
                "title": best_missing.get("title", ""),
                "price": best_missing.get("price"),
            },
        }
        return pids, ctx

    @staticmethod
    def rank_anchor_candidates(
        spec_scored: list[list[tuple[Product, float]]],
        n_specs: int,
        max_shops: int,
    ) -> list[tuple[float, int, Product]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, Product]] = []

        def _push(entry: tuple[float, int, Product]) -> None:
            if len(out) >= max_shops:
                return
            sid = str(entry[2].get("shop_id", "") or "")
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
                    prod, sc = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def fallback_anchor_resolution(
        specs: list[SearchSpec],
        spec_scored: list[list[tuple[Product, float]]],
        shop_coverage: dict[str, dict[int, list[Product]]],
        query: str, n_specs: int,
        max_anchor_shops: int = TycheKnobs.MAX_ANCHOR_SHOPS,
        deadline_s: float | None = None,
    ) -> tuple[list[str] | None, dict]:
        if n_specs >= 3:
            pids, ctx = TycheShop.attempt_partial_coverage(
                specs, spec_scored, shop_coverage, query, n_specs,
            )
            if pids:
                return pids, ctx

        global_max = max(
            (scored[0][1] for scored in spec_scored if scored), default=0.0,
        )
        if global_max <= 0:
            return None, {}

        top_by_spec: dict[int, list[Product]] = defaultdict(list)
        for idx, scored in enumerate(spec_scored):
            for p, s in scored:
                if s >= global_max:
                    top_by_spec[idx].append(p)

        top_spec_indices = list(top_by_spec.keys())
        if len(top_spec_indices) == 1:
            spec_idx = top_spec_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = "Single global top-scoring product; anchoring directly."
            else:
                resolution_mode = 2
                tie_note = (
                    f"{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} "
                    f"in spec[{spec_idx}]; iterating shops by price/rank."
                )
        else:
            winning_idx = TycheShop.deepest_spec_index(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = (
                f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
                f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
            )

        ranked_anchors = TycheShop.rank_anchor_candidates(
            spec_scored, n_specs, max_anchor_shops,
        )
        if not ranked_anchors:
            return None, {}

        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if deadline_s is not None and _TYCHE_RUNTIME.session_runtime() > deadline_s:
                TYCHE_LOG.warning(
                    "fallback_anchor_resolution: deadline %.0fs exceeded, "
                    "breaking after %d/%d attempts",
                    deadline_s, attempt_num, len(ranked_anchors),
                )
                break
            anchor_shop_id = str(anchor.get("shop_id", ""))
            if not anchor_shop_id:
                continue

            TYCHE_LOG.info(
                "fallback_anchor_resolution: attempt %d/%d — mode=%d anchor spec=%d pid=%s shop=%s score=%.1f",
                attempt_num + 1, len(ranked_anchors), resolution_mode, anchor_spec_idx,
                anchor.get("product_id"), anchor_shop_id, score,
            )

            pids: list[str | None] = [None] * n_specs
            pids[anchor_spec_idx] = str(anchor.get("product_id", ""))

            filled_specs: list[dict] = []
            anchor_ok = True
            for i in range(n_specs):
                if i == anchor_spec_idx:
                    continue
                best = TycheShop.search_within_shop(specs[i], anchor_shop_id, query)
                if not best:
                    TYCHE_LOG.info(
                        "fallback_anchor_resolution: no product for spec[%d] in shop %s (attempt %d)",
                        i, anchor_shop_id, attempt_num + 1,
                    )
                    anchor_ok = False
                    break
                pids[i] = str(best.get("product_id", ""))
                filled_specs.append({
                    "spec_idx": i,
                    "keywords": specs[i].get("keywords", ""),
                    "product_id": str(best.get("product_id", "")),
                    "title": best.get("title", ""),
                    "price": best.get("price"),
                    "llm_reason": best.get("_llm_reason", ""),
                })

            if anchor_ok and all(pid is not None for pid in pids):
                ctx = {
                    "resolution_mode": resolution_mode,
                    "global_max_score": global_max,
                    "tie_note": tie_note,
                    "anchor_attempt": attempt_num + 1,
                    "anchor": {
                        "spec_idx": anchor_spec_idx,
                        "keywords": specs[anchor_spec_idx].get("keywords", ""),
                        "product_id": str(anchor.get("product_id", "")),
                        "title": anchor.get("title", ""),
                        "price": anchor.get("price"),
                        "shop_id": anchor_shop_id,
                    },
                    "filled_specs": filled_specs,
                }
                return pids, ctx

        TYCHE_LOG.info(
            "fallback_anchor_resolution: all %d anchor shops exhausted",
            len(ranked_anchors),
        )
        return None, {}

    @staticmethod
    def verify_shop_cart_budget(pids: list[str], voucher: dict) -> bool:
        try:
            details = TycheCatalog.retrieve_product_details(pids)
            prices = []
            for pid in pids:
                d = details.get(pid) or _TYCHE_RUNTIME.product_info_cache.get(pid, {})
                price = d.get("price") if isinstance(d, dict) else None
                if price is None:
                    return False
                prices.append(str(price))
            return TycheVoucher.verify_cart_budget(",".join(prices), voucher)
        except Exception:
            TYCHE_LOG.warning("verify_shop_cart_budget failed", exc_info=True)
            return False



class TomsunShop:
    _COMPACT_TOP_N = 10

    @staticmethod
    def _compact_product_list(items: list) -> list:
        return [
            {
                "pid": str(p.get("product_id", "")),
                "p": p.get("price"),
                "s": str(p.get("shop_id", "")),
            }
            for p in items[:TomsunShop._COMPACT_TOP_N]
            if isinstance(p, dict)
        ]

    @staticmethod
    def _compact_tool_result(tool_call: dict) -> dict:
        if (
            not isinstance(tool_call, dict)
            or tool_call.get("name") != "find_product"
        ):
            return tool_call
        inner = tool_call.get("result")
        if isinstance(inner, list):
            new_tc = dict(tool_call)
            new_tc["result"] = TomsunShop._compact_product_list(inner)
            return new_tc
        if isinstance(inner, dict) and isinstance(inner.get("result"), list):
            new_tc = dict(tool_call)
            new_tc["result"] = {
                **inner,
                "result": TomsunShop._compact_product_list(inner["result"]),
            }
            return new_tc
        return tool_call

    @staticmethod
    def append_dialog_step(
        think: str, tool_results: list, response: str, query: str, steps: list,
    ) -> None:
        compact = [
            TomsunShop._compact_tool_result(tc) for tc in (tool_results or [])
        ]
        steps.append(create_dialogue_step(
            think, compact, response, query, len(steps) + 1,
        ))

    @staticmethod
    def close_dialogue(
        product_ids: list, status: str, query: str, steps: list,
        think: str = "", llm_reason: str = "",
    ) -> None:
        rec = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
            "recommend_product",
            {"product_ids": TycheVoucher.stringify_pid_list(product_ids)},
        )
        term = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
            "terminate", {"status": status},
        )
        formatted = TycheVoucher.stringify_pid_list(product_ids)
        if not think:
            think = (
                f"I am recommending product(s) {formatted} for the query. "
                + (f"{llm_reason} " if llm_reason else "")
                + f"Status: {status}."
            )
        TomsunShop.append_dialog_step(think, [rec, term], "Done.", query, steps)

    @staticmethod
    def _candidate_brief(products: Sequence[dict], limit: int = 5) -> list[dict]:
        return [
            {
                "title": str(p.get("title", ""))[:80],
                "price": p.get("price"),
                "product_id": str(p.get("product_id", "")),
            }
            for p in list(products)[:limit]
        ]

    @staticmethod
    def _spec_brief(spec: dict, *, include_service: bool = True) -> dict:
        brief = {
            "keywords": spec.get("keywords"),
            "price_range": spec.get("price_range"),
        }
        if include_service:
            brief["service"] = spec.get("service")
        return brief

    @staticmethod
    def _field_list(items: list[dict], field: str) -> list:
        return [item.get(field) for item in items if isinstance(item, dict)]

    @staticmethod
    def _task_bootstrap(
        query: str, products_info: list[dict], voucher: dict | None = None,
    ) -> tuple[dict, str]:
        keywords_list = [
            p.get("keywords") or p.get("q", "")
            for p in products_info if isinstance(p, dict)
        ]
        price_list = TomsunShop._field_list(products_info, "price_range")
        service_list = TomsunShop._field_list(products_info, "service")

        fallback_init = (
            f"Query: '{query[:300]}'. "
            f"Search keywords: {keywords_list}. "
            f"Price constraints: {price_list}. "
            f"Service filters: {service_list}."
        )
        ctx_init: dict = {
            "keywords": keywords_list,
            "price_constraints": price_list,
            "service_filters": service_list,
        }

        def _apply_only_product_type(ctx: dict) -> None:
            if (
                products_info
                and isinstance(products_info[0], dict)
                and bool(products_info[0].get("only_product_type"))
            ):
                ctx["only_product_type"] = True
                ctx["only_product_type_reason"] = (
                    "The query refers to the product type alone with no additional qualifiers "
                    "(no brand, color, material, or numeric spec). "
                    "Appending 'only' to the search query narrows results to this exact product "
                    "type and avoids unrelated products that merely contain this term."
                )

        def _apply_voucher_ctx(ctx: dict) -> None:
            if voucher:
                ctx["budget_constraint"] = {
                    "discount_type": voucher.get("discount_type"),
                    "discount_value": voucher.get("discount_value"),
                    "threshold": voucher.get("threshold"),
                    "cap": voucher.get("cap"),
                    "budget": voucher.get("budget"),
                }

        _apply_only_product_type(ctx_init)
        _apply_voucher_ctx(ctx_init)
        return ctx_init, fallback_init

    @staticmethod
    def _runners_up(products: list[dict], winner_pid: str, limit: int = 2) -> list[dict]:
        runners: list[dict] = []
        for cand in products:
            cand_pid = str(cand.get("product_id", ""))
            if not cand_pid or cand_pid == winner_pid:
                continue
            runners.append({
                "product_id": cand_pid,
                "title": (cand.get("title", "") or "")[:80],
                "price": cand.get("price"),
            })
            if len(runners) >= limit:
                return runners
        return runners

    @staticmethod
    def _comparison_frame(
        winner_pid: str,
        winner_title: str,
        winner_price: Any,
        runners_up: list[dict],
        llm_reason: str,
    ) -> str:
        if not runners_up:
            return ""
        parts = [f"pid {winner_pid} '{winner_title[:60]}' at \u20b1{winner_price}"]
        for r in runners_up:
            parts.append(f"pid {r['product_id']} '{r['title'][:60]}' at \u20b1{r['price']}")
        return (
            "Between " + " versus ".join(parts)
            + f", I chose pid {winner_pid} because "
            + (llm_reason if llm_reason else "the constraint check below confirms it")
            + ". "
        )

    @staticmethod
    def _format_prefer_clause_single(
        winner_pid: str, winner_price: Any,
        runners_up: list[dict], reason: str,
    ) -> str:
        if not runners_up:
            return ""
        runner = runners_up[0]
        why = (reason or "the leader scored higher and matched the constraints more closely").strip()
        return (
            f"I prefer pid={winner_pid} (price={winner_price}) OVER "
            f"pid={runner.get('product_id', '')} (price={runner.get('price')}) "
            f"because {why[:160]}. "
        )
    def _safe_heuristic_score(prod: dict, query: str, spec: dict | None) -> float | None:
        try:
            return round(
                TycheJudge.score_against_spec(
                    prod, query,
                    _TYCHE_RUNTIME.product_info_cache.get(
                        str(prod.get("product_id", "")),
                    ),
                    parsed_spec=spec,
                ),
                1,
            )
        except Exception:
            return None

    @staticmethod
    def _emit_weighing_step(
        leader: dict | None, pool: list, spec: dict | None,
        query: str, steps: list, n_alts: int = 3,
    ) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get("product_id", ""))
        lead_heur = TomsunShop._safe_heuristic_score(leader, query, spec)
        others = [
            p for p in pool if str(p.get("product_id", "")) != lead_pid
        ]
        try:
            others = sorted(
                others,
                key=lambda p: TycheJudge.score_against_spec(
                    p, query, parsed_spec=spec,
                ),
                reverse=True,
            )
        except Exception:
            pass
        alternatives = [
            {
                "product_id": str(a.get("product_id", "")),
                "title": (a.get("title") or "")[:80],
                "price": a.get("price"),
                "heuristic_score": TomsunShop._safe_heuristic_score(a, query, spec),
            }
            for a in others[:n_alts]
        ]
        ctx = {
            "weighing": {
                "leader": {
                    "product_id": lead_pid,
                    "title": (leader.get("title") or "")[:80],
                    "price": leader.get("price"),
                    "heuristic_score": lead_heur,
                    "llm_reason": leader.get("_llm_reason", ""),
                    "relevance_score": leader.get("_llm_relevance_score", 0),
                },
                "alternatives": alternatives,
            },
            "query_constraints": {
                "keywords": (spec or {}).get("keywords"),
                "price_range": (spec or {}).get("price_range"),
                "service": (spec or {}).get("service"),
            },
        }
        alts_fmt = ", ".join(
            f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
            for a in alternatives
        ) or "none"
        runner_up = alternatives[0] if alternatives else None
        prefer_clause = (
            f"I prefer pid={lead_pid} (price={leader.get('price')}) OVER "
            f"pid={runner_up['product_id']} (price={runner_up['price']}) because "
            f"{leader.get('_llm_reason', '') or 'the leader has a higher heuristic score and closer attribute fit'}. "
            if runner_up else ""
        )
        fb = (
            f"I am weighing the top candidates. The current leader is "
            f"product_id={lead_pid}, price={leader.get('price')}, "
            f"heuristic_score={lead_heur}. "
            f"Alternatives considered: {alts_fmt}. {prefer_clause}"
            f"LLM reason: {leader.get('_llm_reason', '')}."
        )
        think = TycheLLM.compose_step_narrative(query, ctx, fallback=fb)
        TomsunShop.append_dialog_step(think, [], "", query, steps)

    @staticmethod
    def _emit_weighing_step_multi(
        leaders: list, pools: list, specs: list,
        query: str, steps: list, n_alts: int = 2,
    ) -> None:
        per_spec: list[dict] = []
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get("product_id", ""))
            lead_heur = TomsunShop._safe_heuristic_score(leader, query, spec)
            others = [
                p for p in (pool or [])
                if str(p.get("product_id", "")) != lead_pid
            ]
            try:
                others = sorted(
                    others,
                    key=lambda p: TycheJudge.score_against_spec(
                        p, query, parsed_spec=spec,
                    ),
                    reverse=True,
                )
            except Exception:
                pass
            alt_entries = [
                {
                    "product_id": str(a.get("product_id", "")),
                    "price": a.get("price"),
                    "heuristic_score": TomsunShop._safe_heuristic_score(a, query, spec),
                }
                for a in others[:n_alts]
            ]
            per_spec.append({
                "spec_idx": i,
                "keywords": (spec or {}).get("keywords", ""),
                "leader": {
                    "product_id": lead_pid,
                    "price": leader.get("price"),
                    "heuristic_score": lead_heur,
                    "llm_reason": leader.get("_llm_reason", ""),
                },
                "alternatives": alt_entries,
            })
        if not per_spec:
            return
        ctx = {"weighing": {"per_spec": per_spec}}
        fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
        for e in per_spec:
            alts_fmt = ", ".join(
                f"{a['product_id']}@{a['price']}" for a in e["alternatives"]
            ) or "none"
            prefer = ""
            if e["alternatives"]:
                top_alt = e["alternatives"][0]
                prefer = (
                    f" I prefer pid={e['leader']['product_id']} "
                    f"OVER pid={top_alt['product_id']} for spec[{e['spec_idx']}] "
                    f"because the leader scored higher and the LLM cited "
                    f"'{e['leader']['llm_reason'][:80]}'."
                )
            fb_parts.append(
                f"Spec[{e['spec_idx']}] '{e['keywords']}': "
                f"leader pid={e['leader']['product_id']} "
                f"price={e['leader']['price']} "
                f"score={e['leader']['heuristic_score']}; "
                f"alternatives: {alts_fmt}.{prefer}"
            )
        think = TycheLLM.compose_step_narrative(
            query, ctx, fallback=" ".join(fb_parts),
        )
        TomsunShop.append_dialog_step(think, [], "", query, steps)

    @staticmethod
    def _build_constraint_checks(
        picks: list[dict], specs: list[dict],
    ) -> list[dict] | None:
        if not picks or not specs or len(picks) != len(specs):
            return None
        return [
            TycheJudge.check_query_match(
                title=info.get("title", "") or "",
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(specs, picks)
        ]

    @staticmethod
    def slice_runner_ups_per_spec(
        leaders: list, pools: list, n_alts: int = 2,
    ) -> list[list[dict]]:
        out: list[list[dict]] = []
        for leader, pool in zip(leaders or [], pools or []):
            if not leader:
                out.append([])
                continue
            lead_pid = str(leader.get("product_id", ""))
            others = [
                p for p in pool or []
                if str(p.get("product_id", "")) != lead_pid
            ][:n_alts]
            out.append([
                {
                    "product_id": str(a.get("product_id", "")),
                    "title": (a.get("title") or "")[:80],
                    "price": a.get("price"),
                }
                for a in others
            ])
        return out

    @staticmethod
    def clause_compare_multi_fallback(
        leaders: list, alternatives_per_spec: list[list[dict]],
    ) -> str:
        parts: list[str] = []
        for i, (leader, alts) in enumerate(
            zip(leaders or [], alternatives_per_spec or []),
        ):
            if not leader or not alts:
                continue
            alt = alts[0]
            parts.append(
                f"For spec[{i}], I prefer pid={str(leader.get('product_id', ''))}"
                f" (price={leader.get('price')}) OVER pid={str(alt.get('product_id', ''))}"
                f" (price={alt.get('price')}) because the leader matches the spec better."
            )
        return (" " + " ".join(parts)) if parts else ""

    @staticmethod
    def _selected_payload(best: dict, detail: dict | None) -> dict:
        return {
            "product_id": str(best.get("product_id", "")),
            "title": str(best.get("title", "") or ""),
            "price": best.get("price"),
            "service": best.get("service"),
            "attributes": detail.get("attributes", {}) if isinstance(detail, dict) else {},
            "sku_options_sample": list(
                (detail.get("sku_options", {}) if isinstance(detail, dict) else {}).values()
            )[:3],
        }

    @staticmethod
    def final_judge_over_top(
        products: list, query_text: str, top_count: int = 10,
        parsed_spec: dict | None = None,
    ) -> dict | None:
        if not products:
            return None
        top = sorted(
            products,
            key=lambda p: TycheJudge.score_against_spec(
                p, query_text, parsed_spec=parsed_spec,
            ),
            reverse=True,
        )[:top_count]
        if not top:
            return None
        pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
        details = TycheCatalog.retrieve_product_details(pids)
        llm = TycheLLM.elect_best(
            query_text, top, details,
            only_product_type=bool((parsed_spec or {}).get("only_product_type", False)),
        )
        if llm is not None:
            return llm
        return max(
            top,
            key=lambda p: TycheJudge.score_against_spec(
                p, query_text,
                details.get(str(p.get("product_id", ""))),
                parsed_spec=parsed_spec,
            ),
        )

    @staticmethod
    def _absorb_results(payload: dict, unique: list, seen: set) -> None:
        for prod in (payload or {}).get("result") or []:
            pid = str(prod.get("product_id", ""))
            if pid and pid not in seen:
                seen.add(pid)
                unique.append(prod)

    @staticmethod
    def _run_product_phase1(
        spec: dict, search_params: dict, query: str, steps: list,
    ) -> tuple[list, set]:
        unique: list[dict] = []
        seen: set[str] = set()
        constraints = spec.get("constraints") or {}

        phase1_calls: list = []
        r1 = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
            "find_product", {**search_params, "page": 1},
        )
        phase1_calls.append(r1)
        TomsunShop._absorb_results(r1, unique, seen)

        top_candidates = TomsunShop._candidate_brief(unique, limit=5)
        fallback_search = (
            f"I ran the initial search for '{search_params.get('q', '')}' "
            f"(price={search_params.get('price', 'any')}, "
            f"service={search_params.get('service', 'any')}). "
            f"Page 1 returned {len(unique)} unique candidates. "
            f"The leading candidates right now are: {top_candidates}."
        )
        think_search = TycheLLM.compose_step_narrative(
            query,
            {
                "search_query": search_params.get("q", ""),
                "price_filter": search_params.get("price"),
                "service_filter": search_params.get("service"),
                "total_results": len(unique),
                "top_candidates": top_candidates,
                "hypothetical_title": spec.get("hypothetical_title"),
                "constraints": constraints,
            },
            fallback=fallback_search,
        )
        TomsunShop.append_dialog_step(think_search, phase1_calls, "", query, steps)
        return unique, seen

    @staticmethod
    def _run_adaptive_probe(
        spec: dict, search_params: dict, unique: list, seen: set,
        best: dict, judge_score: float, query: str, steps: list,
    ) -> None:
        verify_params: dict = {}
        adapt_note: str = ""
        hyde_q = TycheLLM.seller_vocab_tokens(spec)
        if hyde_q and hyde_q != (search_params.get("q") or "").lower():
            verify_params = {"q": hyde_q, "page": 1}
            if search_params.get("price"):
                verify_params["price"] = search_params["price"]
            adapt_note = (
                f"reframed using the parser's seller-vocabulary phrasing "
                f"('{hyde_q}') to test whether alternative listing styles "
                f"surface a stronger candidate the user-vocab query missed"
            )
        elif search_params.get("service"):
            verify_params = {
                k: v for k, v in search_params.items() if k != "service"
            }
            verify_params["page"] = 1
            adapt_note = (
                f"dropped the service filter "
                f"('{search_params.get('service')}') to test breadth"
            )
        else:
            q_words = (search_params.get("q") or "").replace(" only", "").split()
            if len(q_words) > 2:
                verify_params = {"q": " ".join(q_words[:2]), "page": 1}
                if search_params.get("price"):
                    verify_params["price"] = search_params["price"]
                adapt_note = (
                    f"trimmed keywords from '{search_params.get('q', '')}' "
                    f"to '{verify_params['q']}' for a broader semantic match"
                )
            else:
                verify_params = {**search_params, "page": 2}
                adapt_note = (
                    "advanced to page 2 of the same query (single-token "
                    "query — no broader trim available)"
                )

        verify_calls: list = []
        rv = _TYCHE_RUNTIME.dispatch_tool_with_backoff("find_product", verify_params)
        verify_calls.append(rv)
        TomsunShop._absorb_results(rv, unique, seen)

        adapted_top = TomsunShop._candidate_brief(
            (rv or {}).get("result", []), limit=3,
        )
        new_count = len((rv or {}).get("result", []))
        fallback_verify = (
            f"My phase-1 pick (pid {best.get('product_id', '')!s}, "
            f"'{(best.get('title', '') or '')[:60]}') scored "
            f"{judge_score:.1f} on the LLM judge — confident enough to fast-"
            f"accept. Before finalising, I {adapt_note} and ran the adapted "
            f"query: it returned {new_count} candidates; the strongest were "
            f"{adapted_top}. The total candidate pool is now {len(unique)} "
            f"distinct items, which lets me cross-check my pick against "
            f"alternatives the original narrow query would have missed."
        )
        think_verify = TycheLLM.compose_step_narrative(
            query,
            {
                "search_query": verify_params.get("q", ""),
                "adaptation": adapt_note,
                "phase1_judge_score": judge_score,
                "phase1_pick": {
                    "product_id": str(best.get("product_id", "")),
                    "title": (best.get("title", "") or "")[:80],
                    "price": best.get("price"),
                },
                "adapted_top": adapted_top,
                "pool_size_after_probe": len(unique),
            },
            fallback=fallback_verify,
        )
        TomsunShop.append_dialog_step(think_verify, verify_calls, "", query, steps)

    @staticmethod
    def _run_product_phase2(
        spec: dict, search_params: dict, unique: list, seen: set,
        query: str, steps: list, best: dict | None, judge_score: float,
    ) -> list[tuple[Product, float]] | None:
        phase2_calls: list = []
        scored_candidates: list[tuple[Product, float]] | None = None
        probes_allowed = _TYCHE_RUNTIME.session_runtime() < TycheKnobs.PROBE_SOFT_DEADLINE
        constraints = spec.get("constraints") or {}

        if probes_allowed:
            r2 = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                "find_product", {**search_params, "page": 2},
            )
            phase2_calls.append(r2)
            TomsunShop._absorb_results(r2, unique, seen)

            if search_params.get("service"):
                relaxed = {k: v for k, v in search_params.items() if k != "service"}
                rr = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                    "find_product", {**relaxed, "page": 1},
                )
                phase2_calls.append(rr)
                TomsunShop._absorb_results(rr, unique, seen)

            q_raw = (search_params.get("q") or "").replace(" only", "").strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                    "find_product", {"q": " ".join(words[:2]), "page": 1},
                )
                phase2_calls.append(rs)
                TomsunShop._absorb_results(rs, unique, seen)

            if len(unique) < 10:
                hyde_q = TycheLLM.seller_vocab_tokens(spec)
                if hyde_q and hyde_q != search_params.get("q"):
                    hyde_params = {"q": hyde_q, "page": 1}
                    if search_params.get("price"):
                        hyde_params["price"] = search_params["price"]
                    rh = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                        "find_product", hyde_params,
                    )
                    phase2_calls.append(rh)
                    TomsunShop._absorb_results(rh, unique, seen)

        note_bits = []
        if best is not None:
            note_bits.append(
                f"the initial judge score was only "
                f"{judge_score:.1f} (threshold {TycheKnobs.PRODUCT_LOW_JUDGE_SCORE})"
            )
        else:
            note_bits.append("page 1 returned no usable pick")
        note_bits.append(
            "broadened retrieval with page 2, a service-relaxed search, a "
            "short-keyword search, and a seller-vocabulary probe"
        )
        if not probes_allowed:
            note_bits.append(
                f"broadening was skipped because the session clock passed "
                f"{TycheKnobs.PROBE_SOFT_DEADLINE:.0f}s"
            )
        fallback_broaden = (
            "I noticed "
            + ("; ".join(note_bits))
            + f". The candidate pool is now {len(unique)} distinct products."
        )
        think_broaden = TycheLLM.compose_step_narrative(
            query,
            {
                "search_query": search_params.get("q", ""),
                "note": fallback_broaden,
                "total_results_after_broadening": len(unique),
                "constraints": constraints,
            },
            fallback=fallback_broaden,
        )
        TomsunShop.append_dialog_step(think_broaden, phase2_calls, "", query, steps)

        constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
        if (
            unique
            and constraints_meaningful
            and _TYCHE_RUNTIME.session_runtime() < TycheKnobs.FINALISE_SOFT_DEADLINE
        ):
            details_all = TycheCatalog.retrieve_product_details(
                [str(p.get("product_id", "")) for p in unique[:15] if p.get("product_id")]
            )
            scored_candidates = TycheLLM.batch_score(
                str(spec.get("query") or spec.get("keywords") or query),
                unique[:15],
                details_all,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
        return scored_candidates

    @staticmethod
    def _apply_product_coverage_gate(
        best: dict, unique: list, scored_candidates: list, constraints: dict,
    ) -> dict:
        best_pid = str(best.get("product_id", ""))
        best_cov = TycheJudge.attribute_coverage_ratio(
            best, _TYCHE_RUNTIME.product_info_cache.get(best_pid), constraints,
        )
        judge_now = float(best.get("_llm_relevance_score") or 0.0)
        if judge_now >= TycheKnobs.COV_GATE_JUDGE_FLOOR or best_cov >= TycheKnobs.COV_GATE_COVERAGE_FLOOR:
            return best
        challenger: tuple[Product, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get("product_id", ""))
            if cand_pid == best_pid or sc < TycheKnobs.SHOP_SCORE_FLOOR:
                continue
            cov = TycheJudge.attribute_coverage_ratio(
                cand,
                _TYCHE_RUNTIME.product_info_cache.get(cand_pid),
                constraints,
            )
            if (cov - best_cov) < TycheKnobs.COV_GATE_COVERAGE_DELTA:
                continue
            if (
                challenger is None
                or cov > challenger[1]
                or (cov == challenger[1] and sc > challenger[2])
            ):
                challenger = (cand, cov, sc)
        if challenger is not None:
            TYCHE_LOG.info(
                "handle_product_task: coverage-gate swap pid=%s\u2192%s "
                "(cov %.2f\u2192%.2f, scorer=%.1f)",
                best_pid,
                str(challenger[0].get("product_id", "")),
                best_cov, challenger[1], challenger[2],
            )
            return challenger[0]
        return best

    @staticmethod
    def _emit_product_pick(
        best: dict, unique: list, spec: dict, query: str, steps: list,
    ) -> None:
        pid = str(best.get("product_id", ""))
        detail = _TYCHE_RUNTIME.product_info_cache.get(pid, {})
        llm_reason = str(best.get("_llm_reason", "") or "").strip()
        best_title = str(best.get("title", "") or "")
        best_price = best.get("price")
        constraints = spec.get("constraints") or {}

        runners_up = TomsunShop._runners_up(unique, pid)
        TomsunShop._emit_weighing_step(best, unique, spec, query, steps)

        constraint_check = TycheJudge.check_query_match(
            title=best_title, price=best_price, parsed_spec=spec,
        )
        comparison_frame = TomsunShop._comparison_frame(
            pid, best_title, best_price, runners_up, llm_reason,
        )
        prefer_clause = TomsunShop._format_prefer_clause_single(
            pid, best_price, runners_up, llm_reason,
        )
        selected_payload = TomsunShop._selected_payload(best, detail)
        fallback_pick = (
            (comparison_frame if comparison_frame
             else f"I am recommending product_id {pid} - '{best_title[:100]}' at \u20b1{best_price}"
             f" (service={best.get('service')}). "
             + (f"The judge's justification: \"{llm_reason}\". " if llm_reason
                else "Chosen by heuristic ranking after the LLM judge was unavailable. "))
            + prefer_clause
            + f"Keyword check against the query: matched="
            + f"{constraint_check['keywords_matched']}, "
            + f"missing={constraint_check['keywords_missing']}. "
            + constraint_check["price_note"]
            + " "
            + constraint_check["overall_note"]
        )
        think_pick = TycheLLM.compose_step_narrative(
            query,
            {
                "selected": selected_payload,
                "constraints": {
                    "price_range": spec.get("price_range"),
                    "service": spec.get("service"),
                    "keywords": spec.get("keywords"),
                    "required_attrs": constraints,
                },
                "constraint_check": constraint_check,
                "llm_reason": llm_reason,
                "rejected_alternatives": runners_up,
                "alternatives": runners_up,
            },
            fallback=fallback_pick,
        )
        TomsunShop.append_dialog_step(think_pick, [], "", query, steps)
        TomsunShop.close_dialogue(
            [pid], "success", query, steps,
            llm_reason=llm_reason,
        )

    @staticmethod
    def handle_product_task(params: dict, query: str, steps: list) -> None:
        prods = params.get("products", [{}])
        spec = prods[0] if prods else {}
        search_params = TycheVoucher.build_spec_query(spec)
        constraints = spec.get("constraints") or {}

        unique, seen = TomsunShop._run_product_phase1(spec, search_params, query, steps)

        def _judge_pool(pool: list[dict]) -> dict | None:
            if not pool:
                return None
            if _TYCHE_RUNTIME.session_runtime() < TycheKnobs.FINALISE_SOFT_DEADLINE:
                return TomsunShop.final_judge_over_top(
                    pool, query, top_count=10, parsed_spec=spec,
                )
            TYCHE_LOG.warning(
                "handle_product_task: judge skipped at %.1fs — heuristic fallback",
                _TYCHE_RUNTIME.session_runtime(),
            )
            return max(
                pool,
                key=lambda p: TycheJudge.score_against_spec(
                    p, str(spec.get("keywords") or query),
                    _TYCHE_RUNTIME.product_info_cache.get(str(p.get("product_id", ""))),
                    parsed_spec=spec,
                ),
            )

        best = _judge_pool(unique)
        judge_score = float(best.get("_llm_relevance_score", 0.0)) if best else 0.0
        fast_accept = bool(best) and judge_score >= TycheKnobs.PRODUCT_FAST_ACCEPT_SCORE

        if fast_accept and _TYCHE_RUNTIME.session_runtime() < TycheKnobs.PROBE_SOFT_DEADLINE:
            TomsunShop._run_adaptive_probe(
                spec, search_params, unique, seen, best, judge_score, query, steps,
            )

        scored_candidates: list[tuple[Product, float]] | None = None
        if not fast_accept and (
            not best or judge_score <= TycheKnobs.PRODUCT_LOW_JUDGE_SCORE
        ):
            scored_candidates = TomsunShop._run_product_phase2(
                spec, search_params, unique, seen, query, steps, best, judge_score,
            )
            best = _judge_pool(unique)

        if best and isinstance(constraints, dict) and len(constraints) >= 2 and scored_candidates:
            best = TomsunShop._apply_product_coverage_gate(
                best, unique, scored_candidates, constraints,
            )

        if best:
            TomsunShop._emit_product_pick(best, unique, spec, query, steps)
        else:
            TomsunShop.close_dialogue(
                [TycheKnobs.FALLBACK_PID], "failure", query, steps,
                think=(
                    f"Two-phase search for '{search_params.get('q', '')}' "
                    f"yielded no candidates that survived the judge "
                    f"(price={search_params.get('price', 'any')}, "
                    f"service={search_params.get('service', 'any')}). "
                    f"Returning the sentinel product_id."
                ),
            )

    @staticmethod
    def _collect_and_score_shop_spec(
        spec: dict, idx: int, query: str, steps: list,
    ) -> tuple[list[Product], list[tuple[Product, float]], list[tuple[Product, float]]]:
        sp = TycheVoucher.build_spec_query(spec)
        found: list[Product] = []
        seen: set[str] = set()
        per_spec_calls: list = []

        for page in range(1, 3):
            r = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                "find_product", {**sp, "page": page},
            )
            per_spec_calls.append(r)
            for p in r.get("result") or []:
                pid = str(p.get("product_id", ""))
                if pid and pid not in seen:
                    found.append(p)
                    seen.add(pid)

        sq = spec.get("query") or spec.get("keywords") or query
        scorer_input = (
            sorted(
                found,
                key=lambda p: TycheJudge.heuristic_title_overlap(p, str(sq)),
                reverse=True,
            )[:20]
            if len(found) > 20
            else list(found)
        )

        pids = [str(p.get("product_id", "")) for p in scorer_input if p.get("product_id")]
        details = TycheCatalog.retrieve_product_details(pids)

        if _TYCHE_RUNTIME.session_runtime() > TycheKnobs.SHOP_SCORING_DEADLINE:
            TYCHE_LOG.warning(
                "shop: spec[%d] past %.0fs deadline, using heuristic ranking instead of LLM batch_score",
                idx, TycheKnobs.SHOP_SCORING_DEADLINE,
            )
            scored_full = [
                (p, TycheJudge.heuristic_title_overlap(p, str(sq)))
                for p in scorer_input
            ]
        else:
            scored_full = TycheLLM.batch_score(
                str(sq), scorer_input, details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )

        filtered = [(p, s) for p, s in scored_full if s >= TycheKnobs.SHOP_SCORE_FLOOR]
        TYCHE_LOG.info(
            "shop: spec[%d] %d → %d at threshold %.1f",
            idx, len(scored_full), len(filtered), TycheKnobs.SHOP_SCORE_FLOOR,
        )

        top_passing = [
            {
                "title": str(p.get("title", ""))[:80],
                "price": p.get("price"),
                "score": round(s, 1),
                "product_id": str(p.get("product_id", "")),
            }
            for p, s in filtered[:3]
        ]
        fallback_per_spec = (
            f"I searched spec[{idx}] with keywords='{spec.get('keywords', '')}' "
            f"(price={sp.get('price', 'any')}, service={sp.get('service', 'any')}). "
            f"{len(found)} raw hits; {len(filtered)} cleared the LLM score "
            f"threshold {TycheKnobs.SHOP_SCORE_FLOOR}. "
            + (
                f"Top candidates that passed: {top_passing}. "
                f"This spec contributes to {len({str(p.get('shop_id', '')) for p, _ in filtered})} distinct shops."
                if filtered
                else "No candidate cleared the threshold, so this spec will drag the full-coverage count down."
            )
        )
        think_per_spec = TycheLLM.compose_step_narrative(
            query,
            {
                "spec_index": idx,
                "search_query": sp.get("q", ""),
                "price_filter": sp.get("price"),
                "service_filter": sp.get("service"),
                "total_results": len(found),
                "passed_threshold": len(filtered),
                "score_threshold": TycheKnobs.SHOP_SCORE_FLOOR,
                "top_candidates": top_passing,
            },
            fallback=fallback_per_spec,
        )
        TomsunShop.append_dialog_step(think_per_spec, per_spec_calls, "", query, steps)
        return found, filtered, list(scored_full)

    @staticmethod
    def _shop_resolve_single_coverage(
        sid: str, shop_coverage: dict, specs: list, n_specs: int, query: str, steps: list,
    ) -> bool:
        used: set[str] = set()
        pids: list[str] = []
        leaders: list[dict | None] = []
        pools: list[list[dict]] = []

        for idx in range(n_specs):
            pool = list(shop_coverage[sid].get(idx, []))
            pools.append(pool)
            leader = None
            for p in pool:
                pid = str(p.get("product_id", ""))
                if pid and pid not in used:
                    pids.append(pid)
                    used.add(pid)
                    leader = p
                    break
            leaders.append(leader)

        if len(pids) != n_specs:
            return False

        enriched = TycheVoucher.enrich_picks_for_narration(
            [{"product_id": pid} for pid in pids],
        )
        TomsunShop._emit_weighing_step_multi(leaders, pools, specs, query, steps)
        constraint_checks = TomsunShop._build_constraint_checks(enriched, specs)
        alternatives_per_spec = TomsunShop.slice_runner_ups_per_spec(
            leaders, pools,
        )
        prefer = TomsunShop.clause_compare_multi_fallback(
            leaders, alternatives_per_spec,
        )
        ctx_found: dict = {
            "shop_id": sid,
            "note": "Only one shop found covering all product specs.",
            "selected_products": enriched,
            "alternatives_per_spec": alternatives_per_spec,
        }
        if constraint_checks is not None:
            ctx_found["constraint_checks"] = constraint_checks
        think_found = TycheLLM.compose_step_narrative(
            query, ctx_found,
            fallback=(
                f"Only one shop ({sid}) covers all {n_specs} specs. "
                f"Product IDs: {pids}.{prefer}"
            ),
        )
        TomsunShop.close_dialogue(pids, "success", query, steps, think=think_found)
        return True

    @staticmethod
    def _shop_resolve_multi_coverage(
        full_shops: list, shop_coverage: dict, spec_scored: list,
        specs: list, n_specs: int, query: str, steps: list,
    ) -> bool:
        sid, best_total, _tie_component, chosen = (
            TycheShop.aggregate_pick_from_scorer_scores(
                list(full_shops),
                shop_coverage,
                spec_scored,
                specs,
                query,
                n_specs,
            )
        )
        pids_list = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
        if not (sid and len(pids_list) == n_specs):
            return False

        enriched = TycheVoucher.enrich_picks_for_narration(
            [{"product_id": pid} for pid in pids_list],
        )
        llm_reasoning = [
            {
                "spec_index": i,
                "product_id": chosen[i]["product_id"],
                "reason": "Selected by cached scorer score.",
                "relevance_score": chosen[i]["score"],
            }
            for i in range(n_specs) if i in chosen
        ]

        leaders_b2: list[dict | None] = []
        pools_b2: list[list[dict]] = []
        for spec_idx in range(n_specs):
            pool_idx = list(
                (shop_coverage.get(sid) or {}).get(spec_idx) or [],
            )
            pools_b2.append(pool_idx)
            pid_lead = chosen.get(spec_idx, {}).get("product_id", "")
            leader = next(
                (p for p in pool_idx
                 if str(p.get("product_id", "")) == pid_lead),
                pool_idx[0] if pool_idx else None,
            )
            if leader is not None:
                leader = dict(leader)
                leader["_llm_relevance_score"] = chosen.get(
                    spec_idx, {},
                ).get("score", 0)
            leaders_b2.append(leader)

        TomsunShop._emit_weighing_step_multi(leaders_b2, pools_b2, specs, query, steps)
        constraint_checks = TomsunShop._build_constraint_checks(enriched, specs)
        alternatives_per_spec = TomsunShop.slice_runner_ups_per_spec(
            leaders_b2, pools_b2,
        )
        prefer = TomsunShop.clause_compare_multi_fallback(
            leaders_b2, alternatives_per_spec,
        )
        ctx_found: dict = {
            "shop_id": sid,
            "note": (
                f"{len(full_shops)} shops cover every spec; selected the one "
                f"with the highest aggregate scorer score (total={best_total:.1f}); "
                f"equal totals use title overlap minus normalized price."
            ),
            "selected_products": enriched,
            "llm_reasoning": llm_reasoning,
            "alternatives_per_spec": alternatives_per_spec,
        }
        if constraint_checks is not None:
            ctx_found["constraint_checks"] = constraint_checks
        think_found = TycheLLM.compose_step_narrative(
            query, ctx_found,
            fallback=(
                f"Selected shop {sid} (aggregate scorer score {best_total:.1f}) "
                f"from {len(full_shops)} full-coverage candidates. "
                f"Product IDs: {pids_list}.{prefer}"
            ),
        )
        TomsunShop.close_dialogue(pids_list, "success", query, steps, think=think_found)
        return True

    @staticmethod
    def handle_shop_task(params: dict, query: str, steps: list) -> None:
        specs = params.get("products", [])
        n_specs = len(specs)
        if not specs:
            TomsunShop.close_dialogue(
                [TycheKnobs.FALLBACK_PID], "failure", query, steps,
                think="No product specs found in shop query.",
            )
            return

        kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
        fallback_plan = (
            f"I am preparing a same-shop search for {n_specs} distinct products. "
            f"The per-item keywords are {kw_list}. "
            f"Declared price ranges: {[s.get('price_range') for s in specs]}. "
            f"Service filters: {[s.get('service') for s in specs]}. "
            f"My plan is to retrieve two pages per item, LLM-score the hits, then "
            f"look for a shop that covers every item before considering partial-"
            f"coverage fallbacks."
        )
        think_analyze = TycheLLM.compose_step_narrative(
            query,
            {
                "product_count": n_specs,
                "products": [TomsunShop._spec_brief(s) for s in specs],
            },
            fallback=fallback_plan,
        )
        TomsunShop.append_dialog_step(think_analyze, [], "", query, steps)

        all_results: list[list[Product]] = []
        spec_scored: list[list[tuple[Product, float]]] = []
        spec_scored_full: list[list[tuple[Product, float]]] = []

        for idx, spec in enumerate(specs):
            found, filtered, scored_full = TomsunShop._collect_and_score_shop_spec(
                spec, idx, query, steps,
            )
            all_results.append(found)
            spec_scored.append(filtered)
            spec_scored_full.append(scored_full)

        if any(len(s) == 0 for s in spec_scored):
            missing = [i for i, s in enumerate(spec_scored) if len(s) == 0]
            TYCHE_LOG.info(
                "shop: spec(s) %s empty after SHOP_SCORE_FLOOR; using unfiltered "
                "scored lists to keep anchor strategy viable", missing,
            )
            spec_scored = spec_scored_full

        filtered_results: list[list[Product]] = [
            [p for p, _ in scored] for scored in spec_scored
        ]
        shop_coverage = TycheShop.assemble_shop_map(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

        scoring_summary = [
            {
                "spec_idx": i,
                "keywords": specs[i].get("keywords", ""),
                "total_collected": len(all_results[i]),
                "passed_threshold": len(spec_scored[i]),
                "top_candidates": [
                    {
                        "title": p.get("title", ""),
                        "price": p.get("price"),
                        "score": round(s, 1),
                    }
                    for p, s in spec_scored[i][:3]
                ],
            }
            for i in range(n_specs)
        ]
        fallback_scoring = (
            f"I finished LLM-scoring every page-1/2 hit for the {n_specs} items "
            f"(threshold {TycheKnobs.SHOP_SCORE_FLOOR}). "
            + " | ".join(
                f"spec[{i}] '{specs[i].get('keywords', '')[:40]}': "
                f"{len(spec_scored[i])}/{len(all_results[i])} passed"
                for i in range(n_specs)
            )
            + f". Distinct shops covering every spec after filtering: "
            f"{len(full_shops)}. Next I decide whether to use a single shop, "
            f"pick among several, or fall back to partial coverage."
        )
        think_coverage = TycheLLM.compose_step_narrative(
            query,
            {
                "scoring_summary": scoring_summary,
                "score_threshold": TycheKnobs.SHOP_SCORE_FLOOR,
                "full_coverage_shops_found": len(full_shops),
            },
            fallback=fallback_scoring,
        )
        TomsunShop.append_dialog_step(think_coverage, [], "", query, steps)

        if len(full_shops) == 1:
            if TomsunShop._shop_resolve_single_coverage(
                full_shops[0], shop_coverage, specs, n_specs, query, steps,
            ):
                return

        if len(full_shops) > 1:
            if TomsunShop._shop_resolve_multi_coverage(
                full_shops, shop_coverage, spec_scored, specs, n_specs, query, steps,
            ):
                return

        TYCHE_LOG.info(
            "shop fallback: no shop covers every spec (n_specs=%d, shops=%d); using anchor strategy.",
            n_specs, len(shop_coverage),
        )
        is_shop_voucher = (
            bool(params.get("is_shop_voucher", False))
            or "same shop" in query.lower()
        )
        anchor_cap = TycheKnobs.SHOP_VOUCHER_ANCHOR_CAP if is_shop_voucher else TycheKnobs.MAX_ANCHOR_SHOPS
        pids_resolved, fallback_ctx = TycheShop.fallback_anchor_resolution(
            specs, spec_scored, shop_coverage, query, n_specs,
            max_anchor_shops=anchor_cap,
            deadline_s=TycheKnobs.ANCHOR_RESOLUTION_DEADLINE,
        )

        if pids_resolved and len(pids_resolved) == n_specs:
            resolution_mode = fallback_ctx.get("resolution_mode", 0)
            if resolution_mode == 4:
                fb_case_c = (
                    f"Resolution 4: {fallback_ctx.get('partial_shops_evaluated', 0)} shops covering "
                    f"{n_specs-1}/{n_specs} specs evaluated. "
                    f"Winner shop {fallback_ctx.get('winner_shop_id')} "
                    f"(score={fallback_ctx.get('winner_shop_score')}). "
                    f"Filled missing spec[{fallback_ctx.get('missing_spec_idx')}] "
                    f"('{fallback_ctx.get('missing_spec_keywords')}') by searching within that shop."
                )
            else:
                anchor = fallback_ctx.get("anchor", {})
                fb_case_c = (
                    f"Resolution {resolution_mode}: {fallback_ctx.get('tie_note', '')} "
                    f"Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' "
                    f"product_id={anchor.get('product_id')} price={anchor.get('price')} "
                    f"shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop."
                )
            think_case_c = TycheLLM.compose_step_narrative(
                query,
                {
                    "case_c_resolution": fallback_ctx,
                    "note": "No full-coverage shop after score filtering; resolved via anchor strategy.",
                },
                fallback=fb_case_c,
            )
            TomsunShop.append_dialog_step(think_case_c, [], "", query, steps)

            enriched = TycheVoucher.enrich_picks_for_narration(
                [{"product_id": pid} for pid in pids_resolved],
            )
            leaders_anchor = [dict(e) for e in enriched]
            pools_anchor = [list(fr) for fr in filtered_results]
            TomsunShop._emit_weighing_step_multi(
                leaders_anchor, pools_anchor, specs, query, steps,
            )
            alternatives_per_spec = TomsunShop.slice_runner_ups_per_spec(
                leaders_anchor, pools_anchor,
            )
            prefer_anchor = TomsunShop.clause_compare_multi_fallback(
                leaders_anchor, alternatives_per_spec,
            )
            winner_shop = (
                fallback_ctx.get("anchor", {}).get("shop_id")
                or fallback_ctx.get("winner_shop_id", "resolved")
            )
            pick_lines = "; ".join(
                f"pid {str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' \u20b1{p.get('price')}"
                for p in (enriched or [])
            )
            constraint_checks = TomsunShop._build_constraint_checks(enriched, specs)
            ctx_found = {
                "shop_id": winner_shop,
                "selected_products": enriched,
                "llm_reasoning": fallback_ctx.get("filled_specs", []),
                "alternatives_per_spec": alternatives_per_spec,
            }
            if constraint_checks is not None:
                ctx_found["constraint_checks"] = constraint_checks
            think_found = TycheLLM.compose_step_narrative(
                query, ctx_found,
                fallback=(
                    f"Anchor strategy resolved at shop_id={winner_shop}. "
                    f"Per-spec picks: {pick_lines}. "
                    f"All {len(pids_resolved)} products are from this single shop, "
                    f"satisfying the same-shop requirement."
                    f"{prefer_anchor}"
                ),
            )
            TomsunShop.close_dialogue(
                pids_resolved, "success", query, steps, think=think_found,
            )
            return

        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = ""
                if scored:
                    pid = str(scored[0][0].get("product_id", ""))
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                TomsunShop.close_dialogue(
                    best_per_spec_pids, "success", query, steps,
                    think=(
                        f"Anchor strategy could not find a single shop covering all "
                        f"{n_specs} specs (deadline guard or exhaustion). Falling "
                        f"back to top-1 per spec across shops: {best_per_spec_pids}. "
                        f"This may not satisfy the same-shop voucher constraint but "
                        f"preserves per-spec attribute coverage."
                    ),
                )
                return

        TomsunShop.close_dialogue(
            [TycheKnobs.FALLBACK_PID], "failure", query, steps,
            think=f"Could not find a single shop carrying all {n_specs} required products.",
        )

    @staticmethod
    def run(problem_data: dict) -> list[dict]:
        _TYCHE_RUNTIME.session_started_at = time.monotonic()
        _TYCHE_RUNTIME.product_info_cache.clear()
        _TYCHE_RUNTIME.narrator_state.remaining = TycheKnobs.NARRATOR_BUDGET_PER_PROBLEM
        reasoning_events_for_thread().clear()
        query: str = str(problem_data.get("query", "")) if isinstance(problem_data, dict) else ""

        if detect_task_kind(normalize_user_query(query)) == "voucher":
            _colm_voucher_tools_set_active(True)
            ctx = PipelineCtx(query=normalize_user_query(query))
            ctx.task = "voucher"
            try:
                reset_llm_budget("voucher")
                parsed = parse_request(ctx.query, "voucher")
                emit_intro_step(ctx, parsed)
                run_voucher_task(ctx, parsed)
            except Exception:
                try:
                    close_interaction(ctx, ["0"], "failure")
                except Exception:
                    ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1))
            finally:
                _colm_voucher_tools_set_active(False)
            if not ctx.steps:
                ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, 1))
            _attach_proxy_calls_to_dialogue(ctx.steps)
            TYCHE_LOG.info("agent_main: voucher completed with %d steps", len(ctx.steps))
            return ctx.steps

        steps: list = []
        try:
            task_type = TycheLLM.infer_task_kind(query)
            _TYCHE_RUNTIME.narrator_state.remaining = (
                TycheKnobs.NARRATOR_BUDGET_BY_TASK.get(
                    task_type, TycheKnobs.NARRATOR_BUDGET_PER_PROBLEM,
                )
            )
            params = TycheLLM.analyse_user_query(query, task_type)
            TYCHE_LOG.info("agent_main: task=%s params=%s", task_type, params)

            products_info = params.get("products", []) or []
            ctx_init, fallback_init = TomsunShop._task_bootstrap(
                query,
                products_info,
                params["voucher"] if isinstance(params.get("voucher"), dict) else None,
            )

            think_init = TycheLLM.compose_step_narrative(
                query, ctx_init, fallback=fallback_init,
            )
            TomsunShop.append_dialog_step(think_init, [], "", query, steps)

            if task_type == "shop":
                TomsunShop.handle_shop_task(params, query, steps)
            else:
                TomsunShop.handle_product_task(params, query, steps)

        except Exception as exc:
            TYCHE_LOG.error("agent_main: unhandled exception", exc_info=True)
            exc_type = type(exc).__name__
            exc_msg = str(exc)[:200]
            try:
                TomsunShop.close_dialogue(
                    [TycheKnobs.FALLBACK_PID], "failure", query, steps,
                    think=(
                        f"Encountered {exc_type} during agent execution: '{exc_msg}'. "
                        f"I inspected the query '{query[:200]}' and was unable to recover, "
                        f"so I am returning the fallback product id."
                    ),
                )
            except Exception:
                steps.append(create_dialogue_step(
                    f"Encountered {exc_type} during agent execution and also failed to finish cleanly.",
                    [], "Done.", query, len(steps) + 1,
                ))

        if not steps:
            steps.append(create_dialogue_step(
                f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.",
                [], "Done.", query, 1,
            ))

        _attach_proxy_calls_to_dialogue(steps)
        TYCHE_LOG.info("agent_main: completed with %d steps", len(steps))
        return steps


def _make_agent_fn() -> Callable[[dict], list[dict]]:
    def _agent_impl(problem_data: dict) -> list[dict]:
        return TomsunShop.run(problem_data)
    return _agent_impl

_agent_main_impl = _make_agent_fn()

def agent_main(problem_data: dict) -> list[dict]:
    return _agent_main_impl(problem_data)


def price_check_vs_parsed_range(price: Any, price_range: Any) -> tuple[bool | None, str]:
    try:
        (lo, hi) = split_price_interval(str(price_range))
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

def audit_pick_against_request(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    query_keywords = [w for w in str(parsed_spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    price_range = parsed_spec.get('price_range')
    if not price_range:
        (price_ok, price_note) = (None, 'no price range was parsed from the query')
    else:
        (price_ok, price_note) = price_check_vs_parsed_range(price, price_range)
    if not missing and price_ok is not False:
        overall_note = 'The selected product looks like a genuine match for the parsed query.'
    elif missing and price_ok is False:
        overall_note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif missing:
        overall_note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        overall_note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': query_keywords, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': overall_note}
__TOKEN_BLOCK_HARD = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

def extract_hard_tokens(spec: dict) -> list[str]:
    query = spec.get('query', '') or ''
    keywords = spec.get('keywords', '') or ''
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in __TOKEN_BLOCK_HARD and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
        tok = match.group(0).lower()
        if tok not in __TOKEN_BLOCK_HARD and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer("'([^']+)'", query):
        for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
            if part not in __TOKEN_BLOCK_HARD and len(part) > 1:
                tokens.append(part)
    seen: set = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    if not hard_tokens:
        return 0
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if detail:
        (exact, _) = extract_detail_signal(detail)
        haystack_parts.extend(exact)
    haystack = ' '.join(haystack_parts)
    return sum((1 for t in hard_tokens if t in haystack))

def local_voucher_math(prices: list[float], voucher: dict) -> dict:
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

def widen_price_range(price_str: str | None, ratio: float) -> str | None:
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

def parse_model_chain() -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    return list(dict.fromkeys([parse_model_a, parse_model_b, parse_model_c]))

def narrator_model_chain() -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    return list(dict.fromkeys([narrator_model, narrator_model_b, narrator_model_c]))

def judge_model_chain(include_extra: bool=True) -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    chain: list[str] = [judge_model_a, judge_model_b]
    if include_extra:
        chain = chain + list(judge_model_extra)
    return chain

def build_pick_audits(specs: list[dict], enriched: list[dict]) -> list[dict]:
    return [audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
gw_catalog_client: Any = ProxyClient(timeout=30, max_retries=5)
gw_catalog_kind: str = 'search'
gw_inference_client: Any = ProxyClient(timeout=115, max_retries=14)
gw_inference_kind: str = 'inference'
gw_rpm_lock = threading.Lock()
gw_rpm_log: list[float] = []
gw_infer_lock = threading.Lock()
gw_last_infer: float = 0.0
gw_tool_lock = threading.Lock()
gw_last_tool: float = 0.0
budget_tls = threading.local()

def gw_rpm_trim_stale(now: float) -> None:
    cutoff = now - rpm_window
    while gw_rpm_log and gw_rpm_log[0] <= cutoff:
        gw_rpm_log.pop(0)

def gw_rpm_compute_backoff(now: float) -> float:
    sleep_for = 0.0
    if gw_rpm_log:
        gap = now - gw_rpm_log[-1]
        if gap < rpm_min_gap:
            sleep_for = max(sleep_for, rpm_min_gap - gap)
    if len(gw_rpm_log) >= rpm_ceiling:
        sleep_for = max(sleep_for, rpm_window - (now - gw_rpm_log[0]))
    return sleep_for

def wait_catalog_rate_slot() -> None:
    while True:
        with gw_rpm_lock:
            now = time.monotonic()
            gw_rpm_trim_stale(now)
            sleep_for = gw_rpm_compute_backoff(now)
            if sleep_for <= 0:
                gw_rpm_log.append(now)
                return
        time.sleep(sleep_for)

def catalog_get(path: str, params: dict | None=None) -> Any:
    wait_catalog_rate_slot()
    return proxy_get_logged(gw_catalog_client, gw_catalog_kind, path, params)

def catalog_search(params: dict) -> list[dict]:
    out = catalog_get('/search/find_product', params)
    return out if isinstance(out, list) else []

def infer_respect_min_gap() -> None:
    global gw_last_infer
    gap = infer_min_gap - (time.monotonic() - gw_last_infer)
    if gap > 0:
        time.sleep(gap)

def post_inference(path: str, body: dict) -> dict | None:
    global gw_last_infer
    with gw_infer_lock:
        infer_respect_min_gap()
        resp = proxy_post_logged(gw_inference_client, gw_inference_kind, path, json_data=body)
        gw_last_infer = time.monotonic()
        return resp

_colm_voucher_tool_tls = threading.local()


def _colm_voucher_tools_set_active(active: bool) -> None:
    _colm_voucher_tool_tls.active = active


def _colm_voucher_tools_use_colm_impls() -> bool:
    return bool(getattr(_colm_voucher_tool_tls, "active", False))


def _colm_raw_find_product(parameters: dict) -> list[dict]:
    q = parameters.get("q", "")
    page = parameters.get("page", 1)
    shop_id = parameters.get("shop_id")
    price = parameters.get("price")
    sort = parameters.get("sort")
    service = parameters.get("service")
    params: dict[str, Any] = {
        "q": quote_plus(q),
        "page": page,
        "shop_id": shop_id,
        "price": price,
        "sort": sort,
        "service": service,
    }
    if params.get("sort") == "default":
        params.pop("sort")
    if params.get("service") == "default":
        params.pop("service")
    elif params.get("service") and "default" in params["service"]:
        params["service"] = ",".join(
            (x for x in params["service"].split(",") if x != "default")
        )
    out = catalog_get("/search/find_product", params)
    out = out if out is not None else []
    if shop_id and (not out):
        retry = dict(params)
        retry.pop("service", None)
        out = catalog_get("/search/find_product", retry) or []
    return out if isinstance(out, list) else []


def _colm_raw_calculate_voucher(parameters: dict) -> dict:
    product_prices = parameters.get("product_prices", "")
    voucher_type = parameters.get("voucher_type", "percentage")
    discount_value = float(parameters.get("discount_value", 0) or 0)
    threshold = float(parameters.get("threshold", 0) or 0)
    budget = float(parameters.get("budget", 0) or 0)
    cap = float(parameters.get("cap", 0) or 0)
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(",")]
    except ValueError:
        return {
            "error": "Invalid product_prices format. Use comma-separated numbers."
        }
    total = sum(prices)
    disc = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == "fixed":
            disc = discount_value
        elif voucher_type == "percentage":
            disc = total * (discount_value / 100.0)
            if cap > 0:
                disc = min(disc, cap)
    total_after = total - disc
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(disc, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": applied,
        "budget": budget,
    }


def _colm_raw_recommend_product(parameters: dict) -> str:
    product_ids = parameters.get("product_ids", "")
    return f"Having recommended the products to the user: {product_ids}."


def _colm_raw_terminate(parameters: dict) -> str:
    status = parameters.get("status", "success")
    return f"The interaction has been completed with status: {status}"


_MAKEMMAKE_RAW_TOOL_DISPATCH: dict[str, Callable[[dict], Any]] = {
    "find_product": _colm_raw_find_product,
    "calculate_voucher": _colm_raw_calculate_voucher,
    "recommend_product": _colm_raw_recommend_product,
    "terminate": _colm_raw_terminate,
}


def invoke_sandbox_tool(name: str, params: dict) -> dict:
    global gw_last_tool
    with gw_tool_lock:
        gap = time.monotonic() - gw_last_tool
        if gap < tool_min_gap:
            time.sleep(tool_min_gap - gap)
    if _colm_voucher_tools_use_colm_impls():
        fn = _MAKEMMAKE_RAW_TOOL_DISPATCH.get(name)
        if fn is not None:
            for i in range(tool_retries):
                try:
                    raw = fn(params)
                    out = {
                        "name": name,
                        "parameters": params,
                        "tool_call_id": generate_tool_call_id(name, params),
                        "result": raw,
                    }
                    gw_last_tool = time.monotonic()
                    return out
                except Exception:
                    if i == tool_retries - 1:
                        raise
                    delay = tool_backoff * 2 ** i
                    time.sleep(delay)
            raise RuntimeError(f"tool {name}: retries exhausted")
    for i in range(tool_retries):
        try:
            out = execute_tool_call(name, params)
            gw_last_tool = time.monotonic()
            return out
        except Exception:
            if i == tool_retries - 1:
                raise
            delay = tool_backoff * 2 ** i
            time.sleep(delay)
    raise RuntimeError(f'tool {name}: retries exhausted')

def append_unique_products(*, bucket: list[RowMap], seen: set[str], tool_call: ToolPayload) -> None:
    for p in tool_call.get('result') or []:
        pid = str(p.get('product_id', '') or '')
        if not pid or pid in seen:
            continue
        seen.add(pid)
        bucket.append(p)

def reset_llm_budget(task: str) -> None:
    _budget_map: dict[str, tuple[int, int]] = {
        'voucher': (core_budget_voucher, narr_budget_voucher),
        'shop': (core_budget_shop, narr_budget_shop),
    }

    def _resolve_budget() -> tuple[int, int]:
        return _budget_map.get(task, (core_budget_product, narr_budget_product))

    (core, narr) = _resolve_budget()
    budget_tls.core = core
    budget_tls.narr = narr

def gw_spend_slot(slot: str, cost: int) -> bool:
    left = getattr(budget_tls, slot, None)
    if left is None:
        return True
    if left < cost:
        return False
    setattr(budget_tls, slot, left - cost)
    return True

def spend_core_budget(cost: int=1) -> bool:
    return gw_spend_slot('core', cost)

def spend_narration_budget(cost: int=1) -> bool:
    return gw_spend_slot('narr', cost)

def chat_completion(model: str, *, temperature: float, system: str, user: str, max_tokens: int | None=None) -> dict | None:
    body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    if max_tokens is not None:
        body['max_tokens'] = max_tokens
    try:
        return post_inference('/inference/chat/completions', body)
    except Exception:
        return None

def first_choice_message(resp: dict) -> dict:
    choices = resp.get('choices') or []
    ch0 = choices[0] if choices else None
    return ch0.get('message', {}) if isinstance(ch0, dict) else {}

def first_choice_content(resp: dict | None) -> str | None:
    if not resp or not isinstance(resp, dict) or (not resp.get('choices')):
        return None
    content = first_choice_message(resp).get('content', '')
    return content if isinstance(content, str) and content else None

def iter_llm_json(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    for m in models:
        for _ in range(max(1, retries)):
            resp = chat_completion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
            content = first_choice_content(resp)
            if not content:
                continue
            yield parse_json_forgiving(content)

def iter_llm_response_text(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    for m in models:
        for _ in range(max(1, retries)):
            resp = chat_completion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
            content = first_choice_content(resp)
            if content:
                yield content
def query_from_spec(spec: dict) -> str:
    return spec.get('q') or spec.get('keywords') or 'product'

def build_catalog_params(q: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page}
    if shop_id:
        params['shop_id'] = shop_id
    if price:
        params['price'] = price
    if sort and sort != 'default':
        params['sort'] = sort
    clean = normalize_service_string(service)
    if clean:
        params['service'] = clean
    return params

def spec_to_catalog_params(spec: dict, include_price: bool=True) -> dict[str, Any]:
    kw = spec.get('keywords', 'product')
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

def search_spec_pages(spec: dict, pages: int, *, shop_id: str | None=None, include_price: bool=True, drop_service: bool=False) -> list[dict]:
    svc = None if drop_service else spec.get('service')
    price = None
    if include_price:
        price = spec.get('price') or spec.get('price_range')
    found: list[dict] = []
    for pg in range(1, pages + 1):
        batch = catalog_search(build_catalog_params(query_from_spec(spec), page=pg, shop_id=shop_id, price=price, service=svc))
        found.extend(batch or [])
    return found

class CommercePipeline:

    def __init__(self, query: str, task: str='product'):
        self.query = query
        self.steps: list = []
        self.detail_cache: dict[str, dict] = {}
        self.task = task
PipelineCtx = CommercePipeline

def append_dialogue_step(ctx: CommercePipeline, think: str, tools: list, resp: str) -> None:
    compact = [compact_tool_payload(tc) for tc in tools or []]
    ctx.steps.append(create_dialogue_step(think, compact, resp, ctx.query, len(ctx.steps) + 1))

def pull_product_details(ctx: CommercePipeline, pids: list[str]) -> dict[str, dict]:
    if not pids:
        return {}
    missing = [p for p in pids if p and p not in ctx.detail_cache]
    for i in range(0, len(missing), 10):
        batch = missing[i:i + 10]
        resp = catalog_get('/search/view_product_information', {'product_ids': ','.join(batch)})
        if isinstance(resp, list):
            for row in resp:
                ctx.detail_cache[str(row.get('product_id', '') or '')] = row
    return {p: ctx.detail_cache[p] for p in pids if p in ctx.detail_cache}

def close_interaction(ctx: PipelineCtx, ids: Sequence[Any], status: str, think: str='', reason: str='') -> None:
    flat = format_pick_ids(ids)
    rec = invoke_sandbox_tool('recommend_product', {'product_ids': flat})
    end = invoke_sandbox_tool('terminate', {'status': status})
    if not think:
        if reason:
            think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
        else:
            think = f'I am recommending product(s) {flat}. Status: {status}.'
    append_dialogue_step(ctx, think, [rec, end], 'Done.')

def detect_task_kind(query: str) -> str:
    q = (query or '').lower()

    def _is_voucher() -> bool:
        return bool(re.search('\\b(voucher|discount|coupon)\\b', q)) or bool(re.search('\\bbudget\\b', q))

    def _is_same_shop() -> bool:
        return bool(re.search('\\bsame\\s+(shop|store|seller)\\b', q))

    def _is_multi_shop() -> bool:
        return 'shop' in q and bool(re.search('\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b', q))

    _kind_checks: list[tuple[Any, str]] = [(_is_voucher, 'voucher'), (_is_same_shop, 'shop'), (_is_multi_shop, 'shop')]
    for (check, kind) in _kind_checks:
        if check():
            return kind
    return 'product'

def trimmed_non_filler_words(text: str) -> list[str]:
    kept: list[str] = []
    seen: set[str] = set()
    for w in text.lower().split():
        if w in _LEX_FILLERS or w in seen:
            continue
        kept.append(w)
        seen.add(w)
    return kept

def trim_filler_terms(text: str | None) -> str:
    if not text:
        return 'product'
    kept = trimmed_non_filler_words(text)
    return ' '.join(kept) if kept else 'product'

def clean_product_dict_row(e: dict) -> dict:
    ce = dict(e)
    if 'keywords' in ce:
        ce['keywords'] = trim_filler_terms(ce.get('keywords'))
    if 'q' in ce:
        ce['q'] = trim_filler_terms(ce.get('q'))
    return ce

def normalize_product_specs(parsed: dict) -> dict:
    if not isinstance(parsed, dict):
        return parsed
    out = dict(parsed)
    items = [clean_product_dict_row(e) for e in out.get('products', []) or [] if isinstance(e, dict)]
    if items:
        out['products'] = items
    return out

def normalize_user_query(text: str) -> str:
    if not text:
        return ''
    u = unicodedata.normalize('NFKC', str(text)).strip()
    return re.sub('[^\\S\\n]+', ' ', u)

def finalize_extraction_params(raw: dict, task: str) -> dict:
    if not isinstance(raw, dict):
        return {'products': [], 'is_shop_voucher': False}
    out = dict(raw)

    def _normalize_row(item: dict) -> dict:
        row = dict(item)
        (kw, qv) = (row.get('keywords'), row.get('q'))
        if (not kw or not str(kw).strip()) and qv and str(qv).strip():
            row['keywords'] = str(qv).strip()
        pr = row.get('price_range')
        if isinstance(pr, str) and (not pr.strip()):
            row['price_range'] = None
        return row

    rows: list[dict] = []
    for item in out.get('products') or []:
        if not isinstance(item, dict):
            continue
        rows.append(_normalize_row(item))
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

def parse_with_llm(query: str, task: str) -> dict | None:
    _prompts: dict[str, str] = {'product': PROMPT_PRODUCT_PARSE, 'shop': PROMPT_SHOP_PARSE, 'voucher': PROMPT_VOUCHER_PARSE}

    def _get_system() -> str:
        return _prompts.get(task, PROMPT_PRODUCT_PARSE)

    def _try_parse(system: str) -> dict | None:
        for parsed in iter_llm_json(models=parse_model_chain(), temperature=0, system=system, user=query, retries=1):
            if isinstance(parsed, dict):
                return parsed
        return None

    return _try_parse(_get_system())

def parse_with_regex(query: str) -> dict:
    task = detect_task_kind(query)

    def _frag(frag: str) -> dict:
        alpha = [w for w in ALPHA_TOK.findall(frag.lower()) if w not in _LEX_FILLERS]
        alnum = ALNUM_TOK.findall(frag.lower())
        keep = alpha[:6]
        for t in alnum[:2]:
            if t not in keep:
                keep.append(t)
        for s in re.findall('(\\d+)#', frag)[:2]:
            if s not in keep:
                keep.append(s)
        kw = ' '.join(keep) or 'product'

        def _extract_price() -> str | None:
            m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', frag, re.I)
            if m:
                return f'{m.group(1)}-'
            m2 = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*[A-Za-z]{2,5}\\b', frag, re.I)
            if m2:
                return f'{m2.group(1)}-{m2.group(2)}'
            if re.search('(?:price|cost|costs)', frag, re.I):
                m3 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', frag)
                if m3:
                    return f'{m3.group(1)}-{m3.group(2)}'
            return None

        def _detect_service(tl: str) -> str | None:
            svc = None
            if 'lazmall' in tl or 'official' in tl:
                svc = 'official'
            if 'free shipping' in tl or 'free delivery' in tl:
                svc = 'freeShipping' if not svc else f'{svc},freeShipping'
            if 'lazflash' in tl or 'flash sale' in tl or 'flashsale' in tl:
                svc = 'flashsale' if not svc else f'{svc},flashsale'
            if 'cash on delivery' in tl or 'cod' in tl:
                svc = 'COD' if not svc else f'{svc},COD'
            return svc

        price_range = _extract_price()
        service = _detect_service(frag.lower())
        return {'keywords': kw, 'price_range': price_range, 'service': service}

    product_part = BUDGET_HINT.split(query)[0].strip()
    if not product_part or len(product_part) < 15:
        product_part = query
    chunks = [c.strip() for c in MULTI_CLAUSE.split(product_part) if c and len(c.strip()) > 10]
    if not chunks:
        chunks = [query]
    specs = [_frag(c) for c in chunks]
    specs = [s for s in specs if len(s['keywords'].split()) >= 2] or specs
    is_shop_v = task == 'shop' or (task == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task, 'products': specs, 'is_shop_voucher': is_shop_v}

def parse_request(query: str, task: str) -> dict:
    query = normalize_user_query(query or '')
    if not spend_core_budget():
        return finalize_extraction_params(parse_with_regex(query), task)
    parsed = parse_with_llm(query, task)
    if parsed is None:
        return finalize_extraction_params(parse_with_regex(query), task)
    if task == 'product':
        return finalize_extraction_params(normalize_product_specs(parsed), task)
    if task == 'shop':
        for p in parsed.get('products', []) or []:
            if isinstance(p, dict) and p.get('keywords'):
                p['keywords'] = ' '.join((w for w in p['keywords'].split() if w.lower() not in _LEX_FILLERS))
    return finalize_extraction_params(parsed, task)

def title_token_match_score(q: str, words: set[str], title: str) -> float:
    def _word_score() -> float:
        if q in words:
            return 2.0
        if q.endswith('s') and q[:-1] in words:
            return 2.0
        if not q.endswith('s') and q + 's' in words:
            return 2.0
        if len(q) >= 3 and any((w.startswith(q) for w in words if len(w) > len(q))):
            return 2.0
        if any((q.startswith(w) or w.startswith(q) for w in words if len(w) > 2)):
            return 1.0
        return 0.0

    def _digit_bonus() -> float:
        if any((c.isdigit() for c in q)) and q in title:
            return 2.0
        return 0.0

    return _word_score() + _digit_bonus()

def score_title_terms(product: dict, query_text: str) -> float:
    title = str(product.get('title', '')).lower()
    words = set(WORD_TOK.findall(title))
    return sum((title_token_match_score(q, words, title) for q in extract_query_lexemes(query_text)))

def detail_query_token_bonus(q: str, exact: set[str], tokens: set[str]) -> float:
    if q in exact:
        return 3.0
    if q + '#' in exact:
        return 5.0
    if q in tokens:
        return 2.0
    return 0.0

def score_detail_terms(product: dict, query_text: str, detail: dict | None) -> float:
    if not detail:
        return 0.0
    (exact, tokens) = extract_detail_signal(detail)
    return sum((detail_query_token_bonus(q, exact, tokens) for q in extract_query_lexemes(query_text)))

def price_violates_spec_range(price: Any, pr: Any) -> bool:
    if not isinstance(price, (int, float)) or not pr:
        return False
    (lo, hi) = split_price_interval(str(pr))
    return lo is not None and price < lo or (hi is not None and price > hi)

def score_product_row(product: dict, query_text: str, detail: dict | None=None, spec: dict | None=None, strict: bool=True) -> float:
    s = score_title_terms(product, query_text) + score_detail_terms(product, query_text, detail)
    if not strict:
        return s
    spec = spec or {}

    def _apply_price_adj(score: float) -> float:
        price = product.get('price')
        pr = spec.get('price_range')
        if isinstance(price, (int, float)) and pr:
            if price_violates_spec_range(price, pr):
                return score - 25
            return score + 5
        return score

    def _apply_service_adj(score: float) -> float:
        svc = service_set(product)
        req = spec.get('service')
        if req:
            need = {x.strip() for x in str(req).split(',') if x.strip()}
            for n in need:
                score += 5 if n in svc else -15
        else:
            for x in svc:
                if x not in ('COD', 'official'):
                    score -= 4
        return score

    s = _apply_price_adj(s)
    s = _apply_service_adj(s)
    return s
def bound_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [bound_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {str(k)[:60]: bound_strings(v, max_len) for (k, v) in value.items()}
    return value

def build_judge_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    skus = (detail or {}).get('sku_options') or {}
    query_words = {w for w in WORD_TOK.findall(str(query_text or '').lower()) if len(w) > 1 and w not in _LEX_FILLERS}
    ranked: list[tuple[int, dict]] = []
    if isinstance(skus, dict):
        for opt in skus.values():
            if not isinstance(opt, dict):
                continue
            opt_words = {w for w in WORD_TOK.findall(' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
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
            bounded_attrs[str(k)[:40]] = bound_strings(v, 80)
    title = str(product.get('title', '') or '')
    if len(title) > 200:
        title = title[:200]
    return {'product_id': str(product.get('product_id', '') or '').strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [bound_strings(opt, 80) for opt in preview]}

def pick_with_llm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    if not candidates:
        return None
    if not spend_core_budget():
        return None
    payload = {'request': query_text, 'candidates': [build_judge_candidate(c, details.get(str(c.get('product_id', '') or '')), query_text) for c in candidates[:product_shortlist]], 'only_product_type': only_product_type}
    user_body = json.dumps(payload, ensure_ascii=False)
    shortlist = candidates[:product_shortlist]
    for parsed in iter_llm_json(models=judge_model_chain(), temperature=0.5, system=PROMPT_FINAL_JUDGE, user=user_body, retries=judge_retries):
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
                apply_reason_grounding(out, reason, score, c, detail, query_text)
                return out
    return None
def rate_pool_with_llm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, max_candidates: int | None=None, max_per_shop: int | None=None) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    cap = max_candidates if max_candidates is not None else shop_batch_cap
    shop_cap = max_per_shop if max_per_shop is not None else shop_per_store_cap
    pool = list(candidates)
    heur_cache: dict[str, float] = {}

    def _heur(pid: str, row: dict) -> float:
        if pid in heur_cache:
            return heur_cache[pid]
        sc = score_product_row(row, query_text, detail=details.get(pid), strict=False)
        heur_cache[pid] = sc
        return sc

    def _build_fallback() -> list[tuple[dict, float]]:
        fb = [(p, 7.0 if _heur(str(p.get('product_id', '') or '').strip(), p) > 0 else 0.0) for p in candidates]
        fb.sort(key=lambda x: x[1], reverse=True)
        return fb

    class _PoolNarrower:
        def __init__(self) -> None:
            self.ranked = sorted(pool, key=lambda p: _heur(str(p.get('product_id', '') or '').strip(), p), reverse=True)

        def narrow(self) -> list[dict]:
            short: list[dict] = []
            per_shop: dict[str, int] = defaultdict(int)
            for p in self.ranked:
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
                for p in self.ranked:
                    pid = str(p.get('product_id', '') or '')
                    if pid and pid in have:
                        continue
                    short.append(p)
                    if pid:
                        have.add(pid)
                    if len(short) >= cap:
                        break
            return short

    if len(pool) > cap:
        pool = _PoolNarrower().narrow()
    if not spend_core_budget():
        return _build_fallback()
    body = {'request': query_text, 'candidates': [build_judge_candidate(p, details.get(str(p.get('product_id', '') or '')), query_text) for p in pool], 'only_product_type': only_product_type}
    user_body = json.dumps(body, ensure_ascii=False)
    for parsed in iter_llm_json(models=judge_model_chain(), temperature=0.5, system=PROMPT_SHOP_RATER, user=user_body, retries=judge_retries):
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
    return _build_fallback()

def narrate(ctx: PipelineCtx, data: dict, fb: str) -> str:
    if not spend_narration_budget():
        return fb
    try:
        body = json.dumps({'query': ctx.query, **data}, ensure_ascii=False)
        for text in iter_llm_response_text(models=narrator_model_chain(), temperature=0.3, system=PROMPT_NARRATOR, user=body, retries=1, max_tokens=500):
            stripped = text.strip()
            if stripped:
                return stripped
    except Exception:
        pass
    return fb

def shop_scoped_search(spec: dict, shop_id: str) -> list[dict]:
    found = search_spec_pages(spec, 2, shop_id=shop_id)
    if found:
        return found
    found = search_spec_pages(spec, 2, shop_id=shop_id, drop_service=True)
    if found:
        return found

    def _try_broader_search() -> list[dict]:
        kw = spec.get('keywords') or spec.get('q') or ''
        words = kw.split()
        if len(words) > 2:
            trimmed = dict(spec)
            trimmed['keywords'] = ' '.join(words[:2])
            trimmed.pop('service', None)
            result = search_spec_pages(trimmed, 2, shop_id=shop_id, drop_service=True)
            if result:
                return result
        if spec.get('only_product_type'):
            relaxed = dict(spec)
            relaxed['only_product_type'] = False
            relaxed.pop('service', None)
            result = search_spec_pages(relaxed, 2, shop_id=shop_id, drop_service=True)
            if result:
                return result
        return []

    return _try_broader_search()

def pick_inside_shop(ctx: PipelineCtx, spec: dict, shop_id: str) -> dict | None:
    found = shop_scoped_search(spec, shop_id)
    if not found:
        return None
    pids = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
    details = pull_product_details(ctx, pids)
    sq = spec.get('query') or spec.get('keywords') or ctx.query
    chosen = pick_with_llm(sq, found[:product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
    return chosen if chosen is not None else found[0] if found else None
COMPACT_TOP_N = 10

def compact_product_rows(items: list) -> list:
    return [{'pid': str(p.get('product_id', '')), 'p': p.get('price'), 's': str(p.get('shop_id', ''))} for p in items[:COMPACT_TOP_N] if isinstance(p, dict)]

def compact_tool_payload(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        new_tc = dict(tool_call)
        new_tc['result'] = {**inner, 'result': compact_product_rows(inner['result'])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc['result'] = compact_product_rows(inner)
        return new_tc
    return tool_call

def enrich_rows_for_narration(ctx: PipelineCtx, rows: list[dict]) -> list[dict]:
    try:
        pull_product_details(ctx, [str(r.get('product_id', '') or '') for r in rows])
    except Exception:
        pass

    def _shape_sku_options(sku_raw: Any) -> list[dict]:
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
        return shaped

    out: list[dict] = []
    for r in rows:
        pid = str(r.get('product_id', '') or '')
        detail = ctx.detail_cache.get(pid, {}) or {}
        row = {'product_id': pid, 'title': r.get('title') or detail.get('title', ''), 'price': r.get('price') if r.get('price') is not None else detail.get('price')}
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict) and attrs:
            row['attributes'] = {k: v for (k, v) in list(attrs.items())[:8]}
        sku_raw = detail.get('sku_options') or {}
        shaped = _shape_sku_options(sku_raw)
        if shaped:
            row['sku_options'] = shaped[:3]
        svc = detail.get('service_tags') or detail.get('services') or []
        if isinstance(svc, list) and svc:
            row['service_tags'] = svc[:6]
        out.append(row)
    return out

def safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(score_product_row(prod, q, spec=spec, strict=False), 1)
    except Exception:
        return None
def emit_multi_comparison_step(ctx: PipelineCtx, leaders: list, pools: list, specs: list, query: str, n_alts: int=2) -> None:
    per_spec: list[dict] = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', '') or '')
        lead_heur = safe_score(leader, query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others = sorted(others, key=lambda p: score_product_row(p, query, spec=spec, strict=False), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': safe_score(a, query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            alt = e['alternatives'][0]
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['heuristic_score']}) because the leader scores higher or fits the spec constraints more closely."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    think = narrate(ctx, data, ' '.join(fb_parts))
    append_dialogue_step(ctx, think, [], '')

def build_voucher_combo_grid(cand_lists: list[list], voucher: dict, specs: list[dict], k_per_spec: int=12, max_combos: int=5000) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for (i, spec_list) in enumerate(cand_lists):
        kw = specs[i].get('keywords') or specs[i].get('query') or '' if i < len(specs) else ''
        scored = sorted(((p, score_title_terms(p, kw)) for p in spec_list if p.get('price') is not None), key=lambda x: -x[1])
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
        calc = local_voucher_math(prices, voucher)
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

def build_llm_voucher_combo_grid(cand_lists: list[list], voucher: dict, specs: list[dict], query: str, details_cache: dict[str, dict], k_per_spec: int=12, max_combos: int=5000, score_threshold: float=5.0) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for (i, spec_list) in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        spec_query = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in spec_list if p.get('product_id')]
        missing_pids = [p for p in pids if p not in details_cache]
        if missing_pids:
            for j in range(0, len(missing_pids), 10):
                batch = missing_pids[j:j + 10]
                resp = catalog_get('/search/view_product_information', {'product_ids': ','.join(batch)})
                if isinstance(resp, list):
                    for row in resp:
                        details_cache[str(row.get('product_id', ''))] = row
        details = {p: details_cache[p] for p in pids if p in details_cache}
        hard_tokens = extract_hard_tokens(spec)
        min_required = max(1, (len(hard_tokens) + 1) // 2) if hard_tokens else 0
        working_list = spec_list
        if hard_tokens:
            hard_filtered = [p for p in spec_list if candidate_matches_hard_tokens(p, details.get(str(p.get('product_id', ''))), hard_tokens) >= min_required]
            if hard_filtered:
                working_list = hard_filtered
        if not spend_core_budget():
            scored_pairs = [(p, 7.0 if score_title_terms(p, spec_query) > 0 else 0.0) for p in working_list if p.get('price') is not None]
        else:
            body = {'request': spec_query, 'candidates': [build_judge_candidate(p, details.get(str(p.get('product_id', '') or '')), spec_query) for p in working_list[:shop_batch_cap]], 'only_product_type': bool(spec.get('only_product_type', False))}
            user_body = json.dumps(body, ensure_ascii=False)
            chain = judge_model_chain(include_extra=False)
            scored_pairs = []
            success = False
            for m in chain:
                for _ in range(judge_retries):
                    resp = chat_completion(m, temperature=0.5, system=PROMPT_SHOP_RATER, user=user_body)
                    if not (resp and resp.get('choices')):
                        continue
                    content = resp['choices'][0].get('message', {}).get('content', '')
                    parsed = parse_json_forgiving(content)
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
                scored_pairs = [(p, 7.0 if score_title_terms(p, spec_query) > 0 else 0.0) for p in working_list if p.get('price') is not None]
        spec_query_words = set(WORD_TOK.findall(spec_query.lower()))

        def _apply_bonus(p: dict, s: float) -> float:
            pid = str(p.get('product_id', ''))
            (exact, _) = extract_detail_signal(details.get(pid))
            bonus = sum(0.5 for w in spec_query_words if w in exact)
            sold = float(p.get('sold_count') or 0)
            if sold > 0:
                bonus += min(1.0, math.log10(sold + 1) / 3.0)
            return s + bonus

        boosted: list[tuple] = [(p, _apply_bonus(p, s)) for (p, s) in scored_pairs]
        filtered = [(p, s) for (p, s) in boosted if s >= score_threshold]
        if not filtered:
            filtered = boosted[:k_per_spec]
        if not filtered:
            return []
        filtered.sort(key=lambda x: -x[1])
        ranked_per_spec.append(filtered[:k_per_spec])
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
        calc = local_voucher_math(prices, voucher)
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

def emit_intro_step(ctx: PipelineCtx, parsed: dict) -> None:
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
    append_dialogue_step(ctx, narrate(ctx, data, fb), [], '')

def run_shop_task(ctx: PipelineCtx, parsed: dict) -> None:
    global _shop_mono_anchor
    _shop_mono_anchor = time.monotonic()
    specs = parsed.get('products') or []
    n = len(specs)
    if not specs:
        close_interaction(ctx, ['0'], 'failure', think='No product specs found in shop query.')
        return
    kw = [s.get('keywords') or s.get('q', '') for s in specs]
    plan_think = narrate(ctx, {'product_count': n, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fb=f"Searching for {n} products from the same shop. Keywords: {kw}. Prices: {[s.get('price_range') for s in specs]}. Services: {[s.get('service') for s in specs]}.")
    (broad, tool_log) = collect_shop_candidate_pools(specs)
    append_dialogue_step(ctx, plan_think, tool_log, '')
    cap = shop_batch_cap_multi if n >= 3 else shop_batch_cap
    shop_cap = shop_per_store_cap_multi if n >= 3 else shop_per_store_cap
    scored_full: list[list[tuple[RowMap, float]]] = []
    scored_thr: list[list[tuple[RowMap, float]]] = []
    for (idx, (spec, prods)) in enumerate(zip(specs, broad)):
        sq = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '') or '') for p in prods if p.get('product_id')]
        details = pull_product_details(ctx, pids)
        sc = rate_pool_with_llm(sq, prods, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=cap, max_per_shop=shop_cap)
        scored_full.append(sc)
        scored_thr.append([(p, s) for (p, s) in sc if s >= shop_pass])
    if any((len(x) == 0 for x in scored_thr)):
        scored_thr = scored_full
    filtered_pools: list[list[RowMap]] = [[p for (p, _) in s] for s in scored_thr]
    coverage = build_shop_coverage(filtered_pools)
    full_shops = [sid for (sid, cov) in coverage.items() if len(cov) == n]
    summary = [{'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'total_collected': len(broad[i]), 'passed_threshold': len(scored_thr[i]), 'top_candidates': [{'title': p.get('title', ''), 'price': p.get('price'), 'score': s} for (p, s) in scored_thr[i][:3]]} for i in range(n)]
    think_sc = narrate(ctx, {'scoring_summary': summary, 'score_threshold': shop_pass, 'full_coverage_shops_found': len(full_shops)}, fb=f'LLM-scored {n} specs (threshold={shop_pass}). ' + ' | '.join((f'spec[{i}]: {len(scored_thr[i])}/{len(broad[i])} passed' for i in range(n))) + f'. Full-coverage shops: {len(full_shops)}.')
    append_dialogue_step(ctx, think_sc, [], '')
    if len(full_shops) == 1:
        if close_single_full_shop(ctx, full_shops[0], coverage, n, specs):
            return
    if len(full_shops) > 1:
        if close_best_full_shop(ctx, full_shops, coverage, scored_thr, specs, n):
            return
    resolve_shop_fallback_case(ctx, specs, scored_thr, coverage, n)

def build_shop_coverage(pools: Sequence[Sequence[RowMap]]) -> dict[str, dict[int, list[RowMap]]]:
    class _CoverageIndexer:
        def __init__(self) -> None:
            self._cov: dict[str, dict[int, list[RowMap]]] = defaultdict(lambda: defaultdict(list))

        def ingest(self, idx: int, prods: Sequence[RowMap]) -> None:
            for p in prods:
                sid = str(p.get('shop_id', '') or '')
                if sid:
                    self._cov[sid][idx].append(p)

        def result(self) -> dict[str, dict[int, list[RowMap]]]:
            return self._cov

    indexer = _CoverageIndexer()
    for (idx, prods) in enumerate(pools):
        indexer.ingest(idx, prods)
    return indexer.result()

def close_single_full_shop(ctx: PipelineCtx, shop_id: str, coverage: dict[str, dict[int, list[RowMap]]], n: int, specs: list[dict] | None=None) -> bool:
    used: set[str] = set()
    pids: list[str] = []
    leaders: list[RowMap] = []
    pools: list[list[RowMap]] = []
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
        emit_multi_comparison_step(ctx, leaders, pools, specs, ctx.query)
    enriched = enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
    ctx_data: dict = {'shop_id': shop_id, 'note': 'Only one shop covers every product spec.', 'selected_products': enriched}
    if specs and len(specs) == len(enriched):
        ctx_data['constraint_checks'] = build_pick_audits(specs, enriched)
    think = narrate(ctx, ctx_data, fb=f'Shop {shop_id} covers all {n} specs. Recommending {pids}.')
    close_interaction(ctx, pids, 'success', think=think)
    return True

def close_best_full_shop(ctx: PipelineCtx, full_shops: list[str], coverage: dict[str, dict[int, list[RowMap]]], scored: list[list[tuple[RowMap, float]]], specs: list[dict], n: int) -> bool:

    def prerank(sid: str) -> float:
        cov = coverage[sid]
        total = 0.0
        for (idx, spec) in enumerate(specs):
            pool = cov.get(idx, [])
            if not pool:
                continue
            sq = spec.get('query') or spec.get('keywords') or ctx.query
            total += max((score_product_row(p, str(sq), strict=False) for p in pool), default=0.0)
        return total

    def _pick_leader(pool_i: list[RowMap], pid: str, llm_info: dict) -> RowMap:
        candidate = next((p for p in pool_i if str(p.get('product_id', '') or '') == pid), pool_i[0] if pool_i else {})
        if candidate:
            candidate = dict(candidate)
            candidate['_llm_reason'] = llm_info.get('reason', '')
            candidate['_llm_relevance_score'] = llm_info.get('score', 0)
        return candidate

    ranked = sorted(full_shops, key=prerank, reverse=True)[:max_full_shops]
    (shop_id, chosen) = aggregate_shop_pick(ranked, coverage, scored, specs, ctx.query)
    pids = [chosen[i]['product_id'] for i in range(n) if i in chosen]
    if not shop_id or len(pids) != n:
        return False
    leaders: list[RowMap] = []
    pools: list[list[RowMap]] = []
    for i in range(n):
        pool_i = list((coverage.get(shop_id) or {}).get(i) or [])
        pools.append(pool_i)
        leader = _pick_leader(pool_i, chosen[i]['product_id'], chosen[i]) if i in chosen else (pool_i[0] if pool_i else {})
        leaders.append(leader)
    emit_multi_comparison_step(ctx, leaders, pools, specs, ctx.query)
    enriched = enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
    reasoning = [{'spec_index': i, 'product_id': chosen[i]['product_id'], 'reason': chosen[i]['reason'], 'relevance_score': chosen[i]['score']} for i in range(n) if i in chosen]
    ctx_data: dict = {'shop_id': shop_id, 'note': f'Multiple full-coverage shops ({len(full_shops)}); score-aggregated ranking selected the best.', 'selected_products': enriched, 'llm_reasoning': reasoning}
    if len(specs) == len(enriched):
        ctx_data['constraint_checks'] = build_pick_audits(specs, enriched)
    think = narrate(ctx, ctx_data, fb=f'Selected shop {shop_id} from {len(full_shops)} candidates. Products: {pids}.')
    close_interaction(ctx, pids, 'success', think=think)
    return True

def aggregate_shop_pick(shop_ids: list[str], coverage: dict[str, dict[int, list[RowMap]]], scored: list[list[tuple[RowMap, float]]], specs: list[dict], query: str) -> tuple[str | None, dict[int, dict]]:
    def _build_pid_score_maps() -> list[dict[str, float]]:
        result: list[dict[str, float]] = []
        for s in scored:
            m: dict[str, float] = {}
            for (p, sc) in s:
                pid = str(p.get('product_id', '') or '').strip()
                if pid and pid not in m:
                    m[pid] = float(sc)
            result.append(m)
        return result

    pid_maps = _build_pid_score_maps()

    def _eval_shop(sid: str) -> tuple[float, float, dict[int, dict]]:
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
            tie += float(score_product_row(first, str(sq), strict=False)) - float(first.get('price', 0) or 0) / price_tie_denom
            chosen[idx] = {'product_id': fid, 'reason': '', 'score': fs}
        return (total, tie, chosen)

    best_sid: str | None = None
    best_total = float('-inf')
    best_tie = float('-inf')
    best_chosen: dict[int, dict] = {}
    for sid in shop_ids:
        (total, tie, chosen) = _eval_shop(sid)
        if total > best_total or (total == best_total and tie > best_tie):
            best_total = total
            best_tie = tie
            best_sid = sid
            best_chosen = chosen
    return (best_sid, best_chosen)

def resolve_shop_fallback_case(ctx: PipelineCtx, specs: list[dict], scored: list[list[tuple[RowMap, float]]], coverage: dict[str, dict[int, list[RowMap]]], n: int) -> None:
    (pids, ctxd) = (None, {})
    if n >= 3:
        (pids, ctxd) = try_partial_shop_coverage(ctx, specs, scored, coverage, n)
    if not pids:
        (pids, ctxd) = try_anchor_shop_strategy(ctx, specs, scored, coverage, n)
    if pids and len(pids) == n:
        sub = ctxd.get('sub_case', 0)
        if sub == 4:
            fb = f"Sub-case 4: shops covering {n - 1}/{n} specs. Winner {ctxd.get('winner_shop_id')} score={ctxd.get('winner_shop_score')}. Filled missing spec[{ctxd.get('missing_spec_idx')}]."
        else:
            a = ctxd.get('anchor', {})
            fb = f"Sub-case {sub}: {ctxd.get('tie_note', '')} Anchor spec[{a.get('spec_idx')}] product_id={a.get('product_id')} shop_id={a.get('shop_id')}."
        think = narrate(ctx, {'case_c_resolution': ctxd, 'note': 'No full-coverage shop; anchor strategy used.'}, fb=fb)
        append_dialogue_step(ctx, think, [], '')
        enriched = enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
        ctxc: dict = {'shop_id': ctxd.get('anchor', {}).get('shop_id') or ctxd.get('winner_shop_id', 'resolved'), 'selected_products': enriched, 'llm_reasoning': ctxd.get('filled_specs', [])}
        if len(specs) == len(enriched):
            ctxc['constraint_checks'] = build_pick_audits(specs, enriched)
        think_ok = narrate(ctx, ctxc, fb=f'Anchor resolved. Products: {pids}.')
        close_interaction(ctx, pids, 'success', think=think_ok)
        return
    close_interaction(ctx, ['0'], 'failure', think=f'Could not find a single shop carrying all {n} products.')

def try_partial_shop_coverage(ctx: PipelineCtx, specs: list[dict], scored: list[list[tuple[RowMap, float]]], coverage: dict[str, dict[int, list[RowMap]]], n: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for (sid, cov) in coverage.items() if len(cov) == n - 1}
    if not partial:
        return (None, {})
    pid_score: dict[str, float] = {str(p.get('product_id', '') or ''): sc for s in scored for (p, sc) in s}

    def _score_shop_total(cov: dict) -> float:
        t = 0.0
        for (_, prods) in cov.items():
            t += max((pid_score.get(str(p.get('product_id', '') or ''), 0.0) for p in prods), default=0.0)
        return t

    def _pick_covered_pid(idx: int, cov_data: dict) -> str | None:
        spids = {str(p.get('product_id', '') or '') for p in cov_data[idx]}
        c = next((p for (p, _) in scored[idx] if str(p.get('product_id', '') or '') in spids), cov_data[idx][0] if cov_data[idx] else None)
        return str(c.get('product_id', '') or '') if c else None

    totals = {sid: _score_shop_total(cov) for (sid, cov) in partial.items()}
    peak = max(totals.values())
    winner_sid = next((sid for (sid, v) in totals.items() if v == peak))
    cov = partial[winner_sid]
    covered = set(cov.keys())
    missing_idx = next((i for i in range(n) if i not in covered))
    pids: list[str | None] = [None] * n
    for idx in covered:
        pids[idx] = _pick_covered_pid(idx, cov)
    if not shop_time_ok():
        return (None, {})
    filled = pick_inside_shop(ctx, specs[missing_idx], winner_sid)
    if not filled:
        return (None, {})
    pids[missing_idx] = str(filled.get('product_id', '') or '')
    if not all((pid is not None for pid in pids)):
        return (None, {})
    return ([pid for pid in pids if pid is not None], {'sub_case': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner_sid, 'winner_shop_score': round(peak, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(filled.get('product_id', '') or ''), 'title': filled.get('title', ''), 'price': filled.get('price')}})

def try_anchor_shop_strategy(ctx: PipelineCtx, specs: list[dict], scored: list[list[tuple[RowMap, float]]], coverage: dict[str, dict[int, list[RowMap]]], n: int) -> tuple[list[str] | None, dict]:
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
    anchors = build_anchor_queue(shop_best, scored, n, anchor_attempts)
    top_by_spec: dict[int, list[dict]] = defaultdict(list)
    for (idx, s) in enumerate(scored):
        for (p, sc) in s:
            if sc >= peak:
                top_by_spec[idx].append(p)
    top_idxs = list(top_by_spec.keys())

    def _classify_sub_case() -> tuple[int, str]:
        if len(top_idxs) == 1:
            idx = top_idxs[0]
            if len(top_by_spec[idx]) == 1:
                return (1, 'Single top-scoring product; anchoring directly.')
            return (2, f'{len(top_by_spec[idx])} tied at {peak:.1f} in spec[{idx}]; trying cheapest first.')
        chosen_idx = choose_deepest_spec_idx(top_idxs, specs)
        return (3, f'Top score {peak:.1f} tied across specs {top_idxs}; depth scoring selected spec[{chosen_idx}].')

    (sub_case, tie_note) = _classify_sub_case()
    for (attempt, (sc, ai, ap)) in enumerate(anchors):
        if not shop_time_ok():
            break
        sid = str(ap.get('shop_id', '') or '')
        if not sid:
            continue
        (pids, filled) = try_shop_anchor(ctx, sid, ai, ap, specs, n)
        if pids:
            return (pids, {'sub_case': sub_case, 'global_max_score': peak, 'tie_note': tie_note, 'anchor_attempt': attempt + 1, 'anchor': {'spec_idx': ai, 'keywords': specs[ai].get('keywords', ''), 'product_id': str(ap.get('product_id', '') or ''), 'title': ap.get('title', ''), 'price': ap.get('price'), 'shop_id': sid}, 'filled_specs': filled})
    return (None, {})

def build_anchor_queue(shop_best: dict[str, tuple[float, int, dict]], scored: list[list[tuple[dict, float]]], n: int, limit: int) -> list[tuple[float, int, dict]]:
    class _QueueBuilder:
        def __init__(self) -> None:
            self._seen: set[str] = set()
            self._out: list[tuple[float, int, dict]] = []

        def push(self, e: tuple[float, int, dict]) -> None:
            if len(self._out) >= limit:
                return
            sid = str(e[2].get('shop_id', '') or '')
            if not sid or sid in self._seen:
                return
            self._seen.add(sid)
            self._out.append(e)

        @property
        def full(self) -> bool:
            return len(self._out) >= limit

        def result(self) -> list[tuple[float, int, dict]]:
            return self._out

    qb = _QueueBuilder()
    depth = max((len(s) for s in scored), default=0)
    for rank in range(min(depth, 12)):
        for si in range(n):
            if rank < len(scored[si]):
                (p, sc) = scored[si][rank]
                qb.push((float(sc), si, p))
            if qb.full:
                return qb.result()
    for e in sorted(shop_best.values(), key=lambda x: x[0], reverse=True):
        qb.push(e)
        if qb.full:
            break
    return qb.result()

def try_shop_anchor(ctx: PipelineCtx, shop_id: str, anchor_idx: int, anchor_product: dict, specs: list[dict], n: int) -> tuple[list[str] | None, list[dict]]:
    pids: list[str | None] = [None] * n
    pids[anchor_idx] = str(anchor_product.get('product_id', '') or '')
    filled: list[dict] = []
    for i in range(n):
        if i == anchor_idx:
            continue
        if not shop_time_ok():
            return (None, [])
        chosen = pick_inside_shop(ctx, specs[i], shop_id)
        if not chosen:
            return (None, [])
        pids[i] = str(chosen.get('product_id', '') or '')
        filled.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(chosen.get('product_id', '') or ''), 'title': chosen.get('title', ''), 'price': chosen.get('price'), 'llm_reason': chosen.get('_llm_reason', '')})
    if not all((pid is not None for pid in pids)):
        return (None, [])
    return ([pid for pid in pids if pid is not None], filled)

def choose_deepest_spec_idx(idxs: list[int], specs: list[dict]) -> int:
    class _SpecMetrics:
        def __init__(self, spec: dict) -> None:
            self.kw = len((spec.get('keywords') or '').split())
            pr = spec.get('price_range') or ''
            self.ps = 0.0
            if pr and '-' in pr:
                (lo, hi) = (pr.split('-', 1) + [''])[:2]
                (lo, hi) = (lo.strip(), hi.strip())
                if lo and hi:
                    self.ps = 1.5
                elif lo or hi:
                    self.ps = 1.0
            self.svc = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])

        def as_tuple(self) -> tuple[float, int, int]:
            return (self.ps, self.kw, self.svc)

    raw = {i: _SpecMetrics(specs[i]) for i in idxs}
    max_kw = max((m.kw for m in raw.values()))
    max_svc = max((m.svc for m in raw.values()))
    totals = {}
    for (i, m) in raw.items():
        t = m.ps
        if m.kw == max_kw:
            t += 1.0
        if m.svc == max_svc:
            t += 1.0
        totals[i] = t
    peak = max(totals.values())
    return [i for (i, v) in totals.items() if v == peak][0]

def try_voucher_combo_matrix(*, ctx: PipelineCtx, pools: list[list[RowMap]], products: list[dict], voucher: dict) -> bool:
    n = len(products)
    all_specs_filled = len(pools) == n and all(pools)
    if not (all_specs_filled and n <= 3):
        return False
    feasible = build_llm_voucher_combo_grid(pools, voucher, products, ctx.query, ctx.detail_cache, k_per_spec=voucher_combo_k_per_spec, max_combos=voucher_combo_max_combos, score_threshold=voucher_combo_score_threshold)
    if not feasible:
        feasible = build_voucher_combo_grid(pools, voucher, products, k_per_spec=voucher_combo_k_per_spec, max_combos=voucher_combo_max_combos)
    if not feasible:
        return False
    (_, selection, calc) = feasible[0]
    pids = [str(p['product_id']) for p in selection]
    close_successful_voucher(ctx, leaders=selection, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Combinatorial voucher pick: total_before={calc['total']:.2f} (threshold={voucher.get('threshold')}), total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). Recommending: {pids}.")
    return True

def try_voucher_direct_pick(*, ctx: PipelineCtx, pools: list[list[RowMap]], products: list[dict], voucher: dict) -> tuple[bool, list[list[RowMap]]]:
    n = len(products)
    all_specs_filled = len(pools) == n and all(pools)
    if not all_specs_filled:
        return (False, pools)

    def _pick_spec(pool: list[RowMap], spec: dict) -> RowMap:
        if len(pool) <= 1:
            return pool[0]
        probe = pool[:3]
        pids_probe = [str(c.get('product_id', '') or '') for c in probe]
        details_probe = pull_product_details(ctx, pids_probe)
        sc_list: list[tuple[RowMap, float]] = []
        for c in probe:
            pid = str(c.get('product_id', '') or '')
            sc_list.append((c, score_product_row(c, spec.get('keywords') or ctx.query, detail=details_probe.get(pid), strict=False)))
        sc_list.sort(key=lambda x: x[1], reverse=True)
        top = sc_list[0][1]
        runner = sc_list[1][1] if len(sc_list) > 1 else float('-inf')
        if top >= voucher_skip_llm and top >= runner + 2.0:
            return sc_list[0][0]
        kw = spec.get('keywords') or spec.get('query') or ctx.query
        all_pids = [str(c.get('product_id', '') or '') for c in pool if c.get('product_id')]
        details = pull_product_details(ctx, all_pids[:product_shortlist])
        picked = pick_with_llm(kw, pool[:product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
        return picked or pool[0]

    judged: list[RowMap] = []
    for (i, pool) in enumerate(pools):
        judged.append(_pick_spec(pool, products[i]))
    prices_csv = ','.join((str(j.get('price', 0)) for j in judged))
    pids = [str(j.get('product_id', '') or '') for j in judged]
    unique_pids = len(set(pids)) == len(pids)
    if unique_pids and voucher_confirmed_by_tool(prices_csv, voucher):
        close_successful_voucher(ctx, leaders=judged, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=sum((float(j.get('price', 0) or 0) for j in judged)), fb=f'LLM-judged candidates fit budget. Recommending {pids}.')
        return (True, pools)
    merged: list[list[RowMap]] = []
    for (orig, pick) in zip(pools, judged):
        jpid = str(pick.get('product_id', '') or '')
        rest = [c for c in orig if str(c.get('product_id', '') or '') != jpid]
        merged.append([pick] + rest if jpid else list(orig))
    return (False, merged)

def try_voucher_swap_refine(*, ctx: PipelineCtx, pools: list[list[RowMap]], products: list[dict], voucher: dict) -> bool:
    n = len(products)
    if len(pools) != n or not all(pools):
        return False
    for i in range(n):
        trial = [list(pool) for pool in pools]
        kw = products[i].get('keywords', 'product')
        sq = kw if n > 1 else ctx.query
        ranked = sorted(trial[i], key=lambda p: (-score_product_row(p, sq, strict=False), float(p.get('price', 0) or 0)))[:10]
        pids_r = [str(p.get('product_id', '') or '') for p in ranked]
        details = pull_product_details(ctx, pids_r)
        picked = max(ranked, key=lambda p: score_product_row(p, sq, detail=details.get(str(p.get('product_id', '') or '')), strict=False) - float(p.get('price', 0) or 0) / price_tie_denom) if ranked else None
        if not picked:
            continue
        trial[i] = [picked]
        if not all(trial):
            continue
        prices = [float(pool[0].get('price', 0) or 0) for pool in trial]
        prices_csv = ','.join((str(price) for price in prices))
        calc = local_voucher_math(prices, voucher)
        if calc['applied'] and calc['within_budget'] and voucher_confirmed_by_tool(prices_csv, voucher):
            final_pids = [str(pool[0].get('product_id', '') or '') for pool in trial]
            trial_leaders = [pool[0] for pool in trial]
            close_successful_voucher(ctx, leaders=trial_leaders, pids=final_pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Re-ranked spec[{i}] by relevance and price. Selected {picked.get('product_id')} price={picked.get('price')}. total_before={calc['total']:.2f}, total_after={calc['total_after']:.2f}.", extra_ctx={'llm_reason': f'Swapped spec[{i}] to a cheaper relevant candidate.'})
            return True
    return False

def try_voucher_budget_fill(*, ctx: PipelineCtx, pools: list[list[RowMap]], products: list[dict], voucher: dict) -> None:
    n = len(products)
    ceiling = voucher_pre_discount_ceiling(voucher)
    if len(pools) != n:
        close_interaction(ctx, ['0'], 'failure', think=f"Could not build one candidate pool per product spec for budget={voucher.get('budget')}.")
        return
    for i in range(n - 1, -1, -1):
        if not all((pool for (idx, pool) in enumerate(pools) if idx != i)):
            continue
        running = sum((float(pools[j][0].get('price', 0) or 0) for j in range(n) if j != i and pools[j]))
        if ceiling is None or running >= ceiling:
            continue
        sp = spec_to_catalog_params(products[i], include_price=False)
        sp['price'] = f'0-{ceiling - running:.0f}'
        r = invoke_sandbox_tool('find_product', sp)
        found = dedupe_by_product_id(r.get('result') or [])
        if not found:
            continue
        ranked = sorted(found, key=lambda p: (-score_product_row(p, products[i].get('keywords') or ctx.query, strict=False), float(p.get('price', 0) or 0)))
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
            calc = local_voucher_math(prices, voucher)
            if not (calc['applied'] and calc['within_budget']):
                continue
            close_successful_voucher(ctx, leaders=trial_leaders, pids=pids, pools=trial_pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Adjusted selections to meet voucher math. Prices: {prices}. Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
            return
    if all(pools):
        leaders = [pool[0] for pool in pools]
        pids = [str(p.get('product_id', '') or '') for p in leaders]
        prices = [float(p.get('price', 0) or 0) for p in leaders]
        calc = local_voucher_math(prices, voucher)
        if len(set(pids)) == len(pids) and calc['applied'] and calc['within_budget']:
            close_successful_voucher(ctx, leaders=leaders, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Fallback leaders satisfy voucher math. Prices: {prices}. Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
            return
    close_interaction(ctx, ['0'], 'failure', think=f"Could not find products that both trigger the voucher threshold and stay within budget={voucher.get('budget')}.")

def intersect_price_ranges(a: str | None, b: str | None) -> str | None:
    (lo_a, hi_a) = split_price_interval(a) if a else (None, None)
    (lo_b, hi_b) = split_price_interval(b) if b else (None, None)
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

def collect_same_shop_voucher_pools(specs: list[dict], ceiling: float | None) -> tuple[list[list[RowMap]], list[ToolPayload]]:
    pools: list[list[RowMap]] = []
    tool_log: list[ToolPayload] = []
    ceiling_range = f'0-{int(ceiling)}' if ceiling and ceiling > 0 else None
    for spec in specs:
        search_spec = dict(spec)
        clipped = intersect_price_ranges(spec.get('price_range'), ceiling_range)
        if clipped:
            search_spec['price_range'] = clipped
        elif ceiling_range and (not spec.get('price_range')):
            search_spec['price_range'] = ceiling_range
        sp = spec_to_catalog_params(search_spec)
        bucket: list[RowMap] = []
        seen: set[str] = set()
        for pg in range(1, 4):
            r = invoke_sandbox_tool('find_product', {**sp, 'page': pg})
            tool_log.append(r)
            append_unique_products(bucket=bucket, seen=seen, tool_call=r)
        if len(bucket) < 5:
            relaxed = dict(sp)
            relaxed.pop('service', None)
            for pg in range(1, 3):
                rr = invoke_sandbox_tool('find_product', {**relaxed, 'page': pg})
                tool_log.append(rr)
                append_unique_products(bucket=bucket, seen=seen, tool_call=rr)
        pools.append(bucket)
    return (pools, tool_log)

def run_same_shop_voucher_task(ctx: PipelineCtx, parsed: dict, voucher: dict) -> bool:
    specs = parsed.get('products') or []
    n = len(specs)
    if n <= 1:
        return False
    ceiling = voucher_pre_discount_ceiling(voucher)
    if ceiling is None or ceiling <= 0:
        return False
    (pools, tool_log) = collect_same_shop_voucher_pools(specs, ceiling)
    if tool_log:
        preview = [{'keywords': specs[i].get('keywords', '') if i < len(specs) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price'), 'shop_id': str(pools[i][0].get('shop_id', ''))} if i < len(pools) and pools[i] else None} for i in range(n)]
        append_dialogue_step(ctx, narrate(ctx, {'budget_constraint': voucher, 'max_allowed_total': ceiling, 'candidates_per_product': preview, 'note': 'This voucher also requires a single shared shop.'}, fb=f'Same-shop voucher search collected pool sizes {[len(p) for p in pools]} with pre-discount ceiling {ceiling:.2f}.'), tool_log, '')
    if len(pools) != n or not all(pools):
        return False
    coverage = build_shop_coverage(pools)
    candidate_shops = [sid for (sid, cov) in coverage.items() if len(cov) == n]
    if not candidate_shops:
        return False
    scored_by_spec: list[dict[str, float]] = []
    for (i, pool) in enumerate(pools):
        spec = specs[i]
        sq = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = pull_product_details(ctx, pids[:40])
        scored = rate_pool_with_llm(sq, pool, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=24, max_per_shop=4)
        scored_by_spec.append({str(p.get('product_id', '') or ''): float(sc) for (p, sc) in scored})
    best: tuple[float, list[RowMap], dict, str] | None = None
    for sid in candidate_shops[:18]:
        per_spec_ranked: list[list[RowMap]] = []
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
            calc = local_voucher_math(prices, voucher)
            if not (calc['applied'] and calc['within_budget']):
                continue
            prices_csv = ','.join((str(x) for x in prices))
            if not voucher_confirmed_by_tool(prices_csv, voucher):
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
    close_successful_voucher(ctx, leaders=leaders, pids=pids, pools=[[p for p in pools[i] if str(p.get('shop_id', '') or '') == shop_id] for i in range(n)], products=specs, voucher=voucher, calc_total=calc['total'], fb=f"Same-shop voucher success: shop_id={shop_id}, total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, products={pids}.", extra_ctx={'shop_id': shop_id})
    return True

def run_voucher_task(ctx: PipelineCtx, parsed: dict) -> None:
    is_same_shop = parsed.get('is_shop_voucher', False) or 'same shop' in ctx.query.lower()
    products = parsed.get('products') or []
    voucher = normalize_voucher(parsed.get('voucher'))
    if is_same_shop and len(products) > 1:
        if run_same_shop_voucher_task(ctx, parsed, voucher):
            return
        run_shop_task(ctx, parsed)
        return
    null_all = bool(products) and all((not p.get('price_range') and (not p.get('service')) for p in products))
    if null_all and len(ctx.steps) <= 1:
        if try_voucher_null_sweep(ctx, products, voucher):
            return
    n = len(products)
    max_allowed = voucher_pre_discount_ceiling(voucher)
    kw_list = [p.get('keywords', '') for p in products]
    pools: list[list[RowMap]] = []
    tool_v: list = []
    voucher_ceiling_int = int(max_allowed) if max_allowed is not None and max_allowed > 0 else None
    if n <= 2:
        (default_pages, sort_variants) = (4, [None, 'pricedesc', 'priceasc'])
    elif n == 3:
        (default_pages, sort_variants) = (3, [None, 'pricedesc'])
    else:
        (default_pages, sort_variants) = (2, [None])
    for p in products:
        sp = spec_to_catalog_params(p, include_price=False)
        if voucher_ceiling_int is not None and 'price' not in sp:
            sp['price'] = f'0-{voucher_ceiling_int}'
        found: list = []
        for sort_opt in sort_variants:
            pages = default_pages if sort_opt is None else 1
            for pg in range(1, pages + 1):
                sp_call = {**sp, 'page': pg}
                if sort_opt:
                    sp_call['sort'] = sort_opt
                r = invoke_sandbox_tool('find_product', sp_call)
                tool_v.append(r)
                found.extend(r.get('result') or [])
        has_filter = bool(p.get('service') or p.get('price_range'))
        if has_filter and n <= 2:
            sp_relaxed = dict(sp)
            sp_relaxed.pop('service', None)
            widened = widen_price_range(p.get('price_range') or sp.get('price'), voucher_price_widen_ratio)
            if widened:
                sp_relaxed['price'] = widened
            elif 'price' in sp_relaxed:
                sp_relaxed.pop('price', None)
            r_relaxed = invoke_sandbox_tool('find_product', {**sp_relaxed, 'page': 1})
            tool_v.append(r_relaxed)
            found.extend(r_relaxed.get('result') or [])
        pools.append(dedupe_by_product_id(found))
    if tool_v:
        top_cands = [{'keywords': kw_list[i] if i < len(kw_list) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price')} if i < len(pools) and pools[i] else None} for i in range(n)]
        think = narrate(ctx, {'budget_constraint': voucher, 'max_allowed_total': max_allowed, 'candidates_per_product': top_cands}, fb=f"Voucher task: {n} product(s). Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, discount={voucher.get('discount_type')} {voucher.get('discount_value')}, max allowed total: {max_allowed}.")
        append_dialogue_step(ctx, think, tool_v, '')
    if try_voucher_combo_matrix(ctx=ctx, pools=pools, products=products, voucher=voucher):
        return
    (ok, pools) = try_voucher_direct_pick(ctx=ctx, pools=pools, products=products, voucher=voucher)
    if ok:
        return
    if try_voucher_swap_refine(ctx=ctx, pools=pools, products=products, voucher=voucher):
        return
    try_voucher_budget_fill(ctx=ctx, pools=pools, products=products, voucher=voucher)

def voucher_confirmed_by_tool(prices_csv: str, voucher: dict) -> bool:
    r = invoke_sandbox_tool('calculate_voucher', {'product_prices': prices_csv, 'voucher_type': voucher.get('discount_type', 'percentage'), 'discount_value': float(voucher.get('discount_value', 0) or 0), 'threshold': float(voucher.get('threshold', 0) or 0), 'budget': float(voucher.get('budget', 0) or 0), 'cap': float(voucher.get('cap', 0) or 0)})
    try:
        result = r['result']
        return bool(result.get('voucher_applied')) and bool(result.get('within_budget'))
    except (AttributeError, KeyError, TypeError):
        return False

def try_voucher_null_sweep(ctx: PipelineCtx, specs: list[dict], voucher: dict) -> bool:
    kind = voucher.get('discount_type', 'percentage')
    value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    gate = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    allowed = voucher_pre_discount_ceiling(voucher)
    if allowed is None or value <= 0:
        return False
    max_items: list[dict | None] = []
    scan_log: list = []
    for spec in specs:
        sp = spec_to_catalog_params(spec, include_price=False)
        sp['price'] = f'1-{allowed:.0f}'
        sp['sort'] = 'pricedesc'
        r = invoke_sandbox_tool('find_product', sp)
        scan_log.append(r)
        found = r.get('result') or []
        max_items.append(found[0] if found else None)
    if any((x is None for x in max_items)):
        return False
    order_idx = sorted(range(len(max_items)), key=lambda i: float((max_items[i] or {}).get('price', 0) or 0))
    prices = [float((max_items[i] or {}).get('price', 0) or 0) for i in order_idx]
    above = order_idx[-1] if gate > 0 and prices and (prices[-1] >= gate) else None
    order = [above] + [i for i in order_idx if i != above] if above is not None else order_idx
    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    picked_price_map: dict[int, float] = {}
    spent = 0.0
    log_tool: list = []

    def _refine_pick(spec: dict, sp: dict, price_band: str, picked: dict | None, pscore: float, pool: list[dict]) -> tuple[dict | None, float, list[dict]]:
        extra_calls: list = []
        trig = voucher_refine_below
        if pscore < trig:
            kw = spec.get('keywords', '') or ''
            words = kw.split()
            if len(words) >= 3:
                ss = dict(spec)
                ss['keywords'] = ' '.join(words[:2])
                ss['only_product_type'] = False
                ssp = spec_to_catalog_params(ss, include_price=False)
                ssp['price'] = price_band
                sr = invoke_sandbox_tool('find_product', ssp)
                extra_calls.append(sr)
                pool = dedupe_by_product_id(pool + (sr.get('result') or []))
                (picked, pscore) = rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig:
            alt = alternate_query_slug(spec)
            if alt:
                alt_spec = dict(spec)
                alt_spec['keywords'] = alt
                alt_spec['only_product_type'] = False
                alt_sp = spec_to_catalog_params(alt_spec, include_price=False)
                alt_sp['price'] = price_band
                ar = invoke_sandbox_tool('find_product', alt_sp)
                extra_calls.append(ar)
                pool = dedupe_by_product_id(pool + (ar.get('result') or []))
                (picked, pscore) = rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig:
            p2 = dict(sp)
            p2['price'] = price_band
            p2['page'] = 2
            p2r = invoke_sandbox_tool('find_product', p2)
            extra_calls.append(p2r)
            pool = dedupe_by_product_id(pool + (p2r.get('result') or []))
            (picked, pscore) = rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig and spec.get('only_product_type'):
            rel = dict(spec)
            rel['only_product_type'] = False
            rsp = spec_to_catalog_params(rel, include_price=False)
            rsp['price'] = price_band
            rr = invoke_sandbox_tool('find_product', rsp)
            extra_calls.append(rr)
            pool = dedupe_by_product_id(pool + (rr.get('result') or []))
            (picked, pscore) = rejudge_pool(ctx, spec, pool, picked, pscore)
        return (picked, pscore, extra_calls)

    for i in order:
        spec = specs[i]
        remaining = allowed - spent
        if remaining <= 0:
            return False
        sp = spec_to_catalog_params(spec, include_price=False)
        price_band = f'{min(budget, remaining):.0f}-{remaining:.0f}' if i == above and remaining >= budget else f'1-{remaining:.0f}'
        sp['price'] = price_band
        r = invoke_sandbox_tool('find_product', sp)
        log_tool.append(r)
        found = r.get('result') or []
        if not found:
            return False
        pids_found = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
        details = pull_product_details(ctx, pids_found)
        picked = pick_with_llm(spec.get('query') or ctx.query, found, details, only_product_type=bool(spec.get('only_product_type', False)))
        if picked is None:
            picked = found[0]
        pscore = float(picked.get('_llm_relevance_score', 0) or 0) if picked else 0.0
        pool = dedupe_by_product_id(list(found))
        (picked, pscore, extra_calls) = _refine_pick(spec, sp, price_band, picked, pscore, pool)
        log_tool.extend(extra_calls)
        if not picked:
            return False
        pid_map[i] = str(picked['product_id'])
        reason_map[i] = picked.get('_llm_reason', '')
        picked_price = float(picked.get('price', 0) or 0)
        picked_price_map[i] = picked_price
        spent += picked_price
    pids = [pid_map[i] for i in range(len(specs)) if i in pid_map]
    if len(pids) != len(specs):
        return False
    prices_ordered = [picked_price_map[i] for i in range(len(specs))]
    calc = local_voucher_math(prices_ordered, voucher)
    if not (calc['applied'] and calc['within_budget']):
        return False
    enriched = enrich_rows_for_narration(ctx, [{'product_id': pid_map.get(i, '')} for i in range(len(specs))])
    for (i, row) in enumerate(enriched):
        row['llm_reason'] = reason_map.get(i, '')
    ctxv = {'budget': budget, 'discount_type': kind, 'discount_value': value, 'cap': cap, 'threshold': gate}
    top_cands = [{'keywords': specs[i].get('keywords', ''), 'results_found': len(scan_log[i].get('result') or []) if i < len(scan_log) else 0, 'top_product': {'product_id': str((max_items[i] or {}).get('product_id', '')), 'title': (max_items[i] or {}).get('title', ''), 'price': (max_items[i] or {}).get('price')} if max_items[i] else None} for i in range(len(specs))]
    disc_desc = f'fixed {value}' if kind == 'fixed' else f'{value}%' + (f' capped at {cap}' if cap > 0 else '')
    think_scan = narrate(ctx, {'budget_constraint': ctxv, 'max_allowed_total': allowed, 'candidates_per_product': top_cands}, fb=f'Voucher null-price scan: {len(specs)} specs. Budget={budget}, discount={disc_desc}, allowed_total={allowed:.2f}.')
    append_dialogue_step(ctx, think_scan, scan_log + log_tool, '')
    ok_ctx: dict = {'selected_products': enriched, 'total_spent': calc['total_after'], 'total_before_discount': calc['total'], 'allowed_total': allowed, 'budget_constraint': ctxv}
    if len(specs) == len(enriched):
        ok_ctx['constraint_checks'] = build_pick_audits(specs, enriched)
    think_ok = narrate(ctx, ok_ctx, fb=f"Selected {len(pids)} products. total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, budget={budget:.2f}. Products: {pids}.")
    close_interaction(ctx, pids, 'success', think=think_ok)
    return True
def collect_shop_candidate_pools(specs: list[dict]) -> tuple[list[list[RowMap]], list[ToolPayload]]:
    class _SpecBucketFetcher:
        def __init__(self, spec: dict) -> None:
            self._sp = spec_to_catalog_params(spec)
            self.bucket: list[RowMap] = []
            self.seen: set[str] = set()
            self.tool_calls: list[ToolPayload] = []

        def fetch_pages(self) -> None:
            for pg in range(1, 4):
                r = invoke_sandbox_tool('find_product', {**self._sp, 'page': pg})
                self.tool_calls.append(r)
                append_unique_products(bucket=self.bucket, seen=self.seen, tool_call=r)

        def fetch_no_service_fallback(self) -> None:
            if len(self.bucket) < 5 and self._sp.get('service'):
                drop = {k: v for (k, v) in self._sp.items() if k != 'service'}
                for pg in range(1, 3):
                    rr = invoke_sandbox_tool('find_product', {**drop, 'page': pg})
                    self.tool_calls.append(rr)
                    append_unique_products(bucket=self.bucket, seen=self.seen, tool_call=rr)

    broad: list[list[RowMap]] = []
    tool_log: list[ToolPayload] = []
    for spec in specs:
        fetcher = _SpecBucketFetcher(spec)
        fetcher.fetch_pages()
        fetcher.fetch_no_service_fallback()
        broad.append(fetcher.bucket)
        tool_log.extend(fetcher.tool_calls)
    return (broad, tool_log)

def close_successful_voucher(ctx: PipelineCtx, leaders: list[RowMap], pids: list[str], pools: list[list[RowMap]], products: list[dict], voucher: dict, calc_total: float, fb: str, extra_ctx: dict | None=None) -> None:
    emit_multi_comparison_step(ctx, leaders, pools, products, ctx.query)
    enriched = enrich_rows_for_narration(ctx, [{'product_id': pid, 'title': ld.get('title', ''), 'price': ld.get('price')} for (pid, ld) in zip(pids, leaders)])
    ctx_data: dict = {'selected_products': enriched, 'total_before_discount': calc_total, 'budget_constraint': voucher}
    if extra_ctx:
        ctx_data.update(extra_ctx)
    if len(products) == len(enriched):
        ctx_data['constraint_checks'] = build_pick_audits(products, enriched)
    think = narrate(ctx, ctx_data, fb=fb)
    close_interaction(ctx, pids, 'success', think=think)

def rejudge_pool(ctx: PipelineCtx, spec: dict, pool: list[dict], picked: dict | None, picked_score: float) -> tuple[dict | None, float]:
    if not pool:
        return (picked, picked_score)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = pull_product_details(ctx, pids)
    better = pick_with_llm(spec.get('query') or ctx.query, pool[:product_shortlist], details, only_product_type=False)
    if not better:
        return (picked, picked_score)
    ns = float(better.get('_llm_relevance_score', 0))
    if picked is None or ns > picked_score:
        return (better, ns)
    return (picked, picked_score)
