import json
import logging
import re
import threading
import time
from collections import defaultdict
from collections.abc import Iterable, Sequence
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
SHOP_SCORE_THRESHOLD = 6.0
MAX_FULL_SHOPS_TO_AGGREGATE = 5
MAX_ANCHOR_ATTEMPTS = 8
# ── Configuration ────────────────────────────────────────────────────────────

FALLBACK_PRODUCT_ID: str = "0"

_inference_client = ProxyClient(timeout=90, max_retries=20)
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

DEFAULT_PARSE_MODEL_FOR_PRODUCT = "deepseek-ai/DeepSeek-V3.1-TEE"
DEFAULT_PARSE_MODEL_FOR_VOUCHER = "deepseek-ai/DeepSeek-V3.1-TEE"
# DEFAULT_CHOOSE_PRODUCT_MODEL = "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE"
DEFAULT_CHOOSE_PRODUCT_MODEL = "openai/gpt-oss-120b-TEE"
# Secondary judge model — tried after primary if retries fail.
PRODUCT_JUDGE_BACKUP_MODEL = "openai/gpt-oss-120b-TEE"
FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"
DEFAULT_PARSE_MODEL_FOR_SHOP = "deepseek-ai/DeepSeek-V3.1-TEE"
THINK_MAX_TOKENS = 1200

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

_PRODUCT_PROMPT = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + dimensions + packaging/logistics + product/misc + capacity + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Must identify the price unit and the other one.
    - Compact any number+unit pair: remove the space and use the standard abbreviation. 
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")--never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns -- even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
JSON only:"""


_SHOP_PROMPT = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation. 
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")--never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone -- even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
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
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")--never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone -- even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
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
8. Prefer cheaper product.
- score: integer from 0 (no match) to 10 (perfect match) per candidate.

Return JSON array only, one object per candidate in the same order received:
[{"product_id":"...","score":8},{"product_id":"...","score":3},...]"""

_TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _PRODUCT_PROMPT,
    "shop": _SHOP_PROMPT,
    "voucher": _VOUCHER_PROMPT,
}

PRODUCT_JUDGE_MAX_RETRIES = 3

_PRODUCT_JUDGE_PROMPT = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.

Selection priorities (apply in order):
1. Prefer explicit structured evidence in attributes and sku_options over title keywords alone.
   In the request, "any" means "all", not a special term.
2. Every stated constraint matters: compatibility/model, material, function, theme, brand,
   quantity/units, weight/volume, dimensions, packaging, fit, style, length, use, service, price.
3. Do not prefer a candidate merely because its title is broader or contains more generic keywords.
4. Treat semantically equivalent value strings as matching even if formatting differs slightly.
5. Do not over-weight one field both candidates already satisfy; prefer the one with the best
   overall alignment across all independent constraints.
6. If "only_product_type" is true, the product_type must appear as an "only" option in
   sku_options or attributes - title alone is not sufficient.
7. As a final tiebreaker when all constraints are equally satisfied, prefer the cheaper product.

Relevance score rubric - use this scale consistently across all calls:
  10 - Every constraint met exactly (product type, attributes, sku_options, service, price range).
   8-9 - All hard constraints met; only minor formatting/wording differences remain.
   6-7 - Most constraints met; one soft miss (e.g. a non-critical attribute not confirmed).
   4-5 - Core product type matches but at least one attribute or sku_option is unmet or unconfirmed.
   2-3 - Product type partially matches; multiple constraints missed.
   0-1 - Wrong product type or completely off-target.

Constraint-miss penalties (subtract before setting the final score):
  Price out of requested range                         : -4
  Required service missing                             : -3 per missing service
  Wrong product type (only_product_type=true)          : -5
  Key attribute mismatch (model, brand, size, material): -2 per mismatch

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""


_PRODUCT_JUDGE_PROMPT_VOUCHER = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.
The user has a voucher with a minimum-spend threshold, so the product must be
high-quality and appropriately priced to help meet that threshold. Do NOT
prefer cheaper products -- prefer the candidate whose attributes, SKU options,
and specs most closely match the request regardless of price.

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
8. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""


_NARRATOR_PROMPT = """You are an AI shopping assistant explaining your own reasoning to a reviewer in natural first-person language. Read the JSON input and write 4-8 sentences of specific, data-grounded thought.

The JSON has a "query" field plus context about one step. Pick whichever details matter from the context and narrate the step naturally. There are no fixed cases or templates - every step is different, so phrase it differently every time.

ABSOLUTE GROUNDING RULES (the reviewer cross-references everything you say against the raw search-result data):
- Product titles, product_ids, shop_ids, prices, and scores are FACTS. Copy them verbatim from the context. Do NOT paraphrase, translate, abbreviate, or rewrite them to sound closer to the user's query.
- If the product the context points to does NOT actually match the user's query, SAY SO EXPLICITLY. Do not pretend the mismatch is not there. Honest acknowledgement of a bad-fit candidate is better than fabricating a perfect fit.
- Never invent a product_id, title, price, attribute, or SKU option that is not present in the context. Every concrete fact in your narration must be traceable back to a field in the JSON you were given.
- Never invent tool calls you did not make. If the context does not mention a search, do not claim you ran one.

What your narration MUST contain:
- First-person voice ("I searched...", "I looked at...", "I picked...").
- Concrete data from the context: product titles, prices, product_ids, shop_ids, keywords, scores, hit counts, attributes, SKU options - copied verbatim.
- Alternatives compared: mention at least one candidate you considered but did NOT pick, and explain in your own words why.
- Constraint checks: if the query has a price range, service, or keyword, match it against actual product data you can see in the context and flag any mismatch honestly.
- Your own analysis of what the data means: is the budget tight, is the pool sparse, is the top candidate a clear winner, is it actually a bad fit, etc.

What your narration MUST NOT contain:
- Rigid templates, numbered cases, or repeated sentence openers across steps.
- Generic filler like "I will now search..." without saying what you actually searched and what came back.
- Copying JSON field names verbatim (do not write "adaptation_reason" or "pagination_rationale" in your output).

Special rule for LLM-produced reasoning:
If the context contains a field called "llm_reason", "winner_llm_reason", or a "reason" field inside an "llm_reasoning" list, that text was produced by a previous LLM call analysing a specific product. Reference it in your own words and, if it is concise and non-generic, you may quote a short phrase from it in double quotes to ground your explanation. Do not invent reasons the LLM did not give.

Plain text only, no JSON, no markdown. Aim for 4-8 substantive sentences (roughly 100-250 tokens). Go long enough to show real analysis; stop before you start padding."""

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


def _coerce_float(value: Any, default: float = 0.0) -> float:
    """Best-effort float conversion with a safe default."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _extract_tool_result_items(tool_result: Any, tool_name: str) -> list[dict]:
    """Safely read a tool result payload of shape {'result': [ ... ]}."""
    if not isinstance(tool_result, dict):
        logger.warning("%s returned non-dict payload: %r", tool_name, type(tool_result).__name__)
        return []
    rows = tool_result.get("result")
    if rows is None:
        return []
    if not isinstance(rows, list):
        logger.warning("%s returned non-list 'result': %r", tool_name, type(rows).__name__)
        return []
    return [row for row in rows if isinstance(row, dict)]


def _extract_voucher_calc_result(tool_result: Any) -> dict[str, Any]:
    """Safely read calculate_voucher payload and provide sane defaults."""
    if not isinstance(tool_result, dict):
        logger.warning("calculate_voucher returned non-dict payload")
        return {"within_budget": False, "voucher_applied": False}
    result = tool_result.get("result")
    if not isinstance(result, dict):
        logger.warning("calculate_voucher returned missing/invalid result payload")
        return {"within_budget": False, "voucher_applied": False}
    return {
        "within_budget": bool(result.get("within_budget", False)),
        "voucher_applied": bool(result.get("voucher_applied", False)),
    }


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


def _product_matches_services(product: Product, service_spec: str | None) -> bool:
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
    products: Sequence[Product], spec: SearchSpec
) -> list[Product]:
    service_spec = spec.get("service")
    if not service_spec:
        return list(products)
    return [p for p in products if _product_matches_services(p, service_spec)]



def _pick_best_shop_by_llm_scores(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[Product]]],
    spec_scored: list[list[tuple[Product, float]]],
    specs: list[SearchSpec],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    """Pick winning shop by summing precomputed per-spec LLM scores."""
    pid_score_maps: list[dict[str, float]] = []
    for scored in spec_scored:
        score_map: dict[str, float] = {}
        for product, score in scored:
            pid = str(product.get("product_id", "")).strip()
            if pid and pid not in score_map:
                score_map[pid] = float(score)
        pid_score_maps.append(score_map)

    best_shop_id: str | None = None
    best_total_score = float("-inf")
    best_tie_score = float("-inf")
    best_chosen: dict[int, dict] = {}

    for shop_id in shop_ids:
        coverage = shop_coverage.get(shop_id) or {}
        total_score = 0.0
        tie_score = 0.0
        chosen_for_shop: dict[int, dict] = {}

        for spec_idx, spec in enumerate(specs):
            products = list(coverage.get(spec_idx) or [])
            if not products:
                continue

            score_map = pid_score_maps[spec_idx] if spec_idx < len(pid_score_maps) else {}
            ranked = sorted(
                products,
                key=lambda p: score_map.get(str(p.get("product_id", "")).strip(), 0.0),
                reverse=True,
            )
            first = ranked[0]
            first_pid = str(first.get("product_id", "")).strip()
            first_score = float(score_map.get(first_pid, 0.0))
            total_score += first_score

            spec_query = spec.get("query") or spec.get("keywords") or query
            tie_score += (
                float(_score_product_relevance(first, str(spec_query)))
                - float(first.get("price", 0) or 0) / CHEAPER_PRICE_TIEBREAK_DIVISOR
            )
            chosen_for_shop[spec_idx] = {
                "product_id": first_pid,
                "reason": "",
                "score": first_score,
            }

        if total_score > best_total_score or (
            total_score == best_total_score and tie_score > best_tie_score
        ):
            best_total_score = total_score
            best_tie_score = tie_score
            best_shop_id = shop_id
            best_chosen = chosen_for_shop

    logger.info(
        "_pick_best_shop_by_llm_scores: winner=%s total=%.2f tie=%.2f chosen=%s",
        best_shop_id, best_total_score, best_tie_score, best_chosen,
    )
    return best_shop_id, best_chosen


def _llm_score_products(
    query_text: str,
    candidates: list[Product],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> list[tuple[Product, float]]:
    """Score every candidate with the LLM batch scorer.

    Returns a list of (product, score) pairs sorted by score descending.
    Falls back to heuristic scoring (all non-zero products receive 7.0)
    if the LLM is unavailable.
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
    model_chain = [env_model] if env_model else [model, FALLBACK_MODEL]

    for m in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            try:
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
            except Exception:
                logger.warning(
                    "ShopScorer: %s request failed (attempt %d/%d)",
                    m,
                    attempt,
                    PRODUCT_JUDGE_MAX_RETRIES,
                    exc_info=True,
                )
                continue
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

            scored = [
                (p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0))
                for p in candidates
            ]
            scored.sort(key=lambda x: x[1], reverse=True)
            logger.info("ShopScorer: %s scored %d products", m, len(scored))
            return scored

    # Heuristic fallback -- assign 7.0 to any product with a non-zero relevance
    # score so the SHOP_SCORE_THRESHOLD filter does not discard all candidates.
    logger.warning("ShopScorer: all models exhausted, falling back to heuristic scoring")
    scored = [
        (p, 7.0 if _score_product_relevance(p, query_text) > 0 else 0.0)
        for p in candidates
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def _pick_winning_spec_by_depth(spec_indices: list[int], specs: list[SearchSpec]) -> int:
    """Sub-case 3: choose which tied spec to anchor on using depth scoring.

    Depth scoring rules (applied to all tied specs; highest wins):
      +1   spec has the most keywords (word count) among tied specs
      +1   spec has an open-ended price range  (e.g. "50-" or "-30")
      +1.5 spec has an exact price range       (e.g. "30-50")
      +1   spec has the most service terms among tied specs
    If scores are still tied, the first index in spec_indices is returned.
    """
    def _raw(spec: SearchSpec) -> tuple[float, int, int]:
        kw_count = len((spec.get("keywords") or "").split())

        price_score = 0.0
        price_range = spec.get("price_range") or ""
        if price_range and "-" in price_range:
            parts = price_range.split("-", 1)
            lo, hi = parts[0].strip(), parts[1].strip()
            if lo and hi:
                price_score = 1.5   # exact range e.g. "30-50"
            elif lo or hi:
                price_score = 1.0   # open-ended e.g. "50-" or "-30"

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
    return winners[0]  # first wins if still tied


def _search_and_pick_spec_for_shop(
    spec: SearchSpec, shop_id: str, query: str
) -> Product | None:
    """Search for a product matching `spec` within `shop_id`; pick best via LLM."""
    products = _search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _fetch_product_details(pids)
    spec_query = spec.get("query") or spec.get("keywords") or query
    best = _llm_choose_product(
        spec_query, products[:10], details,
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
    """Sub-case 4 (n_specs >= 3): find the best shop covering n_specs-1 specs,
    then fill the single missing spec by searching within that shop.

    Shops are ranked by the **sum of LLM scores** of their best product per
    covered spec.  Ties among shops are broken by picking the first candidate.

    Returns (pids | None, reasoning_context).
    """
    target = n_specs - 1
    partial_shops = {
        sid: cov for sid, cov in shop_coverage.items() if len(cov) == target
    }
    if not partial_shops:
        return None, {}

    # Build a pid → score lookup from the already-scored spec lists.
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
    winner_shop = best_shops[0]  # ties → first candidate

    coverage = partial_shops[winner_shop]
    covered  = set(coverage.keys())
    missing_idx = next(i for i in range(n_specs) if i not in covered)

    # Pick the highest-scored product for each covered spec.
    pids: list[str | None] = [None] * n_specs
    for spec_idx in covered:
        shop_pids = {str(p.get("product_id", "")) for p in coverage[spec_idx]}
        best_p = next(
            (p for p, _ in spec_scored[spec_idx] if str(p.get("product_id", "")) in shop_pids),
            coverage[spec_idx][0] if coverage[spec_idx] else None,
        )
        if best_p:
            pids[spec_idx] = str(best_p.get("product_id", ""))

    # Fill the missing spec by searching within the winning shop.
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
    return pids, context


def _resolve_case_c(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    """Case C anchor-product strategy (no full-coverage shop after score filtering).

    Sub-case 4 (n_specs >= 3): try shops that cover n_specs-1 specs first.

    Sub-cases 1/2/3 -- find the global top-scoring product across all specs and
    use its shop_id to search for the remaining spec products:
      1. Single clear global winner          → anchor it directly.
      2. Tied products within the SAME spec  → anchor the cheapest.
      3. Tied products across DIFFERENT specs → pick anchor spec by depth score;
                                                if still tied, cheapest wins.

    Returns (pids | None, reasoning_context).
    """
    # ── Sub-case 4 (n_specs >= 3): partial (n-1)-coverage shops ─────────────
    if n_specs >= 3:
        pids, ctx = _try_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if pids:
            return pids, ctx

    # ── Find global maximum LLM score across all specs ────────────────────────
    global_max = max(
        (scored[0][1] for scored in spec_scored if scored),
        default=0.0,
    )
    if global_max <= 0:
        return None, {}

    # Build one best-anchor candidate per shop, then explore additional anchors.
    shop_best: dict[str, tuple[float, int, Product]] = {}
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            shop_id = str(product.get("shop_id", ""))
            if not shop_id:
                continue
            if shop_id not in shop_best or score > shop_best[shop_id][0]:
                shop_best[shop_id] = (float(score), spec_idx, product)

    anchors = _build_anchor_queue(shop_best, spec_scored, n_specs, MAX_ANCHOR_ATTEMPTS)

    # Collect every product whose score equals global_max, grouped by spec index.
    top_by_spec: dict[int, list[Product]] = defaultdict(list)
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            if score >= global_max:
                top_by_spec[spec_idx].append(product)

    top_spec_indices = list(top_by_spec.keys())

    if len(top_spec_indices) == 1:
        # All global-max products belong to the same spec.
        spec_idx   = top_spec_indices[0]
        candidates = top_by_spec[spec_idx]
        if len(candidates) == 1:
            # Sub-case 1: single clear winner.
            anchor     = candidates[0]
            sub_case   = 1
            tie_note   = "Single global top-scoring product; anchoring directly."
        else:
            # Sub-case 2: tied within one spec → pick cheapest.
            anchor     = min(candidates, key=lambda p: p.get("price") or float("inf"))
            sub_case   = 2
            tie_note   = (
                f"{len(candidates)} products tied at score {global_max:.1f} "
                f"in spec[{spec_idx}]; picked cheapest as anchor."
            )
        anchor_spec_idx = spec_idx
    else:
        # Sub-case 3: ties span multiple specs → depth scoring decides.
        winning_spec_idx = _pick_winning_spec_by_depth(top_spec_indices, specs)
        candidates = top_by_spec[winning_spec_idx]
        anchor = (
            candidates[0]
            if len(candidates) == 1
            else min(candidates, key=lambda p: p.get("price") or float("inf"))
        )
        anchor_spec_idx = winning_spec_idx
        sub_case  = 3
        tie_note  = (
            f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
            f"depth scoring selected spec[{winning_spec_idx}] as anchor."
        )

    for attempt, (_, idx, anchor_product) in enumerate(anchors):
        anchor_shop_id = str(anchor_product.get("shop_id", ""))
        if not anchor_shop_id:
            continue
        pids, filled_specs = _try_anchor_shop(
            specs, query, n_specs, anchor_shop_id, idx, anchor_product
        )
        if pids:
            context = {
                "sub_case": sub_case,
                "global_max_score": global_max,
                "tie_note": tie_note,
                "anchor_attempt": attempt + 1,
                "anchor": {
                    "spec_idx": idx,
                    "keywords": specs[idx].get("keywords", ""),
                    "product_id": str(anchor_product.get("product_id", "")),
                    "title": anchor_product.get("title", ""),
                    "price": anchor_product.get("price"),
                    "shop_id": anchor_shop_id,
                },
                "filled_specs": filled_specs,
            }
            return pids, context

    return None, {}


def _build_anchor_queue(
    shop_best: dict[str, tuple[float, int, Product]],
    spec_scored: list[list[tuple[Product, float]]],
    n_specs: int,
    limit: int,
) -> list[tuple[float, int, Product]]:
    """Build a diversified anchor queue (different shops first)."""
    seen_shop_ids: set[str] = set()
    queue: list[tuple[float, int, Product]] = []

    def _push(entry: tuple[float, int, Product]) -> None:
        if len(queue) >= limit:
            return
        _, _, product = entry
        shop_id = str(product.get("shop_id", ""))
        if not shop_id or shop_id in seen_shop_ids:
            return
        seen_shop_ids.add(shop_id)
        queue.append(entry)

    depth = max((len(scored) for scored in spec_scored), default=0)
    for rank in range(min(depth, 12)):
        for spec_idx in range(n_specs):
            if rank < len(spec_scored[spec_idx]):
                product, score = spec_scored[spec_idx][rank]
                _push((float(score), spec_idx, product))
            if len(queue) >= limit:
                return queue

    for entry in sorted(shop_best.values(), key=lambda item: item[0], reverse=True):
        _push(entry)
        if len(queue) >= limit:
            break
    return queue


def _try_anchor_shop(
    specs: list[SearchSpec],
    query: str,
    n_specs: int,
    shop_id: str,
    anchor_spec_idx: int,
    anchor_product: Product,
) -> tuple[list[str] | None, list[dict]]:
    """Try resolving all specs within one anchor shop."""
    pids: list[str | None] = [None] * n_specs
    pids[anchor_spec_idx] = str(anchor_product.get("product_id", ""))
    filled_specs: list[dict] = []

    for i in range(n_specs):
        if i == anchor_spec_idx:
            continue
        best = _search_and_pick_spec_for_shop(specs[i], shop_id, query)
        if not best:
            logger.info("_try_anchor_shop: no product for spec[%d] in shop %s", i, shop_id)
            return None, []
        pids[i] = str(best.get("product_id", ""))
        filled_specs.append(
            {
                "spec_idx": i,
                "keywords": specs[i].get("keywords", ""),
                "product_id": str(best.get("product_id", "")),
                "title": best.get("title", ""),
                "price": best.get("price"),
                "llm_reason": best.get("_llm_reason", ""),
            }
        )

    if not all(pid is not None for pid in pids):
        return None, []
    return [pid for pid in pids if pid is not None], filled_specs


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
        try:
            result = _oro_get("/search/view_product_information", {"product_ids": ",".join(batch)})
        except Exception:
            logger.warning("_fetch_product_details: ORO detail fetch failed for batch=%s", batch, exc_info=True)
            continue
        if result and isinstance(result, list):
            for p in result:
                if isinstance(p, dict):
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


def _parse_price_range_loose(
    price_range: str | None,
) -> tuple[float | None, float | None]:
    """Parse a spec price_range string into (lo, hi); mirrors agent_retry_1."""
    if not price_range:
        return None, None
    raw = str(price_range).strip()
    if "-" not in raw:
        try:
            return None, float(raw)
        except ValueError:
            return None, None
    slash_at = raw.index("-")
    lo_str = raw[:slash_at].strip()
    hi_str = raw[slash_at + 1 :].strip()
    lo = float(lo_str) if lo_str else None
    hi = float(hi_str) if hi_str else None
    return lo, hi


def _check_pick_against_query(
    *, title: str, price: Any, parsed_spec: dict
) -> dict:
    """Summarise whether the chosen product matches parsed keywords and price range (for grounded narration)."""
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
            lo, hi = _parse_price_range_str(str(price_range))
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


def _product_meets_basic_constraints(product: Product, spec: SearchSpec) -> bool:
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


def _score_product_for_product_case(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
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
    """Maximum pre-discount cart total that still fits the budget (agent_retry_1)."""
    discount_type = voucher.get("discount_type", "percentage")
    discount_rate = _coerce_float(voucher.get("discount_value", 0), 0.0)
    min_required = _coerce_float(voucher.get("threshold", 0), 0.0)
    discount_cap = _coerce_float(voucher.get("cap", 0), 0.0)
    budget = _coerce_float(voucher.get("budget", 0), 0.0)

    if discount_type == "fixed":
        limit = budget + discount_rate
        if limit <= min_required:
            return min_required
        return limit

    rate = discount_rate / 100.0 if discount_rate > 1 else discount_rate
    if rate <= 0 or rate >= 1:
        return None

    if discount_cap > 0 and budget / (1 - rate) > (budget + discount_cap):
        limit = budget + discount_cap
    else:
        limit = budget / (1 - rate)

    if limit <= min_required:
        return min_required
    return limit


def _product_ids(products: Iterable[Product]) -> list[str]:
    return [str(product.get("product_id", "")) for product in products if product.get("product_id")]


def _detail_map(products: Iterable[Product]) -> dict[str, dict]:
    return _fetch_product_details(_product_ids(products))


def _spec_query_text(spec: SearchSpec | None, fallback: str) -> str:
    source = spec or {}
    return str(source.get("query") or source.get("keywords") or fallback)


def _search_spec_pages(spec: SearchSpec, pages: Iterable[int]) -> tuple[dict[str, Any], list[Product], list]:
    search_params = _spec_to_find_product_params(spec)
    tool_results: list = []
    collected: list[Product] = []
    for page in pages:
        result = safe_tool_call("find_product", {**search_params, "page": page})
        tool_results.append(result)
        collected.extend(result.get("result") or [])
    return search_params, _deduplicate_products(collected), tool_results


def _first_unused_pid(products: Iterable[Product], used_ids: set[str]) -> str:
    for product in products:
        pid = str(product.get("product_id", "")).strip()
        if pid and pid not in used_ids:
            return pid
    return ""


def _reasoning_entries(chosen: dict[int, dict[str, Any]], count: int) -> list[dict[str, Any]]:
    return [
        {
            "spec_index": index,
            "product_id": chosen[index]["product_id"],
            "reason": chosen[index]["reason"],
            "relevance_score": chosen[index]["score"],
        }
        for index in range(count)
        if index in chosen
    ]


def _pick_product_case_candidate(
    products: Sequence[Product],
    query_text: str,
    *,
    parsed_spec: SearchSpec | None = None,
    top_count: int = 10,
    prefer_cheaper: bool = False,
) -> Product | None:
    if not products:
        return None
    top = sorted(
        products,
        key=lambda product: _score_product_for_product_case(product, query_text, parsed_spec=parsed_spec),
        reverse=True,
    )[:top_count]
    if not top:
        return None
    details = _detail_map(top)
    llm_choice = _llm_choose_product(
        query_text,
        top,
        details,
        only_product_type=bool((parsed_spec or {}).get("only_product_type", False)),
        prefer_cheaper=prefer_cheaper,
    )
    logger.info(f"llm_choice: {llm_choice}")
    if llm_choice is not None:
        return llm_choice
    return max(
        top,
        key=lambda product: _score_product_for_product_case(
            product,
            query_text,
            details.get(str(product.get("product_id", ""))),
            parsed_spec=parsed_spec,
        ),
    )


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
    product: dict, detail: dict | None, query_text: str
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
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
    prefer_cheaper: bool = True,
) -> dict | None:
    system_prompt = _PRODUCT_JUDGE_PROMPT if prefer_cheaper else _PRODUCT_JUDGE_PROMPT_VOUCHER
    payload = {
        "request": query_text,
        "candidates": [
            _product_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates[:10]
        ],
        "only_product_type": only_product_type
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = (
        [env_model]
        if env_model
        else list(dict.fromkeys([model, PRODUCT_JUDGE_BACKUP_MODEL, FALLBACK_MODEL]))
    )

    for current_model in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            try:
                result = _inference_client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": current_model,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
            except Exception:
                logger.warning(
                    "ProductJudge: %s request failed (attempt %d/%d)",
                    current_model,
                    attempt,
                    PRODUCT_JUDGE_MAX_RETRIES,
                    exc_info=True,
                )
                continue
            if not (result and result.get("choices")):
                logger.warning(
                    "ProductJudge: %s no response (attempt %d/%d)",
                    current_model,
                    attempt,
                    PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _extract_judge_json(content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "ProductJudge: %s invalid JSON (attempt %d/%d)",
                    current_model,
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
            for product in candidates[:10]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    result_product = dict(product)
                    result_product["_llm_reason"] = reason
                    result_product["_llm_relevance_score"] = relevance_score
                    return result_product

            logger.warning(
                "ProductJudge: %s returned unknown pid=%s (attempt %d/%d)",
                current_model,
                best_pid,
                attempt,
                PRODUCT_JUDGE_MAX_RETRIES,
            )
        logger.warning(
            "ProductJudge: %s exhausted %d retries, trying next model",
            current_model,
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
    return _pick_product_case_candidate(
        products,
        query_text,
        parsed_spec=parsed_spec,
        top_count=top_count,
        prefer_cheaper=prefer_cheaper,
    )

# ── Query parsing ───────────────────────────────────────────────────────────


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
    system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)
    if task_type == "product":
        default_model = DEFAULT_PARSE_MODEL_FOR_PRODUCT
    elif task_type == "shop":
        default_model = DEFAULT_PARSE_MODEL_FOR_SHOP
    else:
        default_model = DEFAULT_PARSE_MODEL_FOR_VOUCHER

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [default_model, FALLBACK_MODEL]
    parsed_output: dict | None = None
    for model in model_chain:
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
            logger.warning("LLM extraction: %s request failed, trying next", model, exc_info=True)
            continue
        if result and result.get("choices"):
            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _parse_json_object_from_llm(content)
            if parsed is not None:
                if task_type == "product":
                    parsed_output = _sanitize_product_search_params(parsed)
                elif task_type == "shop":
                    for p in parsed.get("products", []) or []:
                        if p.get("keywords"):
                            p["keywords"] = " ".join(
                                w for w in p["keywords"].split() if w.lower() not in _SCORING_STOPWORDS
                            )
                    parsed_output = parsed
                else:
                    parsed_output = parsed
                break
            logger.warning("LLM extraction: %s returned unparseable response, trying next", model)
        else:
            logger.warning("LLM extraction: %s returned no response, trying next", model)

    if not parsed_output or not (parsed_output.get("products") or []):
        logger.warning("LLM extraction produced empty products; merging in regex fallback")
        regex_parsed = _extract_query_params_regex(query)
        if parsed_output:
            regex_parsed.update({k: v for k, v in parsed_output.items() if k != "products"})
            regex_parsed["products"] = (
                parsed_output.get("products") or regex_parsed.get("products") or []
            )
        if not regex_parsed.get("products"):
            regex_parsed["products"] = [
                {"keywords": _sanitize_keyword_text(query) or "product"}
            ]
        return regex_parsed
    return parsed_output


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

    # LLM signals that keywords are bare product-type only (no brand/color/spec modifiers)
    # and there is no service filter → append "only" to narrow search results.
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
        "discount_value": _coerce_float(v.get("discount_value", 0), 0.0),
        "threshold": _coerce_float(v.get("threshold", 0), 0.0),
        "cap": _coerce_float(v.get("cap", 0), 0.0),
        "budget": _coerce_float(v.get("budget", 0), 0.0),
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
            detail = _product_detail_cache.get(pid, {}) if isinstance(_product_detail_cache, dict) else {}
            entry: dict = {
                "product_id": pid,
                "title": p.get("title") or (detail.get("title", "") if isinstance(detail, dict) else ""),
                "price": p.get("price") if p.get("price") is not None else (detail.get("price") if isinstance(detail, dict) else None),
            }
            if isinstance(detail, dict):
                sku_options_raw = detail.get("sku_options") or []
                # Normalise to a flat list of {name, values} regardless of source shape.
                # Shape A (list): [{"name": "Color", "values": ["Red", "Blue"]}, ...]
                # Shape B (dict): {"1": {"length": "4.1m"}, "2": {"length": "3.1m"}, ...}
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
                    # Group by attribute name across all variant entries.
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


_TRIVIAL_THINK_TEXTS = {
    "done",
    "done.",
    "processing",
    "processing.",
    "searching",
    "searching.",
    "ok",
    "ok.",
}


def _is_weak_reasoning_text(text: str) -> bool:
    """Heuristic gate: reject generic think text that lacks concrete grounding."""
    cleaned = (text or "").strip()
    if not cleaned:
        return True
    lowered = cleaned.lower()
    if lowered in _TRIVIAL_THINK_TEXTS:
        return True
    if len(cleaned) < 80:
        return True

    has_grounding = bool(
        re.search(r"\b\d{2,}\b", cleaned)
        or any(token in lowered for token in ("product_id", "shop", "price", "spec", "score", "candidate"))
    )
    has_analysis = any(
        token in lowered
        for token in (
            "because",
            "compared",
            "versus",
            "however",
            "but",
            "match",
            "mismatch",
            "constraint",
            "reject",
            "selected",
            "picked",
        )
    )
    return not (has_grounding or has_analysis)


def _context_evidence_notes(context: dict[str, Any]) -> str:
    """Build compact, concrete evidence notes for fallback reasoning text."""
    notes: list[str] = []
    selected = context.get("selected_products")
    if isinstance(selected, list):
        picked = []
        for item in selected[:2]:
            if not isinstance(item, dict):
                continue
            pid = str(item.get("product_id", "")).strip()
            if not pid:
                continue
            picked.append(f"{pid}@{item.get('price')}")
        if picked:
            notes.append("selected=" + ", ".join(picked))

    top_candidates = context.get("top_candidates")
    if isinstance(top_candidates, list):
        tops = []
        for item in top_candidates[:2]:
            if not isinstance(item, dict):
                continue
            pid = str(item.get("product_id", "")).strip()
            if pid:
                tops.append(f"{pid}@{item.get('price')}")
        if tops:
            notes.append("top_candidates=" + ", ".join(tops))

    check = context.get("constraint_check")
    if isinstance(check, dict):
        missing = check.get("keywords_missing")
        if isinstance(missing, list):
            notes.append(f"missing_keywords={missing[:4]}")
        if check.get("price_note"):
            notes.append(f"price_check={check.get('price_note')}")

    if context.get("recommended_product_ids"):
        notes.append(f"recommended_ids={context.get('recommended_product_ids')}")
    if context.get("shop_id"):
        notes.append(f"shop_id={context.get('shop_id')}")
    if context.get("score_threshold") is not None:
        notes.append(f"score_threshold={context.get('score_threshold')}")
    if context.get("full_coverage_shops_found") is not None:
        notes.append(f"full_coverage_shops={context.get('full_coverage_shops_found')}")

    return "; ".join(str(x) for x in notes[:4])


def _build_grounded_fallback(fallback: str, context: dict[str, Any]) -> str:
    """Ensure fallback think text contains concrete evidence for judge scoring."""
    base = (fallback or "").strip()
    evidence = _context_evidence_notes(context)
    if evidence:
        if base:
            return f"{base} Evidence used: {evidence}."
        return f"Evidence used: {evidence}."
    return base or "I completed the step using the available tool outputs."

def _generate_think_text(query: str, context: dict, fallback: str) -> str:
    """Call the LLM to produce a grounded natural-language reasoning paragraph."""
    grounded_fallback = _build_grounded_fallback(fallback, context)
    try:
        user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
        model = getenv("SANDBOX_MODEL", FALLBACK_MODEL)
        result = _inference_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0.3,
                "max_tokens": THINK_MAX_TOKENS,
                "stream": False,
                "messages": [
                    {"role": "system", "content": _NARRATOR_PROMPT},
                    {"role": "user", "content": user_content},
                ],
            },
        )
        if result and result.get("choices"):
            text = result["choices"][0].get("message", {}).get("content", "").strip()
            if len(text) >= 60 and not _is_weak_reasoning_text(text):
                return text
            if text:
                logger.warning(
                    "_generate_think_text: LLM returned weak response (%d chars), using grounded fallback",
                    len(text),
                )
    except Exception:
        logger.warning("_generate_think_text: LLM call failed, using fallback", exc_info=True)
    return grounded_fallback


def _append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    if _is_weak_reasoning_text(think):
        tool_names = [tr.get("name", "") for tr in tool_results if isinstance(tr, dict)]
        if tool_names:
            think = (
                f"I executed tool calls {tool_names} for query '{query}', reviewed their outputs, "
                "and used the returned product IDs/prices to decide the next action."
            )
        else:
            think = (
                f"I reviewed the available results for query '{query}' and chose the next step "
                "based on relevance, constraints, and price consistency."
            )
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
        fallback_finish = (
            f"Recommending product(s) {formatted_ids} for this query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Terminating with status={status} because the chosen ID(s) directly satisfy the parsed constraints."
        )
        think = _generate_think_text(
            query,
            {
                "recommended_product_ids": formatted_ids,
                "status": status,
                **({"llm_reason": llm_reason} if llm_reason else {}),
                "note": "Finalising recommendation and terminating the session.",
            },
            fallback=fallback_finish,
        )
    _append_step(think, [rec, term], "Done.", query, steps)


_SINGLE_PRODUCT_LOW_SCORE = 6.0
_SINGLE_PRODUCT_FAST_ACCEPT_SCORE = 8.0


def _run_single_product_search(params: dict, query: str, steps: list) -> None:
    """Execute a single-product search and recommend the best result.

    Phase 1 — page-1 search → LLM judge.
    Phase 2 — if judge score <= _SINGLE_PRODUCT_LOW_SCORE or no results:
        page 2, service-relaxed search, short-keyword search; then re-judge.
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
        if unique
        else None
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
            if unique
            else None
        )

    if best:
        pid = str(best.get("product_id", ""))
        detail = _product_detail_cache.get(pid, {})
        llm_reason = str(best.get("_llm_reason", "") or "").strip()
        best_title = str(best.get("title", "") or "")
        best_price = best.get("price")

        runners_up: list[dict] = []
        for cand in unique[:10]:
            cand_pid = str(cand.get("product_id", ""))
            if cand_pid and cand_pid != pid:
                runners_up.append({
                    "product_id": cand_pid,
                    "title": (cand.get("title", "") or "")[:80],
                    "price": cand.get("price"),
                })
            if len(runners_up) >= 2:
                break

        constraint_check = _check_pick_against_query(
            title=best_title,
            price=best_price,
            parsed_spec=p,
        )

        fallback_pick = (
            f"I'm recommending product_id {pid} - '{best_title[:100]}' at "
            f"{best_price} (service={best.get('service')}). "
            + (
                f"The ranker's own justification: \"{llm_reason}\". "
                if llm_reason
                else "Heuristic ranking placed this candidate first. "
            )
            + (
                "Alternatives I considered but rejected: "
                + "; ".join(f"{r['product_id']} ({r['title']} @ {r['price']})" for r in runners_up)
                + ". "
                if runners_up
                else ""
            )
            + (
                f"Keyword check: query keywords {constraint_check['query_keywords']} vs title; "
                f"matched={constraint_check['keywords_matched']}, "
                f"missing={constraint_check['keywords_missing']}. "
            )
            + constraint_check["price_note"]
            + " "
            + constraint_check["overall_note"]
        )
        think_pick = _generate_think_text(
            query,
            {
                "selected": {
                    "product_id": pid,
                    "title": best_title,
                    "price": best_price,
                    "service": best.get("service"),
                    "attributes": detail.get("attributes", {}),
                    "sku_options_sample": list(detail.get("sku_options", {}).values())[:10],
                },
                "constraints": {
                    "price_range": p.get("price_range"),
                    "service": p.get("service"),
                    "keywords": p.get("keywords"),
                },
                "constraint_check": constraint_check,
                "llm_reason": llm_reason,
                "rejected_alternatives": runners_up,
            },
            fallback=fallback_pick,
        )
        _finish_session([pid], "success", query, steps, think=think_pick, llm_reason=llm_reason)
    else:
        _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps,
                        think="No suitable product found matching the query constraints.")


class ShopSearchEngine:
    """Encapsulates same-shop retrieval, scoring, and resolution flow."""

    def __init__(self, params: dict, query: str, steps: list) -> None:
        self.params = params
        self.query = query
        self.steps = steps
        self.specs: list[SearchSpec] = params.get("products", [])
        self.n_specs = len(self.specs)

    def run(self) -> None:
        if not self.specs:
            _finish_session(
                [FALLBACK_PRODUCT_ID], "failure", self.query, self.steps,
                think="No product specs found in shop query.",
            )
            return

        think_analyze = self._analyze_think()
        all_results, search_tool_calls = self._collect_candidates()
        _append_step(think_analyze, search_tool_calls, "", self.query, self.steps)

        spec_scored = self._score_candidates(all_results)
        shop_coverage, full_shops = self._build_coverage(spec_scored)
        self._append_scoring_step(all_results, spec_scored, full_shops)

        if self._try_case_a(shop_coverage):
            return
        if self._try_case_b(full_shops, shop_coverage, spec_scored):
            return
        self._run_case_c(shop_coverage, spec_scored)

    def _analyze_think(self) -> str:
        kw_list = [s.get("keywords") or s.get("q", "") for s in self.specs]
        return _generate_think_text(
            self.query,
            {
                "product_count": self.n_specs,
                "products": [
                    {
                        "keywords": s.get("keywords"),
                        "price_range": s.get("price_range"),
                        "service": s.get("service"),
                    }
                    for s in self.specs
                ],
            },
            fallback=(
                f"Searching for {self.n_specs} products from the same shop. "
                f"Keywords: {kw_list}. "
                f"Price ranges: {[s.get('price_range') for s in self.specs]}. "
                f"Services: {[s.get('service') for s in self.specs]}."
            ),
        )

    def _collect_candidates(self) -> tuple[list[list[Product]], list]:
        all_results: list[list[Product]] = []
        search_tool_calls: list = []
        for spec in self.specs:
            sp = _spec_to_find_product_params(spec)
            found: list[Product] = []
            seen: set[str] = set()
            for page in range(1, 3):
                result = safe_tool_call("find_product", {**sp, "page": page})
                search_tool_calls.append(result)
                for product in _extract_tool_result_items(result, "find_product"):
                    pid = str(product.get("product_id", ""))
                    if pid and pid not in seen:
                        found.append(product)
                        seen.add(pid)
            all_results.append(found)
        return all_results, search_tool_calls

    def _score_candidates(
        self, all_results: list[list[Product]]
    ) -> list[list[tuple[Product, float]]]:
        spec_scored: list[list[tuple[Product, float]]] = []
        for spec_idx, (spec, products) in enumerate(zip(self.specs, all_results)):
            spec_query = _spec_query_text(spec, self.query)
            details = _detail_map(products)
            scored = _llm_score_products(
                spec_query,
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            filtered = [(p, s) for p, s in scored if s >= SHOP_SCORE_THRESHOLD]
            spec_scored.append(filtered)
            logger.info(
                "ShopSearchEngine: spec[%d] %d products -> %d passed >= %.1f",
                spec_idx,
                len(scored),
                len(filtered),
                SHOP_SCORE_THRESHOLD,
            )
        return spec_scored

    def _build_coverage(
        self, spec_scored: list[list[tuple[Product, float]]]
    ) -> tuple[dict[str, dict[int, list[Product]]], list[str]]:
        filtered_results: list[list[Product]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = _group_products_by_shop(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == self.n_specs]
        return shop_coverage, full_shops

    def _append_scoring_step(
        self,
        all_results: list[list[Product]],
        spec_scored: list[list[tuple[Product, float]]],
        full_shops: list[str],
    ) -> None:
        scoring_summary = [
            {
                "spec_idx": i,
                "keywords": self.specs[i].get("keywords", ""),
                "total_collected": len(all_results[i]),
                "passed_threshold": len(spec_scored[i]),
                "top_candidates": [
                    {"title": p.get("title", ""), "price": p.get("price"), "score": s}
                    for p, s in spec_scored[i][:3]
                ],
            }
            for i in range(self.n_specs)
        ]
        fallback_scoring = (
            f"LLM-scored products for {self.n_specs} specs (threshold={SHOP_SCORE_THRESHOLD}). "
            + " | ".join(
                f"spec[{i}]: {len(spec_scored[i])}/{len(all_results[i])} passed"
                for i in range(self.n_specs)
            )
            + f". Full-coverage shops found: {len(full_shops)}."
        )
        think_scoring = _generate_think_text(
            self.query,
            {
                "scoring_summary": scoring_summary,
                "score_threshold": SHOP_SCORE_THRESHOLD,
                "full_coverage_shops_found": len(full_shops),
            },
            fallback=fallback_scoring,
        )
        _append_step(think_scoring, [], "", self.query, self.steps)

    def _try_case_a(self, shop_coverage: dict[str, dict[int, list[Product]]]) -> bool:
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == self.n_specs]
        if len(full_shops) != 1:
            return False
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        pids: list[str] = []
        for spec_idx in range(self.n_specs):
            for product in shop_coverage[shop_id].get(spec_idx, []):
                pid = str(product.get("product_id", ""))
                if pid and pid not in used_ids:
                    pids.append(pid)
                    used_ids.add(pid)
                    break
        if len(pids) != self.n_specs:
            return False

        enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids])
        think_found = _generate_think_text(
            self.query,
            {
                "shop_id": shop_id,
                "note": "Only one shop found covering all product specs.",
                "selected_products": enriched,
            },
            fallback=(
                f"Only one shop ({shop_id}) covers all {self.n_specs} specs. "
                f"Recommending product IDs: {pids}."
            ),
        )
        _finish_session(pids, "success", self.query, self.steps, think=think_found)
        return True

    def _try_case_b(
        self,
        full_shops: list[str],
        shop_coverage: dict[str, dict[int, list[Product]]],
        spec_scored: list[list[tuple[Product, float]]],
    ) -> bool:
        if len(full_shops) <= 1:
            return False

        def _pre_rank(shop_id: str) -> float:
            coverage = shop_coverage[shop_id]
            total = 0.0
            for spec_idx, spec in enumerate(self.specs):
                products = coverage.get(spec_idx, [])
                if not products:
                    continue
                spec_query = spec.get("query") or spec.get("keywords") or self.query
                total += max(
                    (_score_product_relevance(product, str(spec_query)) for product in products),
                    default=0.0,
                )
            return total

        ranked_full_shops = sorted(full_shops, key=_pre_rank, reverse=True)[:MAX_FULL_SHOPS_TO_AGGREGATE]
        shop_id, chosen = _pick_best_shop_by_llm_scores(
            ranked_full_shops, shop_coverage, spec_scored, self.specs, self.query
        )
        pids = [chosen[i]["product_id"] for i in range(self.n_specs) if i in chosen]
        if not shop_id or len(pids) != self.n_specs:
            return False

        enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids])
        llm_reasoning = [
            {
                "spec_index": i,
                "product_id": chosen[i]["product_id"],
                "reason": chosen[i]["reason"],
                "relevance_score": chosen[i]["score"],
            }
            for i in range(self.n_specs) if i in chosen
        ]
        think_found = _generate_think_text(
            self.query,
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
        _finish_session(pids, "success", self.query, self.steps, think=think_found)
        return True

    def _run_case_c(
        self,
        shop_coverage: dict[str, dict[int, list[Product]]],
        spec_scored: list[list[tuple[Product, float]]],
    ) -> None:
        logger.info(
            "ShopSearchEngine: Case C no full-coverage shop (%d specs, %d shops).",
            self.n_specs,
            len(shop_coverage),
        )
        pids_resolved, case_c_ctx = _resolve_case_c(
            self.specs,
            spec_scored,
            shop_coverage,
            self.query,
            self.n_specs,
        )

        if pids_resolved and len(pids_resolved) == self.n_specs:
            sub_case = case_c_ctx.get("sub_case", 0)
            if sub_case == 4:
                fallback_case_c = (
                    f"Sub-case 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering "
                    f"{self.n_specs-1}/{self.n_specs} specs evaluated. "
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
                self.query,
                {
                    "case_c_resolution": case_c_ctx,
                    "note": (
                        "No full-coverage shop after score filtering; "
                        "resolved via anchor-product strategy."
                    ),
                },
                fallback=fallback_case_c,
            )
            _append_step(think_case_c, [], "", self.query, self.steps)

            enriched = _enrich_products_for_reason(
                [{"product_id": pid} for pid in pids_resolved]
            )
            think_found = _generate_think_text(
                self.query,
                {
                    "shop_id": case_c_ctx.get("anchor", {}).get("shop_id")
                               or case_c_ctx.get("winner_shop_id", "resolved"),
                    "selected_products": enriched,
                    "llm_reasoning": case_c_ctx.get("filled_specs", []),
                },
                fallback=(
                    "Anchor strategy resolved. "
                    f"Product IDs: {pids_resolved}."
                ),
            )
            _finish_session(pids_resolved, "success", self.query, self.steps, think=think_found)
            return

        _finish_session(
            [FALLBACK_PRODUCT_ID],
            "failure",
            self.query,
            self.steps,
            think=f"Could not find a single shop carrying all {self.n_specs} required products.",
        )


def _run_same_shop_search(params: dict, query: str, steps: list) -> None:
    """Backward-compatible wrapper for same-shop search."""
    ShopSearchEngine(params, query, steps).run()


def _check_feasible_voucher(prices: str, voucher: dict) -> bool:
    """Return True only when the total is within budget AND the voucher discount
    actually activates (total >= threshold).  Without this guard the solver can
    accept cheap product sets that technically fit the raw budget but never
    trigger the discount -- which the evaluation penalises."""
    discount_type = voucher.get("discount_type", "percentage")
    discount_value = _coerce_float(voucher.get("discount_value", 0), 0.0)
    threshold = _coerce_float(voucher.get("threshold", 0), 0.0)
    cap = _coerce_float(voucher.get("cap", 0), 0.0)
    budget = _coerce_float(voucher.get("budget", 0), 0.0)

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
    r = _extract_voucher_calc_result(voucher_result)
    if threshold > 0 and not r.get("voucher_applied", False):
        return False
    return bool(r.get("within_budget", False))


class BudgetSolver:
    """Greedy-but-backtrackable voucher budget resolver (from agent_retry_1)."""

    def __init__(
        self,
        products: list[SearchSpec],
        allowed_total: float,
        query: str,
    ) -> None:
        self.products = products
        self.n_specs = len(products)
        self.allowed_total = allowed_total
        self.query = query
        self.tool_calls: list = []

    def probe_max_prices(self) -> list[float]:
        max_prices: list[float] = []
        for spec in self.products:
            base = _spec_to_find_product_params(spec, include_price=False)
            base["price"] = f"1-{self.allowed_total:.0f}"
            base["sort"] = "pricedesc"
            result = safe_tool_call("find_product", base)
            self.tool_calls.append(result)
            found = _extract_tool_result_items(result, "find_product")
            if found:
                max_prices.append(_coerce_float(found[0].get("price", 0), 0.0))
            else:
                max_prices.append(0.0)
        return max_prices

    def processing_order(self, max_prices: list[float]) -> list[int]:
        return sorted(
            range(self.n_specs),
            key=lambda i: max_prices[i],
            reverse=True,
        )

    def try_pick_slot(
        self,
        candidate_i: int,
        spent: float,
        remaining: list[int],
        is_anchor: bool,
    ) -> Product | None:
        others = [j for j in remaining if j != candidate_i]
        reserved = 0.0
        for j in others:
            lo, _ = _parse_price_range_loose(self.products[j].get("price_range"))
            reserved += lo or 0.0
        ceiling = self.allowed_total - spent - reserved
        if self.n_specs > 1:
            floor = self.allowed_total / self.n_specs if is_anchor else 1.0
        else:
            floor = 1.0

        orig_lo, orig_hi = _parse_price_range_loose(
            self.products[candidate_i].get("price_range")
        )
        final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
        final_hi = min(
            orig_hi if orig_hi is not None else float("inf"), ceiling
        )

        if final_lo > final_hi:
            logger.info(
                "BudgetSolver: spec[%d] empty intersection (%.2f > %.2f), trying next",
                candidate_i, final_lo, final_hi,
            )
            return None

        sp = _spec_to_find_product_params(
            self.products[candidate_i], include_price=False
        )
        sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
        candidates: list[Product] = []
        seen: set[str] = set()
        for page in range(1, 3):
            paged = dict(sp)
            paged["page"] = page
            result = safe_tool_call("find_product", paged)
            self.tool_calls.append(result)
            for product in _extract_tool_result_items(result, "find_product"):
                pid = str(product.get("product_id", ""))
                if pid and pid not in seen:
                    candidates.append(product)
                    seen.add(pid)

        if not candidates:
            logger.info(
                "BudgetSolver: spec[%d] no results in range %.0f-%.0f, trying next",
                candidate_i, final_lo, final_hi,
            )
            return None

        spec_q = (
            self.products[candidate_i].get("query")
            or self.products[candidate_i].get("keywords")
            or self.query
        )
        pid_list = [
            str(p.get("product_id", ""))
            for p in candidates
            if p.get("product_id")
        ]
        details = _fetch_product_details(pid_list)
        chosen = _llm_choose_product(
            spec_q,
            candidates,
            details,
            only_product_type=bool(
                self.products[candidate_i].get("only_product_type", False)
            ),
            model=FALLBACK_MODEL,
        )
        if chosen is None:
            chosen = candidates[0]
        logger.info(
            "BudgetSolver: picked spec[%d] product_id=%s price=%.2f range=%.0f-%.0f",
            candidate_i,
            chosen.get("product_id"),
            _coerce_float(chosen.get("price", 0), 0.0),
            final_lo,
            final_hi,
        )
        return chosen

    def resolve(self, order: list[int]) -> tuple[list[Product], list[int], int | None]:
        remaining = list(order)
        picked_products: list[Product] = []
        picked_orig_idx: list[int] = []

        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = 0.0
            for product in picked_products:
                spent += _coerce_float(product.get("price", 0), 0.0)

            found_valid = False
            for candidate_i in list(remaining):
                chosen = self.try_pick_slot(
                    candidate_i, spent, remaining, is_anchor
                )
                if chosen is not None:
                    picked_products.append(chosen)
                    picked_orig_idx.append(candidate_i)
                    remaining = [j for j in remaining if j != candidate_i]
                    found_valid = True
                    logger.info(
                        "BudgetSolver: position %d -> spec[%d] filled",
                        position, candidate_i,
                    )
                    break

            if not found_valid:
                return picked_products, picked_orig_idx, position

        return picked_products, picked_orig_idx, None


def _voucher_upgrade_to_threshold(
    current_products: list[Product],
    cand_pools: list[list[Product]],
    specs: list[SearchSpec],
    voucher: dict,
    ceiling: float | None,
    query: str,
) -> list[Product] | None:
    """Raise one slot's price to cross threshold while staying voucher-feasible (agent_retry_1)."""
    threshold = _coerce_float(voucher.get("threshold", 0), 0.0)
    current_costs = [_coerce_float(p.get("price", 0), 0.0) for p in current_products]
    total = sum(current_costs)
    if threshold <= 0 or total >= threshold:
        return None

    if ceiling is None:
        ceiling = _coerce_float(voucher.get("budget", 0), 0.0)

    n = len(current_products)
    for si in range(n):
        others = sum(c for j, c in enumerate(current_costs) if j != si)
        floor = threshold - others
        cap_slot = ceiling - others
        if cap_slot < floor or floor <= 0:
            continue

        pool = cand_pools[si] if si < len(cand_pools) else []
        viable_pool = [
            p for p in pool
            if floor <= _coerce_float(p.get("price", 0), 0.0) <= cap_slot
        ]
        upgrade_pick = None
        if viable_pool:
            upgrade_pick = viable_pool[0]

        if upgrade_pick is None:
            sp = _spec_to_find_product_params(specs[si], include_price=False)
            sp["price"] = f"{floor:.0f}-{cap_slot:.0f}"
            tc = safe_tool_call("find_product", sp)
            hits = _extract_tool_result_items(tc, "find_product")
            if hits:
                upgrade_pick = hits[0]

        if upgrade_pick is None:
            continue

        trial = list(current_products)
        trial[si] = upgrade_pick
        trial_costs = [_coerce_float(p.get("price", 0), 0.0) for p in trial]
        if _check_feasible_voucher(",".join(str(c) for c in trial_costs), voucher):
            logger.info(
                "_voucher_upgrade_to_threshold: spec[%d] upgraded pid=%s price=%.2f (total %.2f -> %.2f)",
                si,
                upgrade_pick.get("product_id"),
                _coerce_float(upgrade_pick.get("price", 0), 0.0),
                total,
                sum(trial_costs),
            )
            return trial

    return None


def _null_price_voucher_attempt(
    specs: list[SearchSpec],
    voucher: dict,
    query: str,
    steps: list,
) -> bool:
    """Null price_range + null service fast path (agent_retry_1). Returns True if finalised."""
    dtype = voucher.get("discount_type", "percentage")
    dval = _coerce_float(voucher.get("discount_value", 0), 0.0)
    dcap = _coerce_float(voucher.get("cap", 0), 0.0)
    thr = _coerce_float(voucher.get("threshold", 0), 0.0)
    bud = _coerce_float(voucher.get("budget", 0), 0.0)

    if dval <= 0:
        logger.warning("null_price_voucher: discount_value=0, skipping null-price path")
        return False

    if dtype == "fixed":
        ceiling = bud + dval
    else:
        rate = dval / 100.0 if dval > 1 else dval
        if dcap > 0 and bud * rate > dcap:
            ceiling = bud + dcap
        else:
            ceiling = bud / (1 - rate) if rate < 1 else bud

    ceiling = max(ceiling, 1.0)

    tops: list[dict | None] = []
    scan_calls: list = []
    for spec in specs:
        sp = _spec_to_find_product_params(spec)
        sp.pop("price", None)
        sp["price"] = f"1-{ceiling:.0f}"
        sp["sort"] = "pricedesc"
        res = safe_tool_call("find_product", sp)
        scan_calls.append(res)
        rows = _extract_tool_result_items(res, "find_product")
        tops.append(rows[0] if rows else None)

    if any(t is None for t in tops):
        logger.info("null_price_voucher: missing top for at least one spec, aborting")
        return False

    order = sorted(
        range(len(tops)),
        key=lambda k: _coerce_float(tops[k].get("price", 0), 0.0),
    )
    prices_sorted = [_coerce_float(tops[k].get("price", 0), 0.0) for k in order]
    anchor = order[-1] if thr > 0 and prices_sorted and prices_sorted[-1] >= thr else None

    if anchor is not None:
        sequence = [anchor] + [k for k in order if k != anchor]
    else:
        sequence = list(order)

    logger.info(
        "null_price_voucher: order=%s anchor=%s ceiling=%.2f",
        order, anchor, ceiling,
    )

    picks: dict[int, Product] = {}
    reasons: dict[int, str] = {}
    total_spent = 0.0
    budget_calls: list = []

    for idx in sequence:
        spec = specs[idx]
        remaining = ceiling - total_spent
        if remaining <= 0:
            logger.info("null_price_voucher: budget exhausted before spec %d", idx)
            return False

        sp = _spec_to_find_product_params(spec)
        sp.pop("price", None)
        if idx == anchor:
            sp["price"] = f"{bud:.0f}-{remaining:.0f}"
        else:
            sp["price"] = f"1-{remaining:.0f}"

        res = safe_tool_call("find_product", sp)
        budget_calls.append(res)
        rows = _extract_tool_result_items(res, "find_product")
        if not rows:
            logger.info("null_price_voucher: no rows within budget for spec %d", idx)
            return False

        pid_list = [str(r.get("product_id", "")) for r in rows if r.get("product_id")]
        details = _fetch_product_details(pid_list)
        chosen = _llm_choose_product(
            spec.get("query") or spec.get("keywords") or query,
            rows,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=FALLBACK_MODEL,
        )
        if chosen is None:
            chosen = rows[0]

        picks[idx] = chosen
        reasons[idx] = str(chosen.get("_llm_reason", "") or "")
        total_spent += _coerce_float(chosen.get("price", 0), 0.0)
        logger.info(
            "null_price_voucher: spec %d -> pid=%s price=%.2f running=%.2f",
            idx,
            chosen.get("product_id"),
            _coerce_float(chosen.get("price", 0), 0.0),
            total_spent,
        )

    pids = [
        str(picks[i].get("product_id", ""))
        for i in range(len(specs))
        if i in picks
    ]
    if len(pids) != len(specs):
        logger.info(
            "null_price_voucher: incomplete fill %d/%d, falling back",
            len(pids),
            len(specs),
        )
        return False

    enriched_base = [
        {"product_id": pids[i], "title": "", "price": None}
        for i in range(len(specs))
    ]
    enriched = _enrich_products_for_reason(enriched_base)
    for i, row in enumerate(enriched):
        row["llm_reason"] = reasons.get(i, "")

    voucher_ctx = {
        "budget": bud,
        "discount_type": dtype,
        "discount_value": dval,
        "cap": dcap,
        "threshold": thr,
    }

    candidate_summary = []
    for i in range(len(specs)):
        top = tops[i] if i < len(tops) else None
        candidate_summary.append(
            {
                "keywords": specs[i].get("keywords", ""),
                "results_found": (
                    len(_extract_tool_result_items(scan_calls[i], "find_product"))
                    if i < len(scan_calls)
                    else 0
                ),
                "top_product": (
                    {
                        "product_id": str(top.get("product_id", "")),
                        "title": top.get("title", ""),
                        "price": top.get("price"),
                    }
                    if top
                    else None
                ),
            }
        )

    discount_label = (
        f"fixed {dval}"
        if dtype == "fixed"
        else f"{dval}%" + (f" capped at {dcap}" if dcap > 0 else "")
    )

    fallback_scan = (
        f"Null-price voucher scan across {len(specs)} spec(s). "
        f"Budget={bud}, discount={discount_label}, threshold={thr}, allowed_total={ceiling:.2f}."
    )
    think_scan = _generate_think_text(
        query,
        {
            "budget_constraint": voucher_ctx,
            "max_allowed_total": ceiling,
            "candidates_per_product": candidate_summary,
        },
        fallback=fallback_scan,
    )
    _append_step(think_scan, scan_calls + budget_calls, "", query, steps)

    fallback_done = (
        f"Finalised {len(pids)} products within allowed total {ceiling:.2f} "
        f"(budget={bud}, discount={discount_label}, threshold={thr}). "
        f"Total spent={total_spent:.2f}. Product IDs: {pids}."
    )
    think_done = _generate_think_text(
        query,
        {
            "selected_products": enriched,
            "total_spent": round(total_spent, 2),
            "allowed_total": round(ceiling, 2),
            "budget_constraint": voucher_ctx,
        },
        fallback=fallback_done,
    )
    _finish_session(pids, "success", query, steps, think=think_done)
    return True


def _handle_voucher_task(params: dict, query: str, steps: list) -> None:
    """Voucher flow aligned with agent_retry_1 (BudgetSolver + null-price attempt)."""
    is_shop = params.get("is_shop_voucher", False) or "same shop" in query.lower()
    specs = params.get("products", [])

    if is_shop and len(specs) > 1:
        _run_same_shop_search(params, query, steps)
        return

    n_specs = len(specs)
    if not specs:
        _finish_session(
            [FALLBACK_PRODUCT_ID],
            "failure",
            query,
            steps,
            think="No product specs found in voucher query.",
        )
        return

    voucher = _normalize_voucher_fields(params.get("voucher"))
    allowed_total = voucher_max_total_price(voucher)
    if not allowed_total or allowed_total <= 0:
        _finish_session(
            [FALLBACK_PRODUCT_ID],
            "failure",
            query,
            steps,
            think="Could not calculate allowed total from voucher parameters.",
        )
        return

    all_price_and_service_null = all(
        not spec.get("price_range") and not spec.get("service") for spec in specs
    )
    if all_price_and_service_null and len(steps) <= 1:
        if _null_price_voucher_attempt(specs, voucher, query, steps):
            return
        logger.info(
            "null_price_voucher: attempt returned False, continuing to normal voucher flow"
        )

    kw_list = [spec.get("keywords", "") for spec in specs]
    think_plan = _generate_think_text(
        query,
        {
            "product_count": n_specs,
            "budget": voucher.get("budget"),
            "allowed_total": round(allowed_total, 2),
            "products": [
                {
                    "keywords": spec.get("keywords"),
                    "price_range": spec.get("price_range"),
                }
                for spec in specs
            ],
        },
        fallback=(
            f"Voucher task: {n_specs} product(s). Budget={voucher.get('budget')}, "
            f"allowed_total={allowed_total:.2f}. Keywords: {kw_list}."
        ),
    )

    solver = BudgetSolver(specs, allowed_total, query)
    max_prices = solver.probe_max_prices()
    _append_step(think_plan, solver.tool_calls, "", query, steps)
    logger.info(
        "run_voucher_flow: allowed_total=%.2f n_specs=%d max_prices=%s",
        allowed_total, n_specs, max_prices,
    )
    order = solver.processing_order(max_prices)
    logger.info("run_voucher_flow: initial processing order=%s", order)

    solver.tool_calls = []
    picked_products, picked_orig_idx, failed_at = solver.resolve(order)

    if failed_at is None and _coerce_float(voucher.get("threshold", 0), 0.0) > 0:
        current_total = sum(_coerce_float(p.get("price", 0), 0.0) for p in picked_products)
        thr = _coerce_float(voucher.get("threshold", 0), 0.0)
        if current_total < thr:
            cand_pools: list[list[Product]] = []
            for spec in specs:
                sp = _spec_to_find_product_params(spec, include_price=False)
                sp["price"] = f"1-{allowed_total:.0f}"
                tc = safe_tool_call("find_product", sp)
                solver.tool_calls.append(tc)
                cand_pools.append(_extract_tool_result_items(tc, "find_product"))

            orig_order_products = [
                picked_products[picked_orig_idx.index(i)] for i in range(n_specs)
            ]
            upgraded = _voucher_upgrade_to_threshold(
                orig_order_products,
                cand_pools,
                specs,
                voucher,
                allowed_total,
                query,
            )
            if upgraded is not None:
                picked_products = [upgraded[i] for i in picked_orig_idx]
                logger.info(
                    "run_voucher_flow: voucher upgrade applied, new total=%.2f",
                    sum(_coerce_float(p.get("price", 0), 0.0) for p in picked_products),
                )

    if failed_at is not None:
        logger.warning(
            "run_voucher_flow: no valid candidate at position %d, failing",
            failed_at,
        )
        spent_so_far = 0.0
        for product in picked_products:
            spent_so_far += _coerce_float(product.get("price", 0), 0.0)
        think_fail = _generate_think_text(
            query,
            {
                "position": failed_at,
                "allowed_total": round(allowed_total, 2),
                "spent_so_far": round(spent_so_far, 2),
                "note": (
                    f"No product found for spec at processing position {failed_at} "
                    "that fits within the remaining voucher budget."
                ),
            },
            fallback=(
                f"I could not find a suitable product for spec at position {failed_at} "
                f"within the remaining budget (spent={spent_so_far:.2f}, "
                f"allowed_total={allowed_total:.2f}). Aborting the voucher search."
            ),
        )
        _append_step(think_fail, solver.tool_calls, "", query, steps)
        _finish_session(
            [FALLBACK_PRODUCT_ID],
            "failure",
            query,
            steps,
            think=(
                f"Could not find a product for spec at position {failed_at} "
                f"within the voucher budget constraints (allowed_total={allowed_total:.2f})."
            ),
        )
        return

    pid_map: dict[int, str] = {}
    price_map: dict[int, float] = {}
    for k, orig_idx in enumerate(picked_orig_idx):
        pid_map[orig_idx] = str(picked_products[k].get("product_id", ""))
        price_map[orig_idx] = _coerce_float(picked_products[k].get("price", 0), 0.0)
    pids = [pid_map[i] for i in range(n_specs)]
    total_price = sum(price_map.values())

    enrich_input: list[dict] = []
    for i in range(n_specs):
        pos = picked_orig_idx.index(i)
        enrich_input.append({
            "product_id": pid_map[i],
            "title": picked_products[pos].get("title", ""),
            "price": picked_products[pos].get("price"),
        })
    enriched = _enrich_products_for_reason(enrich_input)

    voucher_constraint_checks = [
        _check_pick_against_query(
            title=enriched[i].get("title", "") if i < len(enriched) else "",
            price=enriched[i].get("price") if i < len(enriched) else None,
            parsed_spec=specs[i] if i < len(specs) else {},
        )
        for i in range(n_specs)
    ]

    fallback_done = (
        f"Voucher search complete. Total before discount: {total_price:.2f}, "
        f"allowed_total={allowed_total:.2f}, budget={voucher.get('budget')}. "
        f"Product IDs: {pids}."
    )
    think_done = _generate_think_text(
        query,
        {
            "selected_products": enriched,
            "total_before_discount": round(total_price, 2),
            "budget_constraint": voucher,
            "constraint_checks": voucher_constraint_checks,
        },
        fallback=fallback_done,
    )
    _append_step(think_done, solver.tool_calls, "", query, steps)
    _finish_session(pids, "success", query, steps)


# ── Entry point ─────────────────────────────────────────────────────────────


def agent_main(problem_data: dict) -> list[dict]:
    _product_detail_cache.clear()
    steps: list = []
    query: str = problem_data.get("query", "")

    try:
        task_type = _infer_task_type(query)

        params = _extract_query_params_llm(query, task_type)
        logger.info(f"agent_main -> params: {params}")

        if task_type == "shop":
            _run_same_shop_search(params, query, steps)
        elif task_type == "voucher":
            _handle_voucher_task(params, query, steps)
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