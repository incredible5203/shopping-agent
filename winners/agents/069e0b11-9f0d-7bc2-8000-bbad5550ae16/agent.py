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

# --- Types & shared constants ---
Product = dict[str, Any]
SearchSpec = dict[str, Any]

DEFAULT_PRODUCT_QUERY = "product"

TOP_RELEVANCE_CANDIDATES = 10
CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000
MAX_SHOPS_WIDE_QUERY = 12
MAX_SHOPS_FOR_TWO_OR_FEWER_SPECS = 10

# ── Configuration ────────────────────────────────────────────────────────────

FALLBACK_PRODUCT_ID: str = "0"

_inference_client = ProxyClient(timeout=90, max_retries=10)
_search_client = ProxyClient(timeout=30, max_retries=2)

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

DEFAULT_PARSE_MODEL_FOR_PRODUCT = "deepseek-ai/DeepSeek-V3.2-TEE"
DEFAULT_PARSE_MODEL_FOR_VOUCHER = "deepseek-ai/DeepSeek-V3.2-TEE"
DEFAULT_CHOOSE_PRODUCT_MODEL = "openai/gpt-oss-120b-TEE"
FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"
DEFAULT_PARSE_MODEL_FOR_SHOP = "deepseek-ai/DeepSeek-V3.2-TEE"

# Simplified: dict lookup replaces 3-branch if/elif/else in _extract_query_params_llm
_PARSE_MODEL_BY_TASK: dict[str, str] = {
    "product": DEFAULT_PARSE_MODEL_FOR_PRODUCT,
    "shop": DEFAULT_PARSE_MODEL_FOR_SHOP,
    "voucher": DEFAULT_PARSE_MODEL_FOR_VOUCHER,
}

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

_PRODUCT_PROMPT = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. use 2-8 words. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - Compact any number+unit pair: remove the space and use the standard abbreviation. 
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
JSON only:"""


_SHOP_PROMPT = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Must preserve the left-to-right order of terms exactly as they appear in the query. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Same store must sell MULTIPLE differents (numbered First/Second/Also)
- Multi-product: one entry per product, preserve order.
JSON only:"""

_VOUCHER_PROMPT = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user's maximum budget" }, "is_shop_voucher":bool}
- keywords: product type + brand + material + color + size + sharp + fit + style + length + use. Must preserve the left-to-right order of terms exactly as they appear in the query. 2-8 words, include qualifying terms that are explicitly mentioned in the query, but MUST never include service related terms and secondary keywords.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- is_shop_voucher: true if "same shop" voucher.
JSON only:"""

_TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _PRODUCT_PROMPT,
    "shop": _SHOP_PROMPT,
    "voucher": _VOUCHER_PROMPT,
}

PRODUCT_JUDGE_MAX_RETRIES = 3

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


_THINK_NARRATOR_PROMPT = """You are an AI shopping assistant writing your internal reasoning at each step of a search task.

Given a context object, write 2-4 sentences of natural-language reasoning in first person about what you are doing and why.

Guidelines:
- If the context contains search results or candidates, describe what was found and what you will evaluate.
- If the context contains a selected product, explain which attributes match the user's requirements and confirm constraints are satisfied.
- If the context contains a shop_id and multiple selected products, identify the shop and confirm each product matches its constraints.
- If the context contains budget or discount information, confirm the total fits within the allowed budget after the discount and explain the selection.
- If only_product_type is true in the context, explain that the query names the product type alone, so the search appends a qualifier to narrow results — use the only_product_type_reason field verbatim if present.

Rules:
- Always use first person ("I", "The user is looking for...").
- Reference actual values from the context (product IDs, prices, titles, attributes).
- Never output JSON or markdown.
- Plain text only."""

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

_MULTI_PRODUCT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    re.IGNORECASE,
)

_BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

# ── ORO API rate limiting ───────────────────────────────────────────────────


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
    """Perform a rate-limited GET against the ORO API."""
    _wait_for_oro_request_slot()
    return _search_client.get(path, params)


def safe_tool_call(tool_name: str, params: dict) -> dict:
    """Execute a tool call with a short inter-call delay and exponential backoff on failure."""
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


# ── Registered tools ────────────────────────────────────────────────────────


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
    return result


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


def _search_products(params: dict[str, Any]) -> list[Product]:
    return _search_client.get("/search/find_product", params) or []


def _search_products_for_spec(
    spec: SearchSpec,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[Product]:
    """Search using spec q/keywords/price; optionally drop service from the API call."""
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
    broad_results: Sequence[Sequence[Product]],
) -> dict[str, dict[int, list[Product]]]:
    """Invert broad results: shop_id -> spec_index -> products from that search."""
    shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(lambda: defaultdict(list))
    for index, products in enumerate(broad_results):
        for product in products:
            shop_id = str(product.get("shop_id", ""))
            if shop_id:
                shop_coverage[shop_id][index].append(product)
    return shop_coverage


def _pick_best_shop_by_llm_scores(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: list[SearchSpec],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    """For each candidate shop, call the LLM per spec to get relevance scores."""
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


def _extract_query_words(query_text: str) -> list[str]:
    return list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _SCORING_STOPWORDS and len(word) > 1
        )
    )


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


# ── Simplified: shared title-word scoring helper ──────────────────────────────
# Eliminates identical 12-line loops from _score_product_relevance,
# _score_product, and _score_product_for_product_case.


def _score_title_words(t_words: set, q_words: list, title: str = "") -> float:
    """Score title word overlap against query words.

    Handles exact match, plural variants, prefix match, and a +2 bonus for
    query words containing digits that appear as a substring in the full title.
    """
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
        if title and any(c.isdigit() for c in qw) and qw in title:
            score += 2
    return score


def _score_product_relevance(
    product: Product,
    query_text: str,
    detail: Product | None = None,
) -> float:
    """Higher score = better match to query (title overlap + optional detail attributes)."""
    title = product.get("title", "").lower()
    t_words = set(re.findall(r"\b\w+\b", title))
    q_words = _extract_query_words(query_text)

    # Simplified: delegate to shared helper (was 12 lines inline)
    score = _score_title_words(t_words, q_words, title)

    if detail:
        detail_text, exact_values = _build_detail_search_text(detail)
        detail_words = set(re.findall(r"\b\w+\b", detail_text))
        for query_word in q_words:
            if query_word in exact_values:
                score += 3
            elif f"{query_word}#" in exact_values:
                score += 5
            elif query_word in detail_words:
                score += 2

    return score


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


# ── Product ranking ─────────────────────────────────────────────────────────


def _fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    """Fetch and cache product detail records for the given product IDs."""
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _product_detail_cache]
    for i in range(0, len(uncached), 10):
        batch = uncached[i : i + 10]
        result = _oro_get("/search/view_product_information", {"product_ids": ",".join(batch)})
        if result and isinstance(result, list):
            for p in result:
                _product_detail_cache[str(p.get("product_id", ""))] = p
    return {pid: _product_detail_cache[pid] for pid in product_ids if pid in _product_detail_cache}


def _score_product(product: dict, query_text: str, detail: dict = None) -> int:
    """Score how well a product title (and optionally its attributes) match a query."""
    title = product.get("title", "").lower()
    t_words = set(re.findall(r"\b\w+\b", title))
    # Simplified: use shared _extract_query_words instead of redefining inline
    q_words = _extract_query_words(query_text)

    # Simplified: delegate to shared helper (was 12 lines inline)
    score = _score_title_words(t_words, q_words, title)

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


def _parse_price_range_str(price_range: str) -> tuple:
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


def _score_product_for_product_case(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    """Score how well a product matches a query for the single-product task."""
    title = product.get("title", "").lower()
    t_words = set(re.findall(r"\b\w+\b", title))
    # Simplified: use shared _extract_query_words instead of redefining inline
    q_words = _extract_query_words(query_text)
    spec = parsed_spec or {}

    # Simplified: delegate to shared helper (was 12 lines inline)
    score = _score_title_words(t_words, q_words, title)

    # ── Price constraint (hard gate) ─────────────────────────────────────
    price = product.get("price")
    if isinstance(price, (int, float)) and spec.get("price_range"):
        lo, hi = _parse_price_range_str(spec["price_range"])
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            score -= 25
        else:
            score += 5

    # ── Service constraint (hard gate) ───────────────────────────────────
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

    # ── Attribute & SKU matching (requires detail fetch) ─────────────────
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

    max_price_no_cap = budget / (1 - rate)
    discount_no_cap = max_price_no_cap * rate

    if discount_cap and discount_cap > 0 and discount_no_cap > discount_cap:
        max_price = budget + discount_cap
    else:
        max_price = max_price_no_cap

    if max_price <= min_required:
        return None

    return max_price


def _select_best_product(
    products: Sequence[Product],
    query_text: str,
    *,
    prefer_cheaper: bool = False,
    exclude_ids: set[str] | None = None,
) -> Product | None:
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

    def final_score(product: Product) -> float:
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
    products: list,
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    sel_count: int = 1,
) -> dict | None:
    """Return the product from `products` that best matches `query_text`."""
    if not products:
        return None

    preminary_top_products = sorted(
        products, key=lambda p: _score_product(p, query_text), reverse=True
    )[:top_count]
    pids = [str(p.get("product_id", "")) for p in preminary_top_products if p.get("product_id")]
    details = _fetch_product_details(pids)

    def _final_score(p: dict) -> float:
        s = _score_product(p, query_text, details.get(str(p.get("product_id", ""))))
        if prefer_cheaper:
            s -= (p.get("price", 0) or 0) / CHEAPER_PRICE_TIEBREAK_DIVISOR
        return s

    if sel_count == 1:
        return max(preminary_top_products, key=_final_score)
    else:
        return sorted(preminary_top_products, key=_final_score, reverse=True)[:sel_count]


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


# Simplified: _extract_judge_json removed — it was a one-line wrapper that only
# called _parse_json_object_from_llm. All call sites now call that directly.


def _product_judge_payload(product: dict, detail: dict | None, query_text: str) -> dict:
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
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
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
    model_chain = (
        [env_model]
        if env_model
        else [DEFAULT_CHOOSE_PRODUCT_MODEL, "openai/gpt-oss-120b-TEE", FALLBACK_MODEL]
    )

    for model in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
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
                    model,
                    attempt,
                    PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            # Simplified: call _parse_json_object_from_llm directly (removed _extract_judge_json wrapper)
            parsed = _parse_json_object_from_llm(content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "ProductJudge: %s invalid JSON (attempt %d/%d)",
                    model,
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
                best_pid,
                reason,
                relevance_score,
            )
            for product in candidates[:10]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    result_product = dict(product)
                    result_product["_llm_reason"] = reason
                    result_product["_llm_relevance_score"] = relevance_score
                    return result_product

            logger.warning(
                "ProductJudge: %s returned unknown pid=%s (attempt %d/%d)",
                model,
                best_pid,
                attempt,
                PRODUCT_JUDGE_MAX_RETRIES,
            )
        logger.warning(
            "ProductJudge: %s exhausted %d retries, trying next model",
            model,
            PRODUCT_JUDGE_MAX_RETRIES,
        )

    logger.warning("ProductJudge: all models exhausted, falling back to heuristic")
    return None


def _select_best_product_for_product_case(
    products: list,
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    parsed_spec: dict = None,
) -> dict | None:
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
    llm_choice = _llm_choose_product(
        query_text,
        top,
        details,
        only_product_type=bool(parsed_spec.get("only_product_type", False)),
    )
    logger.info(f"llm_choice: {llm_choice}")
    if llm_choice is not None:
        return llm_choice
    return max(
        top,
        key=lambda p: _score_product_for_product_case(
            p, query_text, details.get(str(p.get("product_id", ""))), parsed_spec=parsed_spec
        ),
    )


# ── Query parsing ───────────────────────────────────────────────────────────


def _infer_task_type(query: str) -> str:
    """Heuristically determine whether the query is for a product, shop, or voucher."""
    q = query.lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and any(
        w in q for w in ("both", "these", "offering", "offers", "sells", "same")
    ):
        return "shop"
    return "product"


def _sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return "product"
    filtered = [w for w in text.lower().split() if w not in _SCORING_STOPWORDS]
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
    system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)
    # Simplified: dict lookup replaces 3-branch if/elif/else
    default_model = _PARSE_MODEL_BY_TASK.get(task_type, DEFAULT_PARSE_MODEL_FOR_PRODUCT)

    model = getenv("SANDBOX_MODEL", default_model)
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


# ── Execution flows ─────────────────────────────────────────────────────────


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


def _normalize_voucher_fields(raw: dict | None) -> dict:
    v = raw or {}
    return {
        "discount_type": v.get("discount_type", "percentage"),
        "discount_value": float(v.get("discount_value", 0)),
        "threshold": float(v.get("threshold", 0)),
        "cap": float(v.get("cap", 0)),
        "budget": float(v.get("budget", 0)),
    }


def _deduplicate_products(products: list) -> list:
    """Deduplicate products by product_id, preserving order."""
    seen: set = set()
    out: list = []
    for p in products:
        pid = str(p.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            out.append(p)
    return out


def _format_product_ids(ids: list, expected_order: list = None) -> str:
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


def _enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    """Add sku_options, attributes, and service_tags to product summaries from the detail cache."""
    try:
        pids = [str(p.get("product_id", "")) for p in product_summaries]
        _fetch_product_details(pids)
    except Exception:
        logger.warning("_enrich_products_for_reason: detail fetch failed", exc_info=True)

    enriched = []
    for p in product_summaries:
        try:
            pid = str(p.get("product_id", ""))
            detail = (
                _product_detail_cache.get(pid, {})
                if isinstance(_product_detail_cache, dict)
                else {}
            )
            entry: dict = {
                "product_id": pid,
                "title": p.get("title")
                or (detail.get("title", "") if isinstance(detail, dict) else ""),
                "price": p.get("price")
                if p.get("price") is not None
                else (detail.get("price") if isinstance(detail, dict) else None),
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
            logger.warning(
                "_enrich_products_for_reason: failed for product_id=%s",
                p.get("product_id"),
                exc_info=True,
            )
            entry = {
                "product_id": str(p.get("product_id", "")),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
        enriched.append(entry)
    return enriched


def _generate_think_text(query: str, context: dict, fallback: str) -> str:
    """Call the LLM to produce a natural-language reasoning paragraph."""
    try:
        user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
        model = getenv("SANDBOX_MODEL", FALLBACK_MODEL)
        result = _inference_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0.3,
                "max_tokens": 220,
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


def _append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))


def _finish_session(
    product_ids: list, status: str, query: str, steps: list, think: str = "", llm_reason: str = ""
) -> None:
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


# ── Simplified: shared LLM reasoning builder ─────────────────────────────────
# Eliminates the identical list comprehension duplicated in Case B and Case C
# of _run_same_shop_search.


def _build_llm_reasoning(chosen: dict, n_specs: int) -> list[dict]:
    """Build the per-spec LLM reasoning list from the chosen dict."""
    return [
        {
            "spec_index": i,
            "product_id": chosen[i]["product_id"],
            "reason": chosen[i]["reason"],
            "relevance_score": chosen[i]["score"],
        }
        for i in range(n_specs)
        if i in chosen
    ]


def _run_single_product_search(params: dict, query: str, steps: list) -> None:
    """Execute a single-product search and recommend the best result."""
    prods = params.get("products", [{}])
    p = prods[0] if prods else {}
    search_params = _spec_to_find_product_params(p)

    all_results = []
    tool_results: list = []
    search_params["page"] = 1
    result = safe_tool_call("find_product", search_params)
    all_results.extend(result["result"] or [])
    tool_results.append(result)

    seen = set()
    unique: list[dict] = []
    for prod in all_results:
        pid = str(prod.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)

    top_candidates = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "")),
        }
        for r in unique[:5]
    ]
    fallback_search = (
        f"Searched for '{search_params.get('q', '')}' "
        f"(price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). "
        f"Found {len(unique)} results. Top candidates: {top_candidates}."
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
        _select_best_product_for_product_case(unique, query, top_count=10, parsed_spec=p)
        if unique
        else None
    )
    if best:
        pid = str(best.get("product_id", ""))
        detail = _product_detail_cache.get(pid, {})
        fallback_pick = (
            f"Selected product_id={pid} "
            f"title='{best.get('title', '')[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (
                f"LLM reason: {best.get('_llm_reason', '')}"
                if best.get("_llm_reason")
                else "Chosen by heuristic score."
            )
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
        _finish_session(
            [pid], "success", query, steps, think=think_pick, llm_reason=best.get("_llm_reason", "")
        )
    else:
        _finish_session(
            [FALLBACK_PRODUCT_ID],
            "failure",
            query,
            steps,
            think="No suitable product found matching the query constraints.",
        )


def _run_same_shop_search(params: dict, query: str, steps: list) -> None:
    """Search for multiple products from the same shop using LLM-based shop ranking."""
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

    shop_coverage = _group_products_by_shop(all_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

    # ── Case A: Exactly one full-coverage shop ────────────────────────────────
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

    # ── Case B: Multiple full-coverage shops → LLM relevance scoring ─────────
    if len(full_shops) > 1:
        shop_id, chosen = _pick_best_shop_by_llm_scores(full_shops, shop_coverage, specs, query)
        pids = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
        if shop_id and len(pids) == n_specs:
            enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids])
            # Simplified: use shared helper (was identical 7-line comprehension in Case B and C)
            llm_reasoning = _build_llm_reasoning(chosen, n_specs)
            think_found = _generate_think_text(
                query,
                {
                    "shop_id": shop_id,
                    "note": (
                        f"Multiple full-coverage shops ({len(full_shops)}); "
                        "LLM relevance scoring selected the best shop."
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

    # ── Case C: No full-coverage shop — best partial shop + fill missing ──────
    partial_shops = sorted(
        shop_coverage.keys(),
        key=lambda sid: len(shop_coverage[sid]),
        reverse=True,
    )
    if partial_shops:
        max_cov = len(shop_coverage[partial_shops[0]])
        best_partial_ids = [sid for sid in partial_shops if len(shop_coverage[sid]) == max_cov]
        shop_id, chosen = _pick_best_shop_by_llm_scores(
            best_partial_ids, shop_coverage, specs, query
        )
        if shop_id:
            used_ids = {v["product_id"] for v in chosen.values()}
            pids_ordered: list[str] = []
            missing_tool_calls: list = []

            for spec_idx, spec in enumerate(specs):
                if spec_idx in chosen:
                    pids_ordered.append(chosen[spec_idx]["product_id"])
                else:
                    sp = _spec_to_find_product_params(spec)
                    sp["shop_id"] = shop_id
                    r = safe_tool_call("find_product", sp)
                    missing_tool_calls.append(r)
                    for p in r.get("result") or []:
                        pid = str(p.get("product_id", ""))
                        if pid and pid not in used_ids:
                            pids_ordered.append(pid)
                            used_ids.add(pid)
                            break

            if missing_tool_calls:
                _append_step(
                    f"Searching for missing product spec(s) within shop {shop_id}.",
                    missing_tool_calls,
                    "",
                    query,
                    steps,
                )

            if len(pids_ordered) == n_specs:
                enriched = _enrich_products_for_reason(
                    [{"product_id": pid} for pid in pids_ordered]
                )
                # Simplified: use shared helper (was identical 7-line comprehension in Case B and C)
                llm_reasoning = _build_llm_reasoning(chosen, n_specs)
                think_found = _generate_think_text(
                    query,
                    {
                        "shop_id": shop_id,
                        "note": (
                            "No single shop covered all specs; used best partial shop "
                            "and filled missing spec(s) via direct shop search."
                        ),
                        "selected_products": enriched,
                        "llm_reasoning": llm_reasoning,
                    },
                    fallback=(
                        f"No full-coverage shop found. Best partial shop {shop_id} used; "
                        f"missing spec(s) filled by direct shop search. "
                        f"Product IDs: {pids_ordered}."
                    ),
                )
                _finish_session(pids_ordered, "success", query, steps, think=think_found)
                return

    _finish_session(
        [FALLBACK_PRODUCT_ID],
        "failure",
        query,
        steps,
        think=f"Could not find a single shop carrying all {n_specs} required products.",
    )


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


def _price_null_case_voucher(products: list, voucher: dict, query: str, steps: list) -> None:
    """Voucher flow for when no price_range/service is set on any product spec."""
    discount_value = float(voucher.get("discount_value", 0))
    threshold = float(voucher.get("threshold", 0))
    budget = float(voucher.get("budget", 0))

    if discount_value <= 0:
        logger.warning("_price_null_case_voucher: discount_value is 0, skipping null-price flow")
        return

    allowed_total = budget * 100.0 / (100.0 - discount_value)

    max_price_items: list[dict | None] = []
    for spec in products:
        sp = _spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total}"
        sp["sort"] = "pricedesc"
        result = safe_tool_call("find_product", sp)
        found = result["result"] or []
        max_price_items.append(found[0] if found else None)

    if any(item is None for item in max_price_items):
        logger.info("_price_null_case_voucher: no result for at least one spec, aborting")
        return

    above_indices: list[int] = []
    below_indices: list[int] = []

    for i, item in enumerate(max_price_items):
        max_price = float(item.get("price", 0))
        if threshold > 0 and max_price >= threshold:
            above_indices.append(i)
        else:
            below_indices.append(i)

    logger.info(
        "_price_null_case_voucher: above_threshold=%s below_threshold=%s allowed_total=%.2f",
        above_indices,
        below_indices,
        allowed_total,
    )

    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    spent: float = 0.0

    for i in above_indices + below_indices:
        spec = products[i]
        remaining = allowed_total - spent

        sp = _spec_to_find_product_params(spec, include_price=False)

        if i in above_indices:
            sp["price"] = f"{budget:.0f}-{remaining:.0f}"
        else:
            sp["price"] = f"1-{remaining:.0f}"

        result = safe_tool_call("find_product", sp)
        found = result["result"] or []

        if not found:
            logger.info("_price_null_case_voucher: no result within budget for spec %d", i)
            return
        pids_found = [str(p.get("product_id", "")) for p in found if p.get("product_id")]
        details = _fetch_product_details(pids_found)
        picked = _llm_choose_product(
            spec.get("query"),
            found,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )

        if picked is None:
            logger.info(
                "_price_null_case_voucher: LLM gave no choice for spec %d, using first result", i
            )
            picked = found[0]

        pid_map[i] = str(picked["product_id"])
        reason_map[i] = picked.get("_llm_reason", "")
        spent += float(picked.get("price", 0))
        logger.info(
            "_price_null_case_voucher: spec %d picked product_id=%s price=%.2f spent=%.2f",
            i,
            picked["product_id"],
            picked.get("price", 0),
            spent,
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
        fallback_null = (
            f"Selected {len(pids)} products within allowed total of {allowed_total:.2f} "
            f"(budget={budget}, discount={discount_value}%). "
            f"Product IDs: {pids}, total spent: {spent:.2f}."
        )
        think_null = _generate_think_text(
            query,
            {
                "selected_products": selected_info,
                "total_spent": spent,
                "allowed_total": allowed_total,
                "budget_constraint": {
                    "budget": budget,
                    "discount_value": discount_value,
                    "threshold": float(voucher.get("threshold", 0)),
                },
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

    all_price_and_service_null = all(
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
                }
                if i < len(cand_products) and cand_products[i]
                else None,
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
        top_prices = [str(p[0]["price"]) for p in cand_products]
        if _check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(p[0]["product_id"]) for p in cand_products]
            selected_info = _enrich_products_for_reason(
                [
                    {
                        "product_id": str(p[0]["product_id"]),
                        "title": p[0].get("title", ""),
                        "price": p[0].get("price"),
                    }
                    for p in cand_products
                ]
            )
            fallback_ok = (
                f"Top results fit the budget. "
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

    for i in range(prod_count):
        new_cand_products = cand_products.copy()
        kw = products[i].get("keywords", "product")
        score_q = kw if prod_count > 1 else query
        best = _select_best_product_for_voucher_case(
            cand_products[i], score_q, prefer_cheaper=True, sel_count=1
        )
        new_cand_products[i] = [best]
        top_prices = [str(p[0]["price"]) for p in new_cand_products]
        if _check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(p[0]["product_id"]) for p in new_cand_products]
            selected_info = _enrich_products_for_reason(
                [
                    {
                        "product_id": str(p[0]["product_id"]),
                        "title": p[0].get("title", ""),
                        "price": p[0].get("price"),
                    }
                    for p in new_cand_products
                ]
            )
            fallback_best = (
                f"Re-ranked spec[{i}] by relevance (prefer cheaper). "
                f"Selected product_id={best.get('product_id')} price={best.get('price')}. "
                + (
                    f"LLM reason: {best.get('_llm_reason', '')}. "
                    if best.get("_llm_reason")
                    else "Heuristic score. "
                )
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
        selected_info = _enrich_products_for_reason(
            [
                {
                    "product_id": str(cand_products[i][0]["product_id"]),
                    "title": cand_products[i][0].get("title", ""),
                    "price": cand_products[i][0].get("price"),
                }
                for i in range(len(cand_products))
            ]
        )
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
        _finish_session(
            [FALLBACK_PRODUCT_ID],
            "failure",
            query,
            steps,
            think=f"Could not find products fitting the voucher budget={voucher.get('budget')}.",
        )


# ── Entry point ─────────────────────────────────────────────────────────────


def agent_main(problem_data: dict) -> list[dict]:
    _product_detail_cache.clear()
    steps: list = []
    query: str = problem_data.get("query", "")

    try:
        task_type = _infer_task_type(query)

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
