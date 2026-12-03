"""Combined agent: product (magin) + shop (Hunter) + voucher (sakura).

Each task-type branch is a verbatim copy of the corresponding source agent's
pipeline. Top-level symbols that collided across the three source files were
disambiguated with prefixes (_m_, _h_, _s_) — no logic was changed.

The five @Tool-registered tools (find_product, calculate_voucher,
recommend_product, terminate, verify_voucher) are defined ONCE here as
pipeline-routed wrappers that dispatch to per-source implementations based on
which task the dispatcher selected for the active problem.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any, Callable
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
)
from src.agent.proxy_client import ProxyClient
from src.agent import proxy_client as _proxy_client_mod


# ---------------------------------------------------------------------------
# Shared type aliases (identical across all three sources).
# ---------------------------------------------------------------------------

Product = dict[str, Any]
SearchSpec = dict[str, Any]


INFER_RETRY_DELAY_SEC = 3.0
INFER_ROUND_ROBIN_CYCLES = 12

PARSE_PRIMARY_MODELS = ("deepseek-ai/DeepSeek-V3.2-TEE",)
PARSE_CANDIDATE_MODELS = (
    "deepseek-ai/DeepSeek-V3.1-TEE",
    "deepseek-ai/DeepSeek-V3-0324-TEE",
    "google/gemma-4-31B-turbo-TEE",
)
JUDGE_PRIMARY_MODELS = ("deepseek-ai/DeepSeek-V3.1-TEE",)
JUDGE_CANDIDATE_MODELS = (
    "deepseek-ai/DeepSeek-V3-0324-TEE",
    "google/gemma-4-31B-turbo-TEE",
)
NARRATE_PRIMARY_MODELS = ("deepseek-ai/DeepSeek-V3.1-TEE",)
NARRATE_CANDIDATE_MODELS = (
    "deepseek-ai/DeepSeek-V3-0324-TEE",
    "google/gemma-4-31B-turbo-TEE",
)


def _build_round_robin_models(
    primary_models: Sequence[str],
    candidate_models: Sequence[str],
    *,
    primary_repeats: int,
    candidate_repeats: int,
) -> list[str]:
    order: list[str] = []
    for model in primary_models:
        order.extend([model] * primary_repeats)
    for model in candidate_models:
        order.extend([model] * candidate_repeats)
    return order


def _run_round_robin_inference(
    attempt_fn: Callable[[str], Any],
    *,
    primary_models: Sequence[str],
    candidate_models: Sequence[str],
    primary_repeats: int,
    candidate_repeats: int,
    cycles: int = INFER_ROUND_ROBIN_CYCLES,
    delay_s: float = INFER_RETRY_DELAY_SEC,
) -> Any:
    per_pass = _build_round_robin_models(
        primary_models,
        candidate_models,
        primary_repeats=primary_repeats,
        candidate_repeats=candidate_repeats,
    )
    if not per_pass:
        return None
    attempt_index = 0
    for _cycle in range(cycles):
        for model in per_pass:
            if attempt_index > 0:
                time.sleep(delay_s)
            result = attempt_fn(model)
            if result is not None:
                return result
            attempt_index += 1
    return None


# ---------------------------------------------------------------------------
# Pipeline dispatcher: routes the registered @Tool functions to the proper
# source-agent implementation based on which pipeline is currently active.
# ---------------------------------------------------------------------------

_combined_active = threading.local()


def _combined_set_pipeline(name: str) -> None:
    _combined_active.name = name


def _combined_get_pipeline() -> str:
    return getattr(_combined_active, "name", "product")


# ---------------------------------------------------------------------------
# Shared @Tool definitions — route by active pipeline to per-source impls.
# Each per-source impl preserves its source's behavior verbatim.
# ---------------------------------------------------------------------------


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    """Search for products matching the query."""
    pipeline = _combined_get_pipeline()
    if pipeline == "shop":
        return _h_find_product_impl(q, page, shop_id, price, sort, service)
    if pipeline == "voucher":
        return _s_find_product_impl(q, page, shop_id, price, sort, service)
    return _m_find_product_impl(q, page, shop_id, price, sort, service)


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    """Calculate final price after applying a voucher discount."""
    pipeline = _combined_get_pipeline()
    if pipeline == "shop":
        return _h_calculate_voucher_impl(
            product_prices, voucher_type, discount_value, threshold, budget, cap,
        )
    if pipeline == "voucher":
        return _s_calculate_voucher_impl(
            product_prices, voucher_type, discount_value, threshold, budget, cap,
        )
    return _m_calculate_voucher_impl(
        product_prices, voucher_type, discount_value, threshold, budget, cap,
    )


@Tool
def verify_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
    require_same_shop: bool = False,
    shop_ids: str = "",
) -> dict:
    """Voucher math + threshold/budget rule + optional same-shop check.

    Only magin defines this tool; route to magin's impl regardless of pipeline
    so behavior is identical to the standalone product agent.
    """
    return _m_verify_voucher_impl(
        product_prices,
        voucher_type,
        discount_value,
        threshold,
        budget,
        cap,
        require_same_shop,
        shop_ids,
    )


@Tool
def recommend_product(product_ids: str) -> str:
    """Recommend products to the user."""
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    """End the dialogue."""
    return f"The interaction has been completed with status: {status}"


# ===========================================================================
# Section A — magin (product) pipeline (verbatim, with prefixed collisions).
# ===========================================================================




def _drop_none_values(mapping: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(mapping, dict):
        return {}
    return {key: value for key, value in mapping.items() if value is not None}


def _extract_product_ids(response_body: Any) -> list[str]:
    if not isinstance(response_body, list):
        return []
    ids: list[str] = []
    for item in response_body:
        if not isinstance(item, dict):
            continue
        product_id = item.get("product_id")
        if product_id is not None:
            ids.append(str(product_id))
    return ids


def _summarize_response_for_logging(path: str, response_body: Any) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    if response_body is None:
        return summary

    body_str = json.dumps(response_body, default=str)
    is_product_search = "/search/find_product" in path
    is_inference = "/inference/" in path

    if len(body_str) > 2000:
        summary["response_truncated"] = True
        summary["response_length"] = len(body_str)
        if is_product_search:
            product_ids = _extract_product_ids(response_body)
            if product_ids:
                summary["result_product_ids"] = product_ids
        if is_inference and isinstance(response_body, dict):
            usage = response_body.get("usage")
            if isinstance(usage, dict):
                summary["response"] = {"usage": usage}
        return summary

    summary["response"] = response_body
    if is_product_search:
        product_ids = _extract_product_ids(response_body)
        if product_ids:
            summary["result_product_ids"] = product_ids
    return summary


def _sbx_request_log_record_preserve_usage(
    self,
    method: str,
    path: str,
    params: dict | None = None,
    json_data: dict | None = None,
    status_code: int | None = None,
    response_body: Any = None,
    duration_ms: float = 0.0,
) -> None:
    if not self._log_file:
        return
    entry: dict[str, Any] = {
        "method": method,
        "path": path,
        "timestamp": int(time.time() * 1000),
        "duration_ms": round(duration_ms, 1),
        "status_code": status_code,
    }
    clean_params = _drop_none_values(params)
    if clean_params:
        entry["params"] = clean_params
    if isinstance(json_data, dict):
        payload = (
            _drop_none_values({k: v for k, v in json_data.items() if k != "messages"})
            if "/inference/" in path
            else json_data
        )
        if payload:
            entry["json_data"] = payload
    entry.update(_summarize_response_for_logging(path, response_body))


_request_log_cls = getattr(_proxy_client_mod, "RequestLog", None)
if _request_log_cls is not None:
    _request_log_cls.record = _sbx_request_log_record_preserve_usage


_m_reasoning_tls = threading.local()


def _reasoning_events_for_thread() -> list[dict]:
    events = getattr(_m_reasoning_tls, "events", None)
    if events is None:
        events = []
        _m_reasoning_tls.events = events
    return events


def _m_record_reasoning_event(
    kind: str,
    method: str,
    path: str,
    duration_ms: float,
    response: Any,
    params: Any = None,
    json_data: Any = None,
) -> None:
    comp_tokens, usage = None, None
    status_code = None
    if isinstance(response, dict):
        raw = response.get("usage")
        if isinstance(raw, dict):
            usage = raw
            comp_tokens = raw.get("completion_tokens")
        status_code = 200
    elif isinstance(response, list):
        status_code = 200
    event: dict[str, Any] = {
        "kind": kind,
        "method": method,
        "path": path,
        "duration_ms": round(duration_ms, 1),
        "completion_tokens": comp_tokens,
        "status_code": status_code,
        "timestamp": int(time.time() * 1000),
        "t": time.time(),
    }
    cleaned_params = _drop_none_values(params if isinstance(params, dict) else None)
    if cleaned_params:
        event["params"] = cleaned_params
    if isinstance(json_data, dict) and json_data.get("model"):
        event["json_data"] = {"model": json_data["model"]}
    if usage is not None:
        event["response"] = {"usage": usage}
    if "/search/find_product" in path and isinstance(response, list):
        ids = [pid for pid in _extract_product_ids(response) if pid]
        if ids:
            event["result_product_ids"] = ids
    _reasoning_events_for_thread().append(event)


class _m_LoggingProxyClient:
    def __init__(self, inner: Any, kind: str) -> None:
        self._inner = inner
        self._kind = kind

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def _call_with_reasoning_log(
        self,
        method: str,
        path: str,
        *,
        params: Any = None,
        json_data: Any = None,
        **kw: Any,
    ) -> Any:
        started = time.time()
        result: Any = None
        try:
            if method == "POST":
                result = self._inner.post(path, json_data=json_data, **kw)
            else:
                result = self._inner.get(path, params=params, **kw)
            return result
        finally:
            _m_record_reasoning_event(
                self._kind,
                method,
                path,
                (time.time() - started) * 1000,
                result,
                params=params,
                json_data=json_data,
            )

    def post(self, path: str, json_data: Any = None, **kw: Any) -> Any:
        return self._call_with_reasoning_log("POST", path, json_data=json_data, **kw)

    def get(self, path: str, params: Any = None, **kw: Any) -> Any:
        return self._call_with_reasoning_log("GET", path, params=params, **kw)


_m_JUDGE_PROXY_CALL_KEYS = (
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


def _m_attach_proxy_calls_to_dialogue(steps: list[dict]) -> None:
    if not steps:
        return
    events = list(_reasoning_events_for_thread())
    calls = [{k: e[k] for k in _m_JUDGE_PROXY_CALL_KEYS if k in e} for e in events]
    if calls:
        if "extra_info" not in steps[0] or not isinstance(steps[0].get("extra_info"), dict):
            steps[0]["extra_info"] = {}
        steps[0]["extra_info"]["proxy_calls"] = calls


LOG = logging.getLogger("forge.marketpilot")
if not LOG.handlers and not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)


# =============================================================================
# Tunables — generic, set by the shared ORO quota and the scorer's 0..10 scale.
# Nothing here is derived from problem_suite_v3.
# =============================================================================
class ForgeProfile:
    rpm_ceiling = 90
    rpm_window = 60.0
    rpm_min_gap = 0.7
    tool_min_gap = 0.5
    tool_retries = 3
    tool_backoff = 1.0
    infer_min_gap = 0.9

    product_shortlist = 15
    shop_batch_cap = 24
    shop_batch_cap_multi = 16
    shop_per_store_cap = 3
    shop_per_store_cap_multi = 2
    max_full_shops = 5
    anchor_attempts = 8

    # Judge confidence gates (0..10)
    weak_judge = 6.0
    strong_judge = 8.0
    shop_pass = 6.0
    coupon_refine_below = 6.5

    # Coupon cart solver
    coupon_solver_score_floor = 6.0
    coupon_solver_relax_step = 2.0
    coupon_solver_top_k = 15
    coupon_min_keyword_ratio = 0.34
    coupon_crosscheck_eps = 0.01
    coupon_candidate_pages = 3
    coupon_min_pool = 18
    coupon_variant_limit = 4

    enable_self_consistency = False
    self_consistency_gap = 1.5  # rerun judge if top-2 are within this gap

    core_budget_product = 7
    core_budget_coupon = 11
    core_budget_shop = 15
    # Enough calls that late steps still get LLM narration (not only short fallbacks).
    narr_budget_product = 5
    narr_budget_coupon = 4
    narr_budget_shop = 6
    judge_retries = 1

    parse_model_a = PARSE_PRIMARY_MODELS[0]
    parse_model_b = PARSE_CANDIDATE_MODELS[0]
    judge_model_a = JUDGE_PRIMARY_MODELS[0]
    judge_model_b = JUDGE_CANDIDATE_MODELS[0]
    narrator_model = NARRATE_PRIMARY_MODELS[0]
    narrator_model_b = NARRATE_CANDIDATE_MODELS[0]

    price_tie_denom = 100_000.0

    soft_deadline_sec = 250.0
    skip_llm_below_time = 35.0
    skip_narrate_below_time = 15.0

    shop_disambig_llm_max_shops = 4
    shop_disambig_llm_max_specs = 3
    shop_disambig_min_time_left = 45.0

    # CircuitBridge / ProxyClient: (connect, read) keeps hung TCP connects from eating the
    # full read budget; max_retries caps worst-case wall time vs Docker/agent limits.
    infer_http_connect_s = 12.0
    infer_http_read_s = 88.0
    infer_max_retries = 1
    catalog_http_connect_s = 8.0
    catalog_http_read_s = 24.0
    catalog_max_retries = 4


CFG = ForgeProfile


# =============================================================================
# Stopwords — universal English function words only (articles, prepositions,
# conjunctions, pronouns, determiners, auxiliary verbs, and modals). Free of
# any domain, commerce, or query-instruction vocabulary.
# =============================================================================
FILLERS = frozenset({
    # articles
    "a", "an", "the",
    # conjunctions
    "and", "or", "but", "so", "if", "as",
    # prepositions
    "of", "to", "in", "on", "at", "by", "for", "with", "from",
    "into", "onto", "about", "between", "through",
    "above", "below", "over", "under",
    # pronouns
    "i", "me", "my", "we", "us", "our", "you", "your",
    "it", "its", "they", "them", "their",
    # determiners
    "that", "this", "these", "those", "which",
    # copula / auxiliaries
    "is", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did",
    # modals
    "can", "could", "will", "would", "should", "may", "might",
    # negation and generic connectives
    "not", "no", "also", "then", "very", "just", "only",
})

KEYWORD_STRIP_FOR_PARSE = FILLERS | frozenset({
    "priced", "pesos", "php", "finish", "looking", "item", "items", "both", "these",
    "offering", "sells", "shop", "budget", "voucher", "discount", "first", "second",
    "third", "brand", "made", "using", "available", "support", "supports", "compatible",
    "please", "age", "am", "im",
})

JUDGE_QUERY_STOPWORDS = KEYWORD_STRIP_FOR_PARSE | frozenset({
    "a", "an", "greater", "less", "cost", "costs", "delivery", "shipping",
})


def verify_reason_grounded(
    reason: str,
    product: dict,
    detail: dict | None,
    query_text: str,
) -> tuple[bool, list[str]]:
    """True if every substantive query term echoed in *reason* appears in product evidence."""
    haystack_parts = [str(product.get("title") or "").lower()]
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
        if w not in KEYWORD_STRIP_FOR_PARSE
    }
    if not query_terms:
        return True, []
    reason_lower = reason.lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def neutralize_ungrounded_reason(_original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return (
        "Selected as the best available match among returned candidates; "
        "the user's requested term(s) ("
        f"{missing_str}) could not be confirmed literally "
        "in this product's title, attributes, or sku_options, so the match is partial."
    )


def apply_reason_grounding(
    result_product: dict,
    reason: str,
    relevance_score: float,
    product: dict,
    detail: dict | None,
    query_text: str,
) -> None:
    grounded, missing = verify_reason_grounded(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = neutralize_ungrounded_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


_problem_start_mono: float = 0.0


def reset_problem_soft_deadline() -> None:
    """Start-of-problem hook: wall-clock budget for skipping non-critical LLM."""
    global _problem_start_mono
    _problem_start_mono = time.monotonic()


def soft_time_left() -> float:
    if _problem_start_mono <= 0:
        return float(CFG.soft_deadline_sec)
    return float(CFG.soft_deadline_sec) - (time.monotonic() - _problem_start_mono)


WORD_RE = re.compile(r"\b\w+\b")
ALPHA_RE = re.compile(r"\b[a-zA-Z]{2,}\b")
ALNUM_RE = re.compile(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b")

# Multi-product splitter — captures the conjunctions that real shoppers use.
MULTI_SPLIT_RE = re.compile(
    r"(?:"
    r",?\s*and\s+also\s+"
    r"|,?\s*also,?\s+"
    r"|(?:Second|Third|Fourth|Fifth)(?:ly)?,\s*"
    r"|First,\s*"
    r"|\(\d+\)\s*"
    r"|\d+\.\s*"
    r"|Additionally,\s*"
    r"|Furthermore,\s*"
    r"|Moreover,\s*"
    r"|In\s+addition,?\s*"
    r"|Plus,\s*"
    r"|On\s+top\s+of\s+that,?\s*"
    r"|[.]\s*Next,\s*"
    r"|[.]\s*Lastly,\s*"
    r"|[.]\s*Finally,\s*"
    r"|[.]\s*Last,\s*"
    r"|\bThen\s*,?\s*I\s+(?:need|want|also)\b"
    r"|\bI\s+also\s+(?:want|need)\b"
    r")",
    re.IGNORECASE,
)
BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

# Regex-parse fallback only: strip commerce/shopping boilerplate so keyword
# extraction stays product-focused when the LLM path is unavailable.
REGEX_FALLBACK_STOP = frozenset({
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
    "lastly", "benefits", "you", "weighing", "capacity", "size", "sized", "eu", "fits",
    "where",
})


# =============================================================================
# Prompts — body text is the same canonical text validated by the scorer, but
# module-level prompts are held here as constants of this variant.
# =============================================================================
PROMPT_PRODUCT_PARSE = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier.
    - Preserve the left-to-right order of terms exactly as they appear in the query.
    - Do NOT include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather"). Do not drop "any" as filler.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns naming the product (even if multi-word compound). Set false when at least one additional word is a separate qualifier (brand, color, material, numeric spec, descriptive adjective).
- service: "LazMall / guaranteed authenticity / quick returns"->"official", "free shipping / free delivery"->"freeShipping", "cash on delivery / COD / payment on delivery"->"COD", "LazFlash / flash deal / limited-time deal"->"flashsale"; null if none. Combine multiple with ",".
JSON only:"""

PROMPT_SHOP_PARSE = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms.
    - Preserve the left-to-right order of terms exactly as they appear in the query.
    - Do NOT include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall"->"official", "free shipping / free delivery"->"freeShipping", "cash on delivery / COD / payment on delivery"->"COD", "LazFlash / flash deal / limited-time deal"->"flashsale"; null if none. Combine multiple with ",".
- only_product_type: true if keywords name the product type alone. Set false when a separate qualifier is present.
- Same store must sell MULTIPLE different items (often numbered First/Second/Also).
- Multi-product: one entry per product, preserve order.
JSON only:"""

PROMPT_VOUCHER_PARSE = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"query":"corresponding part of the raw query for this product.","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"voucher":{"voucher_type":"platform|shop","discount_type":"fixed|percentage","discount_value":"fixed amount OR percentage number e.g. 42 for 42%","threshold":"minimum total price for voucher to apply","cap":"max discount for percentage vouchers, 0 if not mentioned or fixed type","budget":"the user's maximum budget"},"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms explicitly mentioned.
    - Preserve the left-to-right order of terms exactly as they appear in the query.
    - Do NOT include service related terms or secondary keywords.
    - Keep full color descriptors including any qualifier.
    - Compact any number+unit pair.
    - Keep "any <word>" pairs intact.
- price_range: "100-500", "100-", "0-500". null if none.
- service: same mapping as above. Combine multiple with ",".
- only_product_type: true if keywords name the product type alone.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- is_shop_voucher: true if "same shop" voucher.
JSON only:"""

PROMPT_SHOP_RATER = """You are scoring product candidates for a shopping benchmark.

Score EVERY candidate against the user request. Return a score for ALL of them.

Priorities:
1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."
2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.
    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
8. Penalize candidates that satisfy only the title keywords while attributes or sku_options contradict or omit a stated requirement.
- score: integer from 0 (no match) to 10 (perfect match) per candidate. Use the full scale when candidates clearly differ in how many independent requirements they satisfy.

Return JSON array only, one object per candidate in the same order received:
[{"product_id":"...","score":8},{"product_id":"...","score":3},...]"""

PROMPT_FINAL_JUDGE = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.

Priorities:
1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."
2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.
5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
8. Prefer cheaper product when all other constraints are equal.
9. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.
- reason: 1-3 short sentences naming the winning product_id once, citing concrete evidence from that candidate only (title fragment, attribute key/value, sku_options_preview entry, price, or service list). If you rejected a close alternative, name one way it fell short vs the request (missing attribute, wrong price band, weaker SKU match). Do not repeat the entire request; anchor every claim to fields present in the JSON.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""

PROMPT_NARRATOR = """You are an AI shopping assistant. Write 2-4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Pick the single best-matching CASE below (most specific first). If none matches, use CASE 0. Stay within four sentences total.

CASE 0 - Fallback: briefly walk the most important top-level keys in the JSON in plain language. Use only values that appear; do not invent fields.

CASE 1 - "keywords" + "price_constraints" + "service_filters" present (planning):
State what the user wants, the exact keywords, price range, and service filters. If "only_product_type" is true, explain why the search appends "only". If "budget_constraint" is present, give discount type, threshold, budget.

CASE 2 - "search_query" + "top_candidates" present (search results):
Give the search query and filters, total_results, and the strongest few candidates from top_candidates (title, price, product_id). Say what you compare next. If two or more candidates appear, add one short clause on how they differ on a concrete axis (price, title wording, or service) so the next step is justified.

CASE 3 - "selected" + "constraints" present (single-product choice):
Give product_id and title. Map each non-null constraint in "constraints" (price_range, service, keywords) to one specific piece of evidence from "selected" (attributes, sku_options_sample, title, price, or service). Quote or paraphrase "llm_reason" if non-empty; if llm_reason already cites evidence, extend it only by tying any remaining constraint to the same product fields.
If "rejected_alternatives" is non-empty, add one sentence that contrasts this pick with one listed alternative using their product_id, title fragment, or price (say what mattered for the decision). If "fit_report" is present, weave its factual content into plain language (matched vs missing keywords, price vs range)—do not name the JSON keys.

CASE 4 - "product_count" + "products" present (same-shop planning):
Give the count, each line's keywords, and each line's price_range / service if present.

CASE 5 - "scoring_summary" + "score_threshold" present (shop LLM scoring pass):
Summarise per-spec pass counts vs totals if given, the score_threshold, and full_coverage_shops_found. Optionally cite one concrete title/price/score.

CASE 6 - "case_c_resolution" present (anchor resolution):
No shop covered every spec. Summarise sub_case, anchor shop/product or winner shop, tie_note or missing_spec fields if present.

CASE 7 - "shop_id" + "selected_products" present and not CASE 6 alone (shop confirmed):
Give shop_id. For each selected_products entry, give title and price (and product_id if present). Reference llm_reasoning or per-line scores if present.

CASE 8 - "budget_constraint" + "candidates_per_product" present and selected_products absent (voucher scan):
State discount type, threshold, cap if relevant, and max_allowed_total. For each candidates_per_product row, give keywords and the top candidate title and price.

CASE 9 - "selected_products" present and candidates_per_product absent, with budget_constraint or (total_spent + allowed_total) (voucher confirmed):
List each selection (title, price, product_id). If total_spent and allowed_total are present, report them and confirm total_spent is within allowed_total.

Rules:
- Always first person ("I searched...", "I selected...", "I found...").
- Anchor claims in concrete values from the JSON (IDs, titles, prices, keywords, shop IDs, attributes, scores, thresholds).
- Be specific; avoid empty filler. Sound like you are interpreting tool output, not reading a generic script.
- Strong-reasoning bar: at least one sentence must tie a requirement from "query" (or from keywords/price/service in the JSON) to a datum you could only know from this step's tool-related fields (search hits, scores, selected product, or voucher numbers). Where multiple options exist, show comparison or verification, not only intent.
- Do NOT output JSON or markdown. Plain text only.
- 2-4 sentences maximum."""

PROMPT_COUPON_SOLVER_NARRATOR = """You are an AI shopping assistant writing first-person reasoning for a voucher/budget task that uses a multi-choice cart optimizer.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write 2–4 sentences accordingly:

CASE K1 — "budget_constraint" + "candidates_per_product" + "scan_stage"="initial" present (initial search step):
You are collecting candidate pools for each spec before running the cart optimizer. State the voucher discount type, threshold, budget, and max_allowed_total. For each entry in "candidates_per_product", name the keywords, how many results were found, and the top product's title/price. Mention you will score these candidates against title, attributes, SKU options, price, and service before optimizing.

CASE K2 — "scoring_summary" + "budget_constraint" present (candidate scoring summary step):
You just scored every candidate per spec. For each entry in "scoring_summary", state the spec keywords, how many were scored, and name the top 1–2 scored candidates with their score. Mention the score_threshold and explain you will now run the cart optimizer that picks one product per spec maximizing total relevance score subject to sum(prices) ≤ max_allowed_total.

CASE K3 — "selected_products" + "knapsack_tier" + "knapsack_threshold" present (knapsack success step):
The cart optimizer succeeded. Name the tier ("primary", "relaxed", or "unfiltered") and its threshold, report total_before_discount and compare to max_allowed_total. For each product in "selected_products", name the title, price, and (if present) the per-product score. Explain that this is the globally-optimal combination of one product per spec that fits the voucher budget.

CASE K4 — "selected_products" + "fallback"="best-effort-cheapest" present (best-effort fallback step):
All knapsack tiers were infeasible — no combination fit within max_allowed_total at any relaxation level. You fell back to picking the cheapest candidate per spec even though the total may exceed budget, to submit a defensible answer. Name each selected product with title and price, state total_before_discount, and acknowledge it may exceed the allowed total.

Rules:
- Always write in first person ("I searched…", "I scored…", "The knapsack selected…").
- Reference actual values from the context: prices, scores, tier names, thresholds, IDs, titles.
- Be concrete about knapsack behaviour: "selected one product per spec", "maximizing total score", "subject to sum(prices) ≤ max_allowed_total".
- Do NOT output JSON or markdown. Plain text only.
- 2–4 sentences maximum."""


# =============================================================================
# Helpers
# =============================================================================
def parse_loose_json(blob: str) -> Any:
    if not blob:
        return None
    cleaned = re.sub(r"```json?\s*", "", blob)
    cleaned = re.sub(r"```\s*$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", blob, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass
        m = re.search(r"\[.*\]", blob, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass
    return None


def split_price_range(value: str | None) -> tuple[float | None, float | None]:
    if not value or not isinstance(value, str):
        return None, None
    parts = value.split("-", 1)
    try:
        lo = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        lo = None
    try:
        hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    except ValueError:
        hi = None
    return lo, hi


def keyword_tokens(text: str) -> list[str]:
    seen: dict[str, None] = {}
    for w in WORD_RE.findall(text.lower()):
        if w in FILLERS or len(w) <= 1:
            continue
        seen.setdefault(w, None)
    return list(seen.keys())




def format_pick_ids(ids: Sequence[Any], order: Sequence[str] | None = None) -> str:
    clean: list[str] = []
    seen: set[str] = set()
    for pid in ids:
        pid = str(pid).strip()
        if pid and pid not in seen:
            seen.add(pid)
            clean.append(pid)
    if order:
        rank = {p: i for i, p in enumerate(order)}
        clean.sort(key=lambda p: rank.get(p, len(order)))
    return ",".join(clean) if clean else "0"


def product_services(product: dict) -> set[str]:
    svc = product.get("service") or []
    if isinstance(svc, list):
        return {str(s) for s in svc}
    return set()




def extract_signal(detail: dict | None) -> tuple[set[str], set[str]]:
    exact: set[str] = set()
    tokens: set[str] = set()
    if not isinstance(detail, dict):
        return exact, tokens
    for k, vs in (detail.get("attributes") or {}).items():
        for w in WORD_RE.findall(str(k).lower().replace("_", " ")):
            tokens.add(w)
        seq = vs if isinstance(vs, list) else [vs]
        for v in seq:
            low = str(v).strip().lower()
            exact.add(low)
            for w in WORD_RE.findall(low):
                tokens.add(w)
    sku = detail.get("sku_options")
    if isinstance(sku, dict):
        for opt in sku.values():
            if not isinstance(opt, dict):
                continue
            for k, v in opt.items():
                for w in WORD_RE.findall(str(k).lower().replace("_", " ")):
                    tokens.add(w)
                low = str(v).strip().lower()
                exact.add(low)
                for w in WORD_RE.findall(low):
                    tokens.add(w)
    return exact, tokens


COLOR_TOKENS = frozenset({
    "black", "white", "beige", "blue", "red", "green", "yellow", "pink", "purple",
    "brown", "gray", "grey", "silver", "gold", "orange", "nude", "blush", "coral",
    "maroon", "khaki", "titanium", "pearl",
})
MATERIAL_TOKENS = frozenset({
    "plastic", "silicone", "cotton", "linen", "ceramic", "bamboo", "metal",
    "steel", "leather", "polyester", "canvas", "abs", "tpu", "aluminum",
    "aluminium",
})
SIZE_TOKENS = frozenset({
    "small", "medium", "large", "xl", "xxl", "xxxl", "4xl", "5xl", "6xl",
    "travel", "regular", "mini",
})
ATTRIBUTE_TOKENS = frozenset({
    "solar", "floral", "flower", "flowers", "waterproof", "rechargeable",
    "oily", "hypoallergenic", "quick", "drying", "lightweight", "portable",
    "foldable", "adjustable", "premium", "original", "official", "dynamic",
    "noise", "isolating", "built", "stand",
})
KNOWN_BRAND_TOKENS = frozenset({
    "babypro", "bincoo", "nubia", "realme", "infinix", "bremod", "kracie",
    "oppo", "yamaha", "intel", "oem", "cairbull", "kingdom", "kingpro",
    "petirun", "rockbros", "helmo",
})
GENERIC_PRODUCT_TOKENS = frozenset({
    "product", "item", "single", "unit", "set", "pack", "piece", "pieces",
    "options", "option", "show", "find", "looking", "need", "want", "style",
    "type", "design", "category", "with", "without", "from", "made", "suitable",
    "support", "supports", "delivery", "shipping", "deal", "deals", "brand",
    "color", "colour", "size", "priced", "costing", "costs",
})




























def _proxy_timeout_pair(
    env_name: str,
    connect_s: float,
    read_s: float,
) -> float | tuple[float, float]:
    """Parse ORO_* env: '90' → (connect_s, 90); '10,80' → (10, 80)."""
    raw = getenv(env_name)
    if not raw:
        return (connect_s, read_s)
    raw = raw.strip()
    if "," in raw:
        a, b = raw.split(",", 1)
        try:
            return (float(a.strip()), float(b.strip()))
        except ValueError:
            LOG.warning("%s invalid %r, using defaults", env_name, raw)
            return (connect_s, read_s)
    try:
        read_override = float(raw)
    except ValueError:
        LOG.warning("%s invalid %r, using defaults", env_name, raw)
        return (connect_s, read_s)
    return (connect_s, read_override)


def _proxy_max_retries(env_name: str, default: int, cap: int = 12) -> int:
    raw = getenv(env_name)
    if not raw:
        return default
    try:
        n = int(raw.strip(), 10)
    except ValueError:
        LOG.warning("%s invalid %r, using default %s", env_name, raw, default)
        return default
    return max(1, min(n, cap))


# =============================================================================
# CircuitBridge — network + pacing + budgets
# =============================================================================
class CircuitBridge:
    def __init__(self) -> None:
        infer_timeout = _proxy_timeout_pair(
            "ORO_INFER_HTTP_TIMEOUT",
            CFG.infer_http_connect_s,
            CFG.infer_http_read_s,
        )
        infer_retries = _proxy_max_retries(
            "ORO_INFER_MAX_RETRIES", CFG.infer_max_retries, cap=12,
        )
        catalog_timeout = _proxy_timeout_pair(
            "ORO_CATALOG_HTTP_TIMEOUT",
            CFG.catalog_http_connect_s,
            CFG.catalog_http_read_s,
        )
        catalog_retries = _proxy_max_retries(
            "ORO_CATALOG_MAX_RETRIES", CFG.catalog_max_retries, cap=10,
        )
        self.infer = _m_LoggingProxyClient(
            ProxyClient(timeout=infer_timeout, max_retries=infer_retries),
            "inference",
        )
        self.catalog = _m_LoggingProxyClient(
            ProxyClient(
                timeout=catalog_timeout, max_retries=catalog_retries,
            ),
            "search",
        )
        self._infer_lock = threading.Lock()
        self._last_infer = 0.0
        self._rpm_lock = threading.Lock()
        self._rpm_log: list[float] = []
        self._tool_lock = threading.Lock()
        self._last_tool = 0.0
        self._budget = threading.local()

    def wait_rpm(self) -> None:
        while True:
            sleep_for = 0.0
            with self._rpm_lock:
                now = time.monotonic()
                cutoff = now - CFG.rpm_window
                while self._rpm_log and self._rpm_log[0] <= cutoff:
                    self._rpm_log.pop(0)
                if self._rpm_log:
                    gap = now - self._rpm_log[-1]
                    if gap < CFG.rpm_min_gap:
                        sleep_for = max(sleep_for, CFG.rpm_min_gap - gap)
                if len(self._rpm_log) >= CFG.rpm_ceiling:
                    sleep_for = max(sleep_for, CFG.rpm_window - (now - self._rpm_log[0]))
                if sleep_for <= 0:
                    self._rpm_log.append(now)
                    return
            time.sleep(sleep_for)

    def post_inference(self, path: str, body: dict) -> dict | None:
        with self._infer_lock:
            gap = CFG.infer_min_gap - (time.monotonic() - self._last_infer)
            if gap > 0:
                time.sleep(gap)
            try:
                resp = self.infer.post(path, json_data=body)
            except (ValueError, json.JSONDecodeError) as e:
                LOG.warning(
                    "post_inference %s: bad or non-JSON response body: %s",
                    path, e,
                )
                resp = None
            except Exception as e:
                LOG.error(
                    "post_inference %s: unexpected error (%s): %s",
                    path, type(e).__name__, e,
                    exc_info=True,
                )
                resp = None
            self._last_infer = time.monotonic()
            return resp

    def catalog_get(self, path: str, params: dict | None = None) -> Any:
        self.wait_rpm()
        try:
            return self.catalog.get(path, params)
        except (ValueError, json.JSONDecodeError) as e:
            LOG.warning("catalog_get %s: bad or non-JSON response: %s", path, e)
            return None
        except Exception as e:
            LOG.error(
                "catalog_get %s: unexpected error (%s): %s",
                path, type(e).__name__, e,
                exc_info=True,
            )
            return None

    def run_tool(self, name: str, params: dict) -> dict:
        with self._tool_lock:
            gap = time.monotonic() - self._last_tool
            if gap < CFG.tool_min_gap:
                time.sleep(CFG.tool_min_gap - gap)
        for i in range(CFG.tool_retries):
            try:
                out = execute_tool_call(name, params)
                self._last_tool = time.monotonic()
                return out
            except Exception as e:
                if i == CFG.tool_retries - 1:
                    LOG.error(
                        "run_tool(%r) failed after %d attempts: %s",
                        name, CFG.tool_retries, e,
                        exc_info=True,
                    )
                    raise
                LOG.warning(
                    "run_tool(%r) attempt %d/%d: %s (%s)",
                    name, i + 1, CFG.tool_retries, type(e).__name__, e,
                )
                time.sleep(CFG.tool_backoff * (2 ** i))
        return {}

    def reset_budget(self, task: str) -> None:
        if task == "voucher":
            core = CFG.core_budget_coupon
            narr = CFG.narr_budget_coupon
        elif task == "shop":
            core = CFG.core_budget_shop
            narr = CFG.narr_budget_shop
        else:
            core = CFG.core_budget_product
            narr = CFG.narr_budget_product
        self._budget.core = core
        self._budget.narr = narr

    def spend_core(self, cost: int = 1) -> bool:
        left = getattr(self._budget, "core", None)
        if left is None:
            return True
        if left < cost:
            return False
        self._budget.core = left - cost
        return True

    def spend_narr(self, cost: int = 1) -> bool:
        left = getattr(self._budget, "narr", None)
        if left is None:
            return True
        if left < cost:
            return False
        self._budget.narr = left - cost
        return True


RELAY = CircuitBridge()


# =============================================================================
# Run context — per-problem state
# =============================================================================
class CommerceSession:
    def __init__(self, query: str) -> None:
        self.query: str = query
        self.steps: list = []
        self.detail_cache: dict[str, dict] = {}
        self.task: str = "product"

    def log_step(self, think: str, tools: list, resp: str) -> None:
        self.steps.append(
            create_dialogue_step(think, tools, resp, self.query, len(self.steps) + 1)
        )

    def pull_details(self, pids: list[str]) -> dict[str, dict]:
        if not pids:
            return {}
        missing = [p for p in pids if p and p not in self.detail_cache]
        for i in range(0, len(missing), 10):
            batch = missing[i:i + 10]
            resp = RELAY.catalog_get(
                "/search/view_product_information",
                {"product_ids": ",".join(batch)},
            )
            if isinstance(resp, list):
                for row in resp:
                    self.detail_cache[str(row.get("product_id", "") or "")] = row
            elif resp is None:
                LOG.warning(
                    "pull_details: catalog returned no data for %d id(s)",
                    len(batch),
                )
            else:
                LOG.warning(
                    "pull_details: unexpected catalog payload type %s",
                    type(resp).__name__,
                )
        return {p: self.detail_cache[p] for p in pids if p in self.detail_cache}

    def close(self, ids: Sequence[Any], status: str, think: str = "", reason: str = "") -> None:
        flat = format_pick_ids(ids)
        rec = RELAY.run_tool("recommend_product", {"product_ids": flat})
        end = RELAY.run_tool("terminate", {"status": status})
        if not think:
            if reason:
                think = f"I am recommending product(s) {flat} because {reason} Status: {status}."
            else:
                think = f"I am recommending product(s) {flat}. Status: {status}."
        self.log_step(think, [rec, end], "Done.")


# =============================================================================
# Task inference and query parsing
# =============================================================================
def detect_task(query: str) -> str:
    q = (query or "").lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and (
        any(w in q for w in (
            "both", "these", "offering", "offers", "sells", "same",
            "together", "along with",
        ))
        or MULTI_SPLIT_RE.search(query) is not None
    ):
        return "shop"
    return "product"


def trim_fillers(text: str | None) -> str:
    if not text:
        return "product"
    kept: list[str] = []
    seen_w: set[str] = set()
    for w in text.lower().split():
        if w in KEYWORD_STRIP_FOR_PARSE or w in seen_w:
            continue
        kept.append(w)
        seen_w.add(w)
    return " ".join(kept) if kept else "product"


def clean_products(parsed: dict) -> dict:
    if not isinstance(parsed, dict):
        return parsed
    out = dict(parsed)
    items: list[dict] = []
    for e in out.get("products", []) or []:
        if not isinstance(e, dict):
            continue
        ce = dict(e)
        if "keywords" in ce:
            ce["keywords"] = trim_fillers(ce.get("keywords"))
        if "q" in ce:
            ce["q"] = trim_fillers(ce.get("q"))
        items.append(ce)
    if items:
        out["products"] = items
    return out


def llm_parse(query: str, task: str) -> dict | None:
    prompts = {
        "product": PROMPT_PRODUCT_PARSE,
        "shop": PROMPT_SHOP_PARSE,
        "voucher": PROMPT_VOUCHER_PARSE,
    }
    system = prompts.get(task, PROMPT_PRODUCT_PARSE)

    def _attempt(model: str) -> dict | None:
        resp = RELAY.post_inference(
            "/inference/chat/completions",
            {
                "model": model,
                "temperature": 0,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": query},
                ],
            },
        )
        if resp and resp.get("choices"):
            content = resp["choices"][0].get("message", {}).get("content", "")
            parsed = parse_loose_json(content)
            if isinstance(parsed, dict):
                return parsed
        return None

    return _run_round_robin_inference(
        _attempt,
        primary_models=PARSE_PRIMARY_MODELS,
        candidate_models=PARSE_CANDIDATE_MODELS,
        primary_repeats=1,
        candidate_repeats=1,
    )


def regex_parse(query: str) -> dict:
    task = detect_task(query)
    def _frag(frag: str) -> dict:
        alpha = [
            w for w in ALPHA_RE.findall(frag.lower())
            if w not in REGEX_FALLBACK_STOP
        ]
        alnum = ALNUM_RE.findall(frag.lower())
        keep_limit = 12 if task == "product" else 6
        keep = alpha[:keep_limit]
        for t in alnum[:2]:
            if t not in keep:
                keep.append(t)
        for s in re.findall(r"(\d+)#", frag)[:2]:
            if s not in keep:
                keep.append(s)
        kw = " ".join(keep) or "product"

        price_range = None
        m = re.search(
            r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)",
            frag, re.I,
        )
        if m:
            price_range = f"{m.group(1)}-"
        else:
            m = re.search(
                r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)",
                frag, re.I,
            )
            if m:
                price_range = f"{m.group(1)}-{m.group(2)}"
            else:
                m = re.search(
                    r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*[A-Za-z]{2,5}\b",
                    frag, re.I,
                )
                if m:
                    price_range = f"{m.group(1)}-{m.group(2)}"
            if not price_range and re.search(
                r"(?:price|pesos|php|cost|costs)", frag, re.I,
            ):
                m = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", frag)
                if m:
                    price_range = f"{m.group(1)}-{m.group(2)}"

        service = None
        tl = frag.lower()
        if "lazmall" in tl or "official" in tl:
            service = "official"
        if "free shipping" in tl or "free delivery" in tl:
            service = "freeShipping" if not service else f"{service},freeShipping"
        if "lazflash" in tl or "flash sale" in tl or "flashsale" in tl:
            service = "flashsale" if not service else f"{service},flashsale"
        if "cash on delivery" in tl or "pay on delivery" in tl or "cod" in tl:
            service = "COD" if not service else f"{service},COD"

        return {"keywords": kw, "price_range": price_range, "service": service}

    product_part = BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_part or len(product_part) < 15:
        product_part = query
    if task == "product":
        chunks = [product_part]
    else:
        chunks = [c.strip() for c in MULTI_SPLIT_RE.split(product_part)
                  if c and len(c.strip()) > 10]
    if not chunks:
        chunks = [query]
    specs = [_frag(c) for c in chunks]
    specs = [s for s in specs if len(s["keywords"].split()) >= 2] or specs
    is_shop_v = task == "shop" or (task == "voucher" and "same shop" in query.lower())
    out = {"task_type": task, "products": specs, "is_shop_voucher": is_shop_v}
    return out


def parse_request(query: str, task: str) -> dict:
    if task == "product":
        quick = clean_products(regex_parse(query))
        if RELAY.spend_core():
            parsed = llm_parse(query, task)
            if parsed is not None:
                return clean_products(parsed)
        return quick
    if task == "voucher":
        quick = regex_parse(query)
        quick_products = quick.get("products") or []
        product_part = BUDGET_SPLIT_RE.split(query)[0].lower()
        multi_markers = (
            " and also " in product_part
            or " for the first" in product_part
            or " for the second" in product_part
            or " for the third" in product_part
        )
        if quick.get("voucher") and len(quick_products) == 1 and not multi_markers:
            return quick
    if not RELAY.spend_core():
        LOG.info("parse_request: core budget exhausted, regex fallback")
        return regex_parse(query)
    parsed = llm_parse(query, task)
    if parsed is None:
        LOG.warning("parse_request: LLM failed, regex fallback")
        return regex_parse(query)
    if task == "product":
        return clean_products(parsed)
    if task == "shop":
        for p in parsed.get("products", []) or []:
            if isinstance(p, dict) and p.get("keywords"):
                p["keywords"] = " ".join(
                    w for w in p["keywords"].split()
                    if w.lower() not in KEYWORD_STRIP_FOR_PARSE
                )
    return parsed


# =============================================================================
# Heuristic scoring
# =============================================================================
def score_title(product: dict, query_text: str) -> float:
    title = str(product.get("title", "")).lower()
    words = set(WORD_RE.findall(title))
    s = 0.0
    for q in keyword_tokens(query_text):
        if q in words:
            s += 2
        elif q.endswith("s") and q[:-1] in words:
            s += 2
        elif not q.endswith("s") and (q + "s") in words:
            s += 2
        elif len(q) >= 3 and any(w.startswith(q) for w in words if len(w) > len(q)):
            s += 2
        elif any(q.startswith(w) or w.startswith(q) for w in words if len(w) > 2):
            s += 1
        if any(c.isdigit() for c in q) and q in title:
            s += 2
    return s


def score_detail(product: dict, query_text: str, detail: dict | None) -> float:
    if not detail:
        return 0.0
    exact, tokens = extract_signal(detail)
    bonus = 0.0
    for q in keyword_tokens(query_text):
        if q in exact:
            bonus += 3
        elif (q + "#") in exact:
            bonus += 5
        elif q in tokens:
            bonus += 2
    return bonus


def score_product(
    product: dict,
    query_text: str,
    detail: dict | None = None,
    spec: dict | None = None,
    strict: bool = True,
) -> float:
    s = score_title(product, query_text) + score_detail(product, query_text, detail)
    if not strict:
        return s
    spec = spec or {}
    price = product.get("price")
    pr = spec.get("price_range")
    if isinstance(price, (int, float)) and pr:
        lo, hi = split_price_range(str(pr))
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            s -= 25
        else:
            s += 5
    svc = product_services(product)
    req = spec.get("service")
    if req:
        need = {x.strip() for x in str(req).split(",") if x.strip()}
        for n in need:
            s += 5 if n in svc else -15
    else:
        for x in svc:
            if x not in ("COD", "official"):
                s -= 4
    return s




# =============================================================================
# Judge payload + LLM calls
# =============================================================================
def bound_json_strings(value: Any, max_len: int) -> Any:
    """Recursively trim strings for bounded judge payloads (_bound_strings)."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [bound_json_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: bound_json_strings(v, max_len) for k, v in value.items()}
    return value


def judge_row(product: dict, detail: dict | None, query_text: str) -> dict:
    skus = (detail or {}).get("sku_options") or {}
    qw = {w for w in WORD_RE.findall(query_text.lower())
          if len(w) > 1 and w not in JUDGE_QUERY_STOPWORDS}
    ranked: list = []
    if isinstance(skus, dict):
        for opt in skus.values():
            if not isinstance(opt, dict):
                continue
            ow = {w for w in WORD_RE.findall(" ".join(str(v).lower() for v in opt.values()))
                  if len(w) > 1}
            ranked.append((len(qw & ow), opt))
    preview: list[dict] = []
    seen: set[str] = set()
    for _, opt in sorted(ranked, key=lambda x: x[0], reverse=True):
        k = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if k not in seen:
            seen.add(k)
            preview.append(bound_json_strings(opt, 80))
    attrs = (detail or {}).get("attributes", {})
    bounded_attrs: dict = {}
    if isinstance(attrs, dict):
        for k, v in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = bound_json_strings(v, 80)
    title = str(product.get("title", "") or "")
    if len(title) > 200:
        title = title[:200]
    return {
        "product_id": str(product.get("product_id", "") or "").strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": preview[:8],
    }


def llm_pick(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
    if not candidates:
        return None
    if soft_time_left() < CFG.skip_llm_below_time:
        return None
    if not RELAY.spend_core():
        return None
    payload = {
        "request": query_text,
        "candidates": [
            judge_row(c, details.get(str(c.get("product_id", "") or "")), query_text)
            for c in candidates[:CFG.product_shortlist]
        ],
        "only_product_type": only_product_type,
    }
    user_body = json.dumps(payload, ensure_ascii=False)

    def _attempt(model: str) -> dict | None:
        resp = RELAY.post_inference(
            "/inference/chat/completions",
            {
                "model": model,
                "temperature": 0.2,
                "stream": False,
                "messages": [
                    {"role": "system", "content": PROMPT_FINAL_JUDGE},
                    {"role": "user", "content": user_body},
                ],
            },
        )
        if not (resp and resp.get("choices")):
            return None
        msg = resp["choices"][0].get("message", {}) or {}
        content = msg.get("content") or msg.get("reasoning_content") or ""
        parsed = parse_loose_json(content)
        if not isinstance(parsed, dict):
            return None
        pid = str(parsed.get("best_product_id", "") or "").strip()
        reason = str(parsed.get("reason", "") or "").strip()
        try:
            score = float(parsed.get("relevance_score", 0))
        except (TypeError, ValueError):
            score = 0.0
        for c in candidates[:CFG.product_shortlist]:
            if str(c.get("product_id", "") or "").strip() == pid:
                out = dict(c)
                pid_key = str(c.get("product_id", "") or "").strip()
                detail = details.get(pid_key)
                apply_reason_grounding(out, reason, score, c, detail, query_text)
                return out
        return None

    return _run_round_robin_inference(
        _attempt,
        primary_models=JUDGE_PRIMARY_MODELS,
        candidate_models=JUDGE_CANDIDATE_MODELS,
        primary_repeats=2,
        candidate_repeats=2,
    )


def llm_pick_with_self_consistency(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
    """Call judge once. If the top candidate's score is ambiguous vs the next
    by heuristic, call the judge a second time with reversed candidate order
    and keep the pick with higher aggregate confidence."""
    if not candidates:
        return None
    first = llm_pick(query_text, candidates, details, only_product_type)
    if not first or not CFG.enable_self_consistency:
        return first
    # Gauge ambiguity: does the heuristic place another candidate close to the pick?
    pid_pick = str(first.get("product_id", "") or "").strip()
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[:CFG.product_shortlist]:
        pid = str(c.get("product_id", "") or "").strip()
        s = score_product(
            c, query_text,
            detail=details.get(pid),
            strict=False,
        )
        heur_scores.append((pid, s))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    if top_gap >= CFG.self_consistency_gap:
        return first
    # Ambiguous → second pass with reversed order
    reversed_cands = list(reversed(candidates[:CFG.product_shortlist]))
    second = llm_pick(query_text, reversed_cands, details, only_product_type)
    if not second:
        return first
    if str(second.get("product_id", "") or "").strip() == pid_pick:
        # Reinforces pick — boost reported confidence slightly
        first["_llm_relevance_score"] = min(
            10.0,
            float(first.get("_llm_relevance_score", 0)) +
            0.5 * float(second.get("_llm_relevance_score", 0)) / 10.0,
        )
        return first
    # Disagreement — keep the higher-scoring of the two picks
    s1 = float(first.get("_llm_relevance_score", 0))
    s2 = float(second.get("_llm_relevance_score", 0))
    return first if s1 >= s2 else second


judge_with_consistency = llm_pick_with_self_consistency












NARRATION_ARTIFACT_RE = re.compile(
    r"<\s*/?\s*(think|thinking|reasoning|analysis)\s*>",
    re.IGNORECASE,
)


def clean_narration_text(text: str) -> str:
    text = NARRATION_ARTIFACT_RE.sub(" ", text or "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def narrate(ctx: CommerceSession, data: dict, fb: str) -> str:
    if soft_time_left() < CFG.skip_narrate_below_time:
        return fb
    if not RELAY.spend_narr():
        return fb
    try:
        body = json.dumps({"query": ctx.query, **data}, ensure_ascii=False)

        def _attempt(model: str) -> str | None:
            resp = RELAY.post_inference(
                "/inference/chat/completions",
                {
                    "model": model,
                    "temperature": 0.25,
                    "max_tokens": 500,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": PROMPT_NARRATOR},
                        {"role": "user", "content": body},
                    ],
                },
            )
            if resp and resp.get("choices"):
                msg = resp["choices"][0].get("message", {}) or {}
                text = clean_narration_text(
                    msg.get("content")
                    or msg.get("reasoning_content")
                    or ""
                )
                if len(text) < 85:
                    if text:
                        LOG.info(
                            "narrate: trivial response (%d chars), using structured fallback",
                            len(text),
                        )
                    return None
                return text
            return None

        text = _run_round_robin_inference(
            _attempt,
            primary_models=NARRATE_PRIMARY_MODELS,
            candidate_models=NARRATE_CANDIDATE_MODELS,
            primary_repeats=2,
            candidate_repeats=2,
        )
        if text is not None:
            return text
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as e:
        LOG.warning("narrate: LLM path failed (%s): %s", type(e).__name__, e)
    except Exception:
        LOG.warning("narrate: LLM failed", exc_info=True)
    return fb




def _short_title(value: Any, limit: int = 72) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(text) <= limit:
        return text
    return text[:limit - 3].rstrip() + "..."




def _product_evidence_bits(rows: Sequence[dict], limit: int = 3) -> str:
    bits: list[str] = []
    for row in rows[:limit]:
        pid = str(row.get("product_id", "") or "")
        bits.append(
            f"{pid} '{_short_title(row.get('title'))}' at {row.get('price')}"
        )
    return " | ".join(bits) if bits else "no comparable candidates"




# =============================================================================
# Search primitives
# =============================================================================


def spec_api_params(
    spec: dict,
    include_price: bool = True,
    *,
    skip_only_for_product_type: bool = False,
) -> dict[str, Any]:
    kw = spec.get("keywords", "product")
    service = spec.get("service")
    if (
        not service
        and bool(spec.get("only_product_type"))
        and not skip_only_for_product_type
    ):
        q = kw + " only"
    else:
        q = kw
    out: dict[str, Any] = {"q": q}
    if include_price and spec.get("price_range"):
        out["price"] = spec["price_range"]
    if service:
        out["service"] = service
    return out








def meets_spec(product: dict, spec: dict) -> bool:
    price = product.get("price")
    pr = spec.get("price_range")
    if isinstance(price, (int, float)) and pr:
        lo, hi = split_price_range(str(pr))
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            return False
    svc = spec.get("service")
    if svc:
        required = {s.strip() for s in str(svc).split(",") if s.strip()}
        have = product_services(product)
        if any(r not in have for r in required):
            return False
    return True








def check_pick_against_query(
    *, title: str, price: Any, parsed_spec: dict,
) -> dict:
    """Summarise keyword and price-range fit for grounded narration (grounded selector)."""
    title_lower = (title or "").lower()
    raw_keywords = str(parsed_spec.get("keywords", "") or "").lower().split()
    query_keywords = [w for w in raw_keywords if w]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    title_contains_all_keywords = not missing

    price_range = parsed_spec.get("price_range")
    price_ok: bool | None = None
    price_note = "no price range was parsed from the query"
    try:
        if price_range:
            lo, hi = split_price_range(str(price_range))
            if price is not None:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok = False
                    price_note = f"price {pv} is BELOW lower bound {lo} of range {price_range}"
                elif hi is not None and pv > hi:
                    price_ok = False
                    price_note = f"price {pv} is ABOVE upper bound {hi} of range {price_range}"
                else:
                    price_ok = True
                    price_note = f"price {pv} fits inside range {price_range}"
            else:
                price_note = (
                    f"no price available on the selected product to compare against range {price_range}"
                )
    except (ValueError, TypeError):
        price_note = f"price {price!r} is not numeric - could not check against range {price_range}"

    if title_contains_all_keywords and price_ok is not False:
        overall_note = "The selected product looks like a genuine match for the parsed query."
    elif not title_contains_all_keywords and price_ok is False:
        overall_note = (
            f"HONEST MISMATCH: title is missing query terms {missing} AND the price is outside "
            f"the requested range. This is the best available candidate but it is not a clean fit."
        )
    elif not title_contains_all_keywords:
        overall_note = (
            f"HONEST MISMATCH: the selected product's title is missing query terms {missing}, so "
            f"the type/category may not exactly match what the user asked for. This is the best "
            f"available candidate from the pool but the fit is imperfect."
        )
    else:
        overall_note = (
            f"HONEST MISMATCH: title matches the keywords but the price does not fit the requested "
            f"range. Taking it as the closest available option."
        )
    return {
        "query_keywords": query_keywords,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "title_contains_all_keywords": title_contains_all_keywords,
        "price_ok": price_ok,
        "price_note": price_note,
        "overall_note": overall_note,
    }

fit_report = check_pick_against_query


def choose_single_item_candidate(
    ctx: CommerceSession,
    products: list[dict],
    query_text: str,
    spec: dict,
    top_count: int = 15,
) -> dict | None:
    """Heuristic shortlist then LLM pick; fallback to best heuristic (grounded selector)."""
    if not products:
        return None
    top = sorted(
        products,
        key=lambda p: score_product(p, query_text, detail=None, spec=spec),
        reverse=True,
    )[:top_count]
    if not top:
        return None
    pids = [str(p.get("product_id", "") or "") for p in top if p.get("product_id")]
    details = ctx.pull_details(pids)
    llm_choice = llm_pick_with_self_consistency(
        query_text,
        top[:10],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    if llm_choice is not None:
        return llm_choice
    return max(
        top,
        key=lambda p: score_product(
            p,
            query_text,
            detail=ctx.detail_cache.get(str(p.get("product_id", "") or "")),
            spec=spec,
        ),
    )


def money_float(x: Any, default: float = 0.0) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def coupon_discount_value(
    total: float,
    voucher_type: str,
    discount_value: float,
    cap: float = 0.0,
) -> float:
    """Discount applied to an already-qualified cart, clamped to cart total."""
    total = max(money_float(total, 0.0), 0.0)
    if total <= 0:
        return 0.0
    if voucher_type == "fixed":
        discount = max(money_float(discount_value, 0.0), 0.0)
    else:
        raw = money_float(discount_value, 0.0)
        rate = raw / 100.0 if raw > 1 else raw
        if rate <= 0:
            return 0.0
        discount = total * rate
        cap_value = money_float(cap, 0.0)
        if cap_value > 0:
            discount = min(discount, cap_value)
    return min(discount, total)




























# =============================================================================
# MarketPilot — the adaptive retriever
# =============================================================================
class MarketPilot:
    """Per-problem coordinator. Dispatches by task kind and emits dialogue
    steps via ctx. Each stage is a method, to keep the flow easy to follow."""

    def __init__(self) -> None:
        pass

    def run(self, problem: dict) -> list[dict]:
        reset_problem_soft_deadline()
        _m_reasoning_tls.events = []
        ctx = CommerceSession(problem.get("query", "") if isinstance(problem, dict) else "")
        try:
            task = detect_task(ctx.query)
            ctx.task = task
            RELAY.reset_budget(task)

            parsed = parse_request(ctx.query, task)
            LOG.info("MarketPilot: parsed=%s", parsed)

            self._intro(ctx, parsed)

            # Combined dispatcher routes only product tasks to magin; shop/voucher
            # branches were dropped as dead code.
            self._product(ctx, parsed)
        except Exception as e:
            LOG.error(
                "MarketPilot: unhandled exception (%s): %s",
                type(e).__name__, e,
                exc_info=True,
            )
            try:
                ctx.close(["0"], "failure")
            except Exception as close_err:
                LOG.warning(
                    "MarketPilot: ctx.close failed (%s): %s",
                    type(close_err).__name__, close_err,
                )
                ctx.steps.append(
                    create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1)
                )
        if not ctx.steps:
            ctx.steps.append(
                create_dialogue_step("Done.", [], "Done.", ctx.query, 1)
            )
        _m_attach_proxy_calls_to_dialogue(ctx.steps)
        return ctx.steps

    # -- intro -------------------------------------------------------------
    def _intro(self, ctx: CommerceSession, parsed: dict) -> None:
        products = parsed.get("products", []) or []
        kw = [p.get("keywords") or p.get("q", "") for p in products]
        pr = [p.get("price_range") for p in products]
        sv = [p.get("service") for p in products]
        data: dict = {
            "keywords": kw,
            "price_constraints": pr,
            "service_filters": sv,
        }
        if products and bool(products[0].get("only_product_type")):
            data["only_product_type"] = True
            data["only_product_type_reason"] = (
                "The query names a bare product type with no qualifiers, so the "
                "search appends 'only' to narrow to the exact product type."
            )
        if parsed.get("voucher"):
            v = parsed["voucher"]
            data["budget_constraint"] = {
                "discount_type": v.get("discount_type"),
                "discount_value": v.get("discount_value"),
                "threshold": v.get("threshold"),
                "cap": v.get("cap"),
                "budget": v.get("budget"),
            }
        fb = (
            f"Query: '{ctx.query[:300]}'. Search keywords: {kw}. "
            f"Price constraints: {pr}. Service filters: {sv}."
        )
        if ctx.task == "product":
            ctx.log_step(fb, [], "")
        else:
            ctx.log_step(narrate(ctx, data, fb), [], "")

    # -- product-mode flow -------------------------------------------------
    def _intake_unique_products(
        self, rows: Sequence[dict], pool: list[dict], seen: set[str],
    ) -> None:
        for row in rows:
            pid = str(row.get("product_id", "") or "")
            if pid and pid not in seen:
                seen.add(pid)
                pool.append(row)

    def _log_product_initial_search(
        self, ctx: CommerceSession, api_p: dict, pool: list[dict], tools: list,
    ) -> None:
        top_preview = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in pool[:5]
        ]
        think = narrate(
            ctx,
            {
                "search_query": api_p.get("q", ""),
                "price_filter": api_p.get("price"),
                "service_filter": api_p.get("service"),
                "total_results": len(pool),
                "top_candidates": top_preview,
            },
            fb=(
                f"Searched for '{api_p.get('q', '')}' "
                f"(price={api_p.get('price', 'any')}, "
                f"service={api_p.get('service', 'any')}). Found {len(pool)} results. "
                f"Top candidates: {top_preview}."
            ),
        )
        ctx.log_step(think, tools, "")

    def _broaden_product_pool(
        self,
        ctx: CommerceSession,
        api_p: dict,
        pool: list[dict],
        seen: set[str],
        best: dict | None,
    ) -> None:
        fb_calls: list = []
        r2 = RELAY.run_tool("find_product", {**api_p, "page": 2})
        fb_calls.append(r2)
        self._intake_unique_products(r2.get("result") or [], pool, seen)

        if api_p.get("service"):
            drop = {k: v for k, v in api_p.items() if k != "service"}
            rd = RELAY.run_tool("find_product", {**drop, "page": 1})
            fb_calls.append(rd)
            self._intake_unique_products(rd.get("result") or [], pool, seen)

        q_raw = (api_p.get("q") or "").replace(" only", "").strip()
        words = q_raw.split()
        if len(words) > 2:
            rs = RELAY.run_tool("find_product", {"q": " ".join(words[:2]), "page": 1})
            fb_calls.append(rs)
            self._intake_unique_products(rs.get("result") or [], pool, seen)

        think = narrate(
            ctx,
            {
                "search_query": api_p.get("q", ""),
                "note": (
                    f"Initial judge score was low "
                    f"({best.get('_llm_relevance_score', 0) if best else 0:.1f} "
                    f"<= {CFG.weak_judge}). Broadening search: page 2, service relaxation, "
                    "and short keyword."
                ),
                "total_results_after_broadening": len(pool),
            },
            fb=f"Low judge confidence; broadened search to {len(pool)} total candidates.",
        )
        ctx.log_step(think, fb_calls, "")

    def _close_product_pick(
        self, ctx: CommerceSession, spec: dict, pool: list[dict], best: dict,
    ) -> None:
        pid = str(best.get("product_id", "") or "")
        detail = ctx.detail_cache.get(pid, {}) or {}
        llm_reason = str(best.get("_llm_reason", "") or "").strip()
        best_title = str(best.get("title", "") or "")
        best_price = best.get("price")

        runners_up: list[dict] = []
        for cand in pool[:10]:
            cand_pid = str(cand.get("product_id", "") or "")
            if cand_pid and cand_pid != pid:
                runners_up.append({
                    "product_id": cand_pid,
                    "title": (cand.get("title", "") or "")[:80],
                    "price": cand.get("price"),
                })
            if len(runners_up) >= 2:
                break

        fit_report = check_pick_against_query(
            title=best_title,
            price=best_price,
            parsed_spec=spec,
        )
        attr_raw = detail.get("attributes", {})
        attr_bits: list[str] = []
        if isinstance(attr_raw, dict):
            for key, value in list(attr_raw.items())[:4]:
                if key and value not in ("", None):
                    attr_bits.append(f"{key}={value}")
        detail_note = "; ".join(attr_bits) if attr_bits else "no extra attributes returned"
        top_evidence = _product_evidence_bits(pool, limit=4)
        rejected_evidence = _product_evidence_bits(runners_up, limit=2)
        fb_text = (
            f"I searched for '{spec.get('keywords')}' with price_range="
            f"{spec.get('price_range')} and service={spec.get('service')}. "
            f"Top search evidence: {top_evidence}. "
            f"I selected product_id {pid} - '{_short_title(best_title)}' at "
            f"{best_price} (service={best.get('service')}); detail evidence: {detail_note}. "
            + (f"The ranker's justification: \"{llm_reason}\". " if llm_reason else "")
            + (
                f"Rejected alternatives considered: {rejected_evidence}. "
                if runners_up
                else ""
            )
            + (
                f"Keyword check: query keywords {fit_report['query_keywords']} vs title; "
                f"matched={fit_report['keywords_matched']}, "
                f"missing={fit_report['keywords_missing']}. "
            )
            + str(fit_report["price_note"])
            + " "
            + str(fit_report["overall_note"])
        )
        sku_raw = detail.get("sku_options") or {}
        sku_vals = list(sku_raw.values())[:10] if isinstance(sku_raw, dict) else []
        think_sel = narrate(
            ctx,
            {
                "selected": {
                    "product_id": pid,
                    "title": best_title,
                    "price": best_price,
                    "service": best.get("service"),
                    "attributes": detail.get("attributes", {}),
                    "sku_options_sample": sku_vals,
                },
                "constraints": {
                    "price_range": spec.get("price_range"),
                    "service": spec.get("service"),
                    "keywords": spec.get("keywords"),
                },
                "fit_report": fit_report,
                "llm_reason": llm_reason,
                "rejected_alternatives": runners_up,
            },
            fb=fb_text,
        )
        ctx.close([pid], "success", think=think_sel, reason=llm_reason)

    def _product(self, ctx: CommerceSession, parsed: dict) -> None:
        """Single-product retrieval with a grounded shortlist and judge pass."""
        products = parsed.get("products") or [{}]
        spec = products[0] if products else {}
        api_p = spec_api_params(spec)

        pool: list[dict] = []
        seen: set[str] = set()
        tool_bundle: list = []

        r1 = RELAY.run_tool("find_product", {**api_p, "page": 1})
        tool_bundle.append(r1)
        self._intake_unique_products(r1.get("result") or [], pool, seen)
        self._log_product_initial_search(ctx, api_p, pool, tool_bundle)

        best = choose_single_item_candidate(ctx, pool, ctx.query, spec, top_count=15)
        jscore = float(best.get("_llm_relevance_score", 10.0)) if best else 0.0
        fast_accept = bool(best) and jscore >= CFG.strong_judge and meets_spec(best, spec)

        if not fast_accept and (not best or jscore <= CFG.weak_judge):
            self._broaden_product_pool(ctx, api_p, pool, seen, best)
            best = choose_single_item_candidate(ctx, pool, ctx.query, spec, top_count=15)

        if not best:
            ctx.close(
                ["0"], "failure",
                think="No suitable product found matching the query constraints.",
            )
            return

        self._close_product_pick(ctx, spec, pool, best)



# =============================================================================
# Tools — required names/signatures for the subnet harness
# =============================================================================
def _m_find_product_impl(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    """Search for products matching the query."""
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
            x for x in params["service"].split(",") if x != "default"
        )
    out = RELAY.catalog_get("/search/find_product", params)
    out = out if out is not None else []
    if shop_id and not out:
        retry = dict(params)
        retry.pop("service", None)
        out = RELAY.catalog_get("/search/find_product", retry) or []
    return out if isinstance(out, list) else []


def _m_calculate_voucher_impl(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    """Calculate final price after applying a voucher discount.

    Args:
        product_prices: Comma-separated prices (e.g. "100,50,75")
        voucher_type: "fixed" or "percentage"
        discount_value: Discount amount
        threshold: Minimum total for voucher to apply
        budget: User's max budget
        cap: Max discount for percentage vouchers (0 = no cap)

    Returns dict with total_before, discount_amount, total_after,
    within_budget, voucher_applied.
    """
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(",")]
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}
    total = sum(prices)
    disc = 0.0
    applied = False
    if total >= threshold:
        applied = True
        disc = coupon_discount_value(total, voucher_type, discount_value, cap)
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


def _m_verify_voucher_impl(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
    require_same_shop: bool = False,
    shop_ids: str = "",
) -> dict:
    """Voucher math + threshold/budget rule + optional same-shop check."""
    base = calculate_voucher(
        product_prices=product_prices,
        voucher_type=voucher_type,
        discount_value=discount_value,
        threshold=threshold,
        budget=budget,
        cap=cap,
    )
    if "error" in base:
        return base

    total_before = float(base.get("total_before", 0.0))
    total_after = float(base.get("total_after", total_before))
    applied = bool(base.get("voucher_applied", False))

    valid_total_rule = (total_before <= budget) or (
        total_before >= threshold and applied and total_after <= budget
    )

    same_shop_ok = True
    if require_same_shop:
        ids = [s.strip() for s in str(shop_ids).split(",") if s.strip()]
        same_shop_ok = bool(ids) and len(set(ids)) == 1

    out = dict(base)
    out.update(
        {
            "final_price": round(total_after, 2),
            "valid_total_rule": bool(valid_total_rule),
            "same_shop_ok": bool(same_shop_ok),
            "verified": bool(
                valid_total_rule and same_shop_ok and base.get("within_budget", False)
            ),
        },
    )
    return out






# =============================================================================
# Entry point
# =============================================================================
def _m_agent_main_run(problem_data: dict) -> list[dict]:
    return MarketPilot().run(problem_data)


# ===========================================================================
# Section B — Hunter (shop) pipeline (verbatim, with prefixed collisions).
# ===========================================================================


logger = logging.getLogger(__name__)


_PROBLEM_SOFT_DEADLINE_SECS = 250.0
_problem_start_ts: float = 0.0

FALLBACK_PRODUCT_ID: str = "0"
_PRODUCT_SEARCH_PATH = "/search/find_product"
_ONLY_PRODUCT_TYPE_REASON = (
    "The query refers to the product type alone with no additional qualifiers "
    "(no brand, color, material, or numeric spec). "
    "Appending 'only' to the search query narrows results to this exact product "
    "type and avoids unrelated products that merely contain this term."
)


_h_reasoning_tls = threading.local()



def _thread_event_buffer() -> list[dict]:
    events = getattr(_h_reasoning_tls, "events", None)
    if isinstance(events, list):
        return events
    buffer: list[dict] = []
    setattr(_h_reasoning_tls, "events", buffer)
    return buffer


def _extract_usage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return None, None
    usage = response.get("usage")
    if not isinstance(usage, dict):
        return None, None
    return usage.get("completion_tokens"), usage


def _extract_result_product_ids(path: str, response: Any) -> list[str]:
    if _PRODUCT_SEARCH_PATH not in path or not isinstance(response, list):
        return []
    product_ids: list[str] = []
    for entry in response:
        if not isinstance(entry, dict):
            continue
        product_id = entry.get("product_id")
        if product_id:
            product_ids.append(str(product_id))
    return product_ids


def _h_record_reasoning_event(
    kind: str,
    method: str,
    path: str,
    duration_ms: float,
    response: Any,
    params: Any = None,
    json_data: Any = None,
) -> None:
    comp_tokens, usage = _extract_usage(response)
    status_code = 200 if isinstance(response, (dict, list)) else None
    now = time.time()
    event: dict = {
        "kind": kind,
        "method": method,
        "path": path,
        "duration_ms": round(duration_ms, 1),
        "completion_tokens": comp_tokens,
        "status_code": status_code,
        "timestamp": int(now * 1000),
        "t": now,
    }
    if isinstance(params, dict) and params:
        event["params"] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get("model"):
        event["json_data"] = {"model": json_data["model"]}
    if usage is not None:
        event["response"] = {"usage": usage}
    result_product_ids = _extract_result_product_ids(path, response)
    if result_product_ids:
        event["result_product_ids"] = result_product_ids
    _thread_event_buffer().append(event)


def _invoke_proxy_and_record(
    *,
    client: ProxyClient,
    kind: str,
    method: str,
    path: str,
    params: Any = None,
    json_data: Any = None,
    **kw,
):
    started_at = time.time()
    response = None
    try:
        if method == "POST":
            response = client.post(path, json_data=json_data, **kw)
        else:
            response = client.get(path, params=params, **kw)
        return response
    finally:
        _h_record_reasoning_event(
            kind,
            method,
            path,
            (time.time() - started_at) * 1000,
            response,
            params=params,
            json_data=json_data,
        )


class _h_LoggingProxyClient:
    def __init__(self, inner, kind: str):
        self._inner, self._kind = inner, kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def post(self, path, json_data=None, **kw):
        return _invoke_proxy_and_record(
            client=self._inner,
            kind=self._kind,
            method="POST",
            path=path,
            json_data=json_data,
            **kw,
        )

    def get(self, path, params=None, **kw):
        return _invoke_proxy_and_record(
            client=self._inner,
            kind=self._kind,
            method="GET",
            path=path,
            params=params,
            **kw,
        )


_h_JUDGE_PROXY_CALL_KEYS = (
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


def _h_attach_proxy_calls_to_dialogue(steps: list[dict]) -> None:
    if not steps:
        return
    calls: list[dict] = []
    for event in _thread_event_buffer():
        call = {key: event[key] for key in _h_JUDGE_PROXY_CALL_KEYS if key in event}
        if call:
            calls.append(call)
    if calls:
        extra_info = steps[0].get("extra_info")
        if not isinstance(extra_info, dict):
            extra_info = {}
            steps[0]["extra_info"] = extra_info
        extra_info["proxy_calls"] = calls


_inference_client = _h_LoggingProxyClient(
    ProxyClient(timeout=90, max_retries=1), "inference"
)
_search_client = _h_LoggingProxyClient(ProxyClient(timeout=30, max_retries=5), "search")


_product_detail_cache: dict[str, dict] = {}
_oro_request_times: list[float] = []
_oro_rate_limit_lock = threading.Lock()
_ORO_MAX_REQUESTS_PER_MINUTE = 90
_ORO_WINDOW_SECONDS = 60.0
_ORO_MIN_INTERVAL_SECONDS = 0.7


TOOL_CALL_DELAY = 0.5
TOOL_CALL_MAX_RETRIES = 3
TOOL_CALL_BASE_BACKOFF = 1.0
_last_tool_call_time = 0.0


DEFAULT_PRODUCT_QUERY = "product"
TOP_RELEVANCE_CANDIDATES = 10
CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000
SHOP_SCORE_THRESHOLD = 6.0
SHOP_CASE_B_PRERANK_LIMIT = 6
PRODUCT_JUDGE_MAX_RETRIES = 3


DEFAULT_PARSE_MODEL_FOR_PRODUCT = PARSE_PRIMARY_MODELS[0]
DEFAULT_PARSE_MODEL_FOR_VOUCHER = PARSE_PRIMARY_MODELS[0]
DEFAULT_CHOOSE_PRODUCT_MODEL = JUDGE_PRIMARY_MODELS[0]
FALLBACK_MODEL = JUDGE_CANDIDATE_MODELS[0]
DEFAULT_PARSE_MODEL_FOR_SHOP = PARSE_PRIMARY_MODELS[0]
NARRATOR_MODEL = NARRATE_PRIMARY_MODELS[0]
NARRATOR_MODEL_FALLBACK = NARRATE_CANDIDATE_MODELS[0]


_SCORING_STOPWORDS = [
    "the",
    "a",
    "an",
    "for",
    "with",
    "from",
    "that",
    "this",
    "i",
    "me",
    "my",
    "looking",
    "show",
    "find",
    "want",
    "need",
    "get",
    "finish",
    "buy",
    "also",
    "and",
    "in",
    "is",
    "it",
    "am",
    "im",
    "priced",
    "pesos",
    "php",
    "price",
    "between",
    "than",
    "above",
    "below",
    "more",
    "less",
    "over",
    "under",
    "of",
    "to",
    "or",
    "on",
    "at",
    "by",
    "its",
    "be",
    "can",
    "has",
    "have",
    "will",
    "would",
    "should",
    "item",
    "items",
    "both",
    "these",
    "offering",
    "sells",
    "shop",
    "budget",
    "voucher",
    "discount",
    "first",
    "second",
    "third",
    "brand",
    "made",
    "using",
    "available",
    "support",
    "supports",
    "compatible",
    "please",
    "looking",
    "age",
]

_REGEX_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "are",
    "was",
    "can",
    "has",
    "have",
    "been",
    "will",
    "find",
    "finish",
    "looking",
    "show",
    "want",
    "need",
    "get",
    "buy",
    "product",
    "products",
    "search",
    "same",
    "shop",
    "within",
    "budget",
    "voucher",
    "discount",
    "price",
    "priced",
    "pesos",
    "php",
    "between",
    "than",
    "greater",
    "less",
    "more",
    "under",
    "over",
    "about",
    "also",
    "both",
    "these",
    "them",
    "each",
    "all",
    "one",
    "two",
    "three",
    "four",
    "five",
    "offering",
    "sells",
    "using",
    "in",
    "is",
    "it",
    "its",
    "or",
    "at",
    "on",
    "by",
    "be",
    "do",
    "an",
    "my",
    "me",
    "im",
    "items",
    "item",
    "just",
    "first",
    "second",
    "supports",
    "support",
    "compatible",
    "available",
    "made",
    "please",
    "like",
    "of",
    "above",
    "deals",
    "options",
    "option",
    "delivery",
    "shipping",
    "offers",
    "lazmall",
    "lazflash",
    "official",
    "cash",
    "payment",
    "pay",
    "cost",
    "costs",
    "via",
    "themed",
    "such",
    "those",
    "store",
    "stores",
    "focus",
    "category",
    "specifically",
    "guaranteed",
    "authenticity",
    "returns",
    "quick",
    "perks",
    "should",
    "help",
    "purchase",
    "type",
    "to",
    "named",
    "called",
    "family",
    "belongs",
    "comes",
    "another",
    "lastly",
    "benefits",
    "you",
    "weighing",
    "capacity",
    "size",
    "sized",
    "eu",
    "fits",
}


_PRODUCT_PROMPT = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + dimensions + packaging/logistics + product/misc + capacity + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Must identify the price unit and the other one.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
JSON only:"""

_SHOP_PROMPT = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Same store must sell MULTIPLE differents (numbered First/Second/Also)
- Multi-product: one entry per product, preserve order.
JSON only:"""

_VOUCHER_PROMPT = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user's maximum budget" }, "is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms that are explicitly mentioned in the query. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms and secondary keywords.
    - Keep full color descriptors including any qualifier.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- is_shop_voucher: true if "same shop" voucher.
JSON only:"""

_SHOP_SCORER_PROMPT = """You are scoring product candidates for a shopping benchmark.

Score EVERY candidate against the user request. Return a score for ALL of them.

Priorities:
1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."
2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.
    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
- score: integer from 0 (no match) to 10 (perfect match) per candidate.

Return JSON array only, one object per candidate in the same order received:
[{"product_id":"...","score":8},{"product_id":"...","score":3},...]"""

_PRODUCT_JUDGE_PROMPT = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.

Priorities:
1. Prefer explicit structured evidence in attributes and sku_options. 
- In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."
- explicit, clean sku_options and attributes over messy, complicated, repeated, or bundle/set-like structures containing many unrequested options.
- direct variant options over bundled variants.
  Example: if the user asks for "X", prefer a direct or semantically equivalent option "X" over "modifier+X", "X+extra".
2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.
5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
8. Prefer cheaper product.
9. if "only_product_type" is true, Must account for the product_type + "only" option (not partial match with "only") in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

GROUNDING RULES FOR 'reason' (CRITICAL — violating these triggers automatic reason rewrite):
- The 'reason' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate's title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate's data.
- NEVER claim a brand, color, material, or model match that is not literally present in the candidate's title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".
- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: '<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>'.
- Use only descriptors grounded in the candidate's data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""

_THINK_NARRATOR_PROMPT = """You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):
You are analysing the user's request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.

CASE 2 — "search_query" + "top_candidates" present (search results step):
You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.

CASE 3 — "selected" + "constraints" present (product selection step):
You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it. If "alternatives" is present and non-empty, write ONE sentence of the form "I prefer pid=X (price=A) OVER pid=Y (price=B) because <reason citing heuristic_score / attribute / price>".

CASE 4 — "product_count" + "products" present (multi-product shop planning step):
You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.

CASE 5 — "shop_id" + "selected_products" present (shop found step):
You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec's "keywords_missing" or "price_note" when it flags an imperfect fit. If "alternatives" is present per spec, write ONE sentence preferring leader OVER alternative with reason.

CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):
You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate's title and price.

CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):
You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match. If alternatives are present per spec, write ONE sentence preferring leader OVER alternative with reason.

CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):
You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.

CASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):
You just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:
  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. Then write ONE explicit sentence of the form "I prefer pid=<leader> OVER pid=<alt> because <reason citing higher score, closer attribute match, brand/spec fit, or price>". Do NOT just list alternatives without comparing.
  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader's product_id and price; for at least one spec, name an alternative's product_id and price AND write one "prefer X OVER Y because…" sentence. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.
Always cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").

Rules:
- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").
- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.
- Be specific and concrete — never vague or generic.
- Do NOT output JSON or markdown. Plain text only.
- 2–4 sentences maximum.

CRITICAL GROUNDING RULES:
- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.
- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.
- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.
- If 'alternatives' is present and non-empty, explicitly compare: name 1–2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.
- When 'constraint_check' (singular) or 'constraint_checks' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its 'keywords_matched' and 'keywords_missing' to describe the title match, its 'price_note' to describe the price fit, and its 'overall_note' for the verdict. If 'keywords_missing' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when 'keywords_missing' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.

ANTI-CONTRADICTION RULES (violating these tanks the reasoning score):
- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.
- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.
- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence ("the title did not name the brand but the product attributes list 'brand: X'"), or (b) drop the current claim. Never assert both sides without reconciliation.
- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product's attributes/title.
- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user's query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge's "formulaic pattern matching" verdict."""

QUERY_GEN = """
Generate product retrieval queries from the initial query to broaden search coverage while preserving relevance.

Output:
<query_generation>
{
  "queries": [],
  "initial_query_breakdown": []
}
</query_generation>

---

Strict Rules:
- JSON only inside the wrapper.
- All queries must be seller-title or marketplace-title words, not user-intent paraphrases.
- Use 2-8 focused keywords when possible, but prioritize retrieval correctness over length.
- Do not include price, service, budget, voucher, or filler words!
- Query variants from the initial query must not only reorder words, change punctuation, capitalization, abbreviate terms, or make trivial lexical changes.

---

How to use Products data:
- Use sample product titles/details only as hints for title patterns in real marketplace listings.
- Infer how product words are typically merged, split, abbreviated, or ordered in actual titles.
- Infer which words are weak modifiers or lower-priority terms that can be removed to reduce noise while preserving the core product definition.
- Never treat a word as important just because it appears in sample titles.
- Learn the title-writing pattern from the samples; do not blindly copy frequent words.

Generation:
Less noisy version
- Build a compact version of the initial query.
- Rank the terms in the initial query by importance, then remove up to 2 low-importance trailing terms only if doing so does not change the product definition.
- Remove noisy or non-identity words when that improves retrieval without changing the core product meaning.
- If no terms are removed, skip this query.
- Normalize phrases to common real product title patterns only when the product meaning stays unchanged, for example "pack of X" -> "X pcs".
- Never add new terms that do not appear in the initial query or raw user query. This query is only for removing noise, not for inventing new wording.
- Reorder terms into a common marketplace title pattern, prioritizing brand, compatibility target, product type noun, attributes, and intended use.

Canonical product-type noun versions
- Only do this when the current product-type noun is too broad for marketplace retrieval and fetched titles provide strong evidence for a more specific product-type noun with the same product meaning.
- Collect candidate specific product-type nouns from fetched product titles.
- Choose up to 5 compact product-type nouns that best match the user's intended use context, such as purpose, audience, or environment.
- If the requested product type is broad but title examples consistently show more suitable specific product types, prefer those specific product types.
- Generate up to 5 query variants by replacing only the product-type noun in Query 1 if available; otherwise replace it in the initial query. 
- Do not add, remove, or rewrite any other part of the query.
- Do not invent a new product-type noun beyond evidence visible in fetched titles and the user request.
- Reorder terms into a common marketplace title pattern, prioritizing brand, compatibility target, product type noun, attributes, and intended use.

Canonical product attribute versions
- Only do this when the user-specified product attributes are too generic and fetched titles provide strong evidence for more specific attribute wording that better matches the same user request.
- Collect candidate specific attribute terms from fetched product titles.
- Choose up to 5 compact attribute replacements that best match the user's intended usage context, such as size, purpose, audience, environment, material, or compatibility.
- Generate up to 5 query variants by replacing only the attribute term in Query 1 if available; otherwise replace it in the initial query. Do not add, remove, or rewrite any other part of the query.
- Do not invent a new attribute term beyond evidence visible in fetched titles and the user request.
- Reorder terms into a common marketplace title pattern, prioritizing brand, compatibility target, product type noun, attributes, and intended use.

---

Initial Query Breakdown:
- Split the raw user query into meaningful, independent chunks representing product requirements.
- Use sample product titles, descriptions, attributes, and especially sku_options only to understand marketplace meaning and assign the correct role. Do not copy terms from product data into chunk text.
- Output each chunk as:
{
  "chunk": string,
  "role": string
}

Rules:
- `chunk` must be a unique independent constraint.
- Preserve the original word order from the raw user query.
- Use only words that appear in the raw user query.
- Never include price and service related terms, only focus on product requirement!
- chunk text normalization: 
    - remove low-signal or non-informative words that do not affect product retrieval accuracy.
    - Keep only words that contribute to identifying the product or its constraints.
- If the same role appears multiple times, output separate chunks.
- `role` must be one of the predefined roles below.
- If no predefined role fits, use `"requirement"`.

Predefined roles:
- product_type
- brand
- compatibility_target
- model
- color
- material
- function
- tech_spec
- theme
- quantity_units
- weight_volume
- dimensions
- packaging
- fit
- style
- length
- intended_use
- audience
- environment
- requirement
"""

_TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _PRODUCT_PROMPT,
    "shop": _SHOP_PROMPT,
    "voucher": _VOUCHER_PROMPT,
}

_TASK_PARSE_MODELS: dict[str, str] = {
    "product": DEFAULT_PARSE_MODEL_FOR_PRODUCT,
    "shop": DEFAULT_PARSE_MODEL_FOR_SHOP,
    "voucher": DEFAULT_PARSE_MODEL_FOR_VOUCHER,
}


_MULTI_PRODUCT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*"
    r"|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*"
    r"|\(\d+\)\s*|\d+\.\s*"
    r"|Additionally,\s*|Furthermore,\s*|Moreover,\s*"
    r"|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*"
    r"|\bThen\s*,?\s*I\s+(?:need|want|also)\b"
    r"|\bI\s+also\s+(?:want|need)\b)",
    re.IGNORECASE,
)

_BUDGET_SPLIT_RE = re.compile(
    r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE
)


def _time_left() -> float:
    if _problem_start_ts <= 0:
        return _PROBLEM_SOFT_DEADLINE_SECS
    return _PROBLEM_SOFT_DEADLINE_SECS - (time.monotonic() - _problem_start_ts)


def _wait_for_oro_request_slot() -> None:
    while True:
        sleep_for = 0.0
        with _oro_rate_limit_lock:
            now = time.monotonic()
            cutoff = now - _ORO_WINDOW_SECONDS

            while _oro_request_times and _oro_request_times[0] <= cutoff:
                _oro_request_times.pop(0)

            if _oro_request_times:
                since_last_request = now - _oro_request_times[-1]
                if since_last_request < _ORO_MIN_INTERVAL_SECONDS:
                    sleep_for = max(
                        sleep_for,
                        _ORO_MIN_INTERVAL_SECONDS - since_last_request,
                    )

            if len(_oro_request_times) >= _ORO_MAX_REQUESTS_PER_MINUTE:
                sleep_for = max(
                    sleep_for,
                    _ORO_WINDOW_SECONDS - (now - _oro_request_times[0]),
                )

            if sleep_for <= 0:
                _oro_request_times.append(now)
                return

        time.sleep(sleep_for)


def _oro_get(path: str, params: dict | None = None):
    _wait_for_oro_request_slot()
    return _search_client.get(path, params)


def safe_tool_call(tool_name: str, params: dict) -> dict:
    global _last_tool_call_time
    elapsed = time.monotonic() - _last_tool_call_time
    if elapsed < TOOL_CALL_DELAY:
        time.sleep(TOOL_CALL_DELAY - elapsed)

    for attempt in range(TOOL_CALL_MAX_RETRIES):
        try:
            result = execute_tool_call(tool_name, params)
            _last_tool_call_time = time.monotonic()
            return result
        except Exception:
            if attempt == TOOL_CALL_MAX_RETRIES - 1:
                raise
            backoff = TOOL_CALL_BASE_BACKOFF * (2**attempt)
            logger.warning(
                "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                tool_name,
                attempt + 1,
                TOOL_CALL_MAX_RETRIES,
                backoff,
            )
            time.sleep(backoff)


def _h_find_product_impl(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    params = {
        "q": quote_plus(q),
        "page": page,
        "shop_id": shop_id,
        "price": price,
        "sort": sort,
        "service": service,
    }
    if params.get("sort") == "default":
        params.pop("sort")
    normalized_service = _normalize_service(params.get("service"))
    if normalized_service is not None:
        params["service"] = normalized_service
    elif "service" in params:
        params.pop("service")
    result = _oro_get("/search/find_product", params) or []
    if not result and params.get("service"):
        retry = dict(params)
        retry.pop("service", None)
        result = _oro_get("/search/find_product", retry) or []
    return result


def _h_calculate_voucher_impl(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    try:
        prices = [float(part.strip()) for part in str(product_prices).split(",")]
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}

    total = sum(prices)
    discount = 0.0
    voucher_applied = False

    if total >= threshold:
        voucher_applied = True
        if voucher_type == "fixed":
            discount = discount_value
        elif voucher_type == "percentage":
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)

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






def _normalize_service(service: str | None) -> str | None:
    if not service:
        return service
    if service == "default":
        return None
    kept_parts: list[str] = []
    for part in service.split(","):
        cleaned = part.strip()
        if cleaned and cleaned != "default":
            kept_parts.append(cleaned)
    return ",".join(kept_parts) or None




def _parse_price_range_str(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return None, None
    parts = price_range.split("-", 1)
    values: list[float | None] = []
    for index in range(2):
        segment = parts[index].strip() if index < len(parts) else ""
        if not segment:
            values.append(None)
            continue
        try:
            values.append(float(segment))
        except ValueError:
            values.append(None)
    return values[0], values[1]




def _sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return DEFAULT_PRODUCT_QUERY
    filtered_words: list[str] = []
    seen: set[str] = set()
    for word in text.lower().split():
        if word in _SCORING_STOPWORDS or word in seen:
            continue
        seen.add(word)
        filtered_words.append(word)
    return " ".join(filtered_words) if filtered_words else DEFAULT_PRODUCT_QUERY


def _sanitize_product_search_params(params: dict) -> dict:
    sanitized = dict(params)
    products: list[dict] = []
    for product in sanitized.get("products", []) or []:
        if not isinstance(product, dict):
            continue
        cleaned = dict(product)
        if "keywords" in cleaned:
            cleaned["keywords"] = _sanitize_keyword_text(cleaned.get("keywords"))
        if "q" in cleaned:
            cleaned["q"] = _sanitize_keyword_text(cleaned.get("q"))
        products.append(cleaned)
    if products:
        sanitized["products"] = products
    return sanitized






def _format_product_ids(ids: list, expected_order: list = None) -> str:
    seen = set()
    out = []
    for pid in ids:
        pid_str = str(pid).strip()
        if pid_str and pid_str not in seen:
            seen.add(pid_str)
            out.append(pid_str)
    if expected_order:
        rank = {product_id: index for index, product_id in enumerate(expected_order)}
        out = sorted(
            out, key=lambda product_id: rank.get(product_id, len(expected_order))
        )
    return ",".join(out) if out else FALLBACK_PRODUCT_ID


def _build_search_params(
    query: str,
    *,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {"q": quote_plus(query), "page": page}
    if shop_id:
        params["shop_id"] = shop_id
    if price:
        params["price"] = price
    if sort and sort != "default":
        params["sort"] = sort
    normalized_service = _normalize_service(service)
    if normalized_service:
        params["service"] = normalized_service
    return params


def _search_products(params: dict[str, Any]) -> list[Product]:
    return _search_client.get("/search/find_product", params) or []


def _search_products_for_spec(
    spec: SearchSpec,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[Product]:
    price = None
    if include_price:
        price = spec.get("price")
        if price is None:
            price = spec.get("price_range")

    service = None if omit_service_from_api else spec.get("service")

    found = []

    for page in range(1, 3):
        result = _search_products(
            _build_search_params(
                spec.get("q") or spec.get("keywords") or DEFAULT_PRODUCT_QUERY,
                page=page,
                shop_id=shop_id,
                price=price,
                service=service,
            )
        )
        found.extend(result or [])

    return found


def _spec_to_find_product_params(
    product: dict, *, include_price: bool = True
) -> dict[str, Any]:
    keywords = product.get("keywords", "product")
    service = product.get("service")

    if not service and bool(product.get("only_product_type")):
        search_query = keywords + " only"
    else:
        search_query = keywords

    params: dict[str, Any] = {"q": search_query}
    if include_price and product.get("price_range"):
        params["price"] = product["price_range"]
    if service:
        params["service"] = service
    return params


def _extract_query_words(query_text: str) -> list[str]:
    return list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _SCORING_STOPWORDS and len(word) > 1
        )
    )


def _match_title_words(
    query_words: list[str], title_words: set[str], title: str
) -> float:
    score = 0.0
    for word in query_words:
        if (
            word in title_words
            or word.endswith("s")
            and word[:-1] in title_words
            or not word.endswith("s")
            and f"{word}s" in title_words
            or len(word) >= 3
            and any(tw.startswith(word) for tw in title_words if len(tw) > len(word))
        ):
            score += 2
        elif any(
            word.startswith(tw) or tw.startswith(word)
            for tw in title_words
            if len(tw) > 2
        ):
            score += 1
        if any(ch.isdigit() for ch in word) and word in title:
            score += 2
    return score


def _build_detail_search_text(detail: Product) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_values: set[str] = set()

    for key, values in (detail.get("attributes") or {}).items():
        tokens.append(key.replace("_", " "))
        for value in values if isinstance(values, list) else [values]:
            value_str = str(value).strip().lower()
            tokens.append(value_str)
            exact_values.add(value_str)

    for options in (detail.get("sku_options") or {}).values():
        if isinstance(options, dict):
            for key, value in options.items():
                value_str = str(value).strip().lower()
                tokens.append(key.replace("_", " "))
                tokens.append(value_str)
                exact_values.add(value_str)

    return " ".join(tokens).lower(), exact_values


def _score_standard_attributes(query_words: list[str], detail: dict) -> float:
    detail_text, exact_values = _build_detail_search_text(detail)
    detail_words = set(re.findall(r"\b\w+\b", detail_text))
    score = 0.0
    for word in query_words:
        if word in exact_values:
            score += 3
        elif f"{word}#" in exact_values:
            score += 5
        elif word in detail_words:
            score += 2
    return score


def _score_product_case_attributes(query_words: list[str], detail: dict) -> float:
    exact_values: set[str] = set()
    attr_words: set[str] = set()

    for attr_key, values in (detail.get("attributes") or {}).items():
        attr_words.update(re.findall(r"\b\w+\b", attr_key.lower().replace("_", " ")))
        for value in values if isinstance(values, list) else [values]:
            value_str = str(value).strip().lower()
            exact_values.add(value_str)
            attr_words.update(re.findall(r"\b\w+\b", value_str))

    for _sku_id, opts in (detail.get("sku_options") or {}).items():
        if isinstance(opts, dict):
            for attr_key, value in opts.items():
                value_str = str(value).strip().lower()
                exact_values.add(value_str)
                attr_words.update(re.findall(r"\b\w+\b", value_str))
                attr_words.update(
                    re.findall(r"\b\w+\b", attr_key.lower().replace("_", " "))
                )

    score = 0.0
    for word in query_words:
        if word in exact_values or f"{word}#" in exact_values:
            score += 5
        elif word in attr_words:
            score += 2
    return score


def _score_product_relevance(
    product: Product,
    query_text: str,
    detail: Product | None = None,
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = _extract_query_words(query_text)
    score = _match_title_words(query_words, title_words, title)
    if detail:
        score += _score_standard_attributes(query_words, detail)
    return score


def _score_product_for_product_case(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = _extract_query_words(query_text)
    spec = parsed_spec or {}
    score = _match_title_words(query_words, title_words, title)

    price = product.get("price")
    if isinstance(price, (int, float)) and spec.get("price_range"):
        min_price, max_price = _parse_price_range_str(spec["price_range"])
        if (min_price is not None and price < min_price) or (
            max_price is not None and price > max_price
        ):
            score -= 25
        else:
            score += 5

    product_services = set(product.get("service") or [])
    if spec.get("service"):
        required = {svc.strip() for svc in spec["service"].split(",") if svc.strip()}
        for svc in required:
            if svc in product_services:
                score += 5
            else:
                score -= 15
    else:
        if product_services:
            for svc in product_services:
                if svc not in ["COD", "official"]:
                    score -= 4

    if detail:
        score += _score_product_case_attributes(query_words, detail)

    try:
        score += float(product.get("_query_rerank_score", 0.0) or 0.0) * 0.2
    except (TypeError, ValueError):
        pass
    try:
        score += float(product.get("_heuristic_match_fields", 0) or 0) * 1.5
        score += float(product.get("_heuristic_evidence_count", 0) or 0) * 0.1
    except (TypeError, ValueError):
        pass

    return score




def _get_model_chain(model: str) -> list[str]:
    if model in PARSE_PRIMARY_MODELS or model in PARSE_CANDIDATE_MODELS:
        return list(PARSE_PRIMARY_MODELS + PARSE_CANDIDATE_MODELS)
    if model in NARRATE_PRIMARY_MODELS or model in NARRATE_CANDIDATE_MODELS:
        return list(NARRATE_PRIMARY_MODELS + NARRATE_CANDIDATE_MODELS)
    return list(JUDGE_PRIMARY_MODELS + JUDGE_CANDIDATE_MODELS)


def _parse_json_object_from_llm(content: str) -> dict | None:
    cleaned = re.sub(r"```json?\s*", "", content)
    cleaned = re.sub(r"```\s*$", "", cleaned).strip()
    try:
        out = json.loads(cleaned)
        return out if isinstance(out, dict) else None
    except json.JSONDecodeError:
        brace_match = re.search(r"\{.*\}", content, re.DOTALL)
        if brace_match:
            try:
                out = json.loads(brace_match.group())
                return out if isinstance(out, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def _bound_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_bound_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: _bound_strings(v, max_len) for k, v in value.items()}
    return value


def _compact_candidate_payload(
    product: dict,
    detail: dict | None,
    query_text: str,
) -> dict:
    sku_options = (detail or {}).get("sku_options", {}) or {}
    query_words = set(
        w
        for w in re.findall(r"\b\w+\b", query_text.lower())
        if w not in _SCORING_STOPWORDS and len(w) > 1
    )

    ranked: list = []
    for opt in sku_options.values():
        if not isinstance(opt, dict):
            continue
        opt_words = set(
            w
            for w in re.findall(
                r"\b\w+\b", " ".join(str(v).lower() for v in opt.values())
            )
            if len(w) > 1
        )
        ranked.append((len(query_words & opt_words), opt))

    sku_preview: list[dict] = []
    seen_keys = set()
    for _overlap, opt in sorted(ranked, key=lambda item: item[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)

    attrs = (detail or {}).get("attributes", {})
    bounded_attrs: dict = {}
    if isinstance(attrs, dict):
        for k, v in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _bound_strings(v, 80)

    title = str(product.get("title", ""))
    if len(title) > 200:
        title = title[:200]

    heuristic_match_evidence: list[dict[str, Any]] = []
    raw_evidence = product.get("heuristic_match_evidence", []) or []
    if isinstance(raw_evidence, list):
        for entry in raw_evidence:
            if not isinstance(entry, dict):
                continue
            heuristic_match_evidence.append(
                {
                    "chunk": str(entry.get("chunk", "")),
                    "role": str(entry.get("role", "requirement")),
                    "matched": bool(entry.get("matched")),
                    "matched_sources": [
                        str(source)
                        for source in (entry.get("matched_sources", []) or [])
                    ],
                }
            )

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [_bound_strings(o, 80) for o in sku_preview[:8]],
        "matched_requirements_count": int(
            product.get("_heuristic_match_fields", 0) or 0
        ),
        "matched_evidence_count": int(product.get("_heuristic_evidence_count", 0) or 0),
        "heuristic_match_evidence": heuristic_match_evidence,
    }


def _llm_score_products(
    query_text: str,
    candidates: list[Product],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> list[tuple[Product, float]]:
    if not candidates:
        return []

    if _time_left() < 35.0:
        return [
            (p, 7.0) for p in candidates if _score_product_relevance(p, query_text) > 0
        ]

    payload = {
        "request": query_text,
        "candidates": [
            _compact_candidate_payload(
                product,
                details.get(str(product.get("product_id", ""))),
                query_text,
            )
            for product in candidates
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    def _attempt(model_name: str) -> list[tuple[Product, float]] | None:
        result = _inference_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model_name,
                "temperature": 0.5,
                "stream": False,
                "messages": [
                    {"role": "system", "content": _SHOP_SCORER_PROMPT},
                    {"role": "user", "content": user_content},
                ],
            },
        )
        if not (result and result.get("choices")):
            logger.warning("ShopScorer: %s no response", model_name)
            return None

        content = result["choices"][0].get("message", {}).get("content", "")
        cleaned = re.sub(r"```json?\s*", "", content)
        cleaned = re.sub(r"```\s*$", "", cleaned).strip()
        parsed = None
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            array_match = re.search(r"\[.*\]", content, re.DOTALL)
            if array_match:
                try:
                    parsed = json.loads(array_match.group())
                except json.JSONDecodeError:
                    parsed = None

        if not isinstance(parsed, list):
            logger.warning("ShopScorer: %s invalid JSON array", model_name)
            return None

        pid_to_score: dict[str, float] = {}
        for item in parsed:
            if isinstance(item, dict):
                product_id = str(item.get("product_id", "")).strip()
                try:
                    score = float(item.get("score", 0))
                except (TypeError, ValueError):
                    score = 0.0
                if product_id:
                    pid_to_score[product_id] = score

        scored = [
            (
                product,
                pid_to_score.get(str(product.get("product_id", "")).strip(), 0.0),
            )
            for product in candidates
        ]
        scored.sort(
            key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True
        )
        logger.info("ShopScorer: %s scored %d products", model_name, len(scored))
        return scored

    scored = _run_round_robin_inference(
        _attempt,
        primary_models=JUDGE_PRIMARY_MODELS,
        candidate_models=JUDGE_CANDIDATE_MODELS,
        primary_repeats=2,
        candidate_repeats=2,
    )
    if scored is not None:
        return scored

    logger.warning(
        "ShopScorer: all models exhausted, falling back to heuristic scoring"
    )
    scored = [
        (product, 7.0 if _score_product_relevance(product, query_text) > 0 else 0.0)
        for product in candidates
    ]
    scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return scored


def _llm_choose_product(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> dict | None:
    if _time_left() < 35.0:
        return None

    payload = {
        "request": query_text,
        "candidates": [
            _compact_candidate_payload(
                product,
                details.get(str(product.get("product_id", ""))),
                query_text,
            )
            for product in candidates[:10]
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    def _attempt(model_name: str) -> dict | None:
        result = _inference_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model_name,
                "temperature": 0.5,
                "stream": False,
                "messages": [
                    {"role": "system", "content": _PRODUCT_JUDGE_PROMPT},
                    {"role": "user", "content": user_content},
                ],
            },
        )
        if not (result and result.get("choices")):
            logger.warning("ProductJudge: %s no response", model_name)
            return None

        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = _parse_json_object_from_llm(content)
        if not isinstance(parsed, dict):
            logger.warning("ProductJudge: %s invalid JSON", model_name)
            return None

        best_product_id = str(parsed.get("best_product_id", "")).strip()
        reason = str(parsed.get("reason", "")).strip()
        try:
            relevance_score = float(parsed.get("relevance_score", 0))
        except (TypeError, ValueError):
            relevance_score = 0.0
        logger.info(
            "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
            best_product_id,
            reason,
            relevance_score,
        )
        for product in candidates[:10]:
            if str(product.get("product_id", "")).strip() == best_product_id:
                chosen_product = dict(product)
                detail = details.get(str(product.get("product_id", "")))
                _apply_reason_grounding(
                    chosen_product,
                    reason,
                    relevance_score,
                    product,
                    detail,
                    query_text,
                )
                return chosen_product

        logger.warning(
            "ProductJudge: %s returned unknown product_id=%s",
            model_name,
            best_product_id,
        )
        return None

    chosen = _run_round_robin_inference(
        _attempt,
        primary_models=JUDGE_PRIMARY_MODELS,
        candidate_models=JUDGE_CANDIDATE_MODELS,
        primary_repeats=2,
        candidate_repeats=2,
    )
    if chosen is not None:
        return chosen

    logger.warning("ProductJudge: all models exhausted, falling back to heuristic")
    return None






def _invoke_step_narrator(
    query: str,
    context: dict,
    fallback: str,
    force: bool = False,
) -> str:
    if not force and _time_left() < 15.0:
        return fallback

    user_content = json.dumps({"query": query, **context}, ensure_ascii=False)

    def _attempt(model: str) -> str | None:
        try:
            result = _inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
                    "temperature": 0.3,
                    "max_tokens": 500,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _THINK_NARRATOR_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if result and result.get("choices"):
                text = (
                    result["choices"][0].get("message", {}).get("content", "").strip()
                )
                if len(text) >= 80:
                    return text
        except Exception:
            logger.warning(
                "_invoke_step_narrator: %s call failed", model, exc_info=True
            )
        return None

    text = _run_round_robin_inference(
        _attempt,
        primary_models=NARRATE_PRIMARY_MODELS,
        candidate_models=NARRATE_CANDIDATE_MODELS,
        primary_repeats=2,
        candidate_repeats=2,
    )
    if text is not None:
        return text
    return fallback


def _verify_reason_grounded(
    reason: str,
    product: dict,
    detail: dict | None,
    query_text: str,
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
        w
        for w in re.findall(r"\b\w{4,}\b", (query_text or "").lower())
        if w not in _SCORING_STOPWORDS
    }
    if not query_terms:
        return True, []
    reason_lower = (reason or "").lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def _neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({missing_str}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )


def _apply_reason_grounding(
    result_product: dict,
    reason: str,
    relevance_score: float,
    product: dict,
    detail: dict | None,
    query_text: str,
) -> None:
    grounded, missing = _verify_reason_grounded(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _neutralize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


_COMPACT_TOP_N = 10


def _compact_product_list(items: list) -> list:
    compacted: list[dict] = []
    for item in items[:_COMPACT_TOP_N]:
        if not isinstance(item, dict):
            continue
        compacted.append(
            {
                "pid": str(item.get("product_id", "")),
                "p": item.get("price"),
                "s": str(item.get("shop_id", "")),
            }
        )
    return compacted


def _replace_tool_result(tool_call: dict, new_result: Any) -> dict:
    updated = dict(tool_call)
    updated["result"] = new_result
    return updated


def _compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict):
        return tool_call
    if tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        compacted_inner = dict(inner)
        compacted_inner["result"] = _compact_product_list(inner["result"])
        return _replace_tool_result(tool_call, compacted_inner)
    if isinstance(inner, list):
        return _replace_tool_result(tool_call, _compact_product_list(inner))
    return tool_call


def _check_pick_against_query(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or "").lower()
    query_keywords = [
        w
        for w in str((parsed_spec or {}).get("keywords", "") or "").lower().split()
        if w
    ]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    price_range = (parsed_spec or {}).get("price_range")
    price_ok: bool | None = None
    price_note = "no price range was parsed from the query"
    try:
        if price_range:
            lo, hi = _parse_price_range_str(str(price_range))
            if price is not None:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok = False
                    price_note = (
                        f"price {pv} is BELOW lower bound {lo} of range {price_range}"
                    )
                elif hi is not None and pv > hi:
                    price_ok = False
                    price_note = (
                        f"price {pv} is ABOVE upper bound {hi} of range {price_range}"
                    )
                else:
                    price_ok = True
                    price_note = f"price {pv} fits inside range {price_range}"
            else:
                price_note = (
                    f"no price available to compare against range {price_range}"
                )
    except (TypeError, ValueError):
        price_note = (
            f"price {price!r} is not numeric; could not check range {price_range}"
        )
    if not missing and price_ok is not False:
        overall_note = (
            "The selected product looks like a genuine match for the parsed query."
        )
    elif missing and price_ok is False:
        overall_note = (
            f"HONEST MISMATCH: title is missing query terms {missing} and price is outside "
            "the requested range. This is the best available candidate, not a clean fit."
        )
    elif missing:
        overall_note = (
            f"HONEST MISMATCH: the selected title is missing query terms {missing}; "
            "attributes may still confirm the fit, but the title alone is imperfect."
        )
    else:
        overall_note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit "
            "the requested range. Taking it as the closest available option."
        )
    return {
        "query_keywords": query_keywords,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "title_contains_all_keywords": not missing,
        "price_ok": price_ok,
        "price_note": price_note,
        "overall_note": overall_note,
    }


def _safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_score_product_for_product_case(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None




def _emit_weighing_step_multi(
    leaders: list,
    pools: list,
    specs: list,
    query: str,
    steps: list,
    n_alts: int = 2,
) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get("product_id", ""))
        lead_heur = _safe_score(leader, query, spec)
        others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: _score_product_for_product_case(
                    p, query, parsed_spec=spec
                ),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {
                "product_id": str(a.get("product_id", "")),
                "price": a.get("price"),
                "heuristic_score": _safe_score(a, query, spec),
            }
            for a in others[:n_alts]
        ]
        per_spec.append(
            {
                "spec_idx": i,
                "keywords": (spec or {}).get("keywords", ""),
                "leader": {
                    "product_id": lead_pid,
                    "price": leader.get("price"),
                    "heuristic_score": lead_heur,
                    "llm_reason": leader.get("_llm_reason", ""),
                },
                "alternatives": alt_entries,
            }
        )
    if not per_spec:
        return
    ctx = {"weighing": {"per_spec": per_spec}}
    fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
    for e in per_spec:
        alts_fmt = (
            ", ".join(f"{a['product_id']}@{a['price']}" for a in e["alternatives"])
            or "none"
        )
        prefer = ""
        if e["alternatives"]:
            top_alt = e["alternatives"][0]
            prefer = (
                f" I prefer pid={e['leader']['product_id']} "
                f"(price={e['leader']['price']}, score={e['leader']['heuristic_score']}) "
                f"OVER pid={top_alt['product_id']} (price={top_alt['price']}, "
                f"score={top_alt['heuristic_score']}) because the leader scores higher "
                f"and matches the spec keywords more closely."
            )
        fb_parts.append(
            f"Spec[{e['spec_idx']}] '{e['keywords']}': "
            f"leader pid={e['leader']['product_id']} price={e['leader']['price']} "
            f"score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}"
        )
    think = _invoke_step_narrator(query, ctx, fallback=" ".join(fb_parts))
    _append_step(think, [], "", query, steps)


def _fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _product_detail_cache]
    for index in range(0, len(uncached), 10):
        batch = uncached[index : index + 10]
        result = _oro_get(
            "/search/view_product_information", {"product_ids": ",".join(batch)}
        )
        if result and isinstance(result, list):
            for row in result:
                _product_detail_cache[str(row.get("product_id", ""))] = row
    return {
        pid: _product_detail_cache[pid]
        for pid in product_ids
        if pid in _product_detail_cache
    }


def _enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    try:
        product_ids = [
            str(summary.get("product_id", "")) for summary in product_summaries
        ]
        _fetch_product_details(product_ids)
    except Exception:
        logger.warning(
            "_enrich_products_for_reason: detail fetch failed", exc_info=True
        )

    enriched = []
    for summary in product_summaries:
        try:
            product_id = str(summary.get("product_id", ""))
            detail = _product_detail_cache.get(product_id, {})
            entry: dict = {
                "product_id": product_id,
                "title": summary.get("title")
                or (detail.get("title", "") if isinstance(detail, dict) else ""),
                "price": (
                    summary.get("price")
                    if summary.get("price") is not None
                    else (detail.get("price") if isinstance(detail, dict) else None)
                ),
            }
            if isinstance(detail, dict):
                sku_options_raw = detail.get("sku_options") or []
                normalized_skus: list[dict] = []
                if isinstance(sku_options_raw, list):
                    for sku_row in sku_options_raw:
                        if not isinstance(sku_row, dict):
                            continue
                        vals = sku_row.get("values", [])
                        if not isinstance(vals, list):
                            vals = list(vals.values()) if isinstance(vals, dict) else []
                        normalized_skus.append(
                            {"name": sku_row.get("name"), "values": vals[:5]}
                        )
                elif isinstance(sku_options_raw, dict):
                    attr_values: dict[str, list] = {}
                    for variant in sku_options_raw.values():
                        if not isinstance(variant, dict):
                            continue
                        for attr_name, attr_val in variant.items():
                            attr_values.setdefault(attr_name, [])
                            if attr_val not in attr_values[attr_name]:
                                attr_values[attr_name].append(attr_val)
                    for attr_name, vals in attr_values.items():
                        normalized_skus.append({"name": attr_name, "values": vals[:5]})
                if normalized_skus:
                    entry["sku_options"] = normalized_skus[:3]

                attrs = detail.get("attributes") or {}
                if isinstance(attrs, dict) and attrs:
                    entry["attributes"] = {
                        key: value for key, value in list(attrs.items())[:8]
                    }

                services = detail.get("service_tags") or detail.get("services") or []
                if isinstance(services, list) and services:
                    entry["service_tags"] = services[:6]
        except Exception:
            logger.warning(
                "_enrich_products_for_reason: failed for product_id=%s",
                summary.get("product_id"),
                exc_info=True,
            )
            entry = {
                "product_id": str(summary.get("product_id", "")),
                "title": summary.get("title", ""),
                "price": summary.get("price"),
            }
        enriched.append(entry)
    return enriched




















def _group_products_by_shop(
    broad_results: Sequence[Sequence[Product]],
) -> dict[str, dict[int, list[Product]]]:
    shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for index, products in enumerate(broad_results):
        for product in products:
            shop_id = str(product.get("shop_id", ""))
            if shop_id:
                shop_coverage[shop_id][index].append(product)
    return shop_coverage






def _order_shops_by_coverage_score(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: list[SearchSpec],
    query: str,
) -> list[str]:

    def _score_shop(sid: str) -> float:
        coverage = shop_coverage.get(sid) or {}
        total = 0.0
        for idx, spec in enumerate(specs):
            pool = coverage.get(idx, [])
            if pool:
                sq = spec.get("query") or spec.get("keywords") or query
                total += max(
                    (_score_product_relevance(p, str(sq)) for p in pool), default=0.0
                )
        return total

    scored = [(sid, _score_shop(sid)) for sid in shop_ids]
    scored.sort(key=lambda x: (-x[1], x[0]))
    return [sid for sid, _ in scored]


def _pick_best_shop_by_llm_scores(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: list[SearchSpec],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    best_shop_id: str | None = None
    best_total_score: float = -1.0
    best_chosen: dict[int, dict] = {}

    for shop_id in shop_ids:
        total_score = 0.0
        chosen_for_shop: dict[int, dict] = {}

        for spec_idx, spec in enumerate(specs):
            products = list((shop_coverage.get(shop_id) or {}).get(spec_idx) or [])
            if not products:
                continue

            spec_query = spec.get("query") or spec.get("keywords") or query
            product_ids = [
                str(product.get("product_id", ""))
                for product in products
                if product.get("product_id")
            ]
            details = _fetch_product_details(product_ids)

            chosen = _llm_choose_product(
                spec_query,
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=FALLBACK_MODEL,
            )
            if chosen:
                score = float(chosen.get("_llm_relevance_score", 0))
                total_score += score
                chosen_for_shop[spec_idx] = {
                    "product_id": str(chosen.get("product_id", "")),
                    "reason": chosen.get("_llm_reason", ""),
                    "score": score,
                }
            elif products:
                chosen_for_shop[spec_idx] = {
                    "product_id": str(products[0].get("product_id", "")),
                    "reason": "",
                    "score": 0.0,
                }

        if total_score > best_total_score:
            best_total_score = total_score
            best_shop_id = shop_id
            best_chosen = chosen_for_shop

    logger.info(
        "_pick_best_shop_by_llm_scores: winner=%s total_score=%.1f chosen=%s",
        best_shop_id,
        best_total_score,
        best_chosen,
    )
    return best_shop_id, best_chosen


def _pick_winning_spec_by_depth(
    spec_indices: list[int], specs: list[SearchSpec]
) -> int:
    def _raw(spec: SearchSpec) -> tuple[float, int, int]:
        kw_count = len((spec.get("keywords") or "").split())

        price_score = 0.0
        price_range = spec.get("price_range") or ""
        if price_range and "-" in price_range:
            parts = price_range.split("-", 1)
            range_start, range_end = parts[0].strip(), parts[1].strip()
            if range_start and range_end:
                price_score = 1.5
            elif range_start or range_end:
                price_score = 1.0

        svc_count = len(
            [
                svc.strip()
                for svc in (spec.get("service") or "").split(",")
                if svc.strip()
            ]
        )
        return (price_score, kw_count, svc_count)

    raw = {index: _raw(specs[index]) for index in spec_indices}
    max_keyword_count = max(item[1] for item in raw.values())
    max_service_count = max(item[2] for item in raw.values())

    final: dict[int, float] = {}
    for index, (price_score, keyword_count, service_count) in raw.items():
        score = price_score
        if keyword_count == max_keyword_count:
            score += 1.0
        if service_count == max_service_count:
            score += 1.0
        final[index] = score

    max_score = max(final.values())
    winners = [
        index for index, score_value in final.items() if score_value == max_score
    ]
    return winners[0]


def _search_and_pick_spec_for_shop(
    spec: SearchSpec, shop_id: str, query: str
) -> Product | None:
    products = _search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_products_for_spec(
            spec, shop_id=shop_id, omit_service_from_api=True
        )
    if not products:
        return None
    product_ids = [
        str(product.get("product_id", ""))
        for product in products
        if product.get("product_id")
    ]
    details = _fetch_product_details(product_ids)
    spec_query = spec.get("query") or spec.get("keywords") or query
    best = _llm_choose_product(
        spec_query,
        products[:10],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=FALLBACK_MODEL,
    )
    return best if best is not None else (products[0] if products else None)


def _try_partial_shop_coverage(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial_shops = {
        shop_id: cov for shop_id, cov in shop_coverage.items() if len(cov) == target
    }
    if not partial_shops:
        return None, {}

    pid_to_score: dict[str, float] = {
        str(p.get("product_id", "")): score
        for scored in spec_scored
        for p, score in scored
    }

    def _shop_total(cov: dict) -> float:
        total = 0.0
        for spec_idx, products in cov.items():
            total += max(
                (
                    pid_to_score.get(str(product.get("product_id", "")), 0.0)
                    for product in products
                ),
                default=0.0,
            )
        return total

    shop_scores = {shop_id: _shop_total(cov) for shop_id, cov in partial_shops.items()}
    max_score = max(shop_scores.values())
    best_shops = [
        shop_id
        for shop_id, shop_score in shop_scores.items()
        if shop_score == max_score
    ]
    winner_shop = best_shops[0]

    coverage = partial_shops[winner_shop]
    covered = set(coverage.keys())
    missing_spec_index = next(
        spec_index for spec_index in range(n_specs) if spec_index not in covered
    )

    resolved_ids: list[str | None] = [None] * n_specs
    for spec_idx in covered:
        shop_product_ids = {
            str(product.get("product_id", "")) for product in coverage[spec_idx]
        }
        best_product = next(
            (
                product
                for product, _ in spec_scored[spec_idx]
                if str(product.get("product_id", "")) in shop_product_ids
            ),
            coverage[spec_idx][0] if coverage[spec_idx] else None,
        )
        if best_product:
            resolved_ids[spec_idx] = str(best_product.get("product_id", ""))

    best_missing = _search_and_pick_spec_for_shop(
        specs[missing_spec_index], winner_shop, query
    )
    if not best_missing:
        return None, {}
    resolved_ids[missing_spec_index] = str(best_missing.get("product_id", ""))

    if not all(pid is not None for pid in resolved_ids):
        return None, {}

    context = {
        "sub_case": 4,
        "partial_shops_evaluated": len(partial_shops),
        "winner_shop_id": winner_shop,
        "winner_shop_score": round(max_score, 2),
        "covered_spec_indices": sorted(covered),
        "missing_spec_idx": missing_spec_index,
        "missing_spec_keywords": specs[missing_spec_index].get("keywords", ""),
        "filled_missing_product": {
            "product_id": str(best_missing.get("product_id", "")),
            "title": best_missing.get("title", ""),
            "price": best_missing.get("price"),
        },
    }
    return resolved_ids, context


def _case_c_anchor_strategy(
    specs: list, spec_scored: list, query: str
) -> "tuple[int, Any, int, str, float]":
    global_max = max(
        (scored[0][1] for scored in spec_scored if scored),
        default=0.0,
    )
    if global_max <= 0:
        return -1, None, 0, "", 0.0

    top_by_spec: dict = defaultdict(list)
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            if score >= global_max:
                top_by_spec[spec_idx].append(product)

    top_spec_indices = list(top_by_spec.keys())

    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        candidates = top_by_spec[spec_idx]
        if len(candidates) == 1:
            anchor = candidates[0]
            sub_case = 1
            tie_note = "Single global top-scoring product; anchoring directly."
        else:
            anchor = min(candidates, key=lambda p: p.get("price") or float("inf"))
            sub_case = 2
            tie_note = (
                f"{len(candidates)} products tied at score {global_max:.1f} "
                f"in spec[{spec_idx}]; picked cheapest as anchor."
            )
        anchor_spec_idx = spec_idx
    else:
        winning_spec_idx = _pick_winning_spec_by_depth(top_spec_indices, specs)
        candidates = top_by_spec[winning_spec_idx]
        anchor = (
            candidates[0]
            if len(candidates) == 1
            else min(candidates, key=lambda p: p.get("price") or float("inf"))
        )
        anchor_spec_idx = winning_spec_idx
        sub_case = 3
        tie_note = (
            f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
            f"depth scoring selected spec[{winning_spec_idx}] as anchor."
        )

    return anchor_spec_idx, anchor, sub_case, tie_note, global_max


def _case_c_fill_remaining(
    anchor_idx: int,
    anchor: dict,
    specs: list,
    shop_coverage: dict,
    query: str,
    n_specs: int,
) -> "tuple[list | None, list]":
    anchor_shop_id = str(anchor.get("shop_id", ""))
    if not anchor_shop_id:
        return None, []

    resolved_product_ids: list = [None] * n_specs
    resolved_product_ids[anchor_idx] = str(anchor.get("product_id", ""))
    filled_specs: list[dict] = []

    for spec_index in range(n_specs):
        if spec_index == anchor_idx:
            continue
        best = _search_and_pick_spec_for_shop(specs[spec_index], anchor_shop_id, query)
        if not best:
            logger.info(
                "_resolve_case_c: no product for spec[%d] in shop %s",
                spec_index,
                anchor_shop_id,
            )
            return None, []
        resolved_product_ids[spec_index] = str(best.get("product_id", ""))
        filled_specs.append(
            {
                "spec_idx": spec_index,
                "keywords": specs[spec_index].get("keywords", ""),
                "product_id": str(best.get("product_id", "")),
                "title": best.get("title", ""),
                "price": best.get("price"),
                "llm_reason": best.get("_llm_reason", ""),
            }
        )

    if not all(pid is not None for pid in resolved_product_ids):
        return None, []
    return resolved_product_ids, filled_specs


def _resolve_case_c(
    specs: list,
    spec_scored: list,
    shop_coverage: dict,
    query: str,
    n_specs: int,
) -> "tuple[list | None, dict]":
    if n_specs >= 3:
        resolved_ids, partial_ctx = _try_partial_shop_coverage(
            specs, spec_scored, shop_coverage, query, n_specs
        )
        if resolved_ids:
            return resolved_ids, partial_ctx

    anchor_idx, anchor, sub_case, tie_note, global_max = _case_c_anchor_strategy(
        specs, spec_scored, query
    )
    if anchor is None:
        return None, {}

    anchor_shop_id = str(anchor.get("shop_id", ""))
    logger.info(
        "_resolve_case_c: sub_case=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f",
        sub_case,
        anchor_idx,
        anchor.get("product_id"),
        anchor_shop_id,
        global_max,
    )

    resolved_product_ids, filled_specs = _case_c_fill_remaining(
        anchor_idx, anchor, specs, shop_coverage, query, n_specs
    )
    if not resolved_product_ids:
        return None, {}

    context = {
        "sub_case": sub_case,
        "global_max_score": global_max,
        "tie_note": tie_note,
        "anchor": {
            "spec_idx": anchor_idx,
            "keywords": specs[anchor_idx].get("keywords", ""),
            "product_id": str(anchor.get("product_id", "")),
            "title": anchor.get("title", ""),
            "price": anchor.get("price"),
            "shop_id": anchor_shop_id,
        },
        "filled_specs": filled_specs,
    }
    return resolved_product_ids, context


def _infer_task_type(query: str) -> str:
    query_lower = query.lower()
    if "voucher" in query_lower or "budget" in query_lower or "discount" in query_lower:
        return "voucher"
    if "shop" in query_lower and (
        re.search(
            r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
            query_lower,
        )
        is not None
        or _MULTI_PRODUCT_SPLIT_RE.search(query) is not None
    ):
        return "shop"
    return "product"


def _regex_extract_product_spec(text: str) -> dict:
    alpha_words = [
        w
        for w in re.findall(r"\b[a-zA-Z]{2,}\b", text.lower())
        if w not in _REGEX_STOPWORDS
    ]
    alnum_tokens = re.findall(
        r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text.lower()
    )
    words = alpha_words[:6]
    for t in alnum_tokens[:2]:
        if t not in words:
            words.append(t)
    for s in re.findall(r"(\d+)#", text)[:2]:
        if s not in words:
            words.append(s)
    keywords = " ".join(words) or "product"

    price_range = None
    m = re.search(
        r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)", text, re.I
    )
    if m:
        price_range = f"{m.group(1)}-"
    else:
        m = re.search(
            r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)", text, re.I
        )
        if m:
            price_range = f"{m.group(1)}-{m.group(2)}"
        elif re.search(r"(?:price|pesos|php|cost)", text, re.I):
            m = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text)
            if m:
                price_range = f"{m.group(1)}-{m.group(2)}"

    service = None
    tl = text.lower()
    if "lazmall" in tl or "official" in tl:
        service = "official"
    if "free shipping" in tl or "free delivery" in tl:
        service = "freeShipping" if not service else f"{service},freeShipping"
    if "lazflash" in tl or "flash sale" in tl or "flashsale" in tl:
        service = "flashsale" if not service else f"{service},flashsale"
    if "cash on delivery" in tl or "cod" in tl:
        service = "COD" if not service else f"{service},COD"

    return {"keywords": keywords, "price_range": price_range, "service": service}


def _extract_query_params_regex(query: str) -> dict:
    task_type = _infer_task_type(query)

    product_text = _BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query

    parts = [
        part.strip()
        for part in _MULTI_PRODUCT_SPLIT_RE.split(product_text)
        if part and len(part.strip()) > 10
    ]
    if not parts:
        parts = [query]

    products = [_regex_extract_product_spec(part) for part in parts]
    products = [
        spec for spec in products if len(spec["keywords"].split()) >= 2
    ] or products
    is_shop = task_type == "shop" or (
        task_type == "voucher" and "same shop" in query.lower()
    )

    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


def _extract_query_params_llm(query: str, task_type: str) -> dict:
    system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)

    def _attempt(model: str) -> dict | None:
        result = _inference_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query},
                ],
            },
        )
        if not (result and result.get("choices")):
            logger.warning("LLM extraction: %s returned no response", model)
            return None
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = _parse_json_object_from_llm(content)
        if parsed is None:
            logger.warning("LLM extraction: %s returned unparseable response", model)
            return None
        if task_type == "product":
            return _sanitize_product_search_params(parsed)
        if task_type == "shop":
            for product_entry in parsed.get("products", []):
                if product_entry.get("keywords"):
                    product_entry["keywords"] = " ".join(
                        word
                        for word in product_entry["keywords"].split()
                        if word.lower() not in _SCORING_STOPWORDS
                    )
        return parsed

    parsed = _run_round_robin_inference(
        _attempt,
        primary_models=PARSE_PRIMARY_MODELS,
        candidate_models=PARSE_CANDIDATE_MODELS,
        primary_repeats=1,
        candidate_repeats=1,
    )
    if parsed is not None:
        return parsed

    logger.warning("LLM extraction failed on all models; falling back to regex")
    return _extract_query_params_regex(query)


def _append_step(
    think: str, tool_results: list, response: str, query: str, steps: list
) -> None:
    compact = [_compact_tool_result(tc) for tc in (tool_results or [])]
    steps.append(create_dialogue_step(think, compact, response, query, len(steps) + 1))


def _finish_session(
    product_ids: list,
    status: str,
    query: str,
    steps: list,
    think: str = "",
    llm_reason: str = "",
) -> None:
    rec = safe_tool_call(
        "recommend_product",
        {"product_ids": _format_product_ids(product_ids)},
    )
    term = safe_tool_call("terminate", {"status": status})
    formatted_ids = _format_product_ids(product_ids)
    if not think:
        fallback_finish = (
            f"I am recommending product(s) {formatted_ids} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
        think = _invoke_step_narrator(
            query,
            {
                "recommended_product_ids": formatted_ids,
                "status": status,
                **({"llm_reason": llm_reason} if llm_reason else {}),
                "note": "Finalising recommendation and terminating the session.",
            },
            fallback=fallback_finish,
            force=True,
        )
    _append_step(think, [rec, term], "Done.", query, steps)










def _shop_collect_candidates(
    specs: list, query: str, steps: list
) -> "tuple[list, list]":
    n_specs = len(specs)
    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    think_analyze = _invoke_step_narrator(
        query,
        {
            "product_count": n_specs,
            "products": [
                {
                    "keywords": s.get("keywords"),
                    "price_range": s.get("price_range"),
                    "service": s.get("service"),
                }
                for s in specs
            ],
        },
        fallback=(
            f"Searching for {n_specs} products from the same shop. "
            f"Keywords: {kw_list}. "
            f"Price ranges: {[s.get('price_range') for s in specs]}. "
            f"Services: {[s.get('service') for s in specs]}."
        ),
    )

    all_results: list = []
    search_tool_calls: list = []
    for spec in specs:
        sp = _spec_to_find_product_params(spec)
        found: list = []
        seen: set = set()
        for page in range(1, 3):
            r = safe_tool_call("find_product", {**sp, "page": page})
            search_tool_calls.append(r)
            for row in r.get("result") or []:
                row_pid = str(row.get("product_id", ""))
                if row_pid and row_pid not in seen:
                    found.append(row)
                    seen.add(row_pid)
        all_results.append(found)

    _append_step(think_analyze, search_tool_calls, "", query, steps)
    return all_results, search_tool_calls


def _shop_score_specs(specs: list, all_results: list, query: str) -> list:
    spec_scored: list = []
    for spec_idx, (spec, products) in enumerate(zip(specs, all_results)):
        spec_query = spec.get("query") or spec.get("keywords") or query
        product_ids = [
            str(product.get("product_id", ""))
            for product in products
            if product.get("product_id")
        ]
        details = _fetch_product_details(product_ids)
        scored = _llm_score_products(
            spec_query,
            products,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        filtered = [
            (product, score)
            for product, score in scored
            if score >= SHOP_SCORE_THRESHOLD
        ]
        spec_scored.append(filtered)
        logger.info(
            "_run_same_shop_search: spec[%d] %d products -> %d passed score >= %.1f",
            spec_idx,
            len(scored),
            len(filtered),
            SHOP_SCORE_THRESHOLD,
        )
    return spec_scored


def _shop_build_scoring_summary(
    specs: list, all_results: list, spec_scored: list
) -> list:
    n_specs = len(specs)
    return [
        {
            "spec_idx": spec_index,
            "keywords": specs[spec_index].get("keywords", ""),
            "total_collected": len(all_results[spec_index]),
            "passed_threshold": len(spec_scored[spec_index]),
            "top_candidates": [
                {
                    "title": product.get("title", ""),
                    "price": product.get("price"),
                    "score": score,
                }
                for product, score in spec_scored[spec_index][:3]
            ],
        }
        for spec_index in range(n_specs)
    ]


def _shop_emit_scoring_step(
    query: str,
    specs: list,
    all_results: list,
    spec_scored: list,
    full_shops: list,
    steps: list,
) -> None:
    n_specs = len(specs)
    scoring_summary = _shop_build_scoring_summary(specs, all_results, spec_scored)
    fallback_scoring = (
        f"LLM-scored products for {n_specs} specs (threshold={SHOP_SCORE_THRESHOLD}). "
        + " | ".join(
            f"spec[{spec_index}]: {len(spec_scored[spec_index])}/{len(all_results[spec_index])} passed"
            for spec_index in range(n_specs)
        )
        + f". Full-coverage shops found: {len(full_shops)}."
    )
    think_scoring = _invoke_step_narrator(
        query,
        {
            "scoring_summary": scoring_summary,
            "score_threshold": SHOP_SCORE_THRESHOLD,
            "full_coverage_shops_found": len(full_shops),
        },
        fallback=fallback_scoring,
    )
    _append_step(think_scoring, [], "", query, steps)


def _shop_handle_case_a(
    shop_id: str,
    n_specs: int,
    shop_coverage: dict,
    specs: list,
    query: str,
    steps: list,
) -> bool:
    used_ids: set = set()
    chosen_product_ids: list = []
    for spec_idx in range(n_specs):
        for product in shop_coverage[shop_id].get(spec_idx, []):
            product_id = str(product.get("product_id", ""))
            if product_id and product_id not in used_ids:
                chosen_product_ids.append(product_id)
                used_ids.add(product_id)
                break
    if len(chosen_product_ids) != n_specs:
        return False

    enriched = _enrich_products_for_reason(
        [{"product_id": pid} for pid in chosen_product_ids]
    )
    leaders_a: list = []
    pools_a: list = []
    for spec_idx in range(n_specs):
        pool = shop_coverage[shop_id].get(spec_idx, []) or []
        pools_a.append(pool)
        lead_pid = chosen_product_ids[spec_idx]
        lead = next(
            (p for p in pool if str(p.get("product_id", "")) == lead_pid),
            pool[0] if pool else None,
        )
        leaders_a.append(lead)
    _emit_weighing_step_multi(leaders_a, pools_a, specs, query, steps)

    constraint_checks = None
    if len(specs) == len(enriched):
        constraint_checks = [
            _check_pick_against_query(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(specs, enriched)
        ]
    ctx_found = {
        "shop_id": shop_id,
        "note": "Only one shop found covering all product specs.",
        "selected_products": enriched,
    }
    if constraint_checks is not None:
        ctx_found["constraint_checks"] = constraint_checks
    think_found = _invoke_step_narrator(
        query,
        ctx_found,
        fallback=(
            f"Only one shop ({shop_id}) covers all {n_specs} specs. "
            f"Recommending product IDs: {chosen_product_ids}."
        ),
    )
    _finish_session(chosen_product_ids, "success", query, steps, think=think_found)
    return True


def _shop_handle_case_b(
    full_shops: list,
    shop_coverage: dict,
    specs: list,
    query: str,
    n_specs: int,
    steps: list,
) -> bool:
    preranked = _order_shops_by_coverage_score(full_shops, shop_coverage, specs, query)
    top_shop_pool = preranked[:SHOP_CASE_B_PRERANK_LIMIT]
    shop_id, chosen = _pick_best_shop_by_llm_scores(
        top_shop_pool,
        shop_coverage,
        specs,
        query,
    )
    chosen_ids = [
        chosen[spec_index]["product_id"]
        for spec_index in range(n_specs)
        if spec_index in chosen
    ]
    if not (shop_id and len(chosen_ids) == n_specs):
        return False

    enriched = _enrich_products_for_reason([{"product_id": pid} for pid in chosen_ids])
    llm_reasoning = [
        {
            "spec_index": spec_index,
            "product_id": chosen[spec_index]["product_id"],
            "reason": chosen[spec_index]["reason"],
            "relevance_score": chosen[spec_index]["score"],
        }
        for spec_index in range(n_specs)
        if spec_index in chosen
    ]
    leaders_b: list = []
    pools_b: list = []
    for spec_index in range(n_specs):
        pool = (shop_coverage.get(shop_id) or {}).get(spec_index, []) or []
        pools_b.append(pool)
        lead_pid = chosen.get(spec_index, {}).get("product_id", "")
        lead = next(
            (p for p in pool if str(p.get("product_id", "")) == lead_pid),
            pool[0] if pool else None,
        )
        if lead is not None:
            lead = dict(lead)
            lead["_llm_reason"] = chosen.get(spec_index, {}).get("reason", "")
            lead["_llm_relevance_score"] = chosen.get(spec_index, {}).get("score", 0)
        leaders_b.append(lead)
    _emit_weighing_step_multi(leaders_b, pools_b, specs, query, steps)

    constraint_checks = None
    if len(specs) == len(enriched):
        constraint_checks = [
            _check_pick_against_query(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(specs, enriched)
        ]
    ctx_found = {
        "shop_id": shop_id,
        "note": (
            f"{len(full_shops)} full-coverage shops prefiltered to top "
            f"{min(len(full_shops), SHOP_CASE_B_PRERANK_LIMIT)} by heuristic score; "
            "LLM relevance ranked the winner."
        ),
        "selected_products": enriched,
        "llm_reasoning": llm_reasoning,
    }
    if constraint_checks is not None:
        ctx_found["constraint_checks"] = constraint_checks
    think_found = _invoke_step_narrator(
        query,
        ctx_found,
        fallback=(
            f"Selected shop {shop_id} via LLM ranking from {len(top_shop_pool)} "
            f"prefiltered full-coverage candidates ({len(full_shops)} total). "
            f"Product IDs: {chosen_ids}."
        ),
    )
    _finish_session(chosen_ids, "success", query, steps, think=think_found)
    return True


def _shop_handle_case_c(
    specs: list,
    spec_scored: list,
    shop_coverage: dict,
    n_specs: int,
    query: str,
    steps: list,
) -> bool:
    logger.info(
        "_run_same_shop_search: Case C - no full-coverage shop "
        "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
        n_specs,
        len(shop_coverage),
    )
    resolved_product_ids, case_c_ctx = _resolve_case_c(
        specs, spec_scored, shop_coverage, query, n_specs
    )
    if not (resolved_product_ids and len(resolved_product_ids) == n_specs):
        return False

    sub_case = case_c_ctx.get("sub_case", 0)
    if sub_case == 4:
        fallback_case_c = (
            f"Sub-case 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering "
            f"{n_specs-1}/{n_specs} specs evaluated. "
            f"Winner shop {case_c_ctx.get('winner_shop_id')} "
            f"(score={case_c_ctx.get('winner_shop_score')}). "
            f"Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] "
            f"('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop."
        )
    else:
        anchor = case_c_ctx.get("anchor", {})
        fallback_case_c = (
            f"Sub-case {sub_case}: {case_c_ctx.get('tie_note', '')} "
            f"Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' "
            f"product_id={anchor.get('product_id')} price={anchor.get('price')} "
            f"shop_id={anchor.get('shop_id')}. "
            f"Searched remaining specs within that shop."
        )
    think_case_c = _invoke_step_narrator(
        query,
        {
            "case_c_resolution": case_c_ctx,
            "note": (
                "No full-coverage shop after score filtering; "
                "resolved via anchor-product strategy."
            ),
        },
        fallback=fallback_case_c,
    )
    _append_step(think_case_c, [], "", query, steps)

    enriched = _enrich_products_for_reason(
        [{"product_id": pid} for pid in resolved_product_ids]
    )
    constraint_checks = None
    if len(specs) == len(enriched):
        constraint_checks = [
            _check_pick_against_query(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(specs, enriched)
        ]
    ctx_found = {
        "shop_id": case_c_ctx.get("anchor", {}).get("shop_id")
        or case_c_ctx.get("winner_shop_id", "resolved"),
        "selected_products": enriched,
        "llm_reasoning": case_c_ctx.get("filled_specs", []),
    }
    if constraint_checks is not None:
        ctx_found["constraint_checks"] = constraint_checks
    think_found = _invoke_step_narrator(
        query,
        ctx_found,
        fallback=(f"Anchor strategy resolved. Product IDs: {resolved_product_ids}."),
    )
    _finish_session(resolved_product_ids, "success", query, steps, think=think_found)
    return True


def _run_same_shop_search(params: dict, query: str, steps: list) -> None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        _finish_session(
            [FALLBACK_PRODUCT_ID],
            "failure",
            query,
            steps,
            think="No product specs found in shop query.",
        )
        return

    all_results, _ = _shop_collect_candidates(specs, query, steps)
    spec_scored = _shop_score_specs(specs, all_results, query)

    filtered_results = [[product for product, _ in scored] for scored in spec_scored]
    shop_coverage = _group_products_by_shop(filtered_results)
    full_shops = [
        shop_id for shop_id, cov in shop_coverage.items() if len(cov) == n_specs
    ]

    _shop_emit_scoring_step(query, specs, all_results, spec_scored, full_shops, steps)

    if len(full_shops) == 1:
        if _shop_handle_case_a(
            full_shops[0], n_specs, shop_coverage, specs, query, steps
        ):
            return

    if len(full_shops) > 1:
        if _shop_handle_case_b(full_shops, shop_coverage, specs, query, n_specs, steps):
            return

    if _shop_handle_case_c(specs, spec_scored, shop_coverage, n_specs, query, steps):
        return

    _finish_session(
        [FALLBACK_PRODUCT_ID],
        "failure",
        query,
        steps,
        think=f"Could not find a single shop carrying all {n_specs} required products.",
    )
















def _h_agent_main_run(problem_data: dict) -> list[dict]:
    global _problem_start_ts

    setattr(_h_reasoning_tls, "events", [])
    _product_detail_cache.clear()
    _problem_start_ts = time.monotonic()
    steps: list = []
    query: str = problem_data.get("query", "")

    try:
        task_type = _infer_task_type(query)

        params = _extract_query_params_llm(query, task_type)
        logger.info("agent_main -> params: %s", params)

        products_info = params.get("products", [])
        keywords_list = [
            entry.get("keywords") or entry.get("q", "") for entry in products_info
        ]
        price_list = [entry.get("price_range") for entry in products_info]
        service_list = [entry.get("service") for entry in products_info]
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
        if products_info:
            first_product = products_info[0]
            if bool(first_product.get("only_product_type")):
                ctx_init["only_product_type"] = True
                ctx_init["only_product_type_reason"] = _ONLY_PRODUCT_TYPE_REASON
        if params.get("voucher"):
            voucher_block = params["voucher"]
            ctx_init["budget_constraint"] = {
                "discount_type": voucher_block.get("discount_type"),
                "discount_value": voucher_block.get("discount_value"),
                "threshold": voucher_block.get("threshold"),
                "cap": voucher_block.get("cap"),
                "budget": voucher_block.get("budget"),
            }
        think_init = _invoke_step_narrator(query, ctx_init, fallback=fallback_init)
        _append_step(think_init, [], "", query, steps)

        # Combined dispatcher routes only shop tasks to Hunter; product/voucher
        # branches were dropped as dead code.
        _run_same_shop_search(params, query, steps)

    except Exception:
        logger.error("agent_main: unhandled exception", exc_info=True)
        try:
            _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps)
        except Exception:
            steps.append(
                create_dialogue_step("Done.", [], "Done.", query, len(steps) + 1)
            )

    if not steps:
        steps.append(create_dialogue_step("Done.", [], "Done.", query, 1))

    _h_attach_proxy_calls_to_dialogue(steps)
    logger.info("agent_main: completed with %d steps", len(steps))
    return steps


# ===========================================================================
# Section C — sakura (voucher) pipeline (verbatim, with prefixed collisions).
# ===========================================================================


TYCHE_LOG = logging.getLogger(__name__)



# ---------------------------------------------------------------------------
# Module-level constants flattened onto a class for grouping.
# ---------------------------------------------------------------------------

class TycheKnobs:
    """Tunable parameters and prompt strings (formerly module constants)."""

    FALLBACK_QUERY_WORD = "product"

    MAX_JUDGE_CANDIDATES = 10
    PRICE_NUDGE_SCALE = 100_000
    SHOP_SCORE_FLOOR = 6.0
    SHOP_PRERANK_LIMIT = 5
    FALLBACK_PID: str = "0"
    MAX_ANCHOR_SHOPS = 8

    KNAPSACK_FLOOR_TIER1 = 6.0
    KNAPSACK_TIER_STEP = 2.0
    KNAPSACK_CAND_CAP = 15

    PROBE_SOFT_DEADLINE = 220.0
    FINALISE_SOFT_DEADLINE = 250.0
    VOUCHER_SOFT_DEADLINE = 280.0
    NARRATE_SOFT_DEADLINE = 260.0
    NARRATOR_BUDGET_PER_PROBLEM = 1
    NARRATOR_BUDGET_BY_TASK: dict[str, int] = {"product": 3, "voucher": 2, "shop": 3}

    API_MAX_PER_MIN = 90
    API_WINDOW_SEC = 60.0
    API_MIN_GAP = 0.7

    TOOL_CALL_GAP_SEC = 0.5
    TOOL_MAX_TRIES = 3
    TOOL_BACKOFF_BASE_SEC = 1.0

    LLM_PARSE_PRIMARY = PARSE_PRIMARY_MODELS[0]
    LLM_PARSE_SECONDARY = PARSE_CANDIDATE_MODELS[0]
    LLM_PARSE_TERTIARY = PARSE_CANDIDATE_MODELS[2]
    LLM_JUDGE_PRIMARY = JUDGE_PRIMARY_MODELS[0]
    LLM_JUDGE_SECONDARY = JUDGE_CANDIDATE_MODELS[0]
    LLM_NARRATE_PRIMARY = NARRATE_PRIMARY_MODELS[0]
    LLM_NARRATE_SECONDARY = NARRATE_CANDIDATE_MODELS[0]

    JUDGE_MAX_ATTEMPTS = 1

    PRODUCT_LOW_JUDGE_SCORE = 6.0
    PRODUCT_FAST_ACCEPT_SCORE = 8.0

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

Output strict JSON, no markdown fences, no prose:
{
  "best_product_id": "<id>",
  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",
  "relevance_score": <integer 0-10>
}"""

    PROMPT_STEP_NARRATOR = """Role: you are the shopping agent's internal monologue for one pipeline step. Speak in first person, like you are reasoning through the decision to yourself.

You receive a JSON blob. The blob ALWAYS contains a "query" string plus additional keys that describe what happened in this step. Your job is to narrate the step using the concrete values in the blob — nothing else.

How to choose what to say:
  * Look at which keys are present and select the single best-fitting profile from the list below. Prefer the most specific profile when two could apply.
  * If no profile is a clean match, fall back to profile ZERO and walk through whichever top-level keys carry real signal (titles, prices, product_ids, shop_ids, scores, thresholds, notes).

Profile ZERO — generic fallback when no profile matches cleanly:
  Summarise the most load-bearing top-level keys in plain language. Quote values verbatim; do not invent fields that are not there.

Profile ONE — pre-search planning (has "keywords" + "price_constraints" + "service_filters"):
  Describe what is being bought, list the exact keywords that will be searched, mention any price-range or service filter. If "only_product_type" is true, say that " only" will be appended to the search and quote "only_product_type_reason" when present. If "budget_constraint" is also supplied, name the discount_type, threshold, cap, and budget; mention same-shop vs platform only when the JSON makes that explicit.

Profile TWO — inspecting returned search hits (has "search_query" + "top_candidates"):
  State the query that was actually sent and the filters applied, report "total_results", and highlight 2-3 of the strongest entries from "top_candidates" by title and price. End with what you are comparing next.

Profile THREE — committing to one product (has "selected" + "constraints"):
  Give the chosen product_id and title. For every concrete entry under "constraints" (price, service, keywords, required attributes), match it to specific evidence in "selected.attributes", "selected.sku_options_sample", the title, or the price. Quote "llm_reason" when non-empty. If the reason flags uncertainty or a "closest match", acknowledge it in one clause.

Profile FOUR — planning a multi-line same-shop request (has "product_count" + "products"):
  State the count, name each line item by its keywords, and include the line's price_range and service filter if present.

Profile FIVE — per-spec scoring pass for shop task (has "scoring_summary" + "score_threshold"):
  Report the threshold and summarise per-spec pass counts versus totals, then name "full_coverage_shops_found" if present. Cite one concrete product title+price+score from nested "top_candidates" when that helps explain the funnel.

Profile SIX — case-C anchor/partial resolution (has "case_c_resolution" or "resolution_mode"):
  Explain that no single shop covered every spec so an anchor or partial-coverage strategy was used. Summarise the resolution_mode, anchor_shop_id / anchor_pid / winner_shop_id / missing_spec / tie_note values drawing strictly from the JSON provided.

Profile SEVEN — confirming a shop pick with its line items (has "shop_id" + "selected_products"):
  State the chosen shop_id. For each entry under "selected_products", give title and price (and product_id when present). When "llm_reasoning" or per-line scores exist, reference them. If "note" explains a ranking tie or ordering choice, mention it briefly.

Profile EIGHT — voucher candidate scan (has "budget_constraint" + "candidates_per_product" while "selected_products" is absent):
  Name the discount_type, threshold, cap (if relevant), and "max_allowed_total". For every row in "candidates_per_product", surface its keywords and the leading candidate's title and price (plus counts when provided).

Profile NINE — finalised multi-item cart (has "selected_products" present while "candidates_per_product" is absent; "budget_constraint" OR both "total_spent" and "allowed_total" must be present):
  List each selection by title, price, and product_id. When both "total_spent" and "allowed_total" are given, report them and confirm total_spent fits allowed_total; otherwise tie out to voucher threshold/budget. Quote per-item "llm_reason" when present and acknowledge any stated gap or approximation.

Comparison rule (mandatory when applicable):
  * When the JSON contains "top_candidates", "rejected_alternatives", "candidates_per_product", or any other list of competing options, you MUST explicitly compare 2-3 of them by name in your output: cite their product_ids, titles, and prices verbatim from the JSON, then explain in 1-2 sentences why the chosen one wins (which attribute, sku_option, service, or price differential decided it).
  * Do not just describe the winner. Frame the choice as a comparison using whatever values appear in the JSON: "Between [pid_A] '[title from JSON]' at ₱[price] and [pid_B] '[title from JSON]' at ₱[price], I chose [pid_A] because [matching attribute/sku from JSON]".
  * The reasoning judge cross-references your text against verified proxy_call data — citing specific values that appear in the proxy log (and ONLY values that appear there) proves the reasoning is grounded.

Style rules:
  * First person everywhere ("I searched...", "I picked...", "I am comparing...").
  * Every concrete claim must trace to a real field in the JSON. Never invent a product_id, title, price, attribute, or call that is not present.
  * 4-6 sentences, roughly 130-260 words. Substantive analysis with concrete citations; stop before padding.
  * Vary sentence openings and clause structure across steps; do not recycle the same boilerplate lead-in.
  * Plain text only — no JSON output, no markdown, no bullet lists."""

    PROMPT_PARSER_BY_TASK: dict[str, str] = {
        "product": PROMPT_PARSER_PRODUCT,
        "shop": PROMPT_PARSER_SHOP,
        "voucher": PROMPT_PARSER_VOUCHER,
    }


# Keep the voucher/Tyche path on the same upgraded reasoning contract as the
# shop/product paths without changing its solving model selection.
TycheKnobs.PROMPT_FINAL_JUDGE = _PRODUCT_JUDGE_PROMPT
TycheKnobs.PROMPT_STEP_NARRATOR = _THINK_NARRATOR_PROMPT


# ---------------------------------------------------------------------------
# Runtime: caches, rate-limit state, session-start, narrator state.
# ---------------------------------------------------------------------------

class TycheRuntime:
    """Mutable per-session state: caches, rate-limit window, narrator budget."""

    def __init__(self) -> None:
        self.llm_api = _h_LoggingProxyClient(
            ProxyClient(timeout=60, max_retries=1), "inference",
        )
        self.search_api = _h_LoggingProxyClient(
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

    def _prune_call_log(self, now: float) -> None:
        """Remove log entries older than the rate-limit window."""
        cutoff = now - TycheKnobs.API_WINDOW_SEC
        while self.api_call_log and self.api_call_log[0] <= cutoff:
            self.api_call_log.pop(0)

    def _compute_throttle_sleep(self, now: float) -> float:
        """Return seconds to sleep before the next call is allowed (0 = ready)."""
        sleep_for = 0.0
        if self.api_call_log:
            since_last = now - self.api_call_log[-1]
            if since_last < TycheKnobs.API_MIN_GAP:
                sleep_for = max(sleep_for, TycheKnobs.API_MIN_GAP - since_last)
        if len(self.api_call_log) >= TycheKnobs.API_MAX_PER_MIN:
            sleep_for = max(
                sleep_for,
                TycheKnobs.API_WINDOW_SEC - (now - self.api_call_log[0]),
            )
        return sleep_for

    def wait_for_api_window(self) -> None:
        """Throttle ORO API requests to stay below the shared per-IP limit."""
        while True:
            with self.api_rate_lock:
                now = time.monotonic()
                self._prune_call_log(now)
                sleep_for = self._compute_throttle_sleep(now)
                if sleep_for <= 0:
                    self.api_call_log.append(now)
                    return
            time.sleep(sleep_for)

    def proxy_http_get(self, path: str, params: dict | None = None):
        self.wait_for_api_window()
        return self.search_api.get(path, params)

    def dispatch_tool_with_backoff(self, tool_name: str, params: dict) -> dict:
        """Execute a tool call with an inter-call delay and exponential backoff."""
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
        """Return True if a narrator LLM call slot is available, decrementing it."""
        remaining = getattr(self.narrator_state, "remaining", 0)
        if remaining <= 0:
            return False
        self.narrator_state.remaining = remaining - 1
        return True


# Single per-process runtime, shared by helper classes.
_TYCHE_RUNTIME = TycheRuntime()


# ---------------------------------------------------------------------------
# Catalog: raw search + product details fetch.
# ---------------------------------------------------------------------------

class TycheCatalog:
    """Search/find_product wrappers, candidate collection, detail lookup."""

    @staticmethod
    def clean_service_token(service: str | None) -> str | None:
        if not service:
            return service
        if service == "default":
            return None
        parts = [
            p.strip() for p in service.split(",")
            if p.strip() and p.strip() != "default"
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
        """Pages 1+2 search using spec parameters."""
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
        for i in range(0, len(uncached), 10):
            batch = uncached[i: i + 10]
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
        return {pid: cache[pid] for pid in product_ids if pid in cache}


# ---------------------------------------------------------------------------
# Judge / scoring helpers (heuristic + structural).
# ---------------------------------------------------------------------------

class TycheJudge:
    """Candidate scoring, attribute coverage, query matching."""

    # ---- Helpers ----

    @staticmethod
    def _unique_tokens(words: Sequence[str]) -> list[str]:
        return list(dict.fromkeys(w for w in words if w))

    @staticmethod
    def _content_query_tokens(query_text: str) -> list[str]:
        return TycheJudge._unique_tokens(
            w
            for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in TycheKnobs.FILLER_WORDS and len(w) > 1
        )

    @staticmethod
    def _title_word_set(title: str) -> set[str]:
        return set(re.findall(r"\b\w+\b", str(title or "").lower()))

    @staticmethod
    def _absorb_token(raw: Any, exact: set[str], words: set[str]) -> None:
        """Lower-case `raw`, add to exact set and word-token set."""
        v = str(raw).strip().lower()
        if v:
            exact.add(v)
            words.update(re.findall(r"\b\w+\b", v))

    @staticmethod
    def _detail_token_sets(detail: Product | None) -> tuple[set[str], set[str]]:
        """Return (exact_value_set, word_set) for detail attributes + sku_options."""
        if not detail or not isinstance(detail, dict):
            return set(), set()
        exact: set[str] = set()
        words: set[str] = set()
        for _key, values in (detail.get("attributes") or {}).items():
            for value in (values if isinstance(values, list) else [values]):
                TycheJudge._absorb_token(value, exact, words)
        for options in (detail.get("sku_options") or {}).values():
            if isinstance(options, dict):
                for value in options.values():
                    TycheJudge._absorb_token(value, exact, words)
        return exact, words

    @staticmethod
    def _score_title_token_overlap(title: str, query_tokens: Sequence[str]) -> float:
        title_lower = str(title or "").lower()
        tw = TycheJudge._title_word_set(title_lower)
        score = 0.0
        for q in query_tokens:
            if (
                q in tw
                or (q.endswith("s") and q[:-1] in tw)
                or (not q.endswith("s") and f"{q}s" in tw)
                or (len(q) >= 3 and any(t.startswith(q) for t in tw if len(t) > len(q)))
            ):
                score += 2
            elif any(q.startswith(t) or t.startswith(q) for t in tw if len(t) > 2):
                score += 1
            if any(c.isdigit() for c in q) and q in title_lower:
                score += 2
        return score



    @staticmethod
    def heuristic_title_overlap(
        product: Product, query_text: str, detail: Product | None = None,
    ) -> float:
        """Title-word overlap + optional detail-attribute bonus."""
        qw = TycheJudge._content_query_tokens(query_text)
        score = TycheJudge._score_title_token_overlap(product.get("title", ""), qw)
        if detail:
            exact, words = TycheJudge._detail_token_sets(detail)
            for q in qw:
                if q in exact:
                    score += 3
                elif f"{q}#" in exact:
                    score += 5
                elif q in words:
                    score += 2
        return float(score)

    @staticmethod
    def heuristic_voucher_overlap(
        product: dict, query_text: str, detail: dict | None = None,
    ) -> int:
        """Voucher-task scoring: title + attribute matching, no price/service gate."""
        qw = TycheJudge._content_query_tokens(query_text)
        score = TycheJudge._score_title_token_overlap(product.get("title", ""), qw)
        if detail:
            exact, words = TycheJudge._detail_token_sets(detail)
            for q in qw:
                if q in exact:
                    score += 3
                elif f"{q}#" in exact:
                    score += 5
                elif q in words:
                    score += 2
        return int(score)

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








# ---------------------------------------------------------------------------
# LLM helpers: parse, judge, narrate, batch_score.
# ---------------------------------------------------------------------------

class TycheLLM:
    """Inference proxy calls, prompt assembly, parse/judge/narrate/batch_score."""

    @staticmethod
    def _strip_code_fences(content: str) -> str:
        cleaned = re.sub(r"```json?\s*", "", str(content or ""))
        cleaned = re.sub(r"```\s*$", "", cleaned).strip()
        return cleaned

    @staticmethod
    def coerce_json_object(content: str) -> dict | None:
        cleaned = TycheLLM._strip_code_fences(content)
        try:
            out = json.loads(cleaned)
            return out if isinstance(out, dict) else None
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", content, re.DOTALL)
            if m:
                try:
                    out = json.loads(m.group())
                    return out if isinstance(out, dict) else None
                except json.JSONDecodeError:
                    return None
        return None

    @staticmethod
    def coerce_json_array(content: str) -> list | None:
        cleaned = TycheLLM._strip_code_fences(content)
        try:
            out = json.loads(cleaned)
            return out if isinstance(out, list) else None
        except json.JSONDecodeError:
            m = re.search(r"\[.*\]", str(content or ""), re.DOTALL)
            if m:
                try:
                    out = json.loads(m.group())
                    return out if isinstance(out, list) else None
                except json.JSONDecodeError:
                    return None
        return None

    @staticmethod
    def _select_model_chain(*fallback_models: str) -> list[str]:
        for model in fallback_models:
            if model in PARSE_PRIMARY_MODELS or model in PARSE_CANDIDATE_MODELS:
                return list(PARSE_PRIMARY_MODELS + PARSE_CANDIDATE_MODELS)
            if model in NARRATE_PRIMARY_MODELS or model in NARRATE_CANDIDATE_MODELS:
                return list(NARRATE_PRIMARY_MODELS + NARRATE_CANDIDATE_MODELS)
        return list(JUDGE_PRIMARY_MODELS + JUDGE_CANDIDATE_MODELS)

    @staticmethod
    def _build_chat_payload(
        model: str,
        system_prompt: str,
        user_content: str,
        temperature: float,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """Assemble the chat-completions request body."""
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
        return payload

    @staticmethod
    def _chat_completion_content(
        *,
        model: str,
        system_prompt: str,
        user_content: str,
        temperature: float,
        max_tokens: int | None = None,
    ) -> str | None:
        """Return assistant content for a single chat completion call."""
        payload = TycheLLM._build_chat_payload(
            model, system_prompt, user_content, temperature, max_tokens,
        )
        result = _TYCHE_RUNTIME.llm_api.post(
            "/inference/chat/completions",
            json_data=payload,
        )
        if not (result and result.get("choices")):
            return None
        content = result["choices"][0].get("message", {}).get("content") or ""
        return str(content).strip() or None

    @staticmethod
    def truncate(value: Any, max_len: int) -> Any:
        """Truncate strings in an arbitrary JSON-like value."""
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [TycheLLM.truncate(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: TycheLLM.truncate(v, max_len) for k, v in value.items()}
        return value

    @staticmethod
    def _rank_sku_options_by_overlap(
        sku_options: dict, query_words: set[str],
    ) -> list[tuple[int, dict]]:
        """Return sku option dicts ranked by word-overlap count with query_words."""
        ranked: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if not isinstance(opt, dict):
                continue
            opt_words = {
                w for w in re.findall(
                    r"\b\w+\b",
                    " ".join(str(v).lower() for v in opt.values()),
                )
                if len(w) > 1
            }
            ranked.append((len(query_words & opt_words), opt))
        return ranked

    @staticmethod
    def candidate_to_summary(
        product: dict, detail: dict | None, query_text: str,
    ) -> dict:
        """Compact per-candidate payload for the judge LLM."""
        sku_options = (detail or {}).get("sku_options", {}) or {}
        query_words = set(
            w for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in TycheKnobs.FILLER_WORDS and len(w) > 1
        )

        ranked = TycheLLM._rank_sku_options_by_overlap(sku_options, query_words)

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
    def _parse_scored_list(
        parsed: list, candidates: list[Product],
    ) -> list[tuple[Product, float]]:
        """Convert a raw LLM score array into a sorted (product, score) list."""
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
        scored = [
            (p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0))
            for p in candidates
        ]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored

    @staticmethod
    def batch_score(
        query_text: str, candidates: list[Product], details: dict[str, dict],
        only_product_type: bool = False, model: str = TycheKnobs.LLM_JUDGE_PRIMARY,
    ) -> list[tuple[Product, float]]:
        """Batch-score all candidates with the LLM shop scorer."""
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

        def _attempt(model_name: str) -> list[tuple[Product, float]] | None:
            content = TycheLLM._chat_completion_content(
                model=model_name,
                system_prompt=TycheKnobs.PROMPT_BATCH_SCORER,
                user_content=user_content,
                temperature=0.5,
            )
            if not content:
                TYCHE_LOG.warning("ShopScorer: %s no response", model_name)
                return None

            parsed = TycheLLM.coerce_json_array(content)
            if not isinstance(parsed, list):
                TYCHE_LOG.warning("ShopScorer: %s invalid JSON", model_name)
                return None

            scored = TycheLLM._parse_scored_list(parsed, candidates)
            TYCHE_LOG.info("ShopScorer: %s scored %d products", model_name, len(scored))
            return scored

        scored = _run_round_robin_inference(
            _attempt,
            primary_models=JUDGE_PRIMARY_MODELS,
            candidate_models=JUDGE_CANDIDATE_MODELS,
            primary_repeats=2,
            candidate_repeats=2,
        )
        if scored is not None:
            return scored

        TYCHE_LOG.warning("ShopScorer: all models exhausted — falling back to heuristic")
        scored = [
            (p, 7.0 if TycheJudge.heuristic_title_overlap(p, query_text) > 0 else 0.0)
            for p in candidates
        ]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored

    @staticmethod
    def _parse_judge_response(parsed: dict) -> tuple[str, str, float]:
        """Extract (best_pid, reason, relevance_score) from a judge JSON response."""
        best_pid = str(parsed.get("best_product_id", "")).strip()
        reason = str(parsed.get("reason", "")).strip()
        try:
            relevance_score = float(parsed.get("relevance_score", 0))
        except (TypeError, ValueError):
            relevance_score = 0.0
        return best_pid, reason, relevance_score

    @staticmethod
    def elect_best(
        query_text: str, candidates: list, details: dict[str, dict],
        only_product_type: bool = False, model: str = TycheKnobs.LLM_JUDGE_PRIMARY,
    ) -> dict | None:
        """Top-10 LLM judge."""
        payload = {
            "request": query_text,
            "candidates": [
                TycheLLM.candidate_to_summary(
                    p, details.get(str(p.get("product_id", ""))), query_text,
                )
                for p in candidates[:10]
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)

        def _attempt(model_name: str) -> dict | None:
            content = TycheLLM._chat_completion_content(
                model=model_name,
                system_prompt=TycheKnobs.PROMPT_FINAL_JUDGE,
                user_content=user_content,
                temperature=0.5,
            )
            if not content:
                TYCHE_LOG.warning("ProductJudge: %s no response", model_name)
                return None

            parsed = TycheLLM.coerce_json_object(content)
            if not isinstance(parsed, dict):
                TYCHE_LOG.warning("ProductJudge: %s invalid JSON", model_name)
                return None

            best_pid, reason, relevance_score = TycheLLM._parse_judge_response(parsed)
            TYCHE_LOG.info(
                "ProductJudge: picked pid=%s score=%.1f reason=%s",
                best_pid, relevance_score, reason,
            )

            for product in candidates[:10]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    out = dict(product)
                    detail = details.get(str(product.get("product_id", "")))
                    _apply_reason_grounding(
                        out,
                        reason,
                        relevance_score,
                        product,
                        detail,
                        query_text,
                    )
                    return out

            TYCHE_LOG.warning("ProductJudge: %s returned unknown pid=%s", model_name, best_pid)
            return None

        chosen = _run_round_robin_inference(
            _attempt,
            primary_models=JUDGE_PRIMARY_MODELS,
            candidate_models=JUDGE_CANDIDATE_MODELS,
            primary_repeats=2,
            candidate_repeats=2,
        )
        if chosen is not None:
            return chosen

        TYCHE_LOG.warning("ProductJudge: all models exhausted")
        return None

    @staticmethod
    def compose_step_narrative(query: str, context: dict, fallback: str) -> str:
        """Step narration: one narrator LLM call per problem, deterministic after."""
        if not _TYCHE_RUNTIME.consume_narrator_budget():
            return fallback
        if _TYCHE_RUNTIME.session_runtime() >= TycheKnobs.NARRATE_SOFT_DEADLINE:
            return fallback

        user_content = json.dumps({"query": query, **context}, ensure_ascii=False)

        def _attempt(model_name: str) -> str | None:
            try:
                text = TycheLLM._chat_completion_content(
                    model=model_name,
                    system_prompt=TycheKnobs.PROMPT_STEP_NARRATOR,
                    user_content=user_content,
                    temperature=0.3,
                    max_tokens=500,
                )
                if text:
                    return text
            except Exception:
                TYCHE_LOG.warning(
                    "compose_step_narrative: %s call failed",
                    model_name,
                    exc_info=True,
                )
            return None

        text = _run_round_robin_inference(
            _attempt,
            primary_models=NARRATE_PRIMARY_MODELS,
            candidate_models=NARRATE_CANDIDATE_MODELS,
            primary_repeats=2,
            candidate_repeats=2,
        )
        if text is not None:
            return text
        return fallback

    # ---- Parser path ----

    @staticmethod
    def infer_task_kind(query: str) -> str:
        q = query.lower()
        if "voucher" in q or "budget" in q or "discount" in q:
            return "voucher"
        if "shop" in q and (
            re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", q)
            or TycheKnobs.MULTI_ITEM_PATTERN.search(query) is not None
        ):
            return "shop"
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
    def prepare_parse_hints(query: str) -> dict:
        """Cheap regex-based pre-analysis of the user query."""
        hints: dict = {}
        ql = query.lower()

        quoted = re.findall(r"['\"‘’“”]([^'\"‘’“”]{1,40})['\"‘’“”]", query)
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
        """LLM parse with 3-model fallback chain, then regex fallback."""
        system_prompt = TycheKnobs.PROMPT_PARSER_BY_TASK.get(
            task_type, TycheKnobs.PROMPT_PARSER_PRODUCT,
        )

        hints = TycheLLM.prepare_parse_hints(query)
        user_payload = TycheLLM.build_parser_user_payload(
            query, hints, _TYCHE_RUNTIME.observed_attribute_keys,
        )

        def _attempt(model: str) -> dict | None:
            try:
                content = TycheLLM._chat_completion_content(
                    model=model,
                    system_prompt=system_prompt,
                    user_content=user_payload,
                    temperature=0,
                )
            except Exception:
                TYCHE_LOG.warning("parse: %s raised exception", model, exc_info=True)
                return None
            if not content:
                TYCHE_LOG.warning("parse: %s returned no response", model)
                return None

            parsed = TycheLLM.coerce_json_object(content)
            if parsed is None:
                TYCHE_LOG.warning("parse: %s unparseable response", model)
                return None

            if task_type == "product":
                return TycheLLM.post_process_parse_output(parsed)
            if task_type == "shop":
                for p in parsed.get("products", []):
                    if p.get("keywords"):
                        p["keywords"] = " ".join(
                            w for w in str(p["keywords"]).split()
                            if w.lower() not in TycheKnobs.FILLER_WORDS
                        )
            return parsed
        
        parsed = _run_round_robin_inference(
            _attempt,
            primary_models=PARSE_PRIMARY_MODELS,
            candidate_models=PARSE_CANDIDATE_MODELS,
            primary_repeats=1,
            candidate_repeats=1,
        )
        if parsed is not None:
            return parsed

        TYCHE_LOG.warning("parse: all models exhausted, using regex")
        return TycheLLM.regex_fallback_parse(query)

    @staticmethod
    def _extract_service_flags(text: str) -> str | None:
        """Return a comma-separated service string derived from plain-text cues, or None."""
        tl = text.lower()
        parts: list[str] = []
        if "lazmall" in tl or "official" in tl:
            parts.append("official")
        if "free shipping" in tl or "free delivery" in tl:
            parts.append("freeShipping")
        if "lazflash" in tl or "flash sale" in tl or "flashsale" in tl:
            parts.append("flashsale")
        if "cash on delivery" in tl or "cod" in tl:
            parts.append("COD")
        return ",".join(parts) or None

    @staticmethod
    def regex_fallback_parse(query: str) -> dict:
        """Regex fallback keyword/price/service extractor."""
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

            price_range = None
            m = re.search(
                r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)",
                text, re.I,
            )
            if m:
                price_range = f"{m.group(1)}-"
            else:
                m = re.search(
                    r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)",
                    text, re.I,
                )
                if m:
                    price_range = f"{m.group(1)}-{m.group(2)}"
                elif re.search(r"(?:price|pesos|php|cost)", text, re.I):
                    m = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text)
                    if m:
                        price_range = f"{m.group(1)}-{m.group(2)}"

            service = TycheLLM._extract_service_flags(text)
            return {"keywords": keywords, "price_range": price_range, "service": service}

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


# ---------------------------------------------------------------------------
# Entry-point Tools (must keep names + signatures verbatim).
# ---------------------------------------------------------------------------

def _s_find_product_impl(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    """Search for products matching query.

    Retries without `service` when results are empty AND a service filter was set.
    """
    params = TycheCatalog.compose_search_payload(
        q,
        page=page,
        shop_id=shop_id,
        price=price,
        sort=sort,
        service=service,
    )
    result = _TYCHE_RUNTIME.proxy_http_get("/search/find_product", params) or []
    if not result and TycheCatalog.clean_service_token(service):
        retry = dict(params)
        retry.pop("service", None)
        result = _TYCHE_RUNTIME.proxy_http_get("/search/find_product", retry) or []
    return result


def _s_calculate_voucher_impl(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    """Calculate final price after applying a voucher discount."""
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(",")]
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}

    total = sum(prices)
    discount = 0.0
    voucher_applied = total >= threshold
    if voucher_applied:
        discount = TycheVoucher._compute_discount_amount(
            total,
            voucher_type=voucher_type,
            discount_value=float(discount_value),
            cap=float(cap),
            treat_fractional_percentage_as_rate=False,
        )

    total_after = float(total) - float(discount)
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": voucher_applied,
        "budget": budget,
    }





class TycheVoucher:
    """Knapsack solver, voucher utilities, voucher flow."""

    @staticmethod
    def _compute_discount_amount(
        total: float,
        *,
        voucher_type: str,
        discount_value: float,
        cap: float,
        treat_fractional_percentage_as_rate: bool = False,
    ) -> float:
        """Compute discount amount given a pre-threshold-check total."""
        if voucher_type == "fixed":
            return float(discount_value)
        if voucher_type == "percentage":
            dv = float(discount_value)
            rate = (dv / 100.0) if (not treat_fractional_percentage_as_rate or dv > 1.0) else dv
            discount = float(total) * rate
            if cap > 0:
                discount = min(discount, float(cap))
            return float(discount)
        return 0.0

    @staticmethod
    def rerank_voucher_cheaper(
        products: list,
        query_text: str,
        top_count: int = 10,
        prefer_cheaper: bool = False,
    ) -> dict | None:
        """Re-rank voucher candidates by relevance, optionally nudged toward cheaper picks."""
        if not products:
            return None
        top = sorted(
            products,
            key=lambda p: (
                TycheJudge.heuristic_voucher_overlap(p, query_text),
                -float(p.get("price") or 0),
            ),
            reverse=True,
        )[:top_count]
        pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
        details = TycheCatalog.retrieve_product_details(pids)

        def _final(p: dict) -> float:
            s = TycheJudge.heuristic_voucher_overlap(
                p, query_text, details.get(str(p.get("product_id", ""))),
            )
            if prefer_cheaper:
                s -= (p.get("price", 0) or 0) / TycheKnobs.PRICE_NUDGE_SCALE
            return s

        return max(top, key=_final)

    @staticmethod
    def is_cart_within_voucher(total: float, voucher: dict) -> bool:
        budget = float(voucher.get("budget", 0))
        if total <= budget:
            return True

        threshold = float(voucher.get("threshold", 0))
        if total < threshold:
            return False

        discount_type = str(voucher.get("discount_type", "percentage"))
        discount_value = float(voucher.get("discount_value", 0))
        cap = float(voucher.get("cap", 0))

        # Note: `discount_value` is treated as a percent here, matching calculate_voucher.
        discount = TycheVoucher._compute_discount_amount(
            float(total),
            voucher_type=discount_type,
            discount_value=discount_value,
            cap=cap,
            treat_fractional_percentage_as_rate=True,
        )
        return (float(total) - float(discount)) <= budget

    @staticmethod
    def _group_by_shop(
        candidates_per_spec: list[list[tuple[Product, float]]],
    ) -> tuple[list[dict[str, list[tuple[Product, float]]]], set[str]]:
        """Bucket (product, score) pairs by shop_id per spec; return (per_spec_by_shop, common_shops)."""
        per_spec_by_shop: list[dict[str, list[tuple[Product, float]]]] = []
        for cands in candidates_per_spec:
            bucket: dict[str, list[tuple[Product, float]]] = defaultdict(list)
            for prod, score in cands:
                sid = str(prod.get("shop_id") or "")
                if sid:
                    bucket[sid].append((prod, score))
            per_spec_by_shop.append(bucket)
        common: set[str] = set()
        for i, bucket in enumerate(per_spec_by_shop):
            shops = set(bucket.keys())
            common = shops if i == 0 else (common & shops)
        return per_spec_by_shop, common

    @staticmethod
    def run_branch_bound_budget(
        candidates_per_spec: list[list[tuple[Product, float]]],
        max_allowed_total: float,
        require_same_shop: bool = False,
        voucher: dict | None = None,
    ) -> tuple[list[Product], float, float] | None:
        """Multi-choice knapsack via DFS with branch-and-bound on price."""
        if not candidates_per_spec or any(not cands for cands in candidates_per_spec):
            return None

        if require_same_shop:
            per_spec_by_shop, common_shops = TycheVoucher._group_by_shop(candidates_per_spec)
            if not common_shops:
                return None

            best_overall: tuple[list[Product], float, float] | None = None
            for sid in common_shops:
                per_spec = [
                    per_spec_by_shop[i][sid] for i in range(len(per_spec_by_shop))
                ]
                sub = TycheVoucher.run_branch_bound_budget(
                    per_spec, max_allowed_total,
                    require_same_shop=False, voucher=voucher,
                )
                if sub is None:
                    continue
                sel, sc, pr = sub
                if (
                    best_overall is None
                    or sc > best_overall[1]
                    or (sc == best_overall[1] and pr < best_overall[2])
                ):
                    best_overall = (sel, sc, pr)
            return best_overall

        sorted_per_spec = [
            sorted(cands, key=lambda ps: float(ps[0].get("price") or 0.0))
            for cands in candidates_per_spec
        ]
        n_specs = len(sorted_per_spec)
        best: dict = {"selection": None, "score": -1.0, "price": float("inf")}

        def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
            if cur_price > max_allowed_total:
                return
            if spec_idx == n_specs:
                if voucher is not None and not TycheVoucher.is_cart_within_voucher(
                    cur_price, voucher,
                ):
                    return
                if (
                    cur_score > best["score"]
                    or (cur_score == best["score"] and cur_price < best["price"])
                ):
                    best["selection"] = [p for p, _ in partial]
                    best["score"] = cur_score
                    best["price"] = cur_price
                return
            for cand, score in sorted_per_spec[spec_idx]:
                price = float(cand.get("price") or 0.0)
                if cur_price + price > max_allowed_total:
                    break
                partial.append((cand, score))
                _dfs(spec_idx + 1, partial, cur_price + price, cur_score + score)
                partial.pop()

        _dfs(0, [], 0.0, 0.0)
        if best["selection"] is None:
            return None
        return best["selection"], best["score"], best["price"]

    @staticmethod
    def score_voucher_pool(
        specs: list[dict],
        candidates_per_spec: list[list[Product]],
    ) -> list[list[tuple[Product, float]]]:
        """LLM-score every candidate per spec using the shared batch scorer."""
        scored_per_spec: list[list[tuple[Product, float]]] = []
        for spec, products in zip(specs, candidates_per_spec):
            if not products:
                scored_per_spec.append([])
                continue
            pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
            details = TycheCatalog.retrieve_product_details(pids)
            spec_query = spec.get("query") or spec.get("keywords") or ""
            scored = TycheLLM.batch_score(
                spec_query, products, details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            scored_per_spec.append(scored)
        return scored_per_spec

    @staticmethod
    def gate_scored_by_floor(
        scored_per_spec: list[list[tuple[Product, float]]],
        threshold: float,
        top_k: int = TycheKnobs.KNAPSACK_CAND_CAP,
    ) -> list[list[tuple[Product, float]]]:
        return [
            sorted([(p, s) for p, s in cand if s >= threshold], key=lambda x: -x[1])[:top_k]
            for cand in scored_per_spec
        ]

    @staticmethod
    def knapsack_with_tiers(
        scored_per_spec: list[list[tuple[Product, float]]],
        max_allowed_total: float,
        require_same_shop: bool = False,
        voucher: dict | None = None,
    ) -> tuple[list[Product], dict] | None:
        """Knapsack with progressively relaxed score thresholds."""
        tiers = [
            (TycheKnobs.KNAPSACK_FLOOR_TIER1, "primary"),
            (TycheKnobs.KNAPSACK_FLOOR_TIER1 - TycheKnobs.KNAPSACK_TIER_STEP, "relaxed"),
            (0.0, "unfiltered"),
        ]
        for threshold, tier_name in tiers:
            filtered = TycheVoucher.gate_scored_by_floor(scored_per_spec, threshold)
            if any(not cands for cands in filtered):
                TYCHE_LOG.info(
                    "knapsack_with_tiers: tier=%s threshold=%.1f — empty spec, skip",
                    tier_name, threshold,
                )
                continue
            result = TycheVoucher.run_branch_bound_budget(
                filtered, max_allowed_total,
                require_same_shop=require_same_shop, voucher=voucher,
            )
            if result is not None:
                selection, total_score, total_price = result
                TYCHE_LOG.info(
                    "knapsack_with_tiers: tier=%s threshold=%.1f same_shop=%s "
                    "score=%.1f price=%.2f",
                    tier_name, threshold, require_same_shop, total_score, total_price,
                )
                return selection, {
                    "tier": tier_name,
                    "threshold": threshold,
                    "total_score": total_score,
                    "total_price": total_price,
                    "same_shop": require_same_shop,
                }
            TYCHE_LOG.info(
                "knapsack_with_tiers: tier=%s threshold=%.1f infeasible",
                tier_name, threshold,
            )
        return None

    @staticmethod
    def cheapest_per_spec_fallback(
        scored_per_spec: list[list[tuple[Product, float]]],
        require_same_shop: bool = False,
    ) -> tuple[list[Product], float, float] | None:
        if any(not cands for cands in scored_per_spec):
            return None

        if require_same_shop:
            per_spec_by_shop, common_shops = TycheVoucher._group_by_shop(scored_per_spec)

            if common_shops:
                best: tuple[list[Product], float, float] | None = None
                for sid in common_shops:
                    sel: list[Product] = []
                    total_score = 0.0
                    total_price = 0.0
                    for bucket in per_spec_by_shop:
                        cheap_p, cheap_s = min(
                            bucket[sid],
                            key=lambda ps: float(ps[0].get("price") or float("inf")),
                        )
                        sel.append(cheap_p)
                        total_score += cheap_s
                        total_price += float(cheap_p.get("price") or 0.0)
                    if best is None or total_price < best[2]:
                        best = (sel, total_score, total_price)
                if best is not None:
                    return best

        selection: list[Product] = []
        total_score = 0.0
        total_price = 0.0
        for cand in scored_per_spec:
            cheapest_p, cheapest_s = min(
                cand, key=lambda ps: float(ps[0].get("price") or float("inf")),
            )
            selection.append(cheapest_p)
            total_score += cheapest_s
            total_price += float(cheapest_p.get("price") or 0.0)
        return selection, total_score, total_price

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
    def default_voucher(raw: dict | None) -> dict:
        v = raw or {}
        return {
            "discount_type": v.get("discount_type", "percentage"),
            "discount_value": float(v.get("discount_value", 0)),
            "threshold": float(v.get("threshold", 0)),
            "cap": float(v.get("cap", 0)),
            "budget": float(v.get("budget", 0)),
        }

    @staticmethod
    def compute_voucher_ceiling(voucher: dict) -> float | None:
        discount_type = voucher.get("discount_type", "percentage")
        discount_value = float(voucher.get("discount_value", 0))
        min_required = float(voucher.get("threshold", 0))
        discount_cap = float(voucher.get("cap", 0))
        budget = float(voucher.get("budget", 0))

        if discount_type == "fixed":
            mx = budget + discount_value
            return mx if mx > min_required else min_required

        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        if rate <= 0 or rate >= 1:
            return None

        if discount_cap > 0 and budget * (discount_value / 100.0) > discount_cap:
            mx = budget + discount_cap
        else:
            mx = budget / (1 - rate)
        return mx

    @staticmethod
    def verify_cart_budget(prices: str, voucher: dict) -> bool:
        """Use the registered calculate_voucher tool so the check shows up in dialogue."""
        result = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
            "calculate_voucher",
            {
                "product_prices": prices,
                "voucher_type": voucher.get("discount_type", "percentage"),
                "discount_value": float(voucher.get("discount_value", 0)),
                "threshold": float(voucher.get("threshold", 0)),
                "budget": float(voucher.get("budget", 0)),
                "cap": float(voucher.get("cap", 0)),
            },
        )
        return bool(result["result"].get("within_budget"))

    @staticmethod
    def stringify_pid_list(ids: list, expected_order: list | None = None) -> str:
        seen = set()
        out: list[str] = []
        for pid in ids:
            s = str(pid).strip()
            if s and s not in seen:
                seen.add(s)
                out.append(s)
        if expected_order:
            rank = {pid: i for i, pid in enumerate(expected_order)}
            out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
        return ",".join(out) if out else TycheKnobs.FALLBACK_PID

    @staticmethod
    def _normalise_sku_options(sku_raw: Any) -> list[dict]:
        """Normalise list or dict sku_options into [{name, values}] form."""
        normalized: list[dict] = []
        if isinstance(sku_raw, list):
            for s in sku_raw:
                if not isinstance(s, dict):
                    continue
                vals = s.get("values", [])
                if not isinstance(vals, list):
                    vals = list(vals.values()) if isinstance(vals, dict) else []
                normalized.append({"name": s.get("name"), "values": vals[:5]})
            return normalized
        if isinstance(sku_raw, dict):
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

    @staticmethod
    def enrich_picks_for_narration(product_summaries: list[dict]) -> list[dict]:
        """Normalize sku_options shapes + attach attributes for narrator context."""
        try:
            pids = [str(p.get("product_id", "")) for p in product_summaries]
            TycheCatalog.retrieve_product_details(pids)
        except Exception:
            TYCHE_LOG.warning("enrich_picks_for_narration: fetch failed", exc_info=True)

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
                    normalized = TycheVoucher._normalise_sku_options(sku_raw)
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
    def rare_tokens_from_spec(spec: dict) -> list[str]:
        """Pull rare tokens from parser output for a focused BM25 query."""
        keywords_lower = str(spec.get("keywords") or "").lower()
        keyword_set = set(re.findall(r"\b[\w.]+\b", keywords_lower))

        out: list[str] = []
        seen: set[str] = set()

        constraints = spec.get("constraints") or {}
        if isinstance(constraints, dict):
            for v in constraints.values():
                for tok in re.findall(r"\b[\w.]+\b", str(v).lower()):
                    if len(tok) < 2 or tok in seen or tok in keyword_set:
                        continue
                    seen.add(tok)
                    out.append(tok)

        nu_pattern = re.compile(
            r"\b\d+(?:\.\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\b",
            re.IGNORECASE,
        )
        title = str(spec.get("hypothetical_title") or "")
        for tok in nu_pattern.findall(title):
            tl = tok.lower()
            if tl in seen or tl in keyword_set:
                continue
            seen.add(tl)
            out.append(tl)

        return out[:4]

    @staticmethod
    def rrf_merge(
        rankings: Sequence[Sequence[Product]],
        k: int = 60,
        top_n: int = 15,
    ) -> list[Product]:
        """Reciprocal-rank-fusion merge of product rankings."""
        score: dict[str, float] = {}
        best_rank: dict[str, int] = {}
        by_pid: dict[str, Product] = {}
        for ranking in rankings:
            for rank, prod in enumerate(ranking, start=1):
                pid = str(prod.get("product_id", ""))
                if not pid:
                    continue
                score[pid] = score.get(pid, 0.0) + 1.0 / (k + rank)
                if pid not in best_rank or rank < best_rank[pid]:
                    best_rank[pid] = rank
                if pid not in by_pid:
                    by_pid[pid] = prod
        sorted_pids = sorted(score, key=lambda p: (-score[p], best_rank[p]))
        return [by_pid[pid] for pid in sorted_pids[:top_n]]


# ---------------------------------------------------------------------------
# Shop coverage + anchor strategy.
# ---------------------------------------------------------------------------

class TycheShop:
    """Shop coverage map, anchor strategy, shop flow helpers."""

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
        """Search for `spec` within `shop_id`; pick best via LLM with progressive fallbacks."""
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
        if not products:
            return None
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = TycheCatalog.retrieve_product_details(pids)
        sq = spec.get("query") or spec.get("keywords") or query
        best = TycheLLM.elect_best(
            str(sq), products[:10], details,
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
        """Fallback resolution 4: best shop covering n-1 specs, fill missing via shop search."""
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
        """Build a deduped list of (score, spec_idx, product) anchor attempts."""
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
    def _determine_anchor_mode(
        top_spec_indices: list[int],
        top_by_spec: dict[int, list[Product]],
        specs: list[SearchSpec],
        global_max: float,
    ) -> tuple[int, str]:
        """Return (resolution_mode, tie_note) for the anchor-fallback strategy."""
        if len(top_spec_indices) == 1:
            spec_idx = top_spec_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                return 1, "Single global top-scoring product; anchoring directly."
            return 2, (
                f"{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} "
                f"in spec[{spec_idx}]; iterating shops by price/rank."
            )
        winning_idx = TycheShop.deepest_spec_index(top_spec_indices, specs)
        return 3, (
            f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
            f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
        )

    @staticmethod
    def fallback_anchor_resolution(
        specs: list[SearchSpec],
        spec_scored: list[list[tuple[Product, float]]],
        shop_coverage: dict[str, dict[int, list[Product]]],
        query: str, n_specs: int,
        max_anchor_shops: int = TycheKnobs.MAX_ANCHOR_SHOPS,
        deadline_s: float | None = None,
    ) -> tuple[list[str] | None, dict]:
        """Anchor strategy for when no single shop covers all specs."""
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
        resolution_mode, tie_note = TycheShop._determine_anchor_mode(
            top_spec_indices, top_by_spec, specs, global_max,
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
        """Look up prices for the resolved shop-voucher pids and check budget fit."""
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


# ---------------------------------------------------------------------------
# Pipeline: top-level orchestration calling the other classes.
# ---------------------------------------------------------------------------

class TychePipeline:
    """Top-level orchestrator: per-task handlers + dialogue assembly."""

    # ---- Dialogue helpers ----

    @staticmethod
    def append_dialog_step(
        think: str, tool_results: list, response: str, query: str, steps: list,
    ) -> None:
        steps.append(create_dialogue_step(
            think, tool_results, response, query, len(steps) + 1,
        ))

    @staticmethod
    def _default_close_think(formatted: str, status: str, llm_reason: str) -> str:
        """Build the default think string for close_dialogue when none is provided."""
        return (
            f"I am recommending product(s) {formatted} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )

    @staticmethod
    def close_dialogue(
        product_ids: list, status: str, query: str, steps: list,
        think: str = "", llm_reason: str = "",
    ) -> None:
        """Always recommend before terminating."""
        formatted = TycheVoucher.stringify_pid_list(product_ids)
        rec = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
            "recommend_product", {"product_ids": formatted},
        )
        term = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
            "terminate", {"status": status},
        )
        if not think:
            think = TychePipeline._default_close_think(formatted, status, llm_reason)
        TychePipeline.append_dialog_step(think, [rec, term], "Done.", query, steps)





    @staticmethod
    def _shop_total_from_scorer(
        sid: str,
        shop_coverage: dict,
        n_specs: int,
        pid_to_score: dict[str, float],
    ) -> tuple[float, dict[int, dict]]:
        """Return (total_score, chosen_per_spec) for a shop using pre-computed scorer scores."""
        cov = shop_coverage.get(sid) or {}
        total = 0.0
        chosen: dict[int, dict] = {}
        for spec_idx in range(n_specs):
            pool = cov.get(spec_idx) or []
            best_pid = ""
            best_score = -1.0
            for p in pool:
                pid = str(p.get("product_id", ""))
                s = pid_to_score.get(pid, 0.0)
                if s > best_score:
                    best_score = s
                    best_pid = pid
            if best_pid:
                chosen[spec_idx] = {
                    "product_id": best_pid,
                    "score": max(best_score, 0.0),
                    "reason": "",
                }
                total += max(best_score, 0.0)
        return total, chosen

    @staticmethod
    def handle_shop_task(params: dict, query: str, steps: list) -> None:
        """Find a single shop that carries all required products."""
        specs = params.get("products", [])
        n_specs = len(specs)
        if not specs:
            TychePipeline.close_dialogue(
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
                "products": [
                    {
                        "keywords": s.get("keywords"),
                        "price_range": s.get("price_range"),
                        "service": s.get("service"),
                    }
                    for s in specs
                ],
            },
            fallback=fallback_plan,
        )
        TychePipeline.append_dialog_step(think_analyze, [], "", query, steps)

        all_results: list[list[Product]] = []
        spec_scored: list[list[tuple[Product, float]]] = []
        spec_scored_full: list[list[tuple[Product, float]]] = []

        for idx, spec in enumerate(specs):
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
            all_results.append(found)

            sq = spec.get("query") or spec.get("keywords") or query
            if len(found) > 20:
                scorer_input = sorted(
                    found,
                    key=lambda p: TycheJudge.heuristic_title_overlap(p, str(sq)),
                    reverse=True,
                )[:20]
            else:
                scorer_input = list(found)
            pids = [str(p.get("product_id", "")) for p in scorer_input if p.get("product_id")]
            details = TycheCatalog.retrieve_product_details(pids)
            if _TYCHE_RUNTIME.session_runtime() > 200.0:
                TYCHE_LOG.warning(
                    "shop: spec[%d] past 200s deadline, using heuristic ranking instead of LLM batch_score",
                    idx,
                )
                scored = [
                    (p, TycheJudge.heuristic_title_overlap(p, str(sq)))
                    for p in scorer_input
                ]
            else:
                scored = TycheLLM.batch_score(
                    str(sq), scorer_input, details,
                    only_product_type=bool(spec.get("only_product_type", False)),
                )
            spec_scored_full.append(list(scored))
            filtered = [(p, s) for p, s in scored if s >= TycheKnobs.SHOP_SCORE_FLOOR]
            spec_scored.append(filtered)
            TYCHE_LOG.info(
                "shop: spec[%d] %d → %d at threshold %.1f",
                idx, len(scored), len(filtered), TycheKnobs.SHOP_SCORE_FLOOR,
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
                    f"This spec contributes to {len({str(p.get('shop_id',''))for p, _ in filtered})} distinct shops."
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
            TychePipeline.append_dialog_step(
                think_per_spec, per_spec_calls, "", query, steps,
            )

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
        TychePipeline.append_dialog_step(think_coverage, [], "", query, steps)

        # Branch 1: exactly one shop covers every spec
        if len(full_shops) == 1:
            sid = full_shops[0]
            used: set[str] = set()
            pids: list[str] = []
            for idx in range(n_specs):
                for p in shop_coverage[sid].get(idx, []):
                    pid = str(p.get("product_id", ""))
                    if pid and pid not in used:
                        pids.append(pid)
                        used.add(pid)
                        break
            if len(pids) == n_specs:
                enriched = TycheVoucher.enrich_picks_for_narration(
                    [{"product_id": pid} for pid in pids],
                )
                think_found = TycheLLM.compose_step_narrative(
                    query,
                    {
                        "shop_id": sid,
                        "note": "Only one shop found covering all product specs.",
                        "selected_products": enriched,
                    },
                    fallback=f"Only one shop ({sid}) covers all {n_specs} specs. Product IDs: {pids}.",
                )
                TychePipeline.close_dialogue(
                    pids, "success", query, steps, think=think_found,
                )
                return

        # Branch 2: several shops cover every spec — pick using cached scorer scores.
        if len(full_shops) > 1:
            pid_to_score: dict[str, float] = {
                str(p.get("product_id", "")): score
                for scored in spec_scored for p, score in scored
            }

            shop_ranked = sorted(
                (
                    (sid, *TychePipeline._shop_total_from_scorer(
                        sid, shop_coverage, n_specs, pid_to_score,
                    ))
                    for sid in full_shops
                ),
                key=lambda row: (-row[1], row[0]),
            )
            sid, best_total, chosen = shop_ranked[0]
            pids_list = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
            if sid and len(pids_list) == n_specs:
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
                think_found = TycheLLM.compose_step_narrative(
                    query,
                    {
                        "shop_id": sid,
                        "note": (
                            f"{len(full_shops)} shops cover every spec; selected the one "
                            f"with the highest aggregate scorer score (total={best_total:.1f})."
                        ),
                        "selected_products": enriched,
                        "llm_reasoning": llm_reasoning,
                    },
                    fallback=(
                        f"Selected shop {sid} (aggregate scorer score {best_total:.1f}) "
                        f"from {len(full_shops)} full-coverage candidates. "
                        f"Product IDs: {pids_list}."
                    ),
                )
                TychePipeline.close_dialogue(
                    pids_list, "success", query, steps, think=think_found,
                )
                return

        # Branch 3: no shop covers every spec — fallback strategies
        TYCHE_LOG.info(
            "shop fallback: no shop covers every spec (n_specs=%d, shops=%d); using anchor strategy.",
            n_specs, len(shop_coverage),
        )
        is_shop_voucher = (
            bool(params.get("is_shop_voucher", False))
            or "same shop" in query.lower()
        )
        anchor_cap = 4 if is_shop_voucher else TycheKnobs.MAX_ANCHOR_SHOPS
        anchor_deadline = 240.0
        pids_resolved, fallback_ctx = TycheShop.fallback_anchor_resolution(
            specs, spec_scored, shop_coverage, query, n_specs,
            max_anchor_shops=anchor_cap,
            deadline_s=anchor_deadline,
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
            TychePipeline.append_dialog_step(think_case_c, [], "", query, steps)

            enriched = TycheVoucher.enrich_picks_for_narration(
                [{"product_id": pid} for pid in pids_resolved],
            )
            winner_shop = (
                fallback_ctx.get("anchor", {}).get("shop_id")
                or fallback_ctx.get("winner_shop_id", "resolved")
            )
            pick_lines = "; ".join(
                f"pid {str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}"
                for p in (enriched or [])
            )
            think_found = TycheLLM.compose_step_narrative(
                query,
                {
                    "shop_id": winner_shop,
                    "selected_products": enriched,
                    "llm_reasoning": fallback_ctx.get("filled_specs", []),
                },
                fallback=(
                    f"Anchor strategy resolved at shop_id={winner_shop}. "
                    f"Per-spec picks: {pick_lines}. "
                    f"All {len(pids_resolved)} products are from this single shop, "
                    f"satisfying the same-shop requirement."
                ),
            )
            TychePipeline.close_dialogue(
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
                TychePipeline.close_dialogue(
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

        TychePipeline.close_dialogue(
            [TycheKnobs.FALLBACK_PID], "failure", query, steps,
            think=f"Could not find a single shop carrying all {n_specs} required products.",
        )

    @staticmethod
    def handle_voucher_null_price(
        products: list, voucher: dict, query: str, steps: list,
    ) -> None:
        """Voucher flow for when no price_range/service is set on any product spec."""
        discount_type = voucher.get("discount_type", "percentage")
        discount_value = float(voucher.get("discount_value", 0))
        cap = float(voucher.get("cap", 0))
        threshold = float(voucher.get("threshold", 0))
        budget = float(voucher.get("budget", 0))

        if discount_value <= 0:
            TYCHE_LOG.warning("null_price_voucher: discount_value=0, skipping")
            return

        if discount_type == "fixed":
            allowed_total = budget + discount_value
        else:
            rate = discount_value / 100.0 if discount_value > 1 else discount_value
            if cap > 0 and budget * (discount_value / 100.0) > cap:
                allowed_total = budget + cap
            else:
                allowed_total = budget / (1 - rate) if rate < 1 else budget

        max_items: list[dict | None] = []
        scan_calls: list = []
        for spec in products:
            sp = TycheVoucher.build_spec_query(spec, include_price=False)
            sp["price"] = f"1-{allowed_total}"
            sp["sort"] = "pricedesc"
            found: list = []
            for page in range(1, 3):
                r = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                    "find_product", {**sp, "page": page},
                )
                scan_calls.append(r)
                found.extend(r.get("result") or [])
                if found:
                    break
            max_items.append(found[0] if found else None)

        if any(item is None for item in max_items):
            TYCHE_LOG.info("null_price_voucher: spec had no result, aborting")
            return

        sorted_indices = sorted(
            range(len(max_items)),
            key=lambda i: float(max_items[i].get("price", 0)),
        )
        prices = [float(max_items[i].get("price", 0)) for i in sorted_indices]
        above_index = (
            sorted_indices[-1] if threshold > 0 and prices[-1] >= threshold else None
        )

        TYCHE_LOG.info(
            "null_price_voucher: sorted=%s above=%s allowed=%.2f",
            sorted_indices, above_index, allowed_total,
        )

        pid_map: dict[int, str] = {}
        reason_map: dict[int, str] = {}
        spent = 0.0
        budget_calls: list = []

        processing_order = (
            [above_index] + [i for i in sorted_indices if i != above_index]
            if above_index is not None else sorted_indices
        )

        for i in processing_order:
            spec = products[i]
            remaining = allowed_total - spent
            sp = TycheVoucher.build_spec_query(spec, include_price=False)
            if i == above_index:
                sp["price"] = f"{budget:.0f}-{remaining:.0f}"
            else:
                sp["price"] = f"1-{remaining:.0f}"

            found: list = []
            for page in range(1, 3):
                r = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                    "find_product", {**sp, "page": page},
                )
                budget_calls.append(r)
                found.extend(r.get("result") or [])
                if found:
                    break

            if not found:
                TYCHE_LOG.info("null_price_voucher: no results for spec %d", i)
                return

            pids_found = [
                str(p.get("product_id", "")) for p in found if p.get("product_id")
            ]
            details = TycheCatalog.retrieve_product_details(pids_found)
            picked = TycheLLM.elect_best(
                str(spec.get("query") or spec.get("keywords") or ""),
                found, details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=TycheKnobs.LLM_JUDGE_SECONDARY,
            )
            if picked is None:
                TYCHE_LOG.info("null_price_voucher: no LLM choice for spec %d", i)
                picked = found[0]

            pid_map[i] = str(picked["product_id"])
            reason_map[i] = picked.get("_llm_reason", "")
            spent += float(picked.get("price", 0) or 0)

        pids = [pid_map[i] for i in range(len(products)) if i in pid_map]
        if len(pids) == len(products):
            base = [
                {"product_id": pid_map.get(i, ""), "title": "", "price": None}
                for i in range(len(products))
            ]
            selected_info = TycheVoucher.enrich_picks_for_narration(base)
            for i, entry in enumerate(selected_info):
                entry["llm_reason"] = reason_map.get(i, "")

            voucher_constraint = {
                "budget": budget,
                "discount_type": discount_type,
                "discount_value": discount_value,
                "cap": cap,
                "threshold": threshold,
            }
            top_cands = [
                {
                    "keywords": products[i].get("keywords", ""),
                    "results_found": 1 if max_items[i] else 0,
                    "top_product": {
                        "product_id": str(max_items[i].get("product_id", "")) if max_items[i] else "",
                        "title": max_items[i].get("title", "") if max_items[i] else "",
                        "price": max_items[i].get("price") if max_items[i] else None,
                    } if max_items[i] else None,
                }
                for i in range(len(products))
            ]
            discount_desc = (
                f"fixed {discount_value}" if discount_type == "fixed"
                else f"{discount_value}%" + (f" capped at {cap}" if cap > 0 else "")
            )
            think_search = TycheLLM.compose_step_narrative(
                query,
                {
                    "budget_constraint": voucher_constraint,
                    "max_allowed_total": allowed_total,
                    "candidates_per_product": top_cands,
                },
                fallback=(
                    f"Voucher null-price scan: {len(products)} product(s). "
                    f"Budget={budget}, discount={discount_desc}, threshold={threshold}, "
                    f"allowed_total={allowed_total:.2f}."
                ),
            )
            TychePipeline.append_dialog_step(
                think_search, scan_calls + budget_calls, "", query, steps,
            )

            think_null = TycheLLM.compose_step_narrative(
                query,
                {
                    "selected_products": selected_info,
                    "total_spent": spent,
                    "allowed_total": allowed_total,
                    "budget_constraint": voucher_constraint,
                },
                fallback=(
                    f"Selected {len(pids)} products within allowed total of {allowed_total:.2f} "
                    f"(budget={budget}, discount={discount_desc}, threshold={threshold}). "
                    f"Product IDs: {pids}, total spent: {spent:.2f}."
                ),
            )
            TychePipeline.close_dialogue(pids, "success", query, steps, think=think_null)
        else:
            TYCHE_LOG.info("null_price_voucher: incomplete, falling back")

    @staticmethod
    def handle_voucher_task(params: dict, query: str, steps: list) -> None:
        """Voucher/budget flow with five paths, tried in order."""
        is_shop = (
            bool(params.get("is_shop_voucher", False))
            or "same shop" in query.lower()
        )
        products = params.get("products", [])
        voucher = TycheVoucher.default_voucher(params.get("voucher"))

        if is_shop and len(products) > 1:
            pre_step_count = len(steps)
            TychePipeline.handle_shop_task(params, query, steps)
            if len(steps) > pre_step_count:
                last = steps[-1]
                try:
                    msg = last.get("completion", {}).get("message", {})
                    tool_calls = msg.get("tool_call") or []
                    if tool_calls:
                        rec = next(
                            (tc for tc in tool_calls if tc.get("name") == "recommend_product"),
                            None,
                        )
                        if rec:
                            rec_pids_str = rec.get("parameters", {}).get("product_ids", "")
                            rec_pids = [
                                p.strip() for p in str(rec_pids_str).split(",") if p.strip()
                            ]
                            if rec_pids and rec_pids != [TycheKnobs.FALLBACK_PID]:
                                if TycheShop.verify_shop_cart_budget(rec_pids, voucher):
                                    return
                                TYCHE_LOG.info(
                                    "shop-voucher: picks don't fit budget, attempting within-shop re-search",
                                )
                except Exception:
                    TYCHE_LOG.warning(
                        "shop-voucher budget verify failed, proceeding", exc_info=True,
                    )
                return

        all_null = all(
            not p.get("price_range") and not p.get("service") for p in products
        )
        if all_null and len(steps) <= 1:
            TychePipeline.handle_voucher_null_price(products, voucher, query, steps)
            if len(steps) > 1:
                return

        allowed_total = TycheVoucher.compute_voucher_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            TychePipeline.close_dialogue(
                [TycheKnobs.FALLBACK_PID], "failure", query, steps,
                think="Could not calculate allowed total from voucher parameters.",
            )
            return

        n_specs = len(products)
        if n_specs == 0:
            TychePipeline.close_dialogue(
                [TycheKnobs.FALLBACK_PID], "failure", query, steps,
                think="No product specs found in voucher query.",
            )
            return

        kw_list = [p.get("keywords", "") for p in products]

        think_analyze = TycheLLM.compose_step_narrative(
            query,
            {
                "product_count": n_specs,
                "budget": voucher.get("budget"),
                "allowed_total": round(allowed_total, 2),
                "products": [
                    {"keywords": p.get("keywords"), "price_range": p.get("price_range")}
                    for p in products
                ],
            },
            fallback=(
                f"Voucher task: {n_specs} product(s). "
                f"Budget={voucher.get('budget')}, allowed_total={allowed_total:.2f}. "
                f"Keywords: {kw_list}."
            ),
        )

        scan_tool_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = TycheVoucher.build_spec_query(spec, include_price=False)
            sp["price"] = f"1-{allowed_total:.0f}"
            sp["sort"] = "pricedesc"
            r = _TYCHE_RUNTIME.dispatch_tool_with_backoff("find_product", sp)
            scan_tool_calls.append(r)
            found = r.get("result") or []
            max_prices.append(float(found[0].get("price", 0)) if found else 0.0)

        TychePipeline.append_dialog_step(
            think_analyze, scan_tool_calls, "", query, steps,
        )
        TYCHE_LOG.info(
            "handle_voucher_task: allowed_total=%.2f n_specs=%d max_prices=%s",
            allowed_total, n_specs, max_prices,
        )

        # ── LLM-first pick (fast path) ──────────────────────────────────
        voucher_ceiling = int(allowed_total) if allowed_total > 0 else None
        if n_specs <= 2:
            sort_variants = ["pricedesc", "priceasc"]
        elif n_specs == 3:
            sort_variants = ["pricedesc"]
        else:
            sort_variants = []

        cand_products_llm: list[list[Product]] = []
        llm_pick_calls: list = []
        for spec in products:
            sp_broad = TycheVoucher.build_spec_query(spec, include_price=False)
            rare = TycheVoucher.rare_tokens_from_spec(spec)
            rankings: list[list[Product]] = []

            r_broad = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                "find_product", {**sp_broad, "page": 1},
            )
            llm_pick_calls.append(r_broad)
            rankings.append(r_broad.get("result") or [])

            if rare:
                sp_focused = dict(sp_broad)
                sp_focused["q"] = (
                    str(sp_broad.get("q", "")) + " " + " ".join(rare)
                ).strip()
                r_focused = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                    "find_product", {**sp_focused, "page": 1},
                )
                llm_pick_calls.append(r_focused)
                rankings.append(r_focused.get("result") or [])
            else:
                r_broad_p2 = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                    "find_product", {**sp_broad, "page": 2},
                )
                llm_pick_calls.append(r_broad_p2)
                rankings.append(r_broad_p2.get("result") or [])

            for sort_opt in sort_variants:
                sp_sorted = dict(sp_broad)
                if voucher_ceiling is not None and "price" not in sp_sorted:
                    sp_sorted["price"] = f"0-{voucher_ceiling}"
                sp_sorted["sort"] = sort_opt
                r_sorted = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                    "find_product", {**sp_sorted, "page": 1},
                )
                llm_pick_calls.append(r_sorted)
                rankings.append(r_sorted.get("result") or [])

            found_llm = TycheVoucher.rrf_merge(rankings, top_n=15)

            if not found_llm and sp_broad.get("service"):
                sp_no_svc = {k: v for k, v in sp_broad.items() if k != "service"}
                r = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                    "find_product", {**sp_no_svc, "page": 1},
                )
                llm_pick_calls.append(r)
                found_llm = TycheVoucher.rrf_merge([r.get("result") or []], top_n=15)

            cand_products_llm.append(found_llm)

        if len(cand_products_llm) == n_specs and all(cand_products_llm):
            llm_picks: list[dict | None] = []
            for i, cands_i in enumerate(cand_products_llm):
                sq = products[i].get("query") or products[i].get("keywords") or query
                pids_i = [
                    str(p.get("product_id", ""))
                    for p in cands_i[:TycheKnobs.MAX_JUDGE_CANDIDATES]
                    if p.get("product_id")
                ]
                details_i = TycheCatalog.retrieve_product_details(pids_i)
                pick = TycheLLM.elect_best(
                    str(sq), cands_i[:TycheKnobs.MAX_JUDGE_CANDIDATES], details_i,
                    only_product_type=bool(products[i].get("only_product_type", False)),
                    model=TycheKnobs.LLM_JUDGE_SECONDARY,
                )
                llm_picks.append(pick)

            picks_for_feas: list[dict] = []
            for i in range(n_specs):
                resolved = (
                    llm_picks[i] if llm_picks[i] is not None
                    else cand_products_llm[i][0]
                )
                if resolved is not None:
                    picks_for_feas.append(resolved)
            if (
                len(picks_for_feas) == n_specs
                and all(p.get("price") is not None for p in picks_for_feas)
            ):
                top_prices = [str(p["price"]) for p in picks_for_feas]
                if TycheVoucher.verify_cart_budget(",".join(top_prices), voucher):
                    pids = [str(p["product_id"]) for p in picks_for_feas]
                    enriched = TycheVoucher.enrich_picks_for_narration([
                        {
                            "product_id": str(p["product_id"]),
                            "title": p.get("title", ""),
                            "price": p.get("price"),
                        }
                        for p in picks_for_feas
                    ])
                    pick_lines = "; ".join(
                        f"spec[{i}] pid={str(p['product_id'])} "
                        f"'{str(p.get('title',''))[:60]}' ₱{p.get('price')}"
                        f"{(' service=' + ','.join(p.get('service'))) if p.get('service') else ''}"
                        for i, p in enumerate(picks_for_feas)
                    )
                    total_before = sum(float(x) for x in top_prices)
                    think_ok = TycheLLM.compose_step_narrative(
                        query,
                        {
                            "selected_products": enriched,
                            "total_before_discount": total_before,
                            "budget_constraint": voucher,
                        },
                        fallback=(
                            f"After RRF retrieval (broad+focused, top-15 per spec) and the "
                            f"LLM batch-judge call, the picks are: {pick_lines}. Cart total "
                            f"before discount: ₱{total_before:.2f}, allowed_total ₱{allowed_total:.2f}, "
                            f"budget ₱{voucher.get('budget')}. The combined cart fits the voucher "
                            f"constraint without needing a cheaper-retry."
                        ),
                    )
                    TychePipeline.append_dialog_step(
                        think_ok, llm_pick_calls, "", query, steps,
                    )
                    TychePipeline.close_dialogue(pids, "success", query, steps)
                    return

                for i in range(n_specs):
                    new_picks = list(picks_for_feas)
                    best_cheap = TycheVoucher.rerank_voucher_cheaper(
                        cand_products_llm[i],
                        str(products[i].get("query") or products[i].get("keywords") or query),
                        prefer_cheaper=True,
                    )
                    if best_cheap:
                        new_picks[i] = best_cheap
                        try_prices = [
                            str(p["price"]) for p in new_picks if p.get("price") is not None
                        ]
                        if (
                            len(try_prices) == n_specs
                            and TycheVoucher.verify_cart_budget(",".join(try_prices), voucher)
                        ):
                            pids = [str(p["product_id"]) for p in new_picks]
                            enriched_retry = TycheVoucher.enrich_picks_for_narration([
                                {
                                    "product_id": str(p.get("product_id", "")),
                                    "title": p.get("title", ""),
                                    "price": p.get("price"),
                                }
                                for p in new_picks
                            ])
                            think_retry = TycheLLM.compose_step_narrative(
                                query,
                                {
                                    "selected_products": enriched_retry,
                                    "total_before_discount": round(
                                        sum(float(x) for x in try_prices), 2,
                                    ),
                                    "budget_constraint": voucher,
                                    "solver": "llm_first_cheaper_retry",
                                    "retried_spec_index": i,
                                },
                                fallback=(
                                    f"After the initial LLM picks exceeded the budget, I re-ranked "
                                    f"candidates for spec {i} ('{products[i].get('keywords','')}') "
                                    f"with a cheaper-preference. New picks: "
                                    + "; ".join(
                                        f"spec[{j}] pid={str(p.get('product_id',''))} "
                                        f"'{str(p.get('title',''))[:60]}' ₱{p.get('price')}"
                                        for j, p in enumerate(new_picks)
                                    )
                                    + f". Cart total ₱{sum(float(x) for x in try_prices):.2f} now fits "
                                    f"allowed_total ₱{allowed_total:.2f}."
                                ),
                            )
                            TychePipeline.append_dialog_step(
                                think_retry, llm_pick_calls, "", query, steps,
                            )
                            TychePipeline.close_dialogue(pids, "success", query, steps)
                            return

            kept_prices = [
                float(p.get("price") or 0.0)
                for p in picks_for_feas if p.get("price") is not None
            ]
            think_fallthrough = TycheLLM.compose_step_narrative(
                query,
                {
                    "plan": (
                        "llm_first picks or cheaper-retry picks did not fit the voucher; "
                        "falling through to the knapsack solver"
                    ),
                    "llm_first_total": (
                        round(sum(kept_prices), 2) if kept_prices else None
                    ),
                    "allowed_total": round(allowed_total, 2),
                    "budget_constraint": voucher,
                    "n_specs": n_specs,
                },
                fallback=(
                    f"LLM-first picks summed to {sum(kept_prices):.2f} with allowed_total="
                    f"{allowed_total:.2f}; neither the direct combination nor the per-spec "
                    f"cheaper retry satisfied the voucher, so I am handing off to the "
                    f"knapsack solver over the same candidate pool."
                ),
            )
            TychePipeline.append_dialog_step(
                think_fallthrough, llm_pick_calls, "", query, steps,
            )

        # ── Knapsack solver (cart-level optimiser) ──────────────────────
        scored_per_spec: list[list[tuple[Product, float]]] = []
        if (
            cand_products_llm
            and all(cand_products_llm)
            and _TYCHE_RUNTIME.session_runtime() < TycheKnobs.VOUCHER_SOFT_DEADLINE
        ):
            try:
                scored_per_spec = TycheVoucher.score_voucher_pool(
                    products, cand_products_llm,
                )
            except Exception:
                TYCHE_LOG.warning(
                    "handle_voucher_task: knapsack scoring failed", exc_info=True,
                )
                scored_per_spec = []

            if scored_per_spec and all(scored_per_spec):
                require_same_shop = bool(params.get("is_shop_voucher", False))
                ladder_result = TycheVoucher.knapsack_with_tiers(
                    scored_per_spec,
                    max_allowed_total=allowed_total,
                    require_same_shop=require_same_shop,
                    voucher=voucher,
                )
                if ladder_result is not None:
                    selection, ctx = ladder_result
                    pids = [str(p.get("product_id", "")) for p in selection]
                    total_price_k = float(ctx.get("total_price", 0.0))
                    enriched = TycheVoucher.enrich_picks_for_narration([
                        {
                            "product_id": str(p.get("product_id", "")),
                            "title": p.get("title", ""),
                            "price": p.get("price"),
                        }
                        for p in selection
                    ])
                    k_pick_lines = "; ".join(
                        f"spec[{j}] pid={str(p.get('product_id',''))} "
                        f"'{str(p.get('title',''))[:60]}' ₱{p.get('price')}"
                        for j, p in enumerate(selection)
                    )
                    think_k = TycheLLM.compose_step_narrative(
                        query,
                        {
                            "selected_products": enriched,
                            "total_before_discount": round(total_price_k, 2),
                            "budget_constraint": voucher,
                            "solver": "knapsack",
                            "tier": ctx.get("tier"),
                        },
                        fallback=(
                            f"The LLM-first picks did not fit; I ran the knapsack solver "
                            f"(tier='{ctx.get('tier')}') over the RRF candidate pools and "
                            f"selected {len(selection)} product(s): {k_pick_lines}. "
                            f"Cart total ₱{total_price_k:.2f}, allowed_total ₱{allowed_total:.2f}, "
                            f"voucher fits."
                        ),
                    )
                    TychePipeline.append_dialog_step(think_k, [], "", query, steps)
                    TychePipeline.close_dialogue(pids, "success", query, steps)
                    return

        # ── Reservation-window allocator (fallback) ─────────────────────
        remaining_order: list[int] = sorted(
            range(n_specs), key=lambda i: max_prices[i], reverse=True,
        )
        TYCHE_LOG.info(
            "handle_voucher_task: processing order=%s", remaining_order,
        )

        picked_products: list[Product] = []
        picked_orig_idx: list[int] = []
        budget_tool_calls: list = []

        while remaining_order:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum(float(p.get("price", 0)) for p in picked_products)

            found_valid = False
            for candidate_i in list(remaining_order):
                others = [j for j in remaining_order if j != candidate_i]
                reserved = sum(
                    (lo or 0.0)
                    for j in others
                    for lo, _ in [
                        TycheJudge.decode_price_band(
                            str(products[j].get("price_range") or ""),
                        )
                    ]
                )
                ceiling = allowed_total - spent - reserved
                if n_specs > 1:
                    floor = allowed_total / n_specs if is_anchor else 1.0
                else:
                    floor = 1.0

                orig_lo, orig_hi = TycheJudge.decode_price_band(
                    str(products[candidate_i].get("price_range") or ""),
                )
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float("inf"), ceiling)

                if final_lo > final_hi:
                    TYCHE_LOG.info(
                        "handle_voucher_task: spec[%d] at position %d: empty intersection "
                        "(%.2f > %.2f), trying next candidate",
                        candidate_i, position, final_lo, final_hi,
                    )
                    continue

                sp = TycheVoucher.build_spec_query(
                    products[candidate_i], include_price=False,
                )
                sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
                cands: list[Product] = []
                seen_pids: set[str] = set()
                for page in range(1, 3):
                    r = _TYCHE_RUNTIME.dispatch_tool_with_backoff(
                        "find_product", {**sp, "page": page},
                    )
                    budget_tool_calls.append(r)
                    for p in r.get("result") or []:
                        pid = str(p.get("product_id", ""))
                        if pid and pid not in seen_pids:
                            cands.append(p)
                            seen_pids.add(pid)

                if not cands:
                    TYCHE_LOG.info(
                        "handle_voucher_task: spec[%d] no results in range %.0f-%.0f",
                        candidate_i, final_lo, final_hi,
                    )
                    continue

                spec_q = (
                    products[candidate_i].get("query")
                    or products[candidate_i].get("keywords")
                    or query
                )
                top_cands = sorted(
                    cands,
                    key=lambda p: TycheJudge.heuristic_title_overlap(p, str(spec_q)),
                    reverse=True,
                )[:10]
                pids_cands = [
                    str(p.get("product_id", "")) for p in top_cands if p.get("product_id")
                ]
                details = TycheCatalog.retrieve_product_details(pids_cands)
                chosen = TycheLLM.elect_best(
                    str(spec_q), top_cands, details,
                    only_product_type=bool(
                        products[candidate_i].get("only_product_type", False),
                    ),
                    model=TycheKnobs.LLM_JUDGE_SECONDARY,
                )
                if chosen is None:
                    chosen = top_cands[0] if top_cands else cands[0]

                picked_products.append(chosen)
                picked_orig_idx.append(candidate_i)
                remaining_order = [j for j in remaining_order if j != candidate_i]
                found_valid = True
                TYCHE_LOG.info(
                    "handle_voucher_task: position %d → spec[%d] pid=%s price=%.2f range=%.0f-%.0f",
                    position, candidate_i,
                    chosen.get("product_id"), float(chosen.get("price", 0) or 0),
                    final_lo, final_hi,
                )
                break

            if not found_valid:
                TYCHE_LOG.warning(
                    "handle_voucher_task: no valid candidate at position %d, failing",
                    position,
                )
                think_fail = TycheLLM.compose_step_narrative(
                    query,
                    {
                        "position": position,
                        "allowed_total": round(allowed_total, 2),
                        "spent_so_far": round(spent, 2),
                        "note": (
                            f"No product found for spec at processing position {position} "
                            f"that fits within the remaining voucher budget."
                        ),
                    },
                    fallback=(
                        f"Could not find a suitable product for spec at position {position} "
                        f"within the remaining budget (spent={spent:.2f}, "
                        f"allowed_total={allowed_total:.2f})."
                    ),
                )
                TychePipeline.append_dialog_step(
                    think_fail, budget_tool_calls, "", query, steps,
                )

                if scored_per_spec and all(scored_per_spec):
                    fb = TycheVoucher.cheapest_per_spec_fallback(
                        scored_per_spec,
                        require_same_shop=bool(params.get("is_shop_voucher", False)),
                    )
                    if fb is not None:
                        selection_fb, _, total_fb = fb
                        pids_fb = [str(p.get("product_id", "")) for p in selection_fb]
                        enriched_fb = TycheVoucher.enrich_picks_for_narration([
                            {
                                "product_id": str(p.get("product_id", "")),
                                "title": p.get("title", ""),
                                "price": p.get("price"),
                            }
                            for p in selection_fb
                        ])
                        think_fb = TycheLLM.compose_step_narrative(
                            query,
                            {
                                "selected_products": enriched_fb,
                                "total_before_discount": round(total_fb, 2),
                                "budget_constraint": voucher,
                                "solver": "best_effort_cheapest",
                            },
                            fallback=(
                                f"Best-effort fallback: picked the cheapest product per spec "
                                f"(total {total_fb:.2f}) after the knapsack and allocator both "
                                f"failed to fit allowed_total={allowed_total:.2f}."
                            ),
                        )
                        TychePipeline.append_dialog_step(
                            think_fb, [], "", query, steps,
                        )
                        TychePipeline.close_dialogue(pids_fb, "success", query, steps)
                        return

                TychePipeline.close_dialogue(
                    [TycheKnobs.FALLBACK_PID], "failure", query, steps,
                    think=(
                        f"Could not find a product for spec at position {position} "
                        f"within the voucher budget constraints "
                        f"(allowed_total={allowed_total:.2f})."
                    ),
                )
                return

        pid_map = {
            orig_idx: str(picked_products[k].get("product_id", ""))
            for k, orig_idx in enumerate(picked_orig_idx)
        }
        price_map = {
            orig_idx: float(picked_products[k].get("price", 0) or 0)
            for k, orig_idx in enumerate(picked_orig_idx)
        }
        pids = [pid_map[i] for i in range(n_specs)]
        total_price = sum(price_map.values())
        enriched = TycheVoucher.enrich_picks_for_narration([
            {
                "product_id": pid_map[i],
                "title": picked_products[picked_orig_idx.index(i)].get("title", ""),
                "price": picked_products[picked_orig_idx.index(i)].get("price"),
            }
            for i in range(n_specs)
        ])

        think_done = TycheLLM.compose_step_narrative(
            query,
            {
                "selected_products": enriched,
                "total_before_discount": round(total_price, 2),
                "budget_constraint": voucher,
            },
            fallback=(
                f"Voucher search complete via reservation-window allocation. "
                f"Total before discount: {total_price:.2f}, allowed_total={allowed_total:.2f}, "
                f"budget={voucher.get('budget')}. Product IDs: {pids}."
            ),
        )
        TychePipeline.append_dialog_step(
            think_done, budget_tool_calls, "", query, steps,
        )
        TychePipeline.close_dialogue(pids, "success", query, steps)

    @staticmethod
    def run(problem_data: dict) -> list[dict]:
        """Top-level entry: parse → dispatch → assemble dialogue."""
        _TYCHE_RUNTIME.session_started_at = time.monotonic()
        _TYCHE_RUNTIME.product_info_cache.clear()
        _TYCHE_RUNTIME.narrator_state.remaining = TycheKnobs.NARRATOR_BUDGET_PER_PROBLEM
        setattr(_h_reasoning_tls, "events", [])
        steps: list = []
        query: str = str(problem_data.get("query", ""))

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
            keywords_list = [
                p.get("keywords") or p.get("q", "")
                for p in products_info if isinstance(p, dict)
            ]
            price_list = [
                p.get("price_range") for p in products_info if isinstance(p, dict)
            ]
            service_list = [
                p.get("service") for p in products_info if isinstance(p, dict)
            ]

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
            if (
                products_info
                and isinstance(products_info[0], dict)
                and bool(products_info[0].get("only_product_type"))
            ):
                ctx_init["only_product_type"] = True
                ctx_init["only_product_type_reason"] = (
                    "The query refers to the product type alone with no additional qualifiers "
                    "(no brand, color, material, or numeric spec). "
                    "Appending 'only' to the search query narrows results to this exact product "
                    "type and avoids unrelated products that merely contain this term."
                )
            if params.get("voucher") and isinstance(params.get("voucher"), dict):
                v = params["voucher"]
                ctx_init["budget_constraint"] = {
                    "discount_type": v.get("discount_type"),
                    "discount_value": v.get("discount_value"),
                    "threshold": v.get("threshold"),
                    "cap": v.get("cap"),
                    "budget": v.get("budget"),
                }

            think_init = TycheLLM.compose_step_narrative(
                query, ctx_init, fallback=fallback_init,
            )
            TychePipeline.append_dialog_step(think_init, [], "", query, steps)

            # Combined dispatcher routes only voucher tasks to sakura; shop/product
            # branches were dropped as dead code.
            TychePipeline.handle_voucher_task(params, query, steps)

        except Exception as exc:
            TYCHE_LOG.error("agent_main: unhandled exception", exc_info=True)
            exc_type = type(exc).__name__
            exc_msg = str(exc)[:200]
            try:
                TychePipeline.close_dialogue(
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

        _h_attach_proxy_calls_to_dialogue(steps)
        TYCHE_LOG.info("agent_main: completed with %d steps", len(steps))
        return steps


# ---------------------------------------------------------------------------
# Module-level entry point — preserves the historical name + signature.
# ---------------------------------------------------------------------------

def _s_agent_main_run(problem_data: dict) -> list[dict]:
    return TychePipeline.run(problem_data)


# ===========================================================================
# Top-level dispatcher: picks pipeline by query, then delegates to the
# matching source agent's renamed entrypoint.
# ===========================================================================


def _combined_detect_task(query: str) -> str:
    """Verbatim copy of magin's detect_task (lines 1278-1290)."""
    q = (query or "").lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and (
        any(w in q for w in (
            "both", "these", "offering", "offers", "sells", "same",
            "together", "along with",
        ))
        or MULTI_SPLIT_RE.search(query) is not None
    ):
        return "shop"
    return "product"


def agent_main(problem_data: dict) -> list[dict]:
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    task = _combined_detect_task(query)
    if task == "shop":
        _combined_set_pipeline("shop")
        return _h_agent_main_run(problem_data)
    if task == "voucher":
        _combined_set_pipeline("voucher")
        return _s_agent_main_run(problem_data)
    _combined_set_pipeline("product")
    return _m_agent_main_run(problem_data)
