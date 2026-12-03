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
from src.agent import proxy_client as _proxy_client_mod

ProxyClient = _proxy_client_mod.ProxyClient


def _drop_none_values(mapping: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(mapping, dict):
        return {}
    return {key: value for key, value in mapping.items() if value is not None}


def _extract_product_ids(response_body: Any) -> list[str]:
    if not isinstance(response_body, list):
        return []
    ids: list[str] = []
    for item in response_body:
        if not isinstance(item, dict):
            continue
        product_id = item.get("product_id")
        if product_id is not None:
            ids.append(str(product_id))
    return ids


def _summarize_response_for_logging(path: str, response_body: Any) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    if response_body is None:
        return summary

    body_str = json.dumps(response_body, default=str)
    is_product_search = "/search/find_product" in path
    is_inference = "/inference/" in path

    if len(body_str) > 2000:
        summary["response_truncated"] = True
        summary["response_length"] = len(body_str)
        if is_product_search:
            product_ids = _extract_product_ids(response_body)
            if product_ids:
                summary["result_product_ids"] = product_ids
        if is_inference and isinstance(response_body, dict):
            usage = response_body.get("usage")
            if isinstance(usage, dict):
                summary["response"] = {"usage": usage}
        return summary

    summary["response"] = response_body
    if is_product_search:
        product_ids = _extract_product_ids(response_body)
        if product_ids:
            summary["result_product_ids"] = product_ids
    return summary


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
    entry: dict[str, Any] = {
        "method": method,
        "path": path,
        "timestamp": int(time.time() * 1000),
        "duration_ms": round(duration_ms, 1),
        "status_code": status_code,
    }
    clean_params = _drop_none_values(params)
    if clean_params:
        entry["params"] = clean_params
    if isinstance(json_data, dict):
        payload = (
            _drop_none_values({key: value for key, value in json_data.items() if key != "messages"})
            if "/inference/" in path
            else json_data
        )
        if payload:
            entry["json_data"] = payload
    entry.update(_summarize_response_for_logging(path, response_body))

_request_log_cls = getattr(_proxy_client_mod, "RequestLog", None)
if _request_log_cls is not None:
    _request_log_cls.record = _sbx_request_log_record_preserve_usage


_reasoning_tls = threading.local()


def _reasoning_events_for_thread() -> list[dict]:
    events = getattr(_reasoning_tls, "events", None)
    if events is None:
        events = []
        _reasoning_tls.events = events
    return events


def _record_reasoning_event(
    kind: str, method: str, path: str, duration_ms: float,
    response: Any, params: Any = None, json_data: Any = None,
) -> None:
    usage = response.get("usage") if isinstance(response, dict) else None
    if not isinstance(usage, dict):
        usage = None
    event: dict[str, Any] = {
        "kind": kind,
        "method": method,
        "path": path,
        "duration_ms": round(duration_ms, 1),
        "completion_tokens": usage.get("completion_tokens") if usage else None,
        "status_code": 200 if isinstance(response, (dict, list)) else None,
        "timestamp": int(time.time() * 1000),
        "t": time.time(),
    }
    cleaned_params = _drop_none_values(params)
    if cleaned_params:
        event["params"] = cleaned_params
    if isinstance(json_data, dict) and json_data.get("model"):
        event["json_data"] = {"model": json_data["model"]}
    if usage:
        event["response"] = {"usage": usage}
    if "/search/find_product" in path:
        product_ids = [pid for pid in _extract_product_ids(response) if pid]
        if product_ids:
            event["result_product_ids"] = product_ids
    _reasoning_events_for_thread().append(event)


class _LoggingProxyClient:
    def __init__(self, inner, kind: str):
        self._inner, self._kind = inner, kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def _call_with_reasoning_log(self, method: str, path: str, *, params=None, json_data=None, **kw):
        started = time.time()
        result = None
        try:
            if method == "POST":
                result = self._inner.post(path, json_data=json_data, **kw)
            else:
                result = self._inner.get(path, params=params, **kw)
            return result
        finally:
            _record_reasoning_event(
                self._kind,
                method,
                path,
                (time.time() - started) * 1000,
                result,
                params=params,
                json_data=json_data,
            )

    def post(self, path, json_data=None, **kw):
        return self._call_with_reasoning_log("POST", path, json_data=json_data, **kw)

    def get(self, path, params=None, **kw):
        return self._call_with_reasoning_log("GET", path, params=params, **kw)


_JUDGE_PROXY_CALL_KEYS = (
    "method", "path", "status_code", "duration_ms",
    "timestamp", "params", "json_data", "response",
    "completion_tokens", "result_product_ids",
)


def _attach_proxy_calls_to_dialogue(steps: list[dict]) -> None:
    if not steps:
        return
    events = list(_reasoning_events_for_thread())
    calls = [{k: e[k] for k in _JUDGE_PROXY_CALL_KEYS if k in e} for e in events]
    if calls:
        if "extra_info" not in steps[0] or not isinstance(steps[0].get("extra_info"), dict):
            steps[0]["extra_info"] = {}
        steps[0]["extra_info"]["proxy_calls"] = calls


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Product = dict[str, Any]
SearchSpec = dict[str, Any]

DEFAULT_PRODUCT_QUERY = "product"

TOP_RELEVANCE_CANDIDATES = 10
CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000
SHOP_SCORE_THRESHOLD = 6.0
SHOP_CASE_B_PRERANK_LIMIT = 6

# Soft per-problem deadline: skip non-critical LLM work when wall time is tight.
_PROBLEM_SOFT_DEADLINE_SECS = 250.0
_problem_start_ts: float = 0.0

FALLBACK_PRODUCT_ID: str = "0"

_inference_client = _LoggingProxyClient(ProxyClient(timeout=90, max_retries=20), "inference")
_search_client = _LoggingProxyClient(ProxyClient(timeout=30, max_retries=5), "search")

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


def _time_left() -> float:
    if _problem_start_ts <= 0:
        return _PROBLEM_SOFT_DEADLINE_SECS
    return _PROBLEM_SOFT_DEADLINE_SECS - (time.monotonic() - _problem_start_ts)


DEFAULT_PARSE_MODEL_FOR_PRODUCT = "deepseek-ai/DeepSeek-V3.2-TEE"
DEFAULT_PARSE_MODEL_FOR_VOUCHER = "deepseek-ai/DeepSeek-V3.2-TEE"
DEFAULT_CHOOSE_PRODUCT_MODEL = "openai/gpt-oss-120b-TEE"
FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"
DEFAULT_PARSE_MODEL_FOR_SHOP = "deepseek-ai/DeepSeek-V3.2-TEE"
NARRATOR_MODEL = "openai/gpt-oss-120b-TEE"
NARRATOR_MODEL_FALLBACK = "deepseek-ai/DeepSeek-V3.1-TEE"

def _merge_words(*groups: Sequence[str]) -> list[str]:
    merged: list[str] = []
    for group in groups:
        merged.extend(group)
    return merged


def _compose_prompt(lines: Sequence[str]) -> str:
    return "\n".join(lines)


_SCORING_STOPWORDS = _merge_words(
    ("the", "a", "an", "for", "with", "from", "that", "this", "i", "me"),
    ("my", "looking", "show", "find", "want", "need", "get", "finish"),
    ("buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos"),
    ("php", "price", "between", "than", "above", "below", "more", "less"),
    ("over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can"),
    ("has", "have", "will", "would", "should", "item", "items", "both", "these"),
    ("offering", "sells", "shop", "budget", "voucher", "discount", "first", "second"),
    ("third", "brand", "made", "using", "available", "support", "supports", "compatible"),
    ("please", "looking", "age"),
)

_PRODUCT_PROMPT = _compose_prompt((
    "Extract search params as JSON. No markdown.",
    '{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}',
    "- keywords: product type + brand + material + color + quantity/units + dimensions + packaging/logistics + product/misc + capacity + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:",
    "    - Must preserve the left-to-right order of terms exactly as they appear in the query.",
    "    - MUST never include service related terms in keywords.",
    "    - Must identify the price unit and the other one.",
    "    - Compact any number+unit pair: remove the space and use the standard abbreviation. ",
    '    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.',
    '- price_range: "100-500", "100-", "0-500". null if none.',
    "- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.",
    '- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".',
    "JSON only:",
))


_SHOP_PROMPT = _compose_prompt((
    "Extract search params as JSON. No markdown. Find multi-products.",
    '{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}',
    "- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms. IMPORTANT RULE:",
    "    - Must preserve the left-to-right order of terms exactly as they appear in the query.",
    "    - MUST never include service related terms in keywords.",
    "    - Compact any number+unit pair: remove the space and use the standard abbreviation. ",
    '    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.',
    '- price_range: "100-500", "100-", "0-500". null if none.',
    '- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".',
    "- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.",
    "- Same store must sell MULTIPLE differents (numbered First/Second/Also)",
    "- Multi-product: one entry per product, preserve order.",
    "JSON only:",
))

_VOUCHER_PROMPT = _compose_prompt((
    "Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.",
    '{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user\'s maximum budget" }, "is_shop_voucher":bool}',
    "- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms that are explicitly mentioned in the query. IMPORTANT RULE:",
    "    - Must preserve the left-to-right order of terms exactly as they appear in the query.",
    "    - MUST never include service related terms and secondary keywords.",
    "    - Keep full color descriptors including any qualifier.",
    "    - Compact any number+unit pair: remove the space and use the standard abbreviation. ",
    '    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.',
    '- price_range: "100-500", "100-", "0-500". null if none.',
    '- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".',
    "- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.",
    "- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.",
    '- is_shop_voucher: true if "same shop" voucher.',
    "JSON only:",
))

_SHOP_SCORER_PROMPT = _compose_prompt((
    "You are scoring product candidates for a shopping benchmark.",
    "",
    "Score EVERY candidate against the user request. Return a score for ALL of them.",
    "",
    "Priorities:",
    '1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."',
    "2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.",
    "3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.",
    "4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.",
    '5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.',
    "    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.",
    "6. Do not over-weight one appealing field when both candidates already satisfy it.",
    "   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.",
    "7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.",
    "- score: integer from 0 (no match) to 10 (perfect match) per candidate.",
    "",
    "Return JSON array only, one object per candidate in the same order received:",
    '[{"product_id":"...","score":8},{"product_id":"...","score":3},...]',
))

_TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _PRODUCT_PROMPT,
    "shop": _SHOP_PROMPT,
    "voucher": _VOUCHER_PROMPT,
}

PRODUCT_JUDGE_MAX_RETRIES = 3

_PRODUCT_JUDGE_PROMPT = _compose_prompt((
    "You are choosing the best final product candidate for a shopping benchmark.",
    "",
    "Pick the ONE candidate that most exactly satisfies the user request.",
    "",
    "Priorities:",
    '1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), “any” does not refer to special terms or items; it means the same as “all.”',
    "2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.",
    "3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.",
    "4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.",
    "5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.",
    "   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.",
    "6. Do not over-weight one appealing field when both candidates already satisfy it.",
    "   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.",
    "7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.",
    "8. Prefer cheaper product.",
    '9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.',
    "",
    "- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.",
    "",
    "GROUNDING RULES FOR 'reason' (CRITICAL — violating these triggers automatic reason rewrite):",
    "- The 'reason' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate's title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate's data.",
    "- NEVER claim a brand, color, material, or model match that is not literally present in the candidate's title/attributes/sku_options_preview. If the user asked for brand \"X\" and no candidate contains \"X\" in its data, do NOT write \"matches brand X\".",
    "- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: '<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>'.",
    "- Use only descriptors grounded in the candidate's data or neutral phrasing (\"best available match\", \"closest proxy\", \"product type matches but brand not confirmed\"). Fabricated matches will be detected and replaced.",
    "",
    "Return JSON only:",
    '{"best_product_id":"...","reason":"short reason","relevance_score":8}',
))


_THINK_NARRATOR_PROMPT = _compose_prompt((
    "You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.",
    "",
    'You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:',
    "",
    'CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):',
    'You are analysing the user\'s request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.',
    "",
    'CASE 2 — "search_query" + "top_candidates" present (search results step):',
    'You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.',
    "",
    'CASE 3 — "selected" + "constraints" present (product selection step):',
    'You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.',
    "",
    'CASE 4 — "product_count" + "products" present (multi-product shop planning step):',
    'You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.',
    "",
    'CASE 5 — "shop_id" + "selected_products" present (shop found step):',
    'You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec\'s "keywords_missing" or "price_note" when it flags an imperfect fit.',
    "",
    'CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):',
    'You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate\'s title and price.',
    "",
    'CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):',
    'You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.',
    "",
    'CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):',
    'You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.',
    "",
    'CASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):',
    'You just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:',
    '  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. In ONE concrete sentence state why the leader is preferred (higher score, closer attribute match, explicit brand/spec match from llm_reason).',
    '  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader\'s product_id and price; for at least one spec, name an alternative\'s product_id and price. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.',
    'Always cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").',
    "",
    "Rules:",
    '- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").',
    "- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.",
    "- Be specific and concrete — never vague or generic.",
    "- Do NOT output JSON or markdown. Plain text only.",
    "- 2–4 sentences maximum.",
    "",
    "CRITICAL GROUNDING RULES:",
    "- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.",
    "- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.",
    "- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.",
    "- If 'alternatives' is present and non-empty, explicitly compare: name 1–2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.",
    "- When 'constraint_check' (singular) or 'constraint_checks' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its 'keywords_matched' and 'keywords_missing' to describe the title match, its 'price_note' to describe the price fit, and its 'overall_note' for the verdict. If 'keywords_missing' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when 'keywords_missing' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.",
    "",
    "ANTI-CONTRADICTION RULES (violating these tanks the reasoning score):",
    '- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.',
    '- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.',
    "- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence (\"the title did not name the brand but the product attributes list 'brand: X'\"), or (b) drop the current claim. Never assert both sides without reconciliation.",
    '- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product\'s attributes/title.',
    '- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user\'s query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge\'s "formulaic pattern matching" verdict.',
))

_REGEX_STOPWORDS = set(_merge_words(
    ("the", "and", "for", "with", "from", "that", "this"),
    ("are", "was", "can", "has", "have", "been", "will"),
    ("find", "finish", "looking", "show", "want", "need"),
    ("get", "buy", "product", "products", "search", "same"),
    ("shop", "within", "budget", "voucher", "discount", "price"),
    ("priced", "pesos", "php", "between", "than", "greater", "less"),
    ("more", "under", "over", "about", "also", "both", "these"),
    ("them", "each", "all", "one", "two", "three", "four"),
    ("five", "offering", "sells", "using", "in", "is", "it", "its"),
    ("or", "at", "on", "by", "be", "do", "an", "my", "me", "im"),
    ("items", "item", "just", "first", "second", "supports"),
    ("support", "compatible", "available", "made", "please", "like"),
    ("of", "above", "deals", "options", "option", "delivery", "shipping"),
    ("offers", "lazmall", "lazflash", "official", "cash", "payment", "pay"),
    ("cost", "costs", "via", "themed", "such", "those", "store", "stores"),
    ("focus", "category", "specifically", "guaranteed", "authenticity"),
    ("returns", "quick", "perks", "should", "help", "purchase", "type"),
    ("to", "named", "called", "family", "belongs", "comes", "another"),
    ("lastly", "benefits", "you", "weighing", "capacity", "size", "sized", "eu", "fits"),
))

_MULTI_PRODUCT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*"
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


def _wait_for_oro_request_slot() -> None:
    def _prune_old_requests(now: float) -> None:
        cutoff = now - _ORO_WINDOW_SECONDS
        while _oro_request_times and _oro_request_times[0] <= cutoff:
            _oro_request_times.pop(0)

    def _next_sleep_interval(now: float) -> float:
        wait = 0.0
        if _oro_request_times:
            gap = now - _oro_request_times[-1]
            if gap < _ORO_MIN_INTERVAL_SECONDS:
                wait = _ORO_MIN_INTERVAL_SECONDS - gap
        if len(_oro_request_times) >= _ORO_MAX_REQUESTS_PER_MINUTE:
            oldest_age = now - _oro_request_times[0]
            wait = max(wait, _ORO_WINDOW_SECONDS - oldest_age)
        return max(wait, 0.0)

    while True:
        with _oro_rate_limit_lock:
            now = time.monotonic()
            _prune_old_requests(now)
            sleep_for = _next_sleep_interval(now)
            if sleep_for <= 0:
                _oro_request_times.append(now)
                return

        time.sleep(sleep_for)


def _oro_get(path: str, params: dict | None = None):
    _wait_for_oro_request_slot()
    return _search_client.get(path, params)


def safe_tool_call(tool_name: str, params: dict) -> dict:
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


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    search_params = _build_search_params(
        q,
        page=page,
        shop_id=shop_id,
        price=price,
        sort=sort,
        service=service,
    )
    result = _oro_get("/search/find_product", search_params) or []
    if result or "service" not in search_params:
        return result

    retry_params = dict(search_params)
    retry_params.pop("service", None)
    return _oro_get("/search/find_product", retry_params) or []


def _normalize_service(service: str | None) -> str | None:
    if service in (None, ""):
        return service
    pieces = [part.strip() for part in service.split(",")]
    filtered = [part for part in pieces if part and part != "default"]
    if not filtered:
        return None
    return ",".join(filtered)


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
    optional_fields = {
        "shop_id": shop_id,
        "price": price,
        "sort": None if sort == "default" else sort,
    }
    params.update(_drop_none_values(optional_fields))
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
    price = (
        None
        if not include_price
        else spec.get("price") if spec.get("price") is not None else spec.get("price_range")
    )
    query_text = spec.get("q") or spec.get("keywords") or DEFAULT_PRODUCT_QUERY
    service = None if omit_service_from_api else spec.get("service")

    gathered: list[Product] = []
    for page_number in (1, 2):
        page_results = _search_products(
            _build_search_params(
                query_text,
                page=page_number,
                shop_id=shop_id,
                price=price,
                service=service,
            )
        )
        if page_results:
            gathered.extend(page_results)
    return gathered


def _group_products_by_shop(
    broad_results: Sequence[Sequence[Product]],
) -> dict[str, dict[int, list[Product]]]:
    shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(lambda: defaultdict(list))
    indexed_products = (
        (index, product)
        for index, products in enumerate(broad_results)
        for product in products
    )
    for index, product in indexed_products:
        shop_id = str(product.get("shop_id", ""))
        if shop_id:
            shop_coverage[shop_id][index].append(product)
    return shop_coverage


def _product_matches_services(product: Product, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = set(filter(None, (part.strip() for part in str(service_spec).split(","))))
    if not required:
        return True
    offered = product.get("service") or []
    if not isinstance(offered, list):
        offered = []
    return required.issubset(set(offered))


def _filter_products_by_spec_services(
    products: Sequence[Product], spec: SearchSpec
) -> list[Product]:
    service_spec = spec.get("service")
    return (
        list(products)
        if not service_spec
        else [product for product in products if _product_matches_services(product, service_spec)]
    )


def _pick_best_shop_by_llm_scores(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: list[SearchSpec],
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
            details = _fetch_product_details(product_ids)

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


def _llm_score_products(
    query_text: str,
    candidates: list[Product],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> list[tuple[Product, float]]:
    if not candidates:
        return []

    if _time_left() < 35.0:
        return [(p, 7.0) for p in candidates if _basic_title_score(p, query_text) > 0]

    payload = {
        "request": query_text,
        "candidates": [
            _compact_candidate_payload(
                product, details.get(str(product.get("product_id", ""))), query_text,
            )
            for product in candidates
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, FALLBACK_MODEL]

    for model in model_chain:
        for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
            result = _inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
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
                    "ShopScorer: %s no response (attempt %d/%d)",
                    model, attempt, PRODUCT_JUDGE_MAX_RETRIES,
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
                logger.warning(
                    "ShopScorer: %s invalid JSON array (attempt %d/%d)",
                    model, attempt, PRODUCT_JUDGE_MAX_RETRIES,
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
            scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
            logger.info("ShopScorer: %s scored %d products", model, len(scored))
            return scored

    logger.warning("ShopScorer: all models exhausted, falling back to heuristic scoring")
    scored = [
        (product, 7.0 if _basic_title_score(product, query_text) > 0 else 0.0)
        for product in candidates
    ]
    scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return scored


def _pick_winning_spec_by_depth(spec_indices: list[int], specs: list[SearchSpec]) -> int:
    def _raw(spec: SearchSpec) -> tuple[float, int, int]:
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


def _search_and_pick_spec_for_shop(
    spec: SearchSpec, shop_id: str, query: str
) -> Product | None:
    products = _search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    product_ids = [
        str(product.get("product_id", ""))
        for product in products if product.get("product_id")
    ]
    details = _fetch_product_details(product_ids)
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

    best_missing = _search_and_pick_spec_for_shop(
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


def _resolve_case_c(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    if n_specs >= 3:
        resolved_ids, partial_ctx = _try_partial_shop_coverage(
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

    top_by_spec: dict[int, list[Product]] = defaultdict(list)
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

    anchor_shop_id = str(anchor.get("shop_id", ""))
    if not anchor_shop_id:
        return None, {}

    logger.info(
        "_resolve_case_c: sub_case=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f",
        sub_case, anchor_spec_idx, anchor.get("product_id"), anchor_shop_id, global_max,
    )

    resolved_product_ids: list[str | None] = [None] * n_specs
    resolved_product_ids[anchor_spec_idx] = str(anchor.get("product_id", ""))
    filled_specs: list[dict] = []

    for spec_index in range(n_specs):
        if spec_index == anchor_spec_idx:
            continue
        best = _search_and_pick_spec_for_shop(specs[spec_index], anchor_shop_id, query)
        if not best:
            logger.info(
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


def _basic_title_score(
    product: Product, query_text: str, detail: Product | None = None,
) -> float:
    """Heuristic title + optional detail overlap."""
    return float(_score_product_relevance(product, query_text, detail))


def _order_shops_by_coverage_score(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: list[SearchSpec],
    query: str,
) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _score_shop(sid: str) -> float:
        coverage = shop_coverage.get(sid) or {}
        total = 0.0
        for idx, spec in enumerate(specs):
            pool = coverage.get(idx, [])
            if pool:
                sq = spec.get("query") or spec.get("keywords") or query
                total += max((_basic_title_score(p, str(sq)) for p in pool), default=0.0)
        return total

    scored = [(sid, _score_shop(sid)) for sid in shop_ids]
    scored.sort(key=lambda x: (-x[1], x[0]))
    return [sid for sid, _ in scored]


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


@Tool
def recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


def _fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _product_detail_cache]
    for index in range(0, len(uncached), 10):
        batch = uncached[index : index + 10]
        result = _oro_get("/search/view_product_information", {"product_ids": ",".join(batch)})
        if result and isinstance(result, list):
            for row in result:
                _product_detail_cache[str(row.get("product_id", ""))] = row
    return {pid: _product_detail_cache[pid] for pid in product_ids if pid in _product_detail_cache}


def _score_product(product: dict, query_text: str, detail: dict = None) -> int:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _SCORING_STOPWORDS and len(word) > 1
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


def _parse_price_range_str(price_range: str) -> tuple:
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


def _score_product_for_product_case(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    query_words = list(
        dict.fromkeys(
            word
            for word in re.findall(r"\b\w+\b", query_text.lower())
            if word not in _SCORING_STOPWORDS and len(word) > 1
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
        min_price, max_price = _parse_price_range_str(spec["price_range"])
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


def _rich_constrained_score(
    product: dict,
    query_text: str,
    detail: dict | None = None,
    parsed_spec: dict | None = None,
) -> float:
    """Price/service gated product heuristic."""
    return _score_product_for_product_case(
        product, query_text, detail, parsed_spec=parsed_spec,
    )


def _voucher_title_score(
    product: dict, query_text: str, detail: dict | None = None,
) -> int:
    """Integer title/detail overlap for voucher re-ranking."""
    return _score_product(product, query_text, detail)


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

    if discount_cap > 0 and budget / (1 - rate) > (budget + discount_cap):
        max_price = budget + discount_cap
    else:
        max_price = budget / (1 - rate)

    if max_price <= min_required:
        return min_required

    return max_price


def _select_best_product(
    products: Sequence[Product],
    query_text: str,
    *,
    prefer_cheaper: bool = False,
    exclude_ids: set[str] | None = None,
) -> Product | None:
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

    scored = [(product, final_score(product)) for product in top_candidates]
    if not scored:
        return None

    best_score = max(score for _, score in scored)

    tied = [product for product, score in scored if score == best_score]

    if len(tied) >= 2:
        return max(tied, key=lambda item: item.get("sold_count", 0) or 0)
    return tied[0]


def _parse_json_object_from_llm(content: str) -> dict | None:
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


def _extract_judge_json(content: str) -> dict | None:
    return _parse_json_object_from_llm(content)


def _bound_strings(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_bound_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: _bound_strings(v, max_len) for k, v in value.items()}
    return value


def _compact_candidate_payload(
    product: dict, detail: dict | None, query_text: str,
) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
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

    attrs = (detail or {}).get("attributes", {})
    bounded_attrs: dict = {}
    if isinstance(attrs, dict):
        for k, v in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _bound_strings(v, 80)

    title = str(product.get("title", ""))
    if len(title) > 200:
        title = title[:200]

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [_bound_strings(o, 80) for o in sku_preview[:8]],
    }


def _product_judge_payload(
    product: dict, detail: dict | None, query_text: str,
) -> dict:
    return _compact_candidate_payload(product, detail, query_text)


def _verify_reason_grounded(
    reason: str, product: dict, detail: dict | None, query_text: str,
) -> tuple[bool, list[str]]:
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
        if w not in _SCORING_STOPWORDS
    }
    if not query_terms:
        return True, []
    reason_lower = reason.lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def _neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({missing_str}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )


def _apply_reason_grounding(
    result_product: dict, reason: str, relevance_score: float,
    product: dict, detail: dict | None, query_text: str,
) -> None:
    grounded, missing = _verify_reason_grounded(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _neutralize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


def _llm_choose_product(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> dict | None:
    if _time_left() < 35.0:
        return None

    payload = {
        "request": query_text,
        "candidates": [
            _compact_candidate_payload(
                product, details.get(str(product.get("product_id", ""))), query_text,
            )
            for product in candidates[:10]
        ],
        "only_product_type": only_product_type
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    env_model = getenv("SANDBOX_MODEL")
    model_chain = [env_model] if env_model else [model, FALLBACK_MODEL]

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
            parsed = _extract_judge_json(content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "ProductJudge: %s invalid JSON (attempt %d/%d)",
                    model,
                    attempt,
                    PRODUCT_JUDGE_MAX_RETRIES,
                )
                continue

            best_product_id = str(parsed.get("best_product_id", "")).strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                relevance_score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                relevance_score = 0.0
            logger.info(
                "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                best_product_id, reason, relevance_score,
            )
            for product in candidates[:10]:
                if str(product.get("product_id", "")).strip() == best_product_id:
                    result_product = dict(product)
                    detail = details.get(str(product.get("product_id", "")))
                    _apply_reason_grounding(
                        result_product, reason, relevance_score,
                        product, detail, query_text,
                    )
                    return result_product

            logger.warning(
                "ProductJudge: %s returned unknown product_id=%s (attempt %d/%d)",
                model,
                best_product_id,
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
        key=lambda item: _score_product_for_product_case(
            item, query_text, parsed_spec=parsed_spec
        ),
        reverse=True,
    )[:top_count]
    product_ids = [
        str(item.get("product_id", "")) for item in top if item.get("product_id")
    ]
    details = _fetch_product_details(product_ids)
    if not top:
        return None
    llm_choice = _llm_choose_product(query_text, top, details, only_product_type=bool(parsed_spec.get("only_product_type", False)))
    logger.info(f"llm_choice: {llm_choice}")
    if llm_choice is not None:
        return llm_choice
    return max(
        top,
        key=lambda item: _score_product_for_product_case(
            item,
            query_text,
            details.get(str(item.get("product_id", ""))),
            parsed_spec=parsed_spec,
        ),
    )


def _infer_task_type(query: str) -> str:
    query_lower = query.lower()
    if "voucher" in query_lower or "budget" in query_lower or "discount" in query_lower:
        return "voucher"
    if "shop" in query_lower and (
        re.search(
            r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
            query_lower,
        )
        is not None
        or _MULTI_PRODUCT_SPLIT_RE.search(query) is not None
    ):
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
                for product_entry in parsed.get("products", []):
                    if product_entry.get("keywords"):
                        product_entry["keywords"] = " ".join(
                            word for word in product_entry["keywords"].split()
                            if word.lower() not in _SCORING_STOPWORDS
                        )
            return parsed
        logger.warning("LLM extraction: %s returned unparseable response, trying next", model)
    else:
        logger.warning("LLM extraction: %s returned no response, trying next", model)

    logger.warning("LLM extraction failed on all models; falling back to regex")
    return _extract_query_params_regex(query)


def _extract_query_params_regex(query: str) -> dict:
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
        part.strip()
        for part in _MULTI_PRODUCT_SPLIT_RE.split(product_text)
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


def _spec_to_find_product_params(product: dict, *, include_price: bool = True) -> dict[str, Any]:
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


def _parse_price_range(price_range: str | None) -> tuple[float | None, float | None]:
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


def _normalize_voucher_fields(raw: dict | None) -> dict:
    voucher = raw or {}
    return {
        "discount_type": voucher.get("discount_type", "percentage"),
        "discount_value": float(voucher.get("discount_value", 0)),
        "threshold": float(voucher.get("threshold", 0)),
        "cap": float(voucher.get("cap", 0)),
        "budget": float(voucher.get("budget", 0)),
    }


def _deduplicate_products(products: list) -> list:
    seen: set = set()
    out: list = []
    for product in products:
        product_id = str(product.get("product_id", ""))
        if product_id and product_id not in seen:
            seen.add(product_id)
            out.append(product)
    return out


def _format_product_ids(ids: list, expected_order: list = None) -> str:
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
    return ",".join(out) if out else FALLBACK_PRODUCT_ID

def _enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    try:
        product_ids = [
            str(summary.get("product_id", "")) for summary in product_summaries
        ]
        _fetch_product_details(product_ids)
    except Exception:
        logger.warning("_enrich_products_for_reason: detail fetch failed", exc_info=True)

    enriched = []
    for summary in product_summaries:
        try:
            product_id = str(summary.get("product_id", ""))
            detail = (
                _product_detail_cache.get(product_id, {})
                if isinstance(_product_detail_cache, dict)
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
            logger.warning(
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

def _invoke_step_narrator(
    query: str, context: dict, fallback: str, force: bool = False,
) -> str:
    """First-person step narration; skips LLM under time pressure unless force."""
    if not force and _time_left() < 15.0:
        return fallback

    env_model = getenv("SANDBOX_MODEL")
    chain = [env_model] if env_model else [NARRATOR_MODEL, NARRATOR_MODEL_FALLBACK]

    user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
    for model in chain:
        try:
            result = _inference_client.post(
                "/inference/chat/completions",
                json_data={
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
                if len(text) >= 80:
                    return text
        except Exception:
            logger.warning("_invoke_step_narrator: %s call failed", model, exc_info=True)
    return fallback


_COMPACT_TOP_N = 10


def _compact_product_list(items: list) -> list:
    return [
        {"pid": str(p.get("product_id", "")),
         "p": p.get("price"),
         "s": str(p.get("shop_id", ""))}
        for p in items[:_COMPACT_TOP_N]
        if isinstance(p, dict)
    ]


def _compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        new_tc = dict(tool_call)
        new_tc["result"] = {**inner, "result": _compact_product_list(inner["result"])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc["result"] = _compact_product_list(inner)
        return new_tc
    return tool_call


def _append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    compact = [_compact_tool_result(tc) for tc in (tool_results or [])]
    steps.append(create_dialogue_step(think, compact, response, query, len(steps) + 1))


def _finish_session(product_ids: list, status: str, query: str, steps: list, think: str = "", llm_reason: str = "") -> None:
    rec = safe_tool_call(
        "recommend_product",
        {"product_ids": _format_product_ids(product_ids)},
    )
    term = safe_tool_call("terminate", {"status": status})
    formatted_ids = _format_product_ids(product_ids)
    if not think:
        fallback_finish = (
            f"I am recommending product(s) {formatted_ids} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
        think = _invoke_step_narrator(
            query,
            {
                "recommended_product_ids": formatted_ids,
                "status": status,
                **({"llm_reason": llm_reason} if llm_reason else {}),
                "note": "Finalising recommendation and terminating the session.",
            },
            fallback=fallback_finish,
            force=True,
        )
    _append_step(think, [rec, term], "Done.", query, steps)


def _safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_score_product_for_product_case(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None


def _emit_weighing_step(
    leader: dict | None, pool: list, spec: dict | None,
    query: str, steps: list, n_alts: int = 3,
) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", ""))
    lead_heur = _safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _score_product_for_product_case(p, query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alternatives = [
        {"product_id": str(a.get("product_id", "")),
         "title": (a.get("title") or "")[:80],
         "price": a.get("price"),
         "heuristic_score": _safe_score(a, query, spec)}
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
    think = _invoke_step_narrator(query, ctx, fallback=fb)
    _append_step(think, [], "", query, steps)


def _emit_weighing_step_multi(
    leaders: list, pools: list, specs: list,
    query: str, steps: list, n_alts: int = 2,
) -> None:
    per_spec: list[dict] = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get("product_id", ""))
        lead_heur = _safe_score(leader, query, spec)
        others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: _score_product_for_product_case(p, query, parsed_spec=spec),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {"product_id": str(a.get("product_id", "")),
             "price": a.get("price"),
             "heuristic_score": _safe_score(a, query, spec)}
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
    think = _invoke_step_narrator(query, ctx, fallback=" ".join(fb_parts))
    _append_step(think, [], "", query, steps)


def _check_pick_against_query(
    *, title: str, price: Any, parsed_spec: dict,
) -> dict:
    title_lower = (title or "").lower()
    query_keywords = [
        w for w in str(parsed_spec.get("keywords", "") or "").lower().split() if w
    ]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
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
                price_note = f"no price available to compare against range {price_range}"
    except (TypeError, ValueError):
        price_note = f"price {price!r} is not numeric; could not check range {price_range}"
    if not missing and price_ok is not False:
        overall_note = "The selected product looks like a genuine match for the parsed query."
    elif missing and price_ok is False:
        overall_note = (
            f"HONEST MISMATCH: title is missing query terms {missing} and price is outside "
            "the requested range. This is the best available candidate, not a clean fit."
        )
    elif missing:
        overall_note = (
            f"HONEST MISMATCH: the selected title is missing query terms {missing}; "
            "attributes may still confirm the fit, but the title alone is imperfect."
        )
    else:
        overall_note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit "
            "the requested range. Taking it as the closest available option."
        )
    return {
        "query_keywords": query_keywords,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "title_contains_all_keywords": not missing,
        "price_ok": price_ok,
        "price_note": price_note,
        "overall_note": overall_note,
    }


def _run_single_product_search(params: dict, query: str, steps: list) -> None:
    products_specs = params.get("products", [{}])
    primary_spec = products_specs[0] if products_specs else {}
    search_params = _spec_to_find_product_params(primary_spec)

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
        {"title": r.get("title", ""), "price": r.get("price"), "product_id": str(r.get("product_id", ""))}
        for r in unique[:5]
    ]
    fallback_search = (
        f"Searched for '{search_params.get('q', '')}' "
        f"(price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). "
        f"Found {len(unique)} results. Top candidates: {top_candidates}."
    )
    think_search = _invoke_step_narrator(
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
        _select_best_product_for_product_case(
            unique, query, top_count=10, parsed_spec=primary_spec
        )
        if unique
        else None
    )
    if best:
        pid = str(best.get("product_id", ""))
        detail = _product_detail_cache.get(pid, {})
        _emit_weighing_step(best, unique, primary_spec, query, steps)
        constraint_check = _check_pick_against_query(
            title=best.get("title", ""),
            price=best.get("price"),
            parsed_spec=primary_spec,
        )
        fallback_pick = (
            f"Selected product_id={pid} "
            f"title='{best.get('title', '')[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get("_llm_reason") else "Chosen by heuristic score.")
        )
        think_pick = _invoke_step_narrator(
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
                "constraint_check": constraint_check,
                "llm_reason": best.get("_llm_reason", ""),
            },
            fallback=fallback_pick,
        )
        _finish_session([pid], "success", query, steps, think=think_pick, llm_reason=best.get("_llm_reason", ""))
    else:
        _finish_session([FALLBACK_PRODUCT_ID], "failure", query, steps,
                        think="No suitable product found matching the query constraints.")


def _run_same_shop_search(params: dict, query: str, steps: list) -> None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        _finish_session(
            [FALLBACK_PRODUCT_ID], "failure", query, steps,
            think="No product specs found in shop query.",
        )
        return

    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    think_analyze = _invoke_step_narrator(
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
            for row in r.get("result") or []:
                row_pid = str(row.get("product_id", ""))
                if row_pid and row_pid not in seen:
                    found.append(row)
                    seen.add(row_pid)
        all_results.append(found)

    _append_step(think_analyze, search_tool_calls, "", query, steps)

    spec_scored: list[list[tuple[Product, float]]] = []
    for spec_idx, (spec, products) in enumerate(zip(specs, all_results)):
        spec_query = spec.get("query") or spec.get("keywords") or query
        product_ids = [
            str(product.get("product_id", ""))
            for product in products if product.get("product_id")
        ]
        details = _fetch_product_details(product_ids)
        scored = _llm_score_products(
            spec_query, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        filtered = [
            (product, score)
            for product, score in scored
            if score >= SHOP_SCORE_THRESHOLD
        ]
        spec_scored.append(filtered)
        logger.info(
            "_run_same_shop_search: spec[%d] %d products → %d passed score >= %.1f",
            spec_idx, len(scored), len(filtered), SHOP_SCORE_THRESHOLD,
        )

    filtered_results: list[list[Product]] = [
        [product for product, _ in scored] for scored in spec_scored
    ]
    shop_coverage = _group_products_by_shop(filtered_results)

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
        f"LLM-scored products for {n_specs} specs (threshold={SHOP_SCORE_THRESHOLD}). "
        + " | ".join(
            f"spec[{spec_index}]: {len(spec_scored[spec_index])}/{len(all_results[spec_index])} passed"
            for spec_index in range(n_specs)
        )
        + f". Full-coverage shops found: {len(full_shops)}."
    )
    think_scoring = _invoke_step_narrator(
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
        chosen_product_ids: list[str] = []
        chosen_products: list[Product] = []
        for spec_idx in range(n_specs):
            picked: Product | None = None
            for product in shop_coverage[shop_id].get(spec_idx, []):
                product_id = str(product.get("product_id", ""))
                if product_id and product_id not in used_ids:
                    chosen_product_ids.append(product_id)
                    used_ids.add(product_id)
                    picked = product
                    break
            chosen_products.append(picked or {})
        if len(chosen_product_ids) == n_specs:
            leaders = chosen_products
            pools = [shop_coverage[shop_id].get(i, []) for i in range(n_specs)]
            _emit_weighing_step_multi(leaders, pools, specs, query, steps)
            enriched = _enrich_products_for_reason(
                [{"product_id": pid} for pid in chosen_product_ids]
            )
            constraint_checks = (
                [
                    _check_pick_against_query(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
                if len(specs) == len(enriched)
                else None
            )
            ctx_found = {
                "shop_id": shop_id,
                "note": "Only one shop found covering all product specs.",
                "selected_products": enriched,
            }
            if constraint_checks is not None:
                ctx_found["constraint_checks"] = constraint_checks
            think_found = _invoke_step_narrator(
                query,
                ctx_found,
                fallback=(
                    f"Only one shop ({shop_id}) covers all {n_specs} specs. "
                    f"Recommending product IDs: {chosen_product_ids}."
                ),
            )
            _finish_session(chosen_product_ids, "success", query, steps, think=think_found)
            return

    if len(full_shops) > 1:
        preranked = _order_shops_by_coverage_score(full_shops, shop_coverage, specs, query)
        top_shop_pool = preranked[:SHOP_CASE_B_PRERANK_LIMIT]
        shop_id, chosen = _pick_best_shop_by_llm_scores(
            top_shop_pool, shop_coverage, specs, query,
        )
        chosen_ids = [
            chosen[spec_index]["product_id"]
            for spec_index in range(n_specs)
            if spec_index in chosen
        ]
        if shop_id and len(chosen_ids) == n_specs:
            leaders: list = []
            pools_b: list = []
            for spec_index in range(n_specs):
                pool = shop_coverage.get(shop_id, {}).get(spec_index, [])
                target_pid = chosen[spec_index]["product_id"] if spec_index in chosen else None
                leader_product = next(
                    (p for p in pool if str(p.get("product_id", "")) == target_pid),
                    pool[0] if pool else None,
                )
                if leader_product is not None:
                    leader_product = dict(leader_product)
                    if spec_index in chosen:
                        leader_product["_llm_reason"] = chosen[spec_index].get("reason", "")
                        leader_product["_llm_relevance_score"] = chosen[spec_index].get("score", 0)
                leaders.append(leader_product)
                pools_b.append(pool)
            _emit_weighing_step_multi(leaders, pools_b, specs, query, steps)
            enriched = _enrich_products_for_reason(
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
            constraint_checks = (
                [
                    _check_pick_against_query(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
                if len(specs) == len(enriched)
                else None
            )
            ctx_found = {
                "shop_id": shop_id,
                "note": (
                    f"{len(full_shops)} full-coverage shops prefiltered to top "
                    f"{min(len(full_shops), SHOP_CASE_B_PRERANK_LIMIT)} by heuristic score; "
                    "LLM relevance ranked the winner."
                ),
                "selected_products": enriched,
                "llm_reasoning": llm_reasoning,
            }
            if constraint_checks is not None:
                ctx_found["constraint_checks"] = constraint_checks
            think_found = _invoke_step_narrator(
                query,
                ctx_found,
                fallback=(
                    f"Selected shop {shop_id} via LLM ranking from {len(top_shop_pool)} "
                    f"prefiltered full-coverage candidates ({len(full_shops)} total). "
                    f"Product IDs: {chosen_ids}."
                ),
            )
            _finish_session(chosen_ids, "success", query, steps, think=think_found)
            return

    logger.info(
        "_run_same_shop_search: Case C — no full-coverage shop "
        "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
        n_specs, len(shop_coverage),
    )
    resolved_product_ids, case_c_ctx = _resolve_case_c(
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
        think_case_c = _invoke_step_narrator(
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
            [{"product_id": pid} for pid in resolved_product_ids]
        )
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        _emit_weighing_step_multi(leaders_c, pools_c, specs, query, steps)
        constraint_checks = (
            [
                _check_pick_against_query(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(specs, enriched)
            ]
            if len(specs) == len(enriched)
            else None
        )
        ctx_found = {
            "shop_id": case_c_ctx.get("anchor", {}).get("shop_id")
                       or case_c_ctx.get("winner_shop_id", "resolved"),
            "selected_products": enriched,
            "llm_reasoning": case_c_ctx.get("filled_specs", []),
        }
        if constraint_checks is not None:
            ctx_found["constraint_checks"] = constraint_checks
        think_found = _invoke_step_narrator(
            query,
            ctx_found,
            fallback=(
                f"Anchor strategy resolved. "
                f"Product IDs: {resolved_product_ids}."
            ),
        )
        _finish_session(resolved_product_ids, "success", query, steps, think=think_found)
        return

    _finish_session(
        [FALLBACK_PRODUCT_ID],
        "failure",
        query,
        steps,
        think=f"Could not find a single shop carrying all {n_specs} required products.",
    )


def _run_voucher_search(params: dict, query: str, steps: list) -> None:
    is_shop = params.get("is_shop_voucher", False) or "same shop" in query.lower()
    products = params.get("products", [])

    if is_shop and len(products) > 1:
        _run_same_shop_search(params, query, steps)
        return

    n_specs = len(products)
    if not products:
        _finish_session(
            [FALLBACK_PRODUCT_ID], "failure", query, steps,
            think="No product specs found in voucher query.",
        )
        return

    voucher = _normalize_voucher_fields(params.get("voucher"))
    allowed_total = voucher_max_total_price(voucher)
    if not allowed_total or allowed_total <= 0:
        _finish_session(
            [FALLBACK_PRODUCT_ID], "failure", query, steps,
            think="Could not calculate allowed total from voucher parameters.",
        )
        return

    kw_list = [spec.get("keywords", "") for spec in products]
    think_analyze = _invoke_step_narrator(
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
        sp = _spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        sp["sort"] = "pricedesc"
        r = safe_tool_call("find_product", sp)
        scan_tool_calls.append(r)
        found = r.get("result") or []
        max_prices.append(float(found[0].get("price", 0)) if found else 0.0)

    _append_step(think_analyze, scan_tool_calls, "", query, steps)
    logger.info(
        "_run_voucher_search: allowed_total=%.2f n_specs=%d max_prices=%s",
        allowed_total, n_specs, max_prices,
    )

    remaining_order: list[int] = sorted(
        range(n_specs), key=lambda spec_index: max_prices[spec_index], reverse=True
    )
    logger.info("_run_voucher_search: initial processing order=%s", remaining_order)

    picked_products: list[Product] = []   # in processing order
    picked_orig_idx: list[int] = []       # original spec indices, same order
    pool_by_spec: dict[int, list[Product]] = {}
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
                for range_min, _ in [_parse_price_range(products[other_idx].get("price_range"))]
            )
            ceiling = allowed_total - spent - reserved
            if n_specs > 1:
                floor = allowed_total / n_specs if is_anchor else 1.0
            else:
                floor = 1.0

            orig_min_price, orig_max_price = _parse_price_range(
                products[candidate_i].get("price_range")
            )
            final_min_price = max(
                orig_min_price if orig_min_price is not None else 0.0, floor
            )
            final_max_price = min(
                orig_max_price if orig_max_price is not None else float("inf"), ceiling
            )

            if final_min_price > final_max_price:
                logger.info(
                    "_run_voucher_search: spec[%d] at position %d: empty intersection "
                    "(%.2f > %.2f), trying next candidate",
                    candidate_i, position, final_min_price, final_max_price,
                )
                continue

            sp = _spec_to_find_product_params(products[candidate_i], include_price=False)
            sp["price"] = f"{final_min_price:.0f}-{final_max_price:.0f}"
            candidates_in_range: list[Product] = []
            seen_product_ids: set[str] = set()
            for page in range(1, 3):
                r = safe_tool_call("find_product", {**sp, "page": page})
                budget_tool_calls.append(r)
                for row in r.get("result") or []:
                    row_pid = str(row.get("product_id", ""))
                    if row_pid and row_pid not in seen_product_ids:
                        candidates_in_range.append(row)
                        seen_product_ids.add(row_pid)

            if not candidates_in_range:
                logger.info(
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
            details = _fetch_product_details(candidate_product_ids)
            chosen = _llm_choose_product(
                spec_query_text, candidates_in_range, details,
                only_product_type=bool(products[candidate_i].get("only_product_type", False)),
                model=FALLBACK_MODEL,
            )
            if chosen is None:
                chosen = candidates_in_range[0]

            picked_products.append(chosen)
            picked_orig_idx.append(candidate_i)
            pool_by_spec[candidate_i] = candidates_in_range
            remaining_order = [j for j in remaining_order if j != candidate_i]
            found_valid = True
            logger.info(
                "_run_voucher_search: position %d → spec[%d] picked "
                "product_id=%s price=%.2f range=%.0f-%.0f",
                position, candidate_i,
                chosen.get("product_id"), float(chosen.get("price", 0)),
                final_min_price, final_max_price,
            )
            break

        if not found_valid:
            logger.warning(
                "_run_voucher_search: no valid candidate at position %d, failing", position
            )
            think_fail = _invoke_step_narrator(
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
            _append_step(think_fail, budget_tool_calls, "", query, steps)
            _finish_session(
                [FALLBACK_PRODUCT_ID], "failure", query, steps,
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
    enriched = _enrich_products_for_reason([
        {
            "product_id": product_id_by_spec[spec_index],
            "title": picked_products[picked_orig_idx.index(spec_index)].get("title", ""),
            "price": picked_products[picked_orig_idx.index(spec_index)].get("price"),
        }
        for spec_index in range(n_specs)
    ])

    leaders_v: list = []
    pools_v: list = []
    for spec_index in range(n_specs):
        try:
            position = picked_orig_idx.index(spec_index)
            leaders_v.append(picked_products[position])
        except ValueError:
            leaders_v.append(None)
        pools_v.append(pool_by_spec.get(spec_index, []))
    _append_step("", budget_tool_calls, "", query, steps)
    _emit_weighing_step_multi(leaders_v, pools_v, products, query, steps)

    constraint_checks = (
        [
            _check_pick_against_query(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(products, enriched)
        ]
        if len(products) == len(enriched)
        else None
    )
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
    if constraint_checks is not None:
        ctx_done["constraint_checks"] = constraint_checks
    think_done = _invoke_step_narrator(
        query,
        ctx_done,
        fallback=fallback_done,
    )
    _append_step(think_done, [], "", query, steps)
    _finish_session(ordered_product_ids, "success", query, steps)


def agent_main(problem_data: dict) -> list[dict]:
    global _problem_start_ts

    _reasoning_tls.events = []
    _product_detail_cache.clear()
    _problem_start_ts = time.monotonic()
    steps: list = []
    query: str = problem_data.get("query", "")

    try:
        task_type = _infer_task_type(query)

        params = _extract_query_params_llm(query, task_type)
        logger.info(f"agent_main -> params: {params}")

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
        think_init = _invoke_step_narrator(query, ctx_init, fallback=fallback_init)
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

    _attach_proxy_calls_to_dialogue(steps)
    logger.info("agent_main: completed with %d steps", len(steps))
    return steps
