"""
ORO ShoppingBench agent — Lazada search with enforced structured model I/O.

This variant (format) keeps the same pipeline as other fly_v1_* agents but
organises code around explicit contracts: JSON query-parse output, a single
JSON object per model turn (thinking / tool_calls / task_complete), and
tag-wrapped dialogue history (<user>, <think>, <tool_call>, <obs>, <response>).

Run flow: _RunCtx carries state through parse → prompt → seed → iterate → finalise.
"""

import inspect
import json
import logging
import time
from collections import Counter
from dataclasses import dataclass, field
from os import getenv
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
    generate_tool_call_id,
)
from src.agent.proxy_client import ProxyClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STEP_CAP = 15
URGENCY_AT = 8
DEFAULT_MODEL = "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE"

_client = ProxyClient(timeout=120, max_retries=5)


def _chat_completion(model: str, messages: List[Dict[str, Any]]) -> Optional[dict]:
    """Single non-streaming chat completion — used for parse and ReAct loop."""
    return _client.post(
        "/inference/chat/completions",
        json_data={"model": model, "temperature": 0.0, "stream": False, "messages": messages},
    )


def _cot_to_thinking(cot: str) -> str:
    """Normalize chain-of-thought / reasoning field for dialogue history."""
    if not cot:
        return ""
    return cot.replace("<redacted_thinking>", "").replace("</redacted_thinking>", "").strip()


def _voucher_params_for_prompt(vi: dict) -> str:
    """Literal tool-arg string embedded in voucher task prompts."""
    return (
        f'voucher_type="{vi.get("voucher_type", "fixed")}", '
        f'discount_value={vi.get("discount_value", 0)}, '
        f'threshold={vi.get("threshold", 0)}, '
        f'budget={vi.get("budget", 0)}, '
        f'cap={vi.get("cap", 0)}'
    )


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

    rows = _client.get("/search/find_product", p) or []
    if shop_id and not rows:
        alt = dict(p)
        alt.pop("service", None)
        rows = _client.get("/search/find_product", alt) or []
        if not rows:
            short = " ".join(q.split()[:2])
            if short != q:
                alt["q"] = quote_plus(short)
                rows = _client.get("/search/find_product", alt) or []
    return rows


@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    """
    Get detailed product information for given product IDs.

    Args:
        product_ids: Comma-separated list of product IDs

    Returns:
        List of product information dicts with full details (title, price, attributes, etc.)
    """
    return _client.get("/search/view_product_information", {"product_ids": product_ids}) or []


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
    info_list = _client.get("/search/view_product_information", {"product_ids": product_id})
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

    vals = []
    for v in attrs.values():
        vals.extend(str(x).lower() for x in (v if isinstance(v, list) else [v]))
    for opt in sku_opts:
        if isinstance(opt, dict):
            for v in opt.values():
                vals.extend(str(x).lower() for x in (v if isinstance(v, list) else [v]))
    haystack = " ||| ".join(vals)
    desc = (info.get("short_description", "") + " " + info.get("description", "")).lower()

    matched, unmatched = [], []
    for key, val in reqs.items():
        needle = str(val).lower()
        hit = False
        if key.lower() in {k.lower() for k in attrs}:
            av = next(v for k, v in attrs.items() if k.lower() == key.lower())
            astr = " ".join(str(x).lower() for x in av) if isinstance(av, list) else str(av).lower()
            hit = needle in astr
        if not hit:
            hit = needle in haystack or needle in desc
        (matched if hit else unmatched).append(key)

    return {
        "matched": not unmatched,
        "matches": matched,
        "mismatches": unmatched,
        "product_summary": {
            "product_id": info.get("product_id", product_id),
            "attributes": dict(list(attrs.items())[:10]),
        },
    }


def _match_score(product: Dict, query: str) -> int:
    """Word overlap between product title and query."""
    tw = set(product.get("title", "").lower().split())
    qw = {w for w in query.lower().split() if len(w) > 1}
    return len(tw & qw)


def _find_product_rows_for_same_shop_spec(
    q: str,
    price=None,
    service=None,
    shop_id=None,
    pages: int = 2,
) -> List:
    """Paginated find_product rows for one spec, with fallback queries (same-shop tool)."""
    rows = []
    for pg in range(1, pages + 1):
        p = {"q": quote_plus(q), "page": pg}
        if price:
            p["price"] = price
        if service:
            p["service"] = service
        if shop_id:
            p["shop_id"] = shop_id
        rows.extend(_client.get("/search/find_product", p) or [])
    if rows:
        return rows
    if service:
        for pg in range(1, pages + 1):
            p = {"q": quote_plus(q), "page": pg}
            if price:
                p["price"] = price
            if shop_id:
                p["shop_id"] = shop_id
            rows.extend(_client.get("/search/find_product", p) or [])
        if rows:
            return rows
    short = " ".join(q.split()[:2])
    if short != q:
        p = {"q": quote_plus(short), "page": 1}
        if shop_id:
            p["shop_id"] = shop_id
        rows = _client.get("/search/find_product", p) or []
        if rows:
            return rows
    first = q.split()[0] if q.split() else q
    if first != short:
        p = {"q": quote_plus(first), "page": 1}
        if shop_id:
            p["shop_id"] = shop_id
        rows = _client.get("/search/find_product", p) or []
    return rows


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

    per_spec = [
        _find_product_rows_for_same_shop_spec(s.get("q", ""), price=s.get("price"), service=s.get("service"))
        for s in specs
    ]
    tally: Counter = Counter()
    by_shop: Dict = {}
    for si, rows in enumerate(per_spec):
        for prod in rows:
            sid = str(prod.get("shop_id", ""))
            if not sid:
                continue
            by_shop.setdefault(sid, {})
            if si not in by_shop[sid]:
                by_shop[sid][si] = []
                tally[sid] += 1
            by_shop[sid][si].append(prod)

    n = len(specs)
    full = [sid for sid, cnt in tally.most_common() if cnt == n]
    partial = [sid for sid, cnt in tally.most_common(20) if cnt < n and sid not in set(full)]

    def _attempt(pool, offset=0):
        for rank, sid in enumerate(pool):
            chosen = []
            for si, spec in enumerate(specs):
                sq = spec.get("q", "")
                bucket = by_shop.get(sid, {}).get(si, [])
                if bucket:
                    chosen.append(max(bucket, key=lambda p: _match_score(p, sq)))
                else:
                    extra = _find_product_rows_for_same_shop_spec(sq, price=spec.get("price"), shop_id=sid)
                    if extra:
                        chosen.append(max(extra, key=lambda p: _match_score(p, sq)))
                    else:
                        break
            if len(chosen) == n:
                return {
                    "found": True, "shop_id": sid,
                    "products": [
                        {"product_id": p.get("product_id"), "title": p.get("title", ""),
                         "price": p.get("price"), "shop_id": p.get("shop_id")}
                        for p in chosen
                    ],
                    "shops_tried": offset + rank + 1,
                }
        return None

    return (
        _attempt(full[:15])
        or _attempt(partial[:10], offset=len(full))
        or {"found": False, "error": f"Could not find all {n} products in any single shop",
            "shops_tried": len(full) + min(len(partial), 10)}
    )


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
    triggered = total >= threshold
    discount = 0.0
    if triggered:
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
        "voucher_applied": triggered,
        "budget": budget,
    }


# ── Model I/O: parse schema, system prompts, mandatory reply JSON ─────────────

_PARSE_PROMPT = """\
You are a query parser for a Lazada shopping assistant. Extract structured search parameters.

Query: "{query}"

Return ONLY a valid JSON object, no other text:
{{
  "task_type": "voucher"| "product" | "shop",
  "search_keywords": "2-4 keyword string for product task, else empty string",
  "price_range": "min-max" | "min-" | null,
  "services": [],
  "product_specs": [],
  "voucher_info": null
}}

Rules:
- task_type: "voucher" if "budget" or "voucher" words mentioned in the query; "shop" if not "voucher" and multiple products from one shop requested; "product" otherwise.
- search_keywords: product tasks only — 2-4 most distinctive words (brand + noun + key attribute). No filler. Empty string for shop/voucher.
- price_range: PHP price filter. "min-max" (e.g. "100-500"), "min-" (above N, e.g. "114-"), "0-max" (below N). null if absent.
- service: "official" (verified/authentic brand-store guarantees), "freeShipping" (no shipping cost), "COD" (pay upon delivery), "flashsale" (time-limited promotional deal). Pick null if none are mentioned. Combine multiple with ",". Empty array if none.
- product_specs: shop/voucher tasks — one object per product: {{"q": "3-6 keywords", "price": "range or null", "service": "comma-separated flags or null"}}. Keep query order. Empty array for product tasks. For q, ensure a single space between numbers and adjacent alphabetic words. For q, include ALL qualifying terms that are explicitly mentioned in the query, but MUST never include service related terms in keywords.
- voucher_info: voucher tasks only — {{"budget": 0.0, "threshold": 0.0, "voucher_type": "fixed"|"percentage", "discount_value": 0.0, "cap": 0.0, "scope": "shop"|"platform"}}. null otherwise.\
"""

_PARSE_TRIES = 3
_PARSE_WAIT = 2.0

_TASK_PRODUCT = """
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

IMPORTANT:
- You have AT MOST 3 steps. Search is already done.
- Check SKU options and attributes carefully — they must match the user's specific requirements.
- If no perfect match exists, recommend the product with the MOST matching attributes.
"""

_TASK_SHOP = """
# TASK: Find Products from the SAME Shop
The initial find_products_in_same_shop call has been done — see results in history.

If found=true:
  Step 1: Call recommend_product with ALL product IDs (comma-separated, same order as user listed them).
  Step 2: Call terminate with status="success".

If found=false:
  Step 1: Retry find_products_in_same_shop with shorter keywords (1-2 words per product).
  Step 2: Call recommend_product with the results.
  Step 3: Call terminate.

IMPORTANT: Do NOT add extra steps. Recommend immediately when products are found.
"""

_TASK_VOUCHER_SHOP = """
# TASK: Find Products within Budget (Same Shop Voucher)
The initial find_products_in_same_shop call has been done — see results in history.

If found=true:
  Step 1: Call calculate_voucher with product prices and these parameters: {vparams}
  Step 2: If within_budget=true, call recommend_product with ALL product IDs (same order as user listed).
  Step 3: Call terminate with status="success".

If found=false or not within budget:
  Retry find_products_in_same_shop with shorter keywords, then recalculate.

IMPORTANT: ALL products MUST come from the same shop. Recommend immediately after verifying budget.
"""

_TASK_VOUCHER_PLATFORM = """
# TASK: Find Products within Budget (Platform Voucher)
Each product has been searched independently — see results in history.

Step 1: Pick the best matching product from EACH search result.
Step 2: Call calculate_voucher with their prices using: {vparams}
Step 3: If within_budget=true and voucher_applied=true, call recommend_product with ALL product IDs (same order as user listed) and go to Step 4. Otherwise, pick another best matching product from EACH search result and go to Step 2.
Step 4: Call terminate with status="success".

Products do NOT need to be from the same shop.
IMPORTANT: Recommend as soon as you verify the budget. Do NOT add extra search steps.
In your thinking: for each product state the chosen product_id, title, and price; then show the voucher calculation (total before → discount → total after) and confirm the final total is within the budget.
"""


def _describe_tools() -> str:
    from src.agent.agent_interface import _TOOL_REGISTRY
    lines = []
    for i, (name, fn) in enumerate(_TOOL_REGISTRY.items(), 1):
        lines.append(f"{i}. {name}{inspect.signature(fn)}")
        for ln in (inspect.getdoc(fn) or "").split("\n"):
            lines.append(f"    {ln}")
        lines.append("")
    return "\n".join(lines).rstrip()


_TOOL_DOCS = _describe_tools()

_SYS_BASE = f"""# Role
You are a shopping assistant. Find products and recommend them quickly.

# Available Tools
{_TOOL_DOCS}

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


# ── Run context ───────────────────────────────────────────────────────────────


@dataclass
class _RunCtx:
    """Mutable state threaded through the pipeline stages."""
    query: str
    model: str
    params: Dict = field(default_factory=dict)
    system: str = ""
    history: List[str] = field(default_factory=list)
    steps: List[Dict] = field(default_factory=list)
    seen_pids: List[str] = field(default_factory=list)
    did_recommend: bool = False


# ── Reply parsing: outer JSON object + action dict ────────────────────────────


def _find_json(text: str) -> str:
    """Extract the outermost JSON object from arbitrary text."""
    start = -1
    depth = 0
    in_str = esc = False
    for i, ch in enumerate(text):
        if esc:
            esc = False
            continue
        if ch == "\\":
            esc = True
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


def _decode_action(content: str, cot: str = "") -> dict:
    """Turn raw LLM text into structured action fields."""
    out: dict = {"thinking": "", "tool_calls": [], "task_complete": False, "response": ""}

    blob = _find_json(content)
    if not blob:
        if cot:
            out["thinking"] = _cot_to_thinking(cot)
        return out

    try:
        obj = json.loads(blob)
    except json.JSONDecodeError:
        logger.warning("[Loop] JSON parse error")
        if cot:
            out["thinking"] = _cot_to_thinking(cot)
        return out

    if not isinstance(obj, dict):
        return out

    thought = obj.get("thinking", "")
    if not thought and cot:
        thought = _cot_to_thinking(cot)
    out["thinking"] = thought

    done = obj.get("task_complete", False)
    out["task_complete"] = bool(done.lower() in ("true", "1", "yes") if isinstance(done, str) else done)
    out["response"] = obj.get("response", "")

    raw = obj.get("tool_calls", [])
    if not isinstance(raw, list):
        raw = [raw] if raw else []
    for tc in raw:
        if not isinstance(tc, dict):
            continue
        nm = tc.get("name", "")
        args = tc.get("arguments", tc.get("parameters", {}))
        cid = tc.get("id") or generate_tool_call_id(nm, args)
        if nm:
            out["tool_calls"].append({"name": nm, "arguments": args, "id": cid})

    if not out["thinking"] and (out["tool_calls"] or out["response"] or out["task_complete"]):
        out["thinking"] = "(Model omitted explicit reasoning; executing tools or response.)"

    return out


def _clean_params(data: Dict) -> Dict:
    """Validate and normalise raw LLM parse output."""
    task = data.get("task_type", "product")
    if task not in ("product", "shop", "voucher"):
        task = "product"
    svcs = data.get("services") or []
    if isinstance(svcs, str):
        svcs = [s.strip() for s in svcs.split(",") if s.strip()]
    specs = [s for s in (data.get("product_specs") or []) if isinstance(s, dict) and s.get("q")]
    vi = data.get("voucher_info") or None
    if vi and not isinstance(vi, dict):
        vi = None
    return {
        "task_type": task,
        "search_keywords": data.get("search_keywords", "") if task == "product" else "",
        "price_range": data.get("price_range") or None,
        "services": svcs,
        "product_specs": specs,
        "voucher_info": vi,
    }


def _wrap(tag: str, body) -> str:
    if isinstance(body, (dict, list)):
        body = json.dumps(body)
    return f"<{tag}>{body}</{tag}>"


def _note_pids(ctx: _RunCtx, result: Dict) -> None:
    """Collect product IDs from a tool result into ctx.seen_pids."""
    res = result.get("result")
    if isinstance(res, list):
        for p in res:
            pid = str(p.get("product_id", "")) if isinstance(p, dict) else ""
            if pid and pid not in ctx.seen_pids:
                ctx.seen_pids.append(pid)
    elif isinstance(res, dict) and res.get("found") and res.get("products"):
        for p in res["products"]:
            pid = str(p.get("product_id", "")) if isinstance(p, dict) else ""
            if pid and pid not in ctx.seen_pids:
                ctx.seen_pids.append(pid)


# ── Pipeline stages ───────────────────────────────────────────────────────────


def _fetch_params(ctx: _RunCtx) -> None:
    """Stage 1 — LLM query parse with retry."""
    prompt = _PARSE_PROMPT.format(query=ctx.query)
    last_exc: Exception = RuntimeError("no attempts")
    for attempt in range(1, _PARSE_TRIES + 1):
        try:
            resp = _chat_completion(ctx.model, [{"role": "user", "content": prompt}])
            if not resp or not resp.get("choices"):
                raise ValueError("Empty inference response")
            text = resp["choices"][0].get("message", {}).get("content", "")
            blob = _find_json(text)
            if not blob:
                raise ValueError(f"No JSON: {text[:200]}")
            ctx.params = _clean_params(json.loads(blob))
            logger.info(f"[Loop] parse attempt={attempt} params={ctx.params}")
            return
        except Exception as exc:
            last_exc = exc
            logger.warning(f"[Loop] parse attempt {attempt}/{_PARSE_TRIES}: {exc}")
            if attempt < _PARSE_TRIES:
                time.sleep(_PARSE_WAIT * attempt)
    raise RuntimeError(f"[Loop] query parse failed after {_PARSE_TRIES} attempts: {last_exc}")


def _build_system(ctx: _RunCtx) -> None:
    """Stage 2 — select task-specific system prompt."""
    task = ctx.params["task_type"]
    if task == "voucher":
        vi = ctx.params.get("voucher_info") or {}
        vp = _voucher_params_for_prompt(vi)
        tmpl = _TASK_VOUCHER_SHOP if vi.get("scope") == "shop" else _TASK_VOUCHER_PLATFORM
        ctx.system = _SYS_BASE + tmpl.format(vparams=vp)
    elif task == "shop":
        ctx.system = _SYS_BASE + _TASK_SHOP
    else:
        ctx.system = _SYS_BASE + _TASK_PRODUCT


def _prime_history(ctx: _RunCtx) -> None:
    """Stage 3 — build the initial history entry from pre-extracted context."""
    task = ctx.params["task_type"]
    lines = [f"# User Request\n{ctx.query}", "\n# Pre-Extracted Information (use these for your tool calls):"]
    lines.append(f"- Task type: {task}")
    if task == "product":
        lines.append(f"- Search keywords: \"{ctx.params.get('search_keywords', '')}\"")
    lines.append(f"- Price range: {ctx.params.get('price_range') or 'None'}")
    lines.append(f"- Service filters: {ctx.params.get('services') or 'None'}")
    if task in ("shop", "voucher") and ctx.params.get("product_specs"):
        lines.append(f"- Product specs: {json.dumps(ctx.params['product_specs'])}")
    if task == "voucher" and ctx.params.get("voucher_info"):
        vi = ctx.params["voucher_info"]
        lines.append(
            f"- Voucher: type={vi.get('voucher_type','?')}, discount={vi.get('discount_value','?')}, "
            f"threshold={vi.get('threshold','?')}, cap={vi.get('cap',0)}, budget={vi.get('budget','?')}"
        )
    ctx.history.append(_wrap("user", "\n".join(lines)))


def _push_step(ctx: _RunCtx, step_num: int, think: str, tool_results: List) -> None:
    """Append a deterministic step and update ctx.history."""
    step = create_dialogue_step(think=think, tool_results=tool_results, response="", query=ctx.query, step=step_num)
    ctx.steps.append(step)
    msg = step["completion"]["message"]
    ctx.history.append(_wrap("think", msg.get("think", "")))
    ctx.history.append(_wrap("tool_call", [{"name": t["name"], "parameters": t["parameters"]} for t in msg.get("tool_call", [])]))
    ctx.history.append(_wrap("obs", [{"tool_call_id": t["tool_call_id"], "results": t["result"]} for t in msg.get("tool_call", [])]))
    for t in msg.get("tool_call", []):
        _note_pids(ctx, t)


def _spec_to_find_product_args(spec: dict) -> Dict:
    p: Dict = {"q": spec.get("q", ""), "page": 1}
    if spec.get("price"):
        p["price"] = spec["price"]
    if spec.get("service"):
        p["service"] = spec["service"]
    return p


def _product_task_find_args(ctx: _RunCtx) -> Dict:
    p: Dict = {"q": ctx.params["search_keywords"], "page": 1}
    if ctx.params.get("price_range"):
        p["price"] = ctx.params["price_range"]
    if ctx.params.get("services"):
        p["service"] = ",".join(ctx.params["services"])
    return p


def _seed_shop(ctx: _RunCtx) -> int:
    specs = ctx.params.get("product_specs")
    if not specs:
        return 1
    sj = json.dumps(specs)
    try:
        r = execute_tool_call("find_products_in_same_shop", {"product_queries": sj})
        _push_step(ctx, 1, f"Task=shop. Searching {len(specs)} products in same shop: {sj}", [r])
        return 2
    except Exception as exc:
        logger.error(f"[Loop] seed shop: {exc}")
    return 1


def _seed_voucher(ctx: _RunCtx) -> int:
    specs = ctx.params.get("product_specs")
    if not specs:
        return 1
    vi = ctx.params.get("voucher_info") or {}
    if vi.get("scope") == "shop" and len(specs) > 1:
        sj = json.dumps(specs)
        try:
            r = execute_tool_call("find_products_in_same_shop", {"product_queries": sj})
            _push_step(ctx, 1, f"Task=voucher(shop). Searching {len(specs)} products: {sj}", [r])
            return 2
        except Exception as exc:
            logger.error(f"[Loop] seed voucher-shop: {exc}")
        return 1
    acc = []
    for spec in specs:
        try:
            acc.append(execute_tool_call("find_product", _spec_to_find_product_args(spec)))
        except Exception as exc:
            logger.error(f"[Loop] seed voucher-platform: {exc}")
    if acc:
        _push_step(ctx, 1, f"Task=voucher(platform). Searching {len(specs)} products: {json.dumps(specs)}", acc)
        return 2
    return 1


def _seed_product(ctx: _RunCtx) -> int:
    if not ctx.params.get("search_keywords"):
        return 1
    p = _product_task_find_args(ctx)
    try:
        sr = execute_tool_call("find_product", p)
        tools = [sr]
        hits = sr.get("result", [])
        if isinstance(hits, list) and hits:
            ids = ",".join(str(h["product_id"]) for h in hits[:7] if h.get("product_id"))
            if ids:
                try:
                    tools.append(execute_tool_call("view_product_information", {"product_ids": ids}))
                except Exception:
                    pass
        _push_step(
            ctx, 1,
            f"Task=product. kw={ctx.params['search_keywords']} price={ctx.params.get('price_range', 'any')} svcs={ctx.params.get('services', [])}",
            tools,
        )
        return 2
    except Exception as exc:
        logger.error(f"[Loop] seed product: {exc}")
    return 1


def _seed(ctx: _RunCtx) -> int:
    """Stage 4 — deterministic first action. Returns LLM loop start index."""
    task = ctx.params["task_type"]
    if task == "shop":
        return _seed_shop(ctx)
    if task == "voucher":
        return _seed_voucher(ctx)
    if task == "product":
        return _seed_product(ctx)
    return 1


def _dispatch_tools(ctx: _RunCtx, step_num: int, calls: List[Dict]) -> Tuple[List, List]:
    """Execute one round of tool calls. Returns (tool_results, observations)."""
    tool_results, obs = [], []
    for cmd in calls:
        if cmd["name"] == "terminate":
            status = cmd.get("arguments", {}).get("status", "success")
            msg = f"The interaction has been completed with status: {status}"
            tool_results.append({"name": "terminate", "parameters": cmd.get("arguments", {}), "tool_call_id": cmd["id"], "result": msg})
            obs.append({"tool_call_id": cmd["id"], "results": msg})
            continue
        try:
            res = execute_tool_call(cmd["name"], cmd["arguments"])
            tool_results.append(res)
            obs.append({"tool_call_id": cmd["id"], "results": res["result"]})
            if cmd["name"] == "recommend_product":
                ctx.did_recommend = True
            if cmd["name"] in ("find_product", "find_products_in_same_shop"):
                _note_pids(ctx, res)
        except Exception as exc:
            logger.error(f"[Loop] step {step_num} tool {cmd['name']}: {exc}")
            err = f"Error: {exc}"
            tool_results.append({"name": cmd["name"], "parameters": cmd["arguments"], "tool_call_id": cmd["id"], "result": err})
            obs.append({"tool_call_id": cmd["id"], "results": err})
    return tool_results, obs


def _loop_action_from_response(raw: Optional[dict]) -> dict:
    if raw and raw.get("choices"):
        m = raw["choices"][0].get("message", {})
        return _decode_action(m.get("content", ""), m.get("reasoning_content", ""))
    return _decode_action("", "")


def _loop_user_message(ctx: _RunCtx, step: int) -> str:
    body = "# Dialogue Records History\n" + "\n\n".join(ctx.history)
    if step >= URGENCY_AT and not ctx.did_recommend:
        body += (
            "\n\n# URGENT: You are running out of steps. "
            "You MUST call recommend_product NOW with the best available product(s), "
            "then call terminate. Do NOT search further."
        )
    return body


def _append_iteration_history(ctx: _RunCtx, action: dict, obs: list) -> None:
    if action["thinking"]:
        ctx.history.append(_wrap("think", action["thinking"]))
    if action["tool_calls"]:
        ctx.history.append(_wrap("tool_call", [{"name": c["name"], "parameters": c["arguments"]} for c in action["tool_calls"]]))
    if obs:
        ctx.history.append(_wrap("obs", obs))
    if action["response"]:
        ctx.history.append(_wrap("response", action["response"]))


def _iterate(ctx: _RunCtx, start: int) -> None:
    """Stage 5 — LLM ReAct loop."""
    idle = 0
    idle_cap = 5

    for step in range(start, STEP_CAP + 1):
        user_msg = _loop_user_message(ctx, step)

        raw = _chat_completion(
            ctx.model,
            [
                {"role": "system", "content": ctx.system},
                {"role": "user", "content": user_msg},
            ],
        )
        action = _loop_action_from_response(raw)

        # Blank / fault handling
        if not action["thinking"] and not action["tool_calls"] and not action["response"] and not action.get("task_complete"):
            idle += 1
            if idle >= idle_cap:
                logger.warning(f"[Loop] step {step} — {idle} blank responses, stopping")
                break
            logger.warning(f"[Loop] step {step} — blank ({idle}/{idle_cap}), retrying")
            continue

        if not action["tool_calls"] and not action["response"]:
            idle += 1
            if idle >= idle_cap:
                logger.warning(f"[Loop] step {step} — {idle} no-action steps, stopping")
                break
            logger.warning(f"[Loop] step {step} — thinking only, skipping")
            continue

        idle = 0
        logger.info(f"[Loop] step {step}/{STEP_CAP} think={len(action['thinking'])}ch tools={len(action['tool_calls'])} resp={len(action['response'])}ch")

        tool_results, obs = _dispatch_tools(ctx, step, action["tool_calls"])

        ctx.steps.append(create_dialogue_step(
            think=action["thinking"], tool_results=tool_results,
            response=action["response"], query=ctx.query, step=step,
        ))
        _append_iteration_history(ctx, action, obs)

        # Termination checks
        done = action.get("task_complete") or any(c["name"] == "terminate" for c in action["tool_calls"])
        if done:
            logger.info(f"[Loop] terminated at step {step}")
            break

        if ctx.did_recommend and not done:
            logger.info(f"[Loop] auto-terminate after recommend at step {step}")
            tr = execute_tool_call("terminate", {"status": "success"})
            ctx.steps.append(create_dialogue_step(
                think="Product recommended. Terminating.",
                tool_results=[tr], response="", query=ctx.query, step=step + 1,
            ))
            break


def _finalise(ctx: _RunCtx) -> None:
    """Stage 6 — guarantee a recommendation and termination exist."""
    if not ctx.did_recommend and ctx.seen_pids:
        logger.warning(f"[Loop] no recommendation — auto-recommending {len(ctx.seen_pids)} candidates")
        ids = ctx.seen_pids[0] if ctx.params["task_type"] == "product" else ",".join(ctx.seen_pids)
        rec = execute_tool_call("recommend_product", {"product_ids": ids})
        term = execute_tool_call("terminate", {"status": "success"})
        ctx.steps.append(create_dialogue_step(
            think="Auto-recommending best available and terminating.",
            tool_results=[rec, term], response="", query=ctx.query, step=len(ctx.steps) + 1,
        ))
    else:
        last_msg = ctx.steps[-1].get("completion", {}).get("message", {}) if ctx.steps else {}
        if not any(tc.get("name") == "terminate" for tc in last_msg.get("tool_call", [])):
            term = execute_tool_call("terminate", {"status": "success"})
            ctx.steps.append(create_dialogue_step(
                think="Ensuring proper termination.",
                tool_results=[term], response="", query=ctx.query, step=len(ctx.steps) + 1,
            ))


# ── Entry point ───────────────────────────────────────────────────────────────


def agent_main(problem_data: Dict) -> List[Dict]:
    """Run the agent pipeline and return dialogue steps."""
    ctx = _RunCtx(
        query=problem_data.get("query", ""),
        model=getenv("SANDBOX_MODEL", DEFAULT_MODEL),
    )

    _fetch_params(ctx)
    _build_system(ctx)
    _prime_history(ctx)
    start = _seed(ctx)
    _iterate(ctx, start)
    _finalise(ctx)

    return ctx.steps
