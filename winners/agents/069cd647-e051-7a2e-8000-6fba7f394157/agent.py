import json
import logging
import re
from collections import defaultdict
from os import getenv
from typing import Any, Iterable, Optional, Sequence
from urllib.parse import quote_plus

from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Product = dict[str, Any]
SearchSpec = dict[str, Any]

DEFAULT_MODEL = "XiaomiMiMo/MiMo-V2-Flash-TEE"
DEFAULT_PRODUCT_QUERY = "product"
MAX_DETAIL_LOOKUP_PRODUCTS = 10
TOP_CANDIDATE_COUNT = 10
DEFAULT_SHOP_LIMIT = 5
MULTI_PRODUCT_SHOP_LIMIT = 3

_inference_client = ProxyClient(timeout=30, max_retries=3)
_search_client = ProxyClient(timeout=15, max_retries=1)

_PRODUCT_TEXT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    re.I,
)
_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)
_QUERY_WORD_RE = re.compile(r"\b\w+\b")
_ALPHA_WORD_RE = re.compile(r"\b[a-zA-Z]{2,}\b")
_ALNUM_TOKEN_RE = re.compile(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b")
_SHADE_NUMBER_RE = re.compile(r"(\d+)#")
_BUDGET_CLAUSE_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.I)
_PRICE_MIN_ONLY_RE = re.compile(
    r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)",
    re.I,
)
_PRICE_EXPLICIT_RANGE_RE = re.compile(
    r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)",
    re.I,
)
_PRICE_LOOSE_RANGE_RE = re.compile(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})")
_PRICE_CONTEXT_RE = re.compile(r"(?:price|pesos|php|cost)", re.I)

_VOUCHER_TASK_KEYWORDS = ("voucher", "budget", "discount")
_SHOP_TASK_HINTS = ("both", "these", "offering", "sells", "same")
_SERVICE_PATTERNS = (
    ("official", ("lazmall", "official")),
    ("freeShipping", ("free shipping", "free delivery")),
    ("flashsale", ("lazflash", "flash sale", "flashsale")),
    ("COD", ("cash on delivery", "cod")),
)

_product_detail_cache: dict[str, Product] = {}


def _normalize_service(service: Optional[str]) -> Optional[str]:
    if not service:
        return service
    if service == "default":
        return None

    services = [
        part.strip()
        for part in service.split(",")
        if part.strip() and part.strip() != "default"
    ]
    return ",".join(services) or None


def _build_search_params(
    query: str,
    *,
    page: int = 1,
    shop_id: Optional[str] = None,
    price: Optional[str] = None,
    sort: Optional[str] = None,
    service: Optional[str] = None,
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
    shop_id: Optional[str] = None,
    include_price: bool = True,
) -> list[Product]:
    return _search_products(
        _build_search_params(
            _get_spec_query(spec),
            shop_id=shop_id,
            price=_get_spec_price(spec) if include_price else None,
            service=spec.get("service"),
        )
    )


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


def _deduplicate_ids(ids: Iterable[Any]) -> list[str]:
    seen = set()
    unique_ids: list[str] = []
    for product_id in ids:
        normalized = str(product_id).strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            unique_ids.append(normalized)
    return unique_ids


def _deduplicate_products(products: Iterable[Product]) -> list[Product]:
    seen = set()
    unique_products: list[Product] = []
    for product in products:
        product_id = str(product.get("product_id", "")).strip()
        if product_id and product_id not in seen:
            seen.add(product_id)
            unique_products.append(product)
    return unique_products


def _format_product_ids(
    ids: Iterable[Any], expected_order: Optional[Sequence[str]] = None
) -> str:
    normalized_ids = _deduplicate_ids(ids)
    if expected_order:
        known_positions = {
            str(product_id): index for index, product_id in enumerate(expected_order)
        }
        normalized_ids = sorted(
            normalized_ids,
            key=lambda product_id: known_positions.get(product_id, len(expected_order)),
        )
    return ",".join(normalized_ids)


def _fetch_product_details(product_ids: Sequence[str]) -> dict[str, Product]:
    if not product_ids:
        return {}

    uncached_ids = [
        product_id
        for product_id in product_ids
        if product_id not in _product_detail_cache
    ]
    if uncached_ids:
        result = _search_client.get(
            "/search/view_product_information",
            {"product_ids": ",".join(uncached_ids[:MAX_DETAIL_LOOKUP_PRODUCTS])},
        )
        if isinstance(result, list):
            for product in result:
                product_id = str(product.get("product_id", ""))
                if product_id:
                    _product_detail_cache[product_id] = product

    return {
        product_id: _product_detail_cache[product_id]
        for product_id in product_ids
        if product_id in _product_detail_cache
    }

_MATCH_STOPWORDS = frozenset({
    "a", "about", "above", "also", "am", "an", "and", "at",
    "be", "below", "between", "both", "by",
    "can",
    "for", "from",
    "has", "have",
    "im", "in", "is", "it", "its",
    "me", "more", "my",
    "of", "on", "or", "over",
    "please",
    "than", "that", "the", "these", "this", "to",
    "under",
    "will", "with", "would",
})


def _extract_query_words(query_text: str) -> list[str]:
    return list(
        dict.fromkeys(
            word
            for word in _QUERY_WORD_RE.findall(query_text.lower())
            if word not in _MATCH_STOPWORDS and len(word) > 1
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
    detail: Optional[Product] = None,
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = _extract_query_words(query_text)

    score = 0.0
    for query_word in query_words:
        if query_word in title_words:
            score += 2
        elif query_word.endswith("s") and query_word[:-1] in title_words:
            score += 2
        elif not query_word.endswith("s") and f"{query_word}s" in title_words:
            score += 2
        elif len(query_word) >= 3 and any(
            title_word.startswith(query_word)
            for title_word in title_words
            if len(title_word) > len(query_word)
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


def _select_best_product(
    products: Sequence[Product],
    query_text: str,
    *,
    prefer_cheaper: bool = False,
) -> Optional[Product]:
    if not products:
        return None

    scored_products = sorted(
        products,
        key=lambda product: _score_product_relevance(product, query_text),
        reverse=True,
    )
    top_candidates = scored_products[:TOP_CANDIDATE_COUNT]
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
            score -= (product.get("price", 0) or 0) / 100000
        return score

    return max(top_candidates, key=final_score)


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: Optional[str] = None,
    price: Optional[str] = None,
    sort: Optional[str] = None,
    service: Optional[str] = None,
) -> list[Product]:
    """Search for products matching query."""
    params = _build_search_params(
        q,
        page=page,
        shop_id=shop_id,
        price=price,
        sort=sort,
        service=service,
    )
    result = _search_products(params)
    if shop_id and not result:
        retry_params = dict(params)
        retry_params.pop("service", None)
        result = _search_products(retry_params)
    return result


def _parse_product_queries(
    product_queries: Any,
) -> tuple[Optional[list[SearchSpec]], str, Optional[str]]:
    try:
        specs = (
            json.loads(product_queries)
            if isinstance(product_queries, str)
            else product_queries
        )
    except json.JSONDecodeError:
        return None, "", "Invalid JSON"

    if not specs or not isinstance(specs, list):
        return None, "", "Need non-empty list"

    original_query = ""
    if isinstance(specs[-1], dict) and specs[-1].get("_original_query"):
        original_query = specs.pop()["_original_query"]

    return specs, original_query, None


def _collect_broad_shop_results(specs: Sequence[SearchSpec]) -> list[list[Product]]:
    return [_search_products_for_spec(spec) for spec in specs]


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


def _score_shop_coverage(
    shop_id: str,
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: Sequence[SearchSpec],
    original_query: str,
) -> tuple[int, float]:
    coverage = shop_coverage[shop_id]
    total_score = 0.0
    for index, products in coverage.items():
        query_text = original_query or specs[index].get("q", "")
        total_score += max(
            (_score_product_relevance(product, query_text) for product in products),
            default=0,
        )
    return len(coverage), total_score


@Tool
def find_products_in_same_shop(product_queries: str) -> dict[str, Any]:
    """Find multiple products from the SAME shop."""
    specs, original_query, error = _parse_product_queries(product_queries)
    if error:
        return {"found": False, "error": error}
    if specs is None:
        return {"found": False, "error": "Need non-empty list"}

    broad_results = _collect_broad_shop_results(specs)
    if not any(broad_results):
        return {"found": False, "error": "No results for any product", "shops_tried": 0}

    shop_coverage = _group_products_by_shop(broad_results)
    candidate_shop_ids = sorted(
        shop_coverage,
        key=lambda shop_id: _score_shop_coverage(
            shop_id, shop_coverage, specs, original_query
        ),
        reverse=True,
    )

    max_shops = MULTI_PRODUCT_SHOP_LIMIT if len(specs) >= 3 else DEFAULT_SHOP_LIMIT
    for shops_tried, shop_id in enumerate(candidate_shop_ids[:max_shops], start=1):
        coverage = shop_coverage[shop_id]
        selected_products: list[Product] = []

        for index, spec in enumerate(specs):
            query_text = spec.get("q", "")
            score_query = original_query or query_text
            products = coverage.get(index) or _search_products_for_spec(
                spec, shop_id=shop_id
            )
            best_product = _select_best_product(
                products,
                query_text or score_query,
                prefer_cheaper=True,
            )
            if not best_product:
                break
            selected_products.append(best_product)

        if len(selected_products) == len(specs):
            return {
                "found": True,
                "shop_id": shop_id,
                "products": _serialize_products(selected_products),
                "shops_tried": shops_tried,
            }

    return {
        "found": False,
        "error": f"No shop has all {len(specs)} products",
        "shops_tried": min(len(candidate_shop_ids), max_shops),
    }


@Tool
def recommend_product(product_ids: str) -> str:
    """Recommend products to the user."""
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    """End the dialogue."""
    return f"The interaction has been completed with status: {status}"


_EXTRACTION_PROMPT = """Extract search params as JSON. No markdown.
{"task_type":"product"|"shop"|"voucher","products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + size + use. 3-6 words, include ALL qualifying terms.
    if keywords less than 2, add a related word like 'product' to make it longer.(ex: shoe -> shoe products)
- price_range: "100-500", "100-", "0-500". null if none.
- service: LazMall=official, free shipping=freeShipping, COD=COD, flash sale=flashsale. null if none.
- task_type: product=single, shop=same-shop multi, voucher=budget/discount.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- is_shop_voucher: true if "same shop" voucher.
JSON only:"""


def _detect_task_type(query: str) -> str:
    normalized_query = query.lower()
    if any(keyword in normalized_query for keyword in _VOUCHER_TASK_KEYWORDS):
        return "voucher"
    if "shop" in normalized_query and any(
        keyword in normalized_query for keyword in _SHOP_TASK_HINTS
    ):
        return "shop"
    return "product"


def _extract_json_payload(content: str) -> Optional[dict[str, Any]]:
    cleaned = re.sub(r"```json?\s*", "", content)
    cleaned = re.sub(r"```\s*$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = _JSON_BLOCK_RE.search(content)
        if not match:
            return None
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            return None


def _extract_search_params_with_llm(query: str) -> dict[str, Any]:
    model = getenv("SANDBOX_MODEL", DEFAULT_MODEL)
    result = _inference_client.post(
        "/inference/chat/completions",
        json_data={
            "model": model,
            "temperature": 0,
            "stream": False,
            "messages": [
                {"role": "system", "content": _EXTRACTION_PROMPT},
                {"role": "user", "content": query},
            ],
        },
    )
    if result and result.get("choices"):
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = _extract_json_payload(content)
        if parsed is not None:
            return parsed
    return _extract_search_params_fallback(query)


def _get_spec_query(spec: SearchSpec) -> str:
    return spec.get("q") or spec.get("keywords") or DEFAULT_PRODUCT_QUERY


def _get_spec_price(spec: SearchSpec) -> Optional[str]:
    return spec.get("price") or spec.get("price_range")


def _extract_price_range(text: str) -> Optional[str]:
    min_only_match = _PRICE_MIN_ONLY_RE.search(text)
    if min_only_match:
        return f"{min_only_match.group(1)}-"

    explicit_range_match = _PRICE_EXPLICIT_RANGE_RE.search(text)
    if explicit_range_match:
        return f"{explicit_range_match.group(1)}-{explicit_range_match.group(2)}"

    if _PRICE_CONTEXT_RE.search(text):
        loose_range_match = _PRICE_LOOSE_RANGE_RE.search(text)
        if loose_range_match:
            return f"{loose_range_match.group(1)}-{loose_range_match.group(2)}"

    return None


def _extract_service_filters(lower_text: str) -> Optional[str]:
    services = [
        normalized_service
        for normalized_service, aliases in _SERVICE_PATTERNS
        if any(alias in lower_text for alias in aliases)
    ]
    return ",".join(services) or None

_PARSE_STOPWORDS = frozenset({
    "a", "about", "above", "all", "also", "an", "and", "another", "any", "at",
    "be", "been", "between", "both", "by",
    "can",
    "do",
    "each",
    "for", "from",
    "has", "have",
    "im", "in", "is", "it", "its",
    "just",
    "less", "like",
    "made", "me", "more", "my",
    "of", "on", "only", "or", "over",
    "please",
    "same", "such",
    "than", "that", "the", "them", "these", "those", "this", "to", "two",
    "under",
    "via",
    "want", "was", "will", "with", "within",
    "you",
})


def _extract_candidate_keywords(text: str) -> list[str]:
    keywords = [
        word
        for word in _ALPHA_WORD_RE.findall(text.lower())
        if word not in _PARSE_STOPWORDS
    ][:6]

    for token in _ALNUM_TOKEN_RE.findall(text.lower())[:2]:
        if token not in keywords:
            keywords.append(token)

    for shade_number in _SHADE_NUMBER_RE.findall(text)[:2]:
        if shade_number not in keywords:
            keywords.append(shade_number)

    return keywords


def _split_product_text(query: str) -> list[str]:
    product_text = _BUDGET_CLAUSE_RE.split(query, maxsplit=1)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query

    parts = [
        part.strip()
        for part in _PRODUCT_TEXT_SPLIT_RE.split(product_text)
        if part and len(part.strip()) > 10
    ]
    return parts or [query]


def _parse_product_spec(text: str) -> dict[str, Optional[str]]:
    lower_text = text.lower()
    return {
        "keywords": " ".join(_extract_candidate_keywords(text)) or DEFAULT_PRODUCT_QUERY,
        "price_range": _extract_price_range(text),
        "service": _extract_service_filters(lower_text),
    }


def _extract_search_params_fallback(query: str) -> dict[str, Any]:
    task_type = _detect_task_type(query)
    products = [_parse_product_spec(part) for part in _split_product_text(query)]
    products = [
        product for product in products if len((product["keywords"] or "").split()) >= 2
    ] or products

    return {
        "task_type": task_type,
        "products": products,
        "is_shop_voucher": task_type == "shop"
        or (task_type == "voucher" and "same shop" in query.lower()),
    }


def _add_dialogue_step(
    think: str,
    tool_results: Sequence[dict[str, Any]],
    response: str,
    query: str,
    steps: list[dict[str, Any]],
) -> None:
    steps.append(
        create_dialogue_step(think, list(tool_results), response, query, len(steps) + 1)
    )


def _execute_and_record(
    tool_name: str,
    payload: dict[str, Any],
    query: str,
    steps: list[dict[str, Any]],
    *,
    think: str = "Processing.",
    response: str = "",
) -> dict[str, Any]:
    result = execute_tool_call(tool_name, payload)
    _add_dialogue_step(think, [result], response, query, steps)
    return result


def _build_tool_search_payload(
    product: dict[str, Any], *, include_price: bool = True
) -> dict[str, Any]:
    payload = {"q": _get_spec_query(product)}
    price = _get_spec_price(product)
    if include_price and price:
        payload["price"] = price
    if product.get("service"):
        payload["service"] = product["service"]
    return payload


def _finalize_recommendation(
    product_ids: Iterable[Any], query: str, steps: list[dict[str, Any]]
) -> None:
    recommendation = execute_tool_call(
        "recommend_product",
        {"product_ids": _format_product_ids(product_ids)},
    )
    termination = execute_tool_call("terminate", {"status": "success"})
    _add_dialogue_step("Done.", [recommendation, termination], "Done.", query, steps)


def _handle_single_product(
    params: dict[str, Any], query: str, steps: list[dict[str, Any]]
) -> None:
    products = params.get("products", [{}])
    product = products[0] if products else {}
    result = _execute_and_record(
        "find_product",
        _build_tool_search_payload(product),
        query,
        steps,
    )
    unique_products = _deduplicate_products(result.get("result") or [])
    best_product = (
        _select_best_product(unique_products, query) if unique_products else None
    )
    _finalize_recommendation(
        [best_product["product_id"]] if best_product else [], query, steps
    )


def _search_products_individually(
    params: dict[str, Any],
    query: str,
    steps: list[dict[str, Any]],
    *,
    include_price: bool,
    prefer_cheaper: bool,
    use_keyword_query_for_multi: bool = False,
) -> list[str]:
    product_ids: list[str] = []
    products = params.get("products", [])
    for product in products:
        try:
            result = _execute_and_record(
                "find_product",
                _build_tool_search_payload(product, include_price=include_price),
                query,
                steps,
            )
            found_products = result.get("result") or []
            if not found_products:
                continue

            score_query = (
                product.get("keywords", DEFAULT_PRODUCT_QUERY)
                if use_keyword_query_for_multi and len(products) > 1
                else query
            )
            best_product = _select_best_product(
                found_products,
                score_query,
                prefer_cheaper=prefer_cheaper,
            )
            if best_product:
                product_ids.append(str(best_product["product_id"]))
        except Exception:
            logger.exception("Fallback individual product search failed.")
    return product_ids


def _handle_same_shop_search(
    params: dict[str, Any],
    query: str,
    steps: list[dict[str, Any]],
    *,
    is_voucher: bool = False,
) -> None:
    product_queries = [
        _build_tool_search_payload(product, include_price=not is_voucher)
        for product in params.get("products", [])
    ] or [{"q": DEFAULT_PRODUCT_QUERY}]
    product_queries.append({"_original_query": query})

    result = _execute_and_record(
        "find_products_in_same_shop",
        {"product_queries": json.dumps(product_queries)},
        query,
        steps,
    )

    same_shop_result = result.get("result")
    if isinstance(same_shop_result, dict) and same_shop_result.get("found"):
        product_ids = [
            str(product["product_id"])
            for product in same_shop_result.get("products", [])
        ]
    else:
        product_ids = _search_products_individually(
            params,
            query,
            steps,
            include_price=not is_voucher,
            prefer_cheaper=True,
        )

    _finalize_recommendation(product_ids, query, steps)


def _handle_voucher_search(
    params: dict[str, Any], query: str, steps: list[dict[str, Any]]
) -> None:
    is_same_shop_voucher = (
        params.get("is_shop_voucher", False) or "same shop" in query.lower()
    )
    products = params.get("products", [])

    if is_same_shop_voucher and len(products) > 1:
        _handle_same_shop_search(params, query, steps, is_voucher=True)
        return

    product_ids = _search_products_individually(
        params,
        query,
        steps,
        include_price=False,
        prefer_cheaper=True,
        use_keyword_query_for_multi=True,
    )
    _finalize_recommendation(product_ids, query, steps)


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    _product_detail_cache.clear()
    steps: list[dict[str, Any]] = []
    query = problem_data.get("query", "")

    try:
        params = _extract_search_params_with_llm(query)
        task_type = (params.get("task_type") or "").lower() or _detect_task_type(query)
        keyword_task_type = _detect_task_type(query)
        if keyword_task_type != "product" and task_type == "product":
            task_type = keyword_task_type

        _add_dialogue_step("Processing.", [], "", query, steps)

        if task_type == "shop":
            _handle_same_shop_search(params, query, steps)
        elif task_type == "voucher":
            _handle_voucher_search(params, query, steps)
        else:
            _handle_single_product(params, query, steps)
    except Exception:
        logger.exception("Agent execution failed.")
        try:
            recommendation = execute_tool_call("recommend_product", {"product_ids": ""})
            termination = execute_tool_call("terminate", {"status": "failure"})
            _add_dialogue_step(
                "Processing.", [recommendation, termination], "Done.", query, steps
            )
        except Exception:
            steps.append(
                create_dialogue_step("Done.", [], "Done.", query, len(steps) + 1)
            )

    if not steps:
        steps.append(create_dialogue_step("Done.", [], "Done.", query, 1))

    return steps
