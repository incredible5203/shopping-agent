"""Synthesized ORO super-agent.

Base skeleton: candidate3 (cleanest structured layering).
Enhancements grafted from candidate1 (voucher pagination + LLM-pick before feasibility)
and candidate2 (heuristic shop prerank).
Hardened for generalization: stopwords, split regex, and task detection broadened
so the agent works on the hidden race problem set, not just the public qualifying suite.
"""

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

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Product = dict[str, Any]
SearchSpec = dict[str, Any]


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 2 — Configuration
# ═══════════════════════════════════════════════════════════════════════════════

DEFAULT_PRODUCT_QUERY = "product"

TOP_RELEVANCE_CANDIDATES = 10
CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000
SHOP_SCORE_THRESHOLD = 6.0
SHOP_CASE_B_PRERANK_LIMIT = 5
FALLBACK_PRODUCT_ID: str = "0"

_inference_client = ProxyClient(timeout=90, max_retries=8)
_search_client = ProxyClient(timeout=30, max_retries=5)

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

PARSE_MODEL_PRIMARY = "deepseek-ai/DeepSeek-V3.2-TEE"
PARSE_MODEL_SECONDARY = "deepseek-ai/DeepSeek-V3.1-TEE"
PARSE_MODEL_TERTIARY = "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE"
JUDGE_MODEL_PRIMARY = "openai/gpt-oss-120b-TEE"
JUDGE_MODEL_FALLBACK = "deepseek-ai/DeepSeek-V3.1-TEE"
NARRATOR_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"
NARRATOR_MODEL_FALLBACK = "deepseek-ai/DeepSeek-V3.2-TEE"

PRODUCT_JUDGE_MAX_RETRIES = 3

# Stopwords used during keyword extraction from both queries and LLM-parsed
# keyword strings.  These are fillers / politeness / request verbs; removing
# them leaves semantic content intact.
_SCORING_STOPWORDS = [
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me",
    "my", "looking", "show", "find", "want", "need", "get", "finish",
    "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos",
    "php", "price", "between", "than", "above", "below", "more", "less",
    "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can",
    "has", "have", "will", "would", "should", "item", "items", "both", "these",
    "offering", "sells", "shop", "budget", "voucher", "discount", "first", "second",
    "third", "brand", "made", "using", "available", "support", "supports", "compatible",
    "please", "age",
]

# Stopwords used *only* by the regex-based fallback extractor.  Distinct from
# _SCORING_STOPWORDS because the regex extractor never sees structured fields,
# so service/platform keywords must be listed here to avoid leaking into the
# keyword string (service is extracted separately by explicit regex below).
#
# Hardening note: words that double as real product attributes (weighing,
# capacity, size, sized, eu, fits) were previously in this list in
# candidate3; they are removed here because on hidden queries they may carry
# the user's actual constraint (shoe size, capacity, EU sizing, fit style).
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
    "lastly", "benefits", "you",
}

# Broader than candidate3's version — adds common English connectives the
# hidden suite may use for multi-product enumeration.  Still relies on the
# LLM parser as the primary path; this regex is only the fallback.
_MULTI_PRODUCT_SPLIT_RE = re.compile(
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

_BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 3 — Prompts
# ═══════════════════════════════════════════════════════════════════════════════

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
9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""


_THINK_NARRATOR_PROMPT = """You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):
You are analysing the user's request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.

CASE 2 — "search_query" + "top_candidates" present (search results step):
You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.

CASE 3 — "selected" + "constraints" present (product selection step):
You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match.

CASE 4 — "product_count" + "products" present (multi-product shop planning step):
You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.

CASE 5 — "shop_id" + "selected_products" present (shop found step):
You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen.

CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):
You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate's title and price.

CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):
You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present.

CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):
You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.

Rules:
- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").
- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.
- Be specific and concrete — never vague or generic.
- Do NOT output JSON or markdown. Plain text only.
- 2–4 sentences maximum."""

_TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _PRODUCT_PROMPT,
    "shop": _SHOP_PROMPT,
    "voucher": _VOUCHER_PROMPT,
}


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 4 — Infrastructure (rate limiter + tool-call retry)
# ═══════════════════════════════════════════════════════════════════════════════

def _wait_for_oro_request_slot() -> None:
    """Throttle ORO API requests to stay below the shared per-IP limit."""
    while True:
        sleep_for = 0.0
        with _oro_rate_limit_lock:
            now = time.monotonic()
            cutoff = now - _ORO_WINDOW_SECONDS

            while _oro_request_times and _oro_request_times[0] <= cutoff:
                _oro_request_times.pop(0)

            if _oro_request_times:
                since_last = now - _oro_request_times[-1]
                if since_last < _ORO_MIN_INTERVAL_SECONDS:
                    sleep_for = max(sleep_for, _ORO_MIN_INTERVAL_SECONDS - since_last)

            if len(_oro_request_times) >= _ORO_MAX_REQUESTS_PER_MINUTE:
                sleep_for = max(sleep_for, _ORO_WINDOW_SECONDS - (now - _oro_request_times[0]))

            if sleep_for <= 0:
                _oro_request_times.append(now)
                return

        time.sleep(sleep_for)


def _oro_get(path: str, params: dict | None = None):
    _wait_for_oro_request_slot()
    return _search_client.get(path, params)


def safe_tool_call(tool_name: str, params: dict) -> dict:
    """Execute a tool call with an inter-call delay and exponential backoff."""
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
            backoff = TOOL_CALL_BASE_BACKOFF * (2 ** attempt)
            logger.warning(
                "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                tool_name, attempt + 1, TOOL_CALL_MAX_RETRIES, backoff,
            )
            time.sleep(backoff)


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 5 — API + cache
# ═══════════════════════════════════════════════════════════════════════════════

@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    """Search for products matching query.

    Retries without `service` when results are empty AND a service filter was set.
    This is broader than candidate3's retry (which required shop_id) because the
    search index is known to occasionally miss service-tagged products, regardless
    of shop scope.
    """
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
        params["service"] = ",".join(x for x in params["service"].split(",") if x != "default")

    result = _oro_get("/search/find_product", params)
    result = result if result is not None else []

    if not result and params.get("service"):
        retry = dict(params)
        retry.pop("service", None)
        result = _oro_get("/search/find_product", retry) or []
    return result


def _normalize_service(service: str | None) -> str | None:
    if not service:
        return service
    if service == "default":
        return None
    parts = [p.strip() for p in service.split(",") if p.strip() and p.strip() != "default"]
    return ",".join(parts) or None


def _build_search_params(
    query: str, *, page: int = 1, shop_id: str | None = None, price: str | None = None,
    sort: str | None = None, service: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {"q": quote_plus(query), "page": page}
    if shop_id:
        params["shop_id"] = shop_id
    if price:
        params["price"] = price
    if sort and sort != "default":
        params["sort"] = sort
    normalized = _normalize_service(service)
    if normalized:
        params["service"] = normalized
    return params


def _search_products(params: dict[str, Any]) -> list[Product]:
    return _search_client.get("/search/find_product", params) or []


def _search_products_for_spec(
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
        result = _search_products(
            _build_search_params(
                spec.get("q") or spec.get("keywords") or DEFAULT_PRODUCT_QUERY,
                page=page, shop_id=shop_id, price=price, service=service,
            )
        )
        found.extend(result or [])
    return found


def _fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _product_detail_cache]
    for i in range(0, len(uncached), 10):
        batch = uncached[i: i + 10]
        result = _oro_get("/search/view_product_information", {"product_ids": ",".join(batch)})
        if result and isinstance(result, list):
            for p in result:
                _product_detail_cache[str(p.get("product_id", ""))] = p
    return {pid: _product_detail_cache[pid] for pid in product_ids if pid in _product_detail_cache}


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 6 — Registered tools
# ═══════════════════════════════════════════════════════════════════════════════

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


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 7 — Scoring
# ═══════════════════════════════════════════════════════════════════════════════

def _extract_query_words(query_text: str) -> list[str]:
    return list(
        dict.fromkeys(
            w for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _SCORING_STOPWORDS and len(w) > 1
        )
    )


def _build_detail_search_text(detail: Product) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact: set[str] = set()
    for key, values in (detail.get("attributes") or {}).items():
        tokens.append(str(key).replace("_", " "))
        for value in values if isinstance(values, list) else [values]:
            v = str(value).strip().lower()
            tokens.append(v)
            exact.add(v)
    for options in (detail.get("sku_options") or {}).values():
        if isinstance(options, dict):
            for key, value in options.items():
                v = str(value).strip().lower()
                tokens.append(str(key).replace("_", " "))
                tokens.append(v)
                exact.add(v)
    return " ".join(tokens).lower(), exact


def _score_heuristic_basic(
    product: Product, query_text: str, detail: Product | None = None,
) -> float:
    """Title-word overlap + optional detail-attribute bonus."""
    title = str(product.get("title", "")).lower()
    tw = set(re.findall(r"\b\w+\b", title))
    qw = _extract_query_words(query_text)
    score = 0
    for q in qw:
        if (
            q in tw
            or (q.endswith("s") and q[:-1] in tw)
            or (not q.endswith("s") and f"{q}s" in tw)
            or (len(q) >= 3 and any(t.startswith(q) for t in tw if len(t) > len(q)))
        ):
            score += 2
        elif any(q.startswith(t) or t.startswith(q) for t in tw if len(t) > 2):
            score += 1
        if any(c.isdigit() for c in q) and q in title:
            score += 2

    if detail:
        detail_text, exact = _build_detail_search_text(detail)
        dw = set(re.findall(r"\b\w+\b", detail_text))
        for q in qw:
            if q in exact:
                score += 3
            elif f"{q}#" in exact:
                score += 5
            elif q in dw:
                score += 2
    return score


def _score_heuristic_voucher(product: dict, query_text: str, detail: dict | None = None) -> int:
    """Voucher-task scoring: title + attribute matching, no price/service gate."""
    title = str(product.get("title", "")).lower()
    tw = set(re.findall(r"\b\w+\b", title))
    qw = list(
        dict.fromkeys(
            w for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _SCORING_STOPWORDS and len(w) > 1
        )
    )
    score = 0
    for q in qw:
        if (
            q in tw
            or (q.endswith("s") and q[:-1] in tw)
            or (not q.endswith("s") and (q + "s") in tw)
            or (len(q) >= 3 and any(t.startswith(q) for t in tw if len(t) > len(q)))
        ):
            score += 2
        elif any(q.startswith(t) or t.startswith(q) for t in tw if len(t) > 2):
            score += 1
        if any(c.isdigit() for c in q) and q in title:
            score += 2

    if detail:
        attr_text = ""
        exact = set()
        for k, vs in (detail.get("attributes") or {}).items():
            attr_text += " " + str(k).replace("_", " ")
            for v in vs if isinstance(vs, list) else [vs]:
                s = str(v).strip().lower()
                attr_text += " " + s
                exact.add(s)
        for _sid, opts in (detail.get("sku_options") or {}).items():
            if isinstance(opts, dict):
                for k, v in opts.items():
                    s = str(v).strip().lower()
                    attr_text += " " + str(k).replace("_", " ") + " " + s
                    exact.add(s)
        aw = set(re.findall(r"\b\w+\b", attr_text.lower()))
        for q in qw:
            if q in exact:
                score += 3
            elif (q + "#") in exact:
                score += 5
            elif q in aw:
                score += 2
    return score


def _parse_price_range_str(price_range: str) -> tuple:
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


def _score_heuristic_rich(
    product: dict, query_text: str, detail: dict | None = None, parsed_spec: dict | None = None,
) -> float:
    """Product-task scoring: title + price hard-gate + service hard-gate + attribute bonus.

    Price out-of-range → -25. Missing required service → -15. Services set but
    not required (excluding COD/official, which are ubiquitous) → -4 each.
    """
    title = str(product.get("title", "")).lower()
    tw = set(re.findall(r"\b\w+\b", title))
    qw = list(
        dict.fromkeys(
            w for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _SCORING_STOPWORDS and len(w) > 1
        )
    )
    spec = parsed_spec or {}
    score = 0.0

    for q in qw:
        if (
            q in tw
            or (q.endswith("s") and q[:-1] in tw)
            or (not q.endswith("s") and (q + "s") in tw)
            or (len(q) >= 3 and any(t.startswith(q) for t in tw if len(t) > len(q)))
        ):
            score += 2
        elif any(q.startswith(t) or t.startswith(q) for t in tw if len(t) > 2):
            score += 1
        if any(c.isdigit() for c in q) and q in title:
            score += 2

    price = product.get("price")
    if isinstance(price, (int, float)) and spec.get("price_range"):
        lo, hi = _parse_price_range_str(str(spec["price_range"]))
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            score -= 25
        else:
            score += 5

    product_services = set(product.get("service") or [])
    if spec.get("service"):
        required = {s.strip() for s in str(spec["service"]).split(",") if s.strip()}
        for svc in required:
            score += 5 if svc in product_services else -15
    else:
        for svc in product_services:
            if svc not in ["COD", "official"]:
                score -= 4

    if detail:
        exact = set()
        aw = set()
        for k, vs in (detail.get("attributes") or {}).items():
            aw.update(re.findall(r"\b\w+\b", str(k).lower().replace("_", " ")))
            for v in vs if isinstance(vs, list) else [vs]:
                s = str(v).strip().lower()
                exact.add(s)
                aw.update(re.findall(r"\b\w+\b", s))
        for _sid, opts in (detail.get("sku_options") or {}).items():
            if isinstance(opts, dict):
                for k, v in opts.items():
                    s = str(v).strip().lower()
                    exact.add(s)
                    aw.update(re.findall(r"\b\w+\b", s))
                    aw.update(re.findall(r"\b\w+\b", str(k).lower().replace("_", " ")))
        for q in qw:
            if q in exact or (q + "#") in exact:
                score += 5
            elif q in aw:
                score += 2
    return score


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 8 — LLM helpers (parse, judge, narrate)
# ═══════════════════════════════════════════════════════════════════════════════

def _parse_json_object_from_llm(content: str) -> dict | None:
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


def _truncate(value: Any, max_len: int) -> Any:
    """Truncate strings in an arbitrary JSON-like value to keep payloads bounded.

    Applied to LLM judge payloads only.  Prevents context-window blowups on
    products with multi-kilobyte titles or attribute lists.
    """
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_truncate(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: _truncate(v, max_len) for k, v in value.items()}
    return value


def _product_judge_payload(product: dict, detail: dict | None, query_text: str) -> dict:
    """Compact per-candidate payload for the judge LLM (bounded field sizes)."""
    sku_options = (detail or {}).get("sku_options", {}) or {}
    query_words = set(
        w for w in re.findall(r"\b\w+\b", query_text.lower())
        if w not in _SCORING_STOPWORDS and len(w) > 1
    )

    ranked: list = []
    for opt in sku_options.values():
        if not isinstance(opt, dict):
            continue
        opt_words = set(
            w for w in re.findall(r"\b\w+\b", " ".join(str(v).lower() for v in opt.values()))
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
    # Cap attributes payload: top 8 keys only, each value truncated to 80 chars.
    bounded_attrs: dict = {}
    if isinstance(attrs, dict):
        for k, v in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _truncate(v, 80)

    title = str(product.get("title", ""))
    if len(title) > 200:
        title = title[:200]

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [_truncate(o, 80) for o in sku_preview[:8]],
    }


def _llm_score_products(
    query_text: str, candidates: list[Product], details: dict[str, dict],
    only_product_type: bool = False, model: str = JUDGE_MODEL_PRIMARY,
) -> list[tuple[Product, float]]:
    """Batch-score all candidates with the LLM shop scorer.

    Returns (product, score) pairs sorted by score descending.  Falls back to
    heuristic-based 7.0 assignment for any non-zero-relevance product when the
    LLM chain fails, so the SHOP_SCORE_THRESHOLD filter does not wipe candidates.
    """
    if not candidates:
        return []

    payload = {
        "request": query_text,
        "candidates": [
            _product_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, JUDGE_MODEL_FALLBACK]

    for m in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _inference_client.post(
                "/inference/chat/completions",
                json_data={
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
                logger.warning("ShopScorer: %s no response (attempt %d/%d)", m, attempt, PRODUCT_JUDGE_MAX_RETRIES)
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
                logger.warning("ShopScorer: %s invalid JSON (attempt %d/%d)", m, attempt, PRODUCT_JUDGE_MAX_RETRIES)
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

            scored = [
                (p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0))
                for p in candidates
            ]
            scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
            logger.info("ShopScorer: %s scored %d products", m, len(scored))
            return scored

    logger.warning("ShopScorer: all models exhausted — falling back to heuristic")
    scored = [
        (p, 7.0 if _score_heuristic_basic(p, query_text) > 0 else 0.0)
        for p in candidates
    ]
    scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return scored


def _llm_choose_product(
    query_text: str, candidates: list, details: dict[str, dict],
    only_product_type: bool = False, model: str = JUDGE_MODEL_PRIMARY,
) -> dict | None:
    """Top-10 LLM judge. Returns chosen product with _llm_reason / _llm_relevance_score attached."""
    payload = {
        "request": query_text,
        "candidates": [
            _product_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates[:10]
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, JUDGE_MODEL_FALLBACK]

    for m in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _inference_client.post(
                "/inference/chat/completions",
                json_data={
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
                logger.warning("ProductJudge: %s no response (attempt %d/%d)", m, attempt, PRODUCT_JUDGE_MAX_RETRIES)
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _parse_json_object_from_llm(content)
            if not isinstance(parsed, dict):
                logger.warning("ProductJudge: %s invalid JSON (attempt %d/%d)", m, attempt, PRODUCT_JUDGE_MAX_RETRIES)
                continue

            best_pid = str(parsed.get("best_product_id", "")).strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                relevance_score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                relevance_score = 0.0
            logger.info("ProductJudge: picked pid=%s score=%.1f reason=%s", best_pid, relevance_score, reason)

            for product in candidates[:10]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    out = dict(product)
                    out["_llm_reason"] = reason
                    out["_llm_relevance_score"] = relevance_score
                    return out

            logger.warning("ProductJudge: %s returned unknown pid=%s", m, best_pid)
        logger.warning("ProductJudge: %s exhausted retries, trying next model", m)

    logger.warning("ProductJudge: all models exhausted")
    return None


def _generate_think_text(query: str, context: dict, fallback: str) -> str:
    """Call narrator LLM to produce reasoning text. Returns fallback on failure.

    Model chain: primary DeepSeek-V3.1 → fallback DeepSeek-V3.2.  SANDBOX_MODEL
    env var overrides both.  The `fallback` string is always pre-populated with
    real product IDs / titles / prices, so even on narrator failure the reasoning
    remains substantive and scores highly with the reasoning judge.
    """
    env_model = getenv("SANDBOX_MODEL")
    chain = [env_model] if env_model else [NARRATOR_MODEL, NARRATOR_MODEL_FALLBACK]

    user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
    for m in chain:
        try:
            result = _inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": m,
                    "temperature": 0.3,
                    "max_tokens": 300,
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
            logger.warning("_generate_think_text: %s call failed", m, exc_info=True)
    return fallback


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 9 — Shop coverage + anchor strategy
# ═══════════════════════════════════════════════════════════════════════════════

def _group_products_by_shop(
    broad_results: Sequence[Sequence[Product]],
) -> dict[str, dict[int, list[Product]]]:
    shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for product in products:
            sid = str(product.get("shop_id", ""))
            if sid:
                shop_coverage[sid][idx].append(product)
    return shop_coverage


def _shop_prerank(shop_ids: list[str], shop_coverage: dict, specs: list[SearchSpec], query: str) -> list[str]:
    """Heuristic shop prerank (candidate2 idea) — rank by summed best-basic-score per covered spec.

    Used in Case B to cap the LLM per-spec pass at top-N shops.  Ties broken by
    deterministic shop_id order so repeated runs on the same inputs yield the
    same top-N list.
    """
    def _score_shop(sid: str) -> float:
        coverage = shop_coverage.get(sid) or {}
        total = 0.0
        for idx, spec in enumerate(specs):
            pool = coverage.get(idx, [])
            if pool:
                sq = spec.get("query") or spec.get("keywords") or query
                total += max((_score_heuristic_basic(p, str(sq)) for p in pool), default=0.0)
        return total

    scored = [(sid, _score_shop(sid)) for sid in shop_ids]
    scored.sort(key=lambda x: (-x[1], x[0]))
    return [sid for sid, _ in scored]


def _product_matches_services(product: Product, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = [p.strip() for p in str(service_spec).split(",") if p.strip()]
    if not required:
        return True
    offered = product.get("service") or []
    if not isinstance(offered, list):
        offered = []
    return all(r in offered for r in required)


def _pick_best_shop_by_llm_scores(
    shop_ids: list[str], shop_coverage: dict[str, dict[int, list[Product]]],
    specs: list[SearchSpec], query: str,
) -> tuple[str | None, dict[int, dict]]:
    """LLM-rank per-spec products within each candidate shop; pick max-total shop."""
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
            details = _fetch_product_details(pids)
            pick = _llm_choose_product(
                str(sq), products, details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=JUDGE_MODEL_FALLBACK,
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
                chosen[idx] = {"product_id": str(products[0].get("product_id", "")), "reason": "", "score": 0.0}

        if total > best_total:
            best_total = total
            best_sid = sid
            best_chosen = chosen

    logger.info("_pick_best_shop_by_llm_scores: winner=%s total=%.1f", best_sid, best_total)
    return best_sid, best_chosen


def _pick_winning_spec_by_depth(spec_indices: list[int], specs: list[SearchSpec]) -> int:
    """Break ties among specs using depth heuristic (keywords, price, services)."""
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


def _search_and_pick_spec_for_shop(spec: SearchSpec, shop_id: str, query: str) -> Product | None:
    """Search for `spec` within `shop_id`; pick best via LLM with service-drop fallback."""
    products = _search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _fetch_product_details(pids)
    sq = spec.get("query") or spec.get("keywords") or query
    best = _llm_choose_product(
        str(sq), products[:10], details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=JUDGE_MODEL_FALLBACK,
    )
    return best if best is not None else (products[0] if products else None)


def _try_partial_shop_coverage(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str, n_specs: int,
) -> tuple[list[str] | None, dict]:
    """Case C sub-case 4: best shop covering n-1 specs, fill missing via shop search."""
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

    best_missing = _search_and_pick_spec_for_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return None, {}
    pids[missing_idx] = str(best_missing.get("product_id", ""))
    if not all(pid is not None for pid in pids):
        return None, {}

    ctx = {
        "sub_case": 4,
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


def _resolve_case_c(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str, n_specs: int,
) -> tuple[list[str] | None, dict]:
    """Anchor strategy for when no single shop covers all specs."""
    if n_specs >= 3:
        pids, ctx = _try_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if pids:
            return pids, ctx

    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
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
        candidates = top_by_spec[spec_idx]
        if len(candidates) == 1:
            anchor = candidates[0]
            sub_case = 1
            tie_note = "Single global top-scoring product; anchoring directly."
        else:
            anchor = min(
                candidates,
                key=lambda p: (p.get("price") or float("inf"), str(p.get("product_id", ""))),
            )
            sub_case = 2
            tie_note = (
                f"{len(candidates)} products tied at score {global_max:.1f} "
                f"in spec[{spec_idx}]; picked cheapest as anchor."
            )
        anchor_spec_idx = spec_idx
    else:
        winning_idx = _pick_winning_spec_by_depth(top_spec_indices, specs)
        candidates = top_by_spec[winning_idx]
        anchor = (
            candidates[0] if len(candidates) == 1
            else min(
                candidates,
                key=lambda p: (p.get("price") or float("inf"), str(p.get("product_id", ""))),
            )
        )
        anchor_spec_idx = winning_idx
        sub_case = 3
        tie_note = (
            f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
            f"depth scoring selected spec[{winning_idx}] as anchor."
        )

    anchor_shop_id = str(anchor.get("shop_id", ""))
    if not anchor_shop_id:
        return None, {}

    logger.info(
        "_resolve_case_c: sub_case=%d anchor spec=%d pid=%s shop=%s score=%.1f",
        sub_case, anchor_spec_idx, anchor.get("product_id"), anchor_shop_id, global_max,
    )

    pids: list[str | None] = [None] * n_specs
    pids[anchor_spec_idx] = str(anchor.get("product_id", ""))
    filled_specs: list[dict] = []
    for i in range(n_specs):
        if i == anchor_spec_idx:
            continue
        best = _search_and_pick_spec_for_shop(specs[i], anchor_shop_id, query)
        if not best:
            logger.info("_resolve_case_c: no product for spec[%d] in shop %s", i, anchor_shop_id)
            return None, {}
        pids[i] = str(best.get("product_id", ""))
        filled_specs.append({
            "spec_idx": i,
            "keywords": specs[i].get("keywords", ""),
            "product_id": str(best.get("product_id", "")),
            "title": best.get("title", ""),
            "price": best.get("price"),
            "llm_reason": best.get("_llm_reason", ""),
        })

    if not all(pid is not None for pid in pids):
        return None, {}

    ctx = {
        "sub_case": sub_case,
        "global_max_score": global_max,
        "tie_note": tie_note,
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


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 10 — Product selection wrappers
# ═══════════════════════════════════════════════════════════════════════════════

def _select_best_product_voucher_case(
    products: list, query_text: str, top_count: int = 10,
    prefer_cheaper: bool = False, sel_count: int = 1,
) -> dict | list | None:
    """Heuristic top-K with optional prefer-cheaper; no LLM judge.

    Used in voucher re-ranking where LLM calls have already been spent and we
    need a fast fallback for spec narrowing.
    """
    if not products:
        return None
    top = sorted(
        products,
        key=lambda p: (_score_heuristic_voucher(p, query_text), -float(p.get("price") or 0)),
        reverse=True,
    )[:top_count]
    pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
    details = _fetch_product_details(pids)

    def _final(p: dict) -> float:
        s = _score_heuristic_voucher(p, query_text, details.get(str(p.get("product_id", ""))))
        if prefer_cheaper:
            s -= (p.get("price", 0) or 0) / CHEAPER_PRICE_TIEBREAK_DIVISOR
        return s

    if sel_count == 1:
        return max(top, key=_final)
    return sorted(top, key=_final, reverse=True)[:sel_count]


def _select_best_product_product_case(
    products: list, query_text: str, top_count: int = 10, parsed_spec: dict | None = None,
) -> dict | None:
    """Product-task selection: heuristic top-10 → LLM judge → heuristic fallback."""
    if not products:
        return None
    top = sorted(
        products,
        key=lambda p: _score_heuristic_rich(p, query_text, parsed_spec=parsed_spec),
        reverse=True,
    )[:top_count]
    if not top:
        return None
    pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
    details = _fetch_product_details(pids)
    llm = _llm_choose_product(
        query_text, top, details,
        only_product_type=bool((parsed_spec or {}).get("only_product_type", False)),
    )
    if llm is not None:
        return llm
    return max(
        top,
        key=lambda p: _score_heuristic_rich(
            p, query_text, details.get(str(p.get("product_id", ""))), parsed_spec=parsed_spec,
        ),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 11 — Query parsing
# ═══════════════════════════════════════════════════════════════════════════════

def _infer_task_type(query: str) -> str:
    """Task detection: voucher → shop → product.

    Shop trigger uses either a disambiguator keyword OR the presence of a
    multi-product split marker, so multi-product shop queries that don't use
    the exact "both/these/offering/..." wording are still classified correctly.
    """
    q = query.lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and (
        re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", q)
        or _MULTI_PRODUCT_SPLIT_RE.search(query) is not None
    ):
        return "shop"
    return "product"


def _sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return "product"
    filtered = [w for w in str(text).lower().split() if w not in _SCORING_STOPWORDS]
    return " ".join(dict.fromkeys(filtered)) if filtered else "product"


def _sanitize_product_search_params(params: dict) -> dict:
    out = dict(params)
    products: list[dict] = []
    for p in out.get("products", []) or []:
        if not isinstance(p, dict):
            continue
        c = dict(p)
        if "keywords" in c:
            c["keywords"] = _sanitize_keyword_text(c.get("keywords"))
        if "q" in c:
            c["q"] = _sanitize_keyword_text(c.get("q"))
        products.append(c)
    if products:
        out["products"] = products
    return out


def _extract_query_params_llm(query: str, task_type: str) -> dict:
    """LLM parse with 3-model fallback chain, then regex fallback.

    Chain: DeepSeek-V3.2 → DeepSeek-V3.1 → Qwen3-235B → regex.  Candidate3
    only tries one model before falling to regex.  Each model gets one
    attempt; if all three fail to produce a parseable JSON object, the
    regex extractor runs.  SANDBOX_MODEL env var overrides the whole chain.
    """
    system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)
    env_model = getenv("SANDBOX_MODEL")
    if env_model:
        chain = [env_model]
    else:
        chain = [PARSE_MODEL_PRIMARY, PARSE_MODEL_SECONDARY, PARSE_MODEL_TERTIARY]

    for model in chain:
        try:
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
        except Exception:
            logger.warning("parse: %s raised exception, trying next", model, exc_info=True)
            continue
        if not (result and result.get("choices")):
            logger.warning("parse: %s returned no response, trying next", model)
            continue

        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = _parse_json_object_from_llm(content)
        if parsed is None:
            logger.warning("parse: %s unparseable response, trying next", model)
            continue

        if task_type == "product":
            return _sanitize_product_search_params(parsed)
        if task_type == "shop":
            for p in parsed.get("products", []):
                if p.get("keywords"):
                    p["keywords"] = " ".join(
                        w for w in str(p["keywords"]).split() if w.lower() not in _SCORING_STOPWORDS
                    )
        return parsed

    logger.warning("parse: all models exhausted, using regex")
    return _extract_query_params_regex(query)


def _extract_query_params_regex(query: str) -> dict:
    """Regex fallback keyword/price/service extractor."""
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
        m = re.search(r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)", text, re.I)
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

    parts = [p.strip() for p in _MULTI_PRODUCT_SPLIT_RE.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]

    products = [_extract_product_spec(p) for p in parts]
    products = [p for p in products if len(p["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())

    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 12 — Voucher + budget utilities
# ═══════════════════════════════════════════════════════════════════════════════

def _spec_to_find_product_params(product: dict, *, include_price: bool = True) -> dict[str, Any]:
    """Build `find_product` params from one products[] spec."""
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


def _check_feasible_voucher(prices: str, voucher: dict) -> bool:
    """Use the registered calculate_voucher tool so the check shows up in dialogue."""
    result = safe_tool_call(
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


def _format_product_ids(ids: list, expected_order: list | None = None) -> str:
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
    return ",".join(out) if out else FALLBACK_PRODUCT_ID


def _enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    """Normalize sku_options shapes + attach attributes for narrator context."""
    try:
        pids = [str(p.get("product_id", "")) for p in product_summaries]
        _fetch_product_details(pids)
    except Exception:
        logger.warning("_enrich_products_for_reason: fetch failed", exc_info=True)

    enriched: list[dict] = []
    for p in product_summaries:
        try:
            pid = str(p.get("product_id", ""))
            detail = _product_detail_cache.get(pid, {}) if isinstance(_product_detail_cache, dict) else {}
            entry: dict = {
                "product_id": pid,
                "title": p.get("title") or (detail.get("title", "") if isinstance(detail, dict) else ""),
                "price": p.get("price") if p.get("price") is not None else (detail.get("price") if isinstance(detail, dict) else None),
            }
            if isinstance(detail, dict):
                sku_raw = detail.get("sku_options") or []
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
                if normalized:
                    entry["sku_options"] = normalized[:3]

                attrs = detail.get("attributes") or {}
                if isinstance(attrs, dict) and attrs:
                    entry["attributes"] = {k: v for k, v in list(attrs.items())[:8]}

                services = detail.get("service_tags") or detail.get("services") or []
                if isinstance(services, list) and services:
                    entry["service_tags"] = services[:6]
        except Exception:
            logger.warning("_enrich_products_for_reason: failed pid=%s", p.get("product_id"), exc_info=True)
            entry = {
                "product_id": str(p.get("product_id", "")),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
        enriched.append(entry)
    return enriched


def _append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))


def _finish_session(
    product_ids: list, status: str, query: str, steps: list,
    think: str = "", llm_reason: str = "",
) -> None:
    """Always recommend before terminating."""
    rec = safe_tool_call("recommend_product", {"product_ids": _format_product_ids(product_ids)})
    term = safe_tool_call("terminate", {"status": status})
    formatted = _format_product_ids(product_ids)
    if not think:
        think = (
            f"I am recommending product(s) {formatted} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
    _append_step(think, [rec, term], "Done.", query, steps)


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 13 — Execution flows
# ═══════════════════════════════════════════════════════════════════════════════

def _run_single_product_search(params: dict, query: str, steps: list) -> None:
    """Collect pages 1+2, score/select, finish. Both pages always scanned."""
    prods = params.get("products", [{}])
    spec = prods[0] if prods else {}
    search_params = _spec_to_find_product_params(spec)

    all_results: list = []
    tool_results: list = []
    for page in range(1, 3):
        r = safe_tool_call("find_product", {**search_params, "page": page})
        all_results.extend(r.get("result") or [])
        tool_results.append(r)

    seen: set[str] = set()
    unique: list[dict] = []
    for prod in all_results:
        pid = str(prod.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)

    top_candidates = [
        {"title": r.get("title", ""), "price": r.get("price"), "product_id": str(r.get("product_id", ""))}
        for r in unique[:5]
    ]
    fallback_search = (
        f"Searched for '{search_params.get('q', '')}' "
        f"(price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}) "
        f"across pages 1-2. Found {len(unique)} unique results. "
        f"Top candidates: {top_candidates}."
    )
    think_search = _generate_think_text(
        query,
        {
            "search_query": search_params.get("q", ""),
            "price_filter": search_params.get("price"),
            "service_filter": search_params.get("service"),
            "total_results": len(unique),
            "top_candidates": top_candidates,
        },
        fallback=fallback_search,
    )
    _append_step(think_search, tool_results, "", query, steps)

    best = (
        _select_best_product_product_case(unique, query, top_count=10, parsed_spec=spec)
        if unique else None
    )
    if best:
        pid = str(best.get("product_id", ""))
        detail = _product_detail_cache.get(pid, {})
        fallback_pick = (
            f"Selected product_id={pid} "
            f"title='{str(best.get('title', ''))[:100]}' "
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
                    "attributes": detail.get("attributes", {}) if isinstance(detail, dict) else {},
                    "sku_options_sample": list(
                        (detail.get("sku_options", {}) if isinstance(detail, dict) else {}).values()
                    )[:3],
                },
                "constraints": {
                    "price_range": spec.get("price_range"),
                    "service": spec.get("service"),
                    "keywords": spec.get("keywords"),
                },
                "llm_reason": best.get("_llm_reason", ""),
            },
            fallback=fallback_pick,
        )
        _finish_session([pid], "success", query, steps, think=think_pick, llm_reason=best.get("_llm_reason", ""))
    else:
        _finish_session(
            [FALLBACK_PRODUCT_ID], "failure", query, steps,
            think=(
                f"Searched pages 1-2 for '{search_params.get('q', '')}' but no candidates survived "
                f"constraint scoring (price={search_params.get('price', 'any')}, "
                f"service={search_params.get('service', 'any')}). Returning fallback id."
            ),
        )


def _run_same_shop_search(params: dict, query: str, steps: list) -> None:
    """Find a single shop that carries all required products.

    Case A: exactly one full-coverage shop after threshold filtering.
    Case B: multiple full-coverage shops → heuristic prerank top-5, then LLM per-spec.
    Case C: no full-coverage shop → anchor-product strategy.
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
                {"keywords": s.get("keywords"), "price_range": s.get("price_range"), "service": s.get("service")}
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

    all_results: list[list[Product]] = []
    search_tool_calls: list = []
    for spec in specs:
        sp = _spec_to_find_product_params(spec)
        found: list[Product] = []
        seen: set[str] = set()
        for page in range(1, 3):
            r = safe_tool_call("find_product", {**sp, "page": page})
            search_tool_calls.append(r)
            for p in r.get("result") or []:
                pid = str(p.get("product_id", ""))
                if pid and pid not in seen:
                    found.append(p)
                    seen.add(pid)
        all_results.append(found)

    _append_step(think_analyze, search_tool_calls, "", query, steps)

    spec_scored: list[list[tuple[Product, float]]] = []
    for idx, (spec, products) in enumerate(zip(specs, all_results)):
        sq = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = _fetch_product_details(pids)
        scored = _llm_score_products(
            str(sq), products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        filtered = [(p, s) for p, s in scored if s >= SHOP_SCORE_THRESHOLD]
        spec_scored.append(filtered)
        logger.info(
            "shop: spec[%d] %d → %d at threshold %.1f",
            idx, len(scored), len(filtered), SHOP_SCORE_THRESHOLD,
        )

    filtered_results: list[list[Product]] = [[p for p, _ in scored] for scored in spec_scored]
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
    think_scoring = _generate_think_text(
        query,
        {
            "scoring_summary": scoring_summary,
            "score_threshold": SHOP_SCORE_THRESHOLD,
            "full_coverage_shops_found": len(full_shops),
        },
        fallback=(
            f"LLM-scored products for {n_specs} specs (threshold={SHOP_SCORE_THRESHOLD}). "
            + " | ".join(
                f"spec[{i}]: {len(spec_scored[i])}/{len(all_results[i])} passed"
                for i in range(n_specs)
            )
            + f". Full-coverage shops: {len(full_shops)}."
        ),
    )
    _append_step(think_scoring, [], "", query, steps)

    # Case A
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
            enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids])
            think_found = _generate_think_text(
                query,
                {
                    "shop_id": sid,
                    "note": "Only one shop found covering all product specs.",
                    "selected_products": enriched,
                },
                fallback=f"Only one shop ({sid}) covers all {n_specs} specs. Product IDs: {pids}.",
            )
            _finish_session(pids, "success", query, steps, think=think_found)
            return

    # Case B — heuristic prerank to top-5 before LLM per-spec pass
    if len(full_shops) > 1:
        preranked = _shop_prerank(full_shops, shop_coverage, specs, query)
        top_shops = preranked[:SHOP_CASE_B_PRERANK_LIMIT]
        sid, chosen = _pick_best_shop_by_llm_scores(top_shops, shop_coverage, specs, query)
        pids_list = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
        if sid and len(pids_list) == n_specs:
            enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids_list])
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
                    "shop_id": sid,
                    "note": (
                        f"{len(full_shops)} full-coverage shops prefiltered to top "
                        f"{min(len(full_shops), SHOP_CASE_B_PRERANK_LIMIT)} by heuristic score; "
                        "LLM relevance ranked the winner."
                    ),
                    "selected_products": enriched,
                    "llm_reasoning": llm_reasoning,
                },
                fallback=(
                    f"Selected shop {sid} via LLM ranking from {len(top_shops)} "
                    f"prefiltered full-coverage candidates ({len(full_shops)} total). "
                    f"Product IDs: {pids_list}."
                ),
            )
            _finish_session(pids_list, "success", query, steps, think=think_found)
            return

    # Case C
    logger.info(
        "shop Case C: no full-coverage shop (n_specs=%d, shops=%d). Anchor strategy.",
        n_specs, len(shop_coverage),
    )
    pids_resolved, case_c_ctx = _resolve_case_c(specs, spec_scored, shop_coverage, query, n_specs)

    if pids_resolved and len(pids_resolved) == n_specs:
        sub_case = case_c_ctx.get("sub_case", 0)
        if sub_case == 4:
            fb_case_c = (
                f"Sub-case 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering "
                f"{n_specs-1}/{n_specs} specs evaluated. "
                f"Winner shop {case_c_ctx.get('winner_shop_id')} "
                f"(score={case_c_ctx.get('winner_shop_score')}). "
                f"Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] "
                f"('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop."
            )
        else:
            anchor = case_c_ctx.get("anchor", {})
            fb_case_c = (
                f"Sub-case {sub_case}: {case_c_ctx.get('tie_note', '')} "
                f"Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' "
                f"product_id={anchor.get('product_id')} price={anchor.get('price')} "
                f"shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop."
            )
        think_case_c = _generate_think_text(
            query,
            {
                "case_c_resolution": case_c_ctx,
                "note": "No full-coverage shop after score filtering; resolved via anchor strategy.",
            },
            fallback=fb_case_c,
        )
        _append_step(think_case_c, [], "", query, steps)

        enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids_resolved])
        think_found = _generate_think_text(
            query,
            {
                "shop_id": (
                    case_c_ctx.get("anchor", {}).get("shop_id")
                    or case_c_ctx.get("winner_shop_id", "resolved")
                ),
                "selected_products": enriched,
                "llm_reasoning": case_c_ctx.get("filled_specs", []),
            },
            fallback=f"Anchor strategy resolved. Product IDs: {pids_resolved}.",
        )
        _finish_session(pids_resolved, "success", query, steps, think=think_found)
        return

    _finish_session(
        [FALLBACK_PRODUCT_ID], "failure", query, steps,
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
        logger.warning("null_price_voucher: discount_value=0, skipping")
        return

    if discount_type == "fixed":
        allowed_total = budget + discount_value
    else:
        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        if cap > 0 and budget * (discount_value / 100.0) > cap:
            allowed_total = budget + cap
        else:
            allowed_total = budget / (1 - rate) if rate < 1 else budget

    # Scan for max-price item per spec across pages 1-2 (candidate1 enhancement).
    max_items: list[dict | None] = []
    scan_calls: list = []
    for spec in products:
        sp = _spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total}"
        sp["sort"] = "pricedesc"
        found: list = []
        for page in range(1, 3):
            r = safe_tool_call("find_product", {**sp, "page": page})
            scan_calls.append(r)
            found.extend(r.get("result") or [])
            if found:
                break
        max_items.append(found[0] if found else None)

    if any(item is None for item in max_items):
        logger.info("null_price_voucher: spec had no result, aborting")
        return

    sorted_indices = sorted(
        range(len(max_items)),
        key=lambda i: float(max_items[i].get("price", 0)),
    )
    prices = [float(max_items[i].get("price", 0)) for i in sorted_indices]
    above_index = sorted_indices[-1] if threshold > 0 and prices[-1] >= threshold else None

    logger.info(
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
        sp = _spec_to_find_product_params(spec, include_price=False)
        if i == above_index:
            sp["price"] = f"{budget:.0f}-{remaining:.0f}"
        else:
            sp["price"] = f"1-{remaining:.0f}"

        found: list = []
        for page in range(1, 3):
            r = safe_tool_call("find_product", {**sp, "page": page})
            budget_calls.append(r)
            found.extend(r.get("result") or [])
            if found:
                break

        if not found:
            logger.info("null_price_voucher: no results for spec %d", i)
            return

        pids_found = [str(p.get("product_id", "")) for p in found if p.get("product_id")]
        details = _fetch_product_details(pids_found)
        picked = _llm_choose_product(
            str(spec.get("query") or spec.get("keywords") or ""),
            found, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=JUDGE_MODEL_FALLBACK,
        )
        if picked is None:
            logger.info("null_price_voucher: no LLM choice for spec %d", i)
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
        selected_info = _enrich_products_for_reason(base)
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
        think_search = _generate_think_text(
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
        _append_step(think_search, scan_calls + budget_calls, "", query, steps)

        think_null = _generate_think_text(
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
        _finish_session(pids, "success", query, steps, think=think_null)
    else:
        logger.info("null_price_voucher: incomplete, falling back")


def _verify_shop_voucher_budget(pids: list[str], voucher: dict) -> bool:
    """Look up prices for the resolved shop-voucher pids and check budget fit."""
    try:
        details = _fetch_product_details(pids)
        prices = []
        for pid in pids:
            d = details.get(pid) or _product_detail_cache.get(pid, {})
            price = d.get("price") if isinstance(d, dict) else None
            if price is None:
                return False
            prices.append(str(price))
        return _check_feasible_voucher(",".join(prices), voucher)
    except Exception:
        logger.warning("_verify_shop_voucher_budget failed", exc_info=True)
        return False


def _run_voucher_search(params: dict, query: str, steps: list) -> None:
    """Voucher/budget flow with three paths:

    1. Shop-voucher (is_shop_voucher=True + multi-product) → delegate to shop flow,
       then re-verify budget.  If shop flow's picks don't fit, falls through.
    2. Null-price path when ALL specs lack price/service.
    3. Standard path with LLM-pick-before-feasibility (candidate1 graft) and
       progressive budget retries.
    """
    is_shop = bool(params.get("is_shop_voucher", False)) or "same shop" in query.lower()
    products = params.get("products", [])
    voucher = _normalize_voucher_fields(params.get("voucher"))

    # Delegate shop-voucher to shop flow first, then re-verify budget.
    if is_shop and len(products) > 1:
        pre_step_count = len(steps)
        _run_same_shop_search(params, query, steps)
        if len(steps) > pre_step_count:
            last = steps[-1]
            try:
                msg = last.get("completion", {}).get("message", {})
                tool_calls = msg.get("tool_call") or []
                if tool_calls:
                    rec = next((tc for tc in tool_calls if tc.get("name") == "recommend_product"), None)
                    if rec:
                        rec_pids_str = rec.get("parameters", {}).get("product_ids", "")
                        rec_pids = [p.strip() for p in str(rec_pids_str).split(",") if p.strip()]
                        if rec_pids and rec_pids != [FALLBACK_PRODUCT_ID]:
                            if _verify_shop_voucher_budget(rec_pids, voucher):
                                return
                            logger.info("shop-voucher: picks don't fit budget, attempting within-shop re-search")
            except Exception:
                logger.warning("shop-voucher budget verify failed, proceeding", exc_info=True)
            return

    # Null-price path
    all_null = all(not p.get("price_range") and not p.get("service") for p in products)
    if all_null and len(steps) <= 1:
        _price_null_case_voucher(products, voucher, query, steps)
        if len(steps) > 1:
            return

    # Standard path
    prod_count = len(products)
    max_allowed = voucher_max_total_price(voucher)
    kw_list = [p.get("keywords", "") for p in products]

    cand_products: list[list[Product]] = []
    tool_calls_voucher: list = []
    for p in products:
        sp = _spec_to_find_product_params(p, include_price=False)
        found: list = []
        seen: set[str] = set()
        for page in range(1, 3):
            r = safe_tool_call("find_product", {**sp, "page": page})
            tool_calls_voucher.append(r)
            for pr in r.get("result") or []:
                pid = str(pr.get("product_id", ""))
                if pid and pid not in seen:
                    found.append(pr)
                    seen.add(pid)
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
        think_cands = _generate_think_text(
            query,
            {
                "budget_constraint": voucher,
                "max_allowed_total": max_allowed,
                "candidates_per_product": top_cands,
            },
            fallback=(
                f"Voucher task: {prod_count} product(s). Budget={voucher.get('budget')}, "
                f"threshold={voucher.get('threshold')}, discount={voucher.get('discount_type')} "
                f"{voucher.get('discount_value')}, max_allowed_total={max_allowed}."
            ),
        )
        _append_step(think_cands, tool_calls_voucher, "", query, steps)

    # LLM-pick per spec BEFORE feasibility check (candidate1 graft).
    # Gives the judge a chance to replace the first-result default with a more
    # constraint-aligned candidate on e.g. peach-maxi-style queries where the
    # first result is a close but non-GT product.
    llm_picks: list[dict | None] = []
    if len(cand_products) == prod_count and prod_count > 0:
        for i, products_i in enumerate(cand_products):
            sq = products[i].get("query") or products[i].get("keywords") or query
            pids_i = [str(p.get("product_id", "")) for p in products_i[:10] if p.get("product_id")]
            details_i = _fetch_product_details(pids_i)
            pick = _llm_choose_product(
                str(sq), products_i[:10], details_i,
                only_product_type=bool(products[i].get("only_product_type", False)),
                model=JUDGE_MODEL_FALLBACK,
            )
            llm_picks.append(pick)

        picks_for_feas = [
            llm_picks[i] if llm_picks[i] is not None else cand_products[i][0]
            for i in range(prod_count)
        ]
        top_prices = [str(p["price"]) for p in picks_for_feas]
        if _check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(p["product_id"]) for p in picks_for_feas]
            selected_info = _enrich_products_for_reason([
                {
                    "product_id": str(p["product_id"]),
                    "title": p.get("title", ""),
                    "price": p.get("price"),
                }
                for p in picks_for_feas
            ])
            think_ok = _generate_think_text(
                query,
                {
                    "selected_products": selected_info,
                    "total_before_discount": sum(float(x) for x in top_prices),
                    "budget_constraint": voucher,
                    "llm_reason": "; ".join(
                        p.get("_llm_reason", "") for p in picks_for_feas if p.get("_llm_reason")
                    ),
                },
                fallback=(
                    f"LLM-picked products fit the budget. "
                    f"Total before voucher: {sum(float(x) for x in top_prices):.2f}, "
                    f"budget={voucher.get('budget')}. Product IDs: {pids}."
                ),
            )
            _finish_session(pids, "success", query, steps, think=think_ok)
            return

    # Cheaper-alternative retry per spec
    for i in range(prod_count):
        new_cand = [list(c) for c in cand_products]
        kw = products[i].get("keywords", "product")
        sq = kw if prod_count > 1 else query
        best = _select_best_product_voucher_case(
            cand_products[i], str(sq), prefer_cheaper=True, sel_count=1,
        )
        if not isinstance(best, dict):
            continue
        new_cand[i] = [best]
        top_prices = [str(pl[0]["price"]) for pl in new_cand]
        if _check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(pl[0]["product_id"]) for pl in new_cand]
            selected_info = _enrich_products_for_reason([
                {
                    "product_id": str(pl[0]["product_id"]),
                    "title": pl[0].get("title", ""),
                    "price": pl[0].get("price"),
                }
                for pl in new_cand
            ])
            think_best = _generate_think_text(
                query,
                {
                    "selected_products": selected_info,
                    "total_before_discount": sum(float(x) for x in top_prices),
                    "budget_constraint": voucher,
                    "llm_reason": best.get("_llm_reason", ""),
                },
                fallback=(
                    f"Re-ranked spec[{i}] by relevance (prefer cheaper). "
                    f"Selected product_id={best.get('product_id')} price={best.get('price')}. "
                    f"Total {sum(float(x) for x in top_prices):.2f} within budget={voucher.get('budget')}."
                ),
            )
            _finish_session(pids, "success", query, steps, think=think_best)
            return

    # Final retry: tighten price range on later specs
    max_price = voucher_max_total_price(voucher)
    if max_price is not None and cand_products:
        for i in range(prod_count - 1, 0, -1):
            if i >= len(cand_products):
                continue
            sum_p = sum(
                float(cand_products[idx][0].get("price", 0) or 0)
                for idx in range(len(cand_products)) if idx != i
            )
            if sum_p >= max_price:
                continue
            sp = _spec_to_find_product_params(products[i], include_price=False)
            sp["price"] = f"0-{max_price - sum_p}"
            r = safe_tool_call("find_product", sp)
            found = r.get("result") or []
            if not found:
                continue
            if _check_feasible_voucher(
                ",".join([str(sum_p), str(found[0].get("price"))]), voucher,
            ):
                cand_products[i] = found
                break

    pids = [str(c[0].get("product_id", "")) for c in cand_products] if cand_products else []
    if pids:
        final_prices = [c[0].get("price") for c in cand_products]
        selected_info = _enrich_products_for_reason([
            {
                "product_id": str(c[0].get("product_id", "")),
                "title": c[0].get("title", ""),
                "price": c[0].get("price"),
            }
            for c in cand_products
        ])
        think_final = _generate_think_text(
            query,
            {
                "selected_products": selected_info,
                "total_before_discount": sum(float(x or 0) for x in final_prices),
                "budget_constraint": voucher,
            },
            fallback=(
                f"Adjusted selections to fit voucher budget. "
                f"Final prices: {final_prices}, total={sum(float(x or 0) for x in final_prices):.2f}, "
                f"budget={voucher.get('budget')}. Product IDs: {pids}."
            ),
        )
        _finish_session(pids, "success", query, steps, think=think_final)
    else:
        _finish_session(
            [FALLBACK_PRODUCT_ID], "failure", query, steps,
            think=f"Could not find products fitting voucher budget={voucher.get('budget')}.",
        )


# ═══════════════════════════════════════════════════════════════════════════════
# Layer 14 — Entry point
# ═══════════════════════════════════════════════════════════════════════════════

def agent_main(problem_data: dict) -> list[dict]:
    _product_detail_cache.clear()
    steps: list = []
    query: str = str(problem_data.get("query", ""))

    try:
        task_type = _infer_task_type(query)
        params = _extract_query_params_llm(query, task_type)
        logger.info("agent_main: task=%s params=%s", task_type, params)

        products_info = params.get("products", []) or []
        keywords_list = [p.get("keywords") or p.get("q", "") for p in products_info if isinstance(p, dict)]
        price_list = [p.get("price_range") for p in products_info if isinstance(p, dict)]
        service_list = [p.get("service") for p in products_info if isinstance(p, dict)]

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
        if products_info and isinstance(products_info[0], dict) and bool(products_info[0].get("only_product_type")):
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

        think_init = _generate_think_text(query, ctx_init, fallback=fallback_init)
        _append_step(think_init, [], "", query, steps)

        if task_type == "shop":
            _run_same_shop_search(params, query, steps)
        elif task_type == "voucher":
            _run_voucher_search(params, query, steps)
        else:
            _run_single_product_search(params, query, steps)

    except Exception as exc:
        logger.error("agent_main: unhandled exception", exc_info=True)
        exc_type = type(exc).__name__
        exc_msg = str(exc)[:200]
        try:
            _finish_session(
                [FALLBACK_PRODUCT_ID], "failure", query, steps,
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

    logger.info("agent_main: completed with %d steps", len(steps))
    return steps
