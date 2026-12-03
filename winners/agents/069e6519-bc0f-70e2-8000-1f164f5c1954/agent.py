#!/usr/bin/env python3
# =============================================================================
# IMPORTS
# =============================================================================
import json
import logging
import re
import threading
import time
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
)
from src.agent.proxy_client import ProxyClient


# =============================================================================
# TYPES
# =============================================================================
ProductDict = dict[str, Any]
SpecDict = dict[str, Any]


# =============================================================================
# CONSTANTS
# =============================================================================
DEFAULT_PRODUCT_QUERY = "product"
FALLBACK_PRODUCT_ID: str = "0"

# Threshold constants
TOP_RELEVANCE_CANDIDATES = 15
CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000
SHOP_SCORE_THRESHOLD = 6.0
SHOP_SCORER_MAX_CANDIDATES = 24
SHOP_SCORER_MAX_PER_SHOP = 3
MAX_FULL_SHOPS_FOR_LLM = 5
_SINGLE_PRODUCT_LOW_SCORE = 6.0
_SINGLE_PRODUCT_FAST_ACCEPT_SCORE = 8.0
_MAX_ANCHOR_SHOPS = 8

# Private threshold constants
_SHOP_SCORER_MAX_CANDIDATES_MULTI = 16
_SHOP_SCORER_MAX_PER_SHOP_MULTI = 2
_VOUCHER_SKIP_LLM_SCORE = 8.0
_VOUCHER_REFINE_TRIGGER_SCORE = SHOP_SCORE_THRESHOLD + 0.5

# Budget constants
_CORE_LLM_BUDGET_BY_TASK: dict[str, int] = {"product": 6, "voucher": 10, "shop": 14}
_NARRATOR_LLM_BUDGET_BY_TASK: dict[str, int] = {"product": 2, "voucher": 2, "shop": 3}

# Rate limiting constants
RATE_LIMIT_PER_MIN = 90
RATE_WINDOW_SEC = 60.0
RATE_MIN_GAP = 0.7

# Tool constants
TOOL_DELAY = 0.5
TOOL_RETRIES = 3
TOOL_BACKOFF_BASE = 1.0

# Inference pacing constant
_MIN_INFERENCE_POST_INTERVAL = 0.35

# Model constants
PARSE_MODEL_PRODUCT = "deepseek-ai/DeepSeek-V3.2-TEE"
PARSE_MODEL_SHOP = "deepseek-ai/DeepSeek-V3.2-TEE"
PARSE_MODEL_VOUCHER = "deepseek-ai/DeepSeek-V3.2-TEE"
JUDGE_MODEL_PRIMARY = "openai/gpt-oss-120b-TEE"
FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"

# Retry constants
PRODUCT_JUDGE_MAX_RETRIES = 3

# Scoring stopwords
_SCORING_STOPWORDS = [
    "the","a","an","for","with","from","that","this","i","me",
    "my","looking","show","find","want","need","get","finish",
    "buy","also","and","in","is","it","am","im","priced","pesos",
    "php","price","between","than","above","below","more","less",
    "over","under","of","to","or","on","at","by","its","be","can",
    "has","have","will","would","should","item","items","both","these",
    "offering","sells","shop","budget","voucher","discount","first","second",
    "third","brand","made","using","available","support","supports","compatible",
    "please","looking","age",
]

# Regex stopwords
_REGEX_STOPWORDS = {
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
}


# =============================================================================
# CLIENTS/CACHE
# =============================================================================
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

_inference_client = ProxyClient(timeout=115, max_retries=14)
_search_client = ProxyClient(timeout=30, max_retries=5)

_inference_post_lock = threading.Lock()
_last_inference_post_mono = 0.0
_request_llm_budget_ctx = threading.local()

_detail_cache: dict[str, dict] = {}
_request_times: list[float] = []
_rate_limit_lock = threading.Lock()

_last_tool_call_time = 0.0


# =============================================================================
# PROMPTS
# =============================================================================
_PRODUCT_PROMPT = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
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
1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."
2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.
5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
8. Prefer cheaper product.
9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""

_THINK_NARRATOR_PROMPT = """You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Pick the single best-matching CASE below (most specific first). If none matches, use CASE 0. If two CASEs apply, prefer the one that names more of the keys actually present. Stay within four sentences total.

CASE 0 — Fallback when no other CASE fits:
Briefly walk the most important top-level keys in the JSON (e.g. note, scores, shop_id, product_ids, titles, prices, thresholds) in plain language. Use only values that appear; do not invent fields.

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning):
You are analysing the request before search. State what the user wants, the exact keywords you will use, price range, and service filters. If "only_product_type" is true, explain that the keywords name a bare product type so the search will append "only" — quote "only_product_type_reason" if present. If "budget_constraint" is present, give discount type, threshold, budget, and same-shop vs platform only if the JSON says so.

CASE 2 — "search_query" + "top_candidates" present (product search results):
You ran a product search. Give the search query and filters, "total_results", and the strongest few candidates from "top_candidates" (title and price). Say what you compare next.

CASE 3 — "selected" + "constraints" present (single-product choice):
You chose one product. Give product_id and title. Map each relevant constraint in "constraints" (price, service, keywords) to evidence in "selected.attributes", "selected.sku_options_sample", title, or price. Quote "llm_reason" if non-empty. If "llm_reason" mentions uncertainty, a missing spec, or a "closest" match, state that in one short clause.

CASE 4 — "product_count" + "products" present (same-shop multi-product planning):
You are preparing a same-shop search for several line items. Give the count, each line's keywords, and each line's price_range / service if present.

CASE 5 — "scoring_summary" + "score_threshold" present (same-shop LLM scoring pass):
You scored catalog hits per spec before grouping by shop. Summarise per-spec pass counts versus totals if given, the "score_threshold", and "full_coverage_shops_found". Optionally cite one concrete title/price/score from nested "top_candidates" if that helps the user follow the step.

CASE 6 — "case_c_resolution" present (anchor / Case C resolution after filtering):
No shop covered every spec in the filtered set; you used anchor or partial coverage. Summarise sub_case, anchor shop/product or winner shop, tie_note or missing_spec fields if present, using only "case_c_resolution" and "note".

CASE 7 — "shop_id" + "selected_products" present and this step is not CASE 6 alone (shop + line items confirmed):
Give shop_id. For each "selected_products" entry, give title and price (and product_id if present). If "llm_reasoning" or per-line scores exist, reference them. If "note" explains ranking or ties, mention it briefly.

CASE 8 — "budget_constraint" + "candidates_per_product" present and "selected_products" is absent (voucher candidate scan):
You inspected voucher feasibility. State discount type, threshold, cap if relevant, and "max_allowed_total". For each "candidates_per_product" row, give keywords and the top candidate title and price (and counts if present).

CASE 9 — "selected_products" present and "candidates_per_product" absent, and ("budget_constraint" in the JSON or both "total_spent" and "allowed_total" are present) (voucher or capped cart confirmed):
You finalised a multi-item cart. List each selection (title, price, product_id). If "total_spent" and "allowed_total" are present, report them and confirm total_spent is within allowed_total (or tie out to threshold/budget language from "budget_constraint" if those numbers are not both present). Quote per-item "llm_reason" if present; if any reason admits a gap or approximation, mention it briefly.

Rules:
- Always first person ("I searched…", "I selected…", "I found…", "I am planning to…").
- Anchor claims in concrete values from the JSON (IDs, titles, prices, keywords, shop IDs, attributes, scores, thresholds).
- Be specific; avoid empty filler.
- Do NOT output JSON or markdown. Plain text only.
- 2–4 sentences maximum."""

_TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _PRODUCT_PROMPT,
    "shop": _SHOP_PROMPT,
    "voucher": _VOUCHER_PROMPT,
}


# =============================================================================
# REGEX PATTERNS
# =============================================================================
_MULTI_PRODUCT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    re.IGNORECASE,
)

_BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)


# =============================================================================
# RATE LIMITING
# =============================================================================
def _wait_for_oro_request_slot() -> None:
    """Throttle ORO API requests to stay below the shared per-IP limit."""
    while True:
        sleep_for = 0.0
        with _rate_limit_lock:
            now = time.monotonic()
            cutoff = now - RATE_WINDOW_SEC

            while _request_times and _request_times[0] <= cutoff:
                _request_times.pop(0)

            if _request_times:
                since_last_request = now - _request_times[-1]
                if since_last_request < RATE_MIN_GAP:
                    sleep_for = max(
                        sleep_for,
                        RATE_MIN_GAP - since_last_request,
                    )

            if len(_request_times) >= RATE_LIMIT_PER_MIN:
                sleep_for = max(
                    sleep_for,
                    RATE_WINDOW_SEC - (now - _request_times[0]),
                )

            if sleep_for <= 0:
                _request_times.append(now)
                return

        time.sleep(sleep_for)


def _inference_post(path: str, json_data: dict) -> dict | None:
    """One inference POST at a time with a minimum gap (reduces 429s vs parallel burst)."""
    global _last_inference_post_mono
    with _inference_post_lock:
        gap = _MIN_INFERENCE_POST_INTERVAL - (time.monotonic() - _last_inference_post_mono)
        if gap > 0:
            time.sleep(gap)
        out = _inference_client.post(path, json_data=json_data)
        _last_inference_post_mono = time.monotonic()
        return out


def _reset_llm_budgets_for_task(task_type: str) -> None:
    core = _CORE_LLM_BUDGET_BY_TASK.get(task_type, 8)
    narr = _NARRATOR_LLM_BUDGET_BY_TASK.get(task_type, 2)
    _request_llm_budget_ctx.core_remaining = int(core)
    _request_llm_budget_ctx.narr_remaining = int(narr)
    _request_llm_budget_ctx.task_type = task_type


def _consume_core_llm_budget(cost: int = 1) -> bool:
    remaining = getattr(_request_llm_budget_ctx, "core_remaining", None)
    if remaining is None:
        return True
    if remaining < cost:
        return False
    _request_llm_budget_ctx.core_remaining = remaining - cost
    return True


def _consume_narrator_llm_budget(cost: int = 1) -> bool:
    remaining = getattr(_request_llm_budget_ctx, "narr_remaining", None)
    if remaining is None:
        return True
    if remaining < cost:
        return False
    _request_llm_budget_ctx.narr_remaining = remaining - cost
    return True


# =============================================================================
# API CLIENTS
# =============================================================================
def _oro_get(path: str, params: dict | None = None) -> dict | list | None:
    """Perform a rate-limited GET against the ORO API."""
    _wait_for_oro_request_slot()
    return _search_client.get(path, params)


def safe_tool_call(tool_name: str, params: dict) -> dict:
    """Execute a tool call with a short inter-call delay and exponential backoff on failure."""
    global _last_tool_call_time
    elapsed = time.monotonic() - _last_tool_call_time
    if elapsed < TOOL_DELAY:
        time.sleep(TOOL_DELAY - elapsed)

    for attempt in range(TOOL_RETRIES):
        try:
            result = execute_tool_call(tool_name, params)
            _last_tool_call_time = time.monotonic()
            return result
        except Exception:
            if attempt == TOOL_RETRIES - 1:
                raise
            backoff = TOOL_BACKOFF_BASE * (2**attempt)
            logger.warning(
                "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                tool_name,
                attempt + 1,
                TOOL_RETRIES,
                backoff,
            )
            time.sleep(backoff)
    return {}  # Should never reach here, but keeps type checker happy


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    """Search for products matching query."""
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
    if params.get("service") == "default":
        params.pop("service")
    elif params.get("service") and "default" in params["service"]:
        params["service"] = ",".join(x for x in params["service"].split(",") if x != "default")
    result = _oro_get("/search/find_product", params)
    result = result if result is not None else []
    if shop_id and not result:
        retry = dict(params)
        retry.pop("service", None)
        result = _oro_get("/search/find_product", retry) or []
    return result if isinstance(result, list) else []


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    """
    Calculate the final price after applying a voucher discount. Use this for voucher tasks to verify budget.

    Args:
        product_prices: Comma-separated product prices, e.g. "100,50,75"
        voucher_type: "fixed" for fixed discount, "percentage" for percentage discount
        discount_value: The discount amount (e.g. 18 for fixed, 42 for 42% percentage)
        threshold: Minimum total price for voucher to apply
        budget: Maximum budget the user has
        cap: Maximum discount amount for percentage vouchers (0 = no cap)

    Returns:
        Dict with: {total_before, discount_amount, total_after, within_budget, voucher_applied}
    """
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(",")]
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


@Tool
def recommend_product(product_ids: str) -> str:
    """Recommend products to the user."""
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    """End the dialogue."""
    return f"The interaction has been completed with status: {status}"


# =============================================================================
# SCORING/RELEVANCE
# =============================================================================
def _extract_query_words(query_text: str) -> list[str]:
    return list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _SCORING_STOPWORDS and len(word) > 1
        )
    )


def _build_detail_search_text(detail: ProductDict) -> tuple[str, set[str]]:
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


def _score_product_relevance(
    product: ProductDict,
    query_text: str,
    detail: ProductDict | None = None,
) -> float:
    """Higher score = better match to query (title overlap + optional detail attributes)."""
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = _extract_query_words(query_text)

    score = 0
    for query_word in query_words:
        if (
            query_word in title_words
            or query_word.endswith("s")
            and query_word[:-1] in title_words
            or not query_word.endswith("s")
            and f"{query_word}s" in title_words
            or len(query_word) >= 3
            and any(
                title_word.startswith(query_word)
                for title_word in title_words
                if len(title_word) > len(query_word)
            )
        ):
            score += 2
        elif any(
            query_word.startswith(title_word) or title_word.startswith(query_word)
            for title_word in title_words
            if len(title_word) > 2
        ):
            score += 1

        if any(char.isdigit() for char in query_word) and query_word in title:
            score += 2

    if detail:
        detail_text, exact_values = _build_detail_search_text(detail)
        detail_words = set(re.findall(r"\b\w+\b", detail_text))
        for query_word in query_words:
            if query_word in exact_values:
                score += 3
            elif f"{query_word}#" in exact_values:
                score += 5
            elif query_word in detail_words:
                score += 2

    return score


def _score_product(product: ProductDict, query_text: str, detail: ProductDict | None = None) -> int:
    """Score how well a product title (and optionally its attributes) match a query."""
    title = product.get("title", "").lower()
    t_words = set(re.findall(r"\b\w+\b", title))
    q_words = list(
        dict.fromkeys(
            w
            for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _SCORING_STOPWORDS and len(w) > 1
        )
    )

    score = 0
    for qw in q_words:
        if (
            qw in t_words
            or qw.endswith("s")
            and qw[:-1] in t_words
            or not qw.endswith("s")
            and (qw + "s") in t_words
            or len(qw) >= 3
            and any(tw.startswith(qw) for tw in t_words if len(tw) > len(qw))
        ):
            score += 2
        elif any(qw.startswith(tw) or tw.startswith(qw) for tw in t_words if len(tw) > 2):
            score += 1
        if any(c.isdigit() for c in qw) and qw in title:
            score += 2

    if detail:
        attr_text = ""
        exact_values = set()
        for k, vs in (detail.get("attributes") or {}).items():
            attr_text += " " + k.replace("_", " ")
            for v in vs if isinstance(vs, list) else [vs]:
                v_str = str(v).strip().lower()
                attr_text += " " + v_str
                exact_values.add(v_str)
        for _sku_id, opts in (detail.get("sku_options") or {}).items():
            if isinstance(opts, dict):
                for k, v in opts.items():
                    v_str = str(v).strip().lower()
                    attr_text += " " + k.replace("_", " ") + " " + v_str
                    exact_values.add(v_str)
        attr_words = set(re.findall(r"\b\w+\b", attr_text.lower()))
        for qw in q_words:
            if qw in exact_values:
                score += 3
            elif (qw + "#") in exact_values:
                score += 5
            elif qw in attr_words:
                score += 2

    return score


def _score_product_for_product_case(
    product: ProductDict, query_text: str, detail: ProductDict | None = None, parsed_spec: SpecDict | None = None
) -> float:
    """Score how well a product matches a query for the single-product task."""
    title = product.get("title", "").lower()
    t_words = set(re.findall(r"\b\w+\b", title))
    q_words = list(
        dict.fromkeys(
            w
            for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _SCORING_STOPWORDS and len(w) > 1
        )
    )
    spec = parsed_spec or {}
    score = 0.0

    for qw in q_words:
        if (
            qw in t_words
            or qw.endswith("s")
            and qw[:-1] in t_words
            or not qw.endswith("s")
            and (qw + "s") in t_words
            or len(qw) >= 3
            and any(tw.startswith(qw) for tw in t_words if len(tw) > len(qw))
        ):
            score += 2
        elif any(qw.startswith(tw) or tw.startswith(qw) for tw in t_words if len(tw) > 2):
            score += 1
        if any(c.isdigit() for c in qw) and qw in title:
            score += 2

    price = product.get("price")
    if isinstance(price, (int, float)) and spec.get("price_range"):
        lo, hi = _parse_price_range_str(spec["price_range"])
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            score -= 25
        else:
            score += 5

    product_services = set(product.get("service") or [])
    if spec.get("service"):
        required = {s.strip() for s in spec["service"].split(",") if s.strip()}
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
        exact_values = set()
        attr_words = set()
        brand_values = set()

        for k, vs in (detail.get("attributes") or {}).items():
            k_lower = k.lower()
            attr_words.update(re.findall(r"\b\w+\b", k_lower.replace("_", " ")))
            for v in vs if isinstance(vs, list) else [vs]:
                v_str = str(v).strip().lower()
                exact_values.add(v_str)
                attr_words.update(re.findall(r"\b\w+\b", v_str))

        for _sku_id, opts in (detail.get("sku_options") or {}).items():
            if isinstance(opts, dict):
                for k, v in opts.items():
                    v_str = str(v).strip().lower()
                    exact_values.add(v_str)
                    attr_words.update(re.findall(r"\b\w+\b", v_str))
                    attr_words.update(re.findall(r"\b\w+\b", k.lower().replace("_", " ")))

        for qw in q_words:
            if qw in brand_values:
                score += 8
            elif qw in exact_values or (qw + "#") in exact_values:
                score += 5
            elif qw in attr_words:
                score += 2

    return score


def _parse_price_range_str(price_range: str) -> tuple[float | None, float | None]:
    """Parse 'min-max' price string into (min, max). None for missing bounds."""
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


def _product_meets_basic_constraints(product: ProductDict, spec: SpecDict) -> bool:
    """Cheap constraint gate used for fast-accept paths."""
    price = product.get("price")
    price_range = spec.get("price_range")
    if isinstance(price, (int, float)) and price_range:
        lo, hi = _parse_price_range_str(str(price_range))
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            return False

    service_spec = spec.get("service")
    if service_spec:
        required = {s.strip() for s in str(service_spec).split(",") if s.strip()}
        offered = set(product.get("service") or [])
        if any(req not in offered for req in required):
            return False
    return True


# =============================================================================
# PRODUCT SELECTION
# =============================================================================
def _fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    """Fetch and cache product detail records for the given product IDs."""
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _detail_cache]
    for i in range(0, len(uncached), 10):
        batch = uncached[i : i + 10]
        result = _oro_get("/search/view_product_information", {"product_ids": ",".join(batch)})
        if result and isinstance(result, list):
            for p in result:
                _detail_cache[str(p.get("product_id", ""))] = p
    return {pid: _detail_cache[pid] for pid in product_ids if pid in _detail_cache}


def _select_best_product(
    products: Sequence[ProductDict],
    query_text: str,
    *,
    prefer_cheaper: bool = False,
    exclude_ids: set[str] | None = None,
) -> ProductDict | None:
    """Pick highest-scoring product; re-score top-N with detail fetch; optional price tie-break."""
    if not products:
        return None
    if exclude_ids:
        products = [
            product for product in products if str(product.get("product_id", "")) not in exclude_ids
        ]
    if not products:
        return None

    scored_products = sorted(
        products,
        key=lambda product: _score_product_relevance(product, query_text),
        reverse=True,
    )
    top_candidates = scored_products[:TOP_RELEVANCE_CANDIDATES]

    logger.info(f"===================Top Candidates: {top_candidates}=======================")
    details = _fetch_product_details(
        [
            str(product.get("product_id", ""))
            for product in top_candidates
            if product.get("product_id")
        ]
    )

    def final_score(product: ProductDict) -> float:
        score = _score_product_relevance(
            product,
            query_text,
            details.get(str(product.get("product_id", ""))),
        )
        if prefer_cheaper:
            price = product.get("price", 0) or 0
            score -= price / CHEAPER_PRICE_TIEBREAK_DIVISOR
        return score

    scored = [(p, final_score(p)) for p in top_candidates]
    if not scored:
        return None

    best_score = max(s for _, s in scored)

    tied = [p for p, s in scored if s == best_score]

    if len(tied) >= 2:
        return max(tied, key=lambda x: x.get("sold_count", 0) or 0)
    else:
        return tied[0]


def _select_best_product_for_voucher_case(
    products: list[ProductDict],
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    sel_count: int = 1,
) -> ProductDict | list[ProductDict] | None:
    """Return the product from `products` that best matches `query_text`."""
    if not products:
        return None

    preminary_top_products = sorted(
        products, key=lambda p: _score_product(p, query_text), reverse=True
    )[:top_count]
    pids = [str(p.get("product_id", "")) for p in preminary_top_products if p.get("product_id")]
    details = _fetch_product_details(pids)

    def _final_score(p: ProductDict) -> float:
        s = _score_product(p, query_text, details.get(str(p.get("product_id", ""))))
        if prefer_cheaper:
            s -= (p.get("price", 0) or 0) / CHEAPER_PRICE_TIEBREAK_DIVISOR
        return s

    if sel_count == 1:
        return max(preminary_top_products, key=_final_score)
    else:
        return sorted(preminary_top_products, key=_final_score, reverse=True)[:sel_count]


def _select_best_product_for_product_case(
    products: list[ProductDict],
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    parsed_spec: SpecDict | None = None,
) -> ProductDict | None:
    if not products:
        return None

    top = sorted(
        products,
        key=lambda p: _score_product_for_product_case(p, query_text, parsed_spec=parsed_spec),
        reverse=True,
    )[:top_count]
    pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
    details = _fetch_product_details(pids)
    if not top:
        return None
    llm_choice = _llm_choose_product(query_text, top, details, only_product_type=bool(parsed_spec.get("only_product_type", False)) if parsed_spec else False)
    logger.info(f"llm_choice: {llm_choice}")
    if llm_choice is not None:
        return llm_choice
    return max(
        top,
        key=lambda p: _score_product_for_product_case(
            p, query_text, details.get(str(p.get("product_id", ""))), parsed_spec=parsed_spec
        ),
    )


def _parse_json_object_from_llm(content: str) -> dict | None:
    """Parse a single JSON object from LLM text; tolerant of fences and extra prose."""
    cleaned = re.sub(r"```json?\s*", "", content)
    cleaned = re.sub(r"```\s*$", "", cleaned).strip()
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


def _extract_judge_json(content: str) -> dict | None:
    """Extract a JSON object from an LLM response, tolerant of code fences."""
    return _parse_json_object_from_llm(content)


def _product_judge_payload(
    product: ProductDict, detail: ProductDict | None, query_text: str
) -> dict:
    """Build a compact per-candidate payload for the product judge LLM."""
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
            for w in re.findall(r"\b\w+\b", " ".join(str(v).lower() for v in opt.values()))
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

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": product.get("title", ""),
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": (detail or {}).get("attributes", {}),
        "sku_options_preview": sku_preview[:8],
    }


def _llm_choose_product(
    query_text: str,
    candidates: list[ProductDict],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = JUDGE_MODEL_PRIMARY,
) -> ProductDict | None:
    if not _consume_core_llm_budget():
        logger.info("ProductJudge: core LLM budget exhausted, skipping judge")
        return None

    payload = {
        "request": query_text,
        "candidates": [
            _product_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates[:15]
        ],
        "only_product_type": only_product_type
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, FALLBACK_MODEL]

    for m in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _inference_post(
                "/inference/chat/completions",
                {
                    "model": m,
                    "temperature": 0.5,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _PRODUCT_JUDGE_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (result and result.get("choices")):
                logger.warning(
                    "ProductJudge: %s no response (attempt %d/%d)",
                    m,
                    attempt,
                    PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _extract_judge_json(content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "ProductJudge: %s invalid JSON (attempt %d/%d)",
                    m,
                    attempt,
                    PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            best_pid = str(parsed.get("best_product_id", "")).strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                relevance_score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                relevance_score = 0.0
            logger.info(
                "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                best_pid, reason, relevance_score,
            )
            for product in candidates[:15]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    result_product = dict(product)
                    result_product["_llm_reason"] = reason
                    result_product["_llm_relevance_score"] = relevance_score
                    return result_product

            logger.warning(
                "ProductJudge: %s returned unknown pid=%s (attempt %d/%d)",
                m,
                best_pid,
                attempt,
                PRODUCT_JUDGE_MAX_RETRIES,
            )
        logger.warning(
            "ProductJudge: %s exhausted %d retries, trying next model",
            m,
            PRODUCT_JUDGE_MAX_RETRIES,
        )

    logger.warning("ProductJudge: all models exhausted, falling back to heuristic")
    return None


def _normalize_service(service: str | None) -> str | None:
    """Map UI 'default' / comma lists to API service filter string."""
    if not service:
        return service
    if service == "default":
        return None

    services = [
        part.strip() for part in service.split(",") if part.strip() and part.strip() != "default"
    ]
    return ",".join(services) or None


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


def _search_products(params: dict[str, Any]) -> list[ProductDict]:
    result = _search_client.get("/search/find_product", params)
    return result if isinstance(result, list) else []


def _deduplicate_products(products: list[ProductDict]) -> list[ProductDict]:
    """Deduplicate products by product_id, preserving order."""
    seen: set = set()
    out: list = []
    for p in products:
        pid = str(p.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            out.append(p)
    return out


def _format_product_ids(ids: list, expected_order: list | None = None) -> str:
    """Deduplicate IDs, optionally sort by expected order, and join with commas."""
    seen = set()
    out = []
    for pid in ids:
        pid = str(pid).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    if expected_order:
        rank = {pid: i for i, pid in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ",".join(out) if out else FALLBACK_PRODUCT_ID


# =============================================================================
# QUERY PARSING
# =============================================================================
def _infer_task_type(query: str) -> str:
    """Heuristically determine whether the query is for a product, shop, or voucher."""
    q = query.lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and any(w in q for w in ("both", "these", "offering", "offers", "sells", "same")):
        return "shop"
    return "product"


def _sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return "product"
    filtered = [
        w
        for w in text.lower().split()
        if w not in _SCORING_STOPWORDS
    ]
    if not filtered:
        return "product"
    return " ".join(dict.fromkeys(filtered))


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


def _extract_query_params_llm(query: str, task_type: str) -> dict:
    if not _consume_core_llm_budget():
        logger.info("LLM extraction budget exhausted; using regex parser")
        return _extract_query_params_regex(query)

    system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)
    if task_type == "product":
        default_model = PARSE_MODEL_PRODUCT
    elif task_type == "shop":
        default_model = PARSE_MODEL_SHOP
    else:
        default_model = PARSE_MODEL_VOUCHER

    model = getenv("SANDBOX_MODEL", default_model)
    result = _inference_post(
        "/inference/chat/completions",
        {
            "model": model,
            "temperature": 0,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query},
            ],
        },
    )
    if result and result.get("choices"):
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = _parse_json_object_from_llm(content)
        if parsed is not None:
            if task_type == "product":
                return _sanitize_product_search_params(parsed)
            if task_type == "shop":
                for p in parsed.get("products", []):
                    if p.get("keywords"):
                        p["keywords"] = " ".join(
                            w for w in p["keywords"].split() if w.lower() not in _SCORING_STOPWORDS
                        )
            return parsed
        logger.warning("LLM extraction: %s returned unparseable response, trying next", model)
    else:
        logger.warning("LLM extraction: %s returned no response, trying next", model)

    logger.warning("LLM extraction failed on all models; falling back to regex")
    return _extract_query_params_regex(query)


def _extract_query_params_regex(query: str) -> dict:
    """Regex-based fallback to extract structured search parameters from a query."""
    task_type = _infer_task_type(query)

    def _extract_product_spec(text: str) -> dict:
        alpha_words = [
            w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text.lower()) if w not in _REGEX_STOPWORDS
        ]
        alnum_tokens = re.findall(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text.lower())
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
            m = re.search(r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)", text, re.I)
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

    product_text = _BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query

    parts = [
        p.strip() for p in _MULTI_PRODUCT_SPLIT_RE.split(product_text) if p and len(p.strip()) > 10
    ]
    if not parts:
        parts = [query]

    products = [_extract_product_spec(p) for p in parts]
    products = [p for p in products if len(p["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())

    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


def _spec_to_find_product_params(product: dict, *, include_price: bool = True) -> dict[str, Any]:
    """Build `find_product` params from one `products[]` spec."""
    keywords = product.get("keywords", "product")
    service = product.get("service")

    if not service and bool(product.get("only_product_type")):
        q = keywords + " only"
    else:
        q = keywords

    params: dict[str, Any] = {"q": q}
    if include_price and product.get("price_range"):
        params["price"] = product["price_range"]
    if service:
        params["service"] = service
    return params


# =============================================================================
# VOUCHER HANDLING
# =============================================================================
def _normalize_voucher_fields(raw: dict | None) -> dict:
    v = raw or {}
    return {
        "discount_type": v.get("discount_type", "percentage"),
        "discount_value": float(v.get("discount_value", 0)),
        "threshold": float(v.get("threshold", 0)),
        "cap": float(v.get("cap", 0)),
        "budget": float(v.get("budget", 0)),
    }


def voucher_max_total_price(voucher: dict) -> float | None:
    discount_type = voucher.get("discount_type", "percentage")
    discount_rate = float(voucher.get("discount_value", 0))
    min_required = float(voucher.get("threshold", 0))
    discount_cap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))

    if discount_type == "fixed":
        max_price = budget + discount_rate
        if max_price <= min_required:
            return min_required
        return max_price

    rate = discount_rate / 100.0 if discount_rate > 1 else discount_rate
    if rate <= 0 or rate >= 1:
        return None

    if discount_cap > 0 and budget * (discount_rate / 100.0) > discount_cap:
        max_price = budget + discount_cap
    else:
        max_price = budget / (1 - rate)

    if max_price <= min_required:
        return max_price

    return max_price


def _voucher_keywords_from_free_text(text: str, max_words: int = 10) -> str | None:
    """Turn arbitrary free text into a compact keyword slug (no domain rules)."""
    if not (text or "").strip():
        return None
    words = [
        w
        for w in re.findall(r"\b\w+\b", text.lower())
        if len(w) > 1 and w not in _SCORING_STOPWORDS
    ]
    if not words:
        return None
    return " ".join(words[:max_words])


def _voucher_spec_query_fallback_keywords(spec: SpecDict) -> str | None:
    """If the structured `keywords` differ from the spec's `query`, use query as a second axis."""
    slug = _voucher_keywords_from_free_text(str(spec.get("query") or ""))
    if not slug or len(slug) < 4:
        return None
    kw = (spec.get("keywords") or "").strip()
    if not kw:
        return slug
    kw_t = set(re.findall(r"\b\w+\b", kw.lower()))
    sl_t = set(re.findall(r"\b\w+\b", slug.lower()))
    if not kw_t or not sl_t:
        return slug
    inter = len(kw_t & sl_t)
    if inter >= min(len(kw_t), len(sl_t), 3):
        return None
    return slug


def _voucher_merge_pool_and_rejudge(
    spec: SpecDict,
    session_query: str,
    pool: list[ProductDict],
    picked: ProductDict | None,
    picked_score: float,
) -> tuple[ProductDict | None, float]:
    """Re-run the judge on the deduped candidate pool."""
    if not pool:
        return picked, picked_score
    pids = [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
    details = _fetch_product_details(pids)
    better = _llm_choose_product(
        spec.get("query") or session_query,
        pool[:TOP_RELEVANCE_CANDIDATES],
        details,
        only_product_type=False,
        model=FALLBACK_MODEL,
    )
    if not better:
        return picked, picked_score
    ns = float(better.get("_llm_relevance_score", 0))
    if picked is None or ns > picked_score:
        return better, ns
    return picked, picked_score


def _check_feasible_voucher(prices: str, voucher: dict) -> bool:
    discount_type = voucher.get("discount_type", "percentage")
    discount_value = float(voucher.get("discount_value", 0))
    threshold = float(voucher.get("threshold", 0))
    cap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))

    voucher_result = safe_tool_call(
        "calculate_voucher",
        {
            "product_prices": prices,
            "voucher_type": discount_type,
            "discount_value": discount_value,
            "threshold": threshold,
            "budget": budget,
            "cap": cap,
        },
    )

    return voucher_result["result"]["within_budget"]


def _voucher_spec_needs_llm_judge(spec: SpecDict, candidates: list[ProductDict]) -> bool:
    """Return True when voucher spec candidates are ambiguous enough for LLM judging."""
    if len(candidates) <= 1:
        return False
    probe = candidates[:3]
    q = spec.get("query") or spec.get("keywords") or DEFAULT_PRODUCT_QUERY
    pids = [str(c.get("product_id", "")) for c in probe if c.get("product_id")]
    details = _fetch_product_details(pids)
    scored = []
    for c in probe:
        pid = str(c.get("product_id", ""))
        scored.append(
            (
                c,
                float(_score_product(c, str(q), details.get(pid))),
            )
        )
    scored.sort(key=lambda x: x[1], reverse=True)
    top = scored[0][1]
    second = scored[1][1] if len(scored) > 1 else float("-inf")
    return not (top >= _VOUCHER_SKIP_LLM_SCORE and top >= second + 2.0)


# =============================================================================
# SHOP SEARCH
# =============================================================================
def _search_products_for_spec(
    spec: SpecDict,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[ProductDict]:
    """Search using spec q/keywords/price; optionally drop service from the API call (widens results)."""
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


def _group_products_by_shop(
    broad_results: Sequence[Sequence[ProductDict]],
) -> dict[str, dict[int, list[ProductDict]]]:
    """Invert broad results: shop_id -> spec_index -> products from that search."""
    shop_coverage: dict[str, dict[int, list[ProductDict]]] = defaultdict(lambda: defaultdict(list))
    for index, products in enumerate(broad_results):
        for product in products:
            shop_id = str(product.get("shop_id", ""))
            if shop_id:
                shop_coverage[shop_id][index].append(product)
    return shop_coverage


def _product_matches_services(product: ProductDict, service_spec: str | None) -> bool:
    """True if product's service tags include every comma-separated requirement."""
    if not service_spec:
        return True
    required = [part.strip() for part in str(service_spec).split(",") if part.strip()]
    if not required:
        return True
    offered = product.get("service") or []
    if not isinstance(offered, list):
        offered = []
    return all(req in offered for req in required)


def _filter_products_by_spec_services(
    products: Sequence[ProductDict], spec: SpecDict
) -> list[ProductDict]:
    service_spec = spec.get("service")
    if not service_spec:
        return list(products)
    return [p for p in products if _product_matches_services(p, service_spec)]


def _pick_best_shop_by_llm_scores(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[ProductDict]]],
    specs: list[SpecDict],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    """For each candidate shop, call the LLM per spec to get relevance scores.

    Returns the shop with the highest total score and a mapping of
    spec_index -> {"product_id": str, "reason": str, "score": float}
    for every spec that shop covers.
    """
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
            pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
            details = _fetch_product_details(pids)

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
        best_shop_id, best_total_score, best_chosen,
    )
    return best_shop_id, best_chosen


def _pick_best_shop_from_scored(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[ProductDict]]],
    spec_scored: list[list[tuple[ProductDict, float]]],
    specs: list[SpecDict],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    """Pick best shop using already-computed per-spec scores (no extra LLM calls)."""
    pid_score_maps: list[dict[str, float]] = []
    for scored in spec_scored:
        m: dict[str, float] = {}
        for p, s in scored:
            pid = str(p.get("product_id", "")).strip()
            if pid and pid not in m:
                m[pid] = float(s)
        pid_score_maps.append(m)

    best_shop_id: str | None = None
    best_total = float("-inf")
    best_tie = float("-inf")
    best_chosen: dict[int, dict] = {}

    for shop_id in shop_ids:
        cov = shop_coverage.get(shop_id) or {}
        total = 0.0
        tie_strength = 0.0
        chosen: dict[int, dict] = {}

        for spec_idx, spec in enumerate(specs):
            pool = list(cov.get(spec_idx) or [])
            if not pool:
                continue

            score_map = pid_score_maps[spec_idx] if spec_idx < len(pid_score_maps) else {}
            ranked = sorted(
                pool,
                key=lambda p: score_map.get(str(p.get("product_id", "")).strip(), 0.0),
                reverse=True,
            )
            best_p = ranked[0]
            best_pid = str(best_p.get("product_id", "")).strip()
            best_s = float(score_map.get(best_pid, 0.0))
            total += best_s

            sq = spec.get("query") or spec.get("keywords") or query
            lex = float(_score_product_relevance(best_p, str(sq)))
            price = float(best_p.get("price", 0) or 0)
            tie_strength += lex - (price / CHEAPER_PRICE_TIEBREAK_DIVISOR)
            chosen[spec_idx] = {"product_id": best_pid, "reason": "", "score": best_s}

        if total > best_total or (total == best_total and tie_strength > best_tie):
            best_total = total
            best_tie = tie_strength
            best_shop_id = shop_id
            best_chosen = chosen

    logger.info(
        "_pick_best_shop_from_scored: winner=%s total=%.2f tie=%.2f",
        best_shop_id,
        best_total if best_total != float("-inf") else -1.0,
        best_tie if best_tie != float("-inf") else -1.0,
    )
    return best_shop_id, best_chosen


def _llm_score_products(
    query_text: str,
    candidates: list[ProductDict],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = JUDGE_MODEL_PRIMARY,
    max_candidates: int | None = None,
    max_per_shop: int | None = None,
) -> list[tuple[ProductDict, float]]:
    """Score every candidate with the LLM batch scorer.

    Returns a list of (product, score) pairs sorted by score descending.
    Falls back to heuristic scoring if the LLM is unavailable.
    """
    if not candidates:
        return []

    cap_total = max_candidates if max_candidates is not None else SHOP_SCORER_MAX_CANDIDATES
    cap_per_shop = max_per_shop if max_per_shop is not None else SHOP_SCORER_MAX_PER_SHOP
    candidates_for_scoring = list(candidates)
    if len(candidates_for_scoring) > cap_total:
        ranked = sorted(
            candidates_for_scoring,
            key=lambda p: _score_product_relevance(p, query_text),
            reverse=True,
        )
        shortlisted: list[ProductDict] = []
        per_shop_kept: dict[str, int] = defaultdict(int)
        for p in ranked:
            sid = str(p.get("shop_id", "")).strip()
            if sid and per_shop_kept[sid] >= cap_per_shop:
                continue
            shortlisted.append(p)
            if sid:
                per_shop_kept[sid] += 1
            if len(shortlisted) >= cap_total:
                break
        if len(shortlisted) < cap_total:
            seen = {str(p.get("product_id", "")).strip() for p in shortlisted}
            for p in ranked:
                pid = str(p.get("product_id", "")).strip()
                if pid and pid in seen:
                    continue
                shortlisted.append(p)
                if pid:
                    seen.add(pid)
                if len(shortlisted) >= cap_total:
                    break
        candidates_for_scoring = shortlisted
        logger.info(
            "ShopScorer: shortlist %d/%d candidates (max_per_shop=%d)",
            len(candidates_for_scoring),
            len(candidates),
            cap_per_shop,
        )

    if not _consume_core_llm_budget():
        logger.info("ShopScorer: core LLM budget exhausted, using heuristic scoring")
        scored = [(p, 7.0 if _score_product_relevance(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    payload = {
        "request": query_text,
        "candidates": [
            _product_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates_for_scoring
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, FALLBACK_MODEL]

    for m in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _inference_post(
                "/inference/chat/completions",
                {
                    "model": m,
                    "temperature": 0.5,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _SHOP_SCORER_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (result and result.get("choices")):
                logger.warning(
                    "ShopScorer: %s no response (attempt %d/%d)", m, attempt, PRODUCT_JUDGE_MAX_RETRIES
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            cleaned = re.sub(r"```json?\s*", "", content)
            cleaned = re.sub(r"```\s*$", "", cleaned).strip()
            parsed = None
            try:
                parsed = json.loads(cleaned)
            except json.JSONDecodeError:
                m_arr = re.search(r"\[.*\]", content, re.DOTALL)
                if m_arr:
                    try:
                        parsed = json.loads(m_arr.group())
                    except json.JSONDecodeError:
                        pass

            if not isinstance(parsed, list):
                logger.warning(
                    "ShopScorer: %s invalid JSON array (attempt %d/%d)", m, attempt, PRODUCT_JUDGE_MAX_RETRIES
                )
                continue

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

            scored = [(p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: x[1], reverse=True)
            logger.info("ShopScorer: %s scored %d products", m, len(scored))
            return scored

    logger.warning("ShopScorer: all models exhausted, falling back to heuristic scoring")
    scored = [
        (p, 7.0 if _score_product_relevance(p, query_text) > 0 else 0.0)
        for p in candidates
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def _pick_winning_spec_by_depth(spec_indices: list[int], specs: list[SpecDict]) -> int:
    """Choose which tied spec to anchor on using depth scoring.

    Depth scoring rules (applied to all tied specs; highest wins):
      +1   spec has the most keywords (word count) among tied specs
      +1   spec has an open-ended price range  (e.g. "50-" or "-30")
      +1.5 spec has an exact price range       (e.g. "30-50")
      +1   spec has the most service terms among tied specs
    If scores are still tied, the first index in spec_indices is returned.
    """
    def _raw(spec: SpecDict) -> tuple[float, int, int]:
        kw_count = len((spec.get("keywords") or "").split())
        price_score = 0.0
        price_range = spec.get("price_range") or ""
        if price_range and "-" in price_range:
            parts = price_range.split("-", 1)
            lo, hi = parts[0].strip(), parts[1].strip()
            if lo and hi:
                price_score = 1.5
            elif lo or hi:
                price_score = 1.0
        svc_count = len(
            [s.strip() for s in (spec.get("service") or "").split(",") if s.strip()]
        )
        return (price_score, kw_count, svc_count)

    raw = {idx: _raw(specs[idx]) for idx in spec_indices}
    max_kw  = max(d[1] for d in raw.values())
    max_svc = max(d[2] for d in raw.values())

    final: dict[int, float] = {}
    for idx, (price_s, kw, svc) in raw.items():
        score = price_s
        if kw  == max_kw:  score += 1.0
        if svc == max_svc: score += 1.0
        final[idx] = score

    max_score = max(final.values())
    winners = [idx for idx, s in final.items() if s == max_score]
    return winners[0]


def _search_and_pick_spec_for_shop(
    spec: SpecDict, shop_id: str, query: str
) -> ProductDict | None:
    """Search for a product matching `spec` within `shop_id`; pick best via LLM.

    Falls back through: service-relaxed → short keyword (first 2 words) when
    each stage returns no products.
    """
    products = _search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)

    if not products:
        kw = spec.get("keywords") or spec.get("q") or ""
        words = kw.split()
        if len(words) > 2:
            short_spec = dict(spec)
            short_spec["keywords"] = " ".join(words[:2])
            short_spec.pop("service", None)
            products = _search_products_for_spec(short_spec, shop_id=shop_id, omit_service_from_api=True)

    if not products and spec.get("only_product_type"):
        relaxed_spec = dict(spec)
        relaxed_spec["only_product_type"] = False
        relaxed_spec.pop("service", None)
        products = _search_products_for_spec(relaxed_spec, shop_id=shop_id, omit_service_from_api=True)

    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _fetch_product_details(pids)
    spec_query = spec.get("query") or spec.get("keywords") or query
    best = _llm_choose_product(
        spec_query, products[:15], details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=FALLBACK_MODEL,
    )
    return best if best is not None else (products[0] if products else None)


def _try_partial_shop_coverage(
    specs: list[SpecDict],
    spec_scored: list[list[tuple[ProductDict, float]]],
    shop_coverage: dict[str, dict[int, list[ProductDict]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    """Sub-case 4 (n_specs >= 3): find the best shop covering n_specs-1 specs,
    then fill the single missing spec by searching within that shop.

    Shops are ranked by the sum of LLM scores of their best product per covered spec.
    Returns (pids | None, reasoning_context).
    """
    target = n_specs - 1
    partial_shops = {
        sid: cov for sid, cov in shop_coverage.items() if len(cov) == target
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
                (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in products),
                default=0.0,
            )
        return total

    shop_scores = {sid: _shop_total(cov) for sid, cov in partial_shops.items()}
    max_score   = max(shop_scores.values())
    best_shops  = [sid for sid, s in shop_scores.items() if s == max_score]
    winner_shop = best_shops[0]

    coverage = partial_shops[winner_shop]
    covered  = set(coverage.keys())
    missing_idx = next(i for i in range(n_specs) if i not in covered)

    pids: list[str | None] = [None] * n_specs
    for spec_idx in covered:
        shop_pids = {str(p.get("product_id", "")) for p in coverage[spec_idx]}
        best_p = next(
            (p for p, _ in spec_scored[spec_idx] if str(p.get("product_id", "")) in shop_pids),
            coverage[spec_idx][0] if coverage[spec_idx] else None,
        )
        if best_p:
            pids[spec_idx] = str(best_p.get("product_id", ""))

    best_missing = _search_and_pick_spec_for_shop(specs[missing_idx], winner_shop, query)
    if not best_missing:
        return None, {}
    pids[missing_idx] = str(best_missing.get("product_id", ""))

    if not all(pid is not None for pid in pids):
        return None, {}

    context = {
        "sub_case": 4,
        "partial_shops_evaluated": len(partial_shops),
        "winner_shop_id": winner_shop,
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
    return [pid for pid in pids if pid is not None], context


def _case_c_anchor_try_order(
    shop_best: dict[str, tuple[float, int, ProductDict]],
    spec_scored: list[list[tuple[ProductDict, float]]],
    n_specs: int,
    max_shops: int,
) -> list[tuple[float, int, ProductDict]]:
    """Pick anchor (score, spec_idx, product) tries without spec[0] monopolizing the queue.

    `shop_best` alone sorts shops by their single best hit, which is often spec[0] for
    multi-item queries. Then we burn all anchor attempts on shops that never stock
    spec[1]. Interleave top-ranked products per spec first, then pad from global order.
    """
    seen_shop: set[str] = set()
    out: list[tuple[float, int, ProductDict]] = []

    def _push(entry: tuple[float, int, ProductDict]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get("shop_id", "") or "")
        if not sid or sid in seen_shop:
            return
        seen_shop.add(sid)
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

    global_ranked = sorted(shop_best.values(), key=lambda x: x[0], reverse=True)
    for entry in global_ranked:
        _push(entry)
        if len(out) >= max_shops:
            break
    return out


def _try_anchor_shop(
    anchor_shop_id: str,
    anchor_spec_idx: int,
    anchor_product: ProductDict,
    specs: list[SpecDict],
    n_specs: int,
    query: str,
) -> tuple[list[str] | None, list[dict]]:
    """Attempt to fill all specs using `anchor_shop_id`.

    Returns (pids, filled_specs_info) on success, (None, []) on failure.
    """
    pids: list[str | None] = [None] * n_specs
    pids[anchor_spec_idx] = str(anchor_product.get("product_id", ""))
    filled: list[dict] = []

    for i in range(n_specs):
        if i == anchor_spec_idx:
            continue
        best = _search_and_pick_spec_for_shop(specs[i], anchor_shop_id, query)
        if not best:
            logger.info(
                "_try_anchor_shop: no product for spec[%d] in shop %s", i, anchor_shop_id
            )
            return None, []
        pids[i] = str(best.get("product_id", ""))
        filled.append({
            "spec_idx": i,
            "keywords": specs[i].get("keywords", ""),
            "product_id": str(best.get("product_id", "")),
            "title": best.get("title", ""),
            "price": best.get("price"),
            "llm_reason": best.get("_llm_reason", ""),
        })

    if not all(pid is not None for pid in pids):
        return None, []
    return [pid for pid in pids if pid is not None], filled


def _resolve_case_c(
    specs: list[SpecDict],
    spec_scored: list[list[tuple[ProductDict, float]]],
    shop_coverage: dict[str, dict[int, list[ProductDict]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    """Case C anchor-product strategy (no full-coverage shop after score filtering).

    Sub-case 4 (n_specs >= 3): try shops that cover n_specs-1 specs first.

    Sub-cases 1/2/3 — build a ranked list of candidate anchor shops from the
    globally top-scored products across all specs, then try each in order
    (up to _MAX_ANCHOR_SHOPS=5) until one successfully covers all specs:
      1. Single clear global winner          → anchor it directly.
      2. Tied products within the SAME spec  → anchor the cheapest first,
                                               then others in price order.
      3. Tied products across DIFFERENT specs → depth-score selects primary
                                               anchor spec; others tried next.

    Returns (pids | None, reasoning_context).
    """
    if n_specs >= 3:
        pids, ctx = _try_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if pids:
            return pids, ctx

    global_max = max(
        (scored[0][1] for scored in spec_scored if scored),
        default=0.0,
    )
    if global_max <= 0:
        return None, {}

    shop_best: dict[str, tuple[float, int, ProductDict]] = {}
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            sid = str(product.get("shop_id", ""))
            if not sid:
                continue
            if sid not in shop_best or score > shop_best[sid][0]:
                shop_best[sid] = (score, spec_idx, product)

    ranked_anchors = _case_c_anchor_try_order(shop_best, spec_scored, n_specs, _MAX_ANCHOR_SHOPS)

    top_by_spec: dict[int, list[ProductDict]] = defaultdict(list)
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            if score >= global_max:
                top_by_spec[spec_idx].append(product)

    top_spec_indices = list(top_by_spec.keys())
    if len(top_spec_indices) == 1:
        spec_idx   = top_spec_indices[0]
        candidates = top_by_spec[spec_idx]
        if len(candidates) == 1:
            sub_case = 1
            tie_note = "Single global top-scoring product; anchoring directly."
        else:
            sub_case = 2
            tie_note = (
                f"{len(candidates)} products tied at score {global_max:.1f} "
                f"in spec[{spec_idx}]; trying cheapest first."
            )
    else:
        winning_spec_idx = _pick_winning_spec_by_depth(top_spec_indices, specs)
        sub_case = 3
        tie_note = (
            f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
            f"depth scoring selected spec[{winning_spec_idx}] as primary anchor spec."
        )

    for attempt_num, (score, anchor_spec_idx, anchor_product) in enumerate(ranked_anchors):
        anchor_shop_id = str(anchor_product.get("shop_id", ""))
        if not anchor_shop_id:
            continue

        logger.info(
            "_resolve_case_c: attempt %d/%d — sub_case=%d anchor spec_idx=%d "
            "product_id=%s shop_id=%s score=%.1f",
            attempt_num + 1, len(ranked_anchors),
            sub_case, anchor_spec_idx, anchor_product.get("product_id"),
            anchor_shop_id, score,
        )

        pids, filled_specs = _try_anchor_shop(
            anchor_shop_id, anchor_spec_idx, anchor_product, specs, n_specs, query
        )
        if pids:
            context = {
                "sub_case": sub_case,
                "global_max_score": global_max,
                "tie_note": tie_note,
                "anchor_attempt": attempt_num + 1,
                "anchor": {
                    "spec_idx": anchor_spec_idx,
                    "keywords": specs[anchor_spec_idx].get("keywords", ""),
                    "product_id": str(anchor_product.get("product_id", "")),
                    "title": anchor_product.get("title", ""),
                    "price": anchor_product.get("price"),
                    "shop_id": anchor_shop_id,
                },
                "filled_specs": filled_specs,
            }
            return pids, context

    logger.info("_resolve_case_c: all %d anchor shops exhausted", len(ranked_anchors))
    return None, {}


# =============================================================================
# THINKING/NARRATION
# =============================================================================
def _generate_think_text(query: str, context: dict, fallback: str) -> str:
    """Call the LLM to produce a natural-language reasoning paragraph.

    Returns the generated text on success, or `fallback` if the call fails.
    """
    if not _consume_narrator_llm_budget():
        return fallback

    try:
        user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
        model = getenv("SANDBOX_MODEL", FALLBACK_MODEL)
        result = _inference_post(
            "/inference/chat/completions",
            {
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
            text = result["choices"][0].get("message", {}).get("content", "").strip()
            if text:
                return text
    except Exception:
        logger.warning("_generate_think_text: LLM call failed, using fallback", exc_info=True)
    return fallback


def _enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    """Add sku_options, attributes, and service_tags to product summaries from the detail cache.

    Only includes fields that have non-empty values so the narrator context stays lean.
    Falls back to the bare summary for any product whose detail data has unexpected structure.
    """
    try:
        pids = [str(p.get("product_id", "")) for p in product_summaries]
        _fetch_product_details(pids)
    except Exception:
        logger.warning("_enrich_products_for_reason: detail fetch failed", exc_info=True)

    enriched = []
    for p in product_summaries:
        try:
            pid = str(p.get("product_id", ""))
            detail = _detail_cache.get(pid, {}) if isinstance(_detail_cache, dict) else {}
            entry: dict = {
                "product_id": pid,
                "title": p.get("title") or (detail.get("title", "") if isinstance(detail, dict) else ""),
                "price": p.get("price") if p.get("price") is not None else (detail.get("price") if isinstance(detail, dict) else None),
            }
            if isinstance(detail, dict):
                sku_options_raw = detail.get("sku_options") or []
                normalized_skus: list[dict] = []
                if isinstance(sku_options_raw, list):
                    for s in sku_options_raw:
                        if not isinstance(s, dict):
                            continue
                        vals = s.get("values", [])
                        if not isinstance(vals, list):
                            vals = list(vals.values()) if isinstance(vals, dict) else []
                        normalized_skus.append({"name": s.get("name"), "values": vals[:5]})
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
                    entry["attributes"] = {k: v for k, v in list(attrs.items())[:8]}

                services = detail.get("service_tags") or detail.get("services") or []
                if isinstance(services, list) and services:
                    entry["service_tags"] = services[:6]
        except Exception:
            logger.warning("_enrich_products_for_reason: failed for product_id=%s", p.get("product_id"), exc_info=True)
            entry = {
                "product_id": str(p.get("product_id", "")),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
        enriched.append(entry)
    return enriched


# =============================================================================
# SESSION MANAGEMENT
# =============================================================================
def _append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))


def _finish_session(product_ids: list, status: str, query: str, steps: list, think: str = "", llm_reason: str = "") -> None:
    """Always recommend before terminating the session."""
    rec = safe_tool_call(
        "recommend_product",
        {"product_ids": _format_product_ids(product_ids)},
    )
    term = safe_tool_call("terminate", {"status": status})
    formatted_ids = _format_product_ids(product_ids)
    if not think:
        think = (
            f"I am recommending product(s) {formatted_ids} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
    _append_step(think, [rec, term], "Done.", query, steps)


# =============================================================================
# TASK RUNNERS
# =============================================================================
def _run_single_product_search(params: dict, query: str, steps: list) -> None:
    """Execute a single-product search and recommend the best result.

    Phase 1 — page-1 search → LLM judge.
    Phase 2 — if judge score <= _SINGLE_PRODUCT_LOW_SCORE or no results:
        • page 2 of the same query
        • service-relaxed page 1 (if a service filter was applied)
        • short-keyword page 1 (first 2 words, if keywords are long)
      Then re-judge on the enlarged pool.
    """
    prods = params.get("products", [{}])
    p = prods[0] if prods else {}
    search_params = _spec_to_find_product_params(p)

    seen: set[str] = set()
    unique: list[dict] = []
    tool_results: list = []

    def _absorb(result: dict) -> None:
        for prod in result.get("result") or []:
            pid = str(prod.get("product_id", ""))
            if pid and pid not in seen:
                seen.add(pid)
                unique.append(prod)

    r1 = safe_tool_call("find_product", {**search_params, "page": 1})
    tool_results.append(r1)
    _absorb(r1)

    top_candidates = [
        {"title": r.get("title", ""), "price": r.get("price"), "product_id": str(r.get("product_id", ""))}
        for r in unique[:5]
    ]
    think_search = _generate_think_text(
        query,
        {
            "search_query": search_params.get("q", ""),
            "price_filter": search_params.get("price"),
            "service_filter": search_params.get("service"),
            "total_results": len(unique),
            "top_candidates": top_candidates,
        },
        fallback=(
            f"Searched for '{search_params.get('q', '')}' "
            f"(price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). "
            f"Found {len(unique)} results. Top candidates: {top_candidates}."
        ),
    )
    _append_step(think_search, tool_results, "", query, steps)

    best = (
        _select_best_product_for_product_case(unique, query, top_count=15, parsed_spec=p)
        if unique else None
    )

    _judge = float(best.get("_llm_relevance_score", 10.0)) if best else 0.0
    fast_accept = bool(best) and _judge >= _SINGLE_PRODUCT_FAST_ACCEPT_SCORE and _product_meets_basic_constraints(best, p)

    if not fast_accept and (not best or _judge <= _SINGLE_PRODUCT_LOW_SCORE):
        fallback_tool_results: list = []

        r2 = safe_tool_call("find_product", {**search_params, "page": 2})
        fallback_tool_results.append(r2)
        _absorb(r2)

        if search_params.get("service"):
            relaxed = {k: v for k, v in search_params.items() if k != "service"}
            rr = safe_tool_call("find_product", {**relaxed, "page": 1})
            fallback_tool_results.append(rr)
            _absorb(rr)

        q_raw = (search_params.get("q") or "").replace(" only", "").strip()
        words = q_raw.split()
        if len(words) > 2:
            rs = safe_tool_call("find_product", {"q": " ".join(words[:2]), "page": 1})
            fallback_tool_results.append(rs)
            _absorb(rs)

        think_broaden = _generate_think_text(
            query,
            {
                "search_query": search_params.get("q", ""),
                "note": (
                    f"Initial judge score was low "
                    f"({best.get('_llm_relevance_score', 0):.1f} <= {_SINGLE_PRODUCT_LOW_SCORE}). "
                    "Broadening search: page 2, service relaxation, and short keyword."
                ),
                "total_results_after_broadening": len(unique),
            },
            fallback=(
                f"Low judge confidence; broadened search to {len(unique)} total candidates."
            ),
        )
        _append_step(think_broaden, fallback_tool_results, "", query, steps)

        best = (
            _select_best_product_for_product_case(unique, query, top_count=15, parsed_spec=p)
            if unique else None
        )

    if best:
        pid = str(best.get("product_id", ""))
        detail = _detail_cache.get(pid, {})
        fallback_pick = (
            f"Selected product_id={pid} "
            f"title='{best.get('title', '')[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get("_llm_reason") else "Chosen by heuristic score.")
        )
        think_pick = _generate_think_text(
            query,
            {
                "selected": {
                    "product_id": pid,
                    "title": best.get("title", ""),
                    "price": best.get("price"),
                    "service": best.get("service"),
                    "attributes": detail.get("attributes", {}),
                    "sku_options_sample": list(detail.get("sku_options", {}).values())[:3],
                },
                "constraints": {
                    "price_range": p.get("price_range"),
                    "service": p.get("service"),
                    "keywords": p.get("keywords"),
                },
                "llm_reason": best.get("_llm_reason", ""),
            },
            fallback=fallback_pick,
        )
        _finish_session([pid], "success", query, steps, think=think_pick, llm_reason=best.get("_llm_reason", ""))
    else:
        _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps,
                        think="No suitable product found matching the query constraints.")


def _run_same_shop_search(params: dict, query: str, steps: list) -> None:
    """Search for multiple products from the same shop.

    Logic:
    1. Collect up to ~40 candidates per spec (page 1 + page 2).
    2. LLM-score every collected product per spec; discard those scoring below
       SHOP_SCORE_THRESHOLD (6.0).
    3. Group surviving products by shop_id.
    4. Case A — exactly one full-coverage shop: pick the best-scored product
       per spec (first in score-sorted list, deduplicated).
    5. Case B — multiple full-coverage shops: rank by summed LLM relevance
       scores via _pick_best_shop_by_llm_scores.
    6. Case C — no full-coverage shop: _resolve_case_c (anchor strategy).
    """
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        _finish_session(
            [FALLBACK_PRODUCT_ID], "failure", query, steps,
            think="No product specs found in shop query.",
        )
        return

    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    think_analyze = _generate_think_text(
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

    all_results: list[list[ProductDict]] = []
    search_tool_calls: list = []
    for spec in specs:
        sp = _spec_to_find_product_params(spec)
        found: list[ProductDict] = []
        seen: set[str] = set()
        for page in range(1, 3):
            r = safe_tool_call("find_product", {**sp, "page": page})
            search_tool_calls.append(r)
            for p in r.get("result") or []:
                pid = str(p.get("product_id", ""))
                if pid and pid not in seen:
                    found.append(p)
                    seen.add(pid)
        if len(found) < 5 and sp.get("service"):
            relaxed_sp = {k: v for k, v in sp.items() if k != "service"}
            for page in range(1, 3):
                rr = safe_tool_call("find_product", {**relaxed_sp, "page": page})
                search_tool_calls.append(rr)
                for p in rr.get("result") or []:
                    pid = str(p.get("product_id", ""))
                    if pid and pid not in seen:
                        found.append(p)
                        seen.add(pid)
        all_results.append(found)

    _append_step(think_analyze, search_tool_calls, "", query, steps)

    spec_scored_full: list[list[tuple[ProductDict, float]]] = []
    spec_scored: list[list[tuple[ProductDict, float]]] = []
    dynamic_cap_total = (
        _SHOP_SCORER_MAX_CANDIDATES_MULTI if n_specs >= 3 else SHOP_SCORER_MAX_CANDIDATES
    )
    dynamic_cap_per_shop = (
        _SHOP_SCORER_MAX_PER_SHOP_MULTI if n_specs >= 3 else SHOP_SCORER_MAX_PER_SHOP
    )
    for spec_idx, (spec, products) in enumerate(zip(specs, all_results)):
        spec_query = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = _fetch_product_details(pids)
        scored = _llm_score_products(
            spec_query, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            max_candidates=dynamic_cap_total,
            max_per_shop=dynamic_cap_per_shop,
        )
        spec_scored_full.append(scored)
        filtered = [(p, s) for p, s in scored if s >= SHOP_SCORE_THRESHOLD]
        spec_scored.append(filtered)
        logger.info(
            "_run_same_shop_search: spec[%d] %d products → %d passed score >= %.1f",
            spec_idx, len(scored), len(filtered), SHOP_SCORE_THRESHOLD,
        )

    if any(len(s) == 0 for s in spec_scored):
        logger.info(
            "_run_same_shop_search: some specs empty after threshold filtering — "
            "falling back to full unfiltered scored lists for Case C."
        )
        spec_scored = spec_scored_full

    filtered_results: list[list[ProductDict]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = _group_products_by_shop(filtered_results)

    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

    scoring_summary = [
        {
            "spec_idx": i,
            "keywords": specs[i].get("keywords", ""),
            "total_collected": len(all_results[i]),
            "passed_threshold": len(spec_scored[i]),
            "top_candidates": [
                {"title": p.get("title", ""), "price": p.get("price"), "score": s}
                for p, s in spec_scored[i][:3]
            ],
        }
        for i in range(n_specs)
    ]
    fallback_scoring = (
        f"LLM-scored products for {n_specs} specs (threshold={SHOP_SCORE_THRESHOLD}). "
        + " | ".join(
            f"spec[{i}]: {len(spec_scored[i])}/{len(all_results[i])} passed"
            for i in range(n_specs)
        )
        + f". Full-coverage shops found: {len(full_shops)}."
    )
    think_scoring = _generate_think_text(
        query,
        {
            "scoring_summary": scoring_summary,
            "score_threshold": SHOP_SCORE_THRESHOLD,
            "full_coverage_shops_found": len(full_shops),
        },
        fallback=fallback_scoring,
    )
    _append_step(think_scoring, [], "", query, steps)

    if len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        pids: list[str] = []
        for spec_idx in range(n_specs):
            for p in shop_coverage[shop_id].get(spec_idx, []):
                pid = str(p.get("product_id", ""))
                if pid and pid not in used_ids:
                    pids.append(pid)
                    used_ids.add(pid)
                    break
        if len(pids) == n_specs:
            enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids])
            think_found = _generate_think_text(
                query,
                {
                    "shop_id": shop_id,
                    "note": "Only one shop found covering all product specs.",
                    "selected_products": enriched,
                },
                fallback=(
                    f"Only one shop ({shop_id}) covers all {n_specs} specs. "
                    f"Recommending product IDs: {pids}."
                ),
            )
            _finish_session(pids, "success", query, steps, think=think_found)
            return

    if len(full_shops) > 1:
        def _shop_prerank(shop_id: str) -> float:
            cov = shop_coverage[shop_id]
            total = 0.0
            for spec_idx, spec in enumerate(specs):
                pool = cov.get(spec_idx, [])
                if not pool:
                    continue
                sq = spec.get("query") or spec.get("keywords") or query
                total += max((_score_product_relevance(p, str(sq)) for p in pool), default=0.0)
            return total

        ranked_full_shops = sorted(full_shops, key=_shop_prerank, reverse=True)[:MAX_FULL_SHOPS_FOR_LLM]
        shop_id, chosen = _pick_best_shop_from_scored(
            ranked_full_shops, shop_coverage, spec_scored, specs, query
        )
        pids = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
        if shop_id and len(pids) == n_specs:
            enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids])
            llm_reasoning = [
                {
                    "spec_index": i,
                    "product_id": chosen[i]["product_id"],
                    "reason": chosen[i]["reason"],
                    "relevance_score": chosen[i]["score"],
                }
                for i in range(n_specs) if i in chosen
            ]
            think_found = _generate_think_text(
                query,
                {
                    "shop_id": shop_id,
                    "note": (
                        f"Multiple full-coverage shops ({len(full_shops)}); "
                        "score-aggregated ranking selected the best shop."
                    ),
                    "selected_products": enriched,
                    "llm_reasoning": llm_reasoning,
                },
                fallback=(
                    f"Selected shop {shop_id} via LLM relevance scoring "
                    f"from {len(full_shops)} full-coverage candidates. "
                    f"Product IDs: {pids}."
                ),
            )
            _finish_session(pids, "success", query, steps, think=think_found)
            return

    logger.info(
        "_run_same_shop_search: Case C — no full-coverage shop "
        "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
        n_specs, len(shop_coverage),
    )
    pids_resolved, case_c_ctx = _resolve_case_c(specs, spec_scored, shop_coverage, query, n_specs)

    if pids_resolved and len(pids_resolved) == n_specs:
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
        think_case_c = _generate_think_text(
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
            [{"product_id": pid} for pid in pids_resolved]
        )
        think_found = _generate_think_text(
            query,
            {
                "shop_id": case_c_ctx.get("anchor", {}).get("shop_id")
                           or case_c_ctx.get("winner_shop_id", "resolved"),
                "selected_products": enriched,
                "llm_reasoning": case_c_ctx.get("filled_specs", []),
            },
            fallback=(
                f"Anchor strategy resolved. "
                f"Product IDs: {pids_resolved}."
            ),
        )
        _finish_session(pids_resolved, "success", query, steps, think=think_found)
        return

    _finish_session(
        [FALLBACK_PRODUCT_ID],
        "failure",
        query,
        steps,
        think=f"Could not find a single shop carrying all {n_specs} required products.",
    )


def _price_null_case_voucher(products: list, voucher: dict, query: str, steps: list) -> None:
    """Voucher flow for when no price_range/service is set on any product spec."""
    discount_type = voucher.get("discount_type", "percentage")
    discount_value = float(voucher.get("discount_value", 0))
    cap = float(voucher.get("cap", 0))
    threshold = float(voucher.get("threshold", 0))
    budget = float(voucher.get("budget", 0))

    if discount_value <= 0:
        logger.warning("_price_null_case_voucher: discount_value is 0, skipping null-price flow")
        return

    if discount_type == "fixed":
        allowed_total = budget + discount_value
    else:
        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        if cap > 0 and budget * (discount_value / 100.0) > cap:
            allowed_total = budget + cap
        else:
            allowed_total = budget / (1 - rate) if rate < 1 else budget

    max_price_items: list[dict | None] = []
    scan_tool_calls: list = []
    for spec in products:
        sp = _spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total}"
        sp["sort"] = "pricedesc"
        result = safe_tool_call("find_product", sp)
        scan_tool_calls.append(result)
        found = result["result"] or []
        max_price_items.append(found[0] if found else None)

    if any(item is None for item in max_price_items):
        logger.info("_price_null_case_voucher: no result for at least one spec, aborting")
        return

    sorted_indices = sorted(
        range(len(max_price_items)),
        key=lambda i: float(max_price_items[i].get("price", 0)),
    )
    prices = [float(max_price_items[i].get("price", 0)) for i in sorted_indices]
    above_index = sorted_indices[-1] if threshold > 0 and prices[-1] >= threshold else None

    logger.info(
        "_price_null_case_voucher: sorted_indices=%s above_index=%s allowed_total=%.2f",
        sorted_indices, above_index, allowed_total,
    )

    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    spent: float = 0.0
    budget_tool_calls: list = []

    if above_index is not None:
        processing_order = [above_index] + [i for i in sorted_indices if i != above_index]
    else:
        processing_order = sorted_indices

    for i in processing_order:
        spec = products[i]
        remaining = allowed_total - spent

        sp = _spec_to_find_product_params(spec, include_price=False)

        if i == above_index:
            sp["price"] = f"{budget:.0f}-{remaining:.0f}"
        else:
            sp["price"] = f"1-{remaining:.0f}"

        result = safe_tool_call("find_product", sp)
        budget_tool_calls.append(result)
        found = result["result"] or []

        if not found:
            logger.info("_price_null_case_voucher: no result within budget for spec %d", i)
            return
        pids_found = [str(p.get("product_id", "")) for p in found if p.get("product_id")]
        details = _fetch_product_details(pids_found)
        picked = _llm_choose_product(
            spec.get("query") or query,
            found,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=FALLBACK_MODEL,
        )

        if picked is None:
            logger.info(
                "_price_null_case_voucher: LLM gave no choice for spec %d, using first result", i
            )
            picked = found[0]

        picked_score = float(picked.get("_llm_relevance_score", 0)) if picked else 0.0
        pool = _deduplicate_products(list(found))
        trig = _VOUCHER_REFINE_TRIGGER_SCORE
        price_band = (
            f"{budget:.0f}-{remaining:.0f}" if i == above_index else f"1-{remaining:.0f}"
        )

        if picked_score < trig:
            kw = spec.get("keywords", "") or ""
            words = kw.split()
            if len(words) >= 3:
                short_spec = dict(spec)
                short_spec["keywords"] = " ".join(words[:2])
                short_spec["only_product_type"] = False
                short_sp = _spec_to_find_product_params(short_spec, include_price=False)
                short_sp["price"] = price_band
                sr = safe_tool_call("find_product", short_sp)
                budget_tool_calls.append(sr)
                pool = _deduplicate_products(pool + (sr.get("result") or []))
                picked, picked_score = _voucher_merge_pool_and_rejudge(
                    spec, query, pool, picked, picked_score,
                )
                logger.info(
                    "_price_null_case_voucher: refine short-kw spec %d → score %.1f pool=%d",
                    i, picked_score, len(pool),
                )

        if picked_score < trig:
            alt_kw = _voucher_spec_query_fallback_keywords(spec)
            if alt_kw:
                alt_spec = dict(spec)
                alt_spec["keywords"] = alt_kw
                alt_spec["only_product_type"] = False
                alt_sp = _spec_to_find_product_params(alt_spec, include_price=False)
                alt_sp["price"] = price_band
                ar = safe_tool_call("find_product", alt_sp)
                budget_tool_calls.append(ar)
                pool = _deduplicate_products(pool + (ar.get("result") or []))
                old_s = picked_score
                picked, picked_score = _voucher_merge_pool_and_rejudge(
                    spec, query, pool, picked, picked_score,
                )
                logger.info(
                    "_price_null_case_voucher: refine query-slug spec %d score %.1f→%.1f pool=%d",
                    i, old_s, picked_score, len(pool),
                )

        if picked_score < trig:
            p2_sp = dict(sp)
            p2_sp["price"] = price_band
            p2_sp["page"] = 2
            p2r = safe_tool_call("find_product", p2_sp)
            budget_tool_calls.append(p2r)
            pool = _deduplicate_products(pool + (p2r.get("result") or []))
            old_s = picked_score
            picked, picked_score = _voucher_merge_pool_and_rejudge(
                spec, query, pool, picked, picked_score,
            )
            logger.info(
                "_price_null_case_voucher: refine page2 spec %d score %.1f→%.1f pool=%d",
                i, old_s, picked_score, len(pool),
            )

        if picked_score < trig and spec.get("only_product_type"):
            rel = dict(spec)
            rel["only_product_type"] = False
            rel_sp = _spec_to_find_product_params(rel, include_price=False)
            rel_sp["price"] = price_band
            rr = safe_tool_call("find_product", rel_sp)
            budget_tool_calls.append(rr)
            pool = _deduplicate_products(pool + (rr.get("result") or []))
            old_s = picked_score
            picked, picked_score = _voucher_merge_pool_and_rejudge(
                spec,
                query,
                pool,
                picked,
                picked_score,
            )
            logger.info(
                "_price_null_case_voucher: refine relax-type spec %d score %.1f→%.1f pool=%d",
                i, old_s, picked_score, len(pool),
            )

        pid_map[i] = str(picked["product_id"])
        reason_map[i] = picked.get("_llm_reason", "")
        spent += float(picked.get("price", 0))
        logger.info(
            "_price_null_case_voucher: spec %d picked product_id=%s price=%.2f spent=%.2f",
            i, picked["product_id"], picked.get("price", 0), spent,
        )

    pids = [pid_map[i] for i in range(len(products)) if i in pid_map]

    if len(pids) == len(products):
        base_info = [
            {"product_id": pid_map.get(i, ""), "title": "", "price": None}
            for i in range(len(products))
        ]
        selected_info = _enrich_products_for_reason(base_info)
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
                "results_found": len(scan_tool_calls[idx]["result"] or []) if idx < len(scan_tool_calls) else 0,
                "top_product": {
                    "product_id": str(max_price_items[i].get("product_id", "")),
                    "title": max_price_items[i].get("title", ""),
                    "price": max_price_items[i].get("price"),
                } if max_price_items[i] else None,
            }
            for idx, i in enumerate(range(len(products)))
        ]
        discount_desc = (
            f"fixed {discount_value}" if discount_type == "fixed"
            else f"{discount_value}%" + (f" capped at {cap}" if cap > 0 else "")
        )
        fallback_search = (
            f"Voucher null-price scan: {len(products)} product(s). "
            f"Budget={budget}, discount={discount_desc}, threshold={threshold}, "
            f"allowed_total={allowed_total:.2f}. "
            f"Scanning price range 1-{allowed_total:.0f} per spec."
        )
        think_search = _generate_think_text(
            query,
            {
                "budget_constraint": voucher_constraint,
                "max_allowed_total": allowed_total,
                "candidates_per_product": top_cands,
            },
            fallback=fallback_search,
        )
        _append_step(think_search, scan_tool_calls + budget_tool_calls, "", query, steps)

        fallback_null = (
            f"Selected {len(pids)} products within allowed total of {allowed_total:.2f} "
            f"(budget={budget}, discount={discount_desc}, threshold={threshold}). "
            f"Product IDs: {pids}, total spent: {spent:.2f}."
        )
        think_null = _generate_think_text(
            query,
            {
                "selected_products": selected_info,
                "total_spent": spent,
                "allowed_total": allowed_total,
                "budget_constraint": voucher_constraint,
            },
            fallback=fallback_null,
        )
        _finish_session(pids, "success", query, steps, think=think_null)
    else:
        logger.info("_price_null_case_voucher: could not fill all specs, falling back")


def _run_voucher_search(params: dict, query: str, steps: list) -> None:
    """Execute a voucher/budget search, delegating to same-shop flow when appropriate."""
    is_shop = params.get("is_shop_voucher", False) or "same shop" in query.lower()
    products = params.get("products", [])

    if is_shop and len(products) > 1:
        _run_same_shop_search(params, query, steps)
        return

    voucher = _normalize_voucher_fields(params.get("voucher"))

    all_price_and_service_null = bool(products) and all(
        not p.get("price_range") and not p.get("service") for p in products
    )
    if all_price_and_service_null and len(steps) <= 1:
        _price_null_case_voucher(products, voucher, query, steps)
        if len(steps) > 1:
            return

    prod_count = len(products)
    max_allowed = voucher_max_total_price(voucher)
    kw_list = [p.get("keywords", "") for p in products]
    cand_products = []
    tool_calls_voucher = []
    for _idx, p in enumerate(products):
        sp = _spec_to_find_product_params(p, include_price=False)
        result = safe_tool_call("find_product", sp)
        tool_calls_voucher.append(result)
        found = result["result"] or []
        if not found:
            break
        cand_products.append(found)

    if tool_calls_voucher:
        top_cands = [
            {
                "keywords": kw_list[i] if i < len(kw_list) else "",
                "results_found": len(cand_products[i]) if i < len(cand_products) else 0,
                "top_product": {
                    "product_id": str(cand_products[i][0].get("product_id", "")),
                    "title": cand_products[i][0].get("title", ""),
                    "price": cand_products[i][0].get("price"),
                } if i < len(cand_products) and cand_products[i] else None,
            }
            for i in range(prod_count)
        ]
        fallback_cands = (
            f"Voucher task: {prod_count} product(s). "
            f"Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, "
            f"discount={voucher.get('discount_type')} {voucher.get('discount_value')}, "
            f"max allowed total: {max_allowed}. "
            f"Checking if top results fit within budget."
        )
        think_cands = _generate_think_text(
            query,
            {
                "budget_constraint": voucher,
                "max_allowed_total": max_allowed,
                "candidates_per_product": top_cands,
            },
            fallback=fallback_cands,
        )
        _append_step(think_cands, tool_calls_voucher, "", query, steps)

    if len(cand_products) == prod_count:
        judged: list[dict] = []
        for i, cands in enumerate(cand_products):
            spec = products[i]
            if _voucher_spec_needs_llm_judge(spec, cands):
                kw = spec.get("keywords") or spec.get("query") or query
                pids_c = [str(c.get("product_id", "")) for c in cands if c.get("product_id")]
                details_c = _fetch_product_details(pids_c[:15])
                chosen = _llm_choose_product(
                    kw, cands[:15], details_c,
                    only_product_type=bool(spec.get("only_product_type", False)),
                    model=FALLBACK_MODEL,
                )
                judged.append(chosen if chosen else cands[0])
            else:
                judged.append(cands[0])

        top_prices = [str(j.get("price", 0)) for j in judged]
        if _check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(j.get("product_id", "")) for j in judged]
            selected_info = _enrich_products_for_reason([
                {"product_id": str(j.get("product_id", "")), "title": j.get("title", ""), "price": j.get("price")}
                for j in judged
            ])
            fallback_ok = (
                f"LLM-judged candidates fit the budget. "
                f"Total before voucher: {sum(float(x) for x in top_prices):.2f}, "
                f"budget={voucher.get('budget')}. Recommending product IDs: {pids}."
            )
            think_ok = _generate_think_text(
                query,
                {
                    "selected_products": selected_info,
                    "total_before_discount": sum(float(x) for x in top_prices),
                    "budget_constraint": voucher,
                },
                fallback=fallback_ok,
            )
            _finish_session(pids, "success", query, steps, think=think_ok)
            return

        merged_pools: list[list[ProductDict]] = []
        for original_pool, judged_pick in zip(cand_products, judged):
            judged_pid = str(judged_pick.get("product_id", "")).strip()
            rest = [
                c for c in original_pool
                if str(c.get("product_id", "")).strip() != judged_pid
            ]
            merged_pools.append([judged_pick] + rest if judged_pid else list(original_pool))
        cand_products = merged_pools

    for i in range(prod_count):
        new_cand_products = cand_products.copy()
        kw = products[i].get("keywords", "product")
        score_q = kw if prod_count > 1 else query
        best = _select_best_product_for_voucher_case(
            cand_products[i], score_q, prefer_cheaper=True, sel_count=1
        )
        if not best:
            continue
        new_cand_products[i] = [best]
        top_prices = [str(p[0]["price"]) for p in new_cand_products]
        if _check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(p[0]["product_id"]) for p in new_cand_products]
            selected_info = _enrich_products_for_reason([
                {"product_id": str(p[0]["product_id"]), "title": p[0].get("title", ""), "price": p[0].get("price")}
                for p in new_cand_products
            ])
            fallback_best = (
                f"Re-ranked spec[{i}] by relevance (prefer cheaper). "
                f"Selected product_id={best.get('product_id')} price={best.get('price')}. "
                + (f"LLM reason: {best.get('_llm_reason', '')}. " if best.get("_llm_reason") else "Heuristic score. ")
                + f"Total {sum(float(x) for x in top_prices):.2f} fits within budget={voucher.get('budget')}."
            )
            think_best = _generate_think_text(
                query,
                {
                    "selected_products": selected_info,
                    "total_before_discount": sum(float(x) for x in top_prices),
                    "budget_constraint": voucher,
                    "llm_reason": best.get("_llm_reason", ""),
                },
                fallback=fallback_best,
            )
            _finish_session(pids, "success", query, steps, think=think_best)
            return

    max_price = voucher_max_total_price(voucher)
    for i in range(prod_count - 1, 0, -1):
        sum_price = 0
        for idx, prods in enumerate(cand_products):
            if idx != i:
                sum_price += prods[0]["price"]

        if sum_price >= max_price:
            continue

        sp = _spec_to_find_product_params(products[i], include_price=False)
        sp["price"] = "0-" + str(max_price - sum_price)
        result = safe_tool_call("find_product", sp)
        found = result["result"] or []
        if not found:
            continue
        if _check_feasible_voucher(",".join([str(sum_price), str(found[0]["price"])]), voucher):
            cand_products[i] = found
            break

    pids = [str(p[0]["product_id"]) for p in cand_products]
    if pids:
        final_prices = [cand_products[i][0].get("price") for i in range(len(cand_products))]
        selected_info = _enrich_products_for_reason([
            {"product_id": str(cand_products[i][0]["product_id"]), "title": cand_products[i][0].get("title", ""), "price": cand_products[i][0].get("price")}
            for i in range(len(cand_products))
        ])
        fallback_final = (
            f"Adjusted product selections to meet voucher budget. "
            f"Final prices: {final_prices}, total={sum(float(x or 0) for x in final_prices):.2f}, "
            f"budget={voucher.get('budget')}. Recommending product IDs: {pids}."
        )
        think_final = _generate_think_text(
            query,
            {
                "selected_products": selected_info,
                "total_before_discount": sum(float(x or 0) for x in final_prices),
                "budget_constraint": voucher,
            },
            fallback=fallback_final,
        )
        _finish_session(pids, "success", query, steps, think=think_final)
    else:
        _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps,
                        think=f"Could not find products fitting the voucher budget={voucher.get('budget')}.")


# =============================================================================
# ENTRY POINT
# =============================================================================
def agent_main(problem_data: dict) -> list[dict]:
    _detail_cache.clear()
    steps: list = []
    query: str = problem_data.get("query", "")

    try:
        task_type = _infer_task_type(query)
        _reset_llm_budgets_for_task(task_type)

        params = _extract_query_params_llm(query, task_type)
        logger.info(f"agent_main -> params: {params}")

        products_info = params.get("products", [])
        keywords_list = [p.get("keywords") or p.get("q", "") for p in products_info]
        price_list = [p.get("price_range") for p in products_info]
        service_list = [p.get("service") for p in products_info]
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
            p0 = products_info[0]
            if bool(p0.get("only_product_type")):
                ctx_init["only_product_type"] = True
                ctx_init["only_product_type_reason"] = (
                    "The query refers to the product type alone with no additional qualifiers "
                    "(no brand, color, material, or numeric spec). "
                    "Appending 'only' to the search query narrows results to this exact product "
                    "type and avoids unrelated products that merely contain this term."
                )
        if params.get("voucher"):
            v = params["voucher"]
            ctx_init["budget_constraint"] = {
                "discount_type": v.get("discount_type"),
                "discount_value": v.get("discount_value"),
                "threshold": v.get("threshold"),
                "cap": v.get("cap"),
                "budget": v.get("budget"),
            }
        think_init = _generate_think_text(query, ctx_init, fallback=fallback_init)
        _append_step(think_init, [], "", query, steps)

        if task_type == "shop":
            _run_same_shop_search(params, query, steps)
        elif task_type == "voucher":
            _run_voucher_search(params, query, steps)
        else:
            _run_single_product_search(params, query, steps)

    except Exception:
        logger.error("agent_main: unhandled exception", exc_info=True)
        try:
            _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps)
        except Exception:
            steps.append(create_dialogue_step("Done.", [], "Done.", query, len(steps) + 1))

    if not steps:
        steps.append(create_dialogue_step("Done.", [], "Done.", query, 1))

    logger.info("agent_main: completed with %d steps", len(steps))
    return steps
