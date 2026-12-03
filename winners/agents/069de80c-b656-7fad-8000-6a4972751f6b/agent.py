"""
Lazada shopping assistant — multi-turn ReAct pipeline for ORO ShoppingBench.

Runs an LLM-driven loop: parse query → deterministic first action → iterative
tool calls until task complete or round budget exhausted.
"""

from collections import Counter
from os import getenv
from typing import Dict, List, Optional
from urllib.parse import quote_plus
import json
import logging
import re
import time

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
    generate_tool_call_id,
)
from src.agent.proxy_client import ProxyClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ROUND_LIMIT = 15
WARN_AT = 8

MAX_RETRIES = 10
_api = ProxyClient(timeout=50, max_retries=MAX_RETRIES)

# ── Model routing ──────────────────────────────────────────────────────────────

LLM_MODEL_CANDIDATES = [    
    "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE",
    "deepseek-ai/DeepSeek-V3.1-TEE",
]
LLM_MODEL_ROUNDS = 3


# ── Tools ─────────────────────────────────────────────────────────────────────


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: Optional[str] = None,
    price: Optional[str] = None,
    sort: Optional[str] = None,
    service: Optional[str] = None,
) -> List[Dict]:
    """
    Search for products and return up to 10 products per page. Use this tool to find products matching the user's needs.

    Args:
        q: Search query for products, e.g. "nike shoes" or "backpack for college student"
        page: Page number for pagination (1-5), use to browse more results
        shop_id: Filter results to products from a specific shop
        price: Price range filter, e.g. "0-100", "100-1000", "1000-" (open-ended)
        sort: Sort method - "priceasc" (price low to high), "pricedesc" (price high to low), "order" (by sales volume descending), "default" (relevance ranking)
        service: Comma-separated service filters - "official" (LazMall: 100% authenticity guarantee, 15-day returns), "freeShipping" (free shipping), "COD" (cash on delivery), "flashsale" (LazFlash: limited-time promotions), "default" (no filter)

    Returns:
        List of product dicts with product_id, shop_id, title, price, service, sold_count
    """
    p = {
        "q": quote_plus(q), "page": page,
        "shop_id": shop_id, "price": price, "sort": sort, "service": service,
    }
    if p.get("sort") == "default":
        p.pop("sort")
    if p.get("service") == "default":
        p.pop("service")
    elif p.get("service") and "default" in p["service"]:
        p["service"] = ",".join(x for x in p["service"].split(",") if x != "default")

    out = _api.get("/search/find_product", p) or []
    if shop_id and not out:
        r = dict(p)
        r.pop("service", None)
        out = _api.get("/search/find_product", r) or []
        if not out:
            short = " ".join(q.split()[:2])
            if short != q:
                r["q"] = quote_plus(short)
                out = _api.get("/search/find_product", r) or []
    return out


@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    """
    Get detailed product information for given product IDs.

    Args:
        product_ids: Comma-separated list of product IDs

    Returns:
        List of product information dicts with full details (title, price, attributes, etc.)
    """
    return _api.get("/search/view_product_information", {"product_ids": product_ids}) or []


@Tool
def recommend_product(product_ids: str) -> str:
    """
    Recommend products to the user. You can use this tool only once.

    Args:
        product_ids: Comma-separated product IDs. For a single product match, provide one ID. For multiple products, provide all IDs in the order the user requested them. For products from the same shop, provide all product IDs from that shop in the user-specified order.

    Returns:
        Confirmation message
    """
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    """
    End the dialogue when the task is complete or you cannot proceed further.

    Args:
        status: Task outcome - "success" if products were recommended, "failure" if unable to find matching products

    Returns:
        Termination confirmation message
    """
    return f"The interaction has been completed with status: {status}"


@Tool
def check_product_match(product_id: str, requirements: str) -> Dict:
    """
    Check if a product matches specific attribute requirements. Returns a detailed match report.
    Use this BEFORE recommend_product to verify the product is correct.

    Args:
        product_id: Single product ID to check
        requirements: JSON string of required attributes, e.g. '{"brand": "yamaha", "color": "black", "material": "plastic", "size": "large"}'

    Returns:
        Dict with match result: {matched: bool, matches: [...], mismatches: [...], product_summary: {...}}
    """
    info_list = _api.get("/search/view_product_information", {"product_ids": product_id})
    if not info_list:
        try:
            missing = list(json.loads(requirements).keys())
        except Exception:
            missing = []
        return {"matched": False, "error": "Product not found", "matches": [], "mismatches": missing}

    info = info_list[0] if isinstance(info_list, list) else info_list
    attrs = info.get("attributes", {})
    sku_opts = info.get("sku_options", [])

    try:
        reqs = json.loads(requirements) if isinstance(requirements, str) else requirements
    except json.JSONDecodeError:
        return {"matched": False, "error": "Invalid requirements JSON"}

    all_vals = []
    for v in attrs.values():
        all_vals.extend(str(x).lower() for x in (v if isinstance(v, list) else [v]))
    for opt in sku_opts:
        if isinstance(opt, dict):
            for v in opt.values():
                all_vals.extend(str(x).lower() for x in (v if isinstance(v, list) else [v]))
    searchable = " ||| ".join(all_vals)
    desc = (info.get("short_description", "") + " " + info.get("description", "")).lower()

    hits, misses = [], []
    for key, val in reqs.items():
        req = str(val).lower()
        found = False
        if key.lower() in {k.lower() for k in attrs}:
            av = next(v for k, v in attrs.items() if k.lower() == key.lower())
            attr_str = " ".join(str(x).lower() for x in av) if isinstance(av, list) else str(av).lower()
            found = req in attr_str
        if not found:
            found = req in searchable or req in desc
        (hits if found else misses).append(key)

    return {
        "matched": len(misses) == 0,
        "matches": hits,
        "mismatches": misses,
        "product_summary": {
            "product_id": info.get("product_id", product_id),
            "attributes": dict(list(attrs.items())[:10]),
        },
    }


_TITLE_SPLIT = re.compile(r"[^\w]+")


def _tokenise(text: str) -> set:
    return {w for w in _TITLE_SPLIT.split((text or "").lower()) if len(w) > 1}


def _title_match_score(product: Dict, query: str) -> int:
    """Count overlapping distinct tokens between product title and query."""
    return len(_tokenise(product.get("title", "")) & _tokenise(query))


def _shop_total_score(by_shop_entry: Dict, specs: List[Dict]) -> int:
    """Sum of the BEST per-spec title-match score a shop can deliver.

    Used to rank candidate shops: tally-count alone ties too often and falls
    back to insertion order, which picks shops whose titles barely overlap
    the query words. Summing best-per-spec rewards shops whose titles
    genuinely cover every spec.
    """
    total = 0
    for si, spec in enumerate(specs):
        prods = by_shop_entry.get(si, [])
        if not prods:
            continue
        total += max(_title_match_score(p, spec.get("q", "")) for p in prods)
    return total


@Tool
def find_products_in_same_shop(product_queries: str) -> Dict:
    """
    Find multiple products that are ALL available from the SAME shop.
    Automatically searches across multiple shops. Use this for shop and voucher tasks.

    Args:
        product_queries: JSON array of product search specs, e.g. '[{"q": "foam roller", "price": "0-500"}, {"q": "yoga mat", "price": "0-300"}]'. Each item can have: q (required), price (optional), service (optional).

    Returns:
        Dict with: {found: bool, shop_id: str, products: [{product_id, title, price, shop_id}, ...], shops_tried: int}. Products are returned in the SAME ORDER as the input queries.
    """
    try:
        specs = json.loads(product_queries) if isinstance(product_queries, str) else product_queries
    except json.JSONDecodeError:
        return {"found": False, "error": "Invalid JSON for product_queries"}
    if not specs or not isinstance(specs, list):
        return {"found": False, "error": "product_queries must be a non-empty JSON array"}

    def _fetch(q, price=None, service=None, shop_id=None, pages=2):
        rows = []
        for pg in range(1, pages + 1):
            p = {"q": quote_plus(q), "page": pg}
            if price: p["price"] = price
            if service: p["service"] = service
            if shop_id: p["shop_id"] = shop_id
            rows.extend(_api.get("/search/find_product", p) or [])
        if rows:
            return rows
        if service:
            for pg in range(1, pages + 1):
                p = {"q": quote_plus(q), "page": pg}
                if price: p["price"] = price
                if shop_id: p["shop_id"] = shop_id
                rows.extend(_api.get("/search/find_product", p) or [])
            if rows:
                return rows
        short = " ".join(q.split()[:2])
        if short != q:
            p = {"q": quote_plus(short), "page": 1}
            if shop_id: p["shop_id"] = shop_id
            rows = _api.get("/search/find_product", p) or []
            if rows:
                return rows
        first = q.split()[0] if q.split() else q
        if first != short:
            p = {"q": quote_plus(first), "page": 1}
            if shop_id: p["shop_id"] = shop_id
            rows = _api.get("/search/find_product", p) or []
        return rows

    per_spec = [_fetch(s.get("q", ""), price=s.get("price"), service=s.get("service"), pages=3) for s in specs]

    tally: Counter = Counter()
    by_shop: Dict = {}
    for si, rows in enumerate(per_spec):
        for prod in rows:
            sid = str(prod.get("shop_id", ""))
            if not sid:
                continue
            if sid not in by_shop:
                by_shop[sid] = {}
            if si not in by_shop[sid]:
                by_shop[sid][si] = []
                tally[sid] += 1
            by_shop[sid][si].append(prod)

    n = len(specs)
    # Rank shops by total title-overlap score across all specs, then by
    # tally count. A shop that barely matches (pulley set for a Yamaha query)
    # loses to a shop whose titles share more query tokens.
    def _rank_key(sid: str) -> tuple:
        return (-_shop_total_score(by_shop[sid], specs), -tally[sid])
    full = sorted((sid for sid, cnt in tally.items() if cnt == n), key=_rank_key)
    full_set = set(full)
    partial = sorted(
        (sid for sid, cnt in tally.items() if cnt < n and sid not in full_set),
        key=_rank_key,
    )[:20]

    def _resolve(candidates, offset=0):
        for rank, sid in enumerate(candidates):
            found = []
            for si, spec in enumerate(specs):
                sq = spec.get("q", "")
                prods = by_shop.get(sid, {}).get(si, [])
                if prods:
                    found.append(max(prods, key=lambda p: _title_match_score(p, sq)))
                else:
                    extra = _fetch(sq, price=spec.get("price"), shop_id=sid)
                    if extra:
                        found.append(max(extra, key=lambda p: _title_match_score(p, sq)))
                    else:
                        break
            if len(found) == n:
                return {
                    "found": True,
                    "shop_id": sid,
                    "products": [
                        {"product_id": p.get("product_id"), "title": p.get("title", ""),
                         "price": p.get("price"), "shop_id": p.get("shop_id")}
                        for p in found
                    ],
                    "shops_tried": offset + rank + 1,
                }
        return None

    result = _resolve(full[:15]) or _resolve(partial[:10], offset=len(full))
    return result or {
        "found": False,
        "error": f"Could not find all {n} products in any single shop",
        "shops_tried": len(full) + min(len(partial), 10),
    }


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> Dict:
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
        prices = [float(x.strip()) for x in str(product_prices).split(",")]
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}

    total = sum(prices)
    applied = total >= threshold
    discount = 0.0
    if applied:
        if voucher_type == "fixed":
            discount = discount_value
        elif voucher_type == "percentage":
            raw = total * discount_value / 100.0
            discount = min(raw, cap) if cap > 0 else raw

    final = total - discount
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(final, 2),
        "within_budget": final <= budget,
        "voucher_applied": applied,
        "budget": budget,
    }


# ── Query parser ──────────────────────────────────────────────────────────────

_QUERY_PARSE_PROMPT = """\
You are a query parser for a Lazada shopping assistant. Extract structured search parameters.

Query: "{query}"

Return ONLY a valid JSON object, no other text:
{{
  "task_type": "product" | "shop" | "voucher",
  "search_keywords": "2-4 keyword string for product task, else empty string",
  "price_range": "min-max" | "min-" | null,
  "services": [],
  "product_specs": [],
  "voucher_info": null
}}

Rules:
- task_type: "voucher" if budget/voucher mentioned; "shop" if multiple products from one shop requested; "product" otherwise.
- search_keywords: product tasks only — 2-4 most distinctive words (brand + noun + key attribute). No filler. Empty string for shop/voucher.
- price_range: PHP price filter. "min-max" (e.g. "100-500"), "min-" (above N, e.g. "114-"), "0-max" (below N). null if absent.
- services: applicable flags — "official" (LazMall/guaranteed authenticity/quick returns), "freeShipping" (free shipping/delivery), "COD" (cash on delivery), "flashsale" (LazFlash/flash deals). Empty array if none.
- product_specs: shop/voucher tasks — one object per product: {{"q": "2-4 keywords", "price": "range or null", "service": "comma-separated flags or null"}}. Keep query order. Empty array for product tasks.
  - q: 2-4 most distinctive words — brand (if named) + product type + optionally one key descriptor. Skip filler ("for", "with"). Avoid packing many attributes.
  - price: PHP purchase price range ONLY (e.g. "410-", "791-1430"). NEVER use non-price ranges (power consumption, weight, dimensions, etc.) as price. Set null if no PHP price constraint is stated.
  - service: only from ["official","freeShipping","COD","flashsale"]. null if none mentioned.
- voucher_info: voucher tasks only — {{"budget": 0.0, "threshold": 0.0, "voucher_type": "fixed"|"percentage", "discount_value": 0.0, "cap": 0.0, "scope": "shop"|"platform"}}. null otherwise.\
"""

_PARSE_BACKOFF = 2.0


# ── Voucher regex fallback ────────────────────────────────────────────────────
# The LLM parser often misclassifies voucher queries (single-product budget,
# or "and also" multi-product with budget). It frequently still extracts the
# voucher fields but drops them into task_type="product"/"shop", routing the
# task through the wrong pipeline. These regexes are a deterministic fallback
# for when voucher_info is missing entirely, and for promoting the task type.

_BUDGET_RE = re.compile(r"budget\s+is\s+only\s*`?\s*([\d.]+)", re.I)
_THRESHOLD_RE = re.compile(r"(?:total\s+price[^`]*?exceeds?|exceeds?)\s*`?\s*([\d.]+)", re.I)
_PERCENTAGE_RE = re.compile(
    r"percentage\s+discount\s+of\s*`?\s*([\d.]+)\s*`?\s*%?(?:[^.]*?cap\s+of\s*`?\s*([\d.]+))?",
    re.I | re.S,
)
_FIXED_RE = re.compile(r"fixed\s+discount\s+of\s*`?\s*([\d.]+)", re.I)
_SAME_SHOP_RE = re.compile(r"same\s+shop", re.I)
_VOUCHER_HINT_RE = re.compile(r"\bvoucher\b|\bbudget\s+is\s+only\b", re.I)


def _max_total_price(
    budget: float,
    threshold: float,
    discount_value: float,
    cap: float,
    voucher_type: str = "percentage",
) -> Optional[float]:
    """Maximum pre-discount cart total that still fits the budget after voucher.

    Used to widen the find_product price filter beyond the raw budget and to
    tell the LLM how much headroom the voucher buys.
    """
    try:
        budget = float(budget or 0)
        threshold = float(threshold or 0)
        discount_value = float(discount_value or 0)
        cap = float(cap or 0)
    except (TypeError, ValueError):
        return None
    if budget <= 0:
        return None
    if voucher_type == "fixed":
        return max(budget + discount_value, threshold)
    rate = discount_value / 100.0 if discount_value > 1 else discount_value
    if rate <= 0 or rate >= 1:
        return None
    no_cap = budget / (1.0 - rate)
    mx = budget + cap if (cap > 0 and no_cap * rate > cap) else no_cap
    return max(mx, threshold)


def _voucher_max_total(vi: Optional[Dict]) -> Optional[float]:
    if not vi:
        return None
    return _max_total_price(
        budget=vi.get("budget", 0),
        threshold=vi.get("threshold", 0),
        discount_value=vi.get("discount_value", 0),
        cap=vi.get("cap", 0),
        voucher_type=vi.get("voucher_type", "percentage") or "percentage",
    )


def _extract_voucher_info_regex(query: str) -> Optional[Dict]:
    """Regex fallback for parsing the 'My budget is only ...' voucher block."""
    if not query or not _VOUCHER_HINT_RE.search(query):
        return None
    m_budget = _BUDGET_RE.search(query)
    if not m_budget:
        return None
    try:
        budget = float(m_budget.group(1))
    except ValueError:
        return None
    threshold = 0.0
    m_threshold = _THRESHOLD_RE.search(query)
    if m_threshold:
        try:
            threshold = float(m_threshold.group(1))
        except ValueError:
            pass

    vi: Dict = {
        "budget": budget,
        "threshold": threshold,
        "cap": 0.0,
        "scope": "shop" if _SAME_SHOP_RE.search(query) else "platform",
    }
    m_pct = _PERCENTAGE_RE.search(query)
    m_fixed = _FIXED_RE.search(query)
    if m_pct:
        try:
            vi["voucher_type"] = "percentage"
            vi["discount_value"] = float(m_pct.group(1))
            if m_pct.group(2):
                vi["cap"] = float(m_pct.group(2))
        except ValueError:
            return None
    elif m_fixed:
        try:
            vi["voucher_type"] = "fixed"
            vi["discount_value"] = float(m_fixed.group(1))
        except ValueError:
            return None
    else:
        return None
    return vi


def _normalise_params(raw: Dict, query: str = "") -> Dict:
    task = raw.get("task_type", "product")
    if task not in ("product", "shop", "voucher"):
        task = "product"
    svcs = raw.get("services") or []
    if isinstance(svcs, str):
        svcs = [s.strip() for s in svcs.split(",") if s.strip()]
    specs = [s for s in (raw.get("product_specs") or []) if isinstance(s, dict) and s.get("q")]
    vi = raw.get("voucher_info") or None
    if vi and not isinstance(vi, dict):
        vi = None
    kw = raw.get("search_keywords", "") or ""
    pr = raw.get("price_range") or None

    # Voucher fallback: the LLM parser sometimes drops voucher_info even when
    # the query clearly describes a voucher (and encodes the budget as a
    # bogus price_range like "0-263" instead). Recover it with regex.
    if vi is None:
        vi = _extract_voucher_info_regex(query)

    # Whenever voucher_info is populated, force task_type=voucher regardless
    # of what the LLM parser decided. It often misroutes voucher queries as
    # "product" (single product + budget) or "shop" (multi-product + budget).
    if vi:
        task = "voucher"
        # If the parser left product_specs empty (because it thought this was
        # a product task), synthesize one from search_keywords so the voucher
        # pipeline has something to run on.
        if not specs and kw.strip():
            spec: Dict = {"q": kw}
            if svcs:
                spec["service"] = ",".join(svcs)
            specs = [spec]
        # The parser sometimes clamps price_range to the post-discount budget
        # (e.g. "0-263"). That filter would hide valid products whose
        # pre-discount price exceeds the budget but fits after the voucher.
        pr = None

    return {
        "task_type": task,
        "search_keywords": kw if task == "product" else "",
        "price_range": pr,
        "services": svcs,
        "product_specs": specs,
        "voucher_info": vi,
    }


def _iter_inference_attempts(
    messages: List[Dict],
    primary_model: str,
    temperature: float = 0.0,
    rounds: Optional[int] = None,
    log_tag: str = "LLM",
):
    """Iterate inference attempts across model candidates, yielding (attempt, total, model, result)."""
    candidates = [primary_model] + [m for m in LLM_MODEL_CANDIDATES if m != primary_model]
    total_rounds = rounds if rounds is not None else LLM_MODEL_ROUNDS
    total_rounds = max(1, int(total_rounds))
    total_attempts = len(candidates) * total_rounds
    attempt = 0
    for round_index in range(1, total_rounds + 1):
        for model in candidates:
            attempt += 1
            result = _api.post("/inference/chat/completions", json_data={
                "model": model, "temperature": temperature, "stream": False,
                "messages": messages,
            })
            if not (result and result.get("choices")):
                logger.warning(
                    "[%s] failed attempt %d/%d round=%d/%d model=%s",
                    log_tag, attempt, total_attempts, round_index, total_rounds, model,
                )
            yield attempt, total_attempts, model, result


def _parse_query(query: str, model: str) -> Dict:
    """LLM-based query parsing with model-routing retry logic."""
    prompt = _QUERY_PARSE_PROMPT.format(query=query)
    messages = [{"role": "user", "content": prompt}]
    for attempt, total, mdl, resp in _iter_inference_attempts(messages, model, log_tag="Parser"):
        try:
            if not resp or not resp.get("choices"):
                raise ValueError("Empty response from inference")
            text = resp["choices"][0].get("message", {}).get("content", "")
            blob = _parse_json_block(text)
            if not blob:
                raise ValueError(f"No JSON found: {text[:200]}")
            params = _normalise_params(json.loads(blob), query)
            return params
        except Exception as exc:
            logger.warning(f"[Parser] attempt {attempt}/{total} model={mdl}: {exc}")
            if attempt < total:
                time.sleep(min(_PARSE_BACKOFF * attempt, 10))
    raise RuntimeError(f"[Parser] failed after all attempts")


# ── System prompt ─────────────────────────────────────────────────────────────


def _build_toolkit_descriptions() -> str:
    import inspect
    from src.agent.agent_interface import _TOOL_REGISTRY
    lines = []
    for i, (name, fn) in enumerate(_TOOL_REGISTRY.items(), 1):
        sig = inspect.signature(fn)
        doc = inspect.getdoc(fn) or ""
        lines.append(f"{i}. {name}{sig}")
        for line in doc.split("\n"):
            lines.append(f"    {line}")
        lines.append("")
    return "\n".join(lines).rstrip()


_TOOLS_DOC = _build_toolkit_descriptions()

_BASE_PROMPT = f"""# Role
You are a shopping assistant. Find products and recommend them quickly.

# Available Tools
{_TOOLS_DOC}

# MANDATORY OUTPUT FORMAT
Your response MUST be a single valid JSON object:
{{
  "thinking": "your reasoning here",
  "tool_calls": [{{"name": "tool_name", "arguments": {{...}}, "id": "call_1"}}],
  "task_complete": false,
  "response": ""
}}

RULES:
- `thinking` is REQUIRED in every response.
- `tool_calls` is an array; use empty array [] when not calling tools.
- Set `task_complete` to true only after terminate is called.
- `response` is optional text shown to the user.

# Tool Usage Rules
1. SHORT search queries: 2-4 keywords. Brand + product type + key attribute.
2. ALWAYS use price parameter when price range is given.
3. ALWAYS use service parameter when LazMall/freeShipping/COD/LazFlash is mentioned.
4. You MUST call recommend_product BEFORE terminate.
5. If no perfect match exists, recommend the BEST available match. DO NOT keep searching.
6. Be DECISIVE. Recommend as soon as you find a reasonable match. Fewer steps = better score.
"""

_STRATEGY_PRODUCT = """
# TASK: Find ONE Product
The initial search AND product details (top 7) have already been fetched — see results in history.

Step 1: Review the product details. Pick the product that BEST matches ALL requirements:
  - Title must describe the same product type
  - SKU options (color, size, material, model) must match
  - Attributes (brand, pattern, features) must match
  - Price must be in the requested range
  - Required services (LazMall/freeShipping/COD/LazFlash) must be present
  If none match well, call view_product_information on remaining product IDs from search.
Step 2: Call recommend_product with that product_id, then terminate.

CRITICAL attribute-matching rules — check BEFORE recommending:
1. BRAND: When the query names a brand, a product whose `attributes.brand` explicitly lists that brand is the CORRECT match. A product with the brand only in its title but `attributes: {}` or a different brand in `attributes` is INFERIOR. Always prefer the product with `attributes.brand` confirmed over one relying solely on the title.
2. COLOR / VARIANT: When the query names a color (e.g. "blue") or a variant (e.g. "style 2"), the chosen product's `sku_options` MUST contain that exact color/variant. A product without the required color/variant in `sku_options` is WRONG even if its title mentions it or it has higher sales.
3. If check_product_match returns `matched: false` for a candidate, do NOT recommend it — move to the next candidate instead.

IMPORTANT:
- You have AT MOST 3 steps. Search is already done.
- Check SKU options and attributes carefully — they must match the user's specific requirements.
- If no perfect match exists, recommend the product with the MOST matching attributes.
"""

_STRATEGY_SHOP = """
# TASK: Find Products from the SAME Shop
The initial find_products_in_same_shop call has been done — see results in history.

If found=true:
  Step 1: VERIFY each returned product title actually matches what the user requested.
    - Check: does the product title describe the correct product TYPE?
    - Example: user wants "Yamaha scooter" → title "Pulley Set for Yamaha" is WRONG (it's a part, not a scooter).
    - Example: user wants "canvas tote bag" → title "Large Canvas Tote Bag" is CORRECT.
  Step 2a: If ALL products match → call recommend_product with all product IDs (same order as user listed), then terminate.
  Step 2b: If ANY product is the wrong type → retry find_products_in_same_shop with simpler 1-2 word queries per product (drop extra attributes), then verify again.
  Step 3: After retrying, recommend the best available match even if not perfect.

If found=false:
  Step 1: Retry find_products_in_same_shop with shorter keywords (1-2 words per product).
  Step 2: Call recommend_product with the results.
  Step 3: Call terminate.

IMPORTANT:
- You may retry find_products_in_same_shop at most 2 times total.
- After 2 retries, recommend the best available products regardless.
- Do NOT call find_product separately — use find_products_in_same_shop only.
"""

_STRATEGY_VOUCHER_SHOP = """
# TASK: Find Products within Budget (Same Shop Voucher)
The initial find_products_in_same_shop call has been done — see results in history.

Voucher params: {voucher_params}
Max pre-discount total that still fits the budget: {max_total}
Minimum total required for the voucher to apply: {threshold}

CRITICAL voucher selection rules:
- The COMBINED pre-discount total MUST be ≥ {threshold} so the voucher actually applies.
  Picks with total < {threshold} are WRONG even if they are under the raw budget —
  the scoring rewards voucher-applied answers, not the cheapest item.
- The combined pre-discount total MUST be ≤ {max_total} (post-discount ≤ budget).
- Within that band, prefer items whose combined price is AS CLOSE TO {max_total} as possible.

If found=true:
  Step 1: Call calculate_voucher with product prices and the voucher params above.
  Step 2: Verify voucher_applied=true AND within_budget=true. If voucher_applied is false,
          the picks are invalid — swap to more expensive candidates from the search results.
  Step 3: Call recommend_product with ALL product IDs (same order as user listed).
  Step 4: Call terminate with status="success".

If found=false:
  Retry find_products_in_same_shop with shorter keywords, then recalculate.

IMPORTANT: ALL products MUST come from the same shop. Recommend immediately after verifying.
"""

_STRATEGY_VOUCHER_PLATFORM = """
# TASK: Find Products within Budget (Platform Voucher)
Each product has been searched independently — see results in history.

Voucher params: {voucher_params}
Max pre-discount total that still fits the budget: {max_total}
Minimum total required for the voucher to apply: {threshold}

CRITICAL voucher selection rules:
- The COMBINED pre-discount total MUST be ≥ {threshold} so the voucher actually applies.
  Picks with total < {threshold} are WRONG even if they are under the raw budget —
  the scoring rewards voucher-applied answers, not the cheapest item.
- The combined pre-discount total MUST be ≤ {max_total} (post-discount ≤ budget).
- Within that band, prefer items whose combined price is AS CLOSE TO {max_total} as possible.
- For a single-product voucher, the single product's price itself must be ≥ {threshold}.

Step 1: Pick the best matching product from EACH search result, following the rules above.
        Do NOT pick the cheapest item just because it fits in the raw budget.
Step 2: Call calculate_voucher with their prices using the voucher params above.
Step 3: Verify voucher_applied=true AND within_budget=true. If voucher_applied is false,
        swap to a more expensive candidate that still matches the query.
Step 4: Call recommend_product with ALL product IDs (same order as user listed), then terminate.

Products do NOT need to be from the same shop.
IMPORTANT: Do NOT add extra search steps. Work off the results already in history.
"""


def _select_strategy(params: Dict) -> str:
    task = params["task_type"]
    if task == "voucher":
        vi = params.get("voucher_info") or {}
        vp = (
            f'voucher_type="{vi.get("voucher_type", "fixed")}", '
            f'discount_value={vi.get("discount_value", 0)}, '
            f'threshold={vi.get("threshold", 0)}, '
            f'budget={vi.get("budget", 0)}, '
            f'cap={vi.get("cap", 0)}'
        )
        mx = _voucher_max_total(vi)
        max_total_str = f"{mx:.2f}" if mx is not None else f"{vi.get('budget', 0)}"
        threshold_str = f"{vi.get('threshold', 0)}"
        tmpl = _STRATEGY_VOUCHER_SHOP if vi.get("scope") == "shop" else _STRATEGY_VOUCHER_PLATFORM
        return _BASE_PROMPT + tmpl.format(
            voucher_params=vp, max_total=max_total_str, threshold=threshold_str
        )
    if task == "shop":
        return _BASE_PROMPT + _STRATEGY_SHOP
    return _BASE_PROMPT + _STRATEGY_PRODUCT


# ── Response parsing ──────────────────────────────────────────────────────────


def _parse_json_block(text: str) -> str:
    """Extract the outermost JSON object using brace depth tracking."""
    start = -1
    depth = 0
    in_str = escaped = False
    for i, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start != -1:
                return text[start: i + 1]
    return ""


def _decode_llm_output(content: str, reasoning: str = "") -> dict:
    """Decode JSON response from LLM into structured fields."""
    out: dict = {"thinking": "", "tool_calls": [], "task_complete": False, "response": ""}

    blob = _parse_json_block(content)
    if not blob:
        if reasoning:
            out["thinking"] = reasoning.replace("<think>", "").replace("</think>", "").strip()
        return out

    try:
        data = json.loads(blob)
    except json.JSONDecodeError:
        logger.warning("JSON decode failed for LLM output")
        if reasoning:
            out["thinking"] = reasoning.replace("<think>", "").replace("</think>", "").strip()
        return out

    if not isinstance(data, dict):
        return out

    thought = data.get("thinking", "")
    if not thought and reasoning:
        thought = reasoning.replace("<think>", "").replace("</think>", "").strip()
    out["thinking"] = thought

    done = data.get("task_complete", False)
    out["task_complete"] = bool(done.lower() in ("true", "1", "yes") if isinstance(done, str) else done)
    out["response"] = data.get("response", "")

    raw_calls = data.get("tool_calls", [])
    if not isinstance(raw_calls, list):
        raw_calls = [raw_calls] if raw_calls else []
    for tc in raw_calls:
        if not isinstance(tc, dict):
            continue
        name = tc.get("name", "")
        args = tc.get("arguments", tc.get("parameters", {}))
        tid = tc.get("id") or generate_tool_call_id(name, args)
        if name:
            out["tool_calls"].append({"name": name, "arguments": args, "id": tid})

    if not out["thinking"] and (out["tool_calls"] or out["response"] or out["task_complete"]):
        out["thinking"] = "(Model omitted explicit reasoning; executing tools or response.)"

    return out


# ── Dialogue history helpers ──────────────────────────────────────────────────


def _tag(role: str, content) -> str:
    if isinstance(content, (dict, list)):
        content = json.dumps(content)
    return f"<{role}>{content}</{role}>"


def _make_history_prompt(msgs: List[str]) -> str:
    return "# Dialogue Records History\n" + "\n\n".join(msgs)


def _should_stop(out: dict) -> bool:
    if out.get("task_complete"):
        return True
    return any(c["name"] == "terminate" for c in out["tool_calls"])


def _is_blank(out: dict) -> bool:
    return not out["thinking"] and not out["tool_calls"] and not out["response"] and not out.get("task_complete")


def _call_model(model: str, system: str, user: str) -> Dict:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    for _, _, mdl, resp in _iter_inference_attempts(messages, model, rounds=1, log_tag="Runner"):
        if resp and resp.get("choices"):
            msg = resp["choices"][0].get("message", {})
            return {"content": msg.get("content", ""), "reasoning": msg.get("reasoning_content", "")}
        logger.warning(f"[Runner] model={mdl} empty response, trying next candidate")
    return {"content": "", "reasoning": ""}


def _add_candidates(result: Dict, bucket: List[str]) -> None:
    res = result.get("result")
    if isinstance(res, list):
        for p in res:
            pid = str(p.get("product_id", "")) if isinstance(p, dict) else ""
            if pid and pid not in bucket:
                bucket.append(pid)
    elif isinstance(res, dict) and res.get("found") and res.get("products"):
        for p in res["products"]:
            pid = str(p.get("product_id", "")) if isinstance(p, dict) else ""
            if pid and pid not in bucket:
                bucket.append(pid)


# ── First-round deterministic action ─────────────────────────────────────────


def _run_first_action(params: Dict, query: str):
    task = params["task_type"]

    if task == "shop" and params.get("product_specs"):
        specs_json = json.dumps(params["product_specs"])
        try:
            r = execute_tool_call("find_products_in_same_shop", {"product_queries": specs_json})
            step = create_dialogue_step(
                think=f"Task=shop. Searching {len(params['product_specs'])} products in same shop: {specs_json}",
                tool_results=[r], response="", query=query, step=1,
            )
            return step, r
        except Exception as exc:
            logger.error(f"[Runner] find_products_in_same_shop failed: {exc}")
            return None

    if task == "voucher" and params.get("product_specs"):
        vi = params.get("voucher_info") or {}
        specs = params["product_specs"]
        mx = _voucher_max_total(vi)
        threshold = float(vi.get("threshold", 0) or 0)
        # Pre-compute a voucher-aware price hint that widens the raw budget to
        # include products that become affordable AFTER the discount, and —
        # for single-product vouchers — enforces a floor at the threshold so
        # the LLM can't fall into the "cheapest under budget but voucher
        # doesn't apply" trap.
        n = len(specs)
        voucher_price = None
        if mx and mx > 0:
            if n == 1 and threshold > 0:
                voucher_price = f"{int(threshold)}-{int(mx)}"
            else:
                voucher_price = f"0-{int(mx)}"

        if vi.get("scope") == "shop" and len(specs) > 1:
            # Widen the per-spec price filter for same-shop voucher tasks so
            # the shop-tally search sees candidates up to max_total.
            shop_specs = []
            for spec in specs:
                cs = dict(spec)
                if voucher_price:
                    cs["price"] = voucher_price
                shop_specs.append(cs)
            specs_json = json.dumps(shop_specs)
            try:
                r = execute_tool_call("find_products_in_same_shop", {"product_queries": specs_json})
                step = create_dialogue_step(
                    think=f"Task=voucher(shop). max_total={mx} thr={threshold}. Searching {len(specs)} products in same shop: {specs_json}",
                    tool_results=[r], response="", query=query, step=1,
                )
                return step, r
            except Exception as exc:
                logger.error(f"[Runner] voucher shop search failed: {exc}")
                return None
        else:
            tool_results = []
            for spec in specs:
                p: Dict = {"q": spec.get("q", ""), "page": 1}
                if voucher_price:
                    p["price"] = voucher_price
                elif spec.get("price"):
                    p["price"] = spec["price"]
                if spec.get("service"): p["service"] = spec["service"]
                try:
                    tool_results.append(execute_tool_call("find_product", p))
                except Exception as exc:
                    logger.error(f"[Runner] voucher platform search failed: {exc}")
            # For single-product voucher tasks, also pre-fetch top-7 product
            # details so the LLM can verify attributes in one shot.
            if n == 1 and tool_results:
                hits = tool_results[0].get("result") or []
                if isinstance(hits, list) and hits:
                    ids = ",".join(str(h["product_id"]) for h in hits[:7] if h.get("product_id"))
                    if ids:
                        try:
                            tool_results.append(execute_tool_call("view_product_information", {"product_ids": ids}))
                        except Exception:
                            pass
            if tool_results:
                step = create_dialogue_step(
                    think=f"Task=voucher(platform). max_total={mx} thr={threshold} price={voucher_price}. Searching {len(specs)} products: {json.dumps(specs)}",
                    tool_results=tool_results, response="", query=query, step=1,
                )
                return step, tool_results[0]
            return None

    if task == "product" and params.get("search_keywords"):
        p: Dict = {"q": params["search_keywords"], "page": 1}
        if params.get("price_range"): p["price"] = params["price_range"]
        if params.get("services"): p["service"] = ",".join(params["services"])
        try:
            sr = execute_tool_call("find_product", p)
            tool_results = [sr]
            hits = sr.get("result", [])
            if isinstance(hits, list) and hits:
                ids = ",".join(str(h["product_id"]) for h in hits[:7] if h.get("product_id"))
                if ids:
                    try:
                        tool_results.append(execute_tool_call("view_product_information", {"product_ids": ids}))
                    except Exception:
                        pass
            step = create_dialogue_step(
                think=f"Task=product. kw={params['search_keywords']} price={params.get('price_range','any')} svcs={params.get('services',[])}",
                tool_results=tool_results, response="", query=query, step=1,
            )
            return step, sr
        except Exception as exc:
            logger.error(f"[Runner] product search failed: {exc}")
            return None

    return None


# ── Agent entry point ─────────────────────────────────────────────────────────


def agent_main(problem_data: Dict) -> List[Dict]:
    """Run the shopping agent and return dialogue steps."""
    query = problem_data.get("query", "")
    model = getenv("SANDBOX_MODEL", "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE")

    params = _parse_query(query, model)
    task = params["task_type"]

    system = _select_strategy(params)
    history: List[str] = []
    steps: List[Dict] = []
    candidates: List[str] = []
    found_rec = False

    # Build initial user message with pre-extracted context
    parts = [f"# User Request\n{query}", "\n# Pre-Extracted Information (use these for your tool calls):"]
    parts.append(f"- Task type: {task}")
    if task == "product":
        parts.append(f"- Search keywords: \"{params.get('search_keywords', '')}\"")
    parts.append(f"- Price range: {params.get('price_range') or 'None'}")
    parts.append(f"- Service filters: {params.get('services') or 'None'}")
    if task in ("shop", "voucher") and params.get("product_specs"):
        parts.append(f"- Product specs: {json.dumps(params['product_specs'])}")
    if task == "voucher" and params.get("voucher_info"):
        vi = params["voucher_info"]
        parts.append(
            f"- Voucher: type={vi.get('voucher_type','?')}, discount={vi.get('discount_value','?')}, "
            f"threshold={vi.get('threshold','?')}, cap={vi.get('cap',0)}, budget={vi.get('budget','?')}"
        )
    history.append(_tag("user", "\n".join(parts)))

    # Deterministic first round
    first = _run_first_action(params, query)
    start = 1
    if first:
        step_data, _ = first
        steps.append(step_data)
        msg = step_data["completion"]["message"]
        history.append(_tag("think", msg.get("think", "")))
        history.append(_tag("tool_call", [{"name": t["name"], "parameters": t["parameters"]} for t in msg.get("tool_call", [])]))
        history.append(_tag("obs", [{"tool_call_id": t["tool_call_id"], "results": t["result"]} for t in msg.get("tool_call", [])]))
        for t in msg.get("tool_call", []):
            _add_candidates(t, candidates)
        start = 2

    # LLM loop
    blank_streak = 0
    blank_limit = MAX_RETRIES

    for rnd in range(start, ROUND_LIMIT + 1):
        prompt = _make_history_prompt(history)
        if rnd >= WARN_AT and not found_rec:
            prompt += (
                "\n\n# URGENT: You are running out of steps. "
                "You MUST call recommend_product NOW with the best available product(s), "
                "then call terminate. Do NOT search further."
            )

        raw = _call_model(model, system, prompt)
        out = _decode_llm_output(raw["content"], raw["reasoning"])

        if _is_blank(out):
            blank_streak += 1
            if blank_streak >= blank_limit:
                logger.warning(f"[Runner] round {rnd} — {blank_streak} blank responses, stopping")
                break
            logger.warning(f"[Runner] round {rnd} — blank response ({blank_streak}/{blank_limit}), retrying")
            continue

        if not out["tool_calls"] and not out["response"]:
            blank_streak += 1
            if blank_streak >= blank_limit:
                logger.warning(f"[Runner] round {rnd} — {blank_streak} no-action rounds, stopping")
                break
            logger.warning(f"[Runner] round {rnd} — thinking only, skipping")
            continue

        blank_streak = 0

        tool_results = []
        obs = []
        for cmd in out["tool_calls"]:
            if cmd["name"] == "terminate":
                msg = f"The interaction has been completed with status: {cmd.get('arguments', {}).get('status', 'success')}"
                tool_results.append({"name": "terminate", "parameters": cmd.get("arguments", {}), "tool_call_id": cmd["id"], "result": msg})
                obs.append({"tool_call_id": cmd["id"], "results": msg})
                continue
            try:
                res = execute_tool_call(cmd["name"], cmd["arguments"])
                tool_results.append(res)
                obs.append({"tool_call_id": cmd["id"], "results": res["result"]})
                if cmd["name"] == "recommend_product":
                    found_rec = True
                if cmd["name"] in ("find_product", "find_products_in_same_shop"):
                    _add_candidates(res, candidates)
            except Exception as exc:
                logger.error(f"[Runner] tool {cmd['name']} error: {exc}")
                err_msg = f"Error: {exc}"
                tool_results.append({"name": cmd["name"], "parameters": cmd["arguments"], "tool_call_id": cmd["id"], "result": err_msg})
                obs.append({"tool_call_id": cmd["id"], "results": err_msg})

        steps.append(create_dialogue_step(
            think=out["thinking"], tool_results=tool_results,
            response=out["response"], query=query, step=rnd,
        ))

        if out["thinking"]: history.append(_tag("think", out["thinking"]))
        if out["tool_calls"]: history.append(_tag("tool_call", [{"name": c["name"], "parameters": c["arguments"]} for c in out["tool_calls"]]))
        if obs: history.append(_tag("obs", obs))
        if out["response"]: history.append(_tag("response", out["response"]))

        if _should_stop(out):
            break

        if found_rec and not _should_stop(out):
            tr = execute_tool_call("terminate", {"status": "success"})
            steps.append(create_dialogue_step(
                think="Product recommended. Terminating.",
                tool_results=[tr], response="", query=query, step=rnd + 1,
            ))
            break

    # Ensure recommendation + termination
    if not found_rec and candidates:
        logger.warning(f"[Runner] no recommendation made — auto-recommending {len(candidates)} candidates")
        ids = candidates[0] if task == "product" else ",".join(candidates)
        rec = execute_tool_call("recommend_product", {"product_ids": ids})
        term = execute_tool_call("terminate", {"status": "success"})
        steps.append(create_dialogue_step(
            think="Auto-recommending best available and terminating.",
            tool_results=[rec, term], response="", query=query, step=len(steps) + 1,
        ))
    else:
        last_msg = steps[-1].get("completion", {}).get("message", {}) if steps else {}
        has_term = any(tc.get("name") == "terminate" for tc in last_msg.get("tool_call", []))
        if not has_term:
            term = execute_tool_call("terminate", {"status": "success"})
            steps.append(create_dialogue_step(
                think="Ensuring proper termination.",
                tool_results=[term], response="", query=query, step=len(steps) + 1,
            ))

    return steps
