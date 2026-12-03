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
MAX_SHOPS_WIDE_QUERY = 6
MAX_SHOPS_FOR_TWO_OR_FEWER_SPECS = 8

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

DEFAULT_PARSE_MODEL_FOR_PRODUCT = "deepseek-ai/DeepSeek-V3.1-Terminus-TEE"
DEFAULT_PARSE_MODEL_FOR_SHOP = "deepseek-ai/DeepSeek-V3.1-TEE"
DEFAULT_PARSE_MODEL_FOR_VOUCHER = "deepseek-ai/DeepSeek-V3.1-TEE"
DEFAULT_CHOOSE_PRODUCT_MODEL = "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE"
FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"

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
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + size + use(strict in order of appearance). 3-6 words, Drop any trailing term whose primary function is to attach, hold, or secure items together, when it appears after the core product name. Clean up the keywords by removing "fastener" / "clamp" / "clasp" / "holder" / or similar words.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
JSON only:"""


_SHOP_PROMPT = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null}]}
- keywords: product type + brand + material + color + use. 3-6 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms.
- price_range: "100-500", "100-", "0-500". null if none.
- service: LazMall=official, free shipping=freeShipping, COD=COD, flash sale=flashsale. null if none.
- Same store must sell MULTIPLE differents (numbered First/Second/Also)
- Multi-product: one entry per product, preserve order.
JSON only:"""

_VOUCHER_PROMPT = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user's maximum budget" }, "is_shop_voucher":bool}
- keywords: product type + brand + material + color + use. 3-6 words, include qualifying terms that are explicitly mentioned in the query, but MUST never include service related terms and secondary keywords.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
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
1. Prefer explicit structured evidence in attributes and sku_options.
2. Compatibility/model, material, function, theme, brand, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.
5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.

Return JSON only:
{"best_product_id":"...","reason":"short reason"}"""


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
    "any",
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
    "only",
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

_COLOR_TERMS = {
    "red",
    "blue",
    "green",
    "yellow",
    "black",
    "white",
    "pink",
    "purple",
    "orange",
    "grey",
    "gray",
    "brown",
    "gold",
    "silver",
    "beige",
    "navy",
    "maroon",
    "teal",
    "coral",
    "cream",
    "ivory",
    "khaki",
    "lavender",
    "magenta",
    "olive",
    "rose",
    "tan",
    "turquoise",
    "violet",
}


def _strip_color_keywords(kw: str) -> str:
    """Remove color terms from keywords to broaden title-based search."""
    words = kw.split()
    stripped = [w for w in words if w.lower() not in _COLOR_TERMS]
    return " ".join(stripped) if stripped else kw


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


def _parse_product_queries(
    product_queries: Any,
) -> tuple[list[SearchSpec] | None, dict | None, str, str | None]:
    """Parse JSON list of search specs; trailing dict may carry _original_query for scoring."""
    try:
        specs = json.loads(product_queries) if isinstance(product_queries, str) else product_queries
    except json.JSONDecodeError:
        return None, "", "Invalid JSON"

    if not specs or not isinstance(specs, list):
        return None, "", "Need non-empty list"

    voucher = {}
    if isinstance(specs[-1], dict) and specs[-1].get("voucher"):
        voucher = json.loads(specs.pop()["voucher"]) or {}

    original_query = ""
    if isinstance(specs[-1], dict) and specs[-1].get("_original_query"):
        original_query = specs.pop()["_original_query"]

    return specs, voucher, original_query, None


def _collect_broad_shop_results(
    specs: Sequence[SearchSpec], *, omit_service_from_api: bool = False
) -> list[list[Product]]:
    """One result list per spec index (parallel broad searches for same-shop discovery)."""
    return [
        _search_products_for_spec(spec, omit_service_from_api=omit_service_from_api)
        for spec in specs
    ]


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


def _product_matches_services(product: Product, service_spec: str | None) -> bool:
    """True if product's service tags include every comma-separated requirement (e.g. official,COD)."""
    if not service_spec:
        return True
    required = [part.strip() for part in str(service_spec).split(",") if part.strip()]
    if not required:
        return True
    offered = product.get("service") or []
    if not isinstance(offered, list):
        offered = []
    return all(req in offered for req in required)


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


def _filter_products_by_spec_services(
    products: Sequence[Product], spec: SearchSpec
) -> list[Product]:
    service_spec = spec.get("service")
    if not service_spec:
        return list(products)
    return [product for product in products if _product_matches_services(product, service_spec)]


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


def _score_product_relevance(
    product: Product,
    query_text: str,
    detail: Product | None = None,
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


def _score_shop_coverage(
    shop_id: str,
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: Sequence[SearchSpec],
    original_query: str,
) -> tuple[int, float]:
    """Rank shops: sum of best per-spec relevance (prefer service-filtered pool when available)."""
    coverage = shop_coverage[shop_id]
    total_score = 0.0
    for index, products in coverage.items():
        query_text = original_query or specs[index].get("q", "")
        filtered = _filter_products_by_spec_services(products, specs[index])
        # If API omitted service, unfiltered products may include wrong tags—still use for ranking.
        pool = filtered or products
        total_score += max(
            (_score_product_relevance(product, query_text) for product in pool),
            default=0,
        )
    return len(coverage), total_score


def _pick_products_for_shop(
    shop_id: str,
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: Sequence[SearchSpec],
    original_query: str,
    *,
    broad_omit_service: bool,
) -> list[Product] | None:
    """For one shop, pick one product per spec; enforce service tags; avoid duplicate product_ids."""
    selected_products: list[Product] = []
    used_ids: set[str] = set()
    coverage = shop_coverage.get(shop_id, {})
    for index, spec in enumerate(specs):
        query_text = spec.get("q", "")
        score_query = original_query or query_text
        products = list(coverage.get(index) or [])
        if spec.get("service"):
            products = _filter_products_by_spec_services(products, spec)

        if not products:
            products = _search_products_for_spec(
                spec,
                shop_id=shop_id,
                omit_service_from_api=broad_omit_service,
            )
            products = _filter_products_by_spec_services(products, spec)
        if not products:
            products = _search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
            products = _filter_products_by_spec_services(products, spec)
        logger.info(f"==============Products: {products}=======================")
        best_product = _select_best_product(
            products,
            query_text or score_query,
            prefer_cheaper=False,
            exclude_ids=used_ids,
        )
        if not best_product:
            return None
        logger.info(f"==============Best Product: {best_product}=======================")
        selected_products.append(best_product)
        product_id = str(best_product.get("product_id", ""))
        if product_id:
            used_ids.add(product_id)
    return selected_products


def _serialize_products(products: Sequence[Product]) -> list[dict[str, Any]]:
    return [
        {
            "product_id": product.get("product_id"),
            "title": product.get("title", ""),
            "price": product.get("price"),
            "shop_id": product.get("shop_id"),
        }
        for product in products
    ]


@Tool
def find_products_in_same_shop(product_queries: str) -> dict[str, Any]:
    """Find multiple products from the SAME shop.

    Tries strict API service filters first, then omits service from search params and filters
    by product-level service tags—so LazMall+COD style constraints can still match one store.
    """
    specs, voucher_info, original_query, error = _parse_product_queries(product_queries)
    if error:
        logger.info("find_products_in_same_shop: parse error: %s", error)
        return {"found": False, "error": error}
    if specs is None:
        return {"found": False, "error": "Need non-empty list"}

    n_specs = len(specs)
    max_shops = MAX_SHOPS_FOR_TWO_OR_FEWER_SPECS if n_specs <= 2 else MAX_SHOPS_WIDE_QUERY
    shops_tried_total = 0

    broad_omit_service = False
    broad_results = _collect_broad_shop_results(specs, omit_service_from_api=broad_omit_service)
    if not any(broad_results):
        logger.debug(
            "same_shop phase omit_service_from_api=%s: no broad results",
            broad_omit_service,
        )

    shop_coverage = _group_products_by_shop(broad_results)
    candidate_shop_ids = sorted(
        shop_coverage,
        key=lambda sid: _score_shop_coverage(sid, shop_coverage, specs, original_query),
        reverse=True,
    )
    logger.debug(
        "same_shop phase omit_service_from_api=%s: %d candidate shops, max_shops=%d",
        broad_omit_service,
        len(candidate_shop_ids),
        max_shops,
    )

    for shops_tried, shop_id in enumerate(candidate_shop_ids[:max_shops], start=1):
        shops_tried_total = shops_tried
        picked = _pick_products_for_shop(
            shop_id,
            shop_coverage,
            specs,
            original_query,
            broad_omit_service=broad_omit_service,
        )
        if picked is not None and len(picked) == n_specs:
            return {
                "found": True,
                "shop_id": shop_id,
                "products": _serialize_products(picked),
                "shops_tried": shops_tried,
            }

    return {
        "found": False,
        "error": f"No shop has all {n_specs} products",
        "shops_tried": min(shops_tried_total, max_shops),
    }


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
    """Score how well a product matches a query for the single-product task.

    Mirrors the evaluation criteria (rule_score_reward) which checks:
    title similarity, price range, service flags, sku_options, and attributes.
    Products violating hard constraints (price, service) are penalised so that
    candidates satisfying all constraints are ranked above those that do not.
    """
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

    # ── Title word matching ──────────────────────────────────────────────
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
                # if "brand" in k_lower or "make" in k_lower:
                #     brand_values.add(v_str)
                #     brand_values.update(v_str.split())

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


def _extract_judge_json(content: str) -> dict | None:
    """Extract a JSON object from an LLM response, tolerant of code fences."""
    return _parse_json_object_from_llm(content)


def _product_judge_payload(
    product: dict, detail: dict | None, score: float, query_text: str
) -> dict:
    """Build a compact per-candidate payload for the product judge LLM.

    Ranks SKU options by query-word overlap so the most relevant variants
    appear first, and truncates to 8 to keep the prompt focused.
    """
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
        "heuristic_score": score,
    }


def _llm_choose_tied_product(
    query_text: str,
    tied_candidates: list,
    details: dict[str, dict],
) -> dict | None:
    if len(tied_candidates) < 2:
        return tied_candidates[0][0] if tied_candidates else None

    payload = {
        "request": query_text,
        "candidates": [
            _product_judge_payload(p, details.get(str(p.get("product_id", ""))), s, query_text)
            for p, s in tied_candidates[:5]
        ],
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [DEFAULT_CHOOSE_PRODUCT_MODEL, FALLBACK_MODEL]

    for model in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
                    "temperature": 0,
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
            parsed = _extract_judge_json(content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "ProductJudge: %s invalid JSON (attempt %d/%d)",
                    model,
                    attempt,
                    PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            best_pid = str(parsed.get("best_product_id", "")).strip()
            for product, _score in tied_candidates[:5]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    return product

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

    def _final_score(p: dict) -> float:
        s = _score_product_for_product_case(
            p,
            query_text,
            details.get(str(p.get("product_id", ""))),
            parsed_spec=parsed_spec,
        )
        if prefer_cheaper:
            s -= (p.get("price", 0) or 0) / 100_000
        return s

    scored = [(p, _final_score(p)) for p in top]
    logger.info(f"scored: {[(p.get('product_id', ''), s) for p, s in scored]}")
    if not scored:
        return None

    best_score = max(s for _, s in scored)

    tied = [(p, s) for p, s in scored if s == best_score]

    if len(tied) >= 2:
        llm_choice = _llm_choose_tied_product(query_text, tied, details)
        logger.info(f"llm_choice: {llm_choice}")
        if llm_choice is not None:
            return llm_choice

    return tied[0][0]


# ── Query parsing ───────────────────────────────────────────────────────────


def _infer_task_type(query: str) -> str:
    """Heuristically determine whether the query is for a product, shop, or voucher."""
    q = query.lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and any(w in q for w in ("both", "these", "offering", "sells", "same")):
        return "shop"
    return "product"


def _sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return "product"
    filtered = [
        w
        # for w in re.findall(r"\b\w+\b", str(text).lower())
        # if w not in _SCORING_STOPWORDS and len(w) > 1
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
    system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)
    if task_type == "product":
        default_model = DEFAULT_PARSE_MODEL_FOR_PRODUCT
    elif task_type == "shop":
        default_model = DEFAULT_PARSE_MODEL_FOR_SHOP
    else:
        default_model = DEFAULT_PARSE_MODEL_FOR_VOUCHER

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
    params: dict[str, Any] = {"q": product.get("keywords", "product")}
    if include_price and product.get("price_range"):
        params["price"] = product["price_range"]
    if product.get("service"):
        params["service"] = product["service"]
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


def _append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))


def _finish_session(product_ids: list, status: str, query: str, steps: list) -> None:
    """Always recommend before terminating the session."""
    rec = safe_tool_call(
        "recommend_product",
        {"product_ids": _format_product_ids(product_ids)},
    )
    term = safe_tool_call("terminate", {"status": status})
    _append_step("Done.", [rec, term], "Done.", query, steps)


def _run_single_product_search(params: dict, query: str, steps: list) -> None:
    """Execute a single-product search and recommend the best result."""
    prods = params.get("products", [{}])
    p = prods[0] if prods else {}
    search_params = _spec_to_find_product_params(p)

    all_results = []
    tool_results: list = []
    # Secondary search (optional): _strip_color_keywords(p.get("keywords", "product"))
    for page in range(1, 2):
        search_params["page"] = page
        result = safe_tool_call("find_product", search_params)
        all_results.extend(result["result"] or [])
        tool_results.append(result)

    _append_step("Processing.", tool_results, "", query, steps)

    seen = set()
    unique: list[dict] = []
    for prod in all_results:
        pid = str(prod.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)

    best = (
        _select_best_product_for_product_case(unique, query, top_count=50, parsed_spec=p)
        if unique
        else None
    )
    if best:
        _finish_session([str(best["product_id"])], "success", query, steps)
    else:
        _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps)


def _run_same_shop_search(params: dict, query: str, steps: list) -> None:
    """Search for multiple products from the same shop and recommend them."""
    specs = params.get("products", [])
    queries = [_spec_to_find_product_params(p) for p in specs]
    if not queries:
        queries = [{"q": "product"}]
    queries.append({"_original_query": query})

    result = safe_tool_call(
        "find_products_in_same_shop",
        {"product_queries": json.dumps(queries)},
    )
    _append_step("Processing.", [result], "", query, steps)

    shop_result = result["result"]
    pids = []
    if isinstance(shop_result, dict) and shop_result.get("found"):
        # Trust the initial same-shop result — it already picked the best per spec
        pids = [str(p["product_id"]) for p in shop_result["products"]]
    else:
        # Fallback: collect candidates from individual searches, group by shop,
        # and find the best same-shop combination
        pids = _fallback_same_shop_search(specs, query, steps)

    if pids:
        _finish_session(pids, "success", query, steps)
    else:
        _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps)


def _expand_and_assign_shop_candidates(
    specs: list, initial_products: list, shop_id: str, query: str, steps: list
) -> list:
    """Expand candidates within a shop and use optimal assignment to pick the best."""
    n_specs = len(specs)
    if not initial_products or not shop_id:
        return [str(p["product_id"]) for p in initial_products] if initial_products else []

    # Collect candidates per spec: start with initial product, then search for more
    per_spec_candidates: list[list[Product]] = [[] for _ in range(n_specs)]
    all_candidate_pids: set = set()
    tool_calls = []

    for i, prod in enumerate(initial_products):
        if i >= n_specs:
            break
        pid = str(prod.get("product_id", ""))
        per_spec_candidates[i].append(prod)
        if pid:
            all_candidate_pids.add(pid)

    # Search within shop for more candidates per spec
    for i, spec in enumerate(specs):
        sq = spec.get("keywords") or spec.get("q") or ""
        if not sq:
            continue
        try:
            params: dict[str, Any] = {"q": sq, "shop_id": shop_id}
            if spec.get("price_range"):
                params["price"] = spec["price_range"]
            if spec.get("service"):
                params["service"] = spec["service"]
            r = safe_tool_call("find_product", params)
            tool_calls.append(r)
            for hit in r.get("result") or []:
                hit_pid = str(hit.get("product_id", ""))
                if hit_pid and hit_pid not in all_candidate_pids:
                    per_spec_candidates[i].append(hit)
                    all_candidate_pids.add(hit_pid)
            # Retry without filters if few results
            if len(per_spec_candidates[i]) < 3 and (spec.get("price_range") or spec.get("service")):
                r2 = safe_tool_call("find_product", {"q": sq, "shop_id": shop_id})
                tool_calls.append(r2)
                for hit in r2.get("result") or []:
                    hit_pid = str(hit.get("product_id", ""))
                    if hit_pid and hit_pid not in all_candidate_pids:
                        per_spec_candidates[i].append(hit)
                        all_candidate_pids.add(hit_pid)
        except Exception:
            logger.exception("_expand_and_assign: search failed for spec %d", i)

    if tool_calls:
        _append_step("Expanding candidates.", tool_calls, "", query, steps)

    # Cross-pollinate: all candidates from this shop can match any spec
    all_shop_products: list[Product] = []
    seen = set()
    for cands in per_spec_candidates:
        for p in cands:
            pid = str(p.get("product_id", ""))
            if pid and pid not in seen:
                seen.add(pid)
                all_shop_products.append(p)

    # Fetch details for all candidates
    detail_pids = [str(p.get("product_id", "")) for p in all_shop_products if p.get("product_id")]
    details = _fetch_product_details(detail_pids[:30])

    # Build per-spec candidate lists with cross-pollinated products
    for i in range(n_specs):
        existing_pids = {str(p.get("product_id", "")) for p in per_spec_candidates[i]}
        for p in all_shop_products:
            pid = str(p.get("product_id", ""))
            if pid not in existing_pids:
                per_spec_candidates[i].append(p)
                existing_pids.add(pid)

    # Optimal assignment: find the best unique product per spec
    return _optimal_assign_shop(per_spec_candidates, specs, query, details)


def _optimal_assign_shop(
    per_spec_candidates: list[list[Product]],
    specs: list,
    query: str,
    details: dict,
) -> list:
    """Assign one product per spec to maximize total score, no duplicates."""
    n = len(per_spec_candidates)
    if n == 0:
        return []

    # Build scored candidate lists per spec
    item_cands: list[list[tuple]] = []
    for i in range(n):
        sq = specs[i].get("keywords") or specs[i].get("q") or query
        scored = []
        for c in per_spec_candidates[i][:12]:
            pid = str(c.get("product_id", ""))
            if pid:
                detail = details.get(pid)
                sc = _score_product_relevance(c, sq, detail)
                scored.append((pid, sc))
        scored.sort(key=lambda x: -x[1])
        item_cands.append(scored)

    if n <= 5:
        # Exhaustive search for small n
        best_assignment = None
        best_total = -1e9

        def _search(item_idx, used, current, total):
            nonlocal best_assignment, best_total
            if item_idx == n:
                if total > best_total:
                    best_total = total
                    best_assignment = list(current)
                return
            for pid, sc in item_cands[item_idx]:
                if pid not in used:
                    used.add(pid)
                    current.append(pid)
                    _search(item_idx + 1, used, current, total + sc)
                    current.pop()
                    used.discard(pid)
            # Fallback: skip if no candidate available
            if not any(pid not in used for pid, _ in item_cands[item_idx]):
                current.append("")
                _search(item_idx + 1, used, current, total - 100)
                current.pop()

        _search(0, set(), [], 0.0)
        if best_assignment and all(best_assignment):
            return best_assignment

    # Greedy fallback
    used: set = set()
    result = []
    for scored in item_cands:
        picked = ""
        for pid, _sc in scored:
            if pid not in used:
                picked = pid
                used.add(pid)
                break
        result.append(picked)
    return [p for p in result if p]


def _fallback_same_shop_search(specs: list, query: str, steps: list) -> list:
    """When find_products_in_same_shop fails, collect individual results and find same-shop combo."""
    all_broad_results: list[list[Product]] = []
    tool_calls = []

    for spec in specs:
        sp = _spec_to_find_product_params(spec)
        try:
            hits = []
            seen: set = set()
            # Search multiple pages and variants to maximize shop coverage
            for page in range(1, 3):
                sp_page = dict(sp)
                sp_page["page"] = page
                r = safe_tool_call("find_product", sp_page)
                tool_calls.append(r)
                for h in r.get("result") or []:
                    pid = str(h.get("product_id", ""))
                    if pid and pid not in seen:
                        hits.append(h)
                        seen.add(pid)
            # Also search without service/price filters to widen results
            if len(hits) < 10 and (spec.get("service") or spec.get("price_range")):
                kw = spec.get("keywords") or spec.get("q") or "product"
                r2 = safe_tool_call("find_product", {"q": kw})
                tool_calls.append(r2)
                for h in r2.get("result") or []:
                    pid = str(h.get("product_id", ""))
                    if pid and pid not in seen:
                        hits.append(h)
                        seen.add(pid)
            all_broad_results.append(hits)
        except Exception:
            logger.exception("_fallback_same_shop_search: search failed for spec %s", spec)
            all_broad_results.append([])

    if tool_calls:
        _append_step("Processing.", tool_calls, "", query, steps)

    # Group by shop and try to find one shop that covers all specs
    shop_coverage = _group_products_by_shop(all_broad_results)
    n_specs = len(specs)

    # Sort shops by coverage count, then relevance
    candidate_shop_ids = sorted(
        shop_coverage,
        key=lambda sid: _score_shop_coverage(sid, shop_coverage, specs, query),
        reverse=True,
    )

    for shop_id in candidate_shop_ids[:10]:
        picked = _pick_products_for_shop(
            shop_id,
            shop_coverage,
            specs,
            query,
            broad_omit_service=True,
        )
        if picked is not None and len(picked) == n_specs:
            return _expand_and_assign_shop_candidates(
                specs,
                picked,
                shop_id,
                query,
                steps,
            )

    # Last resort: pick best individual products (may be from different shops)
    pids = []
    for i, _spec in enumerate(specs):
        products = all_broad_results[i] if i < len(all_broad_results) else []
        if products:
            best = _select_best_product(products, query, prefer_cheaper=True)
            if best:
                pids.append(str(best["product_id"]))
    return pids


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


def _run_voucher_search(params: dict, query: str, steps: list) -> None:
    """Execute a voucher/budget search, delegating to same-shop flow when appropriate."""
    is_shop = params.get("is_shop_voucher", False) or "same shop" in query.lower()
    products = params.get("products", [])

    if is_shop and len(products) > 1:
        _run_same_shop_search(params, query, steps)
        return

    voucher = _normalize_voucher_fields(params.get("voucher"))

    cand_products = []
    for _idx, p in enumerate(products):
        sp = _spec_to_find_product_params(p, include_price=False)
        result = safe_tool_call("find_product", sp)
        found = result["result"] or []
        if not found:
            break
        cand_products.append(found)

    prod_count = len(products)

    if len(cand_products) == prod_count:
        top_prices = [str(p[0]["price"]) for p in cand_products]
        if _check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(p[0]["product_id"]) for p in cand_products]
            _finish_session(pids, "success", query, steps)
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
            _finish_session(pids, "success", query, steps)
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
        _finish_session(pids, "success", query, steps)
    else:
        _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps)


# ── Entry point ─────────────────────────────────────────────────────────────


def agent_main(problem_data: dict) -> list[dict]:
    _product_detail_cache.clear()
    steps: list = []
    query: str = problem_data.get("query", "")

    try:
        task_type = _infer_task_type(query)

        params = _extract_query_params_llm(query, task_type)
        logger.info(f"agent_main -> params: {params}")
        _append_step("Processing.", [], "", query, steps)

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
