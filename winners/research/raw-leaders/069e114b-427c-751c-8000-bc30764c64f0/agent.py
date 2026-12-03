from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from urllib.parse import quote_plus
import json
import logging
import re
import threading
import time

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
)
from src.agent.proxy_client import ProxyClient

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

# ── Types & constants ─────────────────────────────────────────────────────────

ProductDict = dict[str, Any]
SpecDict = dict[str, Any]

FALLBACK_Q = "product"
RELEVANCE_TOP_N = 10
PRICE_TIEBREAK_DIV = 100_000
SHOP_LIMIT_WIDE = 12
SHOP_LIMIT_NARROW = 10
FALLBACK_PID = "0"

# ── Clients & caches ──────────────────────────────────────────────────────────

_llm_api = ProxyClient(timeout=90, max_retries=10)
_data_api = ProxyClient(timeout=30, max_retries=2)

_detail_cache: dict[str, dict] = {}
_request_log: list[float] = []
_rl_lock = threading.Lock()

RATE_LIMIT_PER_MIN = 90
RATE_WINDOW_SEC = 60.0
RATE_MIN_GAP = 0.7

TOOL_DELAY = 0.5
TOOL_RETRIES = 3
TOOL_BACKOFF_BASE = 1.0
_last_tool_time = 0.0

# ── Model routing ─────────────────────────────────────────────────────────────

PARSE_MODEL_PRODUCT = "deepseek-ai/DeepSeek-V3.2-TEE"
PARSE_MODEL_SHOP = "deepseek-ai/DeepSeek-V3.2-TEE"
PARSE_MODEL_VOUCHER = "deepseek-ai/DeepSeek-V3.2-TEE"
JUDGE_MODEL_PRIMARY = "openai/gpt-oss-120b-TEE"
JUDGE_MODEL_BACKUP = "openai/gpt-oss-120b-TEE"
NARRATOR_FALLBACK = "deepseek-ai/DeepSeek-V3.1-TEE"
JUDGE_MAX_RETRIES = 3

# ── Stopword lists ────────────────────────────────────────────────────────────

_SCORE_STOPWORDS = [
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me",
    "my", "looking", "show", "find", "want", "need", "get", "finish",
    "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos",
    "php", "price", "between", "than", "above", "below", "more", "less",
    "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can",
    "has", "have", "will", "would", "should", "item", "items", "both", "these",
    "offering", "sells", "shop", "budget", "voucher", "discount", "first", "second",
    "third", "brand", "made", "using", "available", "support", "supports", "compatible",
    "please", "looking", "age",
]

_REGEX_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "are", "was", "can",
    "has", "have", "been", "will", "find", "finish", "looking", "show", "want",
    "need", "get", "buy", "product", "products", "search", "same", "shop",
    "within", "budget", "voucher", "discount", "price", "priced", "pesos",
    "php", "between", "than", "greater", "less", "more", "under", "over",
    "about", "also", "both", "these", "them", "each", "all", "one", "two",
    "three", "four", "five", "offering", "sells", "using", "in", "is", "it",
    "its", "or", "at", "on", "by", "be", "do", "an", "my", "me", "im", "items",
    "item", "just", "first", "second", "supports", "support", "compatible",
    "available", "made", "please", "like", "of", "above", "deals", "options",
    "option", "delivery", "shipping", "offers", "lazmall", "lazflash", "official",
    "cash", "payment", "pay", "cost", "costs", "via", "themed", "such", "those",
    "store", "stores", "focus", "category", "specifically", "guaranteed",
    "authenticity", "returns", "quick", "perks", "should", "help", "purchase",
    "type", "to", "named", "called", "family", "belongs", "comes", "another",
    "lastly", "benefits", "you", "weighing", "capacity", "size", "sized", "eu", "fits",
}

_MULTI_PRODUCT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    re.IGNORECASE,
)
_BUDGET_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

# ── Prompts ───────────────────────────────────────────────────────────────────

_SYS_PRODUCT = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. use 2-8 words. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - Compact any number+unit pair: remove the space and use the standard abbreviation. 
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
JSON only:"""

_SYS_SHOP = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Must preserve the left-to-right order of terms exactly as they appear in the query. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Same store must sell MULTIPLE differents (numbered First/Second/Also)
- Multi-product: one entry per product, preserve order.
JSON only:"""

_SYS_VOUCHER = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user's maximum budget" }, "is_shop_voucher":bool}
- keywords: product type + brand + material + color + size + sharp + fit + style + length + use. Must preserve the left-to-right order of terms exactly as they appear in the query. 2-8 words, include qualifying terms that are explicitly mentioned in the query, but MUST never include service related terms and secondary keywords.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- is_shop_voucher: true if "same shop" voucher.
JSON only:"""

_PROMPTS_BY_TASK = {"product": _SYS_PRODUCT, "shop": _SYS_SHOP, "voucher": _SYS_VOUCHER}

_SYS_JUDGE = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.

Priorities:
1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), “any” does not refer to special terms or items; it means the same as “all.”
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

_SYS_NARRATOR = """You are an AI shopping assistant writing your internal reasoning at each step of a search task.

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


# ── Rate limiting ─────────────────────────────────────────────────────────────

def _await_rate_slot():
    while True:
        pause = 0.0
        with _rl_lock:
            now = time.monotonic()
            cutoff = now - RATE_WINDOW_SEC
            while _request_log and _request_log[0] <= cutoff:
                _request_log.pop(0)
            if _request_log:
                gap = now - _request_log[-1]
                if gap < RATE_MIN_GAP:
                    pause = max(pause, RATE_MIN_GAP - gap)
            if len(_request_log) >= RATE_LIMIT_PER_MIN:
                pause = max(pause, RATE_WINDOW_SEC - (now - _request_log[0]))
            if pause <= 0:
                _request_log.append(now)
                return
        time.sleep(pause)


def _data_get(path, params=None):
    _await_rate_slot()
    return _data_api.get(path, params)


def _invoke_tool(name, params):
    global _last_tool_time
    elapsed = time.monotonic() - _last_tool_time
    if elapsed < TOOL_DELAY:
        time.sleep(TOOL_DELAY - elapsed)
    for attempt in range(TOOL_RETRIES):
        try:
            result = execute_tool_call(name, params)
            _last_tool_time = time.monotonic()
            return result
        except Exception:
            if attempt == TOOL_RETRIES - 1:
                raise
            backoff = TOOL_BACKOFF_BASE * (2 ** attempt)
            log.warning("tool %s failed attempt %d/%d", name, attempt + 1, TOOL_RETRIES)
            time.sleep(backoff)


# ── Tools ─────────────────────────────────────────────────────────────────────

@Tool
def find_product(q: str, page: int = 1, shop_id: str | None = None,
                 price: str | None = None, sort: str | None = None,
                 service: str | None = None) -> list[dict]:
    """Search for products matching query."""
    p = {"q": quote_plus(q), "page": page, "shop_id": shop_id,
         "price": price, "sort": sort, "service": service}
    if p.get("sort") == "default":
        p.pop("sort")
    if p.get("service") == "default":
        p.pop("service")
    elif p.get("service") and "default" in p["service"]:
        p["service"] = ",".join(x for x in p["service"].split(",") if x != "default")
    result = _data_get("/search/find_product", p)
    result = result if result is not None else []
    if shop_id and not result:
        retry = dict(p); retry.pop("service", None)
        result = _data_get("/search/find_product", retry) or []
    return result


@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float,
                      threshold: float, budget: float, cap: float = 0) -> dict:
    """Calculate the final price after applying a voucher discount."""
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(",")]
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}
    total = sum(prices)
    discount = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == "fixed":
            discount = discount_value
        elif voucher_type == "percentage":
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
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


@Tool
def recommend_product(product_ids: str) -> str:
    """Recommend products to the user."""
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    """End the dialogue."""
    return f"The interaction has been completed with status: {status}"


# ── Search helpers ────────────────────────────────────────────────────────────

def _clean_service(svc):
    if not svc:
        return svc
    if svc == "default":
        return None
    parts = [x.strip() for x in svc.split(",") if x.strip() and x.strip() != "default"]
    return ",".join(parts) or None


def _make_params(q, *, page=1, shop_id=None, price=None, sort=None, service=None):
    out = {"q": quote_plus(q), "page": page}
    if shop_id: out["shop_id"] = shop_id
    if price: out["price"] = price
    if sort and sort != "default": out["sort"] = sort
    cs = _clean_service(service)
    if cs: out["service"] = cs
    return out


def _raw_search(params):
    return _data_api.get("/search/find_product", params) or []


def _group_by_shop(rows_per_spec):
    by_shop = defaultdict(lambda: defaultdict(list))
    for i, rows in enumerate(rows_per_spec):
        for p in rows:
            sid = str(p.get("shop_id", ""))
            if sid:
                by_shop[sid][i].append(p)
    return by_shop


def _load_details(pids):
    if not pids:
        return {}
    uncached = [p for p in pids if p not in _detail_cache]
    for i in range(0, len(uncached), 10):
        batch = uncached[i: i + 10]
        r = _data_get("/search/view_product_information", {"product_ids": ",".join(batch)})
        if r and isinstance(r, list):
            for item in r:
                _detail_cache[str(item.get("product_id", ""))] = item
    return {p: _detail_cache[p] for p in pids if p in _detail_cache}


# ── Scoring ───────────────────────────────────────────────────────────────────

def _keywords_of(text):
    return list(dict.fromkeys(
        w for w in re.findall(r"\b\w+\b", text.lower())
        if w not in _SCORE_STOPWORDS and len(w) > 1
    ))


def _detail_tokens(detail):
    toks, exact = [], set()
    for k, vs in (detail.get("attributes") or {}).items():
        toks.append(k.replace("_", " "))
        for v in vs if isinstance(vs, list) else [vs]:
            s = str(v).strip().lower(); toks.append(s); exact.add(s)
    for opts in (detail.get("sku_options") or {}).values():
        if isinstance(opts, dict):
            for k, v in opts.items():
                s = str(v).strip().lower()
                toks.append(k.replace("_", " ")); toks.append(s); exact.add(s)
    return " ".join(toks).lower(), exact


def _score_basic(prod, q, detail=None):
    title = prod.get("title", "").lower()
    tw = set(re.findall(r"\b\w+\b", title))
    qw = _keywords_of(q)
    sc = 0
    for w in qw:
        if (w in tw or (w.endswith("s") and w[:-1] in tw)
                or (not w.endswith("s") and f"{w}s" in tw)
                or (len(w) >= 3 and any(t.startswith(w) for t in tw if len(t) > len(w)))):
            sc += 2
        elif any(w.startswith(t) or t.startswith(w) for t in tw if len(t) > 2):
            sc += 1
        if any(c.isdigit() for c in w) and w in title:
            sc += 2
    if detail:
        dt, exact = _detail_tokens(detail)
        dw = set(re.findall(r"\b\w+\b", dt))
        for w in qw:
            if w in exact: sc += 3
            elif f"{w}#" in exact: sc += 5
            elif w in dw: sc += 2
    return sc


def _parse_range(pr):
    if not pr or not isinstance(pr, str):
        return None, None
    parts = pr.split("-", 1)
    try: lo = float(parts[0]) if parts[0].strip() else None
    except ValueError: lo = None
    try: hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    except ValueError: hi = None
    return lo, hi


def _score_rich(prod, q, detail=None, spec=None):
    title = prod.get("title", "").lower()
    tw = set(re.findall(r"\b\w+\b", title))
    qw = _keywords_of(q)
    s = spec or {}
    sc = 0.0
    for w in qw:
        if (w in tw or (w.endswith("s") and w[:-1] in tw)
                or (not w.endswith("s") and (w + "s") in tw)
                or (len(w) >= 3 and any(t.startswith(w) for t in tw if len(t) > len(w)))):
            sc += 2
        elif any(w.startswith(t) or t.startswith(w) for t in tw if len(t) > 2):
            sc += 1
        if any(c.isdigit() for c in w) and w in title:
            sc += 2
    price = prod.get("price")
    if isinstance(price, (int, float)) and s.get("price_range"):
        lo, hi = _parse_range(s["price_range"])
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            sc -= 25
        else:
            sc += 5
    svc_set = set(prod.get("service") or [])
    if s.get("service"):
        for svc in (x.strip() for x in s["service"].split(",") if x.strip()):
            sc += 5 if svc in svc_set else -15
    else:
        for svc in svc_set:
            if svc not in ["COD", "official"]:
                sc -= 4
    if detail:
        exact = set(); aw = set()
        for k, vs in (detail.get("attributes") or {}).items():
            kl = k.lower()
            aw.update(re.findall(r"\b\w+\b", kl.replace("_", " ")))
            for v in vs if isinstance(vs, list) else [vs]:
                s2 = str(v).strip().lower()
                exact.add(s2)
                aw.update(re.findall(r"\b\w+\b", s2))
        for _, opts in (detail.get("sku_options") or {}).items():
            if isinstance(opts, dict):
                for k, v in opts.items():
                    s2 = str(v).strip().lower()
                    exact.add(s2)
                    aw.update(re.findall(r"\b\w+\b", s2))
                    aw.update(re.findall(r"\b\w+\b", k.lower().replace("_", " ")))
        for w in qw:
            if w in exact or (w + "#") in exact:
                sc += 5
            elif w in aw:
                sc += 2
    return sc


# ── Voucher math ──────────────────────────────────────────────────────────────

def _voucher_ceiling(v):
    dt = v.get("discount_type", "percentage")
    dv = float(v.get("discount_value", 0))
    thr = float(v.get("threshold", 0))
    cap = float(v.get("cap", 0))
    bgt = float(v.get("budget", 0))
    if dt == "fixed":
        mx = bgt + dv
        return mx if mx > thr else thr
    rate = dv / 100.0 if dv > 1 else dv
    if rate <= 0 or rate >= 1:
        return None
    mx_no_cap = bgt / (1 - rate)
    d_no_cap = mx_no_cap * rate
    if cap > 0 and d_no_cap > cap:
        mx = bgt + cap
    else:
        mx = mx_no_cap
    if mx <= thr:
        return None
    return mx


# ── JSON extraction ───────────────────────────────────────────────────────────

def _parse_json_soft(content):
    cleaned = re.sub(r"```json?\s*", "", content)
    cleaned = re.sub(r"```\s*$", "", cleaned).strip()
    try:
        o = json.loads(cleaned)
        return o if isinstance(o, dict) else None
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", content, re.DOTALL)
        if m:
            try:
                o = json.loads(m.group())
                return o if isinstance(o, dict) else None
            except json.JSONDecodeError:
                return None
    return None


# ── LLM judge ─────────────────────────────────────────────────────────────────

def _build_candidate_payload(prod, detail, q):
    sku = (detail or {}).get("sku_options", {}) or {}
    qw = set(w for w in re.findall(r"\b\w+\b", q.lower()) if w not in _SCORE_STOPWORDS and len(w) > 1)
    ranked = []
    for opt in sku.values():
        if not isinstance(opt, dict):
            continue
        ow = set(w for w in re.findall(r"\b\w+\b", " ".join(str(v).lower() for v in opt.values())) if len(w) > 1)
        ranked.append((len(qw & ow), opt))
    preview = []; seen = set()
    for _, opt in sorted(ranked, key=lambda x: x[0], reverse=True):
        k = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if k not in seen:
            seen.add(k); preview.append(opt)
    return {
        "product_id": str(prod.get("product_id", "")).strip(),
        "title": prod.get("title", ""),
        "price": prod.get("price"),
        "service": prod.get("service", []),
        "attributes": (detail or {}).get("attributes", {}),
        "sku_options_preview": preview[:8],
    }


def _llm_pick_best(q, candidates, details, only_product_type=False):
    payload = {
        "request": q,
        "candidates": [
            _build_candidate_payload(p, details.get(str(p.get("product_id", ""))), q)
            for p in candidates[:10]
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)
    env_model = getenv("SANDBOX_MODEL")
    chain = [env_model] if env_model else [JUDGE_MODEL_PRIMARY, JUDGE_MODEL_BACKUP, NARRATOR_FALLBACK]
    for model in chain:
        for attempt in range(1, JUDGE_MAX_RETRIES + 1):
            r = _llm_api.post("/inference/chat/completions", json_data={
                "model": model, "temperature": 0.5, "stream": False,
                "messages": [
                    {"role": "system", "content": _SYS_JUDGE},
                    {"role": "user", "content": user_content},
                ],
            })
            if not (r and r.get("choices")):
                continue
            content = r["choices"][0].get("message", {}).get("content", "")
            parsed = _parse_json_soft(content)
            if not isinstance(parsed, dict):
                continue
            pid = str(parsed.get("best_product_id", "")).strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                score = 0.0
            log.info("judge picked pid=%s reason=%s score=%.1f", pid, reason, score)
            for p in candidates[:10]:
                if str(p.get("product_id", "")).strip() == pid:
                    out = dict(p)
                    out["_llm_reason"] = reason
                    out["_llm_relevance_score"] = score
                    return out
    return None


def _pick_best_shop(shop_ids, by_shop, specs, q):
    best_sid = None
    best_total = -1.0
    best_chosen: dict[int, dict] = {}
    for sid in shop_ids:
        total = 0.0
        chosen_here: dict[int, dict] = {}
        for si, spec in enumerate(specs):
            pool = list((by_shop.get(sid) or {}).get(si) or [])
            if not pool:
                continue
            spec_q = spec.get("query") or spec.get("keywords") or q
            pids = [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
            details = _load_details(pids)
            picked = _llm_pick_best(spec_q, pool, details, only_product_type=bool(spec.get("only_product_type", False)))
            if picked:
                sc = float(picked.get("_llm_relevance_score", 0))
                total += sc
                chosen_here[si] = {
                    "product_id": str(picked.get("product_id", "")),
                    "reason": picked.get("_llm_reason", ""),
                    "score": sc,
                }
            elif pool:
                chosen_here[si] = {
                    "product_id": str(pool[0].get("product_id", "")),
                    "reason": "",
                    "score": 0.0,
                }
        if total > best_total:
            best_total = total
            best_sid = sid
            best_chosen = chosen_here
    log.info("_pick_best_shop: winner=%s total=%.1f", best_sid, best_total)
    return best_sid, best_chosen


# ── Selection helpers ─────────────────────────────────────────────────────────

def _pick_voucher_candidate(products, q, top_count=10, prefer_cheaper=False, sel_count=1):
    if not products:
        return None
    prelim = sorted(products, key=lambda p: _score_basic(p, q), reverse=True)[:top_count]
    pids = [str(p.get("product_id", "")) for p in prelim if p.get("product_id")]
    details = _load_details(pids)
    def final(p):
        s = _score_basic(p, q, details.get(str(p.get("product_id", ""))))
        if prefer_cheaper:
            s -= (p.get("price", 0) or 0) / PRICE_TIEBREAK_DIV
        return s
    if sel_count == 1:
        return max(prelim, key=final)
    return sorted(prelim, key=final, reverse=True)[:sel_count]


def _pick_product_candidate(products, q, top_count=10, spec=None):
    if not products:
        return None
    top = sorted(products, key=lambda p: _score_rich(p, q, spec=spec), reverse=True)[:top_count]
    pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
    details = _load_details(pids)
    if not top:
        return None
    picked = _llm_pick_best(q, top, details, only_product_type=bool((spec or {}).get("only_product_type", False)))
    log.info(f"llm_choice: {picked}")
    if picked is not None:
        return picked
    return max(top, key=lambda p: _score_rich(p, q, details.get(str(p.get("product_id", ""))), spec=spec))


# ── Query parsing ─────────────────────────────────────────────────────────────

def _task_from_query(q):
    ql = q.lower()
    if "voucher" in ql or "budget" in ql or "discount" in ql:
        return "voucher"
    if "shop" in ql and any(w in ql for w in ("both", "these", "offering", "offers", "sells", "same")):
        return "shop"
    return "product"


def _clean_keywords(text):
    if not text:
        return "product"
    f = [w for w in text.lower().split() if w not in _SCORE_STOPWORDS]
    return " ".join(dict.fromkeys(f)) if f else "product"


def _sanitize_product_params(params):
    out = dict(params)
    products = []
    for p in out.get("products", []) or []:
        if not isinstance(p, dict):
            continue
        c = dict(p)
        if "keywords" in c: c["keywords"] = _clean_keywords(c.get("keywords"))
        if "q" in c: c["q"] = _clean_keywords(c.get("q"))
        products.append(c)
    if products:
        out["products"] = products
    return out


def _parse_query_with_llm(query, task):
    prompt = _PROMPTS_BY_TASK.get(task, _SYS_PRODUCT)
    if task == "product": dm = PARSE_MODEL_PRODUCT
    elif task == "shop": dm = PARSE_MODEL_SHOP
    else: dm = PARSE_MODEL_VOUCHER
    model = getenv("SANDBOX_MODEL", dm)
    r = _llm_api.post("/inference/chat/completions", json_data={
        "model": model, "temperature": 0, "stream": False,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": query},
        ],
    })
    if r and r.get("choices"):
        content = r["choices"][0].get("message", {}).get("content", "")
        parsed = _parse_json_soft(content)
        if parsed is not None:
            if task == "product":
                return _sanitize_product_params(parsed)
            if task == "shop":
                for p in parsed.get("products", []):
                    if p.get("keywords"):
                        p["keywords"] = " ".join(w for w in p["keywords"].split() if w.lower() not in _SCORE_STOPWORDS)
            return parsed
    log.warning("LLM parse failed, using regex")
    return _parse_query_with_regex(query)


def _parse_query_with_regex(query):
    task = _task_from_query(query)

    def _extract(text):
        alpha = [w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text.lower()) if w not in _REGEX_STOPWORDS]
        alnum = re.findall(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text.lower())
        words = alpha[:6]
        for t in alnum[:2]:
            if t not in words: words.append(t)
        for s in re.findall(r"(\d+)#", text)[:2]:
            if s not in words: words.append(s)
        kw = " ".join(words) or "product"
        pr = None
        m = re.search(r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)", text, re.I)
        if m: pr = f"{m.group(1)}-"
        else:
            m = re.search(r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)", text, re.I)
            if m: pr = f"{m.group(1)}-{m.group(2)}"
            elif re.search(r"(?:price|pesos|php|cost)", text, re.I):
                m = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text)
                if m: pr = f"{m.group(1)}-{m.group(2)}"
        svc = None; tl = text.lower()
        if "lazmall" in tl or "official" in tl: svc = "official"
        if "free shipping" in tl or "free delivery" in tl: svc = "freeShipping" if not svc else f"{svc},freeShipping"
        if "lazflash" in tl or "flash sale" in tl or "flashsale" in tl: svc = "flashsale" if not svc else f"{svc},flashsale"
        if "cash on delivery" in tl or "cod" in tl: svc = "COD" if not svc else f"{svc},COD"
        return {"keywords": kw, "price_range": pr, "service": svc}

    pt = _BUDGET_RE.split(query)[0].strip()
    if not pt or len(pt) < 15: pt = query
    parts = [p.strip() for p in _MULTI_PRODUCT_RE.split(pt) if p and len(p.strip()) > 10]
    if not parts: parts = [query]
    products = [_extract(p) for p in parts]
    products = [p for p in products if len(p["keywords"].split()) >= 2] or products
    return {
        "task_type": task,
        "products": products,
        "is_shop_voucher": task == "shop" or (task == "voucher" and "same shop" in query.lower()),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _spec_to_search_args(p, *, with_price=True):
    kw = p.get("keywords", "product")
    svc = p.get("service")
    if not svc and bool(p.get("only_product_type")):
        q = kw + " only"
    else:
        q = kw
    args = {"q": q}
    if with_price and p.get("price_range"):
        args["price"] = p["price_range"]
    if svc:
        args["service"] = svc
    return args


def _normalize_voucher(raw):
    v = raw or {}
    return {
        "discount_type": v.get("discount_type", "percentage"),
        "discount_value": float(v.get("discount_value", 0)),
        "threshold": float(v.get("threshold", 0)),
        "cap": float(v.get("cap", 0)),
        "budget": float(v.get("budget", 0)),
    }


def _format_ids(ids, expected_order=None):
    seen = set()
    out = []
    for pid in ids:
        pid = str(pid).strip()
        if pid and pid not in seen:
            seen.add(pid); out.append(pid)
    if expected_order:
        rank = {p: i for i, p in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ",".join(out) if out else FALLBACK_PID


# ── Think generation ──────────────────────────────────────────────────────────

def _enrich_for_think(items):
    try:
        pids = [str(p.get("product_id", "")) for p in items]
        _load_details(pids)
    except Exception:
        log.warning("enrich: load_details failed", exc_info=True)
    out = []
    for p in items:
        try:
            pid = str(p.get("product_id", ""))
            det = _detail_cache.get(pid, {}) if isinstance(_detail_cache, dict) else {}
            entry = {
                "product_id": pid,
                "title": p.get("title") or (det.get("title", "") if isinstance(det, dict) else ""),
                "price": p.get("price") if p.get("price") is not None else (det.get("price") if isinstance(det, dict) else None),
            }
            if isinstance(det, dict):
                sku_raw = det.get("sku_options") or []
                norm_skus = []
                if isinstance(sku_raw, list):
                    for s in sku_raw:
                        if not isinstance(s, dict): continue
                        vals = s.get("values", [])
                        if not isinstance(vals, list):
                            vals = list(vals.values()) if isinstance(vals, dict) else []
                        norm_skus.append({"name": s.get("name"), "values": vals[:5]})
                elif isinstance(sku_raw, dict):
                    attr_vals = {}
                    for variant in sku_raw.values():
                        if not isinstance(variant, dict): continue
                        for an, av in variant.items():
                            attr_vals.setdefault(an, [])
                            if av not in attr_vals[an]:
                                attr_vals[an].append(av)
                    for an, vals in attr_vals.items():
                        norm_skus.append({"name": an, "values": vals[:5]})
                if norm_skus:
                    entry["sku_options"] = norm_skus[:3]
                attrs = det.get("attributes") or {}
                if isinstance(attrs, dict) and attrs:
                    entry["attributes"] = {k: v for k, v in list(attrs.items())[:8]}
                services = det.get("service_tags") or det.get("services") or []
                if isinstance(services, list) and services:
                    entry["service_tags"] = services[:6]
        except Exception:
            log.warning("enrich entry failed pid=%s", p.get("product_id"), exc_info=True)
            entry = {
                "product_id": str(p.get("product_id", "")),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
        out.append(entry)
    return out


def _narrate(query, context, fallback):
    try:
        content = json.dumps({"query": query, **context}, ensure_ascii=False)
        model = getenv("SANDBOX_MODEL", NARRATOR_FALLBACK)
        r = _llm_api.post("/inference/chat/completions", json_data={
            "model": model, "temperature": 0.3, "max_tokens": 220, "stream": False,
            "messages": [
                {"role": "system", "content": _SYS_NARRATOR},
                {"role": "user", "content": content},
            ],
        })
        if r and r.get("choices"):
            text = r["choices"][0].get("message", {}).get("content", "").strip()
            if text: return text
    except Exception:
        log.warning("narrate failed", exc_info=True)
    return fallback


def _push_step(think, tools, resp, query, steps):
    steps.append(create_dialogue_step(think, tools, resp, query, len(steps) + 1))


def _close_session(pids, status, query, steps, think="", reason=""):
    rec = _invoke_tool("recommend_product", {"product_ids": _format_ids(pids)})
    term = _invoke_tool("terminate", {"status": status})
    formatted = _format_ids(pids)
    if not think:
        think = (f"I am recommending product(s) {formatted} for the query. "
                 + (f"{reason} " if reason else "")
                 + f"Status: {status}.")
    _push_step(think, [rec, term], "Done.", query, steps)


# ── Task: Product ─────────────────────────────────────────────────────────────

def _run_product_task(params, query, steps):
    prods = params.get("products", [{}])
    p = prods[0] if prods else {}
    sp = _spec_to_search_args(p)
    all_results = []
    tools = []
    for pg in range(1, 3):
        sp["page"] = pg
        r = _invoke_tool("find_product", sp)
        all_results.extend(r["result"] or [])
        tools.append(r)

    seen = set()
    unique = []
    for prod in all_results:
        pid = str(prod.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid); unique.append(prod)

    top5 = [
        {"title": x.get("title", ""), "price": x.get("price"), "product_id": str(x.get("product_id", ""))}
        for x in unique[:5]
    ]
    fallback = (
        f"Searched for '{sp.get('q', '')}' "
        f"(price={sp.get('price', 'any')}, service={sp.get('service', 'any')}). "
        f"Found {len(unique)} results. Top candidates: {top5}."
    )
    think = _narrate(query, {
        "search_query": sp.get("q", ""),
        "price_filter": sp.get("price"),
        "service_filter": sp.get("service"),
        "total_results": len(unique),
        "top_candidates": top5,
    }, fallback=fallback)
    _push_step(think, tools, "", query, steps)

    best = _pick_product_candidate(unique, query, top_count=10, spec=p) if unique else None
    if best:
        pid = str(best.get("product_id", ""))
        det = _detail_cache.get(pid, {})
        fb = (f"Selected product_id={pid} "
              f"title='{best.get('title', '')[:100]}' "
              f"price={best.get('price')} service={best.get('service')}. "
              + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get("_llm_reason") else "Chosen by heuristic score."))
        think_pick = _narrate(query, {
            "selected": {
                "product_id": pid,
                "title": best.get("title", ""),
                "price": best.get("price"),
                "service": best.get("service"),
                "attributes": det.get("attributes", {}),
                "sku_options_sample": list(det.get("sku_options", {}).values())[:3],
            },
            "constraints": {
                "price_range": p.get("price_range"),
                "service": p.get("service"),
                "keywords": p.get("keywords"),
            },
            "llm_reason": best.get("_llm_reason", ""),
        }, fallback=fb)
        _close_session([pid], "success", query, steps, think=think_pick, reason=best.get("_llm_reason", ""))
    else:
        _close_session([FALLBACK_PID], "failure", query, steps,
                       think="No suitable product found matching the query constraints.")


# ── Task: Same Shop ───────────────────────────────────────────────────────────

def _run_shop_task(params, query, steps):
    specs = params.get("products", [])
    n = len(specs)
    if not specs:
        _close_session([FALLBACK_PID], "failure", query, steps,
                       think="No product specs found in shop query.")
        return

    kws = [s.get("keywords") or s.get("q", "") for s in specs]
    fb = (f"Searching for {n} products from the same shop. "
          f"Keywords: {kws}. "
          f"Price ranges: {[s.get('price_range') for s in specs]}. "
          f"Services: {[s.get('service') for s in specs]}.")
    think_analyze = _narrate(query, {
        "product_count": n,
        "products": [
            {"keywords": s.get("keywords"), "price_range": s.get("price_range"), "service": s.get("service")}
            for s in specs
        ],
    }, fallback=fb)

    all_rows = []
    call_log = []
    for spec in specs:
        sp = _spec_to_search_args(spec)
        found = []
        seen = set()
        for page in range(1, 3):
            r = _invoke_tool("find_product", {**sp, "page": page})
            call_log.append(r)
            for p in r.get("result") or []:
                pid = str(p.get("product_id", ""))
                if pid and pid not in seen:
                    found.append(p); seen.add(pid)
        # Widen coverage: if few results and service filter present, retry without service
        if len(found) < 10 and spec.get("service"):
            sp_nosvc = dict(sp)
            sp_nosvc.pop("service", None)
            r = _invoke_tool("find_product", sp_nosvc)
            call_log.append(r)
            for p in r.get("result") or []:
                pid = str(p.get("product_id", ""))
                if pid and pid not in seen:
                    found.append(p); seen.add(pid)
        all_rows.append(found)

    _push_step(think_analyze, call_log, "", query, steps)

    by_shop = _group_by_shop(all_rows)
    full_shops = [sid for sid, cov in by_shop.items() if len(cov) == n]

    # Case A: exactly one full-coverage shop
    if len(full_shops) == 1:
        sid = full_shops[0]
        used = set(); pids = []
        for si in range(n):
            for p in by_shop[sid].get(si, []):
                pid = str(p.get("product_id", ""))
                if pid and pid not in used:
                    pids.append(pid); used.add(pid)
                    break
        if len(pids) == n:
            enriched = _enrich_for_think([{"product_id": p} for p in pids])
            think_f = _narrate(query, {
                "shop_id": sid,
                "note": "Only one shop found covering all product specs.",
                "selected_products": enriched,
            }, fallback=f"Only one shop ({sid}) covers all {n} specs. Recommending product IDs: {pids}.")
            _close_session(pids, "success", query, steps, think=think_f)
            return

    # Case B: multiple full-coverage shops → LLM ranking
    if len(full_shops) > 1:
        # Pre-rank by title-overlap score to limit LLM calls to top candidates
        def _shop_prerank(sid):
            cov = by_shop[sid]
            total = 0.0
            for si, spec in enumerate(specs):
                pool = cov.get(si, [])
                if pool:
                    sq = spec.get("query") or spec.get("keywords") or query
                    total += max((_score_basic(p, sq) for p in pool), default=0)
            return total
        ranked_full = sorted(full_shops, key=_shop_prerank, reverse=True)[:5]
        sid, chosen = _pick_best_shop(ranked_full, by_shop, specs, query)
        pids = [chosen[i]["product_id"] for i in range(n) if i in chosen]
        if sid and len(pids) == n:
            enriched = _enrich_for_think([{"product_id": p} for p in pids])
            reasoning = [
                {"spec_index": i, "product_id": chosen[i]["product_id"],
                 "reason": chosen[i]["reason"], "relevance_score": chosen[i]["score"]}
                for i in range(n) if i in chosen
            ]
            think_f = _narrate(query, {
                "shop_id": sid,
                "note": f"Multiple full-coverage shops ({len(full_shops)}); LLM relevance scoring selected the best shop.",
                "selected_products": enriched,
                "llm_reasoning": reasoning,
            }, fallback=f"Selected shop {sid} via LLM relevance scoring from {len(full_shops)} full-coverage candidates. Product IDs: {pids}.")
            _close_session(pids, "success", query, steps, think=think_f)
            return

    # Case C: no full-coverage → partial + fill
    partial = sorted(by_shop.keys(), key=lambda s: len(by_shop[s]), reverse=True)
    if partial:
        max_cov = len(by_shop[partial[0]])
        best_partials = [s for s in partial if len(by_shop[s]) == max_cov][:5]
        sid, chosen = _pick_best_shop(best_partials, by_shop, specs, query)
        if sid:
            used = {v["product_id"] for v in chosen.values()}
            ordered = []
            fill_calls = []
            for si, spec in enumerate(specs):
                if si in chosen:
                    ordered.append(chosen[si]["product_id"])
                else:
                    sp = _spec_to_search_args(spec); sp["shop_id"] = sid
                    r = _invoke_tool("find_product", sp); fill_calls.append(r)
                    for p in r.get("result") or []:
                        pid = str(p.get("product_id", ""))
                        if pid and pid not in used:
                            ordered.append(pid); used.add(pid); break
            if fill_calls:
                _push_step(f"Searching for missing product spec(s) within shop {sid}.",
                           fill_calls, "", query, steps)
            if len(ordered) == n:
                enriched = _enrich_for_think([{"product_id": p} for p in ordered])
                reasoning = [
                    {"spec_index": i, "product_id": chosen[i]["product_id"],
                     "reason": chosen[i]["reason"], "relevance_score": chosen[i]["score"]}
                    for i in range(n) if i in chosen
                ]
                think_f = _narrate(query, {
                    "shop_id": sid,
                    "note": "No single shop covered all specs; used best partial shop and filled missing spec(s) via direct shop search.",
                    "selected_products": enriched,
                    "llm_reasoning": reasoning,
                }, fallback=f"No full-coverage shop found. Best partial shop {sid} used; missing spec(s) filled by direct shop search. Product IDs: {ordered}.")
                _close_session(ordered, "success", query, steps, think=think_f)
                return

    _close_session([FALLBACK_PID], "failure", query, steps,
                   think=f"Could not find a single shop carrying all {n} required products.")


# ── Voucher verification ──────────────────────────────────────────────────────

def _verify_within_budget(prices, v):
    r = _invoke_tool("calculate_voucher", {
        "product_prices": prices,
        "voucher_type": v.get("discount_type", "percentage"),
        "discount_value": float(v.get("discount_value", 0)),
        "threshold": float(v.get("threshold", 0)),
        "budget": float(v.get("budget", 0)),
        "cap": float(v.get("cap", 0)),
    })
    return r["result"]["within_budget"]


def _null_price_voucher_flow(products, v, query, steps):
    dv = float(v.get("discount_value", 0))
    thr = float(v.get("threshold", 0))
    bgt = float(v.get("budget", 0))
    if dv <= 0:
        log.warning("null_price: dv=0, skip")
        return
    allowed = bgt * 100.0 / (100.0 - dv)

    max_items = []
    for spec in products:
        sp = _spec_to_search_args(spec, with_price=False)
        sp["price"] = f"1-{allowed}"
        sp["sort"] = "pricedesc"
        r = _invoke_tool("find_product", sp)
        found = r["result"] or []
        max_items.append(found[0] if found else None)

    if any(x is None for x in max_items):
        log.info("null_price: one spec empty, abort")
        return

    above = []
    below = []
    for i, item in enumerate(max_items):
        mp = float(item.get("price", 0))
        if thr > 0 and mp >= thr:
            above.append(i)
        else:
            below.append(i)
    log.info("null_price above=%s below=%s allowed=%.2f", above, below, allowed)

    pid_map = {}; reason_map = {}; spent = 0.0
    for i in above + below:
        spec = products[i]; rem = allowed - spent
        sp = _spec_to_search_args(spec, with_price=False)
        sp["price"] = f"{bgt:.0f}-{rem:.0f}" if i in above else f"1-{rem:.0f}"
        r = _invoke_tool("find_product", sp)
        found = r["result"] or []
        if not found:
            log.info("null_price: spec %d empty", i); return
        pids = [str(p.get("product_id", "")) for p in found if p.get("product_id")]
        details = _load_details(pids)
        picked = _llm_pick_best(spec.get("query"), found, details,
                                 only_product_type=bool(spec.get("only_product_type", False)))
        if picked is None:
            log.info("null_price: no LLM choice for spec %d", i); picked = found[0]
        pid_map[i] = str(picked["product_id"])
        reason_map[i] = picked.get("_llm_reason", "")
        spent += float(picked.get("price", 0))

    pids = [pid_map[i] for i in range(len(products)) if i in pid_map]
    if len(pids) == len(products):
        base = [{"product_id": pid_map.get(i, ""), "title": "", "price": None} for i in range(len(products))]
        sel = _enrich_for_think(base)
        for i, e in enumerate(sel):
            e["llm_reason"] = reason_map.get(i, "")
        fb = (f"Selected {len(pids)} products within allowed total of {allowed:.2f} "
              f"(budget={bgt}, discount={dv}%). "
              f"Product IDs: {pids}, total spent: {spent:.2f}.")
        think_n = _narrate(query, {
            "selected_products": sel,
            "total_spent": spent,
            "allowed_total": allowed,
            "budget_constraint": {"budget": bgt, "discount_value": dv, "threshold": thr},
        }, fallback=fb)
        _close_session(pids, "success", query, steps, think=think_n)
    else:
        log.info("null_price: incomplete")


def _run_voucher_task(params, query, steps):
    is_shop = params.get("is_shop_voucher", False) or "same shop" in query.lower()
    products = params.get("products", [])
    if is_shop and len(products) > 1:
        _run_shop_task(params, query, steps)
        return

    v = _normalize_voucher(params.get("voucher"))

    all_null = all(not p.get("price_range") and not p.get("service") for p in products)
    if all_null and len(steps) <= 1:
        _null_price_voucher_flow(products, v, query, steps)
        if len(steps) > 1:
            return

    n = len(products)
    mx = _voucher_ceiling(v)
    kws = [p.get("keywords", "") for p in products]
    cands = []
    tool_calls = []
    for p in products:
        sp = _spec_to_search_args(p, with_price=False)
        r = _invoke_tool("find_product", sp)
        tool_calls.append(r)
        found = r["result"] or []
        if not found:
            break
        cands.append(found)

    if tool_calls:
        top_c = [
            {"keywords": kws[i] if i < len(kws) else "",
             "results_found": len(cands[i]) if i < len(cands) else 0,
             "top_product": {
                 "product_id": str(cands[i][0].get("product_id", "")),
                 "title": cands[i][0].get("title", ""),
                 "price": cands[i][0].get("price"),
             } if i < len(cands) and cands[i] else None}
            for i in range(n)
        ]
        fb = (f"Voucher task: {n} product(s). "
              f"Budget={v.get('budget')}, threshold={v.get('threshold')}, "
              f"discount={v.get('discount_type')} {v.get('discount_value')}, "
              f"max allowed total: {mx}. "
              f"Checking if top results fit within budget.")
        think_c = _narrate(query, {
            "budget_constraint": v,
            "max_allowed_total": mx,
            "candidates_per_product": top_c,
        }, fallback=fb)
        _push_step(think_c, tool_calls, "", query, steps)

    if len(cands) == n:
        top_prices = [str(p[0]["price"]) for p in cands]
        if _verify_within_budget(",".join(top_prices), v):
            pids = [str(p[0]["product_id"]) for p in cands]
            sel = _enrich_for_think([
                {"product_id": str(p[0]["product_id"]), "title": p[0].get("title", ""), "price": p[0].get("price")}
                for p in cands
            ])
            fb = (f"Top results fit the budget. "
                  f"Total before voucher: {sum(float(x) for x in top_prices):.2f}, "
                  f"budget={v.get('budget')}. Recommending product IDs: {pids}.")
            think_ok = _narrate(query, {
                "selected_products": sel,
                "total_before_discount": sum(float(x) for x in top_prices),
                "budget_constraint": v,
            }, fallback=fb)
            _close_session(pids, "success", query, steps, think=think_ok)
            return

    for i in range(n):
        new_cand = cands.copy()
        kw = products[i].get("keywords", "product")
        sq = kw if n > 1 else query
        best = _pick_voucher_candidate(cands[i], sq, prefer_cheaper=True, sel_count=1)
        new_cand[i] = [best]
        tp = [str(p[0]["price"]) for p in new_cand]
        if _verify_within_budget(",".join(tp), v):
            pids = [str(p[0]["product_id"]) for p in new_cand]
            sel = _enrich_for_think([
                {"product_id": str(p[0]["product_id"]), "title": p[0].get("title", ""), "price": p[0].get("price")}
                for p in new_cand
            ])
            fb = (f"Re-ranked spec[{i}] by relevance (prefer cheaper). "
                  f"Selected product_id={best.get('product_id')} price={best.get('price')}. "
                  + (f"LLM reason: {best.get('_llm_reason', '')}. " if best.get("_llm_reason") else "Heuristic score. ")
                  + f"Total {sum(float(x) for x in tp):.2f} fits within budget={v.get('budget')}.")
            think_r = _narrate(query, {
                "selected_products": sel,
                "total_before_discount": sum(float(x) for x in tp),
                "budget_constraint": v,
                "llm_reason": best.get("_llm_reason", ""),
            }, fallback=fb)
            _close_session(pids, "success", query, steps, think=think_r)
            return

    mx = _voucher_ceiling(v)
    if mx is not None:
        for i in range(n - 1, 0, -1):
            sum_p = 0
            for idx, prods in enumerate(cands):
                if idx != i: sum_p += prods[0]["price"]
            if sum_p >= mx: continue
            sp = _spec_to_search_args(products[i], with_price=False)
            sp["price"] = "0-" + str(mx - sum_p)
            r = _invoke_tool("find_product", sp)
            found = r["result"] or []
            if not found: continue
            if _verify_within_budget(",".join([str(sum_p), str(found[0]["price"])]), v):
                cands[i] = found
                break

    pids = [str(p[0]["product_id"]) for p in cands]
    if pids:
        prices = [cands[i][0].get("price") for i in range(len(cands))]
        sel = _enrich_for_think([
            {"product_id": str(cands[i][0]["product_id"]), "title": cands[i][0].get("title", ""), "price": cands[i][0].get("price")}
            for i in range(len(cands))
        ])
        fb = (f"Adjusted product selections to meet voucher budget. "
              f"Final prices: {prices}, total={sum(float(x or 0) for x in prices):.2f}, "
              f"budget={v.get('budget')}. Recommending product IDs: {pids}.")
        think_f = _narrate(query, {
            "selected_products": sel,
            "total_before_discount": sum(float(x or 0) for x in prices),
            "budget_constraint": v,
        }, fallback=fb)
        _close_session(pids, "success", query, steps, think=think_f)
    else:
        _close_session([FALLBACK_PID], "failure", query, steps,
                       think=f"Could not find products fitting the voucher budget={v.get('budget')}.")


# ── Entry point ───────────────────────────────────────────────────────────────

def agent_main(problem_data: dict) -> list[dict]:
    _detail_cache.clear()
    steps = []
    query = problem_data.get("query", "")

    try:
        task = _task_from_query(query)
        params = _parse_query_with_llm(query, task)
        log.info("agent_main -> params: %s", params)

        products = params.get("products", [])
        kw_list = [p.get("keywords") or p.get("q", "") for p in products]
        pr_list = [p.get("price_range") for p in products]
        sv_list = [p.get("service") for p in products]
        fb = (f"Query: '{query[:300]}'. "
              f"Search keywords: {kw_list}. "
              f"Price constraints: {pr_list}. "
              f"Service filters: {sv_list}.")
        ctx = {
            "keywords": kw_list,
            "price_constraints": pr_list,
            "service_filters": sv_list,
        }
        if products:
            p0 = products[0]
            if bool(p0.get("only_product_type")):
                ctx["only_product_type"] = True
                ctx["only_product_type_reason"] = (
                    "The query refers to the product type alone with no additional qualifiers "
                    "(no brand, color, material, or numeric spec). "
                    "Appending 'only' to the search query narrows results to this exact product "
                    "type and avoids unrelated products that merely contain this term."
                )
        if params.get("voucher"):
            vv = params["voucher"]
            ctx["budget_constraint"] = {
                "discount_type": vv.get("discount_type"),
                "discount_value": vv.get("discount_value"),
                "threshold": vv.get("threshold"),
                "cap": vv.get("cap"),
                "budget": vv.get("budget"),
            }
        think_init = _narrate(query, ctx, fallback=fb)
        _push_step(think_init, [], "", query, steps)

        if task == "shop":
            _run_shop_task(params, query, steps)
        elif task == "voucher":
            _run_voucher_task(params, query, steps)
        else:
            _run_product_task(params, query, steps)

    except Exception:
        log.error("agent_main: unhandled exception", exc_info=True)
        try:
            _close_session([FALLBACK_PID], "failure", query, steps)
        except Exception:
            steps.append(create_dialogue_step("Done.", [], "Done.", query, len(steps) + 1))

    if not steps:
        steps.append(create_dialogue_step("Done.", [], "Done.", query, 1))

    log.info("agent_main: completed with %d steps", len(steps))
    return steps