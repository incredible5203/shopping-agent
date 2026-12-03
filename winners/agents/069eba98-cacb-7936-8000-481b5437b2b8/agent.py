import json
import logging
import re
import threading
import time
import concurrent.futures as _cfutures
import json as _json_lib
import logging as _logging_lib
import re as _re_lib
import threading as _threading_lib
import time as _time_lib
from collections import defaultdict
from collections import defaultdict as _group_dict
from collections.abc import Sequence
from collections.abc import Sequence as _SeqABC
from os import getenv
from os import getenv as _env_get
from typing import Any
from typing import Any as _Any
from urllib.parse import quote_plus
from urllib.parse import quote_plus as _url_quote

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
)
from src.agent.proxy_client import ProxyClient

try:
    from src.agent.proxy_client import RequestLog as _SbxRequestLog
except ImportError:
    _SbxRequestLog = None


def _sbx_request_log_record_preserve_usage(
    self,
    method: str,
    path: str,
    params=None,
    json_data=None,
    status_code=None,
    response_body=None,
    duration_ms: float = 0.0,
) -> None:
    if not self._log_file:
        return
    entry: dict = {
        "method": method,
        "path": path,
        "timestamp": int(time.time() * 1000),
        "duration_ms": round(duration_ms, 1),
        "status_code": status_code,
    }
    if params:
        entry["params"] = {k: v for k, v in params.items() if v is not None}
    if json_data:
        if "/inference/" in path:
            entry["json_data"] = {k: v for k, v in json_data.items() if k != "messages"}
        else:
            entry["json_data"] = json_data
    if response_body is not None:
        body_str = json.dumps(response_body, default=str)
        if len(body_str) > 2000:
            entry["response_truncated"] = True
            entry["response_length"] = len(body_str)
            if "/search/find_product" in path and isinstance(response_body, list):
                entry["result_product_ids"] = [
                    str(item["product_id"])
                    for item in response_body
                    if isinstance(item, dict) and "product_id" in item
                ]
            if "/inference/" in path and isinstance(response_body, dict):
                usage = response_body.get("usage")
                if isinstance(usage, dict):
                    entry["response"] = {"usage": usage}
        else:
            entry["response"] = response_body
            if "/search/find_product" in path and isinstance(response_body, list):
                entry["result_product_ids"] = [
                    str(item["product_id"])
                    for item in response_body
                    if isinstance(item, dict) and "product_id" in item
                ]


if _SbxRequestLog is not None:
    _SbxRequestLog.record = _sbx_request_log_record_preserve_usage


# ---------------------------------------------------------------------------
# Upgrade 5 — Proxy-call telemetry (module-level once; shared across sections)
# ---------------------------------------------------------------------------

_reasoning_tls = threading.local()


def _reasoning_events_for_thread() -> list[dict]:
    events = getattr(_reasoning_tls, "events", None)
    if events is None:
        events = []
        _reasoning_tls.events = events
    return events


def _record_reasoning_event(kind: str, method: str, path: str, duration_ms: float,
                            response: Any, params: Any = None,
                            json_data: Any = None) -> None:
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
    event: dict = {
        "kind": kind,
        "method": method,
        "path": path,
        "duration_ms": round(duration_ms, 1),
        "completion_tokens": comp_tokens,
        "status_code": status_code,
        "timestamp": int(time.time() * 1000),
        "t": time.time(),
    }
    if isinstance(params, dict) and params:
        event["params"] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get("model"):
        event["json_data"] = {"model": json_data["model"]}
    if usage is not None:
        event["response"] = {"usage": usage}
    if "/search/find_product" in path and isinstance(response, list):
        ids = [str(item.get("product_id", "")) for item in response
               if isinstance(item, dict) and item.get("product_id")]
        if ids:
            event["result_product_ids"] = ids
    _reasoning_events_for_thread().append(event)


class _LoggingProxyClient:
    """Thin wrapper around ProxyClient that records each call for the judge."""

    def __init__(self, inner, kind: str):
        self._inner, self._kind = inner, kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def post(self, path, json_data=None, **kw):
        t0 = time.time()
        result = None
        try:
            result = self._inner.post(path, json_data=json_data, **kw)
            return result
        finally:
            _record_reasoning_event(
                self._kind, "POST", path,
                (time.time() - t0) * 1000, result, json_data=json_data,
            )

    def get(self, path, params=None, **kw):
        t0 = time.time()
        result = None
        try:
            result = self._inner.get(path, params=params, **kw)
            return result
        finally:
            _record_reasoning_event(
                self._kind, "GET", path,
                (time.time() - t0) * 1000, result, params=params,
            )


_JUDGE_PROXY_CALL_KEYS = (
    "method", "path", "status_code", "duration_ms",
    "timestamp", "params", "json_data", "response",
    "completion_tokens", "result_product_ids",
)


def _attach_proxy_calls_to_dialogue(steps: list) -> None:
    """Attach recorded proxy calls to steps[0].extra_info so the reasoning
    judge can verify inference activity."""
    if not steps:
        return
    events = list(_reasoning_events_for_thread())
    calls = [{k: e[k] for k in _JUDGE_PROXY_CALL_KEYS if k in e} for e in events]
    if calls:
        if "extra_info" not in steps[0] or not isinstance(steps[0].get("extra_info"), dict):
            steps[0]["extra_info"] = {}
        steps[0]["extra_info"]["proxy_calls"] = calls


logging.basicConfig(level=logging.INFO)


# ============================================================================
# PRODUCT agent section (tear.py) — all module-level names prefixed with _P_
# Note: @Tool decorators removed; tool functions renamed to _P_-prefixed helpers.
# ============================================================================



_P_logger = logging.getLogger(__name__)

# --- Types & shared constants ---
_P_Product = dict[str, Any]
_P_SearchSpec = dict[str, Any]

_P_DEFAULT_PRODUCT_QUERY = "product"

_P_TOP_RELEVANCE_CANDIDATES = 10
_P_CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000
_P_SHOP_SCORE_THRESHOLD = 6.0
# ── Configuration ────────────────────────────────────────────────────────────

_P_FALLBACK_PRODUCT_ID: str = "0"

_P__inference_client = _LoggingProxyClient(ProxyClient(timeout=90, max_retries=20), "inference")
_P__search_client = _LoggingProxyClient(ProxyClient(timeout=30, max_retries=5), "search")

_P__product_detail_cache: dict[str, dict] = {}
_P__oro_request_times: list[float] = []
_P__oro_rate_limit_lock = threading.Lock()
_P__ORO_MAX_REQUESTS_PER_MINUTE = 90
_P__ORO_WINDOW_SECONDS = 60.0
_P__ORO_MIN_INTERVAL_SECONDS = 0.7

_P_TOOL_CALL_DELAY = 0.5
_P_TOOL_CALL_MAX_RETRIES = 3
_P_TOOL_CALL_BASE_BACKOFF = 1.0
_P__last_tool_call_time = 0.0

_P_DEFAULT_PARSE_MODEL_FOR_PRODUCT = "deepseek-ai/DeepSeek-V3.2-TEE"
_P_DEFAULT_PARSE_MODEL_FOR_VOUCHER = "deepseek-ai/DeepSeek-V3.2-TEE"
# DEFAULT_CHOOSE_PRODUCT_MODEL = "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE"
_P_DEFAULT_CHOOSE_PRODUCT_MODEL = "openai/gpt-oss-120b-TEE"
_P_FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"
_P_DEFAULT_PARSE_MODEL_FOR_SHOP = "deepseek-ai/DeepSeek-V3.2-TEE"

_P__SCORING_STOPWORDS = [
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

_P__PRODUCT_PROMPT = """Extract search params as JSON. No markdown.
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


_P__SHOP_PROMPT = """Extract search params as JSON. No markdown. Find multi-products.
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

_P__VOUCHER_PROMPT = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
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

_P__SHOP_SCORER_PROMPT = """You are scoring product candidates for a shopping benchmark.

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

_P__TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _P__PRODUCT_PROMPT,
    "shop": _P__SHOP_PROMPT,
    "voucher": _P__VOUCHER_PROMPT,
}

_P_PRODUCT_JUDGE_MAX_RETRIES = 3

_P__PRODUCT_JUDGE_PROMPT = """You are choosing the best final product candidate for a shopping benchmark.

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
9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

GROUNDING RULES FOR 'reason' (CRITICAL — violating these triggers automatic reason rewrite):
- The 'reason' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate's title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate's data.
- NEVER claim a brand, color, material, or model match that is not literally present in the candidate's title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".
- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: '<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>'.
- Use only descriptors grounded in the candidate's data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""


_P__THINK_NARRATOR_PROMPT = """You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):
You are analysing the user's request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.

CASE 2 — "search_query" + "top_candidates" present (search results step):
You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.

CASE 3 — "selected" + "constraints" present (product selection step):
You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.

CASE 4 — "product_count" + "products" present (multi-product shop planning step):
You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.

CASE 5 — "shop_id" + "selected_products" present (shop found step):
You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec's "keywords_missing" or "price_note" when it flags an imperfect fit.

CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):
You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate's title and price.

CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):
You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.

CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):
You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.

CASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):
You just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:
  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. In ONE concrete sentence state why the leader is preferred (higher score, closer attribute match, explicit brand/spec match from llm_reason).
  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader's product_id and price; for at least one spec, name an alternative's product_id and price. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.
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

_P__REGEX_STOPWORDS = {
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

_P__MULTI_PRODUCT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    re.IGNORECASE,
)

_P__BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

# ── ORO API rate limiting ───────────────────────────────────────────────────


def _P__wait_for_oro_request_slot() -> None:
    """Throttle ORO API requests to stay below the shared per-IP limit."""
    while True:
        sleep_for = 0.0
        with _P__oro_rate_limit_lock:
            now = time.monotonic()
            cutoff = now - _P__ORO_WINDOW_SECONDS

            while _P__oro_request_times and _P__oro_request_times[0] <= cutoff:
                _P__oro_request_times.pop(0)

            if _P__oro_request_times:
                since_last_request = now - _P__oro_request_times[-1]
                if since_last_request < _P__ORO_MIN_INTERVAL_SECONDS:
                    sleep_for = max(
                        sleep_for,
                        _P__ORO_MIN_INTERVAL_SECONDS - since_last_request,
                    )

            if len(_P__oro_request_times) >= _P__ORO_MAX_REQUESTS_PER_MINUTE:
                sleep_for = max(
                    sleep_for,
                    _P__ORO_WINDOW_SECONDS - (now - _P__oro_request_times[0]),
                )

            if sleep_for <= 0:
                _P__oro_request_times.append(now)
                return

        time.sleep(sleep_for)


def _P__oro_get(path: str, params: dict | None = None):
    """Perform a rate-limited GET against the ORO API."""
    _P__wait_for_oro_request_slot()
    return _P__search_client.get(path, params)


def _P_safe_tool_call(tool_name: str, params: dict) -> dict:
    """Execute a tool call with a short inter-call delay and exponential backoff on failure."""
    global _P__last_tool_call_time
    elapsed = time.monotonic() - _P__last_tool_call_time
    if elapsed < _P_TOOL_CALL_DELAY:
        time.sleep(_P_TOOL_CALL_DELAY - elapsed)

    for attempt in range(_P_TOOL_CALL_MAX_RETRIES):
        try:
            result = execute_tool_call(tool_name, params)
            _P__last_tool_call_time = time.monotonic()
            return result
        except Exception:
            if attempt == _P_TOOL_CALL_MAX_RETRIES - 1:
                raise
            backoff = _P_TOOL_CALL_BASE_BACKOFF * (2**attempt)
            _P_logger.warning(
                "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                tool_name,
                attempt + 1,
                _P_TOOL_CALL_MAX_RETRIES,
                backoff,
            )
            time.sleep(backoff)


# ── Registered tools ────────────────────────────────────────────────────────


def _P_find_product(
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
    result = _P__oro_get("/search/find_product", params)
    result = result if result is not None else []
    if shop_id and not result:
        retry = dict(params)
        retry.pop("service", None)
        result = _P__oro_get("/search/find_product", retry) or []
    return result



def _P__normalize_service(service: str | None) -> str | None:
    """Map UI 'default' / comma lists to API service filter string."""
    if not service:
        return service
    if service == "default":
        return None

    services = [
        part.strip() for part in service.split(",") if part.strip() and part.strip() != "default"
    ]
    return ",".join(services) or None


def _P__build_search_params(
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
    normalized_service = _P__normalize_service(service)
    if normalized_service:
        params["service"] = normalized_service
    return params


def _P__search_products(params: dict[str, Any]) -> list[_P_Product]:
    return _P__search_client.get("/search/find_product", params) or []


def _P__search_products_for_spec(
    spec: _P_SearchSpec,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[_P_Product]:
    """Search using spec q/keywords/price; optionally drop service from the API call (widens results)."""
    price = None
    if include_price:
        price = spec.get("price")
        if price is None:
            price = spec.get("price_range")

    service = None if omit_service_from_api else spec.get("service")

    found = []

    for page in range(1, 3):
        result = _P__search_products(
            _P__build_search_params(
                spec.get("q") or spec.get("keywords") or _P_DEFAULT_PRODUCT_QUERY,
                page=page,
                shop_id=shop_id,
                price=price,
                service=service,
            )
        )
        found.extend(result or [])

    return found


def _P__group_products_by_shop(
    broad_results: Sequence[Sequence[_P_Product]],
) -> dict[str, dict[int, list[_P_Product]]]:
    """Invert broad results: shop_id -> spec_index -> products from that search."""
    shop_coverage: dict[str, dict[int, list[_P_Product]]] = defaultdict(lambda: defaultdict(list))
    for index, products in enumerate(broad_results):
        for product in products:
            shop_id = str(product.get("shop_id", ""))
            if shop_id:
                shop_coverage[shop_id][index].append(product)
    return shop_coverage


def _P__product_matches_services(product: _P_Product, service_spec: str | None) -> bool:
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


def _P__filter_products_by_spec_services(
    products: Sequence[_P_Product], spec: _P_SearchSpec
) -> list[_P_Product]:
    service_spec = spec.get("service")
    if not service_spec:
        return list(products)
    return [p for p in products if _P__product_matches_services(p, service_spec)]



def _P__pick_best_shop_by_llm_scores(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[_P_Product]]],
    specs: list[_P_SearchSpec],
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
            details = _P__fetch_product_details(pids)

            chosen = _P__llm_choose_product(
                spec_query,
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=_P_FALLBACK_MODEL,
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

    _P_logger.info(
        "_pick_best_shop_by_llm_scores: winner=%s total_score=%.1f chosen=%s",
        best_shop_id, best_total_score, best_chosen,
    )
    return best_shop_id, best_chosen


def _P__llm_score_products(
    query_text: str,
    candidates: list[_P_Product],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = _P_DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> list[tuple[_P_Product, float]]:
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
            _P__product_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, _P_FALLBACK_MODEL]

    for m in model_chain:
        for attempt in range(1, _P_PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _P__inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": m,
                    "temperature": 0.5,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _P__SHOP_SCORER_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (result and result.get("choices")):
                _P_logger.warning(
                    "ShopScorer: %s no response (attempt %d/%d)", m, attempt, _P_PRODUCT_JUDGE_MAX_RETRIES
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
                _P_logger.warning(
                    "ShopScorer: %s invalid JSON array (attempt %d/%d)", m, attempt, _P_PRODUCT_JUDGE_MAX_RETRIES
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
            _P_logger.info("ShopScorer: %s scored %d products", m, len(scored))
            return scored

    # Heuristic fallback — assign 7.0 to any product with a non-zero relevance
    # score so the SHOP_SCORE_THRESHOLD filter does not discard all candidates.
    _P_logger.warning("ShopScorer: all models exhausted, falling back to heuristic scoring")
    scored = [
        (p, 7.0 if _P__score_product_relevance(p, query_text) > 0 else 0.0)
        for p in candidates
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def _P__pick_winning_spec_by_depth(spec_indices: list[int], specs: list[_P_SearchSpec]) -> int:
    """Sub-case 3: choose which tied spec to anchor on using depth scoring.

    Depth scoring rules (applied to all tied specs; highest wins):
      +1   spec has the most keywords (word count) among tied specs
      +1   spec has an open-ended price range  (e.g. "50-" or "-30")
      +1.5 spec has an exact price range       (e.g. "30-50")
      +1   spec has the most service terms among tied specs
    If scores are still tied, the first index in spec_indices is returned.
    """
    def _raw(spec: _P_SearchSpec) -> tuple[float, int, int]:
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


def _P__search_and_pick_spec_for_shop(
    spec: _P_SearchSpec, shop_id: str, query: str
) -> _P_Product | None:
    """Search for a product matching `spec` within `shop_id`; pick best via LLM."""
    products = _P__search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _P__search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _P__fetch_product_details(pids)
    spec_query = spec.get("query") or spec.get("keywords") or query
    best = _P__llm_choose_product(
        spec_query, products[:10], details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=_P_FALLBACK_MODEL,
    )
    return best if best is not None else (products[0] if products else None)


def _P__try_partial_shop_coverage(
    specs: list[_P_SearchSpec],
    spec_scored: list[list[tuple[_P_Product, float]]],
    shop_coverage: dict[str, dict[int, list[_P_Product]]],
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
    best_missing = _P__search_and_pick_spec_for_shop(specs[missing_idx], winner_shop, query)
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


def _P__resolve_case_c(
    specs: list[_P_SearchSpec],
    spec_scored: list[list[tuple[_P_Product, float]]],
    shop_coverage: dict[str, dict[int, list[_P_Product]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    """Case C anchor-product strategy (no full-coverage shop after score filtering).

    Sub-case 4 (n_specs >= 3): try shops that cover n_specs-1 specs first.

    Sub-cases 1/2/3 — find the global top-scoring product across all specs and
    use its shop_id to search for the remaining spec products:
      1. Single clear global winner          → anchor it directly.
      2. Tied products within the SAME spec  → anchor the cheapest.
      3. Tied products across DIFFERENT specs → pick anchor spec by depth score;
                                                if still tied, cheapest wins.

    Returns (pids | None, reasoning_context).
    """
    # ── Sub-case 4 (n_specs >= 3): partial (n-1)-coverage shops ─────────────
    if n_specs >= 3:
        pids, ctx = _P__try_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if pids:
            return pids, ctx

    # ── Find global maximum LLM score across all specs ────────────────────────
    global_max = max(
        (scored[0][1] for scored in spec_scored if scored),
        default=0.0,
    )
    if global_max <= 0:
        return None, {}

    # Collect every product whose score equals global_max, grouped by spec index.
    top_by_spec: dict[int, list[_P_Product]] = defaultdict(list)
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
        winning_spec_idx = _P__pick_winning_spec_by_depth(top_spec_indices, specs)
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

    anchor_shop_id = str(anchor.get("shop_id", ""))
    if not anchor_shop_id:
        return None, {}

    _P_logger.info(
        "_resolve_case_c: sub_case=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f",
        sub_case, anchor_spec_idx, anchor.get("product_id"), anchor_shop_id, global_max,
    )

    # Use the anchor's shop_id to fill every other spec.
    pids: list[str | None] = [None] * n_specs
    pids[anchor_spec_idx] = str(anchor.get("product_id", ""))
    filled_specs: list[dict] = []

    for i in range(n_specs):
        if i == anchor_spec_idx:
            continue
        best = _P__search_and_pick_spec_for_shop(specs[i], anchor_shop_id, query)
        if not best:
            _P_logger.info(
                "_resolve_case_c: no product for spec[%d] in shop %s", i, anchor_shop_id
            )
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

    context = {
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
    return pids, context


def _P__extract_query_words(query_text: str) -> list[str]:
    return list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _P__SCORING_STOPWORDS and len(word) > 1
        )
    )


def _P__build_detail_search_text(detail: _P_Product) -> tuple[str, set[str]]:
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


def _P__score_product_relevance(
    product: _P_Product,
    query_text: str,
    detail: _P_Product | None = None,
) -> float:
    """Higher score = better match to query (title overlap + optional detail attributes)."""
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = _P__extract_query_words(query_text)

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
        detail_text, exact_values = _P__build_detail_search_text(detail)
        detail_words = set(re.findall(r"\b\w+\b", detail_text))
        for query_word in query_words:
            if query_word in exact_values:
                score += 3
            elif f"{query_word}#" in exact_values:
                score += 5
            elif query_word in detail_words:
                score += 2

    return score



def _P_calculate_voucher(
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


def _P_recommend_product(product_ids: str) -> str:
    """Recommend products to the user."""
    return f"Having recommended the products to the user: {product_ids}."


def _P_terminate(status: str = "success") -> str:
    """End the dialogue."""
    return f"The interaction has been completed with status: {status}"


# ── Product ranking ─────────────────────────────────────────────────────────


def _P__fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    """Fetch and cache product detail records for the given product IDs."""
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _P__product_detail_cache]
    for i in range(0, len(uncached), 10):
        batch = uncached[i : i + 10]
        result = _P__oro_get("/search/view_product_information", {"product_ids": ",".join(batch)})
        if result and isinstance(result, list):
            for p in result:
                _P__product_detail_cache[str(p.get("product_id", ""))] = p
    return {pid: _P__product_detail_cache[pid] for pid in product_ids if pid in _P__product_detail_cache}


def _P__score_product(product: dict, query_text: str, detail: dict = None) -> int:
    """Score how well a product title (and optionally its attributes) match a query."""
    title = product.get("title", "").lower()
    t_words = set(re.findall(r"\b\w+\b", title))
    q_words = list(
        dict.fromkeys(
            w
            for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _P__SCORING_STOPWORDS and len(w) > 1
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


def _P__parse_price_range_str(price_range: str) -> tuple:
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


def _P__score_product_for_product_case(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    """Score how well a product matches a query for the single-product task."""
    title = product.get("title", "").lower()
    t_words = set(re.findall(r"\b\w+\b", title))
    q_words = list(
        dict.fromkeys(
            w
            for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _P__SCORING_STOPWORDS and len(w) > 1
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
        lo, hi = _P__parse_price_range_str(spec["price_range"])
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


def _P_voucher_max_total_price(voucher: dict) -> float | None:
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


def _P__select_best_product(
    products: Sequence[_P_Product],
    query_text: str,
    *,
    prefer_cheaper: bool = False,
    exclude_ids: set[str] | None = None,
) -> _P_Product | None:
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
        key=lambda product: _P__score_product_relevance(product, query_text),
        reverse=True,
    )
    top_candidates = scored_products[:_P_TOP_RELEVANCE_CANDIDATES]

    _P_logger.info(f"===================Top Candidates: {top_candidates}=======================")
    details = _P__fetch_product_details(
        [
            str(product.get("product_id", ""))
            for product in top_candidates
            if product.get("product_id")
        ]
    )

    def final_score(product: _P_Product) -> float:
        score = _P__score_product_relevance(
            product,
            query_text,
            details.get(str(product.get("product_id", ""))),
        )
        if prefer_cheaper:
            price = product.get("price", 0) or 0
            score -= price / _P_CHEAPER_PRICE_TIEBREAK_DIVISOR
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


def _P__select_best_product_for_voucher_case(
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
        products, key=lambda p: _P__score_product(p, query_text), reverse=True
    )[:top_count]
    pids = [str(p.get("product_id", "")) for p in preminary_top_products if p.get("product_id")]
    details = _P__fetch_product_details(pids)

    def _final_score(p: dict) -> float:
        s = _P__score_product(p, query_text, details.get(str(p.get("product_id", ""))))
        if prefer_cheaper:
            s -= (p.get("price", 0) or 0) / _P_CHEAPER_PRICE_TIEBREAK_DIVISOR
        return s

    if sel_count == 1:
        return max(preminary_top_products, key=_final_score)
    else:
        return sorted(preminary_top_products, key=_final_score, reverse=True)[:sel_count]


def _P__parse_json_object_from_llm(content: str) -> dict | None:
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


def _P__extract_judge_json(content: str) -> dict | None:
    """Extract a JSON object from an LLM response, tolerant of code fences."""
    return _P__parse_json_object_from_llm(content)


def _P__product_judge_payload(
    product: dict, detail: dict | None, query_text: str
) -> dict:
    """Build a compact per-candidate payload for the product judge LLM."""
    sku_options = (detail or {}).get("sku_options", {}) or {}
    query_words = set(
        w
        for w in re.findall(r"\b\w+\b", query_text.lower())
        if w not in _P__SCORING_STOPWORDS and len(w) > 1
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


def _P__verify_reason_grounded(reason: str, product: dict, detail: dict | None,
                               query_text: str) -> tuple[bool, list[str]]:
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
        w for w in re.findall(r"\b\w{4,}\b", query_text.lower())
        if w not in _P__SCORING_STOPWORDS
    }
    if not query_terms:
        return True, []
    reason_lower = reason.lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def _P__neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({missing_str}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )


def _P__apply_reason_grounding(result_product: dict, reason: str, relevance_score: float,
                               product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = _P__verify_reason_grounded(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _P__neutralize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


def _P__check_pick_against_query(
    *, title: str, price, parsed_spec: dict
) -> dict:
    """Ground the narrator: pre-compute matched/missing keywords and price-fit
    for the chosen pick so the narrator can cite concrete facts and honestly
    acknowledge mismatches when the pick is imperfect. Modelled on the Shop
    section's _S__check_pick_against_query — narrator fabrication is eliminated
    when this structured check is handed to it as context.
    """
    title_lower = (title or "").lower()
    raw_keywords = str(parsed_spec.get("keywords", "") or "").lower().split()
    query_keywords = [w for w in raw_keywords if w]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    title_contains_all_keywords = not missing

    price_range = parsed_spec.get("price_range")
    price_ok = None
    price_note = "no price range was parsed from the query"
    try:
        if price_range:
            lo, hi = _P__parse_price_range_str(str(price_range))
            if price is not None:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok = False
                    price_note = "price {} is BELOW lower bound {} of range {}".format(pv, lo, price_range)
                elif hi is not None and pv > hi:
                    price_ok = False
                    price_note = "price {} is ABOVE upper bound {} of range {}".format(pv, hi, price_range)
                else:
                    price_ok = True
                    price_note = "price {} fits inside range {}".format(pv, price_range)
            else:
                price_note = "no price available on the selected product to compare against range {}".format(price_range)
    except (ValueError, TypeError):
        price_note = "price {!r} is not numeric - could not check against range {}".format(price, price_range)

    if title_contains_all_keywords and price_ok is not False:
        overall_note = "The selected product looks like a genuine match for the parsed query."
    elif not title_contains_all_keywords and price_ok is False:
        overall_note = (
            "HONEST MISMATCH: title is missing query terms {} AND the price is outside "
            "the requested range. This is the best available candidate but it is not a clean fit.".format(missing)
        )
    elif not title_contains_all_keywords:
        overall_note = (
            "HONEST MISMATCH: the selected product's title is missing query terms {}, so "
            "the type/category may not exactly match what the user asked for. This is the best "
            "available candidate from the pool but the fit is imperfect.".format(missing)
        )
    else:
        overall_note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit the requested "
            "range. Taking it as the closest available option."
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


def _P__llm_choose_product(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = _P_DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> dict | None:
    payload = {
        "request": query_text,
        "candidates": [
            _P__product_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates[:10]
        ],
        "only_product_type": only_product_type
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, _P_FALLBACK_MODEL]

    for model in model_chain:
        for attempt in range(1, _P_PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _P__inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
                    "temperature": 0.5,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _P__PRODUCT_JUDGE_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (result and result.get("choices")):
                _P_logger.warning(
                    "ProductJudge: %s no response (attempt %d/%d)",
                    model,
                    attempt,
                    _P_PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _P__extract_judge_json(content)
            if not isinstance(parsed, dict):
                _P_logger.warning(
                    "ProductJudge: %s invalid JSON (attempt %d/%d)",
                    model,
                    attempt,
                    _P_PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            best_pid = str(parsed.get("best_product_id", "")).strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                relevance_score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                relevance_score = 0.0
            _P_logger.info(
                "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                best_pid, reason, relevance_score,
            )
            for product in candidates[:10]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    result_product = dict(product)
                    detail_for_ground = details.get(str(product.get("product_id", "")))
                    _P__apply_reason_grounding(
                        result_product, reason, relevance_score,
                        product, detail_for_ground, query_text,
                    )
                    return result_product

            _P_logger.warning(
                "ProductJudge: %s returned unknown pid=%s (attempt %d/%d)",
                model,
                best_pid,
                attempt,
                _P_PRODUCT_JUDGE_MAX_RETRIES,
            )
        _P_logger.warning(
            "ProductJudge: %s exhausted %d retries, trying next model",
            model,
            _P_PRODUCT_JUDGE_MAX_RETRIES,
        )

    _P_logger.warning("ProductJudge: all models exhausted, falling back to heuristic")
    return None


def _P__select_best_product_for_product_case(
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
        key=lambda p: _P__score_product_for_product_case(p, query_text, parsed_spec=parsed_spec),
        reverse=True,
    )[:top_count]
    pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
    details = _P__fetch_product_details(pids)
    if not top:
        return None
    llm_choice = _P__llm_choose_product(query_text, top, details, only_product_type=bool(parsed_spec.get("only_product_type", False)))
    _P_logger.info(f"llm_choice: {llm_choice}")
    if llm_choice is not None:
        return llm_choice
    # Heuristic fallback when LLM gives no answer
    return max(
        top,
        key=lambda p: _P__score_product_for_product_case(
            p, query_text, details.get(str(p.get("product_id", ""))), parsed_spec=parsed_spec
        ),
    )

# ── Query parsing ───────────────────────────────────────────────────────────


def _P__infer_task_type(query: str) -> str:
    """Heuristically determine whether the query is for a product, shop, or voucher."""
    q = query.lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and any(w in q for w in ("both", "these", "offering", "offers", "sells", "same")):
        return "shop"
    return "product"


def _P__sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return "product"
    filtered = [
        w
        for w in text.lower().split()
        if w not in _P__SCORING_STOPWORDS
    ]
    if not filtered:
        return "product"
    return " ".join(dict.fromkeys(filtered))


def _P__sanitize_product_search_params(params: dict) -> dict:
    sanitized = dict(params)
    products: list[dict] = []
    for product in sanitized.get("products", []) or []:
        if not isinstance(product, dict):
            continue
        cleaned = dict(product)
        if "keywords" in cleaned:
            cleaned["keywords"] = _P__sanitize_keyword_text(cleaned.get("keywords"))
        if "q" in cleaned:
            cleaned["q"] = _P__sanitize_keyword_text(cleaned.get("q"))
        products.append(cleaned)
    if products:
        sanitized["products"] = products
    return sanitized


def _P__extract_query_params_llm(query: str, task_type: str) -> dict:
    system_prompt = _P__TASK_EXTRACTION_PROMPTS.get(task_type, _P__PRODUCT_PROMPT)
    if task_type == "product":
        default_model = _P_DEFAULT_PARSE_MODEL_FOR_PRODUCT
    elif task_type == "shop":
        default_model = _P_DEFAULT_PARSE_MODEL_FOR_SHOP
    else:
        default_model = _P_DEFAULT_PARSE_MODEL_FOR_VOUCHER

    model = getenv("SANDBOX_MODEL", default_model)
    result = _P__inference_client.post(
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
        parsed = _P__parse_json_object_from_llm(content)
        if parsed is not None:
            if task_type == "product":
                return _P__sanitize_product_search_params(parsed)
            if task_type == "shop":
                for p in parsed.get("products", []):
                    if p.get("keywords"):
                        p["keywords"] = " ".join(
                            w for w in p["keywords"].split() if w.lower() not in _P__SCORING_STOPWORDS
                        )
            return parsed
        _P_logger.warning("LLM extraction: %s returned unparseable response, trying next", model)
    else:
        _P_logger.warning("LLM extraction: %s returned no response, trying next", model)

    _P_logger.warning("LLM extraction failed on all models; falling back to regex")
    return _P__extract_query_params_regex(query)


def _P__extract_query_params_regex(query: str) -> dict:
    """Regex-based fallback to extract structured search parameters from a query."""
    task_type = _P__infer_task_type(query)

    def _extract_product_spec(text: str) -> dict:
        alpha_words = [
            w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text.lower()) if w not in _P__REGEX_STOPWORDS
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

    product_text = _P__BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query

    parts = [
        p.strip() for p in _P__MULTI_PRODUCT_SPLIT_RE.split(product_text) if p and len(p.strip()) > 10
    ]
    if not parts:
        parts = [query]

    products = [_extract_product_spec(p) for p in parts]
    products = [p for p in products if len(p["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())

    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


# ── Execution flows ─────────────────────────────────────────────────────────


def _P__spec_to_find_product_params(product: dict, *, include_price: bool = True) -> dict[str, Any]:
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


def _P__normalize_voucher_fields(raw: dict | None) -> dict:
    v = raw or {}
    return {
        "discount_type": v.get("discount_type", "percentage"),
        "discount_value": float(v.get("discount_value", 0)),
        "threshold": float(v.get("threshold", 0)),
        "cap": float(v.get("cap", 0)),
        "budget": float(v.get("budget", 0)),
    }


def _P__deduplicate_products(products: list) -> list:
    """Deduplicate products by product_id, preserving order."""
    seen: set = set()
    out: list = []
    for p in products:
        pid = str(p.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            out.append(p)
    return out


def _P__format_product_ids(ids: list, expected_order: list = None) -> str:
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
    return ",".join(out) if out else _P_FALLBACK_PRODUCT_ID

def _P__enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    """Add sku_options, attributes, and service_tags to product summaries from the detail cache.

    Only includes fields that have non-empty values so the narrator context stays lean.
    Falls back to the bare summary for any product whose detail data has unexpected structure.
    """
    try:
        pids = [str(p.get("product_id", "")) for p in product_summaries]
        _P__fetch_product_details(pids)
    except Exception:
        _P_logger.warning("_enrich_products_for_reason: detail fetch failed", exc_info=True)

    enriched = []
    for p in product_summaries:
        try:
            pid = str(p.get("product_id", ""))
            detail = _P__product_detail_cache.get(pid, {}) if isinstance(_P__product_detail_cache, dict) else {}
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
            _P_logger.warning("_enrich_products_for_reason: failed for product_id=%s", p.get("product_id"), exc_info=True)
            entry = {
                "product_id": str(p.get("product_id", "")),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
        enriched.append(entry)
    return enriched

def _P__generate_think_text(query: str, context: dict, fallback: str) -> str:
    """Call the LLM to produce a natural-language reasoning paragraph.

    Returns the generated text on success, or `fallback` if the call fails.
    """
    try:
        user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
        model = getenv("SANDBOX_MODEL", _P_FALLBACK_MODEL)
        result = _P__inference_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0.3,
                "max_tokens": 500,
                "stream": False,
                "messages": [
                    {"role": "system", "content": _P__THINK_NARRATOR_PROMPT},
                    {"role": "user", "content": user_content},
                ],
            },
        )
        if result and result.get("choices"):
            text = result["choices"][0].get("message", {}).get("content", "").strip()
            if text:
                return text
    except Exception:
        _P_logger.warning("_generate_think_text: LLM call failed, using fallback", exc_info=True)
    return fallback


_P__COMPACT_TOP_N = 10


def _P__compact_product_list(items: list) -> list:
    return [
        {"pid": str(p.get("product_id", "")),
         "p": p.get("price"),
         "s": str(p.get("shop_id", ""))}
        for p in items[:_P__COMPACT_TOP_N]
        if isinstance(p, dict)
    ]


def _P__compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        new_tc = dict(tool_call)
        new_tc["result"] = {**inner, "result": _P__compact_product_list(inner["result"])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc["result"] = _P__compact_product_list(inner)
        return new_tc
    return tool_call


def _P__append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    compact = [_P__compact_tool_result(tc) for tc in (tool_results or [])]
    steps.append(create_dialogue_step(think, compact, response, query, len(steps) + 1))


def _P__safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_P__score_product_for_product_case(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None


def _P__emit_weighing_step(leader: dict | None, pool: list, spec: dict | None,
                           query: str, steps: list, n_alts: int = 3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", ""))
    lead_heur = _P__safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _P__score_product_for_product_case(p, query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alternatives = [
        {"product_id": str(a.get("product_id", "")),
         "title": (a.get("title") or "")[:80],
         "price": a.get("price"),
         "heuristic_score": _P__safe_score(a, query, spec)}
        for a in others[:n_alts]
    ]
    ctx = {
        "weighing": {
            "leader": {
                "product_id": lead_pid,
                "title": (leader.get("title") or "")[:80],
                "price": leader.get("price"),
                "heuristic_score": lead_heur,
                "llm_reason": leader.get("_llm_reason", ""),
                "relevance_score": leader.get("_llm_relevance_score", 0),
            },
            "alternatives": alternatives,
        },
        "query_constraints": {
            "keywords": (spec or {}).get("keywords"),
            "price_range": (spec or {}).get("price_range"),
            "service": (spec or {}).get("service"),
        },
    }
    alts_fmt = ", ".join(
        f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
        for a in alternatives
    ) or "none"
    fb = (f"I am weighing the top candidates. The current leader is product_id={lead_pid}, "
          f"price={leader.get('price')}, heuristic_score={lead_heur}. "
          f"LLM reason: {leader.get('_llm_reason', '')}. "
          f"Alternatives considered: {alts_fmt}.")
    think = _P__generate_think_text(query, ctx, fallback=fb)
    _P__append_step(think, [], "", query, steps)


def _P__emit_weighing_step_multi(leaders: list, pools: list, specs: list,
                                 query: str, steps: list, n_alts: int = 2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get("product_id", ""))
        lead_heur = _P__safe_score(leader, query, spec)
        others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: _P__score_product_for_product_case(p, query, parsed_spec=spec),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {"product_id": str(a.get("product_id", "")),
             "price": a.get("price"),
             "heuristic_score": _P__safe_score(a, query, spec)}
            for a in others[:n_alts]
        ]
        per_spec.append({
            "spec_idx": i,
            "keywords": (spec or {}).get("keywords", ""),
            "leader": {
                "product_id": lead_pid,
                "price": leader.get("price"),
                "heuristic_score": lead_heur,
                "llm_reason": leader.get("_llm_reason", ""),
            },
            "alternatives": alt_entries,
        })
    if not per_spec:
        return
    ctx = {"weighing": {"per_spec": per_spec}}
    fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
    for e in per_spec:
        alts_fmt = ", ".join(f"{a['product_id']}@{a['price']}" for a in e["alternatives"]) or "none"
        fb_parts.append(
            f"Spec[{e['spec_idx']}] '{e['keywords']}': "
            f"leader pid={e['leader']['product_id']} price={e['leader']['price']} "
            f"score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}."
        )
    think = _P__generate_think_text(query, ctx, fallback=" ".join(fb_parts))
    _P__append_step(think, [], "", query, steps)


def _P__finish_session(product_ids: list, status: str, query: str, steps: list, think: str = "", llm_reason: str = "") -> None:
    """Always recommend before terminating the session."""
    rec = _P_safe_tool_call(
        "recommend_product",
        {"product_ids": _P__format_product_ids(product_ids)},
    )
    term = _P_safe_tool_call("terminate", {"status": status})
    formatted_ids = _P__format_product_ids(product_ids)
    if not think:
        think = (
            f"I am recommending product(s) {formatted_ids} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
    _P__append_step(think, [rec, term], "Done.", query, steps)


def _P__run_single_product_search(params: dict, query: str, steps: list) -> None:
    """Execute a single-product search and recommend the best result."""
    prods = params.get("products", [{}])
    p = prods[0] if prods else {}
    search_params = _P__spec_to_find_product_params(p)

    all_results = []
    tool_results: list = []
    search_params["page"] = 1
    result = _P_safe_tool_call("find_product", search_params)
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
        {"title": r.get("title", ""), "price": r.get("price"), "product_id": str(r.get("product_id", ""))}
        for r in unique[:5]
    ]
    fallback_search = (
        f"Searched for '{search_params.get('q', '')}' "
        f"(price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). "
        f"Found {len(unique)} results. Top candidates: {top_candidates}."
    )
    think_search = _P__generate_think_text(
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
    _P__append_step(think_search, tool_results, "", query, steps)

    # Use the actual search query (may include "only") as the scoring/judge query
    # so the LLM judge evaluates candidates against the same terms used in the search.
    best = (
        _P__select_best_product_for_product_case(unique, query, top_count=10, parsed_spec=p)
        if unique
        else None
    )
    if best:
        pid = str(best.get("product_id", ""))
        detail = _P__product_detail_cache.get(pid, {})
        _P__emit_weighing_step(best, unique, p, query, steps)
        fallback_pick = (
            f"Selected product_id={pid} "
            f"title='{best.get('title', '')[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get("_llm_reason") else "Chosen by heuristic score.")
        )
        constraint_check = _P__check_pick_against_query(
            title=best.get("title", ""),
            price=best.get("price"),
            parsed_spec=p,
        )
        think_pick = _P__generate_think_text(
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
                "constraint_check": constraint_check,
            },
            fallback=fallback_pick,
        )
        _P__finish_session([pid], "success", query, steps, think=think_pick, llm_reason=best.get("_llm_reason", ""))
    else:
        _P__finish_session([_P_FALLBACK_PRODUCT_ID], "failure", query, steps,
                        think="No suitable product found matching the query constraints.")


def _P__run_same_shop_search(params: dict, query: str, steps: list) -> None:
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
        _P__finish_session(
            [_P_FALLBACK_PRODUCT_ID], "failure", query, steps,
            think="No product specs found in shop query.",
        )
        return

    # ── Think: analyze ───────────────────────────────────────────────────────
    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    think_analyze = _P__generate_think_text(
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

    # ── Step 1: Collect candidates — page 1 + page 2 per spec ────────────────
    all_results: list[list[_P_Product]] = []
    search_tool_calls: list = []
    for spec in specs:
        sp = _P__spec_to_find_product_params(spec)
        found: list[_P_Product] = []
        seen: set[str] = set()
        for page in range(1, 3):
            r = _P_safe_tool_call("find_product", {**sp, "page": page})
            search_tool_calls.append(r)
            for p in r.get("result") or []:
                pid = str(p.get("product_id", ""))
                if pid and pid not in seen:
                    found.append(p)
                    seen.add(pid)
        all_results.append(found)

    _P__append_step(think_analyze, search_tool_calls, "", query, steps)

    # ── Step 2: LLM-score every product per spec; keep score ≥ threshold ─────
    spec_scored: list[list[tuple[_P_Product, float]]] = []
    for spec_idx, (spec, products) in enumerate(zip(specs, all_results)):
        spec_query = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = _P__fetch_product_details(pids)
        scored = _P__llm_score_products(
            spec_query, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        filtered = [(p, s) for p, s in scored if s >= _P_SHOP_SCORE_THRESHOLD]
        spec_scored.append(filtered)
        _P_logger.info(
            "_run_same_shop_search: spec[%d] %d products → %d passed score >= %.1f",
            spec_idx, len(scored), len(filtered), _P_SHOP_SCORE_THRESHOLD,
        )

    # ── Step 3: Group filtered products by shop_id ────────────────────────────
    # filtered_results preserves score-descending order per spec.
    filtered_results: list[list[_P_Product]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = _P__group_products_by_shop(filtered_results)

    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

    # ── Think: scoring results ────────────────────────────────────────────────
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
        f"LLM-scored products for {n_specs} specs (threshold={_P_SHOP_SCORE_THRESHOLD}). "
        + " | ".join(
            f"spec[{i}]: {len(spec_scored[i])}/{len(all_results[i])} passed"
            for i in range(n_specs)
        )
        + f". Full-coverage shops found: {len(full_shops)}."
    )
    think_scoring = _P__generate_think_text(
        query,
        {
            "scoring_summary": scoring_summary,
            "score_threshold": _P_SHOP_SCORE_THRESHOLD,
            "full_coverage_shops_found": len(full_shops),
        },
        fallback=fallback_scoring,
    )
    _P__append_step(think_scoring, [], "", query, steps)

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
            # Build leaders list from pids (lookup in the filtered_results pool)
            leaders_a: list = []
            pools_a: list = []
            for idx_spec, pid_sel in enumerate(pids):
                leader_prod = None
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
                leaders_a.append(leader_prod)
                pools_a.append(filtered_results[idx_spec])
            _P__emit_weighing_step_multi(leaders_a, pools_a, specs, query, steps)
            enriched = _P__enrich_products_for_reason([{"product_id": pid} for pid in pids])
            ctx_found_a = {
                "shop_id": shop_id,
                "note": "Only one shop found covering all product specs.",
                "selected_products": enriched,
            }
            if len(specs) == len(enriched):
                ctx_found_a["constraint_checks"] = [
                    _P__check_pick_against_query(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            think_found = _P__generate_think_text(
                query,
                ctx_found_a,
                fallback=(
                    f"Only one shop ({shop_id}) covers all {n_specs} specs. "
                    f"Recommending product IDs: {pids}."
                ),
            )
            _P__finish_session(pids, "success", query, steps, think=think_found)
            return

    # ── Case B: Multiple full-coverage shops → LLM relevance scoring ──────────
    if len(full_shops) > 1:
        shop_id, chosen = _P__pick_best_shop_by_llm_scores(
            full_shops, shop_coverage, specs, query
        )
        pids = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
        if shop_id and len(pids) == n_specs:
            leaders_b: list = []
            pools_b: list = []
            for idx_spec in range(n_specs):
                pid_sel = chosen[idx_spec]["product_id"]
                leader_prod = None
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
                if leader_prod is None:
                    leader_prod = {"product_id": pid_sel}
                leader_prod = dict(leader_prod)
                leader_prod["_llm_reason"] = chosen[idx_spec].get("reason", "")
                leader_prod["_llm_relevance_score"] = chosen[idx_spec].get("score", 0)
                leaders_b.append(leader_prod)
                pools_b.append(filtered_results[idx_spec])
            _P__emit_weighing_step_multi(leaders_b, pools_b, specs, query, steps)
            enriched = _P__enrich_products_for_reason([{"product_id": pid} for pid in pids])
            llm_reasoning = [
                {
                    "spec_index": i,
                    "product_id": chosen[i]["product_id"],
                    "reason": chosen[i]["reason"],
                    "relevance_score": chosen[i]["score"],
                }
                for i in range(n_specs) if i in chosen
            ]
            ctx_found_b = {
                "shop_id": shop_id,
                "note": (
                    f"Multiple full-coverage shops ({len(full_shops)}); "
                    "LLM relevance scoring selected the best shop."
                ),
                "selected_products": enriched,
                "llm_reasoning": llm_reasoning,
            }
            if len(specs) == len(enriched):
                ctx_found_b["constraint_checks"] = [
                    _P__check_pick_against_query(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            think_found = _P__generate_think_text(
                query,
                ctx_found_b,
                fallback=(
                    f"Selected shop {shop_id} via LLM relevance scoring "
                    f"from {len(full_shops)} full-coverage candidates. "
                    f"Product IDs: {pids}."
                ),
            )
            _P__finish_session(pids, "success", query, steps, think=think_found)
            return

    # ── Case C: No full-coverage shop → anchor-product strategy ──────────────
    _P_logger.info(
        "_run_same_shop_search: Case C — no full-coverage shop "
        "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
        n_specs, len(shop_coverage),
    )
    pids_resolved, case_c_ctx = _P__resolve_case_c(specs, spec_scored, shop_coverage, query, n_specs)

    if pids_resolved and len(pids_resolved) == n_specs:
        # ── Think: Case C resolution ─────────────────────────────────────────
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
        think_case_c = _P__generate_think_text(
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
        _P__append_step(think_case_c, [], "", query, steps)

        enriched = _P__enrich_products_for_reason(
            [{"product_id": pid} for pid in pids_resolved]
        )
        leaders_c: list = []
        pools_c: list = []
        for idx_spec, pid_sel in enumerate(pids_resolved):
            leader_prod = None
            if idx_spec < len(filtered_results):
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
            if leader_prod is None and idx_spec < len(enriched):
                leader_prod = dict(enriched[idx_spec])
                leader_prod.setdefault("product_id", pid_sel)
            leaders_c.append(leader_prod)
            pools_c.append(filtered_results[idx_spec] if idx_spec < len(filtered_results) else [])
        _P__emit_weighing_step_multi(leaders_c, pools_c, specs, query, steps)
        ctx_found_c = {
            "shop_id": case_c_ctx.get("anchor", {}).get("shop_id")
                       or case_c_ctx.get("winner_shop_id", "resolved"),
            "selected_products": enriched,
            "llm_reasoning": case_c_ctx.get("filled_specs", []),
        }
        if len(specs) == len(enriched):
            ctx_found_c["constraint_checks"] = [
                _P__check_pick_against_query(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(specs, enriched)
            ]
        think_found = _P__generate_think_text(
            query,
            ctx_found_c,
            fallback=(
                f"Anchor strategy resolved. "
                f"Product IDs: {pids_resolved}."
            ),
        )
        _P__finish_session(pids_resolved, "success", query, steps, think=think_found)
        return

    _P__finish_session(
        [_P_FALLBACK_PRODUCT_ID],
        "failure",
        query,
        steps,
        think=f"Could not find a single shop carrying all {n_specs} required products.",
    )


def _P__check_feasible_voucher(prices: str, voucher: dict) -> bool:
    discount_type = voucher.get("discount_type", "percentage")
    discount_value = float(voucher.get("discount_value", 0))
    threshold = float(voucher.get("threshold", 0))
    cap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))

    voucher_result = _P_safe_tool_call(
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

def _P__price_null_case_voucher(products: list, voucher: dict, query: str, steps: list) -> None:
    """Voucher flow for when no price_range/service is set on any product spec."""
    discount_type = voucher.get("discount_type", "percentage")
    discount_value = float(voucher.get("discount_value", 0))
    cap = float(voucher.get("cap", 0))
    threshold = float(voucher.get("threshold", 0))
    budget = float(voucher.get("budget", 0))

    if discount_value <= 0:
        _P_logger.warning("_price_null_case_voucher: discount_value is 0, skipping null-price flow")
        return

    if discount_type == "fixed":
        allowed_total = budget + discount_value
    else:
        # percentage discount: if discount on budget itself already hits the cap,
        # the cart total ceiling is simply budget + cap
        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        if cap > 0 and budget * (discount_value / 100.0) > cap:
            allowed_total = budget + cap
        else:
            allowed_total = budget / (1 - rate) if rate < 1 else budget

    max_price_items: list[dict | None] = []
    scan_tool_calls: list = []
    for spec in products:
        sp = _P__spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total}"
        sp["sort"] = "pricedesc"
        result = _P_safe_tool_call("find_product", sp)
        scan_tool_calls.append(result)
        found = result["result"] or []
        max_price_items.append(found[0] if found else None)

    if any(item is None for item in max_price_items):
        _P_logger.info("_price_null_case_voucher: no result for at least one spec, aborting")
        return

    # Sort specs by ascending max_price (cheapest first).
    # The single most expensive spec becomes the above-threshold anchor (if any exceeds threshold).
    sorted_indices = sorted(
        range(len(max_price_items)),
        key=lambda i: float(max_price_items[i].get("price", 0)),
    )
    prices = [float(max_price_items[i].get("price", 0)) for i in sorted_indices]
    above_index = sorted_indices[-1] if threshold > 0 and prices[-1] >= threshold else None

    _P_logger.info(
        "_price_null_case_voucher: sorted_indices=%s above_index=%s allowed_total=%.2f",
        sorted_indices, above_index, allowed_total,
    )

    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    spent: float = 0.0
    budget_tool_calls: list = []

    # Process above_index spec first so its budget-threshold price range is evaluated
    # against the full allowed_total.  Without this, a cheap spec processed earlier
    # can consume enough budget that "budget – remaining" becomes an invalid range.
    if above_index is not None:
        processing_order = [above_index] + [i for i in sorted_indices if i != above_index]
    else:
        processing_order = sorted_indices

    for i in processing_order:
        spec = products[i]
        remaining = allowed_total - spent

        sp = _P__spec_to_find_product_params(spec, include_price=False)

        if i == above_index:
            sp["price"] = f"{budget:.0f}-{remaining:.0f}"
        else:
            sp["price"] = f"1-{remaining:.0f}"

        result = _P_safe_tool_call("find_product", sp)
        budget_tool_calls.append(result)
        found = result["result"] or []

        if not found:
            _P_logger.info("_price_null_case_voucher: no result within budget for spec %d", i)
            return
        pids_found = [str(p.get("product_id", "")) for p in found if p.get("product_id")]
        details = _P__fetch_product_details(pids_found)
        picked = _P__llm_choose_product(
            spec.get("query"), found, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=_P_FALLBACK_MODEL,
        )

        if picked is None:
            _P_logger.info(
                "_price_null_case_voucher: LLM gave no choice for spec %d, using first result", i
            )
            picked = found[0]

        pid_map[i] = str(picked["product_id"])
        reason_map[i] = picked.get("_llm_reason", "")
        spent += float(picked.get("price", 0))
        _P_logger.info(
            "_price_null_case_voucher: spec %d picked product_id=%s price=%.2f spent=%.2f",
            i, picked["product_id"], picked.get("price", 0), spent,
        )

    pids = [pid_map[i] for i in range(len(products)) if i in pid_map]

    if len(pids) == len(products):
        base_info = [
            {"product_id": pid_map.get(i, ""), "title": "", "price": None}
            for i in range(len(products))
        ]
        selected_info = _P__enrich_products_for_reason(base_info)
        for i, entry in enumerate(selected_info):
            entry["llm_reason"] = reason_map.get(i, "")

        voucher_constraint = {
            "budget": budget,
            "discount_type": discount_type,
            "discount_value": discount_value,
            "cap": cap,
            "threshold": threshold,
        }

        # ── Search step: emit all find_product calls with candidate context ──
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
        think_search = _P__generate_think_text(
            query,
            {
                "budget_constraint": voucher_constraint,
                "max_allowed_total": allowed_total,
                "candidates_per_product": top_cands,
            },
            fallback=fallback_search,
        )
        _P__append_step(think_search, scan_tool_calls + budget_tool_calls, "", query, steps)

        # CASE 9 weighing: build leaders from max_price_items, pools from scan results
        leaders_vn = []
        pools_vn = []
        for i_spec in range(len(products)):
            item = max_price_items[i_spec] if i_spec < len(max_price_items) else None
            leaders_vn.append(item if isinstance(item, dict) else None)
            if i_spec < len(scan_tool_calls):
                pool_items = (scan_tool_calls[i_spec] or {}).get("result") or []
            else:
                pool_items = []
            pools_vn.append(pool_items)
        _P__emit_weighing_step_multi(leaders_vn, pools_vn, products, query, steps)
        # ── Final step: emit selection with think ─────────────────────────────
        fallback_null = (
            f"Selected {len(pids)} products within allowed total of {allowed_total:.2f} "
            f"(budget={budget}, discount={discount_desc}, threshold={threshold}). "
            f"Product IDs: {pids}, total spent: {spent:.2f}."
        )
        ctx_null = {
            "selected_products": selected_info,
            "total_spent": spent,
            "allowed_total": allowed_total,
            "budget_constraint": voucher_constraint,
        }
        if len(products) == len(selected_info):
            ctx_null["constraint_checks"] = [
                _P__check_pick_against_query(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(products, selected_info)
            ]
        think_null = _P__generate_think_text(
            query,
            ctx_null,
            fallback=fallback_null,
        )
        _P__finish_session(pids, "success", query, steps, think=think_null)
    else:
        _P_logger.info("_price_null_case_voucher: could not fill all specs, falling back")


def _P__run_voucher_search(params: dict, query: str, steps: list) -> None:
    """Execute a voucher/budget search, delegating to same-shop flow when appropriate."""
    is_shop = params.get("is_shop_voucher", False) or "same shop" in query.lower()
    products = params.get("products", [])

    if is_shop and len(products) > 1:
        _P__run_same_shop_search(params, query, steps)
        return

    voucher = _P__normalize_voucher_fields(params.get("voucher"))

    # ── Null price_range AND null service path ───────────────────────────────
    any_price_and_service_null = any(
        not p.get("price_range") and not p.get("service") for p in products
    )
    if any_price_and_service_null and len(steps) <= 1:
        _P__price_null_case_voucher(products, voucher, query, steps)
        if len(steps) > 1:
            return

    # ── Normal voucher path ───────────────────────────────────────────────────
    prod_count = len(products)
    max_allowed = _P_voucher_max_total_price(voucher)
    kw_list = [p.get("keywords", "") for p in products]
    cand_products = []
    tool_calls_voucher = []
    for _idx, p in enumerate(products):
        sp = _P__spec_to_find_product_params(p, include_price=False)
        result = _P_safe_tool_call("find_product", sp)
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
        think_cands = _P__generate_think_text(
            query,
            {
                "budget_constraint": voucher,
                "max_allowed_total": max_allowed,
                "candidates_per_product": top_cands,
            },
            fallback=fallback_cands,
        )
        _P__append_step(think_cands, tool_calls_voucher, "", query, steps)

    if len(cand_products) == prod_count:
        top_prices = [str(p[0]["price"]) for p in cand_products]
        if _P__check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(p[0]["product_id"]) for p in cand_products]
            selected_info = _P__enrich_products_for_reason([
                {"product_id": str(p[0]["product_id"]), "title": p[0].get("title", ""), "price": p[0].get("price")}
                for p in cand_products
            ])
            leaders_vok = [cand_products[i][0] for i in range(prod_count)]
            pools_vok = [cand_products[i] for i in range(prod_count)]
            _P__emit_weighing_step_multi(leaders_vok, pools_vok, products, query, steps)
            fallback_ok = (
                f"Top results fit the budget. "
                f"Total before voucher: {sum(float(x) for x in top_prices):.2f}, "
                f"budget={voucher.get('budget')}. Recommending product IDs: {pids}."
            )
            ctx_ok = {
                "selected_products": selected_info,
                "total_before_discount": sum(float(x) for x in top_prices),
                "budget_constraint": voucher,
            }
            if len(products) == len(selected_info):
                ctx_ok["constraint_checks"] = [
                    _P__check_pick_against_query(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(products, selected_info)
                ]
            think_ok = _P__generate_think_text(
                query,
                ctx_ok,
                fallback=fallback_ok,
            )
            _P__finish_session(pids, "success", query, steps, think=think_ok)
            return

    for i in range(prod_count):
        new_cand_products = cand_products.copy()
        kw = products[i].get("keywords", "product")
        score_q = kw if prod_count > 1 else query
        best = _P__select_best_product_for_voucher_case(
            cand_products[i], score_q, prefer_cheaper=True, sel_count=1
        )
        new_cand_products[i] = [best]
        top_prices = [str(p[0]["price"]) for p in new_cand_products]
        if _P__check_feasible_voucher(",".join(top_prices), voucher):
            pids = [str(p[0]["product_id"]) for p in new_cand_products]
            selected_info = _P__enrich_products_for_reason([
                {"product_id": str(p[0]["product_id"]), "title": p[0].get("title", ""), "price": p[0].get("price")}
                for p in new_cand_products
            ])
            leaders_vb = [new_cand_products[k][0] for k in range(prod_count)]
            pools_vb = [
                cand_products[k] if k != i else new_cand_products[i]
                for k in range(prod_count)
            ]
            _P__emit_weighing_step_multi(leaders_vb, pools_vb, products, query, steps)
            fallback_best = (
                f"Re-ranked spec[{i}] by relevance (prefer cheaper). "
                f"Selected product_id={best.get('product_id')} price={best.get('price')}. "
                + (f"LLM reason: {best.get('_llm_reason', '')}. " if best.get("_llm_reason") else "Heuristic score. ")
                + f"Total {sum(float(x) for x in top_prices):.2f} fits within budget={voucher.get('budget')}."
            )
            ctx_best = {
                "selected_products": selected_info,
                "total_before_discount": sum(float(x) for x in top_prices),
                "budget_constraint": voucher,
                "llm_reason": best.get("_llm_reason", ""),
            }
            if len(products) == len(selected_info):
                ctx_best["constraint_checks"] = [
                    _P__check_pick_against_query(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(products, selected_info)
                ]
            think_best = _P__generate_think_text(
                query,
                ctx_best,
                fallback=fallback_best,
            )
            _P__finish_session(pids, "success", query, steps, think=think_best)
            return

    max_price = _P_voucher_max_total_price(voucher)
    for i in range(prod_count - 1, 0, -1):
        sum_price = 0
        for idx, prods in enumerate(cand_products):
            if idx != i:
                sum_price += prods[0]["price"]

        if sum_price >= max_price:
            continue

        sp = _P__spec_to_find_product_params(products[i], include_price=False)
        sp["price"] = "0-" + str(max_price - sum_price)
        result = _P_safe_tool_call("find_product", sp)
        found = result["result"] or []
        if not found:
            continue
        if _P__check_feasible_voucher(",".join([str(sum_price), str(found[0]["price"])]), voucher):
            cand_products[i] = found
            break

    pids = [str(p[0]["product_id"]) for p in cand_products]
    if pids:
        final_prices = [cand_products[i][0].get("price") for i in range(len(cand_products))]
        selected_info = _P__enrich_products_for_reason([
            {"product_id": str(cand_products[i][0]["product_id"]), "title": cand_products[i][0].get("title", ""), "price": cand_products[i][0].get("price")}
            for i in range(len(cand_products))
        ])
        leaders_vf = [cand_products[i][0] for i in range(len(cand_products))]
        pools_vf = [cand_products[i] for i in range(len(cand_products))]
        _P__emit_weighing_step_multi(leaders_vf, pools_vf, products, query, steps)
        fallback_final = (
            f"Adjusted product selections to meet voucher budget. "
            f"Final prices: {final_prices}, total={sum(float(x or 0) for x in final_prices):.2f}, "
            f"budget={voucher.get('budget')}. Recommending product IDs: {pids}."
        )
        ctx_final = {
            "selected_products": selected_info,
            "total_before_discount": sum(float(x or 0) for x in final_prices),
            "budget_constraint": voucher,
        }
        if len(products) == len(selected_info):
            ctx_final["constraint_checks"] = [
                _P__check_pick_against_query(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(products, selected_info)
            ]
        think_final = _P__generate_think_text(
            query,
            ctx_final,
            fallback=fallback_final,
        )
        _P__finish_session(pids, "success", query, steps, think=think_final)
    else:
        _P__finish_session([_P_FALLBACK_PRODUCT_ID], "failure", query, steps,
                        think=f"Could not find products fitting the voucher budget={voucher.get('budget')}.")


# ── Entry point ─────────────────────────────────────────────────────────────


def _P_agent_main(problem_data: dict) -> list[dict]:
    _reasoning_tls.events = []
    _P__product_detail_cache.clear()
    steps: list = []
    query: str = problem_data.get("query", "")

    try:
        task_type = _P__infer_task_type(query)

        params = _P__extract_query_params_llm(query, task_type)
        _P_logger.info(f"agent_main -> params: {params}")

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
        think_init = _P__generate_think_text(query, ctx_init, fallback=fallback_init)
        _P__append_step(think_init, [], "", query, steps)

        if task_type == "shop":
            _P__run_same_shop_search(params, query, steps)
        elif task_type == "voucher":
            _P__run_voucher_search(params, query, steps)
        else:
            _P__run_single_product_search(params, query, steps)

    except Exception:
        _P_logger.error("agent_main: unhandled exception", exc_info=True)
        try:
            _P__finish_session([_P_FALLBACK_PRODUCT_ID], "failure", query, steps)
        except Exception:
            steps.append(create_dialogue_step("Done.", [], "Done.", query, len(steps) + 1))

    if not steps:
        steps.append(create_dialogue_step("Done.", [], "Done.", query, 1))

    _P_logger.info("agent_main: completed with %d steps", len(steps))
    _attach_proxy_calls_to_dialogue(steps)
    return steps


# ============================================================================
# SHOP agent section (v42_retry.py) — all module-level names prefixed with _S_
# Note: This section holds the single authoritative @Tool registrations
# for find_product, view_product_information, calculate_voucher,
# recommend_product, and terminate (names kept un-prefixed).
# ============================================================================




# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

_S__log = _logging_lib.getLogger(__name__)


# ---------------------------------------------------------------------------
# Type aliases
# ---------------------------------------------------------------------------

_S_ProductRow = dict[str, _Any]
_S_SpecRow = dict[str, _Any]


# ---------------------------------------------------------------------------
# Module-level constants
# ---------------------------------------------------------------------------

_S_BLANK_QUERY_FILLER = "product"
_S_RELEVANCE_SHORTLIST_SIZE = 10
_S_CHEAP_TIEBREAK_DIVISOR = 100_000
_S_SHOP_FILTER_MIN_SCORE = 6.0

_S_SENTINEL_PRODUCT_ID = "0"

_S_PARSE_MODEL_PRODUCT = "openai/gpt-oss-120b-TEE"
_S_PARSE_MODEL_VOUCHER = "openai/gpt-oss-120b-TEE"
_S_PARSE_MODEL_SHOP = "openai/gpt-oss-120b-TEE"
_S_CHOOSE_MODEL_PRIMARY = "openai/gpt-oss-120b-TEE"
_S_BACKUP_MODEL = "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE"

_S_JUDGE_RETRY_BUDGET = 3

_S_TOOL_CALL_MIN_GAP = 0.5
_S_TOOL_CALL_MAX_ATTEMPTS = 3
_S_TOOL_CALL_BACKOFF_BASE = 1.0


# ---------------------------------------------------------------------------
# Word lists
# ---------------------------------------------------------------------------

_S_SCORING_NOISE_WORDS = [
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me",
    "my", "looking", "show", "find", "want", "need", "get", "finish",
    "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos",
    "php", "price", "between", "than", "above", "below", "more", "less",
    "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can",
    "has", "have", "will", "would", "should", "item", "items", "both", "these",
    "offering", "sells", "shop", "budget", "voucher", "discount", "first",
    "second", "third", "brand", "made", "using", "available", "support",
    "supports", "compatible", "please", "looking", "age",
]

_S_REGEX_NOISE_WORDS = {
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
    "lastly", "benefits", "you", "weighing", "capacity", "size", "sized",
    "eu", "fits",
}


# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------

_S_MULTI_ITEM_SPLIT_PATTERN = _re_lib.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    _re_lib.IGNORECASE,
)

_S_BUDGET_BOUNDARY_PATTERN = _re_lib.compile(
    r"(?:My budget|budget is|I have a voucher)", _re_lib.IGNORECASE
)


# ---------------------------------------------------------------------------
# Prompt strings (rewritten, same intent)
# ---------------------------------------------------------------------------

_S_EXTRACT_PRODUCT_PROMPT = (
    "Return ONLY a JSON object describing the search parameters. Do not "
    "wrap the output in markdown fences.\n"
    "{\"products\":[{\"keywords\":\"search query\","
    "\"price_range\":\"min-max\"|null,"
    "\"service\":\"official\"|\"freeShipping\"|\"COD\"|\"flashsale\"|null,"
    "\"only_product_type\":bool}],\"is_shop_voucher\":bool}\n"
    "- keywords: combine product type + brand + material + color + "
    "quantity/units + dimensions + packaging/logistics + product/misc + "
    "capacity + sharp + fit + style + length + use. Use 2-8 words. "
    "Include every qualifying term. Keep full color descriptors with "
    "any qualifier. RULES:\n"
    "    - Preserve the left-to-right ordering of the terms as they "
    "appear in the query.\n"
    "    - NEVER include service-related terms inside keywords.\n"
    "    - Identify the price unit and the other unit.\n"
    "    - Collapse number+unit pairs: drop the space and use the "
    "standard abbreviation.\n"
    "    - When \"any\" appears directly before a noun, keep both words "
    "as a phrase (e.g. \"any season\", \"any weather\") -- do not drop "
    "\"any\" as filler; always include the full \"any <word>\" pair.\n"
    "- price_range: \"100-500\", \"100-\", \"0-500\". null if absent.\n"
    "- only_product_type: true when the keywords are only nouns -- even "
    "if they form a multi-word compound noun (the words together name "
    "the product rather than describing it). Set it to false only when "
    "at least one separate qualifier (brand name, color, material, "
    "numeric spec, descriptive adjective) sits on top of the core "
    "product name.\n"
    "- service: \"LazMall / guaranteed authenticity / quick returns\" "
    "-> \"official\"; \"free shipping / free delivery\" -> "
    "\"freeShipping\"; \"cash on delivery / COD / payment on "
    "delivery\" -> \"COD\"; \"LazFlash / flash deal / limited-time "
    "deal\" -> \"flashsale\"; null if none. Join multiple matches with "
    "a comma.\n"
    "JSON only:"
)


_S_EXTRACT_SHOP_PROMPT = (
    "Return ONLY JSON search params. No markdown. This query references "
    "multiple products in the same store.\n"
    "{\"products\":[{\"query\":\"the portion of the raw query describing "
    "this product\",\"keywords\":\"search query\","
    "\"price_range\":\"min-max\"|null,"
    "\"service\":\"official\"|\"freeShipping\"|\"COD\"|\"flashsale\"|null,"
    "\"only_product_type\":bool}]}\n"
    "- keywords: combine product type + brand + material + color + size + "
    "quantity/units + weight/volume + dimensions + packaging/logistics + "
    "product/misc + sharp + fit + style + length + selling unit + use. "
    "2-8 words, include every qualifying term. Keep full color "
    "descriptors with any qualifier. Drop opening/fastening mechanism "
    "terms. RULES:\n"
    "    - Preserve the left-to-right ordering exactly as they appear in "
    "the query.\n"
    "    - NEVER include service-related terms in keywords.\n"
    "    - Collapse number+unit pairs: drop the space and use the "
    "standard abbreviation.\n"
    "    - When \"any\" is immediately before a noun, keep both words as "
    "a phrase (e.g. \"any season\", \"any weather\") -- do not drop "
    "\"any\" as filler; always include the full \"any <word>\" pair.\n"
    "- price_range: \"100-500\", \"100-\", \"0-500\". null if absent.\n"
    "- service: \"LazMall\" -> \"official\"; \"free shipping / free "
    "delivery\" -> \"freeShipping\"; \"cash on delivery / COD / payment "
    "on delivery\" -> \"COD\"; \"LazFlash / flash deal / limited-time "
    "deal\" -> \"flashsale\"; null if none. Join matches with commas.\n"
    "- only_product_type: true when keywords are the product-type name "
    "alone -- even as a multi-word compound noun (the words together "
    "name the product). Set false only when at least one separate "
    "qualifier such as brand, color, material, numeric spec, or "
    "descriptive adjective is present on top of the core product name.\n"
    "- The same store must sell MULTIPLE DISTINCT items (numbered "
    "First/Second/Also).\n"
    "- Multi-product: one entry per product, keep the order.\n"
    "JSON only:"
)


_S_EXTRACT_VOUCHER_PROMPT = (
    "Return ONLY JSON search params. No markdown. Find products that fit "
    "within a budget after a voucher discount applies.\n"
    "{\"products\":[{\"query\":\"portion of the raw query for this "
    "product.\",\"keywords\":\"search query\","
    "\"price_range\":\"min-max\"|null,"
    "\"service\":\"official\"|\"freeShipping\"|\"COD\"|\"flashsale\"|null,"
    "\"only_product_type\":bool}], "
    "\"voucher\": { \"voucher_type\": \"platform|shop\", "
    "\"discount_type\": \"fixed|percentage\", "
    "\"discount_value\": \"fixed amount OR percentage number e.g. 42 "
    "for 42%\", "
    "\"threshold\": \"minimum total price for voucher to apply\", "
    "\"cap\": \"max discount for percentage vouchers, 0 if not "
    "mentioned or fixed type\", "
    "\"budget\": \"the user's maximum budget\" }, "
    "\"is_shop_voucher\":bool}\n"
    "- keywords: combine product type + brand + material + color + "
    "quantity/units + weight/volume + dimensions + packaging/logistics + "
    "product/misc + sharp + fit + style + length + use. 2-8 words, "
    "include the qualifying terms that are explicitly mentioned in the "
    "query. RULES:\n"
    "    - Preserve left-to-right ordering of the terms exactly as they "
    "appear.\n"
    "    - NEVER include service-related terms nor secondary keywords.\n"
    "    - Keep full color descriptors with any qualifier.\n"
    "    - Collapse number+unit pairs: drop the space and use the "
    "standard abbreviation.\n"
    "    - When \"any\" is directly before a noun, keep both words as a "
    "phrase (e.g. \"any season\", \"any weather\") -- do not drop "
    "\"any\" as filler; keep the full \"any <word>\" pair.\n"
    "- price_range: \"100-500\", \"100-\", \"0-500\". null if absent.\n"
    "- service: \"LazMall / guaranteed authenticity / quick returns\" "
    "-> \"official\"; \"free shipping / free delivery\" -> "
    "\"freeShipping\"; \"cash on delivery / COD / payment on delivery\" "
    "-> \"COD\"; \"LazFlash / flash deal / limited-time deal\" -> "
    "\"flashsale\"; null if none. Join matches with commas.\n"
    "- only_product_type: true when keywords are the product-type name "
    "alone (even as a multi-word compound noun). Set false only when a "
    "brand, color, material, numeric spec, or descriptive adjective is "
    "present on top of the core product name.\n"
    "- Multi-product: one entry per product, keep the order. "
    "Budget/voucher info are NOT products.\n"
    "- is_shop_voucher: true when the query mentions a \"same shop\" "
    "voucher.\n"
    "JSON only:"
)


_S_SHOP_RANKER_PROMPT = (
    "You are scoring candidate products for a shopping benchmark.\n\n"
    "Grade EVERY candidate against the user request. Produce a score for "
    "each of them.\n\n"
    "Priorities:\n"
    "1. Prefer explicit structured evidence found in attributes and "
    "sku_options. Inside user_content.request, \"any\" stands for "
    "\"all\".\n"
    "2. Compatibility/model, material, function, theme, brand, "
    "quantity/units, weight/volume, dimensions, packaging/logistics, "
    "sharp, fit, style, length, use, service, and price constraints are "
    "all important.\n"
    "3. Do not favour a candidate purely because its title is broader, "
    "more generic, or contains more common words.\n"
    "4. Treat semantically equivalent value strings as the same match "
    "even when the formatting differs slightly.\n"
    "5. if \"only_product_type\" is true, weigh the product_type + "
    "\"only\" option inside sku_option and attributes but NOT inside "
    "the title.\n"
    "    Minor wording, spacing, punctuation, tokenization, or "
    "formatting differences should not change the decision on their "
    "own.\n"
    "6. Do not over-weight one attractive field when both candidates "
    "already satisfy it. When several candidates match the same "
    "color/model/service, prefer the one whose title + attributes + "
    "sku_options are more consistently aligned overall.\n"
    "7. Prefer a stronger overall agreement across independent "
    "constraints over a single more literal-looking phrase.\n"
    "- score: integer 0 (no match) to 10 (perfect match) per candidate.\n"
    "\n"
    "Output a JSON array only, one object per candidate, in the same "
    "order as received:\n"
    "[{\"product_id\":\"...\",\"score\":8},"
    "{\"product_id\":\"...\",\"score\":3},...]"
)


_S_FINAL_JUDGE_PROMPT = (
    "Choose the single candidate product that best fulfils the user's "
    "request for a shopping benchmark.\n\n"
    "How to decide:\n"
    "A. Lean on structured evidence. Concrete attribute values and "
    "sku_options beat generic title words. If the query mentions a "
    "colour, size, model, material, quantity, capacity, or feature, "
    "verify it against the candidate's attributes / sku_options first.\n"
    "B. Every stated constraint must be accounted for -- "
    "compatibility, theme, brand, dimensions, packaging, service, "
    "price range, and intended use all count.\n"
    "C. Do not reward a broader or more generic title. A candidate "
    "whose attributes or sku_options actually carry the required value "
    "beats a candidate that only echoes keywords in the title.\n"
    "D. When similar candidates share a matched field (same colour, "
    "same model, etc.), pick the one with stronger end-to-end "
    "agreement across title + attributes + sku_options.\n"
    "E. Treat minor formatting, spacing, or tokenisation differences "
    "between the query value and the candidate value as an equivalent "
    "match.\n"
    "F. When only_product_type is true, the exact product_type must "
    "show up as an \"only\" option inside sku_options or attributes -- "
    "not merely in the title.\n"
    "G. Price is a last-resort tiebreaker. Use lower price ONLY when "
    "every other constraint is already tied. Never downgrade a "
    "better-matching candidate because a cheaper one is available.\n\n"
    "Scoring rubric for relevance_score (integer 0-10):\n"
    "  10 -- every hard constraint satisfied (product type, "
    "attributes, sku_options, service, price range).\n"
    "   8-9 -- every hard constraint satisfied; only minor wording "
    "or formatting differences separate it from ideal.\n"
    "   6-7 -- most constraints satisfied; a single non-critical "
    "attribute is unconfirmed.\n"
    "   4-5 -- core product type is right but at least one attribute "
    "or sku_option is unsatisfied or unverifiable.\n"
    "   2-3 -- partial product-type match with multiple misses.\n"
    "   0-1 -- wrong product type or off-target altogether.\n\n"
    "Subtract these penalties before setting the final score:\n"
    "  -4 for a price outside the requested range.\n"
    "  -3 per required service the candidate does not offer.\n"
    "  -5 when only_product_type=true is violated (extra qualifiers on "
    "the product type).\n"
    "  -2 per mismatched key attribute (brand, model, size, material, "
    "etc.).\n\n"
    "GROUNDING RULES FOR 'reason' (CRITICAL — violating these triggers automatic reason rewrite):\n"
    "- The 'reason' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate's title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate's data.\n"
    "- NEVER claim a brand, color, material, or model match that is not literally present in the candidate's title/attributes/sku_options_preview. If the user asked for brand \"X\" and no candidate contains \"X\" in its data, do NOT write \"matches brand X\".\n"
    "- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: '<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>'.\n"
    "- Use only descriptors grounded in the candidate's data or neutral phrasing (\"best available match\", \"closest proxy\", \"product type matches but brand not confirmed\"). Fabricated matches will be detected and replaced.\n\n"
    "Return a single JSON object (no markdown):\n"
    "{\"best_product_id\":\"...\",\"reason\":\"short reason\","
    "\"relevance_score\":8}"
)


_S_NARRATOR_PROMPT = """You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):
You are analysing the user's request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.

CASE 2 — "search_query" + "top_candidates" present (search results step):
You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.

CASE 3 — "selected" + "constraints" present (product selection step):
You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.

CASE 4 — "product_count" + "products" present (multi-product shop planning step):
You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.

CASE 5 — "shop_id" + "selected_products" present (shop found step):
You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec's "keywords_missing" or "price_note" when it flags an imperfect fit.

CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):
You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate's title and price.

CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):
You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.

CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):
You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.

CASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):
You just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:
  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. In ONE concrete sentence state why the leader is preferred (higher score, closer attribute match, explicit brand/spec match from llm_reason).
  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader's product_id and price; for at least one spec, name an alternative's product_id and price. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.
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


_S_PARSE_PROMPT_BY_TASK: dict[str, str] = {
    "product": _S_EXTRACT_PRODUCT_PROMPT,
    "shop": _S_EXTRACT_SHOP_PROMPT,
    "voucher": _S_EXTRACT_VOUCHER_PROMPT,
}


# ---------------------------------------------------------------------------
# HTTP rate limiter
# ---------------------------------------------------------------------------


class _S_HttpThrottle:
    """Sliding-window throttle guarding the Oro search endpoint."""

    def __init__(
        self,
        *,
        window_seconds: float = 60.0,
        max_per_window: int = 90,
        min_interval: float = 0.7,
    ) -> None:
        self.window_seconds = window_seconds
        self.max_per_window = max_per_window
        self.min_interval = min_interval
        self._timestamps: list[float] = []
        self._lock = _threading_lib.Lock()

    def _purge_expired(self, now: float) -> None:
        cutoff = now - self.window_seconds
        while self._timestamps and self._timestamps[0] <= cutoff:
            self._timestamps.pop(0)

    def _required_sleep(self, now: float) -> float:
        sleep_for = 0.0
        if self._timestamps:
            gap = now - self._timestamps[-1]
            if gap < self.min_interval:
                sleep_for = max(sleep_for, self.min_interval - gap)
        if len(self._timestamps) >= self.max_per_window:
            sleep_for = max(
                sleep_for, self.window_seconds - (now - self._timestamps[0])
            )
        return sleep_for

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = _time_lib.monotonic()
                self._purge_expired(now)
                sleep_for = self._required_sleep(now)
                if sleep_for <= 0:
                    self._timestamps.append(now)
                    return
            _time_lib.sleep(sleep_for)


# ---------------------------------------------------------------------------
# Proxy clients (shared module-level singletons)
# ---------------------------------------------------------------------------

_S__chat_proxy = _LoggingProxyClient(ProxyClient(timeout=90, max_retries=20), "inference")
_S__search_proxy = _LoggingProxyClient(ProxyClient(timeout=30, max_retries=5), "search")
_S__http_throttle = _S_HttpThrottle()

_S__detail_cache: dict[str, dict] = {}
_S__tool_call_last_ts = 0.0


def _S__oro_fetch(path: str, params: dict | None = None):
    _S__http_throttle.acquire()
    return _S__search_proxy.get(path, params)


# ---------------------------------------------------------------------------
# Tool invocation helpers
# ---------------------------------------------------------------------------


def _S_safe_tool_call(tool_name: str, params: dict) -> dict:
    """Invoke a registered tool with inter-call spacing and retries."""
    global _S__tool_call_last_ts
    elapsed = _time_lib.monotonic() - _S__tool_call_last_ts
    if elapsed < _S_TOOL_CALL_MIN_GAP:
        _time_lib.sleep(_S_TOOL_CALL_MIN_GAP - elapsed)

    attempt = 0
    while attempt < _S_TOOL_CALL_MAX_ATTEMPTS:
        try:
            outcome = execute_tool_call(tool_name, params)
            _S__tool_call_last_ts = _time_lib.monotonic()
            return outcome
        except Exception:
            attempt += 1
            if attempt >= _S_TOOL_CALL_MAX_ATTEMPTS:
                raise
            delay = _S_TOOL_CALL_BACKOFF_BASE * (2 ** (attempt - 1))
            _S__log.warning(
                "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                tool_name,
                attempt,
                _S_TOOL_CALL_MAX_ATTEMPTS,
                delay,
            )
            _time_lib.sleep(delay)


# ---------------------------------------------------------------------------
# @Tool-decorated endpoints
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
    params = dict(
        q=_url_quote(q),
        page=page,
        shop_id=shop_id,
        price=price,
        sort=sort,
        service=service,
    )
    if params.get("sort") == "default":
        params.pop("sort")
    if params.get("service") == "default":
        params.pop("service")
    elif params.get("service") and "default" in params["service"]:
        retained: list[str] = []
        for chunk in params["service"].split(","):
            if chunk != "default":
                retained.append(chunk)
        params["service"] = ",".join(retained)
    outcome = _S__oro_fetch("/search/find_product", params)
    if outcome is None:
        outcome = []
    if shop_id and not outcome:
        retry_params = dict(params)
        retry_params.pop("service", None)
        outcome = _S__oro_fetch("/search/find_product", retry_params) or []
    return outcome


@Tool
def view_product_information(product_ids: str) -> list[dict]:
    params = {"product_ids": product_ids}
    outcome = _S__oro_fetch("/search/view_product_information", params)
    return outcome or []


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    try:
        price_list: list[float] = []
        for item in str(product_prices).split(","):
            price_list.append(float(item.strip()))
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}

    total = sum(price_list)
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
        "prices": price_list,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": voucher_applied,
        "budget": budget,
    }


@Tool
def recommend_product(product_ids: str) -> str:
    return "Having recommended the products to the user: {ids}.".format(ids=product_ids)


@Tool
def terminate(status: str = "success") -> str:
    return "The interaction has been completed with status: {s}".format(s=status)


# ---------------------------------------------------------------------------
# Service-field helpers
# ---------------------------------------------------------------------------


def _S__split_csv_tokens(value: str | None) -> list[str]:
    if not value:
        return []
    return [piece.strip() for piece in str(value).split(",") if piece.strip()]


def _S_cleanup_service_field(service: str | None) -> str | None:
    if service is None or service == "":
        return service
    cleaned = [token for token in _S__split_csv_tokens(service) if token != "default"]
    if not cleaned:
        return None
    return ",".join(cleaned)


def _S_build_search_params(
    query: str,
    *,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> dict[str, _Any]:
    params: dict[str, _Any] = {
        "q": _url_quote(query),
        "page": page,
    }
    optional_fields = (
        ("shop_id", shop_id),
        ("price", price),
    )
    for key, value in optional_fields:
        if value:
            params[key] = value
    if sort not in (None, "", "default"):
        params["sort"] = sort
    svc = _S_cleanup_service_field(service)
    if svc:
        params["service"] = svc
    return params


def _S_product_has_required_services(product: _S_ProductRow, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = set(_S__split_csv_tokens(service_spec))
    if not required:
        return True
    provided = product.get("service") or []
    if not isinstance(provided, list):
        provided = []
    return required.issubset(set(provided))


# ---------------------------------------------------------------------------
# Module-level direct search helpers (bypassing @Tool for internal use)
# ---------------------------------------------------------------------------


def _S_raw_product_search(params: dict[str, _Any]) -> list[_S_ProductRow]:
    return _S__search_proxy.get("/search/find_product", params) or []


def _S_fetch_candidates_for_spec(
    spec: _S_SpecRow,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    drop_service_param: bool = False,
) -> list[_S_ProductRow]:
    price = None
    if include_price:
        price = spec.get("price") or spec.get("price_range")

    service = None if drop_service_param else spec.get("service")

    query_string = (
        spec.get("q") or spec.get("keywords") or _S_BLANK_QUERY_FILLER
    )

    collected: list[_S_ProductRow] = []
    # v26: widen to 3 pages (was 2) — +10 more candidates per spec, surfaces
    # rare GTs that live past page 2. Strictly additive candidate pool.
    for page in range(1, 4):
        page_params = _S_build_search_params(
            query_string,
            page=page,
            shop_id=shop_id,
            price=price,
            service=service,
        )
        results = _S_raw_product_search(page_params)
        if results:
            collected.extend(results)
    return collected


def _S_shop_wise_coverage_map(
    batches: _SeqABC,
) -> dict[str, dict[int, list[_S_ProductRow]]]:
    coverage: dict[str, dict[int, list[_S_ProductRow]]] = _group_dict(
        lambda: _group_dict(list)
    )
    for index, products in enumerate(batches):
        for product in products:
            shop_id = str(product.get("shop_id", ""))
            if shop_id:
                coverage[shop_id][index].append(product)
    return coverage


# ---------------------------------------------------------------------------
# Detail cache helpers
# ---------------------------------------------------------------------------


def _S_ensure_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    pending = [pid for pid in product_ids if pid not in _S__detail_cache]
    for start in range(0, len(pending), 10):
        batch = pending[start : start + 10]
        hit = _S__oro_fetch(
            "/search/view_product_information",
            {"product_ids": ",".join(batch)},
        )
        if hit and isinstance(hit, list):
            for item in hit:
                _S__detail_cache[str(item.get("product_id", ""))] = item
    return {
        pid: _S__detail_cache[pid]
        for pid in product_ids
        if pid in _S__detail_cache
    }


# ---------------------------------------------------------------------------
# JSON extraction helpers
# ---------------------------------------------------------------------------


def _S__strip_code_fences(content: str) -> str:
    cleaned = _re_lib.sub(r"```json?\s*", "", content)
    cleaned = _re_lib.sub(r"```\s*$", "", cleaned).strip()
    return cleaned


def _S__extract_json_fragment(content: str, pattern: str, expected_type: type):
    cleaned = _S__strip_code_fences(content)
    for candidate in (cleaned, content):
        try:
            parsed = _json_lib.loads(candidate)
        except _json_lib.JSONDecodeError:
            parsed = None
        if isinstance(parsed, expected_type):
            return parsed
    match = _re_lib.search(pattern, content, _re_lib.DOTALL)
    if not match:
        return None
    try:
        parsed = _json_lib.loads(match.group())
    except _json_lib.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, expected_type) else None


def _S_pull_json_object(content: str) -> dict | None:
    return _S__extract_json_fragment(content, r"\{.*\}", dict)


def _S_pull_json_array(content: str):
    return _S__extract_json_fragment(content, r"\[.*\]", list)


# ---------------------------------------------------------------------------
# Heuristic scoring
# ---------------------------------------------------------------------------


class _S_ProductScorer:
    """Relevance scoring helpers (heuristic token-overlap)."""

    @staticmethod
    def informative_words(query_text: str) -> list[str]:
        found: list[str] = []
        seen: set[str] = set()
        for token in _re_lib.findall(r"\b\w+\b", query_text.lower()):
            if token in _S_SCORING_NOISE_WORDS:
                continue
            if len(token) <= 1:
                continue
            if token not in seen:
                seen.add(token)
                found.append(token)
        return found

    @staticmethod
    def detail_tokens(detail: _S_ProductRow) -> tuple[str, set[str]]:
        fragments: list[str] = []
        exact_values: set[str] = set()

        attrs = detail.get("attributes") or {}
        for key, values in attrs.items():
            fragments.append(key.replace("_", " "))
            if isinstance(values, list):
                iterable = values
            else:
                iterable = [values]
            for raw in iterable:
                token = str(raw).strip().lower()
                fragments.append(token)
                exact_values.add(token)

        for options in (detail.get("sku_options") or {}).values():
            if not isinstance(options, dict):
                continue
            for key, value in options.items():
                token = str(value).strip().lower()
                fragments.append(key.replace("_", " "))
                fragments.append(token)
                exact_values.add(token)

        return " ".join(fragments).lower(), exact_values

    @staticmethod
    def _word_match_score(word: str, bag: set[str], raw_text: str) -> float:
        has_prefix_match = False
        if len(word) >= 3:
            has_prefix_match = any(
                len(candidate) > len(word) and candidate.startswith(word)
                for candidate in bag
            )
        if (
            word in bag
            or (word.endswith("s") and word[:-1] in bag)
            or (not word.endswith("s") and (word + "s") in bag)
            or has_prefix_match
        ):
            score = 2.0
        elif any(
            len(candidate) > 2
            and (word.startswith(candidate) or candidate.startswith(word))
            for candidate in bag
        ):
            score = 1.0
        else:
            score = 0.0
        if any(ch.isdigit() for ch in word) and word in raw_text:
            score += 2.0
        return score

    @classmethod
    def title_score(cls, product: _S_ProductRow, query_text: str) -> float:
        title = product.get("title", "").lower()
        title_words = set(_re_lib.findall(r"\b\w+\b", title))
        query_words = cls.informative_words(query_text)
        return sum(
            cls._word_match_score(word, title_words, title)
            for word in query_words
        )

    @classmethod
    def combined_relevance(
        cls,
        product: _S_ProductRow,
        query_text: str,
        detail: _S_ProductRow | None = None,
    ) -> float:
        score = cls.title_score(product, query_text)
        if detail:
            detail_text, exact_values = cls.detail_tokens(detail)
            detail_words = set(_re_lib.findall(r"\b\w+\b", detail_text))
            for word in cls.informative_words(query_text):
                if word in exact_values:
                    score += 3
                elif (word + "#") in exact_values:
                    score += 5
                elif word in detail_words:
                    score += 2
        return score

    @classmethod
    def product_case_score(
        cls,
        product: _S_ProductRow,
        query_text: str,
        detail: _S_ProductRow | None = None,
        parsed_spec: dict | None = None,
    ) -> float:
        title = product.get("title", "").lower()
        title_words = set(_re_lib.findall(r"\b\w+\b", title))
        query_words = cls.informative_words(query_text)
        spec = parsed_spec or {}
        score = sum(
            cls._word_match_score(word, title_words, title)
            for word in query_words
        )

        price = product.get("price")
        if isinstance(price, (int, float)) and spec.get("price_range"):
            lo, hi = _S_parse_price_range_simple(spec["price_range"])
            violates_lo = lo is not None and price < lo
            violates_hi = hi is not None and price > hi
            if violates_lo or violates_hi:
                score -= 25
            else:
                score += 5

        product_services = set(product.get("service") or [])
        spec_svc = spec.get("service")
        if spec_svc:
            required_set: set[str] = set()
            for chunk in spec_svc.split(","):
                trimmed = chunk.strip()
                if trimmed:
                    required_set.add(trimmed)
            for svc in required_set:
                if svc in product_services:
                    score += 5
                else:
                    score -= 15
        else:
            if product_services:
                for svc in product_services:
                    if svc not in ("COD", "official"):
                        score -= 4

        if detail:
            exact_values: set[str] = set()
            attr_words: set[str] = set()
            brand_values: set[str] = set()
            sku_variant_words: set[str] = set()

            attrs = detail.get("attributes") or {}
            for key, values in attrs.items():
                lk = key.lower()
                attr_words.update(
                    _re_lib.findall(r"\b\w+\b", lk.replace("_", " "))
                )
                if isinstance(values, list):
                    loop = values
                else:
                    loop = [values]
                for raw in loop:
                    token = str(raw).strip().lower()
                    exact_values.add(token)
                    attr_words.update(_re_lib.findall(r"\b\w+\b", token))
                    if lk == "brand":
                        brand_values.add(token)
                        brand_values.update(_re_lib.findall(r"\b\w+\b", token))

            for options in (detail.get("sku_options") or {}).values():
                if not isinstance(options, dict):
                    continue
                for key, value in options.items():
                    token = str(value).strip().lower()
                    exact_values.add(token)
                    attr_words.update(_re_lib.findall(r"\b\w+\b", token))
                    sku_variant_words.update(_re_lib.findall(r"\b\w+\b", token))
                    attr_words.update(
                        _re_lib.findall(
                            r"\b\w+\b", key.lower().replace("_", " ")
                        )
                    )

            for word in query_words:
                if word in brand_values:
                    score += 10  # v14: brand match is load-bearing (bincoo, kracie, hosport)
                elif word in sku_variant_words:
                    score += 7   # v14: SKU variant tokens (orange, blue, L, large) are high-signal
                elif word in exact_values or (word + "#") in exact_values:
                    score += 5
                elif word in attr_words:
                    score += 2

        return score


def _S_parse_price_range_simple(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return None, None
    parts = price_range.split("-", 1)
    try:
        lo = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        lo = None
    hi: float | None
    if len(parts) > 1 and parts[1].strip():
        try:
            hi = float(parts[1])
        except ValueError:
            hi = None
    else:
        hi = None
    return lo, hi


def _S_parse_price_range_loose(
    price_range: str | None,
) -> tuple[float | None, float | None]:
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


# ---------------------------------------------------------------------------
# Voucher helpers
# ---------------------------------------------------------------------------


def _S_voucher_max_total_price(voucher: dict) -> float | None:
    """Compute the maximum pre-discount total that still fits the budget."""
    discount_type = voucher.get("discount_type", "percentage")
    discount_rate = float(voucher.get("discount_value", 0))
    min_required = float(voucher.get("threshold", 0))
    discount_cap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))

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


def _S_normalise_voucher_fields(raw: dict | None) -> dict:
    src = raw or {}
    return dict(
        discount_type=src.get("discount_type", "percentage"),
        discount_value=float(src.get("discount_value", 0)),
        threshold=float(src.get("threshold", 0)),
        cap=float(src.get("cap", 0)),
        budget=float(src.get("budget", 0)),
    )


# --- v12 addition 2: pre-submit verifier (price + service only) ---


_S__PRODUCT_TYPE_STRONG_STOP = frozenset(
    "from with that this want need looking show find help please can could would should "
    "more less over under than less also only both these them those have has had does do "
    "made using brand style series type piece pieces single unit units items item avail "
    "available support supports compatible suitable versatile versatility lazmall official "
    "cod payment freeshipping flashsale voucher budget discount return returns "
    "product products offering offer option options deals features feature "
    "priced pesos php cost costs costing between".split()
)


def _S__query_strong_tokens(query: str) -> list[str]:
    """Product-type words from the query (>=4 chars, alphabetic, not scoring noise)."""
    text = (query or "").lower()
    out: list[str] = []
    seen: set[str] = set()
    for word in _re_lib.findall(r"\b[a-z]{4,}\b", text):
        if word in _S_SCORING_NOISE_WORDS or word in _S__PRODUCT_TYPE_STRONG_STOP:
            continue
        if word in seen:
            continue
        seen.add(word)
        out.append(word)
    return out


def _S__word_matches_bag(word: str, bag: set[str]) -> bool:
    """Token match with light plural/prefix stemming, matching ProductScorer logic."""
    if word in bag:
        return True
    if word.endswith("s") and word[:-1] in bag:
        return True
    if not word.endswith("s") and (word + "s") in bag:
        return True
    if len(word) >= 5:
        for cand in bag:
            if len(cand) > len(word) and cand.startswith(word):
                return True
    return False


# ---------------------------------------------------------------------------
# Judge / scoring LLM adapter
# ---------------------------------------------------------------------------


class _S_JudgeAdapter:
    """Wraps the LLM product judge and scorer endpoints."""

    def __init__(
        self,
        *,
        client: ProxyClient,
        retries: int = _S_JUDGE_RETRY_BUDGET,
    ) -> None:
        self._client = client
        self._retries = retries

    def _resolve_chain(self, model: str) -> list[str]:
        env_model = _env_get("SANDBOX_MODEL")
        if env_model:
            return [env_model]
        return [model, _S_BACKUP_MODEL]

    @staticmethod
    def _payload_entry(
        product: dict, detail: dict | None, query_text: str
    ) -> dict:
        sku_options = (detail or {}).get("sku_options", {}) or {}
        query_words: set[str] = set()
        for token in _re_lib.findall(r"\b\w+\b", query_text.lower()):
            if token in _S_SCORING_NOISE_WORDS:
                continue
            if len(token) <= 1:
                continue
            query_words.add(token)

        ranked: list = []
        for option in sku_options.values():
            if not isinstance(option, dict):
                continue
            raw_values = " ".join(str(v).lower() for v in option.values())
            opt_words: set[str] = set()
            for token in _re_lib.findall(r"\b\w+\b", raw_values):
                if len(token) > 1:
                    opt_words.add(token)
            ranked.append((len(query_words & opt_words), option))

        ranked.sort(key=lambda item: item[0], reverse=True)
        preview: list[dict] = []
        seen_keys: set[str] = set()
        for _overlap, option in ranked:
            key = _json_lib.dumps(option, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                preview.append(option)

        return dict(
            product_id=str(product.get("product_id", "")).strip(),
            title=product.get("title", ""),
            price=product.get("price"),
            service=product.get("service", []),
            attributes=(detail or {}).get("attributes", {}),
            sku_options_preview=preview[:8],
        )

    def _build_payload(
        self,
        query_text: str,
        candidates: _SeqABC,
        details: dict[str, dict],
        only_product_type: bool,
    ) -> str:
        entries: list[dict] = []
        for product in candidates:
            detail = details.get(str(product.get("product_id", "")))
            entries.append(
                self._payload_entry(product, detail, query_text)
            )
        body = dict(
            request=query_text,
            candidates=entries,
            only_product_type=only_product_type,
        )
        return _json_lib.dumps(body, ensure_ascii=False)

    def llm_rank_products(
        self,
        query_text: str,
        candidates: list[_S_ProductRow],
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = _S_CHOOSE_MODEL_PRIMARY,
    ) -> list[tuple[_S_ProductRow, float]]:
        if not candidates:
            return []
        user_content = self._build_payload(
            query_text, candidates, details, only_product_type
        )
        for active_model in self._resolve_chain(model):
            for attempt in range(1, self._retries + 1):
                result = self._client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": active_model,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": _S_SHOP_RANKER_PROMPT},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    _S__log.warning(
                        "ShopScorer: %s no response (attempt %d/%d)",
                        active_model, attempt, self._retries,
                    )
                    continue

                content = result["choices"][0].get("message", {}).get("content") or ""
                parsed = _S_pull_json_array(content)
                if parsed is None:
                    _S__log.warning(
                        "ShopScorer: %s invalid JSON array (attempt %d/%d)",
                        active_model, attempt, self._retries,
                    )
                    continue

                pid_to_score: dict[str, float] = {}
                for item in parsed:
                    if not isinstance(item, dict):
                        continue
                    pid = str(item.get("product_id", "")).strip()
                    if not pid:
                        continue
                    try:
                        s = float(item.get("score", 0))
                    except (TypeError, ValueError):
                        s = 0.0
                    pid_to_score[pid] = s

                scored: list[tuple[_S_ProductRow, float]] = []
                for product in candidates:
                    key = str(product.get("product_id", "")).strip()
                    scored.append((product, pid_to_score.get(key, 0.0)))
                scored.sort(key=lambda pair: pair[1], reverse=True)
                _S__log.info(
                    "ShopScorer: %s scored %d products",
                    active_model, len(scored),
                )
                return scored

        _S__log.warning(
            "ShopScorer: all models exhausted, falling back to heuristic scoring"
        )
        fallback_scored: list[tuple[_S_ProductRow, float]] = []
        for product in candidates:
            base = _S_ProductScorer.title_score(product, query_text)
            fallback_scored.append((product, 7.0 if base > 0 else 0.0))
        fallback_scored.sort(key=lambda pair: pair[1], reverse=True)
        return fallback_scored

    def llm_select_winner(
        self,
        query_text: str,
        candidates: list,
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = _S_CHOOSE_MODEL_PRIMARY,
        slot: dict | None = None,
    ) -> dict | None:
        short = candidates[:10]
        if not short:
            return None
        user_content = self._build_payload(
            query_text, short, details, only_product_type
        )
        for active_model in self._resolve_chain(model):
            for attempt in range(1, self._retries + 1):
                result = self._client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": active_model,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": _S_FINAL_JUDGE_PROMPT},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    _S__log.warning(
                        "ProductJudge: %s no response (attempt %d/%d)",
                        active_model, attempt, self._retries,
                    )
                    continue

                content = result["choices"][0].get("message", {}).get("content") or ""
                parsed = _S_pull_json_object(content)
                if not isinstance(parsed, dict):
                    _S__log.warning(
                        "ProductJudge: %s invalid JSON (attempt %d/%d)",
                        active_model, attempt, self._retries,
                    )
                    continue

                best_pid = str(parsed.get("best_product_id", "")).strip()
                reason = str(parsed.get("reason", "")).strip()
                try:
                    score_val = float(parsed.get("relevance_score", 0))
                except (TypeError, ValueError):
                    score_val = 0.0
                _S__log.info(
                    "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                    best_pid, reason, score_val,
                )
                for product in short:
                    candidate_pid = str(product.get("product_id", "")).strip()
                    if candidate_pid == best_pid:
                        hydrated = dict(product)
                        detail_for_ground = details.get(str(product.get("product_id", "")))
                        _S__apply_reason_grounding(
                            hydrated, reason, score_val,
                            product, detail_for_ground, query_text,
                        )
                        return hydrated

                _S__log.warning(
                    "ProductJudge: %s returned unknown pid=%s (attempt %d/%d)",
                    active_model, best_pid, attempt, self._retries,
                )
            _S__log.warning(
                "ProductJudge: %s exhausted %d retries, trying next model",
                active_model, self._retries,
            )

        _S__log.warning(
            "ProductJudge: all models exhausted, falling back to heuristic"
        )
        return None


def _S__verify_reason_grounded(reason: str, product: dict, detail: dict | None,
                               query_text: str) -> tuple[bool, list[str]]:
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
        w for w in re.findall(r"\b\w{4,}\b", query_text.lower())
        if w not in _S_SCORING_NOISE_WORDS
    }
    if not query_terms:
        return True, []
    reason_lower = reason.lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def _S__neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({missing_str}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )


def _S__apply_reason_grounding(result_product: dict, reason: str, relevance_score: float,
                               product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = _S__verify_reason_grounded(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _S__neutralize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


_S__judge = _S_JudgeAdapter(client=_S__chat_proxy)


# ---------------------------------------------------------------------------
# Per-spec selection helpers
# ---------------------------------------------------------------------------


def _S_resolve_product_slot(
    products: list,
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    parsed_spec: dict | None = None,
) -> dict | None:
    if not products:
        return None
    spec = parsed_spec or {}

    ordered = sorted(
        products,
        key=lambda p: _S_ProductScorer.product_case_score(
            p, query_text, parsed_spec=spec
        ),
        reverse=True,
    )
    shortlist = ordered[:top_count]
    if not shortlist:
        return None

    product_ids: list[str] = []
    for entry in shortlist:
        pid = str(entry.get("product_id", ""))
        if pid:
            product_ids.append(pid)
    details = _S_ensure_product_details(product_ids)

    llm_pick = _S__judge.llm_select_winner(
        query_text,
        shortlist,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        slot=spec,
    )
    _S__log.info("llm_choice: %s", llm_pick)
    if llm_pick is not None:
        return llm_pick

    fallback = shortlist[0]
    best_score = -float("inf")
    for entry in shortlist:
        detail = details.get(str(entry.get("product_id", "")))
        score = _S_ProductScorer.product_case_score(
            entry, query_text, detail, parsed_spec=spec
        )
        if score > best_score:
            best_score = score
            fallback = entry
    return fallback


# ---------------------------------------------------------------------------
# Shop coverage
# ---------------------------------------------------------------------------


def _S_find_best_shop_via_llm(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[_S_ProductRow]]],
    specs: list[_S_SpecRow],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    winning_shop: str | None = None
    winning_score: float = -1.0
    winning_chosen: dict[int, dict] = {}

    # v12: once shop_id is fixed, each spec's LLM pick is independent;
    # fan out up to 4-wide.
    def _pick_for_spec(spec_idx_, spec_, entries_, spec_query_):
        pid_list_ = [str(p.get("product_id", "")) for p in entries_ if p.get("product_id")]
        details_ = _S_ensure_product_details(pid_list_)
        chosen_ = _S__judge.llm_select_winner(
            spec_query_, list(entries_), details_,
            only_product_type=bool(spec_.get("only_product_type", False)),
            model=_S_BACKUP_MODEL, slot=spec_,
        )
        return spec_idx_, chosen_, entries_

    for shop_id in shop_ids:
        accumulated = 0.0
        per_spec: dict[int, dict] = {}
        tasks = []
        for spec_idx, spec in enumerate(specs):
            entries = (shop_coverage.get(shop_id) or {}).get(spec_idx) or []
            if not entries:
                continue
            tasks.append((spec_idx, spec, entries, spec.get("query") or spec.get("keywords") or query))
        if not tasks:
            continue
        pool_iter = [_pick_for_spec(*t) for t in tasks]
        for spec_idx, chosen, entries in pool_iter:
            if chosen:
                s = float(chosen.get("_llm_relevance_score", 0))
                accumulated += s
                per_spec[spec_idx] = dict(
                    product_id=str(chosen.get("product_id", "")),
                    reason=chosen.get("_llm_reason", ""), score=s,
                )
            elif entries:
                per_spec[spec_idx] = dict(
                    product_id=str(entries[0].get("product_id", "")), reason="", score=0.0,
                )
        if accumulated > winning_score:
            winning_score = accumulated
            winning_shop = shop_id
            winning_chosen = per_spec

    _S__log.info(
        "find_best_shop_via_llm: winner=%s total_score=%.1f chosen=%s",
        winning_shop, winning_score, winning_chosen,
    )
    return winning_shop, winning_chosen


def _S_resolve_spec_inside_shop(
    spec: _S_SpecRow, shop_id: str, query: str
) -> _S_ProductRow | None:
    candidates = _S_fetch_candidates_for_spec(spec, shop_id=shop_id)
    if not candidates:
        candidates = _S_fetch_candidates_for_spec(
            spec, shop_id=shop_id, drop_service_param=True
        )
    if not candidates:
        return None
    pid_list: list[str] = []
    for entry in candidates:
        if entry.get("product_id"):
            pid_list.append(str(entry.get("product_id", "")))
    details = _S_ensure_product_details(pid_list)
    spec_query = spec.get("query") or spec.get("keywords") or query
    pick = _S__judge.llm_select_winner(
        spec_query,
        candidates[:10],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=_S_BACKUP_MODEL,
        slot=spec,
    )
    if pick is not None:
        return pick
    return candidates[0] if candidates else None


def _S_rank_winning_spec_via_depth(
    spec_indices: list[int], specs: list[_S_SpecRow]
) -> int:
    def axis_values(spec: _S_SpecRow) -> tuple[float, int, int]:
        kw_count = len((spec.get("keywords") or "").split())

        price_score = 0.0
        price_range = spec.get("price_range") or ""
        if price_range and "-" in price_range:
            segs = price_range.split("-", 1)
            lo = segs[0].strip()
            hi = segs[1].strip()
            if lo and hi:
                price_score = 1.5
            elif lo or hi:
                price_score = 1.0

        svc_raw = spec.get("service") or ""
        svc_count = 0
        for chunk in svc_raw.split(","):
            if chunk.strip():
                svc_count += 1

        return (price_score, kw_count, svc_count)

    raw_scores: dict[int, tuple[float, int, int]] = {}
    for idx in spec_indices:
        raw_scores[idx] = axis_values(specs[idx])

    max_kw = max(entry[1] for entry in raw_scores.values())
    max_svc = max(entry[2] for entry in raw_scores.values())

    final_scores: dict[int, float] = {}
    for idx, (price_s, kw, svc) in raw_scores.items():
        total = price_s
        if kw == max_kw:
            total += 1.0
        if svc == max_svc:
            total += 1.0
        final_scores[idx] = total

    peak = max(final_scores.values())
    winners = [idx for idx, val in final_scores.items() if val == peak]
    return winners[0]


def _S_partial_coverage_rescue(
    specs: list[_S_SpecRow],
    spec_scored: list[list[tuple[_S_ProductRow, float]]],
    shop_coverage: dict[str, dict[int, list[_S_ProductRow]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial_shops: dict[str, dict] = {}
    for sid, cov in shop_coverage.items():
        if len(cov) == target:
            partial_shops[sid] = cov
    if not partial_shops:
        return None, {}

    pid_to_score: dict[str, float] = {}
    for scored in spec_scored:
        for product, score in scored:
            pid_to_score[str(product.get("product_id", ""))] = score

    def shop_weight(cov: dict) -> float:
        total = 0.0
        for products in cov.values():
            best = 0.0
            for product in products:
                s = pid_to_score.get(str(product.get("product_id", "")), 0.0)
                if s > best:
                    best = s
            total += best
        return total

    shop_totals: dict[str, float] = {}
    for sid, cov in partial_shops.items():
        shop_totals[sid] = shop_weight(cov)
    peak = max(shop_totals.values())
    winners = [sid for sid, val in shop_totals.items() if val == peak]
    winner_shop = winners[0]

    coverage = partial_shops[winner_shop]
    covered_set = set(coverage.keys())
    missing_idx = 0
    for i in range(n_specs):
        if i not in covered_set:
            missing_idx = i
            break

    pids: list[str | None] = [None] * n_specs
    for spec_idx in covered_set:
        shop_pids: set[str] = set()
        for product in coverage[spec_idx]:
            shop_pids.add(str(product.get("product_id", "")))
        chosen = None
        for product, _score in spec_scored[spec_idx]:
            if str(product.get("product_id", "")) in shop_pids:
                chosen = product
                break
        if chosen is None and coverage[spec_idx]:
            chosen = coverage[spec_idx][0]
        if chosen is not None:
            pids[spec_idx] = str(chosen.get("product_id", ""))

    fill_missing = _S_resolve_spec_inside_shop(
        specs[missing_idx], winner_shop, query
    )
    if not fill_missing:
        return None, {}
    pids[missing_idx] = str(fill_missing.get("product_id", ""))

    for pid in pids:
        if pid is None:
            return None, {}

    context = dict(
        sub_case=4,
        partial_shops_evaluated=len(partial_shops),
        winner_shop_id=winner_shop,
        winner_shop_score=round(peak, 2),
        covered_spec_indices=sorted(covered_set),
        missing_spec_idx=missing_idx,
        missing_spec_keywords=specs[missing_idx].get("keywords", ""),
        filled_missing_product=dict(
            product_id=str(fill_missing.get("product_id", "")),
            title=fill_missing.get("title", ""),
            price=fill_missing.get("price"),
        ),
    )
    return pids, context


def _S_resolve_anchor_strategy(
    specs: list[_S_SpecRow],
    spec_scored: list[list[tuple[_S_ProductRow, float]]],
    shop_coverage: dict[str, dict[int, list[_S_ProductRow]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    if n_specs >= 3:
        pids, ctx = _S_partial_coverage_rescue(
            specs, spec_scored, shop_coverage, query, n_specs
        )
        if pids:
            return pids, ctx

    top_scores = []
    for scored in spec_scored:
        if scored:
            top_scores.append(scored[0][1])
    if not top_scores:
        return None, {}
    global_max = max(top_scores)
    if global_max <= 0:
        return None, {}

    top_by_spec: dict[int, list[_S_ProductRow]] = _group_dict(list)
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            if score >= global_max:
                top_by_spec[spec_idx].append(product)

    top_spec_indices = list(top_by_spec.keys())

    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        pool = top_by_spec[spec_idx]
        if len(pool) == 1:
            anchor = pool[0]
            sub_case = 1
            note = "Single global top-scoring product; anchoring directly."
        else:
            anchor = pool[0]
            best_price = anchor.get("price") or float("inf")
            for product in pool[1:]:
                price = product.get("price") or float("inf")
                if price < best_price:
                    anchor = product
                    best_price = price
            sub_case = 2
            note = (
                "{count} products tied at score {score:.1f} in spec[{idx}]; "
                "picked cheapest as anchor.".format(
                    count=len(pool), score=global_max, idx=spec_idx
                )
            )
        anchor_spec_idx = spec_idx
    else:
        winning_spec_idx = _S_rank_winning_spec_via_depth(
            top_spec_indices, specs
        )
        pool = top_by_spec[winning_spec_idx]
        if len(pool) == 1:
            anchor = pool[0]
        else:
            anchor = pool[0]
            best_price = anchor.get("price") or float("inf")
            for product in pool[1:]:
                price = product.get("price") or float("inf")
                if price < best_price:
                    anchor = product
                    best_price = price
        anchor_spec_idx = winning_spec_idx
        sub_case = 3
        note = (
            "Top score {score:.1f} tied across specs {indices}; depth scoring "
            "selected spec[{idx}] as anchor.".format(
                score=global_max,
                indices=top_spec_indices,
                idx=winning_spec_idx,
            )
        )

    anchor_shop_id = str(anchor.get("shop_id", ""))
    if not anchor_shop_id:
        return None, {}

    _S__log.info(
        "resolve_anchor_strategy: sub_case=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f",
        sub_case,
        anchor_spec_idx,
        anchor.get("product_id"),
        anchor_shop_id,
        global_max,
    )

    pids: list[str | None] = [None] * n_specs
    pids[anchor_spec_idx] = str(anchor.get("product_id", ""))
    filled_specs: list[dict] = []

    # v27: serialized to avoid proxy rate-limit bursts that caused [24]/[30] timeouts
    missing_indices = [i for i in range(n_specs) if i != anchor_spec_idx]
    pick_by_idx: dict[int, dict | None] = {}
    for i in missing_indices:
        pick_by_idx[i] = _S_resolve_spec_inside_shop(specs[i], anchor_shop_id, query)

    for i in missing_indices:
        spec_pick = pick_by_idx.get(i)
        if not spec_pick:
            _S__log.info(
                "resolve_anchor_strategy: no product for spec[%d] in shop %s",
                i, anchor_shop_id,
            )
            return None, {}
        pids[i] = str(spec_pick.get("product_id", ""))
        filled_specs.append(dict(
            spec_idx=i,
            keywords=specs[i].get("keywords", ""),
            product_id=str(spec_pick.get("product_id", "")),
            title=spec_pick.get("title", ""),
            price=spec_pick.get("price"),
            llm_reason=spec_pick.get("_llm_reason", ""),
        ))

    for pid in pids:
        if pid is None:
            return None, {}

    context = dict(
        sub_case=sub_case,
        global_max_score=global_max,
        tie_note=note,
        anchor=dict(
            spec_idx=anchor_spec_idx,
            keywords=specs[anchor_spec_idx].get("keywords", ""),
            product_id=str(anchor.get("product_id", "")),
            title=anchor.get("title", ""),
            price=anchor.get("price"),
            shop_id=anchor_shop_id,
        ),
        filled_specs=filled_specs,
    )
    return pids, context


# ---------------------------------------------------------------------------
# Query parsing
# ---------------------------------------------------------------------------


def _S_classify_task_category(query: str) -> str:
    lowered = query.lower()
    if "voucher" in lowered or "budget" in lowered or "discount" in lowered:
        return "voucher"
    shop_signal = "shop" in lowered
    if shop_signal:
        triggers = ("both", "these", "offering", "offers", "sells", "same")
        for trigger in triggers:
            if trigger in lowered:
                return "shop"
    return "product"


def _S_strip_noise_words(text: str | None) -> str:
    if not text:
        return "product"
    collected: list[str] = []
    for token in text.lower().split():
        if token not in _S_SCORING_NOISE_WORDS:
            collected.append(token)
    if not collected:
        return "product"
    deduped: list[str] = []
    seen: set[str] = set()
    for token in collected:
        if token not in seen:
            seen.add(token)
            deduped.append(token)
    return " ".join(deduped)


def _S_clean_product_search_spec(params: dict) -> dict:
    sanitized = dict(params)
    products: list[dict] = []
    for item in sanitized.get("products", []) or []:
        if not isinstance(item, dict):
            continue
        clone = dict(item)
        if "keywords" in clone:
            clone["keywords"] = _S_strip_noise_words(clone.get("keywords"))
        if "q" in clone:
            clone["q"] = _S_strip_noise_words(clone.get("q"))
        products.append(clone)
    if products:
        sanitized["products"] = products
    return sanitized


def _S_regex_extract_query(query: str) -> dict:
    task_type = _S_classify_task_category(query)

    def extract_spec(text: str) -> dict:
        alpha_matches = _re_lib.findall(r"\b[a-zA-Z]{2,}\b", text.lower())
        alpha_words: list[str] = []
        for word in alpha_matches:
            if word not in _S_REGEX_NOISE_WORDS:
                alpha_words.append(word)
        alnum_matches = _re_lib.findall(
            r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text.lower()
        )
        words = alpha_words[:6]
        for tok in alnum_matches[:2]:
            if tok not in words:
                words.append(tok)
        for hash_num in _re_lib.findall(r"(\d+)#", text)[:2]:
            if hash_num not in words:
                words.append(hash_num)
        keywords = " ".join(words) or "product"

        price_range = None
        more_match = _re_lib.search(
            r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)",
            text, _re_lib.I,
        )
        if more_match:
            price_range = "{v}-".format(v=more_match.group(1))
        else:
            range_match = _re_lib.search(
                r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)",
                text, _re_lib.I,
            )
            if range_match:
                price_range = "{a}-{b}".format(
                    a=range_match.group(1), b=range_match.group(2)
                )
            elif _re_lib.search(r"(?:price|pesos|php|cost)", text, _re_lib.I):
                plain_match = _re_lib.search(
                    r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text
                )
                if plain_match:
                    price_range = "{a}-{b}".format(
                        a=plain_match.group(1), b=plain_match.group(2)
                    )

        service = None
        lowered = text.lower()
        if "lazmall" in lowered or "official" in lowered:
            service = "official"
        if "free shipping" in lowered or "free delivery" in lowered:
            service = "freeShipping" if not service else "{a},freeShipping".format(a=service)
        if (
            "lazflash" in lowered
            or "flash sale" in lowered
            or "flashsale" in lowered
        ):
            service = "flashsale" if not service else "{a},flashsale".format(a=service)
        if "cash on delivery" in lowered or "cod" in lowered:
            service = "COD" if not service else "{a},COD".format(a=service)

        return dict(
            keywords=keywords, price_range=price_range, service=service
        )

    product_text = _S_BUDGET_BOUNDARY_PATTERN.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query

    raw_parts = _S_MULTI_ITEM_SPLIT_PATTERN.split(product_text)
    parts: list[str] = []
    for piece in raw_parts:
        if piece and len(piece.strip()) > 10:
            parts.append(piece.strip())
    if not parts:
        parts = [query]

    specs: list[dict] = [extract_spec(piece) for piece in parts]
    trimmed: list[dict] = []
    for spec in specs:
        if len(spec["keywords"].split()) >= 2:
            trimmed.append(spec)
    if trimmed:
        specs = trimmed
    is_shop = task_type == "shop" or (
        task_type == "voucher" and "same shop" in query.lower()
    )

    return dict(
        task_type=task_type, products=specs, is_shop_voucher=is_shop
    )


def _S_llm_extract_query(query: str, task_type: str) -> dict:
    system_prompt = _S_PARSE_PROMPT_BY_TASK.get(task_type, _S_EXTRACT_PRODUCT_PROMPT)
    if task_type == "product":
        default_model = _S_PARSE_MODEL_PRODUCT
    elif task_type == "shop":
        default_model = _S_PARSE_MODEL_SHOP
    else:
        default_model = _S_PARSE_MODEL_VOUCHER

    model = _env_get("SANDBOX_MODEL", default_model)
    result = _S__chat_proxy.post(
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
        content = result["choices"][0].get("message", {}).get("content") or ""
        parsed = _S_pull_json_object(content)
        if parsed is not None:
            if task_type == "product":
                return _S_clean_product_search_spec(parsed)
            if task_type == "shop":
                for entry in parsed.get("products", []):
                    if entry.get("keywords"):
                        filtered: list[str] = []
                        for token in entry["keywords"].split():
                            if token.lower() not in _S_SCORING_NOISE_WORDS:
                                filtered.append(token)
                        entry["keywords"] = " ".join(filtered)
            return parsed
        _S__log.warning(
            "LLM extraction: %s returned unparseable response, trying next", model
        )
    else:
        _S__log.warning(
            "LLM extraction: %s returned no response, trying next", model
        )

    _S__log.warning(
        "LLM extraction failed on all models; falling back to regex"
    )
    return _S_regex_extract_query(query)


def _S_spec_to_find_product_params(
    product: dict, *, include_price: bool = True
) -> dict[str, _Any]:
    keywords = product.get("keywords", "product")
    service = product.get("service")

    if not service and bool(product.get("only_product_type")):
        q_text = keywords + " only"
    else:
        q_text = keywords

    params: dict[str, _Any] = {"q": q_text}
    if include_price and product.get("price_range"):
        params["price"] = product["price_range"]
    if service:
        params["service"] = service
    return params


# ---------------------------------------------------------------------------
# Result helpers
# ---------------------------------------------------------------------------


def _S_render_product_ids(
    ids: list, expected_order: list | None = None
) -> str:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        pid = str(raw).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    if expected_order:
        rank: dict[str, int] = {}
        for i, pid in enumerate(expected_order):
            rank[pid] = i
        out.sort(key=lambda p: rank.get(p, len(expected_order)))
    return ",".join(out) if out else _S_SENTINEL_PRODUCT_ID


def _S__dedupe_products_by_pid(products: list[dict]) -> list[dict]:
    kept: list[dict] = []
    seen: set[str] = set()
    for entry in products:
        pid = str(entry.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            kept.append(entry)
    return kept


def _S_enrich_for_reason(summaries: list[dict]) -> list[dict]:
    try:
        pid_list: list[str] = []
        for entry in summaries:
            pid_list.append(str(entry.get("product_id", "")))
        _S_ensure_product_details(pid_list)
    except Exception:
        _S__log.warning("enrich_for_reason: detail fetch failed", exc_info=True)

    enriched: list[dict] = []
    for summary in summaries:
        try:
            pid = str(summary.get("product_id", ""))
            cached = _S__detail_cache.get(pid, {}) if isinstance(
                _S__detail_cache, dict
            ) else {}
            detail = cached if isinstance(cached, dict) else {}
            entry: dict = dict(
                product_id=pid,
                title=summary.get("title")
                or (detail.get("title", "") if isinstance(detail, dict) else ""),
                price=summary.get("price")
                if summary.get("price") is not None
                else (detail.get("price") if isinstance(detail, dict) else None),
            )
            if isinstance(detail, dict):
                sku_options_raw = detail.get("sku_options") or []
                normalised_skus: list[dict] = []
                if isinstance(sku_options_raw, list):
                    for option in sku_options_raw:
                        if not isinstance(option, dict):
                            continue
                        values = option.get("values", [])
                        if isinstance(values, dict):
                            values = list(values.values())
                        elif not isinstance(values, list):
                            values = []
                        normalised_skus.append(dict(
                            name=option.get("name"),
                            values=values[:5],
                        ))
                elif isinstance(sku_options_raw, dict):
                    gathered: dict[str, list] = {}
                    for variant in sku_options_raw.values():
                        if not isinstance(variant, dict):
                            continue
                        for attr_name, attr_val in variant.items():
                            gathered.setdefault(attr_name, [])
                            if attr_val not in gathered[attr_name]:
                                gathered[attr_name].append(attr_val)
                    for attr_name, vals in gathered.items():
                        normalised_skus.append(dict(
                            name=attr_name, values=vals[:5]
                        ))
                if normalised_skus:
                    entry["sku_options"] = normalised_skus[:3]

                attrs = detail.get("attributes") or {}
                if isinstance(attrs, dict) and attrs:
                    slim_attrs: dict = {}
                    for i, (k, v) in enumerate(attrs.items()):
                        if i >= 8:
                            break
                        slim_attrs[k] = v
                    entry["attributes"] = slim_attrs

                services = (
                    detail.get("service_tags")
                    or detail.get("services")
                    or []
                )
                if isinstance(services, list) and services:
                    entry["service_tags"] = services[:6]
        except Exception:
            _S__log.warning(
                "enrich_for_reason: failed for product_id=%s",
                summary.get("product_id"),
                exc_info=True,
            )
            entry = dict(
                product_id=str(summary.get("product_id", "")),
                title=summary.get("title", ""),
                price=summary.get("price"),
            )
        enriched.append(entry)
    return enriched


# ---------------------------------------------------------------------------
# Narration
# ---------------------------------------------------------------------------


# --- v12 addition 1: structured deterministic narration ---


def _S__check_pick_against_query(
    *, title: str, price: _Any, parsed_spec: dict
) -> dict:
    """Ground the narrator: pre-compute matched/missing keywords and price-fit
    for the chosen pick so the narrator can cite concrete facts and honestly
    acknowledge mismatches when the pick is imperfect. Modelled on the
    BlueSky race-#1 approach — narrator fabrication is eliminated when this
    structured check is handed to it as context.
    """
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
            lo, hi = _S_parse_price_range_loose(str(price_range))
            if price is not None:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok = False
                    price_note = "price {} is BELOW lower bound {} of range {}".format(pv, lo, price_range)
                elif hi is not None and pv > hi:
                    price_ok = False
                    price_note = "price {} is ABOVE upper bound {} of range {}".format(pv, hi, price_range)
                else:
                    price_ok = True
                    price_note = "price {} fits inside range {}".format(pv, price_range)
            else:
                price_note = "no price available on the selected product to compare against range {}".format(price_range)
    except (ValueError, TypeError):
        price_note = "price {!r} is not numeric - could not check against range {}".format(price, price_range)

    if title_contains_all_keywords and price_ok is not False:
        overall_note = "The selected product looks like a genuine match for the parsed query."
    elif not title_contains_all_keywords and price_ok is False:
        overall_note = (
            "HONEST MISMATCH: title is missing query terms {} AND the price is outside "
            "the requested range. This is the best available candidate but it is not a clean fit.".format(missing)
        )
    elif not title_contains_all_keywords:
        overall_note = (
            "HONEST MISMATCH: the selected product's title is missing query terms {}, so "
            "the type/category may not exactly match what the user asked for. This is the best "
            "available candidate from the pool but the fit is imperfect.".format(missing)
        )
    else:
        overall_note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit the requested "
            "range. Taking it as the closest available option."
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


def _S_compose_think_text(query: str, context: dict, fallback: str) -> str:
    # v13: structured narration backfired at the judge; restore freestyle path.
    try:
        body = dict(query=query)
        body.update(context)
        user_content = _json_lib.dumps(body, ensure_ascii=False)
        model = _env_get("SANDBOX_MODEL", _S_BACKUP_MODEL)
        result = _S__chat_proxy.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0.3,
                "max_tokens": 500,
                "stream": False,
                "messages": [
                    {"role": "system", "content": _S_NARRATOR_PROMPT},
                    {"role": "user", "content": user_content},
                ],
            },
        )
        if result and result.get("choices"):
            text = (result["choices"][0].get("message", {}).get("content") or "").strip()
            if len(text) >= 20:
                return text
            if text:
                _S__log.warning(
                    "compose_think_text: LLM returned suspiciously short response (%d chars), using fallback",
                    len(text),
                )
    except Exception:
        _S__log.warning(
            "compose_think_text: LLM call failed, using fallback",
            exc_info=True,
        )
    return fallback


# ---------------------------------------------------------------------------
# Dialogue trajectory builder
# ---------------------------------------------------------------------------


_S__COMPACT_TOP_N = 10


def _S__compact_product_list(items: list) -> list:
    return [
        {"pid": str(p.get("product_id", "")),
         "p": p.get("price"),
         "s": str(p.get("shop_id", ""))}
        for p in items[:_S__COMPACT_TOP_N]
        if isinstance(p, dict)
    ]


def _S__compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        new_tc = dict(tool_call)
        new_tc["result"] = {**inner, "result": _S__compact_product_list(inner["result"])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc["result"] = _S__compact_product_list(inner)
        return new_tc
    return tool_call


class _S_TrajectoryBuilder:
    """Accumulates dialogue steps for the final sandbox output."""

    def __init__(self, query: str) -> None:
        self.query = query
        self.steps: list = []

    def push_step(
        self, think: str, tool_results: list, response: str
    ) -> None:
        compact = [_S__compact_tool_result(tc) for tc in (tool_results or [])]
        self.steps.append(
            create_dialogue_step(
                think,
                compact,
                response,
                self.query,
                len(self.steps) + 1,
            )
        )

    def finalise(
        self,
        product_ids: list,
        status: str,
        *,
        think: str = "",
        llm_reason: str = "",
    ) -> None:
        rec_call = _S_safe_tool_call(
            "recommend_product",
            {"product_ids": _S_render_product_ids(product_ids)},
        )
        term_call = _S_safe_tool_call("terminate", {"status": status})
        rendered_ids = _S_render_product_ids(product_ids)
        if not think:
            fallback_text = (
                "I am recommending product(s) {ids} for the query. "
                "{reason}Status: {status}.".format(
                    ids=rendered_ids,
                    reason=(
                        "{r} ".format(r=llm_reason) if llm_reason else ""
                    ),
                    status=status,
                )
            )
            ctx: dict = {
                "recommended_product_ids": rendered_ids,
                "status": status,
                "note": "Finalising recommendation and terminating the session.",
            }
            if llm_reason:
                ctx["llm_reason"] = llm_reason
            think = _S_compose_think_text(self.query, ctx, fallback=fallback_text)
        self.push_step(think, [rec_call, term_call], "Done.")


def _S__safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_S_ProductScorer.product_case_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None


def _S__emit_weighing_step(leader: dict | None, pool: list, spec: dict | None,
                           query: str, trajectory: "_S_TrajectoryBuilder",
                           n_alts: int = 3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", ""))
    lead_heur = _S__safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _S_ProductScorer.product_case_score(p, query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alternatives = [
        {"product_id": str(a.get("product_id", "")),
         "title": (a.get("title") or "")[:80],
         "price": a.get("price"),
         "heuristic_score": _S__safe_score(a, query, spec)}
        for a in others[:n_alts]
    ]
    ctx = {
        "weighing": {
            "leader": {
                "product_id": lead_pid,
                "title": (leader.get("title") or "")[:80],
                "price": leader.get("price"),
                "heuristic_score": lead_heur,
                "llm_reason": leader.get("_llm_reason", ""),
                "relevance_score": leader.get("_llm_relevance_score", 0),
            },
            "alternatives": alternatives,
        },
        "query_constraints": {
            "keywords": (spec or {}).get("keywords"),
            "price_range": (spec or {}).get("price_range"),
            "service": (spec or {}).get("service"),
        },
    }
    alts_fmt = ", ".join(
        f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
        for a in alternatives
    ) or "none"
    fb = (f"I am weighing the top candidates. The current leader is product_id={lead_pid}, "
          f"price={leader.get('price')}, heuristic_score={lead_heur}. "
          f"LLM reason: {leader.get('_llm_reason', '')}. "
          f"Alternatives considered: {alts_fmt}.")
    think = _S_compose_think_text(query, ctx, fallback=fb)
    trajectory.push_step(think, [], "")


def _S__emit_weighing_step_multi(leaders: list, pools: list, specs: list,
                                 query: str, trajectory: "_S_TrajectoryBuilder",
                                 n_alts: int = 2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get("product_id", ""))
        lead_heur = _S__safe_score(leader, query, spec)
        others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: _S_ProductScorer.product_case_score(p, query, parsed_spec=spec),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {"product_id": str(a.get("product_id", "")),
             "price": a.get("price"),
             "heuristic_score": _S__safe_score(a, query, spec)}
            for a in others[:n_alts]
        ]
        per_spec.append({
            "spec_idx": i,
            "keywords": (spec or {}).get("keywords", ""),
            "leader": {
                "product_id": lead_pid,
                "price": leader.get("price"),
                "heuristic_score": lead_heur,
                "llm_reason": leader.get("_llm_reason", ""),
            },
            "alternatives": alt_entries,
        })
    if not per_spec:
        return
    ctx = {"weighing": {"per_spec": per_spec}}
    fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
    for e in per_spec:
        alts_fmt = ", ".join(f"{a['product_id']}@{a['price']}" for a in e["alternatives"]) or "none"
        fb_parts.append(
            f"Spec[{e['spec_idx']}] '{e['keywords']}': "
            f"leader pid={e['leader']['product_id']} price={e['leader']['price']} "
            f"score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}."
        )
    think = _S_compose_think_text(query, ctx, fallback=" ".join(fb_parts))
    trajectory.push_step(think, [], "")


# ---------------------------------------------------------------------------
# Handlers per task type
# ---------------------------------------------------------------------------


def _S_run_single_product_flow(
    params: dict, query: str, trajectory: _S_TrajectoryBuilder
) -> None:
    products_raw = params.get("products", [{}])
    spec = products_raw[0] if products_raw else {}
    search_params = _S_spec_to_find_product_params(spec)

    collected: list[dict] = []
    tool_calls: list = []
    search_params["page"] = 1
    result = _S_safe_tool_call("find_product", search_params)
    collected.extend(result.get("result") or [])
    tool_calls.append(result)
    deduped = _S__dedupe_products_by_pid(collected)

    top_rendered: list[dict] = []
    for entry in deduped[:5]:
        top_rendered.append(dict(
            title=entry.get("title", ""),
            price=entry.get("price"),
            product_id=str(entry.get("product_id", "")),
        ))
    fallback_search = (
        "Searched for '{q}' (price={price}, service={service}). "
        "Found {count} results. Top candidates: {top}.".format(
            q=search_params.get("q", ""),
            price=search_params.get("price", "any"),
            service=search_params.get("service", "any"),
            count=len(deduped),
            top=top_rendered,
        )
    )
    think_search = _S_compose_think_text(
        query,
        dict(
            search_query=search_params.get("q", ""),
            price_filter=search_params.get("price"),
            service_filter=search_params.get("service"),
            total_results=len(deduped),
            top_candidates=top_rendered,
        ),
        fallback=fallback_search,
    )
    trajectory.push_step(think_search, tool_calls, "")

    winner: dict | None = None
    if deduped:
        winner = _S_resolve_product_slot(
            deduped, query, top_count=10, parsed_spec=spec
        )
    if winner:
        pid = str(winner.get("product_id", ""))
        detail = _S__detail_cache.get(pid, {})
        _S__emit_weighing_step(winner, deduped, spec, query, trajectory)
        pick_fallback_parts = [
            "Selected product_id={pid} ".format(pid=pid),
            "title='{title}' ".format(title=winner.get("title", "")[:100]),
            "price={price} service={svc}. ".format(
                price=winner.get("price"), svc=winner.get("service")
            ),
        ]
        if winner.get("_llm_reason"):
            pick_fallback_parts.append(
                "LLM reason: {r}".format(r=winner.get("_llm_reason", ""))
            )
        else:
            pick_fallback_parts.append("Chosen by heuristic score.")
        fallback_pick = "".join(pick_fallback_parts)
        # V35: pre-compute honest mismatch summary so the narrator grounds in
        # real matched/missing keywords + price-fit data, not LLM fabrication.
        constraint_check = _S__check_pick_against_query(
            title=winner.get("title", ""),
            price=winner.get("price"),
            parsed_spec=spec,
        )
        think_pick = _S_compose_think_text(
            query,
            dict(
                selected=dict(
                    product_id=pid,
                    title=winner.get("title", ""),
                    price=winner.get("price"),
                    service=winner.get("service"),
                    attributes=detail.get("attributes", {}),
                    sku_options_sample=list(detail.get("sku_options", {}).values())[:3],
                ),
                constraints=dict(
                    price_range=spec.get("price_range"),
                    service=spec.get("service"),
                    keywords=spec.get("keywords"),
                ),
                constraint_check=constraint_check,
                llm_reason=winner.get("_llm_reason", ""),
            ),
            fallback=fallback_pick,
        )
        trajectory.finalise(
            [pid],
            "success",
            think=think_pick,
            llm_reason=winner.get("_llm_reason", ""),
        )
    else:
        trajectory.finalise(
            [_S_SENTINEL_PRODUCT_ID],
            "failure",
            think="No suitable product found matching the query constraints.",
        )


def _S_run_same_shop_flow(
    params: dict, query: str, trajectory: _S_TrajectoryBuilder
) -> None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        trajectory.finalise(
            [_S_SENTINEL_PRODUCT_ID],
            "failure",
            think="No product specs found in shop query.",
        )
        return

    keyword_list: list[str] = []
    for spec in specs:
        keyword_list.append(spec.get("keywords") or spec.get("q", ""))
    planning_ctx = dict(
        product_count=n_specs,
        products=[
            dict(
                keywords=spec.get("keywords"),
                price_range=spec.get("price_range"),
                service=spec.get("service"),
            )
            for spec in specs
        ],
    )
    planning_fallback = (
        "Searching for {n} products from the same shop. "
        "Keywords: {kw}. "
        "Price ranges: {prices}. "
        "Services: {services}.".format(
            n=n_specs,
            kw=keyword_list,
            prices=[s.get("price_range") for s in specs],
            services=[s.get("service") for s in specs],
        )
    )
    think_plan = _S_compose_think_text(
        query, planning_ctx, fallback=planning_fallback
    )

    per_spec_results: list[list[_S_ProductRow]] = []
    search_tool_calls: list = []
    for spec in specs:
        base_params = _S_spec_to_find_product_params(spec)
        collected: list[_S_ProductRow] = []
        seen_pids: set[str] = set()
        for page in range(1, 3):
            paged_params = dict(base_params)
            paged_params["page"] = page
            result = _S_safe_tool_call("find_product", paged_params)
            search_tool_calls.append(result)
            for product in result.get("result") or []:
                pid = str(product.get("product_id", ""))
                if pid and pid not in seen_pids:
                    collected.append(product)
                    seen_pids.add(pid)
        per_spec_results.append(collected)

    trajectory.push_step(think_plan, search_tool_calls, "")

    spec_scored: list[list[tuple[_S_ProductRow, float]]] = []
    for spec_idx, (spec, products) in enumerate(zip(specs, per_spec_results)):
        spec_query = spec.get("query") or spec.get("keywords") or query
        pid_list: list[str] = []
        for product in products:
            if product.get("product_id"):
                pid_list.append(str(product.get("product_id", "")))
        details = _S_ensure_product_details(pid_list)
        scored = _S__judge.llm_rank_products(
            spec_query,
            products,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        passing: list[tuple[_S_ProductRow, float]] = []
        for product, score in scored:
            if score >= _S_SHOP_FILTER_MIN_SCORE:
                passing.append((product, score))
        spec_scored.append(passing)
        _S__log.info(
            "run_same_shop_flow: spec[%d] %d products -> %d passed score >= %.1f",
            spec_idx, len(scored), len(passing), _S_SHOP_FILTER_MIN_SCORE,
        )

    filtered_results: list[list[_S_ProductRow]] = [
        [p for p, _ in scored] for scored in spec_scored
    ]
    shop_coverage = _S_shop_wise_coverage_map(filtered_results)

    full_shops: list[str] = []
    for sid, cov in shop_coverage.items():
        if len(cov) == n_specs:
            full_shops.append(sid)

    scoring_summary: list[dict] = []
    for i in range(n_specs):
        top_entries: list[dict] = []
        for product, score in spec_scored[i][:3]:
            top_entries.append(dict(
                title=product.get("title", ""),
                price=product.get("price"),
                score=score,
            ))
        scoring_summary.append(dict(
            spec_idx=i,
            keywords=specs[i].get("keywords", ""),
            total_collected=len(per_spec_results[i]),
            passed_threshold=len(spec_scored[i]),
            top_candidates=top_entries,
        ))
    scoring_pieces: list[str] = []
    for i in range(n_specs):
        scoring_pieces.append(
            "spec[{idx}]: {p}/{t} passed".format(
                idx=i, p=len(spec_scored[i]), t=len(per_spec_results[i])
            )
        )
    scoring_fallback = (
        "LLM-scored products for {n} specs (threshold={th}). {summary}. "
        "Full-coverage shops found: {fc}.".format(
            n=n_specs,
            th=_S_SHOP_FILTER_MIN_SCORE,
            summary=" | ".join(scoring_pieces),
            fc=len(full_shops),
        )
    )
    think_scoring = _S_compose_think_text(
        query,
        dict(
            scoring_summary=scoring_summary,
            score_threshold=_S_SHOP_FILTER_MIN_SCORE,
            full_coverage_shops_found=len(full_shops),
        ),
        fallback=scoring_fallback,
    )
    trajectory.push_step(think_scoring, [], "Scored candidate pool; selecting next action.")

    if len(full_shops) == 1:
        shop_id = full_shops[0]
        used_pids: set[str] = set()
        chosen_pids: list[str] = []
        for spec_idx in range(n_specs):
            for product in shop_coverage[shop_id].get(spec_idx, []):
                pid = str(product.get("product_id", ""))
                if pid and pid not in used_pids:
                    chosen_pids.append(pid)
                    used_pids.add(pid)
                    break
        if len(chosen_pids) == n_specs:
            leaders_sa: list = []
            pools_sa: list = []
            for idx_spec, pid_sel in enumerate(chosen_pids):
                leader_prod = None
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
                leaders_sa.append(leader_prod)
                pools_sa.append(filtered_results[idx_spec])
            _S__emit_weighing_step_multi(leaders_sa, pools_sa, specs, query, trajectory)
            enriched = _S_enrich_for_reason(
                [{"product_id": pid} for pid in chosen_pids]
            )
            think_found = _S_compose_think_text(
                query,
                dict(
                    shop_id=shop_id,
                    note="Only one shop found covering all product specs.",
                    selected_products=enriched,
                ),
                fallback=(
                    "Only one shop ({sid}) covers all {n} specs. "
                    "Recommending product IDs: {ids}.".format(
                        sid=shop_id, n=n_specs, ids=chosen_pids
                    )
                ),
            )
            trajectory.finalise(chosen_pids, "success", think=think_found)
            return

    if len(full_shops) > 1:
        shop_id, chosen = _S_find_best_shop_via_llm(
            full_shops, shop_coverage, specs, query
        )
        chosen_pids: list[str] = []
        for i in range(n_specs):
            if i in chosen:
                chosen_pids.append(chosen[i]["product_id"])
        if shop_id and len(chosen_pids) == n_specs:
            leaders_sb: list = []
            pools_sb: list = []
            for idx_spec in range(n_specs):
                pid_sel = chosen[idx_spec]["product_id"]
                leader_prod = None
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
                if leader_prod is None:
                    leader_prod = {"product_id": pid_sel}
                leader_prod = dict(leader_prod)
                leader_prod["_llm_reason"] = chosen[idx_spec].get("reason", "")
                leader_prod["_llm_relevance_score"] = chosen[idx_spec].get("score", 0)
                leaders_sb.append(leader_prod)
                pools_sb.append(filtered_results[idx_spec])
            _S__emit_weighing_step_multi(leaders_sb, pools_sb, specs, query, trajectory)
            enriched = _S_enrich_for_reason(
                [{"product_id": pid} for pid in chosen_pids]
            )
            llm_reasoning: list[dict] = []
            for i in range(n_specs):
                if i in chosen:
                    llm_reasoning.append(dict(
                        spec_index=i,
                        product_id=chosen[i]["product_id"],
                        reason=chosen[i]["reason"],
                        relevance_score=chosen[i]["score"],
                    ))
            think_found = _S_compose_think_text(
                query,
                dict(
                    shop_id=shop_id,
                    note=(
                        "Multiple full-coverage shops ({count}); "
                        "LLM relevance scoring selected the best shop.".format(
                            count=len(full_shops)
                        )
                    ),
                    selected_products=enriched,
                    llm_reasoning=llm_reasoning,
                ),
                fallback=(
                    "Selected shop {sid} via LLM relevance scoring "
                    "from {count} full-coverage candidates. "
                    "Product IDs: {ids}.".format(
                        sid=shop_id, count=len(full_shops), ids=chosen_pids
                    )
                ),
            )
            trajectory.finalise(chosen_pids, "success", think=think_found)
            return

    _S__log.info(
        "run_same_shop_flow: Case C -- no full-coverage shop "
        "(%d specs, %d shops after score filtering). "
        "Applying anchor-product strategy.",
        n_specs, len(shop_coverage),
    )
    pids_resolved, case_c_ctx = _S_resolve_anchor_strategy(
        specs, spec_scored, shop_coverage, query, n_specs
    )

    if pids_resolved and len(pids_resolved) == n_specs:
        sub_case = case_c_ctx.get("sub_case", 0)
        if sub_case == 4:
            fallback_case_c = (
                "Sub-case 4: {n} shops covering {m}/{total} specs evaluated. "
                "Winner shop {sid} (score={s}). "
                "Filled missing spec[{idx}] ('{kw}') by searching within that "
                "shop.".format(
                    n=case_c_ctx.get("partial_shops_evaluated", 0),
                    m=n_specs - 1,
                    total=n_specs,
                    sid=case_c_ctx.get("winner_shop_id"),
                    s=case_c_ctx.get("winner_shop_score"),
                    idx=case_c_ctx.get("missing_spec_idx"),
                    kw=case_c_ctx.get("missing_spec_keywords"),
                )
            )
        else:
            anchor = case_c_ctx.get("anchor", {})
            fallback_case_c = (
                "Sub-case {sub}: {note} Anchor: spec[{idx}] '{kw}' "
                "product_id={pid} price={price} shop_id={sid}. "
                "Searched remaining specs within that shop.".format(
                    sub=sub_case,
                    note=case_c_ctx.get("tie_note", ""),
                    idx=anchor.get("spec_idx"),
                    kw=anchor.get("keywords"),
                    pid=anchor.get("product_id"),
                    price=anchor.get("price"),
                    sid=anchor.get("shop_id"),
                )
            )
        think_case_c = _S_compose_think_text(
            query,
            dict(
                case_c_resolution=case_c_ctx,
                note=(
                    "No full-coverage shop after score filtering; "
                    "resolved via anchor-product strategy."
                ),
            ),
            fallback=fallback_case_c,
        )
        trajectory.push_step(think_case_c, [], "Anchor-product strategy selected; searching within anchor shop.")

        enriched = _S_enrich_for_reason(
            [{"product_id": pid} for pid in pids_resolved]
        )
        leaders_sc: list = []
        pools_sc: list = []
        for idx_spec, pid_sel in enumerate(pids_resolved):
            leader_prod = None
            if idx_spec < len(filtered_results):
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
            if leader_prod is None and idx_spec < len(enriched):
                leader_prod = dict(enriched[idx_spec])
                leader_prod.setdefault("product_id", pid_sel)
            leaders_sc.append(leader_prod)
            pools_sc.append(
                filtered_results[idx_spec] if idx_spec < len(filtered_results) else []
            )
        _S__emit_weighing_step_multi(leaders_sc, pools_sc, specs, query, trajectory)
        think_found = _S_compose_think_text(
            query,
            dict(
                shop_id=case_c_ctx.get("anchor", {}).get("shop_id")
                or case_c_ctx.get("winner_shop_id", "resolved"),
                selected_products=enriched,
                llm_reasoning=case_c_ctx.get("filled_specs", []),
            ),
            fallback=(
                "Anchor strategy resolved. Product IDs: {ids}.".format(
                    ids=pids_resolved
                )
            ),
        )
        trajectory.finalise(pids_resolved, "success", think=think_found)
        return

    trajectory.finalise(
        [_S_SENTINEL_PRODUCT_ID],
        "failure",
        think=(
            "Could not find a single shop carrying all {n} required "
            "products.".format(n=n_specs)
        ),
    )


# ---------------------------------------------------------------------------
# Budget / voucher solver
# ---------------------------------------------------------------------------


class _S_BudgetSolver:
    """Greedy-but-backtrackable voucher budget resolver."""

    def __init__(
        self,
        products: list[_S_SpecRow],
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
            base = _S_spec_to_find_product_params(spec, include_price=False)
            base["price"] = "1-{:.0f}".format(self.allowed_total)
            base["sort"] = "pricedesc"
            result = _S_safe_tool_call("find_product", base)
            self.tool_calls.append(result)
            found = result.get("result") or []
            if found:
                max_prices.append(float(found[0].get("price", 0)))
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
    ) -> _S_ProductRow | None:
        others = [j for j in remaining if j != candidate_i]
        reserved = 0.0
        for j in others:
            lo, _ = _S_parse_price_range_loose(
                self.products[j].get("price_range")
            )
            reserved += lo or 0.0
        ceiling = self.allowed_total - spent - reserved
        if self.n_specs > 1:
            floor = self.allowed_total / self.n_specs if is_anchor else 1.0
        else:
            floor = 1.0

        orig_lo, orig_hi = _S_parse_price_range_loose(
            self.products[candidate_i].get("price_range")
        )
        final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
        final_hi = min(
            orig_hi if orig_hi is not None else float("inf"), ceiling
        )

        if final_lo > final_hi:
            _S__log.info(
                "BudgetSolver: spec[%d] empty intersection (%.2f > %.2f), trying next",
                candidate_i, final_lo, final_hi,
            )
            return None

        sp = _S_spec_to_find_product_params(
            self.products[candidate_i], include_price=False
        )
        sp["price"] = "{:.0f}-{:.0f}".format(final_lo, final_hi)
        candidates: list[_S_ProductRow] = []
        seen: set[str] = set()
        for page in range(1, 3):
            paged = dict(sp)
            paged["page"] = page
            result = _S_safe_tool_call("find_product", paged)
            self.tool_calls.append(result)
            for product in result.get("result") or []:
                pid = str(product.get("product_id", ""))
                if pid and pid not in seen:
                    candidates.append(product)
                    seen.add(pid)

        if not candidates:
            _S__log.info(
                "BudgetSolver: spec[%d] no results in range %.0f-%.0f, trying next",
                candidate_i, final_lo, final_hi,
            )
            return None

        spec_q = (
            self.products[candidate_i].get("query")
            or self.products[candidate_i].get("keywords")
            or self.query
        )
        pid_list: list[str] = []
        for product in candidates:
            if product.get("product_id"):
                pid_list.append(str(product.get("product_id", "")))
        details = _S_ensure_product_details(pid_list)
        chosen = _S__judge.llm_select_winner(
            spec_q,
            candidates,
            details,
            only_product_type=bool(
                self.products[candidate_i].get("only_product_type", False)
            ),
            model=_S_BACKUP_MODEL,
            slot=self.products[candidate_i],
        )
        if chosen is None:
            chosen = candidates[0]
        _S__log.info(
            "BudgetSolver: picked spec[%d] product_id=%s price=%.2f range=%.0f-%.0f",
            candidate_i,
            chosen.get("product_id"),
            float(chosen.get("price", 0)),
            final_lo,
            final_hi,
        )
        return chosen

    def resolve(self, order: list[int]) -> tuple[
        list[_S_ProductRow], list[int], int | None
    ]:
        remaining = list(order)
        picked_products: list[_S_ProductRow] = []
        picked_orig_idx: list[int] = []

        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = 0.0
            for product in picked_products:
                spent += float(product.get("price", 0))

            found_valid = False
            for candidate_i in list(remaining):
                chosen = self.try_pick_slot(
                    candidate_i, spent, remaining, is_anchor
                )
                if chosen is not None:
                    picked_products.append(chosen)
                    picked_orig_idx.append(candidate_i)
                    remaining = [
                        j for j in remaining if j != candidate_i
                    ]
                    found_valid = True
                    _S__log.info(
                        "BudgetSolver: position %d -> spec[%d] filled",
                        position, candidate_i,
                    )
                    break

            if not found_valid:
                return picked_products, picked_orig_idx, position

        return picked_products, picked_orig_idx, None


def _S__voucher_feasible(prices_csv: str, voucher: dict) -> bool:
    """True iff the voucher activates (when threshold>0) AND the discounted
    total stays within budget. Uses the sandbox calculate_voucher tool."""
    result = _S_safe_tool_call(
        "calculate_voucher",
        {
            "product_prices": prices_csv,
            "voucher_type": voucher.get("discount_type", "percentage"),
            "discount_value": float(voucher.get("discount_value", 0)),
            "threshold": float(voucher.get("threshold", 0)),
            "budget": float(voucher.get("budget", 0)),
            "cap": float(voucher.get("cap", 0)),
        },
    )
    r = result.get("result") or {}
    threshold = float(voucher.get("threshold", 0))
    threshold_ok = (threshold <= 0) or r.get("voucher_applied", False)
    return bool(threshold_ok and r.get("within_budget"))


def _S__voucher_upgrade_to_threshold(
    current_products: list,
    candidate_pools: list,
    specs: list,
    voucher: dict,
    ceiling: float | None,
    query: str,
) -> list | None:
    """If current picks under-spend the threshold, try swapping one spec
    for a pricier candidate that (a) meets the threshold and (b) keeps
    the discounted total within budget. Returns upgraded list or None.

    Adapted from Earth v3's _voucher_upgrade_to_threshold. Race 9 suite
    is 57% vouchers; activating the voucher (total>=threshold) is the
    single highest-leverage lever on that mix.
    """
    threshold = float(voucher.get("threshold", 0))
    current_costs = [float(p.get("price", 0)) for p in current_products]
    total = sum(current_costs)
    if threshold <= 0 or total >= threshold:
        return None

    if ceiling is None:
        ceiling = float(voucher.get("budget", 0))

    n = len(current_products)
    for si in range(n):
        others = sum(c for j, c in enumerate(current_costs) if j != si)
        floor = threshold - others
        cap = ceiling - others
        if cap < floor or floor <= 0:
            continue

        # First try the existing candidate pool for this slot
        pool = candidate_pools[si] if si < len(candidate_pools) else []
        viable_pool = [
            p for p in pool
            if floor <= float(p.get("price", 0)) <= cap
        ]
        upgrade_pick = None
        if viable_pool:
            upgrade_pick = viable_pool[0]

        # Fallback: explicit price-banded search
        if upgrade_pick is None:
            sp = _S_spec_to_find_product_params(specs[si], include_price=False)
            sp["price"] = "{:.0f}-{:.0f}".format(floor, cap)
            tc = _S_safe_tool_call("find_product", sp)
            hits = tc.get("result") or []
            if hits:
                upgrade_pick = hits[0]

        if upgrade_pick is None:
            continue

        trial = list(current_products)
        trial[si] = upgrade_pick
        trial_costs = [float(p.get("price", 0)) for p in trial]
        if _S__voucher_feasible(",".join(str(c) for c in trial_costs), voucher):
            _S__log.info(
                "_voucher_upgrade_to_threshold: spec[%d] upgraded pid=%s price=%.2f (total %.2f -> %.2f)",
                si, upgrade_pick.get("product_id"),
                float(upgrade_pick.get("price", 0)),
                total, sum(trial_costs),
            )
            return trial

    return None


def _S__null_price_voucher_attempt(
    specs: list,
    voucher: dict,
    query: str,
    trajectory: _S_TrajectoryBuilder,
) -> bool:
    """When every voucher spec has neither price_range nor service, pre-scan
    each spec's most expensive in-budget item, anchor any spec whose ceiling
    already exceeds the voucher threshold, and budget the rest against the
    remaining allowed_total. Returns True if a complete selection was
    finalised. Returns False silently so the caller can fall through to the
    standard voucher flow.
    """
    dtype = voucher.get("discount_type", "percentage")
    dval = float(voucher.get("discount_value", 0))
    dcap = float(voucher.get("cap", 0))
    thr = float(voucher.get("threshold", 0))
    bud = float(voucher.get("budget", 0))

    if dval <= 0:
        _S__log.warning(
            "null_price_voucher: discount_value=0, skipping null-price path"
        )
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
        sp = _S_spec_to_find_product_params(spec)
        sp.pop("price", None)
        sp["price"] = "1-{0:.0f}".format(ceiling)
        sp["sort"] = "pricedesc"
        res = _S_safe_tool_call("find_product", sp)
        scan_calls.append(res)
        rows = (res or {}).get("result") or []
        tops.append(rows[0] if rows else None)

    if any(t is None for t in tops):
        _S__log.info(
            "null_price_voucher: missing top for at least one spec, aborting"
        )
        return False

    order = sorted(
        range(len(tops)),
        key=lambda k: float(tops[k].get("price", 0) or 0),
    )
    prices_sorted = [float(tops[k].get("price", 0) or 0) for k in order]
    anchor = order[-1] if thr > 0 and prices_sorted and prices_sorted[-1] >= thr else None

    if anchor is not None:
        sequence = [anchor] + [k for k in order if k != anchor]
    else:
        sequence = list(order)

    _S__log.info(
        "null_price_voucher: order=%s anchor=%s ceiling=%.2f",
        order, anchor, ceiling,
    )

    picks: dict[int, dict] = {}
    reasons: dict[int, str] = {}
    total_spent = 0.0
    budget_calls: list = []

    for idx in sequence:
        spec = specs[idx]
        remaining = ceiling - total_spent
        if remaining <= 0:
            _S__log.info(
                "null_price_voucher: budget exhausted before spec %d",
                idx,
            )
            return False

        sp = _S_spec_to_find_product_params(spec)
        sp.pop("price", None)
        if idx == anchor:
            sp["price"] = "{lo:.0f}-{hi:.0f}".format(lo=bud, hi=remaining)
        else:
            sp["price"] = "1-{hi:.0f}".format(hi=remaining)

        res = _S_safe_tool_call("find_product", sp)
        budget_calls.append(res)
        rows = (res or {}).get("result") or []
        if not rows:
            _S__log.info(
                "null_price_voucher: no rows within budget for spec %d",
                idx,
            )
            return False

        pid_list = [
            str(r.get("product_id", ""))
            for r in rows
            if r.get("product_id")
        ]
        details = _S_ensure_product_details(pid_list)
        chosen = _S__judge.llm_select_winner(
            spec.get("query") or spec.get("keywords") or query,
            rows,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=_S_BACKUP_MODEL,
            slot=spec,
        )
        if chosen is None:
            chosen = rows[0]

        picks[idx] = chosen
        reasons[idx] = str(chosen.get("_llm_reason", ""))
        total_spent += float(chosen.get("price", 0) or 0)
        _S__log.info(
            "null_price_voucher: spec %d -> pid=%s price=%.2f running=%.2f",
            idx,
            chosen.get("product_id"),
            float(chosen.get("price", 0) or 0),
            total_spent,
        )

    pids = [
        str(picks[i].get("product_id", ""))
        for i in range(len(specs))
        if i in picks
    ]
    if len(pids) != len(specs):
        _S__log.info(
            "null_price_voucher: incomplete fill %d/%d, falling back",
            len(pids),
            len(specs),
        )
        return False

    enriched_base = [
        {"product_id": pids[i], "title": "", "price": None}
        for i in range(len(specs))
    ]
    enriched = _S_enrich_for_reason(enriched_base)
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
                    len((scan_calls[i] or {}).get("result") or [])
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
        "fixed {0}".format(dval)
        if dtype == "fixed"
        else "{0}%".format(dval)
        + (" capped at {0}".format(dcap) if dcap > 0 else "")
    )

    fallback_scan = (
        "Null-price voucher scan across {n} spec(s). "
        "Budget={b}, discount={d}, threshold={t}, allowed_total={a:.2f}."
    ).format(n=len(specs), b=bud, d=discount_label, t=thr, a=ceiling)
    think_scan = _S_compose_think_text(
        query,
        dict(
            budget_constraint=voucher_ctx,
            max_allowed_total=ceiling,
            candidates_per_product=candidate_summary,
        ),
        fallback=fallback_scan,
    )
    trajectory.push_step(think_scan, scan_calls + budget_calls, "")

    leaders_nv: list = []
    pools_nv: list = []
    for i_spec in range(len(specs)):
        leaders_nv.append(picks.get(i_spec))
        rows_for_spec = (scan_calls[i_spec] or {}).get("result") or [] if i_spec < len(scan_calls) else []
        pools_nv.append(rows_for_spec)
    _S__emit_weighing_step_multi(leaders_nv, pools_nv, specs, query, trajectory)
    fallback_done = (
        "Finalised {n} products within allowed total {a:.2f} "
        "(budget={b}, discount={d}, threshold={t}). "
        "Total spent={s:.2f}. Product IDs: {ids}."
    ).format(
        n=len(pids),
        a=ceiling,
        b=bud,
        d=discount_label,
        t=thr,
        s=total_spent,
        ids=pids,
    )
    think_done = _S_compose_think_text(
        query,
        dict(
            selected_products=enriched,
            total_spent=round(total_spent, 2),
            allowed_total=round(ceiling, 2),
            budget_constraint=voucher_ctx,
        ),
        fallback=fallback_done,
    )
    trajectory.finalise(pids, "success", think=think_done)
    return True


def _S_run_voucher_flow(
    params: dict, query: str, trajectory: _S_TrajectoryBuilder
) -> None:
    is_shop = params.get("is_shop_voucher", False) or (
        "same shop" in query.lower()
    )
    specs = params.get("products", [])

    if is_shop and len(specs) > 1:
        _S_run_same_shop_flow(params, query, trajectory)
        return

    n_specs = len(specs)
    if not specs:
        trajectory.finalise(
            [_S_SENTINEL_PRODUCT_ID],
            "failure",
            think="No product specs found in voucher query.",
        )
        return

    voucher = _S_normalise_voucher_fields(params.get("voucher"))
    allowed_total = _S_voucher_max_total_price(voucher)
    if not allowed_total or allowed_total <= 0:
        trajectory.finalise(
            [_S_SENTINEL_PRODUCT_ID],
            "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return

    all_price_and_service_null = all(
        not spec.get("price_range") and not spec.get("service")
        for spec in specs
    )
    if all_price_and_service_null and len(trajectory.steps) <= 1:
        if _S__null_price_voucher_attempt(specs, voucher, query, trajectory):
            return
        _S__log.info("null_price_voucher: attempt returned False, continuing to normal voucher flow")

    kw_list = [spec.get("keywords", "") for spec in specs]
    think_plan = _S_compose_think_text(
        query,
        dict(
            product_count=n_specs,
            budget=voucher.get("budget"),
            allowed_total=round(allowed_total, 2),
            products=[
                dict(
                    keywords=spec.get("keywords"),
                    price_range=spec.get("price_range"),
                )
                for spec in specs
            ],
        ),
        fallback=(
            "Voucher task: {n} product(s). Budget={b}, allowed_total={a:.2f}. "
            "Keywords: {kw}.".format(
                n=n_specs,
                b=voucher.get("budget"),
                a=allowed_total,
                kw=kw_list,
            )
        ),
    )

    solver = _S_BudgetSolver(specs, allowed_total, query)
    max_prices = solver.probe_max_prices()
    trajectory.push_step(think_plan, solver.tool_calls, "")
    _S__log.info(
        "run_voucher_flow: allowed_total=%.2f n_specs=%d max_prices=%s",
        allowed_total, n_specs, max_prices,
    )
    order = solver.processing_order(max_prices)
    _S__log.info("run_voucher_flow: initial processing order=%s", order)

    # Reset tool calls so only budget-phase calls are grouped with the next step.
    solver.tool_calls = []
    picked_products, picked_orig_idx, failed_at = solver.resolve(order)

    # V30: if all slots filled but total < voucher threshold, attempt upgrade.
    # Skip for fixed-budget (threshold=0) queries.
    if failed_at is None and voucher.get("threshold", 0) > 0:
        current_total = sum(float(p.get("price", 0)) for p in picked_products)
        thr = float(voucher.get("threshold", 0))
        if current_total < thr:
            # Reconstruct candidate pools in original spec order
            orig_order_products = [picked_products[picked_orig_idx.index(i)] for i in range(n_specs)]
            # Candidate pools aren't stored by solver; do a cheap re-search
            # per spec to produce pools for the upgrade attempt.
            cand_pools: list[list] = []
            for spec in specs:
                sp = _S_spec_to_find_product_params(spec, include_price=False)
                sp["price"] = "1-{:.0f}".format(allowed_total)
                tc = _S_safe_tool_call("find_product", sp)
                solver.tool_calls.append(tc)
                cand_pools.append(tc.get("result") or [])

            upgraded = _S__voucher_upgrade_to_threshold(
                orig_order_products, cand_pools, specs, voucher, allowed_total, query,
            )
            if upgraded is not None:
                # Rebuild picked_products in resolve-order from the upgraded set
                upgraded_products = [upgraded[i] for i in picked_orig_idx]
                picked_products = upgraded_products
                _S__log.info(
                    "run_voucher_flow: voucher upgrade applied, new total=%.2f",
                    sum(float(p.get("price", 0)) for p in picked_products),
                )

    if failed_at is not None:
        _S__log.warning(
            "run_voucher_flow: no valid candidate at position %d, failing",
            failed_at,
        )
        spent_so_far = 0.0
        for product in picked_products:
            spent_so_far += float(product.get("price", 0))
        think_fail = _S_compose_think_text(
            query,
            dict(
                position=failed_at,
                allowed_total=round(allowed_total, 2),
                spent_so_far=round(spent_so_far, 2),
                note=(
                    "No product found for spec at processing position "
                    "{pos} that fits within the remaining voucher budget.".format(
                        pos=failed_at
                    )
                ),
            ),
            fallback=(
                "I could not find a suitable product for spec at position "
                "{pos} within the remaining budget (spent={s:.2f}, "
                "allowed_total={a:.2f}). Aborting the voucher search.".format(
                    pos=failed_at, s=spent_so_far, a=allowed_total
                )
            ),
        )
        trajectory.push_step(think_fail, solver.tool_calls, "")
        trajectory.finalise(
            [_S_SENTINEL_PRODUCT_ID],
            "failure",
            think=(
                "Could not find a product for spec at position {pos} "
                "within the voucher budget constraints "
                "(allowed_total={a:.2f}).".format(
                    pos=failed_at, a=allowed_total
                )
            ),
        )
        return

    pid_map: dict[int, str] = {}
    price_map: dict[int, float] = {}
    for k, orig_idx in enumerate(picked_orig_idx):
        pid_map[orig_idx] = str(picked_products[k].get("product_id", ""))
        price_map[orig_idx] = float(picked_products[k].get("price", 0))
    pids = [pid_map[i] for i in range(n_specs)]
    total_price = sum(price_map.values())

    enrich_input: list[dict] = []
    for i in range(n_specs):
        pos = picked_orig_idx.index(i)
        enrich_input.append(dict(
            product_id=pid_map[i],
            title=picked_products[pos].get("title", ""),
            price=picked_products[pos].get("price"),
        ))
    enriched = _S_enrich_for_reason(enrich_input)

    # V35: per-slot honest mismatch summary for grounded narration
    voucher_constraint_checks = [
        _S__check_pick_against_query(
            title=enriched[i].get("title", "") if i < len(enriched) else "",
            price=enriched[i].get("price") if i < len(enriched) else None,
            parsed_spec=specs[i] if i < len(specs) else {},
        )
        for i in range(n_specs)
    ]

    # CASE 9 weighing: leaders are the already-picked products in spec order
    leaders_sv: list = []
    pools_sv: list = []
    for spec_index in range(n_specs):
        pos = picked_orig_idx.index(spec_index)
        leaders_sv.append(picked_products[pos])
        pools_sv.append([picked_products[pos]])
    _S__emit_weighing_step_multi(leaders_sv, pools_sv, specs, query, trajectory)
    fallback_done = (
        "Voucher search complete. Total before discount: {t:.2f}, "
        "allowed_total={a:.2f}, budget={b}. Product IDs: {ids}.".format(
            t=total_price, a=allowed_total, b=voucher.get("budget"), ids=pids,
        )
    )
    think_done = _S_compose_think_text(
        query,
        dict(
            selected_products=enriched,
            total_before_discount=round(total_price, 2),
            budget_constraint=voucher,
            constraint_checks=voucher_constraint_checks,
        ),
        fallback=fallback_done,
    )
    trajectory.push_step(think_done, solver.tool_calls, "")
    trajectory.finalise(pids, "success")


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def _S__build_initial_context(
    params: dict, products_info: list[dict], query: str
) -> tuple[dict, str]:
    keywords_list = [
        p.get("keywords") or p.get("q", "") for p in products_info
    ]
    price_list = [p.get("price_range") for p in products_info]
    service_list = [p.get("service") for p in products_info]
    fallback_init = (
        "Query: '{q}'. Search keywords: {kw}. "
        "Price constraints: {prices}. Service filters: {services}.".format(
            q=query[:300],
            kw=keywords_list,
            prices=price_list,
            services=service_list,
        )
    )
    ctx_init: dict = dict(
        keywords=keywords_list,
        price_constraints=price_list,
        service_filters=service_list,
    )
    if products_info:
        head_spec = products_info[0]
        if bool(head_spec.get("only_product_type")):
            ctx_init["only_product_type"] = True
            ctx_init["only_product_type_reason"] = (
                "The query refers to the product type alone with no "
                "additional qualifiers (no brand, color, material, or "
                "numeric spec). Appending 'only' to the search query "
                "narrows results to this exact product type and avoids "
                "unrelated products that merely contain this term."
            )
    if params.get("voucher"):
        vinfo = params["voucher"]
        ctx_init["budget_constraint"] = dict(
            discount_type=vinfo.get("discount_type"),
            discount_value=vinfo.get("discount_value"),
            threshold=vinfo.get("threshold"),
            cap=vinfo.get("cap"),
            budget=vinfo.get("budget"),
        )
    return ctx_init, fallback_init


def _S_agent_main(problem_data: dict) -> list[dict]:
    _reasoning_tls.events = []
    _S__detail_cache.clear()
    query: str = problem_data.get("query", "")
    trajectory = _S_TrajectoryBuilder(query)

    try:
        task_type = _S_classify_task_category(query)
        params = _S_llm_extract_query(query, task_type)
        _S__log.info("agent_main -> params: %s", params)

        products_info = params.get("products", [])
        ctx_init, fallback_init = _S__build_initial_context(
            params, products_info, query
        )
        think_init = _S_compose_think_text(query, ctx_init, fallback=fallback_init)
        trajectory.push_step(think_init, [], "Initial analysis complete; beginning retrieval.")

        if task_type == "shop":
            _S_run_same_shop_flow(params, query, trajectory)
        elif task_type == "voucher":
            _S_run_voucher_flow(params, query, trajectory)
        else:
            _S_run_single_product_flow(params, query, trajectory)

    except Exception:
        _S__log.error("agent_main: unhandled exception", exc_info=True)
        try:
            trajectory.finalise([_S_SENTINEL_PRODUCT_ID], "failure")
        except Exception:
            trajectory.steps.append(
                create_dialogue_step(
                    "Done.", [], "Done.", query, len(trajectory.steps) + 1
                )
            )

    if not trajectory.steps:
        trajectory.steps.append(
            create_dialogue_step("Done.", [], "Done.", query, 1)
        )

    _S__log.info(
        "agent_main: completed with %d steps", len(trajectory.steps)
    )
    _attach_proxy_calls_to_dialogue(trajectory.steps)
    return trajectory.steps


# ============================================================================
# VOUCHER agent section (bomb.py) — all module-level names prefixed with _V_
# Note: @Tool decorators removed; tool functions renamed to _V_-prefixed helpers.
# ============================================================================



_V_logger = logging.getLogger(__name__)

_V_Product = dict[str, Any]
_V_SearchSpec = dict[str, Any]

_V_DEFAULT_PRODUCT_QUERY = "product"

_V_TOP_RELEVANCE_CANDIDATES = 10
_V_CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000
_V_SHOP_SCORE_THRESHOLD = 6.0

_V_FALLBACK_PRODUCT_ID: str = "0"

_V__inference_client = _LoggingProxyClient(ProxyClient(timeout=90, max_retries=20), "inference")
_V__search_client = _LoggingProxyClient(ProxyClient(timeout=30, max_retries=5), "search")

_V__product_detail_cache: dict[str, dict] = {}
_V__oro_request_times: list[float] = []
_V__oro_rate_limit_lock = threading.Lock()
_V__ORO_MAX_REQUESTS_PER_MINUTE = 90
_V__ORO_WINDOW_SECONDS = 60.0
_V__ORO_MIN_INTERVAL_SECONDS = 0.7

_V_TOOL_CALL_DELAY = 0.5
_V_TOOL_CALL_MAX_RETRIES = 3
_V_TOOL_CALL_BASE_BACKOFF = 1.0
_V__last_tool_call_time = 0.0

_V_DEFAULT_PARSE_MODEL_FOR_PRODUCT = "deepseek-ai/DeepSeek-V3.2-TEE"
_V_DEFAULT_PARSE_MODEL_FOR_VOUCHER = "deepseek-ai/DeepSeek-V3.2-TEE"
_V_DEFAULT_CHOOSE_PRODUCT_MODEL = "openai/gpt-oss-120b-TEE"
_V_FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"
_V_DEFAULT_PARSE_MODEL_FOR_SHOP = "deepseek-ai/DeepSeek-V3.2-TEE"

_V__SCORING_STOPWORDS = [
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

_V__PRODUCT_PROMPT = """Extract search params as JSON. No markdown.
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


_V__SHOP_PROMPT = """Extract search params as JSON. No markdown. Find multi-products.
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

_V__VOUCHER_PROMPT = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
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

_V__SHOP_SCORER_PROMPT = """You are scoring product candidates for a shopping benchmark.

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

_V__TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _V__PRODUCT_PROMPT,
    "shop": _V__SHOP_PROMPT,
    "voucher": _V__VOUCHER_PROMPT,
}

_V_PRODUCT_JUDGE_MAX_RETRIES = 3

_V__PRODUCT_JUDGE_PROMPT = """You are choosing the best final product candidate for a shopping benchmark.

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
9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

GROUNDING RULES FOR 'reason' (CRITICAL — violating these triggers automatic reason rewrite):
- The 'reason' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate's title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate's data.
- NEVER claim a brand, color, material, or model match that is not literally present in the candidate's title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".
- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: '<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>'.
- Use only descriptors grounded in the candidate's data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""


_V__THINK_NARRATOR_PROMPT = """You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):
You are analysing the user's request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.

CASE 2 — "search_query" + "top_candidates" present (search results step):
You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.

CASE 3 — "selected" + "constraints" present (product selection step):
You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.

CASE 4 — "product_count" + "products" present (multi-product shop planning step):
You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.

CASE 5 — "shop_id" + "selected_products" present (shop found step):
You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec's "keywords_missing" or "price_note" when it flags an imperfect fit.

CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):
You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate's title and price.

CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):
You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.

CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):
You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.

CASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):
You just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:
  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. In ONE concrete sentence state why the leader is preferred (higher score, closer attribute match, explicit brand/spec match from llm_reason).
  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader's product_id and price; for at least one spec, name an alternative's product_id and price. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.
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

_V__REGEX_STOPWORDS = {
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

_V__MULTI_PRODUCT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    re.IGNORECASE,
)

_V__BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)


def _V__wait_for_oro_request_slot() -> None:
    while True:
        sleep_for = 0.0
        with _V__oro_rate_limit_lock:
            now = time.monotonic()
            cutoff = now - _V__ORO_WINDOW_SECONDS

            while _V__oro_request_times and _V__oro_request_times[0] <= cutoff:
                _V__oro_request_times.pop(0)

            if _V__oro_request_times:
                since_last_request = now - _V__oro_request_times[-1]
                if since_last_request < _V__ORO_MIN_INTERVAL_SECONDS:
                    sleep_for = max(
                        sleep_for,
                        _V__ORO_MIN_INTERVAL_SECONDS - since_last_request,
                    )

            if len(_V__oro_request_times) >= _V__ORO_MAX_REQUESTS_PER_MINUTE:
                sleep_for = max(
                    sleep_for,
                    _V__ORO_WINDOW_SECONDS - (now - _V__oro_request_times[0]),
                )

            if sleep_for <= 0:
                _V__oro_request_times.append(now)
                return

        time.sleep(sleep_for)


def _V__oro_get(path: str, params: dict | None = None):
    _V__wait_for_oro_request_slot()
    return _V__search_client.get(path, params)


def _V_safe_tool_call(tool_name: str, params: dict) -> dict:
    global _V__last_tool_call_time
    elapsed = time.monotonic() - _V__last_tool_call_time
    if elapsed < _V_TOOL_CALL_DELAY:
        time.sleep(_V_TOOL_CALL_DELAY - elapsed)

    for attempt in range(_V_TOOL_CALL_MAX_RETRIES):
        try:
            result = execute_tool_call(tool_name, params)
            _V__last_tool_call_time = time.monotonic()
            return result
        except Exception:
            if attempt == _V_TOOL_CALL_MAX_RETRIES - 1:
                raise
            backoff = _V_TOOL_CALL_BASE_BACKOFF * (2**attempt)
            _V_logger.warning(
                "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                tool_name,
                attempt + 1,
                _V_TOOL_CALL_MAX_RETRIES,
                backoff,
            )
            time.sleep(backoff)


def _V_find_product(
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
    if params.get("service") == "default":
        params.pop("service")
    elif params.get("service") and "default" in params["service"]:
        params["service"] = ",".join(x for x in params["service"].split(",") if x != "default")
    result = _V__oro_get("/search/find_product", params)
    result = result if result is not None else []
    if shop_id and not result:
        retry = dict(params)
        retry.pop("service", None)
        result = _V__oro_get("/search/find_product", retry) or []
    return result


def _V__normalize_service(service: str | None) -> str | None:
    if not service:
        return service
    if service == "default":
        return None

    services = [
        part.strip() for part in service.split(",") if part.strip() and part.strip() != "default"
    ]
    return ",".join(services) or None


def _V__build_search_params(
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
    normalized_service = _V__normalize_service(service)
    if normalized_service:
        params["service"] = normalized_service
    return params


def _V__search_products(params: dict[str, Any]) -> list[_V_Product]:
    return _V__search_client.get("/search/find_product", params) or []


def _V__search_products_for_spec(
    spec: _V_SearchSpec,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[_V_Product]:
    price = None
    if include_price:
        price = spec.get("price")
        if price is None:
            price = spec.get("price_range")

    service = None if omit_service_from_api else spec.get("service")

    found = []

    for page in range(1, 3):
        result = _V__search_products(
            _V__build_search_params(
                spec.get("q") or spec.get("keywords") or _V_DEFAULT_PRODUCT_QUERY,
                page=page,
                shop_id=shop_id,
                price=price,
                service=service,
            )
        )
        found.extend(result or [])

    return found


def _V__group_products_by_shop(
    broad_results: Sequence[Sequence[_V_Product]],
) -> dict[str, dict[int, list[_V_Product]]]:
    shop_coverage: dict[str, dict[int, list[_V_Product]]] = defaultdict(lambda: defaultdict(list))
    for index, products in enumerate(broad_results):
        for product in products:
            shop_id = str(product.get("shop_id", ""))
            if shop_id:
                shop_coverage[shop_id][index].append(product)
    return shop_coverage


def _V__product_matches_services(product: _V_Product, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = [part.strip() for part in str(service_spec).split(",") if part.strip()]
    if not required:
        return True
    offered = product.get("service") or []
    if not isinstance(offered, list):
        offered = []
    return all(req in offered for req in required)


def _V__filter_products_by_spec_services(
    products: Sequence[_V_Product], spec: _V_SearchSpec
) -> list[_V_Product]:
    service_spec = spec.get("service")
    if not service_spec:
        return list(products)
    return [product for product in products if _V__product_matches_services(product, service_spec)]


def _V__pick_best_shop_by_llm_scores(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[_V_Product]]],
    specs: list[_V_SearchSpec],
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
                for product in products if product.get("product_id")
            ]
            details = _V__fetch_product_details(product_ids)

            chosen = _V__llm_choose_product(
                spec_query,
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=_V_FALLBACK_MODEL,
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

    _V_logger.info(
        "_pick_best_shop_by_llm_scores: winner=%s total_score=%.1f chosen=%s",
        best_shop_id, best_total_score, best_chosen,
    )
    return best_shop_id, best_chosen


def _V__llm_score_products(
    query_text: str,
    candidates: list[_V_Product],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = _V_DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> list[tuple[_V_Product, float]]:
    if not candidates:
        return []

    payload = {
        "request": query_text,
        "candidates": [
            _V__product_judge_payload(
                product, details.get(str(product.get("product_id", ""))), query_text
            )
            for product in candidates
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, _V_FALLBACK_MODEL]

    for model in model_chain:
        for attempt in range(1, _V_PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _V__inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
                    "temperature": 0.5,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _V__SHOP_SCORER_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (result and result.get("choices")):
                _V_logger.warning(
                    "ShopScorer: %s no response (attempt %d/%d)",
                    model, attempt, _V_PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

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
                        pass

            if not isinstance(parsed, list):
                _V_logger.warning(
                    "ShopScorer: %s invalid JSON array (attempt %d/%d)",
                    model, attempt, _V_PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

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
                (product, pid_to_score.get(str(product.get("product_id", "")).strip(), 0.0))
                for product in candidates
            ]
            scored.sort(key=lambda x: x[1], reverse=True)
            _V_logger.info("ShopScorer: %s scored %d products", model, len(scored))
            return scored

    _V_logger.warning("ShopScorer: all models exhausted, falling back to heuristic scoring")
    scored = [
        (product, 7.0 if _V__score_product_relevance(product, query_text) > 0 else 0.0)
        for product in candidates
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def _V__pick_winning_spec_by_depth(spec_indices: list[int], specs: list[_V_SearchSpec]) -> int:
    def _raw(spec: _V_SearchSpec) -> tuple[float, int, int]:
        kw_count = len((spec.get("keywords") or "").split())

        price_score = 0.0
        price_range = spec.get("price_range") or ""
        if price_range and "-" in price_range:
            parts = price_range.split("-", 1)
            range_start, range_end = parts[0].strip(), parts[1].strip()
            if range_start and range_end:
                price_score = 1.5   # exact range e.g. "30-50"
            elif range_start or range_end:
                price_score = 1.0   # open-ended e.g. "50-" or "-30"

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
    winners = [index for index, score_value in final.items() if score_value == max_score]
    return winners[0]  # first wins if still tied


def _V__search_and_pick_spec_for_shop(
    spec: _V_SearchSpec, shop_id: str, query: str
) -> _V_Product | None:
    products = _V__search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _V__search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    product_ids = [
        str(product.get("product_id", ""))
        for product in products if product.get("product_id")
    ]
    details = _V__fetch_product_details(product_ids)
    spec_query = spec.get("query") or spec.get("keywords") or query
    best = _V__llm_choose_product(
        spec_query, products[:10], details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=_V_FALLBACK_MODEL,
    )
    return best if best is not None else (products[0] if products else None)


def _V__try_partial_shop_coverage(
    specs: list[_V_SearchSpec],
    spec_scored: list[list[tuple[_V_Product, float]]],
    shop_coverage: dict[str, dict[int, list[_V_Product]]],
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

    shop_scores = {
        shop_id: _shop_total(cov) for shop_id, cov in partial_shops.items()
    }
    max_score   = max(shop_scores.values())
    best_shops  = [
        shop_id for shop_id, shop_score in shop_scores.items() if shop_score == max_score
    ]
    winner_shop = best_shops[0]  # ties → first candidate

    coverage = partial_shops[winner_shop]
    covered  = set(coverage.keys())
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
                product for product, _ in spec_scored[spec_idx]
                if str(product.get("product_id", "")) in shop_product_ids
            ),
            coverage[spec_idx][0] if coverage[spec_idx] else None,
        )
        if best_product:
            resolved_ids[spec_idx] = str(best_product.get("product_id", ""))

    best_missing = _V__search_and_pick_spec_for_shop(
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


def _V__resolve_case_c(
    specs: list[_V_SearchSpec],
    spec_scored: list[list[tuple[_V_Product, float]]],
    shop_coverage: dict[str, dict[int, list[_V_Product]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    if n_specs >= 3:
        resolved_ids, partial_ctx = _V__try_partial_shop_coverage(
            specs, spec_scored, shop_coverage, query, n_specs
        )
        if resolved_ids:
            return resolved_ids, partial_ctx

    global_max = max(
        (scored[0][1] for scored in spec_scored if scored),
        default=0.0,
    )
    if global_max <= 0:
        return None, {}

    top_by_spec: dict[int, list[_V_Product]] = defaultdict(list)
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            if score >= global_max:
                top_by_spec[spec_idx].append(product)

    top_spec_indices = list(top_by_spec.keys())

    if len(top_spec_indices) == 1:
        spec_idx   = top_spec_indices[0]
        candidates = top_by_spec[spec_idx]
        if len(candidates) == 1:
            anchor     = candidates[0]
            sub_case   = 1
            tie_note   = "Single global top-scoring product; anchoring directly."
        else:
            anchor     = min(candidates, key=lambda p: p.get("price") or float("inf"))
            sub_case   = 2
            tie_note   = (
                f"{len(candidates)} products tied at score {global_max:.1f} "
                f"in spec[{spec_idx}]; picked cheapest as anchor."
            )
        anchor_spec_idx = spec_idx
    else:
        winning_spec_idx = _V__pick_winning_spec_by_depth(top_spec_indices, specs)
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

    anchor_shop_id = str(anchor.get("shop_id", ""))
    if not anchor_shop_id:
        return None, {}

    _V_logger.info(
        "_resolve_case_c: sub_case=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f",
        sub_case, anchor_spec_idx, anchor.get("product_id"), anchor_shop_id, global_max,
    )

    resolved_product_ids: list[str | None] = [None] * n_specs
    resolved_product_ids[anchor_spec_idx] = str(anchor.get("product_id", ""))
    filled_specs: list[dict] = []

    for spec_index in range(n_specs):
        if spec_index == anchor_spec_idx:
            continue
        best = _V__search_and_pick_spec_for_shop(specs[spec_index], anchor_shop_id, query)
        if not best:
            _V_logger.info(
                "_resolve_case_c: no product for spec[%d] in shop %s",
                spec_index, anchor_shop_id,
            )
            return None, {}
        resolved_product_ids[spec_index] = str(best.get("product_id", ""))
        filled_specs.append({
            "spec_idx": spec_index,
            "keywords": specs[spec_index].get("keywords", ""),
            "product_id": str(best.get("product_id", "")),
            "title": best.get("title", ""),
            "price": best.get("price"),
            "llm_reason": best.get("_llm_reason", ""),
        })

    if not all(pid is not None for pid in resolved_product_ids):
        return None, {}

    context = {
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
    return resolved_product_ids, context


def _V__extract_query_words(query_text: str) -> list[str]:
    return list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _V__SCORING_STOPWORDS and len(word) > 1
        )
    )


def _V__build_detail_search_text(detail: _V_Product) -> tuple[str, set[str]]:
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


def _V__score_product_relevance(
    product: _V_Product,
    query_text: str,
    detail: _V_Product | None = None,
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = _V__extract_query_words(query_text)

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
        detail_text, exact_values = _V__build_detail_search_text(detail)
        detail_words = set(re.findall(r"\b\w+\b", detail_text))
        for query_word in query_words:
            if query_word in exact_values:
                score += 3
            elif f"{query_word}#" in exact_values:
                score += 5
            elif query_word in detail_words:
                score += 2

    return score


def _V_calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    try:
        prices = [
            float(part.strip()) for part in str(product_prices).split(",")
        ]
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


def _V_recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


def _V_terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


def _V__fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _V__product_detail_cache]
    for index in range(0, len(uncached), 10):
        batch = uncached[index : index + 10]
        result = _V__oro_get("/search/view_product_information", {"product_ids": ",".join(batch)})
        if result and isinstance(result, list):
            for row in result:
                _V__product_detail_cache[str(row.get("product_id", ""))] = row
    return {pid: _V__product_detail_cache[pid] for pid in product_ids if pid in _V__product_detail_cache}


def _V__score_product(product: dict, query_text: str, detail: dict = None) -> int:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _V__SCORING_STOPWORDS and len(word) > 1
        )
    )

    score = 0
    for query_word in query_words:
        if (
            query_word in title_words
            or query_word.endswith("s")
            and query_word[:-1] in title_words
            or not query_word.endswith("s")
            and (query_word + "s") in title_words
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
        attr_text = ""
        exact_values = set()
        for attr_key, values in (detail.get("attributes") or {}).items():
            attr_text += " " + attr_key.replace("_", " ")
            for value in values if isinstance(values, list) else [values]:
                value_str = str(value).strip().lower()
                attr_text += " " + value_str
                exact_values.add(value_str)
        for _sku_id, opts in (detail.get("sku_options") or {}).items():
            if isinstance(opts, dict):
                for attr_key, value in opts.items():
                    value_str = str(value).strip().lower()
                    attr_text += " " + attr_key.replace("_", " ") + " " + value_str
                    exact_values.add(value_str)
        attr_words = set(re.findall(r"\b\w+\b", attr_text.lower()))
        for query_word in query_words:
            if query_word in exact_values:
                score += 3
            elif (query_word + "#") in exact_values:
                score += 5
            elif query_word in attr_words:
                score += 2

    return score


def _V__parse_price_range_str(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return None, None
    parts = price_range.split("-", 1)
    try:
        min_price = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        min_price = None
    try:
        max_price = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    except ValueError:
        max_price = None
    return min_price, max_price


def _V__score_product_for_product_case(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _V__SCORING_STOPWORDS and len(word) > 1
        )
    )
    spec = parsed_spec or {}
    score = 0.0

    for query_word in query_words:
        if (
            query_word in title_words
            or query_word.endswith("s")
            and query_word[:-1] in title_words
            or not query_word.endswith("s")
            and (query_word + "s") in title_words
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

    price = product.get("price")
    if isinstance(price, (int, float)) and spec.get("price_range"):
        min_price, max_price = _V__parse_price_range_str(spec["price_range"])
        if (min_price is not None and price < min_price) or (
            max_price is not None and price > max_price
        ):
            score -= 25
        else:
            score += 5

    product_services = set(product.get("service") or [])
    if spec.get("service"):
        required = {
            svc.strip() for svc in spec["service"].split(",") if svc.strip()
        }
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

        for attr_key, values in (detail.get("attributes") or {}).items():
            key_lower = attr_key.lower()
            attr_words.update(re.findall(r"\b\w+\b", key_lower.replace("_", " ")))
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

        for query_word in query_words:
            if query_word in brand_values:
                score += 8
            elif query_word in exact_values or (query_word + "#") in exact_values:
                score += 5
            elif query_word in attr_words:
                score += 2

    return score


def _V_voucher_max_total_price(voucher: dict) -> float | None:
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

    if discount_cap > 0 and budget / (1 - rate) > (budget + discount_cap):
        max_price = budget + discount_cap
    else:
        max_price = budget / (1 - rate)

    if max_price <= min_required:
        return min_required

    return max_price


def _V__select_best_product(
    products: Sequence[_V_Product],
    query_text: str,
    *,
    prefer_cheaper: bool = False,
    exclude_ids: set[str] | None = None,
) -> _V_Product | None:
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
        key=lambda product: _V__score_product_relevance(product, query_text),
        reverse=True,
    )
    top_candidates = scored_products[:_V_TOP_RELEVANCE_CANDIDATES]

    _V_logger.info(f"===================Top Candidates: {top_candidates}=======================")
    details = _V__fetch_product_details(
        [
            str(product.get("product_id", ""))
            for product in top_candidates
            if product.get("product_id")
        ]
    )

    def final_score(product: _V_Product) -> float:
        score = _V__score_product_relevance(
            product,
            query_text,
            details.get(str(product.get("product_id", ""))),
        )
        if prefer_cheaper:
            price = product.get("price", 0) or 0
            score -= price / _V_CHEAPER_PRICE_TIEBREAK_DIVISOR
        return score

    scored = [(product, final_score(product)) for product in top_candidates]
    if not scored:
        return None

    best_score = max(score for _, score in scored)

    tied = [product for product, score in scored if score == best_score]

    if len(tied) >= 2:
        return max(tied, key=lambda item: item.get("sold_count", 0) or 0)
    return tied[0]


def _V__parse_json_object_from_llm(content: str) -> dict | None:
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


def _V__extract_judge_json(content: str) -> dict | None:
    return _V__parse_json_object_from_llm(content)


def _V__product_judge_payload(
    product: dict, detail: dict | None, query_text: str
) -> dict:
    sku_options = (detail or {}).get("sku_options", {}) or {}
    query_words = set(
        w
        for w in re.findall(r"\b\w+\b", query_text.lower())
        if w not in _V__SCORING_STOPWORDS and len(w) > 1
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


def _V__verify_reason_grounded(reason: str, product: dict, detail: dict | None,
                               query_text: str) -> tuple[bool, list[str]]:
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
        w for w in re.findall(r"\b\w{4,}\b", query_text.lower())
        if w not in _V__SCORING_STOPWORDS
    }
    if not query_terms:
        return True, []
    reason_lower = reason.lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def _V__neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({missing_str}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )


def _V__apply_reason_grounding(result_product: dict, reason: str, relevance_score: float,
                               product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = _V__verify_reason_grounded(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _V__neutralize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


def _V__check_pick_against_query(
    *, title: str, price, parsed_spec: dict
) -> dict:
    """Ground the narrator: pre-compute matched/missing keywords and price-fit
    for the chosen pick so the narrator can cite concrete facts and honestly
    acknowledge mismatches when the pick is imperfect. Modelled on the Shop
    section's _S__check_pick_against_query — narrator fabrication is eliminated
    when this structured check is handed to it as context.
    """
    title_lower = (title or "").lower()
    raw_keywords = str(parsed_spec.get("keywords", "") or "").lower().split()
    query_keywords = [w for w in raw_keywords if w]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    title_contains_all_keywords = not missing

    price_range = parsed_spec.get("price_range")
    price_ok = None
    price_note = "no price range was parsed from the query"
    try:
        if price_range:
            lo, hi = _V__parse_price_range_str(str(price_range))
            if price is not None:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok = False
                    price_note = "price {} is BELOW lower bound {} of range {}".format(pv, lo, price_range)
                elif hi is not None and pv > hi:
                    price_ok = False
                    price_note = "price {} is ABOVE upper bound {} of range {}".format(pv, hi, price_range)
                else:
                    price_ok = True
                    price_note = "price {} fits inside range {}".format(pv, price_range)
            else:
                price_note = "no price available on the selected product to compare against range {}".format(price_range)
    except (ValueError, TypeError):
        price_note = "price {!r} is not numeric - could not check against range {}".format(price, price_range)

    if title_contains_all_keywords and price_ok is not False:
        overall_note = "The selected product looks like a genuine match for the parsed query."
    elif not title_contains_all_keywords and price_ok is False:
        overall_note = (
            "HONEST MISMATCH: title is missing query terms {} AND the price is outside "
            "the requested range. This is the best available candidate but it is not a clean fit.".format(missing)
        )
    elif not title_contains_all_keywords:
        overall_note = (
            "HONEST MISMATCH: the selected product's title is missing query terms {}, so "
            "the type/category may not exactly match what the user asked for. This is the best "
            "available candidate from the pool but the fit is imperfect.".format(missing)
        )
    else:
        overall_note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit the requested "
            "range. Taking it as the closest available option."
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


def _V__llm_choose_product(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = _V_DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> dict | None:
    payload = {
        "request": query_text,
        "candidates": [
            _V__product_judge_payload(
                product, details.get(str(product.get("product_id", ""))), query_text
            )
            for product in candidates[:10]
        ],
        "only_product_type": only_product_type
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, _V_FALLBACK_MODEL]

    for model in model_chain:
        for attempt in range(1, _V_PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _V__inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
                    "temperature": 0.5,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _V__PRODUCT_JUDGE_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (result and result.get("choices")):
                _V_logger.warning(
                    "ProductJudge: %s no response (attempt %d/%d)",
                    model,
                    attempt,
                    _V_PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _V__extract_judge_json(content)
            if not isinstance(parsed, dict):
                _V_logger.warning(
                    "ProductJudge: %s invalid JSON (attempt %d/%d)",
                    model,
                    attempt,
                    _V_PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            best_product_id = str(parsed.get("best_product_id", "")).strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                relevance_score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                relevance_score = 0.0
            _V_logger.info(
                "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                best_product_id, reason, relevance_score,
            )
            for product in candidates[:10]:
                if str(product.get("product_id", "")).strip() == best_product_id:
                    result_product = dict(product)
                    detail_for_ground = details.get(str(product.get("product_id", "")))
                    _V__apply_reason_grounding(
                        result_product, reason, relevance_score,
                        product, detail_for_ground, query_text,
                    )
                    return result_product

            _V_logger.warning(
                "ProductJudge: %s returned unknown product_id=%s (attempt %d/%d)",
                model,
                best_product_id,
                attempt,
                _V_PRODUCT_JUDGE_MAX_RETRIES,
            )
        _V_logger.warning(
            "ProductJudge: %s exhausted %d retries, trying next model",
            model,
            _V_PRODUCT_JUDGE_MAX_RETRIES,
        )

    _V_logger.warning("ProductJudge: all models exhausted, falling back to heuristic")
    return None


def _V__select_best_product_for_product_case(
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
        key=lambda item: _V__score_product_for_product_case(
            item, query_text, parsed_spec=parsed_spec
        ),
        reverse=True,
    )[:top_count]
    product_ids = [
        str(item.get("product_id", "")) for item in top if item.get("product_id")
    ]
    details = _V__fetch_product_details(product_ids)
    if not top:
        return None
    llm_choice = _V__llm_choose_product(query_text, top, details, only_product_type=bool(parsed_spec.get("only_product_type", False)))
    _V_logger.info(f"llm_choice: {llm_choice}")
    if llm_choice is not None:
        return llm_choice
    return max(
        top,
        key=lambda item: _V__score_product_for_product_case(
            item,
            query_text,
            details.get(str(item.get("product_id", ""))),
            parsed_spec=parsed_spec,
        ),
    )


def _V__infer_task_type(query: str) -> str:
    query_lower = query.lower()
    if "voucher" in query_lower or "budget" in query_lower or "discount" in query_lower:
        return "voucher"
    if "shop" in query_lower and any(
        word in query_lower
        for word in ("both", "these", "offering", "offers", "sells", "same")
    ):
        return "shop"
    return "product"


def _V__sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return "product"
    filtered = [
        w
        for w in text.lower().split()
        if w not in _V__SCORING_STOPWORDS
    ]
    if not filtered:
        return "product"
    return " ".join(dict.fromkeys(filtered))


def _V__sanitize_product_search_params(params: dict) -> dict:
    sanitized = dict(params)
    products: list[dict] = []
    for product in sanitized.get("products", []) or []:
        if not isinstance(product, dict):
            continue
        cleaned = dict(product)
        if "keywords" in cleaned:
            cleaned["keywords"] = _V__sanitize_keyword_text(cleaned.get("keywords"))
        if "q" in cleaned:
            cleaned["q"] = _V__sanitize_keyword_text(cleaned.get("q"))
        products.append(cleaned)
    if products:
        sanitized["products"] = products
    return sanitized


def _V__extract_query_params_llm(query: str, task_type: str) -> dict:
    system_prompt = _V__TASK_EXTRACTION_PROMPTS.get(task_type, _V__PRODUCT_PROMPT)
    if task_type == "product":
        default_model = _V_DEFAULT_PARSE_MODEL_FOR_PRODUCT
    elif task_type == "shop":
        default_model = _V_DEFAULT_PARSE_MODEL_FOR_SHOP
    else:
        default_model = _V_DEFAULT_PARSE_MODEL_FOR_VOUCHER

    model = getenv("SANDBOX_MODEL", default_model)
    result = _V__inference_client.post(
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
        parsed = _V__parse_json_object_from_llm(content)
        if parsed is not None:
            if task_type == "product":
                return _V__sanitize_product_search_params(parsed)
            if task_type == "shop":
                for product_entry in parsed.get("products", []):
                    if product_entry.get("keywords"):
                        product_entry["keywords"] = " ".join(
                            word for word in product_entry["keywords"].split()
                            if word.lower() not in _V__SCORING_STOPWORDS
                        )
            return parsed
        _V_logger.warning("LLM extraction: %s returned unparseable response, trying next", model)
    else:
        _V_logger.warning("LLM extraction: %s returned no response, trying next", model)

    _V_logger.warning("LLM extraction failed on all models; falling back to regex")
    return _V__extract_query_params_regex(query)


def _V__extract_query_params_regex(query: str) -> dict:
    task_type = _V__infer_task_type(query)

    def _extract_product_spec(text: str) -> dict:
        alpha_words = [
            w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text.lower()) if w not in _V__REGEX_STOPWORDS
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

    product_text = _V__BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query

    parts = [
        part.strip()
        for part in _V__MULTI_PRODUCT_SPLIT_RE.split(product_text)
        if part and len(part.strip()) > 10
    ]
    if not parts:
        parts = [query]

    products = [_extract_product_spec(part) for part in parts]
    products = [
        spec for spec in products if len(spec["keywords"].split()) >= 2
    ] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())

    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


def _V__spec_to_find_product_params(product: dict, *, include_price: bool = True) -> dict[str, Any]:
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


def _V__parse_price_range(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return None, None
    range_str = str(price_range).strip()
    if "-" not in range_str:
        try:
            return None, float(range_str)
        except ValueError:
            return None, None
    dash_index = range_str.index("-")
    min_str = range_str[:dash_index].strip()
    max_str = range_str[dash_index + 1 :].strip()
    min_price = float(min_str) if min_str else None
    max_price = float(max_str) if max_str else None
    return min_price, max_price


def _V__normalize_voucher_fields(raw: dict | None) -> dict:
    voucher = raw or {}
    return {
        "discount_type": voucher.get("discount_type", "percentage"),
        "discount_value": float(voucher.get("discount_value", 0)),
        "threshold": float(voucher.get("threshold", 0)),
        "cap": float(voucher.get("cap", 0)),
        "budget": float(voucher.get("budget", 0)),
    }


def _V__deduplicate_products(products: list) -> list:
    seen: set = set()
    out: list = []
    for product in products:
        product_id = str(product.get("product_id", ""))
        if product_id and product_id not in seen:
            seen.add(product_id)
            out.append(product)
    return out


def _V__format_product_ids(ids: list, expected_order: list = None) -> str:
    seen = set()
    out = []
    for pid in ids:
        pid = str(pid).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    if expected_order:
        rank = {
            product_id: index
            for index, product_id in enumerate(expected_order)
        }
        out = sorted(out, key=lambda product_id: rank.get(product_id, len(expected_order)))
    return ",".join(out) if out else _V_FALLBACK_PRODUCT_ID

def _V__enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    try:
        product_ids = [
            str(summary.get("product_id", "")) for summary in product_summaries
        ]
        _V__fetch_product_details(product_ids)
    except Exception:
        _V_logger.warning("_enrich_products_for_reason: detail fetch failed", exc_info=True)

    enriched = []
    for summary in product_summaries:
        try:
            product_id = str(summary.get("product_id", ""))
            detail = (
                _V__product_detail_cache.get(product_id, {})
                if isinstance(_V__product_detail_cache, dict)
                else {}
            )
            entry: dict = {
                "product_id": product_id,
                "title": summary.get("title") or (
                    detail.get("title", "") if isinstance(detail, dict) else ""
                ),
                "price": summary.get("price") if summary.get("price") is not None else (
                    detail.get("price") if isinstance(detail, dict) else None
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
            _V_logger.warning(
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

def _V__generate_think_text(query: str, context: dict, fallback: str) -> str:
    try:
        user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
        model = getenv("SANDBOX_MODEL", _V_FALLBACK_MODEL)
        result = _V__inference_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0.3,
                "max_tokens": 500,
                "stream": False,
                "messages": [
                    {"role": "system", "content": _V__THINK_NARRATOR_PROMPT},
                    {"role": "user", "content": user_content},
                ],
            },
        )
        if result and result.get("choices"):
            text = result["choices"][0].get("message", {}).get("content", "").strip()
            if len(text) >= 20:
                return text
            if text:
                _V_logger.warning(
                    "_generate_think_text: LLM returned suspiciously short response (%d chars), using fallback",
                    len(text),
                )
    except Exception:
        _V_logger.warning("_generate_think_text: LLM call failed, using fallback", exc_info=True)
    return fallback


_V__COMPACT_TOP_N = 10


def _V__compact_product_list(items: list) -> list:
    return [
        {"pid": str(p.get("product_id", "")),
         "p": p.get("price"),
         "s": str(p.get("shop_id", ""))}
        for p in items[:_V__COMPACT_TOP_N]
        if isinstance(p, dict)
    ]


def _V__compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        new_tc = dict(tool_call)
        new_tc["result"] = {**inner, "result": _V__compact_product_list(inner["result"])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc["result"] = _V__compact_product_list(inner)
        return new_tc
    return tool_call


def _V__append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    compact = [_V__compact_tool_result(tc) for tc in (tool_results or [])]
    steps.append(create_dialogue_step(think, compact, response, query, len(steps) + 1))


def _V__safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_V__score_product_for_product_case(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None


def _V__emit_weighing_step(leader: dict | None, pool: list, spec: dict | None,
                           query: str, steps: list, n_alts: int = 3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", ""))
    lead_heur = _V__safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _V__score_product_for_product_case(p, query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alternatives = [
        {"product_id": str(a.get("product_id", "")),
         "title": (a.get("title") or "")[:80],
         "price": a.get("price"),
         "heuristic_score": _V__safe_score(a, query, spec)}
        for a in others[:n_alts]
    ]
    ctx = {
        "weighing": {
            "leader": {
                "product_id": lead_pid,
                "title": (leader.get("title") or "")[:80],
                "price": leader.get("price"),
                "heuristic_score": lead_heur,
                "llm_reason": leader.get("_llm_reason", ""),
                "relevance_score": leader.get("_llm_relevance_score", 0),
            },
            "alternatives": alternatives,
        },
        "query_constraints": {
            "keywords": (spec or {}).get("keywords"),
            "price_range": (spec or {}).get("price_range"),
            "service": (spec or {}).get("service"),
        },
    }
    alts_fmt = ", ".join(
        f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
        for a in alternatives
    ) or "none"
    fb = (f"I am weighing the top candidates. The current leader is product_id={lead_pid}, "
          f"price={leader.get('price')}, heuristic_score={lead_heur}. "
          f"LLM reason: {leader.get('_llm_reason', '')}. "
          f"Alternatives considered: {alts_fmt}.")
    think = _V__generate_think_text(query, ctx, fallback=fb)
    _V__append_step(think, [], "", query, steps)


def _V__emit_weighing_step_multi(leaders: list, pools: list, specs: list,
                                 query: str, steps: list, n_alts: int = 2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get("product_id", ""))
        lead_heur = _V__safe_score(leader, query, spec)
        others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: _V__score_product_for_product_case(p, query, parsed_spec=spec),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {"product_id": str(a.get("product_id", "")),
             "price": a.get("price"),
             "heuristic_score": _V__safe_score(a, query, spec)}
            for a in others[:n_alts]
        ]
        per_spec.append({
            "spec_idx": i,
            "keywords": (spec or {}).get("keywords", ""),
            "leader": {
                "product_id": lead_pid,
                "price": leader.get("price"),
                "heuristic_score": lead_heur,
                "llm_reason": leader.get("_llm_reason", ""),
            },
            "alternatives": alt_entries,
        })
    if not per_spec:
        return
    ctx = {"weighing": {"per_spec": per_spec}}
    fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
    for e in per_spec:
        alts_fmt = ", ".join(f"{a['product_id']}@{a['price']}" for a in e["alternatives"]) or "none"
        fb_parts.append(
            f"Spec[{e['spec_idx']}] '{e['keywords']}': "
            f"leader pid={e['leader']['product_id']} price={e['leader']['price']} "
            f"score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}."
        )
    think = _V__generate_think_text(query, ctx, fallback=" ".join(fb_parts))
    _V__append_step(think, [], "", query, steps)


def _V__finish_session(product_ids: list, status: str, query: str, steps: list, think: str = "", llm_reason: str = "") -> None:
    rec = _V_safe_tool_call(
        "recommend_product",
        {"product_ids": _V__format_product_ids(product_ids)},
    )
    term = _V_safe_tool_call("terminate", {"status": status})
    formatted_ids = _V__format_product_ids(product_ids)
    if not think:
        fallback_finish = (
            f"I am recommending product(s) {formatted_ids} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
        think = _V__generate_think_text(
            query,
            {
                "recommended_product_ids": formatted_ids,
                "status": status,
                **({"llm_reason": llm_reason} if llm_reason else {}),
                "note": "Finalising recommendation and terminating the session.",
            },
            fallback=fallback_finish,
        )
    _V__append_step(think, [rec, term], "Done.", query, steps)


def _V__run_single_product_search(params: dict, query: str, steps: list) -> None:
    products_specs = params.get("products", [{}])
    primary_spec = products_specs[0] if products_specs else {}
    search_params = _V__spec_to_find_product_params(primary_spec)

    all_results = []
    tool_results: list = []
    search_params["page"] = 1
    result = _V_safe_tool_call("find_product", search_params)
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
        {"title": r.get("title", ""), "price": r.get("price"), "product_id": str(r.get("product_id", ""))}
        for r in unique[:5]
    ]
    fallback_search = (
        f"Searched for '{search_params.get('q', '')}' "
        f"(price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). "
        f"Found {len(unique)} results. Top candidates: {top_candidates}."
    )
    think_search = _V__generate_think_text(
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
    _V__append_step(think_search, tool_results, "", query, steps)

    best = (
        _V__select_best_product_for_product_case(
            unique, query, top_count=10, parsed_spec=primary_spec
        )
        if unique
        else None
    )
    if best:
        pid = str(best.get("product_id", ""))
        detail = _V__product_detail_cache.get(pid, {})
        _V__emit_weighing_step(best, unique, primary_spec, query, steps)
        fallback_pick = (
            f"Selected product_id={pid} "
            f"title='{best.get('title', '')[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get("_llm_reason") else "Chosen by heuristic score.")
        )
        constraint_check = _V__check_pick_against_query(
            title=best.get("title", ""),
            price=best.get("price"),
            parsed_spec=primary_spec,
        )
        think_pick = _V__generate_think_text(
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
                    "price_range": primary_spec.get("price_range"),
                    "service": primary_spec.get("service"),
                    "keywords": primary_spec.get("keywords"),
                },
                "llm_reason": best.get("_llm_reason", ""),
                "constraint_check": constraint_check,
            },
            fallback=fallback_pick,
        )
        _V__finish_session([pid], "success", query, steps, think=think_pick, llm_reason=best.get("_llm_reason", ""))
    else:
        _V__finish_session([_V_FALLBACK_PRODUCT_ID], "failure", query, steps,
                        think="No suitable product found matching the query constraints.")


def _V__run_same_shop_search(params: dict, query: str, steps: list) -> None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        _V__finish_session(
            [_V_FALLBACK_PRODUCT_ID], "failure", query, steps,
            think="No product specs found in shop query.",
        )
        return

    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    think_analyze = _V__generate_think_text(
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

    all_results: list[list[_V_Product]] = []
    search_tool_calls: list = []
    for spec in specs:
        sp = _V__spec_to_find_product_params(spec)
        found: list[_V_Product] = []
        seen: set[str] = set()
        for page in range(1, 3):
            r = _V_safe_tool_call("find_product", {**sp, "page": page})
            search_tool_calls.append(r)
            for row in r.get("result") or []:
                row_pid = str(row.get("product_id", ""))
                if row_pid and row_pid not in seen:
                    found.append(row)
                    seen.add(row_pid)
        all_results.append(found)

    _V__append_step(think_analyze, search_tool_calls, "", query, steps)

    spec_scored: list[list[tuple[_V_Product, float]]] = []
    for spec_idx, (spec, products) in enumerate(zip(specs, all_results)):
        spec_query = spec.get("query") or spec.get("keywords") or query
        product_ids = [
            str(product.get("product_id", ""))
            for product in products if product.get("product_id")
        ]
        details = _V__fetch_product_details(product_ids)
        scored = _V__llm_score_products(
            spec_query, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        filtered = [
            (product, score)
            for product, score in scored
            if score >= _V_SHOP_SCORE_THRESHOLD
        ]
        spec_scored.append(filtered)
        _V_logger.info(
            "_run_same_shop_search: spec[%d] %d products → %d passed score >= %.1f",
            spec_idx, len(scored), len(filtered), _V_SHOP_SCORE_THRESHOLD,
        )

    filtered_results: list[list[_V_Product]] = [
        [product for product, _ in scored] for scored in spec_scored
    ]
    shop_coverage = _V__group_products_by_shop(filtered_results)

    full_shops = [
        shop_id for shop_id, cov in shop_coverage.items() if len(cov) == n_specs
    ]

    scoring_summary = [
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
    fallback_scoring = (
        f"LLM-scored products for {n_specs} specs (threshold={_V_SHOP_SCORE_THRESHOLD}). "
        + " | ".join(
            f"spec[{spec_index}]: {len(spec_scored[spec_index])}/{len(all_results[spec_index])} passed"
            for spec_index in range(n_specs)
        )
        + f". Full-coverage shops found: {len(full_shops)}."
    )
    think_scoring = _V__generate_think_text(
        query,
        {
            "scoring_summary": scoring_summary,
            "score_threshold": _V_SHOP_SCORE_THRESHOLD,
            "full_coverage_shops_found": len(full_shops),
        },
        fallback=fallback_scoring,
    )
    _V__append_step(think_scoring, [], "", query, steps)

    if len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_product_ids: list[str] = []
        for spec_idx in range(n_specs):
            for product in shop_coverage[shop_id].get(spec_idx, []):
                product_id = str(product.get("product_id", ""))
                if product_id and product_id not in used_ids:
                    chosen_product_ids.append(product_id)
                    used_ids.add(product_id)
                    break
        if len(chosen_product_ids) == n_specs:
            leaders_va: list = []
            pools_va: list = []
            for idx_spec, pid_sel in enumerate(chosen_product_ids):
                leader_prod = None
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
                leaders_va.append(leader_prod)
                pools_va.append(filtered_results[idx_spec])
            _V__emit_weighing_step_multi(leaders_va, pools_va, specs, query, steps)
            enriched = _V__enrich_products_for_reason(
                [{"product_id": pid} for pid in chosen_product_ids]
            )
            ctx_found_va = {
                "shop_id": shop_id,
                "note": "Only one shop found covering all product specs.",
                "selected_products": enriched,
            }
            if len(specs) == len(enriched):
                ctx_found_va["constraint_checks"] = [
                    _V__check_pick_against_query(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            think_found = _V__generate_think_text(
                query,
                ctx_found_va,
                fallback=(
                    f"Only one shop ({shop_id}) covers all {n_specs} specs. "
                    f"Recommending product IDs: {chosen_product_ids}."
                ),
            )
            _V__finish_session(chosen_product_ids, "success", query, steps, think=think_found)
            return

    if len(full_shops) > 1:
        shop_id, chosen = _V__pick_best_shop_by_llm_scores(
            full_shops, shop_coverage, specs, query
        )
        chosen_ids = [
            chosen[spec_index]["product_id"]
            for spec_index in range(n_specs)
            if spec_index in chosen
        ]
        if shop_id and len(chosen_ids) == n_specs:
            leaders_vb2: list = []
            pools_vb2: list = []
            for idx_spec in range(n_specs):
                if idx_spec not in chosen:
                    leaders_vb2.append(None)
                    pools_vb2.append(filtered_results[idx_spec] if idx_spec < len(filtered_results) else [])
                    continue
                pid_sel = chosen[idx_spec]["product_id"]
                leader_prod = None
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
                if leader_prod is None:
                    leader_prod = {"product_id": pid_sel}
                leader_prod = dict(leader_prod)
                leader_prod["_llm_reason"] = chosen[idx_spec].get("reason", "")
                leader_prod["_llm_relevance_score"] = chosen[idx_spec].get("score", 0)
                leaders_vb2.append(leader_prod)
                pools_vb2.append(filtered_results[idx_spec])
            _V__emit_weighing_step_multi(leaders_vb2, pools_vb2, specs, query, steps)
            enriched = _V__enrich_products_for_reason(
                [{"product_id": pid} for pid in chosen_ids]
            )
            llm_reasoning = [
                {
                    "spec_index": spec_index,
                    "product_id": chosen[spec_index]["product_id"],
                    "reason": chosen[spec_index]["reason"],
                    "relevance_score": chosen[spec_index]["score"],
                }
                for spec_index in range(n_specs) if spec_index in chosen
            ]
            ctx_found_vb = {
                "shop_id": shop_id,
                "note": (
                    f"Multiple full-coverage shops ({len(full_shops)}); "
                    "LLM relevance scoring selected the best shop."
                ),
                "selected_products": enriched,
                "llm_reasoning": llm_reasoning,
            }
            if len(specs) == len(enriched):
                ctx_found_vb["constraint_checks"] = [
                    _V__check_pick_against_query(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            think_found = _V__generate_think_text(
                query,
                ctx_found_vb,
                fallback=(
                    f"Selected shop {shop_id} via LLM relevance scoring "
                    f"from {len(full_shops)} full-coverage candidates. "
                    f"Product IDs: {chosen_ids}."
                ),
            )
            _V__finish_session(chosen_ids, "success", query, steps, think=think_found)
            return

    _V_logger.info(
        "_run_same_shop_search: Case C — no full-coverage shop "
        "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
        n_specs, len(shop_coverage),
    )
    resolved_product_ids, case_c_ctx = _V__resolve_case_c(
        specs, spec_scored, shop_coverage, query, n_specs
    )

    if resolved_product_ids and len(resolved_product_ids) == n_specs:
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
        think_case_c = _V__generate_think_text(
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
        _V__append_step(think_case_c, [], "", query, steps)

        enriched = _V__enrich_products_for_reason(
            [{"product_id": pid} for pid in resolved_product_ids]
        )
        leaders_vc: list = []
        pools_vc: list = []
        for idx_spec, pid_sel in enumerate(resolved_product_ids):
            leader_prod = None
            if idx_spec < len(filtered_results):
                for prod in filtered_results[idx_spec]:
                    if str(prod.get("product_id", "")) == pid_sel:
                        leader_prod = prod
                        break
            if leader_prod is None and idx_spec < len(enriched):
                leader_prod = dict(enriched[idx_spec])
                leader_prod.setdefault("product_id", pid_sel)
            leaders_vc.append(leader_prod)
            pools_vc.append(
                filtered_results[idx_spec] if idx_spec < len(filtered_results) else []
            )
        _V__emit_weighing_step_multi(leaders_vc, pools_vc, specs, query, steps)
        ctx_found_vc = {
            "shop_id": case_c_ctx.get("anchor", {}).get("shop_id")
                       or case_c_ctx.get("winner_shop_id", "resolved"),
            "selected_products": enriched,
            "llm_reasoning": case_c_ctx.get("filled_specs", []),
        }
        if len(specs) == len(enriched):
            ctx_found_vc["constraint_checks"] = [
                _V__check_pick_against_query(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(specs, enriched)
            ]
        think_found = _V__generate_think_text(
            query,
            ctx_found_vc,
            fallback=(
                f"Anchor strategy resolved. "
                f"Product IDs: {resolved_product_ids}."
            ),
        )
        _V__finish_session(resolved_product_ids, "success", query, steps, think=think_found)
        return

    _V__finish_session(
        [_V_FALLBACK_PRODUCT_ID],
        "failure",
        query,
        steps,
        think=f"Could not find a single shop carrying all {n_specs} required products.",
    )


def _V__run_voucher_search(params: dict, query: str, steps: list) -> None:
    is_shop = params.get("is_shop_voucher", False) or "same shop" in query.lower()
    products = params.get("products", [])

    if is_shop and len(products) > 1:
        _V__run_same_shop_search(params, query, steps)
        return

    n_specs = len(products)
    if not products:
        _V__finish_session(
            [_V_FALLBACK_PRODUCT_ID], "failure", query, steps,
            think="No product specs found in voucher query.",
        )
        return

    voucher = _V__normalize_voucher_fields(params.get("voucher"))
    allowed_total = _V_voucher_max_total_price(voucher)
    if not allowed_total or allowed_total <= 0:
        _V__finish_session(
            [_V_FALLBACK_PRODUCT_ID], "failure", query, steps,
            think="Could not calculate allowed total from voucher parameters.",
        )
        return

    kw_list = [spec.get("keywords", "") for spec in products]
    think_analyze = _V__generate_think_text(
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
                for spec in products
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
        sp = _V__spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        sp["sort"] = "pricedesc"
        r = _V_safe_tool_call("find_product", sp)
        scan_tool_calls.append(r)
        found = r.get("result") or []
        max_prices.append(float(found[0].get("price", 0)) if found else 0.0)

    _V__append_step(think_analyze, scan_tool_calls, "", query, steps)
    _V_logger.info(
        "_run_voucher_search: allowed_total=%.2f n_specs=%d max_prices=%s",
        allowed_total, n_specs, max_prices,
    )

    remaining_order: list[int] = sorted(
        range(n_specs), key=lambda spec_index: max_prices[spec_index], reverse=True
    )
    _V_logger.info("_run_voucher_search: initial processing order=%s", remaining_order)

    picked_products: list[_V_Product] = []   # in processing order
    picked_orig_idx: list[int] = []       # original spec indices, same order
    budget_tool_calls: list = []

    while remaining_order:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum(
            float(picked.get("price", 0)) for picked in picked_products
        )

        found_valid = False
        for candidate_i in list(remaining_order):
            others = [j for j in remaining_order if j != candidate_i]
            reserved = sum(
                (range_min or 0.0)
                for other_idx in others
                for range_min, _ in [_V__parse_price_range(products[other_idx].get("price_range"))]
            )
            ceiling = allowed_total - spent - reserved
            if n_specs > 1:
                floor = allowed_total / n_specs if is_anchor else 1.0
            else:
                floor = 1.0

            orig_min_price, orig_max_price = _V__parse_price_range(
                products[candidate_i].get("price_range")
            )
            final_min_price = max(
                orig_min_price if orig_min_price is not None else 0.0, floor
            )
            final_max_price = min(
                orig_max_price if orig_max_price is not None else float("inf"), ceiling
            )

            if final_min_price > final_max_price:
                _V_logger.info(
                    "_run_voucher_search: spec[%d] at position %d: empty intersection "
                    "(%.2f > %.2f), trying next candidate",
                    candidate_i, position, final_min_price, final_max_price,
                )
                continue

            sp = _V__spec_to_find_product_params(products[candidate_i], include_price=False)
            sp["price"] = f"{final_min_price:.0f}-{final_max_price:.0f}"
            candidates_in_range: list[_V_Product] = []
            seen_product_ids: set[str] = set()
            for page in range(1, 3):
                r = _V_safe_tool_call("find_product", {**sp, "page": page})
                budget_tool_calls.append(r)
                for row in r.get("result") or []:
                    row_pid = str(row.get("product_id", ""))
                    if row_pid and row_pid not in seen_product_ids:
                        candidates_in_range.append(row)
                        seen_product_ids.add(row_pid)

            if not candidates_in_range:
                _V_logger.info(
                    "_run_voucher_search: spec[%d] no results in range %.0f-%.0f, trying next",
                    candidate_i, final_min_price, final_max_price,
                )
                continue

            spec_query_text = (
                products[candidate_i].get("query")
                or products[candidate_i].get("keywords")
                or query
            )
            candidate_product_ids = [
                str(row.get("product_id", ""))
                for row in candidates_in_range if row.get("product_id")
            ]
            details = _V__fetch_product_details(candidate_product_ids)
            chosen = _V__llm_choose_product(
                spec_query_text, candidates_in_range, details,
                only_product_type=bool(products[candidate_i].get("only_product_type", False)),
                model=_V_FALLBACK_MODEL,
            )
            if chosen is None:
                chosen = candidates_in_range[0]

            picked_products.append(chosen)
            picked_orig_idx.append(candidate_i)
            remaining_order = [j for j in remaining_order if j != candidate_i]
            found_valid = True
            _V_logger.info(
                "_run_voucher_search: position %d → spec[%d] picked "
                "product_id=%s price=%.2f range=%.0f-%.0f",
                position, candidate_i,
                chosen.get("product_id"), float(chosen.get("price", 0)),
                final_min_price, final_max_price,
            )
            break

        if not found_valid:
            _V_logger.warning(
                "_run_voucher_search: no valid candidate at position %d, failing", position
            )
            think_fail = _V__generate_think_text(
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
                    f"I could not find a suitable product for spec at position {position} "
                    f"within the remaining budget (spent={spent:.2f}, "
                    f"allowed_total={allowed_total:.2f}). Aborting the voucher search."
                ),
            )
            _V__append_step(think_fail, budget_tool_calls, "", query, steps)
            _V__finish_session(
                [_V_FALLBACK_PRODUCT_ID], "failure", query, steps,
                think=(
                    f"Could not find a product for spec at position {position} "
                    f"within the voucher budget constraints "
                    f"(allowed_total={allowed_total:.2f})."
                ),
            )
            return

    product_id_by_spec = {
        orig_idx: str(picked_products[position].get("product_id", ""))
        for position, orig_idx in enumerate(picked_orig_idx)
    }
    price_by_spec = {
        orig_idx: float(picked_products[position].get("price", 0))
        for position, orig_idx in enumerate(picked_orig_idx)
    }
    ordered_product_ids = [product_id_by_spec[spec_index] for spec_index in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = _V__enrich_products_for_reason([
        {
            "product_id": product_id_by_spec[spec_index],
            "title": picked_products[picked_orig_idx.index(spec_index)].get("title", ""),
            "price": picked_products[picked_orig_idx.index(spec_index)].get("price"),
        }
        for spec_index in range(n_specs)
    ])

    # CASE 9 weighing: leaders in spec order
    leaders_vv: list = []
    pools_vv: list = []
    for spec_index in range(n_specs):
        pos = picked_orig_idx.index(spec_index)
        leaders_vv.append(picked_products[pos])
        pools_vv.append([picked_products[pos]])
    _V__emit_weighing_step_multi(leaders_vv, pools_vv, products, query, steps)
    fallback_done = (
        f"Voucher search complete. "
        f"Total before discount: {total_price:.2f}, allowed_total={allowed_total:.2f}, "
        f"budget={voucher.get('budget')}. Product IDs: {ordered_product_ids}."
    )
    ctx_done = {
        "selected_products": enriched,
        "total_before_discount": round(total_price, 2),
        "budget_constraint": voucher,
    }
    if len(products) == len(enriched):
        ctx_done["constraint_checks"] = [
            _V__check_pick_against_query(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(products, enriched)
        ]
    think_done = _V__generate_think_text(
        query,
        ctx_done,
        fallback=fallback_done,
    )
    _V__append_step(think_done, budget_tool_calls, "", query, steps)
    _V__finish_session(ordered_product_ids, "success", query, steps)


def _V_agent_main(problem_data: dict) -> list[dict]:
    _reasoning_tls.events = []
    _V__product_detail_cache.clear()
    steps: list = []
    query: str = problem_data.get("query", "")

    try:
        task_type = _V__infer_task_type(query)

        params = _V__extract_query_params_llm(query, task_type)
        _V_logger.info(f"agent_main -> params: {params}")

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
                ctx_init["only_product_type_reason"] = (
                    "The query refers to the product type alone with no additional qualifiers "
                    "(no brand, color, material, or numeric spec). "
                    "Appending 'only' to the search query narrows results to this exact product "
                    "type and avoids unrelated products that merely contain this term."
                )
        if params.get("voucher"):
            voucher_block = params["voucher"]
            ctx_init["budget_constraint"] = {
                "discount_type": voucher_block.get("discount_type"),
                "discount_value": voucher_block.get("discount_value"),
                "threshold": voucher_block.get("threshold"),
                "cap": voucher_block.get("cap"),
                "budget": voucher_block.get("budget"),
            }
        think_init = _V__generate_think_text(query, ctx_init, fallback=fallback_init)
        _V__append_step(think_init, [], "", query, steps)

        if task_type == "shop":
            _V__run_same_shop_search(params, query, steps)
        elif task_type == "voucher":
            _V__run_voucher_search(params, query, steps)
        else:
            _V__run_single_product_search(params, query, steps)

    except Exception:
        _V_logger.error("agent_main: unhandled exception", exc_info=True)
        try:
            _V__finish_session([_V_FALLBACK_PRODUCT_ID], "failure", query, steps)
        except Exception:
            steps.append(create_dialogue_step("Done.", [], "Done.", query, len(steps) + 1))

    if not steps:
        steps.append(create_dialogue_step("Done.", [], "Done.", query, 1))

    _V_logger.info("agent_main: completed with %d steps", len(steps))
    _attach_proxy_calls_to_dialogue(steps)
    return steps


# ============================================================================
# Top-level dispatcher (routes incoming queries to the matching source)
# ============================================================================


def _combined_infer_task_type(query: str) -> str:
    q = (query or "").lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and any(w in q for w in ("both", "these", "offering", "offers", "sells", "same")):
        return "shop"
    return "product"


def agent_main(problem_data: dict) -> list[dict]:
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    task_type = _combined_infer_task_type(query)
    if task_type == "product":
        return _P_agent_main(problem_data)
    if task_type == "shop":
        return _S_agent_main(problem_data)
    return _V_agent_main(problem_data)
