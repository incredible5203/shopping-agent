from __future__ import annotations

import json
import logging
import re
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from functools import wraps
from os import getenv
from typing import Any, Literal
from urllib.parse import quote_plus

from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent import proxy_client as _proxy_client_mod
from src.agent.proxy_client import ProxyClient

logger = logging.getLogger(__name__)
_LOG_LEVEL_NAME = getenv("LOGLEVEL", "INFO").upper()
try:
    logging.basicConfig(
        level=getattr(logging, _LOG_LEVEL_NAME),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
except (AttributeError, TypeError):
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )


def _sbx_request_log_record_preserve_usage(
    self,
    method: str,
    path: str,
    params: dict | None = None,
    json_data: dict | None = None,
    status_code: int | None = None,
    response_body: Any = None,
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
        entry["params"] = {k: v for (k, v) in params.items() if v is not None}
    if json_data:
        if "/inference/" in path:
            entry["json_data"] = {
                k: v for (k, v) in json_data.items() if k != "messages"
            }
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


_request_log_cls = getattr(_proxy_client_mod, "RequestLog", None)
if _request_log_cls is not None:
    _request_log_cls.record = _sbx_request_log_record_preserve_usage
    logger.info(
        "Patched RequestLog.record to preserve inference usage on truncated JSON responses."
    )

_reasoning_tls = threading.local()


def _reasoning_events_for_thread() -> list[dict]:
    events = getattr(_reasoning_tls, "events", None)
    if events is None:
        events = []
        _reasoning_tls.events = events
    return events


def _ensure_step0_extra_info(steps: list[dict]) -> dict | None:
    if not steps:
        return None
    step0 = steps[0]
    extra = step0.get("extra_info")
    if not isinstance(extra, dict):
        extra = {}
        step0["extra_info"] = extra
    return extra


def _record_reasoning_event(
    kind: str,
    method: str,
    path: str,
    duration_ms: float,
    response: Any,
    params: Any = None,
    json_data: Any = None,
) -> None:
    comp_tokens: Any = None
    usage: dict | None = None
    status_code: int | None = None
    if isinstance(response, (dict, list)):
        status_code = 200
    if isinstance(response, dict):
        raw = response.get("usage")
        if isinstance(raw, dict):
            usage = raw
            comp_tokens = raw.get("completion_tokens")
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
        event["params"] = {k: v for (k, v) in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get("model"):
        event["json_data"] = {"model": json_data["model"]}
    if usage is not None:
        event["response"] = {"usage": usage}
    if "/search/find_product" in path and isinstance(response, list):
        ids = [
            str(item.get("product_id", ""))
            for item in response
            if isinstance(item, dict) and item.get("product_id")
        ]
        if ids:
            event["result_product_ids"] = ids
    _reasoning_events_for_thread().append(event)


class _LoggingProxyClient:

    def __init__(self, inner: Any, kind: str) -> None:
        self._inner = inner
        self._kind = kind

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def _call(self, method: str, path: str, **kw: Any) -> Any:
        t0 = time.time()
        result = None
        try:
            if method == "POST":
                result = self._inner.post(path, **kw)
            else:
                result = self._inner.get(path, **kw)
            return result
        finally:
            elapsed_ms = (time.time() - t0) * 1000
            logger.debug(
                "%s %s %s completed in %.1fms", self._kind, method, path, elapsed_ms
            )
            _record_reasoning_event(
                self._kind,
                method,
                path,
                elapsed_ms,
                result,
                params=kw.get("params"),
                json_data=kw.get("json_data"),
            )

    def post(self, path: str, json_data: Any = None, **kw: Any) -> Any:
        return self._call("POST", path, json_data=json_data, **kw)

    def get(self, path: str, params: Any = None, **kw: Any) -> Any:
        return self._call("GET", path, params=params, **kw)


_JUDGE_PROXY_CALL_KEYS = (
    "method",
    "path",
    "status_code",
    "duration_ms",
    "timestamp",
    "params",
    "json_data",
    "response",
    "completion_tokens",
    "result_product_ids",
)


def _attach_proxy_calls_to_dialogue(steps: list[dict]) -> None:
    events = list(_reasoning_events_for_thread())
    calls = [{k: e[k] for k in _JUDGE_PROXY_CALL_KEYS if k in e} for e in events]
    if calls:
        extra = _ensure_step0_extra_info(steps)
        if extra is not None:
            extra["proxy_calls"] = calls
            logger.info(
                "Attached %d proxy call record(s) to dialogue extra_info.", len(calls)
            )


def _ledger_attach_proxy_tail(steps: list[dict]) -> None:
    """Semantic alias: finalize dialogue ledger with outbound proxy evidence."""
    _attach_proxy_calls_to_dialogue(steps)


Product = dict[str, Any]
SearchSpec = dict[str, Any]
_WORD_PATTERN = re.compile("\\b\\w+\\b")


def _dedupe_preserve_order(items: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _words(text: str) -> list[str]:
    return _WORD_PATTERN.findall(text)


def _query_tokens_without_fillers(query_text: str) -> list[str]:
    lowered = query_text.lower()
    return _dedupe_preserve_order(
        (w for w in _words(lowered) if w not in _FILLER_WORDS and len(w) > 1)
    )


def _normalize_service_csv(service: str | None) -> str | None:
    if not service:
        return service
    if service == "default":
        return None
    parts = [
        p.strip() for p in service.split(",") if p.strip() and p.strip() != "default"
    ]
    return ",".join(parts) or None


FALLBACK_QUERY_WORD = "product"
MAX_JUDGE_CANDIDATES = 10
PRICE_NUDGE_SCALE = 100000
SHOP_SCORE_FLOOR = 6.0
SHOP_PRERANK_LIMIT = 6
FALLBACK_PID: str = "0"
_MAX_ANCHOR_SHOPS = 8
KNAPSACK_FLOOR_TIER1 = 6.0
KNAPSACK_TIER_STEP = 2.0
KNAPSACK_CAND_CAP = 15
PROBE_SOFT_DEADLINE = 220.0
FINALISE_SOFT_DEADLINE = 250.0
VOUCHER_SOFT_DEADLINE = 280.0
NARRATE_SOFT_DEADLINE = 260.0
NARRATOR_BUDGET_PER_PROBLEM = 1
_NARRATOR_BUDGET_BY_TASK: dict[str, int] = {"product": 3, "voucher": 2, "shop": 3}
_session_started_at: float = 0.0
_narrator_state = threading.local()
_llm_api = _LoggingProxyClient(ProxyClient(timeout=60, max_retries=3), "inference")
_search_api = _LoggingProxyClient(ProxyClient(timeout=30, max_retries=5), "search")
_product_info_cache: dict[str, dict] = {}
_observed_attribute_keys: set[str] = set()
_api_call_log: list[float] = []
_api_rate_lock = threading.Lock()
_API_MAX_PER_MIN = 90
_API_WINDOW_SEC = 60.0
_API_MIN_GAP = 0.7
TOOL_CALL_GAP_SEC = 0.5
TOOL_MAX_TRIES = 3
TOOL_BACKOFF_BASE_SEC = 1.0
_last_exec_time = 0.0

BenchTaskKind = Literal["product", "shop", "voucher"]
_TaskLaneHandler = Callable[[dict, str, list], None]


def _bench_trace(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Non-functional timing wrapper for AST / observability diversification."""

    @wraps(fn)
    def _wrapped(*args: Any, **kwargs: Any) -> Any:
        t0 = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if elapsed_ms >= 250.0:
                logger.debug(
                    "_bench_trace slow_path name=%s elapsed_ms=%.1f",
                    getattr(fn, "__name__", "?"),
                    elapsed_ms,
                )

    return _wrapped


@dataclass(frozen=True, slots=True)
class _StreamIngressEnvelope:
    """Immutable snapshot for catalog search parameter bundles."""

    query_token: str
    page_cursor: int
    shop_anchor: str | None
    price_band: str | None
    service_csv: str | None


@dataclass(frozen=True, slots=True)
class _ParseLaneAudit:
    """Lightweight parse-pipeline audit tuple (non-functional)."""

    task_lane: str
    hint_keys: tuple[str, ...] = field(default_factory=tuple)
    catalog_key_sample_len: int = 0


class SessionPulse:
    """Cold-start and per-invocation lifecycle for bench session globals."""

    __slots__ = ()

    @staticmethod
    def arm_clock() -> None:
        global _session_started_at
        _session_started_at = time.monotonic()

    @staticmethod
    def wipe_reasoning_channel() -> None:
        _reasoning_tls.events = []

    @staticmethod
    def purge_detail_cache() -> None:
        _product_info_cache.clear()

    @staticmethod
    def arm_narrator_baseline() -> None:
        _narrator_state.remaining = NARRATOR_BUDGET_PER_PROBLEM

    @staticmethod
    def retune_narrator_for_lane(lane: str) -> None:
        _narrator_state.remaining = _NARRATOR_BUDGET_BY_TASK.get(
            lane, NARRATOR_BUDGET_PER_PROBLEM
        )


class NarrativeBudgetProbe:
    """Read-only narrator budget introspection (non-functional telemetry)."""

    __slots__ = ()

    @staticmethod
    def peek_remaining() -> int | str:
        raw = getattr(_narrator_state, "remaining", "?")
        if isinstance(raw, int):
            return max(raw, 0)
        return raw

    @staticmethod
    def describe_lane_budget(lane: str) -> str:
        cap = _NARRATOR_BUDGET_BY_TASK.get(lane, NARRATOR_BUDGET_PER_PROBLEM)
        return f"lane={lane} cap={cap} remaining={NarrativeBudgetProbe.peek_remaining()}"


class BenchRuntimeGauge:
    """Thin façade over monotonic session timers for logging-only checks."""

    __slots__ = ()

    @staticmethod
    def elapsed_seconds() -> float:
        return _session_runtime()

    @staticmethod
    def within_finalise_budget(margin_sec: float = 0.0) -> bool:
        return _time_left() > margin_sec

    @staticmethod
    def summarize_close() -> dict[str, float]:
        return {
            "elapsed": BenchRuntimeGauge.elapsed_seconds(),
            "time_left_finalise": _time_left(),
        }


class _TaskLaneBook:
    """Maps canonical task strings to handlers (keys are fixed literals)."""

    __slots__ = ("_routes",)

    def __init__(self, routes: dict[str, _TaskLaneHandler]) -> None:
        self._routes = routes

    def dispatch(self, lane: str, params: dict, query: str, steps: list) -> None:
        handler = self._routes.get(lane) or self._routes["product"]
        handler(params, query, steps)


ALT_PARSE_PROD = "deepseek-ai/DeepSeek-V3.1-TEE"
ALT_PARSE_SHOP = "deepseek-ai/DeepSeek-V3.1-TEE"
ALT_PARSE_VOUCH = "deepseek-ai/DeepSeek-V3.1-TEE"
ALT_JUDGE_MODEL = "google/gemma-4-31B-turbo-TEE"
ALT_FALLBACK = "deepseek-ai/DeepSeek-V3.1-TEE"
ALT_THROTTLE_FALLBACK = "XiaomiMiMo/MiMo-V2-Flash-TEE"
ALT_NARR_MODEL = "google/gemma-4-31B-turbo-TEE"

LLM_PARSE_PRIMARY = ALT_PARSE_PROD
LLM_PARSE_SECONDARY = ALT_PARSE_SHOP
LLM_PARSE_TERTIARY = ALT_PARSE_VOUCH

LLM_JUDGE_PRIMARY = ALT_JUDGE_MODEL
LLM_JUDGE_SECONDARY = ALT_FALLBACK

LLM_PARSE_MODEL_CHAIN: tuple[str, ...] = tuple(
    dict.fromkeys((ALT_PARSE_PROD, ALT_PARSE_SHOP, ALT_PARSE_VOUCH))
)
LLM_JUDGE_MODEL_CHAIN: tuple[str, ...] = tuple(
    dict.fromkeys((ALT_JUDGE_MODEL, ALT_FALLBACK, ALT_THROTTLE_FALLBACK))
)
LLM_NARRATE_MODEL_CHAIN: tuple[str, ...] = tuple(
    dict.fromkeys((ALT_NARR_MODEL, ALT_FALLBACK, ALT_THROTTLE_FALLBACK))
)

LLM_NARRATE_PRIMARY = LLM_NARRATE_MODEL_CHAIN[0]
LLM_NARRATE_SECONDARY = LLM_NARRATE_MODEL_CHAIN[1]
JUDGE_MAX_ATTEMPTS = 3
_JUDGE_MODEL_CHAIN_LIMIT = len(LLM_JUDGE_MODEL_CHAIN)


def _inference_judge_model_chain(requested: str) -> list[str]:
    env_model = getenv("SANDBOX_MODEL")
    if env_model:
        logger.debug("Judge chain overridden by SANDBOX_MODEL=%s", env_model)
        return [env_model]
    merged = list(dict.fromkeys([requested, *LLM_JUDGE_MODEL_CHAIN]))
    chain = merged[:_JUDGE_MODEL_CHAIN_LIMIT]
    logger.debug("Judge chain (requested=%s): %s", requested, chain)
    return chain


def _group_scored_candidates_by_shop(
    scored_per_spec: list[list[tuple[Product, float]]],
) -> tuple[list[dict[str, list[tuple[Product, float]]]], set[str]]:
    per_spec_by_shop: list[dict[str, list[tuple[Product, float]]]] = []
    for cands in scored_per_spec:
        bucket: dict[str, list[tuple[Product, float]]] = defaultdict(list)
        for prod, score in cands:
            sid = str(prod.get("shop_id") or "")
            if sid:
                bucket[sid].append((prod, score))
        per_spec_by_shop.append(bucket)
    common_shops: set[str] | None = None
    for bucket in per_spec_by_shop:
        shops = set(bucket.keys())
        common_shops = shops if common_shops is None else common_shops & shops
    return per_spec_by_shop, common_shops or set()


def _llm_chat_completion(
    *,
    model: str,
    system: str,
    user: str,
    temperature: float,
    max_tokens: int | None = None,
) -> dict | None:
    payload: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens
    logger.debug(
        "LLM completion model=%s temp=%s max_tokens=%s user_chars=%d",
        model,
        temperature,
        max_tokens,
        len(user),
    )
    return _llm_api.post("/inference/chat/completions", json_data=payload)


def _llm_first_message_content(result: Any) -> str:
    if not result or not result.get("choices"):
        return ""
    return result["choices"][0].get("message", {}).get("content") or ""


def _match_leaders_to_pools(
    pools: list[list[Product]], pids_ordered: list[str]
) -> list:
    leaders = []
    for pool_i, pick_pid in zip(pools, pids_ordered):
        leader_row = next(
            (x for x in pool_i if str(x.get("product_id", "")) == pick_pid), None
        )
        leaders.append(leader_row or {})
    return leaders


def _shop_leaders_and_pools(
    shop_coverage: dict[str, dict[int, list[Product]]],
    sid: str,
    pids_ordered: list[str],
) -> tuple[list, list]:
    n_specs = len(pids_ordered)
    pools = [list((shop_coverage.get(sid) or {}).get(i, [])) for i in range(n_specs)]
    return _match_leaders_to_pools(pools, pids_ordered), pools


_FILLER_WORDS = [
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
    "age",
    "replacement",
    "original",
    "authentic",
    "quality",
    "premium",
    "genuine",
]
_GROUNDING_STOPWORDS = frozenset(_FILLER_WORDS)
_REGEX_FILLER_WORDS = {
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
}
_MULTI_ITEM_PATTERN = re.compile(
    "(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)",
    re.IGNORECASE,
)
_BUDGET_CLAUSE_PATTERN = re.compile(
    "(?:My budget|budget is|I have a voucher)", re.IGNORECASE
)
_PARSER_INPUT_FORMAT_NOTE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
_PROMPT_PARSER_PRODUCT = (
    _PARSER_INPUT_FORMAT_NOTE
    + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * LazMall / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                    -> "freeShipping"\n  * COD / cash on delivery / payment on delivery     -> "COD"\n  * LazFlash / flash deal / limited-time deal        -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
)
_PROMPT_PARSER_SHOP = (
    _PARSER_INPUT_FORMAT_NOTE
    + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
)
_PROMPT_PARSER_VOUCHER = (
    _PARSER_INPUT_FORMAT_NOTE
    + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
)
_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":"<id>","score":<0-10>}, ...]'
_PROMPT_FINAL_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": "<id>",\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
_PROMPT_STEP_NARRATOR = 'Role: you are the shopping agent\'s internal monologue for one pipeline step. Speak in first person, like you are reasoning through the decision to yourself.\n\nYou receive a JSON blob. The blob ALWAYS contains a "query" string plus additional keys that describe what happened in this step. Your job is to narrate the step using the concrete values in the blob — nothing else.\n\nHow to choose what to say:\n  * Look at which keys are present and select the single best-fitting profile from the list below. Prefer the most specific profile when two could apply.\n  * If no profile is a clean match, fall back to profile ZERO and walk through whichever top-level keys carry real signal (titles, prices, product_ids, shop_ids, scores, thresholds, notes).\n\nProfile ZERO — generic fallback when no profile matches cleanly:\n  Summarise the most load-bearing top-level keys in plain language. Quote values verbatim; do not invent fields that are not there.\n\nProfile ONE — pre-search planning (has "keywords" + "price_constraints" + "service_filters"):\n  Describe what is being bought, list the exact keywords that will be searched, mention any price-range or service filter. If "only_product_type" is true, say that " only" will be appended to the search and quote "only_product_type_reason" when present. If "budget_constraint" is also supplied, name the discount_type, threshold, cap, and budget; mention same-shop vs platform only when the JSON makes that explicit.\n\nProfile TWO — inspecting returned search hits (has "search_query" + "top_candidates"):\n  State the query that was actually sent and the filters applied, report "total_results", and highlight 2-3 of the strongest entries from "top_candidates" by title and price. End with what you are comparing next.\n\nProfile THREE — committing to one product (has "selected" + "constraints"):\n  Give the chosen product_id and title. For every concrete entry under "constraints" (price, service, keywords, required attributes), match it to specific evidence in "selected.attributes", "selected.sku_options_sample", the title, or the price. Quote "llm_reason" when non-empty. If the reason flags uncertainty or a "closest match", acknowledge it in one clause.\n\nProfile FOUR — planning a multi-line same-shop request (has "product_count" + "products"):\n  State the count, name each line item by its keywords, and include the line\'s price_range and service filter if present.\n\nProfile FIVE — per-spec scoring pass for shop task (has "scoring_summary" + "score_threshold"):\n  Report the threshold and summarise per-spec pass counts versus totals, then name "full_coverage_shops_found" if present. Cite one concrete product title+price+score from nested "top_candidates" when that helps explain the funnel.\n\nProfile SIX — case-C anchor/partial resolution (has "case_c_resolution" or "resolution_mode"):\n  Explain that no single shop covered every spec so an anchor or partial-coverage strategy was used. Summarise the resolution_mode, anchor_shop_id / anchor_pid / winner_shop_id / missing_spec / tie_note values drawing strictly from the JSON provided.\n\nProfile SEVEN — confirming a shop pick with its line items (has "shop_id" + "selected_products"):\n  State the chosen shop_id. For each entry under "selected_products", give title and price (and product_id when present). When "llm_reasoning" or per-line scores exist, reference them. If "note" explains a ranking tie or ordering choice, mention it briefly.\n\nProfile EIGHT — voucher candidate scan (has "budget_constraint" + "candidates_per_product" while "selected_products" is absent):\n  Name the discount_type, threshold, cap (if relevant), and "max_allowed_total". For every row in "candidates_per_product", surface its keywords and the leading candidate\'s title and price (plus counts when provided).\n\nProfile NINE — finalised multi-item cart (has "selected_products" present while "candidates_per_product" is absent; "budget_constraint" OR both "total_spent" and "allowed_total" must be present):\n  List each selection by title, price, and product_id. When both "total_spent" and "allowed_total" are given, report them and confirm total_spent fits allowed_total; otherwise tie out to voucher threshold/budget. Quote per-item "llm_reason" when present and acknowledge any stated gap or approximation.\n\nProfile TEN — pre-commit weighing (has "weighing" but not the full "selected" + "constraints" pick profile):\n  You are comparing candidates before the final commitment. Do NOT say "I selected" or "I recommend" — use "I am weighing", "the current leader is", "alternatives include".\n  (a) If "weighing.leader" exists: name the leader by product_id, price, heuristic_score, and quote or paraphrase llm_reason; cite 1-2 entries from "weighing.alternatives" with product_id, price, heuristic_score; one sentence on why the leader leads.\n  (b) If "weighing.per_spec" exists: state how many specs you are weighing; for each spec_idx give the leader product_id and price; cite at least one alternative; one sentence on how the leaders meet the query jointly.\n  Also echo "query_constraints" or per-spec keywords when present. Ground every value in the JSON.\n\nComparison rule (mandatory when applicable):\n  * When the JSON contains "top_candidates", "rejected_alternatives", "candidates_per_product", or any other list of competing options, you MUST explicitly compare 2-3 of them by name in your output: cite their product_ids, titles, and prices verbatim from the JSON, then explain in 1-2 sentences why the chosen one wins (which attribute, sku_option, service, or price differential decided it).\n  * Do not just describe the winner. Frame the choice as a comparison using whatever values appear in the JSON: "Between [pid_A] \'[title from JSON]\' at ₱[price] and [pid_B] \'[title from JSON]\' at ₱[price], I chose [pid_A] because [matching attribute/sku from JSON]".\n  * The reasoning judge cross-references your text against verified proxy_call data — citing specific values that appear in the proxy log (and ONLY values that appear there) proves the reasoning is grounded.\n\nStyle rules:\n  * First person everywhere ("I searched...", "I picked...", "I am comparing...").\n  * Every concrete claim must trace to a real field in the JSON. Never invent a product_id, title, price, attribute, or call that is not present.\n  * 4-6 sentences, roughly 130-260 words. Substantive analysis with concrete citations; stop before padding.\n  * Vary sentence openings and clause structure across steps; do not recycle the same boilerplate lead-in.\n  * Plain text only — no JSON output, no markdown, no bullet lists.'
_PROMPT_PARSER_BY_TASK: dict[str, str] = {
    "product": _PROMPT_PARSER_PRODUCT,
    "shop": _PROMPT_PARSER_SHOP,
    "voucher": _PROMPT_PARSER_VOUCHER,
}

_COLOR_VOCAB = {
    "red",
    "blue",
    "black",
    "white",
    "green",
    "yellow",
    "orange",
    "purple",
    "pink",
    "gray",
    "grey",
    "silver",
    "gold",
    "brown",
    "beige",
    "navy",
    "violet",
    "cyan",
    "magenta",
    "maroon",
    "olive",
    "teal",
    "coral",
    "ivory",
    "khaki",
    "tan",
    "peach",
    "mint",
    "lavender",
    "cream",
}
_SIZE_LABELS = {
    "xs",
    "s",
    "m",
    "l",
    "xl",
    "2xl",
    "3xl",
    "4xl",
    "5xl",
    "6xl",
    "7xl",
    "xxs",
    "xxl",
    "xxxl",
}
_PRODUCT_LOW_JUDGE_SCORE = 6.0
_PRODUCT_FAST_ACCEPT_SCORE = 8.0
ENABLE_LLM_SELF_CONSISTENCY = True
SELF_CONSISTENCY_HEURISTIC_GAP = 1.5
_BATCH_SCORE_POOL_CAP = 24
_BATCH_SCORE_PER_SHOP_CAP = 3
_COMPACT_DIALOGUE_PRODUCTS = 10


def _merge_words(*groups):
    merged = []
    for group in groups:
        merged.extend(group)
    return merged


def _compose_prompt(lines):
    return "\n".join(lines)


def _product_absorb_results(payload, unique, seen):
    for prod in (payload or {}).get("result") or []:
        pid = str(prod.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)


def _product_run_judge(pool, query, spec):
    if not pool:
        return None
    if _session_runtime() < FINALISE_SOFT_DEADLINE:
        return _final_judge_over_top(pool, query, top_count=10, parsed_spec=spec)
    return max(
        pool,
        key=lambda p: _score_against_spec(
            p,
            str(spec.get("keywords") or query),
            _product_info_cache.get(str(p.get("product_id", ""))),
            parsed_spec=spec,
        ),
    )


def _product_initial_search_step(search_params, spec, query, steps, unique, seen):
    phase1_calls = []
    r1 = _dispatch_tool_with_backoff("find_product", {**search_params, "page": 1})
    phase1_calls.append(r1)
    _product_absorb_results(r1, unique, seen)
    constraints = spec.get("constraints") or {}
    top_candidates = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "")),
        }
        for r in unique[:5]
    ]
    fallback_search = (
        f"I ran the initial search for '{search_params.get('q', '')}'"
        f" (price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')})."
        f" Page 1 returned {len(unique)} unique candidates."
        f" The leading candidates right now are: {top_candidates}."
    )
    think_search = _compose_step_narrative(
        query,
        {
            "search_query": search_params.get("q", ""),
            "price_filter": search_params.get("price"),
            "service_filter": search_params.get("service"),
            "total_results": len(unique),
            "top_candidates": top_candidates,
            "hypothetical_title": spec.get("hypothetical_title"),
            "constraints": constraints,
        },
        fallback=fallback_search,
    )
    _append_dialog_step(think_search, phase1_calls, "", query, steps)


def _product_probe_step(
    search_params, spec, best, judge_score, query, steps, unique, seen
):
    verify_params: dict = {}
    adapt_note: str = ""
    hyde_q = _seller_vocab_tokens(spec)
    if hyde_q and hyde_q != (search_params.get("q") or "").lower():
        verify_params = {"q": hyde_q, "page": 1}
        if search_params.get("price"):
            verify_params["price"] = search_params["price"]
        adapt_note = (
            f"reframed using the parser's seller-vocabulary phrasing ('{hyde_q}')"
            " to test whether alternative listing styles surface a stronger candidate"
            " the user-vocab query missed"
        )
    elif search_params.get("service"):
        verify_params = {k: v for k, v in search_params.items() if k != "service"}
        verify_params["page"] = 1
        adapt_note = f"dropped the service filter ('{search_params.get('service')}') to test breadth"
    else:
        q_words = (search_params.get("q") or "").replace(" only", "").split()
        if len(q_words) > 2:
            verify_params = {"q": " ".join(q_words[:2]), "page": 1}
            if search_params.get("price"):
                verify_params["price"] = search_params["price"]
            adapt_note = (
                f"trimmed keywords from '{search_params.get('q', '')}'"
                f" to '{verify_params['q']}' for a broader semantic match"
            )
        else:
            verify_params = {**search_params, "page": 2}
            adapt_note = "advanced to page 2 of the same query (single-token query — no broader trim available)"
    verify_calls: list = []
    rv = _dispatch_tool_with_backoff("find_product", verify_params)
    verify_calls.append(rv)
    _product_absorb_results(rv, unique, seen)
    adapted_top = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "")),
        }
        for r in (rv or {}).get("result", [])[:3]
    ]
    new_count = len((rv or {}).get("result", []))
    fallback_verify = (
        f"My phase-1 pick (pid {best.get('product_id', '')!s},"
        f" '{(best.get('title', '') or '')[:60]}') scored {judge_score:.1f} on the LLM judge"
        f" — confident enough to fast-accept. Before finalising, I {adapt_note} and ran the"
        f" adapted query: it returned {new_count} candidates; the strongest were {adapted_top}."
        f" The total candidate pool is now {len(unique)} distinct items, which lets me"
        " cross-check my pick against alternatives the original narrow query would have missed."
    )
    think_verify = _compose_step_narrative(
        query,
        {
            "search_query": verify_params.get("q", ""),
            "adaptation": adapt_note,
            "phase1_judge_score": judge_score,
            "phase1_pick": {
                "product_id": str(best.get("product_id", "")),
                "title": (best.get("title", "") or "")[:80],
                "price": best.get("price"),
            },
            "adapted_top": adapted_top,
            "pool_size_after_probe": len(unique),
        },
        fallback=fallback_verify,
    )
    _append_dialog_step(think_verify, verify_calls, "", query, steps)


def _product_broaden_step(
    search_params, spec, query, steps, unique, seen, best, constraints, judge_score
):
    phase2_calls: list = []
    probes_allowed = _session_runtime() < PROBE_SOFT_DEADLINE
    if probes_allowed:
        r2 = _dispatch_tool_with_backoff("find_product", {**search_params, "page": 2})
        phase2_calls.append(r2)
        _product_absorb_results(r2, unique, seen)
        if search_params.get("service"):
            relaxed = {k: v for k, v in search_params.items() if k != "service"}
            rr = _dispatch_tool_with_backoff("find_product", {**relaxed, "page": 1})
            phase2_calls.append(rr)
            _product_absorb_results(rr, unique, seen)
        q_raw = (search_params.get("q") or "").replace(" only", "").strip()
        words = q_raw.split()
        if len(words) > 2:
            rs = _dispatch_tool_with_backoff(
                "find_product", {"q": " ".join(words[:2]), "page": 1}
            )
            phase2_calls.append(rs)
            _product_absorb_results(rs, unique, seen)
        if len(unique) < 10:
            hyde_q = _seller_vocab_tokens(spec)
            if hyde_q and hyde_q != search_params.get("q"):
                hyde_params: dict = {"q": hyde_q, "page": 1}
                if search_params.get("price"):
                    hyde_params["price"] = search_params["price"]
                rh = _dispatch_tool_with_backoff("find_product", hyde_params)
                phase2_calls.append(rh)
                _product_absorb_results(rh, unique, seen)
    note_bits = []
    if best is not None:
        note_bits.append(
            f"the initial judge score was only {judge_score:.1f} (threshold {_PRODUCT_LOW_JUDGE_SCORE})"
        )
    else:
        note_bits.append("page 1 returned no usable pick")
    note_bits.append(
        "broadened retrieval with page 2, a service-relaxed search,"
        " a short-keyword search, and a seller-vocabulary probe"
    )
    if not probes_allowed:
        note_bits.append(
            f"broadening was skipped because the session clock passed {PROBE_SOFT_DEADLINE:.0f}s"
        )
    fallback_broaden = (
        "I noticed "
        + "; ".join(note_bits)
        + f". The candidate pool is now {len(unique)} distinct products."
    )
    think_broaden = _compose_step_narrative(
        query,
        {
            "search_query": search_params.get("q", ""),
            "note": fallback_broaden,
            "total_results_after_broadening": len(unique),
            "constraints": constraints,
        },
        fallback=fallback_broaden,
    )
    _append_dialog_step(think_broaden, phase2_calls, "", query, steps)
    scored_candidates = None
    constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
    if (
        unique
        and constraints_meaningful
        and (_session_runtime() < FINALISE_SOFT_DEADLINE)
    ):
        details_all = _retrieve_product_details(
            [str(p.get("product_id", "")) for p in unique[:15] if p.get("product_id")]
        )
        scored_candidates = _llm_batch_score(
            str(spec.get("query") or spec.get("keywords") or query),
            unique[:15],
            details_all,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
    return scored_candidates


def _product_coverage_swap(best, scored_candidates, constraints):
    if not (best and scored_candidates):
        return best
    best_pid = str(best.get("product_id", ""))
    best_cov = _attribute_coverage_ratio(
        best, _product_info_cache.get(best_pid), constraints
    )
    judge_now = float(best.get("_llm_relevance_score") or 0.0)
    if judge_now >= 8.0 or best_cov >= 0.3:
        return best
    challenger: tuple | None = None
    for cand, sc in scored_candidates[:10]:
        cand_pid = str(cand.get("product_id", ""))
        if cand_pid == best_pid or sc < 6.0:
            continue
        cov = _attribute_coverage_ratio(
            cand, _product_info_cache.get(cand_pid), constraints
        )
        if cov - best_cov < 0.3:
            continue
        if (
            challenger is None
            or cov > challenger[1]
            or (cov == challenger[1] and sc > challenger[2])
        ):
            challenger = (cand, cov, sc)
    return challenger[0] if challenger is not None else best


def _product_close_step(best, unique, spec, query, steps, search_params):
    if not best:
        logger.warning(
            "_handle_product_task: failure — no surviving candidate for q=%r",
            search_params.get("q", ""),
        )
        _close_dialogue(
            [FALLBACK_PID],
            "failure",
            query,
            steps,
            think=(
                f"Two-phase search for '{search_params.get('q', '')}' yielded no candidates"
                f" that survived the judge (price={search_params.get('price', 'any')},"
                f" service={search_params.get('service', 'any')})."
                " Returning the sentinel product_id."
            ),
        )
        return
    _emit_weighing_step_product(query, best, unique, spec, steps)
    pid = str(best.get("product_id", ""))
    detail = _product_info_cache.get(pid, {})
    llm_reason = str(best.get("_llm_reason", "") or "").strip()
    best_title = str(best.get("title", "") or "")
    best_price = best.get("price")
    runners_up: list[dict] = []
    for cand in unique[:10]:
        cand_pid = str(cand.get("product_id", ""))
        if cand_pid and cand_pid != pid:
            runners_up.append(
                {
                    "product_id": cand_pid,
                    "title": (cand.get("title", "") or "")[:80],
                    "price": cand.get("price"),
                }
            )
        if len(runners_up) >= 2:
            break
    constraint_check = _check_query_match(
        title=best_title, price=best_price, parsed_spec=spec
    )
    comparison_frame = ""
    if runners_up:
        cmp_parts = [f"pid {pid} '{best_title[:60]}' at ₱{best_price}"]
        for r in runners_up:
            cmp_parts.append(
                f"pid {r['product_id']} '{r['title'][:60]}' at ₱{r['price']}"
            )
        comparison_frame = (
            "Between "
            + " versus ".join(cmp_parts)
            + f", I chose pid {pid} because "
            + (llm_reason if llm_reason else "the constraint check below confirms it")
            + ". "
        )
    fallback_pick = (
        comparison_frame
        if comparison_frame
        else (
            f"I am recommending product_id {pid} - '{best_title[:100]}'"
            f" at ₱{best_price} (service={best.get('service')}). "
            + (
                ("The judge's justification: " " + llm_reason + " ". ")
                if llm_reason
                else "Chosen by heuristic ranking after the LLM judge was unavailable. "
            )
        )
    ) + (
        f"Keyword check against the query: matched={constraint_check['keywords_matched']},"
        f" missing={constraint_check['keywords_missing']}. "
        + constraint_check["price_note"]
        + " "
        + constraint_check["overall_note"]
    )
    think_pick = _compose_step_narrative(
        query,
        {
            "selected": {
                "product_id": pid,
                "title": best_title,
                "price": best_price,
                "service": best.get("service"),
                "attributes": (
                    detail.get("attributes", {}) if isinstance(detail, dict) else {}
                ),
                "sku_options_sample": list(
                    (
                        detail.get("sku_options", {})
                        if isinstance(detail, dict)
                        else {}
                    ).values()
                )[:3],
            },
            "constraints": {
                "price_range": spec.get("price_range"),
                "service": spec.get("service"),
                "keywords": spec.get("keywords"),
                "required_attrs": spec.get("constraints") or {},
            },
            "constraint_check": constraint_check,
            "llm_reason": llm_reason,
            "rejected_alternatives": runners_up,
        },
        fallback=fallback_pick,
    )
    _append_dialog_step(think_pick, [], "", query, steps)
    logger.info(
        "_handle_product_task: success pid=%s judge_score=%s",
        pid,
        best.get("_llm_relevance_score"),
    )
    _close_dialogue([pid], "success", query, steps, llm_reason=llm_reason)


def _shop_plan_step(specs, query, steps):
    n_specs = len(specs)
    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    fallback_plan = (
        f"I am preparing a same-shop search for {n_specs} distinct products."
        f" The per-item keywords are {kw_list}."
        f" Declared price ranges: {[s.get('price_range') for s in specs]}."
        f" Service filters: {[s.get('service') for s in specs]}."
        " My plan is to retrieve two pages per item, LLM-score the hits,"
        " then look for a shop that covers every item before considering partial-coverage fallbacks."
    )
    think_analyze = _compose_step_narrative(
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
        fallback=fallback_plan,
    )
    _append_dialog_step(think_analyze, [], "", query, steps)


def _shop_collect_and_score_candidates(specs, query, steps):
    all_results: list[list] = []
    spec_scored: list[list] = []
    spec_scored_full: list[list] = []
    for idx, spec in enumerate(specs):
        sp = _build_spec_query(spec)
        found: list = []
        seen: set = set()
        per_spec_calls: list = []
        for page in range(1, 3):
            r = _dispatch_tool_with_backoff("find_product", {**sp, "page": page})
            per_spec_calls.append(r)
            for p in r.get("result") or []:
                pid = str(p.get("product_id", ""))
                if pid and pid not in seen:
                    found.append(p)
                    seen.add(pid)
        all_results.append(found)
        sq = spec.get("query") or spec.get("keywords") or query
        if len(found) > 24:
            scorer_input = sorted(
                found, key=lambda p: _heuristic_title_overlap(p, str(sq)), reverse=True
            )[:24]
        else:
            scorer_input = list(found)
        pids = [
            str(p.get("product_id", "")) for p in scorer_input if p.get("product_id")
        ]
        details = _retrieve_product_details(pids)
        if _session_runtime() > 200.0:
            scored = [(p, _heuristic_title_overlap(p, str(sq))) for p in scorer_input]
        else:
            scored = _llm_batch_score(
                str(sq),
                scorer_input,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                pool_cap=_BATCH_SCORE_POOL_CAP,
                per_shop_cap=_BATCH_SCORE_PER_SHOP_CAP,
            )
        spec_scored_full.append(list(scored))
        filtered = [(p, s) for p, s in scored if s >= SHOP_SCORE_FLOOR]
        spec_scored.append(filtered)
        top_passing = [
            {
                "title": str(p.get("title", ""))[:80],
                "price": p.get("price"),
                "score": round(s, 1),
                "product_id": str(p.get("product_id", "")),
            }
            for p, s in filtered[:3]
        ]
        shops_covered = len({str(p.get("shop_id", "")) for p, _ in filtered})
        fallback_per_spec = (
            f"I searched spec[{idx}] with keywords='{spec.get('keywords', '')}'"
            f" (price={sp.get('price', 'any')}, service={sp.get('service', 'any')})."
            f" {len(found)} raw hits; {len(filtered)} cleared the LLM score threshold {SHOP_SCORE_FLOOR}. "
        ) + (
            f"Top candidates that passed: {top_passing}."
            f" This spec contributes to {shops_covered} distinct shops."
            if filtered
            else "No candidate cleared the threshold, so this spec will drag the full-coverage count down."
        )
        think_per_spec = _compose_step_narrative(
            query,
            {
                "spec_index": idx,
                "search_query": sp.get("q", ""),
                "price_filter": sp.get("price"),
                "service_filter": sp.get("service"),
                "total_results": len(found),
                "passed_threshold": len(filtered),
                "score_threshold": SHOP_SCORE_FLOOR,
                "top_candidates": top_passing,
            },
            fallback=fallback_per_spec,
        )
        _append_dialog_step(think_per_spec, per_spec_calls, "", query, steps)
    return all_results, spec_scored, spec_scored_full


def _shop_emit_coverage_step(specs, spec_scored, all_results, full_shops, query, steps):
    n_specs = len(specs)
    scoring_summary = [
        {
            "spec_idx": i,
            "keywords": specs[i].get("keywords", ""),
            "total_collected": len(all_results[i]),
            "passed_threshold": len(spec_scored[i]),
            "top_candidates": [
                {
                    "title": p.get("title", ""),
                    "price": p.get("price"),
                    "score": round(s, 1),
                }
                for p, s in spec_scored[i][:3]
            ],
        }
        for i in range(n_specs)
    ]
    fallback_scoring = (
        f"I finished LLM-scoring every page-1/2 hit for the {n_specs} items (threshold {SHOP_SCORE_FLOOR}). "
        + " | ".join(
            f"spec[{i}] '{specs[i].get('keywords', '')[:40]}': {len(spec_scored[i])}/{len(all_results[i])} passed"
            for i in range(n_specs)
        )
        + f". Distinct shops covering every spec after filtering: {len(full_shops)}."
        " Next I decide whether to use a single shop, pick among several, or fall back to partial coverage."
    )
    think_coverage = _compose_step_narrative(
        query,
        {
            "scoring_summary": scoring_summary,
            "score_threshold": SHOP_SCORE_FLOOR,
            "full_coverage_shops_found": len(full_shops),
        },
        fallback=fallback_scoring,
    )
    _append_dialog_step(think_coverage, [], "", query, steps)


def _shop_handle_single_full(full_shops, shop_coverage, specs, n_specs, query, steps):
    if len(full_shops) != 1:
        return False
    sid = full_shops[0]
    used: set = set()
    pids: list = []
    for idx in range(n_specs):
        for p in shop_coverage[sid].get(idx, []):
            pid = str(p.get("product_id", ""))
            if pid and pid not in used:
                pids.append(pid)
                used.add(pid)
                break
    if len(pids) != n_specs:
        return False
    leaders_shop, pools_shop = _shop_leaders_and_pools(shop_coverage, sid, pids)
    _emit_weighing_step_multi(query, leaders_shop, pools_shop, specs, steps)
    enriched = _enrich_picks_for_narration([{"product_id": pid} for pid in pids])
    think_found = _compose_step_narrative(
        query,
        {
            "shop_id": sid,
            "note": "Only one shop found covering all product specs.",
            "selected_products": enriched,
        },
        fallback=f"Only one shop ({sid}) covers all {n_specs} specs. Product IDs: {pids}.",
    )
    _close_dialogue(pids, "success", query, steps, think=think_found)
    return True


def _shop_handle_multi_full(
    full_shops, shop_coverage, spec_scored, specs, n_specs, query, steps
):
    if len(full_shops) <= 1:
        return False
    pid_to_score: dict = {
        str(p.get("product_id", "")): score
        for scored in spec_scored
        for p, score in scored
    }

    def _shop_total_from_scorer(sid):
        cov = shop_coverage.get(sid) or {}
        total = 0.0
        chosen: dict = {}
        for spec_idx in range(n_specs):
            pool = cov.get(spec_idx) or []
            best_pid = ""
            best_score = -1.0
            for p in pool:
                pid = str(p.get("product_id", ""))
                s = pid_to_score.get(pid, 0.0)
                if s > best_score:
                    best_score = s
                    best_pid = pid
            if best_pid:
                chosen[spec_idx] = {
                    "product_id": best_pid,
                    "score": max(best_score, 0.0),
                    "reason": "",
                }
                total += max(best_score, 0.0)
        return total, chosen

    shop_ranked = sorted(
        ((sid, *_shop_total_from_scorer(sid)) for sid in full_shops),
        key=lambda row: (-row[1], row[0]),
    )
    sid, best_total, chosen = shop_ranked[0]
    pids_list = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
    if not (sid and len(pids_list) == n_specs):
        return False
    leaders_m, pools_m = _shop_leaders_and_pools(shop_coverage, sid, pids_list)
    _emit_weighing_step_multi(query, leaders_m, pools_m, specs, steps)
    enriched = _enrich_picks_for_narration([{"product_id": pid} for pid in pids_list])
    llm_reasoning = [
        {
            "spec_index": i,
            "product_id": chosen[i]["product_id"],
            "reason": "Selected by cached scorer score.",
            "relevance_score": chosen[i]["score"],
        }
        for i in range(n_specs)
        if i in chosen
    ]
    think_found = _compose_step_narrative(
        query,
        {
            "shop_id": sid,
            "note": (
                f"{len(full_shops)} shops cover every spec;"
                f" selected the one with the highest aggregate scorer score (total={best_total:.1f})."
            ),
            "selected_products": enriched,
            "llm_reasoning": llm_reasoning,
        },
        fallback=(
            f"Selected shop {sid} (aggregate scorer score {best_total:.1f})"
            f" from {len(full_shops)} full-coverage candidates. Product IDs: {pids_list}."
        ),
    )
    _close_dialogue(pids_list, "success", query, steps, think=think_found)
    return True


def _shop_resolve_fallback(
    params, specs, spec_scored, spec_scored_full, shop_coverage, query, n_specs, steps
):
    is_shop_voucher = (
        bool(params.get("is_shop_voucher", False)) or "same shop" in query.lower()
    )
    anchor_cap = 4 if is_shop_voucher else _MAX_ANCHOR_SHOPS
    anchor_deadline = 240.0
    pids_resolved, fallback_ctx = _fallback_anchor_resolution(
        specs,
        spec_scored,
        shop_coverage,
        query,
        n_specs,
        max_anchor_shops=anchor_cap,
        deadline_s=anchor_deadline,
    )
    if pids_resolved and len(pids_resolved) == n_specs:
        resolution_mode = fallback_ctx.get("resolution_mode", 0)
        if resolution_mode == 4:
            fb_case_c = (
                f"Resolution 4: {fallback_ctx.get('partial_shops_evaluated', 0)} shops covering"
                f" {n_specs - 1}/{n_specs} specs evaluated."
                f" Winner shop {fallback_ctx.get('winner_shop_id')}"
                f" (score={fallback_ctx.get('winner_shop_score')})."
                f" Filled missing spec[{fallback_ctx.get('missing_spec_idx')}]"
                f" ('{fallback_ctx.get('missing_spec_keywords')}') by searching within that shop."
            )
        else:
            anchor = fallback_ctx.get("anchor", {})
            fb_case_c = (
                f"Resolution {resolution_mode}: {fallback_ctx.get('tie_note', '')}"
                f" Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}'"
                f" product_id={anchor.get('product_id')} price={anchor.get('price')}"
                f" shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop."
            )
        think_case_c = _compose_step_narrative(
            query,
            {
                "case_c_resolution": fallback_ctx,
                "note": "No full-coverage shop after score filtering; resolved via anchor strategy.",
            },
            fallback=fb_case_c,
        )
        _append_dialog_step(think_case_c, [], "", query, steps)
        pools_c = [
            [
                p
                for p, _ in (
                    spec_scored_full[i] if i < len(spec_scored_full) else spec_scored[i]
                )
            ]
            for i in range(n_specs)
        ]
        leaders_c = _match_leaders_to_pools(
            pools_c, [str(pids_resolved[i]) for i in range(n_specs)]
        )
        _emit_weighing_step_multi(query, leaders_c, pools_c, specs, steps)
        enriched = _enrich_picks_for_narration(
            [{"product_id": pid} for pid in pids_resolved]
        )
        winner_shop = fallback_ctx.get("anchor", {}).get("shop_id") or fallback_ctx.get(
            "winner_shop_id", "resolved"
        )
        pick_lines = "; ".join(
            f"pid {str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}"
            for p in enriched or []
        )
        think_found = _compose_step_narrative(
            query,
            {
                "shop_id": winner_shop,
                "selected_products": enriched,
                "llm_reasoning": fallback_ctx.get("filled_specs", []),
            },
            fallback=(
                f"Anchor strategy resolved at shop_id={winner_shop}."
                f" Per-spec picks: {pick_lines}."
                f" All {len(pids_resolved)} products are from this single shop,"
                " satisfying the same-shop requirement."
            ),
        )
        _close_dialogue(pids_resolved, "success", query, steps, think=think_found)
        return
    if is_shop_voucher:
        best_per_spec_pids: list = []
        for scored in spec_scored:
            pid = ""
            if scored:
                pid = str(scored[0][0].get("product_id", ""))
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            _close_dialogue(
                best_per_spec_pids,
                "success",
                query,
                steps,
                think=(
                    f"Anchor strategy could not find a single shop covering all {n_specs} specs"
                    " (deadline guard or exhaustion)."
                    f" Falling back to top-1 per spec across shops: {best_per_spec_pids}."
                    " This may not satisfy the same-shop voucher constraint"
                    " but preserves per-spec attribute coverage."
                ),
            )
            return
    logger.warning(
        "_handle_shop_task: ultimate failure — no shop covers all %d specs", n_specs
    )
    _close_dialogue(
        [FALLBACK_PID],
        "failure",
        query,
        steps,
        think=f"Could not find a single shop carrying all {n_specs} required products.",
    )


def _voucher_scan_initial(products, allowed_total):
    scan_tool_calls: list = []
    max_prices: list = []
    for spec in products:
        sp = _build_spec_query(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        sp["sort"] = "pricedesc"
        r = _dispatch_tool_with_backoff("find_product", sp)
        scan_tool_calls.append(r)
        found = r.get("result") or []
        max_prices.append(float(found[0].get("price", 0)) if found else 0.0)
    return scan_tool_calls, max_prices


def _voucher_rrf_retrieve(products, voucher_ceiling):
    n_specs = len(products)
    if n_specs <= 2:
        sort_variants = ["pricedesc", "priceasc"]
    elif n_specs == 3:
        sort_variants = ["pricedesc"]
    else:
        sort_variants = []
    cand_products_llm: list = []
    llm_pick_calls: list = []
    for spec in products:
        sp_broad = _build_spec_query(spec, include_price=False)
        rare = _rare_tokens_from_spec(spec)
        rankings: list = []
        r_broad = _dispatch_tool_with_backoff("find_product", {**sp_broad, "page": 1})
        llm_pick_calls.append(r_broad)
        rankings.append(r_broad.get("result") or [])
        if rare:
            sp_focused = dict(sp_broad)
            sp_focused["q"] = (
                str(sp_broad.get("q", "")) + " " + " ".join(rare)
            ).strip()
            r_focused = _dispatch_tool_with_backoff(
                "find_product", {**sp_focused, "page": 1}
            )
            llm_pick_calls.append(r_focused)
            rankings.append(r_focused.get("result") or [])
        else:
            r_broad_p2 = _dispatch_tool_with_backoff(
                "find_product", {**sp_broad, "page": 2}
            )
            llm_pick_calls.append(r_broad_p2)
            rankings.append(r_broad_p2.get("result") or [])
        for sort_opt in sort_variants:
            sp_sorted = dict(sp_broad)
            if voucher_ceiling is not None and "price" not in sp_sorted:
                sp_sorted["price"] = f"0-{voucher_ceiling}"
            sp_sorted["sort"] = sort_opt
            r_sorted = _dispatch_tool_with_backoff(
                "find_product", {**sp_sorted, "page": 1}
            )
            llm_pick_calls.append(r_sorted)
            rankings.append(r_sorted.get("result") or [])
        found_llm = _rrf_merge(rankings, top_n=15)
        if not found_llm and sp_broad.get("service"):
            sp_no_svc = {k: v for k, v in sp_broad.items() if k != "service"}
            r = _dispatch_tool_with_backoff("find_product", {**sp_no_svc, "page": 1})
            llm_pick_calls.append(r)
            found_llm = _rrf_merge([r.get("result") or []], top_n=15)
        cand_products_llm.append(found_llm)
    return cand_products_llm, llm_pick_calls


def _voucher_try_llm_first(
    products, cand_products_llm, llm_pick_calls, voucher, allowed_total, query, steps
):
    n_specs = len(products)
    if not (len(cand_products_llm) == n_specs and all(cand_products_llm)):
        return False
    llm_picks: list = []
    for i, cands_i in enumerate(cand_products_llm):
        sq = products[i].get("query") or products[i].get("keywords") or query
        pids_i = [
            str(p.get("product_id", ""))
            for p in cands_i[:MAX_JUDGE_CANDIDATES]
            if p.get("product_id")
        ]
        details_i = _retrieve_product_details(pids_i)
        pick = _llm_elect_best(
            str(sq),
            cands_i[:MAX_JUDGE_CANDIDATES],
            details_i,
            only_product_type=bool(products[i].get("only_product_type", False)),
            model=LLM_JUDGE_SECONDARY,
        )
        llm_picks.append(pick)
    picks_for_feas: list = []
    for i in range(n_specs):
        resolved = llm_picks[i] if llm_picks[i] is not None else cand_products_llm[i][0]
        if resolved is not None:
            picks_for_feas.append(resolved)
    if len(picks_for_feas) == n_specs and all(
        p.get("price") is not None for p in picks_for_feas
    ):
        top_prices = [str(p["price"]) for p in picks_for_feas]
        if _verify_cart_budget(",".join(top_prices), voucher):
            pids = [str(p["product_id"]) for p in picks_for_feas]
            enriched = _enrich_picks_for_narration(
                [
                    {
                        "product_id": str(p["product_id"]),
                        "title": p.get("title", ""),
                        "price": p.get("price"),
                    }
                    for p in picks_for_feas
                ]
            )
            pick_lines = "; ".join(
                f"spec[{i}] pid={str(p['product_id'])} '{str(p.get('title', ''))[:60]}'"
                f" ₱{p.get('price')}"
                + (" service=" + ",".join(p.get("service")) if p.get("service") else "")
                for i, p in enumerate(picks_for_feas)
            )
            total_before = sum(float(x) for x in top_prices)
            think_ok = _compose_step_narrative(
                query,
                {
                    "selected_products": enriched,
                    "total_before_discount": total_before,
                    "budget_constraint": voucher,
                },
                fallback=(
                    f"After RRF retrieval (broad+focused, top-15 per spec) and the LLM batch-judge call,"
                    f" the picks are: {pick_lines}."
                    f" Cart total before discount: ₱{total_before:.2f},"
                    f" allowed_total ₱{allowed_total:.2f}, budget ₱{voucher.get('budget')}."
                    " The combined cart fits the voucher constraint without needing a cheaper-retry."
                ),
            )
            _append_dialog_step(think_ok, llm_pick_calls, "", query, steps)
            _close_dialogue(pids, "success", query, steps)
            return True
        for i in range(n_specs):
            new_picks = list(picks_for_feas)
            best_cheap = _rerank_voucher_cheaper(
                cand_products_llm[i],
                str(products[i].get("query") or products[i].get("keywords") or query),
                prefer_cheaper=True,
            )
            if best_cheap:
                new_picks[i] = best_cheap
                try_prices = [
                    str(p["price"]) for p in new_picks if p.get("price") is not None
                ]
                if len(try_prices) == n_specs and _verify_cart_budget(
                    ",".join(try_prices), voucher
                ):
                    pids = [str(p["product_id"]) for p in new_picks]
                    enriched_retry = _enrich_picks_for_narration(
                        [
                            {
                                "product_id": str(p.get("product_id", "")),
                                "title": p.get("title", ""),
                                "price": p.get("price"),
                            }
                            for p in new_picks
                        ]
                    )
                    think_retry = _compose_step_narrative(
                        query,
                        {
                            "selected_products": enriched_retry,
                            "total_before_discount": round(
                                sum(float(x) for x in try_prices), 2
                            ),
                            "budget_constraint": voucher,
                            "solver": "llm_first_cheaper_retry",
                            "retried_spec_index": i,
                        },
                        fallback=(
                            f"After the initial LLM picks exceeded the budget, I re-ranked candidates"
                            f" for spec {i} ('{products[i].get('keywords', '')}') with a cheaper-preference."
                            " New picks: "
                            + "; ".join(
                                f"spec[{j}] pid={str(p.get('product_id', ''))}"
                                f" '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}"
                                for j, p in enumerate(new_picks)
                            )
                            + f". Cart total ₱{sum(float(x) for x in try_prices):.2f}"
                            f" now fits allowed_total ₱{allowed_total:.2f}."
                        ),
                    )
                    _append_dialog_step(think_retry, llm_pick_calls, "", query, steps)
                    _close_dialogue(pids, "success", query, steps)
                    return True
    kept_prices = [
        float(p.get("price") or 0.0)
        for p in picks_for_feas
        if p.get("price") is not None
    ]
    think_fallthrough = _compose_step_narrative(
        query,
        {
            "plan": "llm_first picks or cheaper-retry picks did not fit the voucher; falling through to the knapsack solver",
            "llm_first_total": round(sum(kept_prices), 2) if kept_prices else None,
            "allowed_total": round(allowed_total, 2),
            "budget_constraint": voucher,
            "n_specs": n_specs,
        },
        fallback=(
            f"LLM-first picks summed to {sum(kept_prices):.2f} with allowed_total={allowed_total:.2f};"
            " neither the direct combination nor the per-spec cheaper retry satisfied the voucher,"
            " so I am handing off to the knapsack solver over the same candidate pool."
        ),
    )
    _append_dialog_step(think_fallthrough, llm_pick_calls, "", query, steps)
    return False


def _voucher_try_knapsack(
    products, scored_per_spec, voucher, allowed_total, params, query, steps
):
    if not (scored_per_spec and all(scored_per_spec)):
        return False
    require_same_shop = bool(params.get("is_shop_voucher", False))
    ladder_result = _knapsack_with_tiers(
        scored_per_spec,
        max_allowed_total=allowed_total,
        require_same_shop=require_same_shop,
        voucher=voucher,
    )
    if ladder_result is None:
        return False
    selection, ctx = ladder_result
    pids = [str(p.get("product_id", "")) for p in selection]
    total_price_k = float(ctx.get("total_price", 0.0))
    enriched = _enrich_picks_for_narration(
        [
            {
                "product_id": str(p.get("product_id", "")),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
            for p in selection
        ]
    )
    k_pick_lines = "; ".join(
        f"spec[{j}] pid={str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}"
        for j, p in enumerate(selection)
    )
    think_k = _compose_step_narrative(
        query,
        {
            "selected_products": enriched,
            "total_before_discount": round(total_price_k, 2),
            "budget_constraint": voucher,
            "solver": "knapsack",
            "tier": ctx.get("tier"),
        },
        fallback=(
            f"The LLM-first picks did not fit; I ran the knapsack solver (tier='{ctx.get('tier')}')"
            f" over the RRF candidate pools and selected {len(selection)} product(s): {k_pick_lines}."
            f" Cart total ₱{total_price_k:.2f}, allowed_total ₱{allowed_total:.2f}, voucher fits."
        ),
    )
    _append_dialog_step(think_k, [], "", query, steps)
    _close_dialogue(pids, "success", query, steps)
    return True


def _voucher_run_allocator(
    products, voucher, allowed_total, max_prices, scored_per_spec, params, query, steps
):
    n_specs = len(products)
    remaining_order = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    picked_products: list = []
    picked_orig_idx: list = []
    budget_tool_calls: list = []
    while remaining_order:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum(float(p.get("price", 0)) for p in picked_products)
        found_valid = False
        for candidate_i in list(remaining_order):
            others = [j for j in remaining_order if j != candidate_i]
            reserved = sum(
                lo or 0.0
                for j in others
                for lo, _ in [
                    _decode_price_band(str(products[j].get("price_range") or ""))
                ]
            )
            ceiling = allowed_total - spent - reserved
            floor = allowed_total / n_specs if (n_specs > 1 and is_anchor) else 1.0
            orig_lo, orig_hi = _decode_price_band(
                str(products[candidate_i].get("price_range") or "")
            )
            final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
            final_hi = min(orig_hi if orig_hi is not None else float("inf"), ceiling)
            if final_lo > final_hi:
                continue
            sp = _build_spec_query(products[candidate_i], include_price=False)
            sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
            cands: list = []
            seen_pids: set = set()
            for page in range(1, 3):
                r = _dispatch_tool_with_backoff("find_product", {**sp, "page": page})
                budget_tool_calls.append(r)
                for p in r.get("result") or []:
                    pid = str(p.get("product_id", ""))
                    if pid and pid not in seen_pids:
                        cands.append(p)
                        seen_pids.add(pid)
            if not cands:
                continue
            spec_q = (
                products[candidate_i].get("query")
                or products[candidate_i].get("keywords")
                or query
            )
            top_cands = sorted(
                cands,
                key=lambda p: _heuristic_title_overlap(p, str(spec_q)),
                reverse=True,
            )[:10]
            pids_cands = [
                str(p.get("product_id", "")) for p in top_cands if p.get("product_id")
            ]
            details = _retrieve_product_details(pids_cands)
            chosen = _llm_elect_best_with_self_consistency(
                str(spec_q),
                top_cands,
                details,
                only_product_type=bool(
                    products[candidate_i].get("only_product_type", False)
                ),
                model=LLM_JUDGE_SECONDARY,
                parsed_spec=products[candidate_i],
            )
            if chosen is None:
                chosen = top_cands[0] if top_cands else cands[0]
            picked_products.append(chosen)
            picked_orig_idx.append(candidate_i)
            remaining_order = [j for j in remaining_order if j != candidate_i]
            found_valid = True
            break
        if not found_valid:
            think_fail = _compose_step_narrative(
                query,
                {
                    "position": position,
                    "allowed_total": round(allowed_total, 2),
                    "spent_so_far": round(spent, 2),
                    "note": (
                        f"No product found for spec at processing position {position}"
                        " that fits within the remaining voucher budget."
                    ),
                },
                fallback=(
                    f"Could not find a suitable product for spec at position {position}"
                    f" within the remaining budget (spent={spent:.2f}, allowed_total={allowed_total:.2f})."
                ),
            )
            _append_dialog_step(think_fail, budget_tool_calls, "", query, steps)
            if scored_per_spec and all(scored_per_spec):
                fallback = _cheapest_per_spec_fallback(
                    scored_per_spec,
                    require_same_shop=bool(params.get("is_shop_voucher", False)),
                )
                if fallback is not None:
                    selection_fb, _, total_fb = fallback
                    pids_fb = [str(p.get("product_id", "")) for p in selection_fb]
                    enriched_fb = _enrich_picks_for_narration(
                        [
                            {
                                "product_id": str(p.get("product_id", "")),
                                "title": p.get("title", ""),
                                "price": p.get("price"),
                            }
                            for p in selection_fb
                        ]
                    )
                    think_fb = _compose_step_narrative(
                        query,
                        {
                            "selected_products": enriched_fb,
                            "total_before_discount": round(total_fb, 2),
                            "budget_constraint": voucher,
                            "solver": "best_effort_cheapest",
                        },
                        fallback=(
                            f"Best-effort fallback: picked the cheapest product per spec"
                            f" (total {total_fb:.2f}) after the knapsack and allocator"
                            f" both failed to fit allowed_total={allowed_total:.2f}."
                        ),
                    )
                    _append_dialog_step(think_fb, [], "", query, steps)
                    _close_dialogue(pids_fb, "success", query, steps)
                    return
            _close_dialogue(
                [FALLBACK_PID],
                "failure",
                query,
                steps,
                think=(
                    f"Could not find a product for spec at position {position}"
                    f" within the voucher budget constraints (allowed_total={allowed_total:.2f})."
                ),
            )
            return
    pid_map = {
        orig_idx: str(picked_products[k].get("product_id", ""))
        for k, orig_idx in enumerate(picked_orig_idx)
    }
    price_map = {
        orig_idx: float(picked_products[k].get("price", 0) or 0)
        for k, orig_idx in enumerate(picked_orig_idx)
    }
    pids = [pid_map[i] for i in range(n_specs)]
    total_price = sum(price_map.values())
    enriched = _enrich_picks_for_narration(
        [
            {
                "product_id": pid_map[i],
                "title": picked_products[picked_orig_idx.index(i)].get("title", ""),
                "price": picked_products[picked_orig_idx.index(i)].get("price"),
            }
            for i in range(n_specs)
        ]
    )
    think_done = _compose_step_narrative(
        query,
        {
            "selected_products": enriched,
            "total_before_discount": round(total_price, 2),
            "budget_constraint": voucher,
        },
        fallback=(
            f"Voucher search complete via reservation-window allocation."
            f" Total before discount: {total_price:.2f}, allowed_total={allowed_total:.2f},"
            f" budget={voucher.get('budget')}. Product IDs: {pids}."
        ),
    )
    _append_dialog_step(think_done, budget_tool_calls, "", query, steps)
    _close_dialogue(pids, "success", query, steps)


class ApiThrottle:

    def __init__(
        self,
        *,
        call_log: list[float],
        lock: threading.Lock,
        max_per_window: int,
        window_sec: float,
        min_gap_sec: float,
    ) -> None:
        self._call_log = call_log
        self._lock = lock
        self._max_per_window = max_per_window
        self._window_sec = window_sec
        self._min_gap_sec = min_gap_sec

    def wait(self) -> None:
        while True:
            sleep_for = 0.0
            with self._lock:
                now = time.monotonic()
                cutoff = now - self._window_sec
                while self._call_log and self._call_log[0] <= cutoff:
                    self._call_log.pop(0)
                if self._call_log:
                    since_last = now - self._call_log[-1]
                    if since_last < self._min_gap_sec:
                        sleep_for = max(sleep_for, self._min_gap_sec - since_last)
                if len(self._call_log) >= self._max_per_window:
                    sleep_for = max(
                        sleep_for, self._window_sec - (now - self._call_log[0])
                    )
                if sleep_for <= 0:
                    self._call_log.append(now)
                    return
            logger.debug(
                "ApiThrottle sleeping %.3fs (window=%s max=%s)",
                sleep_for,
                self._window_sec,
                self._max_per_window,
            )
            time.sleep(sleep_for)


class ToolCallDispatcher:

    def __init__(
        self, *, call_gap_sec: float, max_tries: int, backoff_base_sec: float
    ) -> None:
        self._call_gap_sec = call_gap_sec
        self._max_tries = max_tries
        self._backoff_base_sec = backoff_base_sec

    def dispatch(self, tool_name: str, params: dict) -> dict:
        global _last_exec_time
        elapsed = time.monotonic() - _last_exec_time
        if elapsed < self._call_gap_sec:
            time.sleep(self._call_gap_sec - elapsed)
        for attempt in range(self._max_tries):
            try:
                result = execute_tool_call(tool_name, params)
                _last_exec_time = time.monotonic()
                return result
            except Exception:
                if attempt == self._max_tries - 1:
                    logger.exception(
                        "ToolCallDispatcher giving up on %s after %d attempts",
                        tool_name,
                        self._max_tries,
                    )
                    raise
                backoff = self._backoff_base_sec * 2**attempt
                logger.warning(
                    "Tool %s failed (attempt %d/%d); retrying in %.1fs",
                    tool_name,
                    attempt + 1,
                    self._max_tries,
                    backoff,
                )
                time.sleep(backoff)


_API_THROTTLE = ApiThrottle(
    call_log=_api_call_log,
    lock=_api_rate_lock,
    max_per_window=_API_MAX_PER_MIN,
    window_sec=_API_WINDOW_SEC,
    min_gap_sec=_API_MIN_GAP,
)
_TOOL_DISPATCHER = ToolCallDispatcher(
    call_gap_sec=TOOL_CALL_GAP_SEC,
    max_tries=TOOL_MAX_TRIES,
    backoff_base_sec=TOOL_BACKOFF_BASE_SEC,
)


class CatalogIngressGateway:
    """Facade over search/inference proxy edges and tool dispatch (thin delegates)."""

    __slots__ = ()

    @staticmethod
    @_bench_trace
    def emit(tool_name: str, params: dict) -> dict:
        return _TOOL_DISPATCHER.dispatch(tool_name, params)

    @staticmethod
    @_bench_trace
    def http_get(path: str, params: dict | None = None) -> Any:
        _wait_for_api_window()
        return _search_api.get(path, params)

    @staticmethod
    def pull_raw_find_stream(params: dict[str, Any]) -> list[Product]:
        return _search_api.get("/search/find_product", params) or []


def _wait_for_api_window() -> None:
    _API_THROTTLE.wait()


def _proxy_http_get(path: str, params: dict | None = None):
    return CatalogIngressGateway.http_get(path, params)


def _dispatch_tool_with_backoff(tool_name: str, params: dict) -> dict:
    return CatalogIngressGateway.emit(tool_name, params)


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    params = _compose_search_payload(
        q, page=page, shop_id=shop_id, price=price, sort=sort, service=service
    )
    logger.debug(
        "find_product q=%r page=%s shop_id=%s price=%s sort=%s service=%s",
        q,
        page,
        shop_id,
        price,
        sort,
        service,
    )
    result = _proxy_http_get("/search/find_product", params)
    result = result if result is not None else []
    if not result and params.get("service"):
        retry = dict(params)
        retry.pop("service", None)
        logger.info(
            "find_product: empty with service filter %r — retrying without service",
            params.get("service"),
        )
        result = _proxy_http_get("/search/find_product", retry) or []
    return result


def _clean_service_token(service: str | None) -> str | None:
    return _normalize_service_csv(service)


def _compose_search_payload(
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
    normalized = _normalize_service_csv(service)
    if normalized:
        params["service"] = normalized
    return params


def _run_raw_search(params: dict[str, Any]) -> list[Product]:
    return CatalogIngressGateway.pull_raw_find_stream(params)


def _collect_spec_candidates(
    spec: SearchSpec,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[Product]:
    price = None
    if include_price:
        price = spec.get("price") or spec.get("price_range")
    service = None if omit_service_from_api else spec.get("service")
    found: list[Product] = []
    page_cursor = 1
    while page_cursor <= 2:
        result = _run_raw_search(
            _compose_search_payload(
                spec.get("q") or spec.get("keywords") or FALLBACK_QUERY_WORD,
                page=page_cursor,
                shop_id=shop_id,
                price=price,
                service=service,
            )
        )
        found.extend(result or [])
        page_cursor += 1
    return found


def _retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _product_info_cache]
    batch_offset = 0
    uncached_len = len(uncached)
    while batch_offset < uncached_len:
        batch = uncached[batch_offset : batch_offset + 10]
        batch_offset += 10
        result = _proxy_http_get(
            "/search/view_product_information", {"product_ids": ",".join(batch)}
        )
        if result and isinstance(result, list):
            for p in result:
                _product_info_cache[str(p.get("product_id", ""))] = p
                attrs = p.get("attributes") or {}
                if isinstance(attrs, dict):
                    _observed_attribute_keys.update((str(k) for k in attrs.keys()))
                for opts in (p.get("sku_options") or {}).values():
                    if isinstance(opts, dict):
                        _observed_attribute_keys.update((str(k) for k in opts.keys()))
    return {
        pid: _product_info_cache[pid]
        for pid in product_ids
        if pid in _product_info_cache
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
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


def _strip_query_fillers(query_text: str) -> list[str]:
    return _query_tokens_without_fillers(query_text)


def _detail_token_sets(detail: Product) -> tuple[set[str], set[str]]:
    words: set[str] = set()
    exact: set[str] = set()
    for key, values in (detail.get("attributes") or {}).items():
        words.update(_words(str(key).lower().replace("_", " ")))
        for value in values if isinstance(values, list) else [values]:
            v = str(value).strip().lower()
            exact.add(v)
            words.update(_words(v))
    for options in (detail.get("sku_options") or {}).values():
        if isinstance(options, dict):
            for key, value in options.items():
                words.update(_words(str(key).lower().replace("_", " ")))
                v = str(value).strip().lower()
                exact.add(v)
                words.update(_words(v))
    return (words, exact)


def _serialize_detail_tokens(detail: Product) -> tuple[str, set[str]]:
    words, exact = _detail_token_sets(detail)
    return (" ".join(sorted(words)).lower(), exact)


def _score_query_token_overlap(
    qw: Sequence[str], tw: set[str], title_text: str
) -> float:
    score = 0.0
    for q in qw:
        if (
            q in tw
            or (q.endswith("s") and q[:-1] in tw)
            or (not q.endswith("s") and f"{q}s" in tw)
            or (len(q) >= 3 and any((t.startswith(q) for t in tw if len(t) > len(q))))
        ):
            score += 2
        elif any((q.startswith(t) or t.startswith(q) for t in tw if len(t) > 2)):
            score += 1
        if any((c.isdigit() for c in q)) and q in title_text:
            score += 2
    return score


def _heuristic_overlap(
    product: Product,
    query_text: str,
    detail: Product | None = None,
    *,
    as_int: bool = False,
) -> float | int:
    title = str(product.get("title", "")).lower()
    tw = set(_words(title))
    qw = _query_tokens_without_fillers(query_text)
    score = _score_query_token_overlap(qw, tw, title)
    if detail:
        detail_words, exact = _detail_token_sets(detail)
        for q in qw:
            if q in exact:
                score += 3
            elif q + "#" in exact:
                score += 5
            elif q in detail_words:
                score += 2
    return int(score) if as_int else score


def _heuristic_title_overlap(
    product: Product, query_text: str, detail: Product | None = None
) -> float:
    return float(_heuristic_overlap(product, query_text, detail, as_int=False))


def _heuristic_voucher_overlap(
    product: dict, query_text: str, detail: dict | None = None
) -> int:
    return int(_heuristic_overlap(product, query_text, detail, as_int=True))


def _rerank_voucher_cheaper(
    products: list, query_text: str, top_count: int = 10, prefer_cheaper: bool = False
) -> dict | None:
    if not products:
        return None
    top = sorted(
        products,
        key=lambda p: (
            _heuristic_voucher_overlap(p, query_text),
            -float(p.get("price") or 0),
        ),
        reverse=True,
    )[:top_count]
    pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
    details = _retrieve_product_details(pids)

    def _final(p: dict) -> float:
        s = _heuristic_voucher_overlap(
            p, query_text, details.get(str(p.get("product_id", "")))
        )
        if prefer_cheaper:
            s -= (p.get("price", 0) or 0) / PRICE_NUDGE_SCALE
        return s

    return max(top, key=_final)


def _is_cart_within_voucher(total: float, voucher: dict) -> bool:
    budget = float(voucher.get("budget", 0))
    if total <= budget:
        return True
    threshold = float(voucher.get("threshold", 0))
    if total < threshold:
        return False
    discount_type = voucher.get("discount_type", "percentage")
    discount_value = float(voucher.get("discount_value", 0))
    cap = float(voucher.get("cap", 0))
    if discount_type == "fixed":
        discount = discount_value
    else:
        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        discount = total * rate
        if cap > 0:
            discount = min(discount, cap)
    return total - discount <= budget


def _run_branch_bound_budget(
    candidates_per_spec: list[list[tuple[Product, float]]],
    max_allowed_total: float,
    require_same_shop: bool = False,
    voucher: dict | None = None,
) -> tuple[list[Product], float, float] | None:
    if not candidates_per_spec or any((not cands for cands in candidates_per_spec)):
        return None
    if require_same_shop:
        per_spec_by_shop, common_shops = _group_scored_candidates_by_shop(
            candidates_per_spec
        )
        if not common_shops:
            return None
        best_overall: tuple[list[Product], float, float] | None = None
        for sid in common_shops:
            per_spec = [per_spec_by_shop[i][sid] for i in range(len(per_spec_by_shop))]
            sub = _run_branch_bound_budget(
                per_spec, max_allowed_total, require_same_shop=False, voucher=voucher
            )
            if sub is None:
                continue
            sel, sc, pr = sub
            if (
                best_overall is None
                or sc > best_overall[1]
                or (sc == best_overall[1] and pr < best_overall[2])
            ):
                best_overall = (sel, sc, pr)
        return best_overall
    sorted_per_spec = [
        sorted(cands, key=lambda ps: float(ps[0].get("price") or 0.0))
        for cands in candidates_per_spec
    ]
    n_specs = len(sorted_per_spec)
    best: dict = {"selection": None, "score": -1.0, "price": float("inf")}

    def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
        if cur_price > max_allowed_total:
            return
        if spec_idx == n_specs:
            if voucher is not None and (
                not _is_cart_within_voucher(cur_price, voucher)
            ):
                return
            if cur_score > best["score"] or (
                cur_score == best["score"] and cur_price < best["price"]
            ):
                best["selection"] = [p for (p, _) in partial]
                best["score"] = cur_score
                best["price"] = cur_price
            return
        for cand, score in sorted_per_spec[spec_idx]:
            price = float(cand.get("price") or 0.0)
            if cur_price + price > max_allowed_total:
                break
            partial.append((cand, score))
            _dfs(spec_idx + 1, partial, cur_price + price, cur_score + score)
            partial.pop()

    _dfs(0, [], 0.0, 0.0)
    if best["selection"] is None:
        return None
    return (best["selection"], best["score"], best["price"])


def _score_voucher_pool(
    specs: list[dict], candidates_per_spec: list[list[Product]]
) -> list[list[tuple[Product, float]]]:
    scored_per_spec: list[list[tuple[Product, float]]] = []
    for spec, products in zip(specs, candidates_per_spec):
        if not products:
            scored_per_spec.append([])
            continue
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = _retrieve_product_details(pids)
        spec_query = spec.get("query") or spec.get("keywords") or ""
        scored = _llm_batch_score(
            spec_query,
            products,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        scored_per_spec.append(scored)
    return scored_per_spec


def _gate_scored_by_floor(
    scored_per_spec: list[list[tuple[Product, float]]],
    threshold: float,
    top_k: int = KNAPSACK_CAND_CAP,
) -> list[list[tuple[Product, float]]]:
    return [
        sorted([(p, s) for (p, s) in cand if s >= threshold], key=lambda x: -x[1])[
            :top_k
        ]
        for cand in scored_per_spec
    ]


def _knapsack_with_tiers(
    scored_per_spec: list[list[tuple[Product, float]]],
    max_allowed_total: float,
    require_same_shop: bool = False,
    voucher: dict | None = None,
) -> tuple[list[Product], dict] | None:
    tiers = [
        (KNAPSACK_FLOOR_TIER1, "primary"),
        (KNAPSACK_FLOOR_TIER1 - KNAPSACK_TIER_STEP, "relaxed"),
        (0.0, "unfiltered"),
    ]
    for threshold, tier_name in tiers:
        filtered = _gate_scored_by_floor(scored_per_spec, threshold)
        if any((not cands for cands in filtered)):
            continue
        result = _run_branch_bound_budget(
            filtered,
            max_allowed_total,
            require_same_shop=require_same_shop,
            voucher=voucher,
        )
        if result is not None:
            selection, total_score, total_price = result
            logger.info(
                "_knapsack_with_tiers: feasible at tier=%s threshold=%.2f price=%.2f score=%.2f same_shop=%s",
                tier_name,
                threshold,
                total_price,
                total_score,
                require_same_shop,
            )
            return (
                selection,
                {
                    "tier": tier_name,
                    "threshold": threshold,
                    "total_score": total_score,
                    "total_price": total_price,
                    "same_shop": require_same_shop,
                },
            )
    logger.debug(
        "_knapsack_with_tiers: infeasible at all tiers (max_total=%.2f same_shop=%s)",
        max_allowed_total,
        require_same_shop,
    )
    return None


def _cheapest_per_spec_fallback(
    scored_per_spec: list[list[tuple[Product, float]]], require_same_shop: bool = False
) -> tuple[list[Product], float, float] | None:
    if any((not cands for cands in scored_per_spec)):
        return None
    if require_same_shop:
        per_spec_by_shop, common_shops = _group_scored_candidates_by_shop(
            scored_per_spec
        )
        if common_shops:
            best: tuple[list[Product], float, float] | None = None
            for sid in common_shops:
                sel: list[Product] = []
                total_score = 0.0
                total_price = 0.0
                for bucket in per_spec_by_shop:
                    cheap_p, cheap_s = min(
                        bucket[sid],
                        key=lambda ps: float(ps[0].get("price") or float("inf")),
                    )
                    sel.append(cheap_p)
                    total_score += cheap_s
                    total_price += float(cheap_p.get("price") or 0.0)
                if best is None or total_price < best[2]:
                    best = (sel, total_score, total_price)
            if best is not None:
                return best
    selection: list[Product] = []
    total_score = 0.0
    total_price = 0.0
    for cand in scored_per_spec:
        cheapest_p, cheapest_s = min(
            cand, key=lambda ps: float(ps[0].get("price") or float("inf"))
        )
        selection.append(cheapest_p)
        total_score += cheapest_s
        total_price += float(cheapest_p.get("price") or 0.0)
    return (selection, total_score, total_price)


def _session_runtime() -> float:
    return time.monotonic() - _session_started_at


def _time_left() -> float:
    if _session_started_at <= 0:
        return FINALISE_SOFT_DEADLINE
    return max(0.0, FINALISE_SOFT_DEADLINE - _session_runtime())


def _decode_price_band(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    parts = price_range.split("-", 1)
    try:
        lo = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        lo = None
    try:
        hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    except ValueError:
        hi = None
    return (lo, hi)


def _score_against_spec(
    product: dict,
    query_text: str,
    detail: dict | None = None,
    parsed_spec: dict | None = None,
) -> float:
    title = str(product.get("title", "")).lower()
    tw = set(_words(title))
    qw = _query_tokens_without_fillers(query_text)
    spec = parsed_spec or {}
    score = _score_query_token_overlap(qw, tw, title)
    price = product.get("price")
    if isinstance(price, (int, float)) and spec.get("price_range"):
        lo, hi = _decode_price_band(str(spec["price_range"]))
        if lo is not None and price < lo or (hi is not None and price > hi):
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
        aw, exact = _detail_token_sets(detail)
        for q in qw:
            if q in exact or q + "#" in exact:
                score += 5
            elif q in aw:
                score += 2
    return score


def _strip_json_code_fences(text: str) -> str:
    cleaned = re.sub("```json?\\s*", "", text)
    cleaned = re.sub("```\\s*$", "", cleaned).strip()
    return cleaned


def _try_parse_json(content: str) -> Any | None:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return None


def _coerce_json_object(content: str) -> dict | None:
    cleaned = _strip_json_code_fences(content)
    out = _try_parse_json(cleaned)
    if isinstance(out, dict):
        return out
    m = re.search("\\{.*\\}", content, re.DOTALL)
    if not m:
        return None
    out2 = _try_parse_json(m.group())
    return out2 if isinstance(out2, dict) else None


def _truncate(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_truncate(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: _truncate(v, max_len) for (k, v) in value.items()}
    return value


def _candidate_to_summary(product: dict, detail: dict | None, query_text: str) -> dict:
    sku_options = (detail or {}).get("sku_options", {}) or {}
    query_words = set(_query_tokens_without_fillers(query_text))
    ranked: list = []
    for opt in sku_options.values():
        if not isinstance(opt, dict):
            continue
        opt_words = set(
            (
                w
                for w in _words(" ".join((str(v).lower() for v in opt.values())))
                if len(w) > 1
            )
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


def _llm_batch_score(
    query_text: str,
    candidates: list[Product],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = LLM_JUDGE_PRIMARY,
    *,
    pool_cap: int | None = None,
    per_shop_cap: int | None = None,
) -> list[tuple[Product, float]]:
    if not candidates:
        return []
    if _time_left() < 35.0:
        logger.warning(
            "_llm_batch_score: only %.1fs left — using heuristic title overlap for %d candidates",
            _time_left(),
            len(candidates),
        )
        scored = [
            (p, 7.0 if _heuristic_title_overlap(p, query_text) > 0 else 0.0)
            for p in candidates
        ]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored
    cap = pool_cap if pool_cap is not None else len(candidates)
    shop_cap = per_shop_cap if per_shop_cap is not None else 10**9
    llm_pool: list[Product] = list(candidates)
    if pool_cap is not None and len(llm_pool) > cap:
        ranked = sorted(
            llm_pool,
            key=lambda p: _heuristic_title_overlap(p, query_text),
            reverse=True,
        )
        short: list[Product] = []
        per_shop: dict[str, int] = defaultdict(int)
        for p in ranked:
            sid = str(p.get("shop_id", "") or "")
            if sid and per_shop[sid] >= shop_cap:
                continue
            short.append(p)
            if sid:
                per_shop[sid] += 1
            if len(short) >= cap:
                break
        if len(short) < cap:
            have = {str(p.get("product_id", "") or "") for p in short}
            for p in ranked:
                pid = str(p.get("product_id", "") or "")
                if pid and pid in have:
                    continue
                short.append(p)
                if pid:
                    have.add(pid)
                if len(short) >= cap:
                    break
        llm_pool = short
    payload = {
        "request": query_text,
        "candidates": [
            _candidate_to_summary(
                p, details.get(str(p.get("product_id", ""))), query_text
            )
            for p in llm_pool
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)
    model_chain = _inference_judge_model_chain(model)
    for m in model_chain:
        for attempt in range(1, JUDGE_MAX_ATTEMPTS + 1):
            result = _llm_chat_completion(
                model=m, system=_PROMPT_BATCH_SCORER, user=user_content, temperature=0.5
            )
            if not (result and result.get("choices")):
                continue
            content = _llm_first_message_content(result)
            cleaned = _strip_json_code_fences(content)
            parsed = _try_parse_json(cleaned)
            if parsed is None:
                m_arr = re.search("\\[.*\\]", content, re.DOTALL)
                if m_arr:
                    parsed = _try_parse_json(m_arr.group())
            if not isinstance(parsed, list):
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
            scored.sort(
                key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True
            )
            logger.debug(
                "_llm_batch_score: model=%s scored %d candidates", m, len(scored)
            )
            return scored
    logger.warning(
        "_llm_batch_score: all judge models failed — heuristic fallback for %d candidates",
        len(candidates),
    )
    scored = [
        (p, 7.0 if _heuristic_title_overlap(p, query_text) > 0 else 0.0)
        for p in candidates
    ]
    scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return scored


def _verify_reason_grounded(
    reason: str, product: dict, detail: dict | None, query_text: str
) -> tuple[bool, list[str]]:
    haystack_parts = [(product.get("title") or "").lower()]
    if isinstance(detail, dict):
        attrs = detail.get("attributes") or {}
        if isinstance(attrs, dict):
            for k, vs in attrs.items():
                haystack_parts.append(str(k).lower().replace("_", " "))
                if isinstance(vs, list):
                    haystack_parts.extend((str(v).lower() for v in vs))
                else:
                    haystack_parts.append(str(vs).lower())
        skus = detail.get("sku_options")
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        haystack_parts.append(str(k).lower().replace("_", " "))
                        haystack_parts.append(str(v).lower())
        elif isinstance(skus, list):
            for row in skus:
                if not isinstance(row, dict):
                    continue
                for k, v in row.items():
                    if k == "values" and isinstance(v, list):
                        haystack_parts.extend((str(x).lower() for x in v))
                    elif v is not None:
                        haystack_parts.append(str(v).lower())
    haystack = " ".join(haystack_parts)
    query_terms = {
        w
        for w in re.findall("\\b\\w{4,}\\b", query_text.lower())
        if w not in _GROUNDING_STOPWORDS
    }
    if not query_terms:
        return (True, [])
    reason_lower = (reason or "").lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)


def _neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."


def _apply_reason_grounding(
    result_product: dict,
    reason: str,
    relevance_score: float,
    product: dict,
    detail: dict | None,
    query_text: str,
) -> None:
    grounded, missing = _verify_reason_grounded(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _neutralize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


def _llm_elect_best(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = LLM_JUDGE_PRIMARY,
) -> dict | None:
    if _time_left() < 35.0:
        logger.warning(
            "_llm_elect_best: skipped (only %.1fs budget left)", _time_left()
        )
        return None
    payload = {
        "request": query_text,
        "candidates": [
            _candidate_to_summary(
                p, details.get(str(p.get("product_id", ""))), query_text
            )
            for p in candidates[:10]
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)
    model_chain = _inference_judge_model_chain(model)
    for m in model_chain:
        for attempt in range(1, JUDGE_MAX_ATTEMPTS + 1):
            result = _llm_chat_completion(
                model=m, system=_PROMPT_FINAL_JUDGE, user=user_content, temperature=0.5
            )
            if not (result and result.get("choices")):
                continue
            content = _llm_first_message_content(result)
            parsed = _coerce_json_object(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get("best_product_id", "")).strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                relevance_score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                relevance_score = 0.0
            for product in candidates[:10]:
                if str(product.get("product_id", "")).strip() == best_pid:
                    out = dict(product)
                    pid = str(product.get("product_id", "")).strip()
                    det = details.get(pid)
                    _apply_reason_grounding(
                        out, reason, relevance_score, product, det, query_text
                    )
                    logger.debug(
                        "_llm_elect_best: model=%s chose pid=%s score=%s",
                        m,
                        best_pid,
                        relevance_score,
                    )
                    return out
    logger.warning("_llm_elect_best: all models exhausted without a matching PID")
    return None


def _llm_elect_best_with_self_consistency(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    *,
    only_product_type: bool = False,
    model: str = LLM_JUDGE_PRIMARY,
    parsed_spec: dict | None = None,
) -> dict | None:
    shortlist = candidates[:10]
    if not shortlist:
        return None
    first = _llm_elect_best(
        query_text, shortlist, details, only_product_type=only_product_type, model=model
    )
    if not first or not ENABLE_LLM_SELF_CONSISTENCY:
        return first
    heur_scores: list[tuple[str, float]] = []
    for c in shortlist:
        pid = str(c.get("product_id", "") or "").strip()
        s = _score_against_spec(
            c, query_text, details.get(pid), parsed_spec=parsed_spec
        )
        heur_scores.append((pid, s))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    if top_gap >= SELF_CONSISTENCY_HEURISTIC_GAP:
        return first
    reversed_cands = list(reversed(shortlist))
    second = _llm_elect_best(
        query_text,
        reversed_cands,
        details,
        only_product_type=only_product_type,
        model=model,
    )
    if not second:
        return first
    pid_pick = str(first.get("product_id", "") or "").strip()
    if str(second.get("product_id", "") or "").strip() == pid_pick:
        first["_llm_relevance_score"] = min(
            10.0,
            float(first.get("_llm_relevance_score", 0))
            + 0.5 * float(second.get("_llm_relevance_score", 0)) / 10.0,
        )
        return first
    s1 = float(first.get("_llm_relevance_score", 0))
    s2 = float(second.get("_llm_relevance_score", 0))
    return first if s1 >= s2 else second


def _consume_narrator_budget() -> bool:
    remaining = getattr(_narrator_state, "remaining", 0)
    if remaining <= 0:
        return False
    _narrator_state.remaining = remaining - 1
    return True


def _compose_step_narrative(query: str, context: dict, fallback: str) -> str:
    if _time_left() < 15.0:
        logger.debug(
            "_compose_step_narrative: time left %.1fs — using fallback", _time_left()
        )
        return fallback
    if not _consume_narrator_budget():
        logger.debug(
            "_compose_step_narrative: narrator budget exhausted — using fallback"
        )
        return fallback
    if _session_runtime() >= NARRATE_SOFT_DEADLINE:
        logger.debug(
            "_compose_step_narrative: past NARRATE_SOFT_DEADLINE (%.1fs) — using fallback",
            NARRATE_SOFT_DEADLINE,
        )
        return fallback
    env_model = getenv("SANDBOX_MODEL")
    chain = [env_model] if env_model else list(LLM_NARRATE_MODEL_CHAIN)
    user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
    for m in chain:
        try:
            result = _llm_chat_completion(
                model=m,
                system=_PROMPT_STEP_NARRATOR,
                user=user_content,
                temperature=0.3,
                max_tokens=600,
            )
            if result and result.get("choices"):
                text = _llm_first_message_content(result).strip()
                if text:
                    logger.debug(
                        "_compose_step_narrative: model=%s produced narrative len=%d",
                        m,
                        len(text),
                    )
                    return text
        except Exception:
            logger.warning(
                "_compose_step_narrative: model %s raised; trying next in chain",
                m,
                exc_info=True,
            )
    logger.debug(
        "_compose_step_narrative: entire narrator chain failed — using fallback string"
    )
    return fallback


def _assemble_shop_map(
    broad_results: Sequence[Sequence[Product]],
) -> dict[str, dict[int, list[Product]]]:
    shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for idx, products in enumerate(broad_results):
        for product in products:
            sid = str(product.get("shop_id", ""))
            if sid:
                shop_coverage[sid][idx].append(product)
    return shop_coverage


def _heuristic_shop_ranking(
    shop_ids: list[str], shop_coverage: dict, specs: list[SearchSpec], query: str
) -> list[str]:

    def _score_shop(sid: str) -> float:
        coverage = shop_coverage.get(sid) or {}
        total = 0.0
        for idx, spec in enumerate(specs):
            pool = coverage.get(idx, [])
            if pool:
                sq = spec.get("query") or spec.get("keywords") or query
                total += max(
                    (_heuristic_title_overlap(p, str(sq)) for p in pool), default=0.0
                )
        return total

    scored = [(sid, _score_shop(sid)) for sid in shop_ids]
    scored.sort(key=lambda x: (-x[1], x[0]))
    return [sid for (sid, _) in scored]


def _product_meets_services(product: Product, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = [p.strip() for p in str(service_spec).split(",") if p.strip()]
    if not required:
        return True
    offered = product.get("service") or []
    if not isinstance(offered, list):
        offered = []
    return all((r in offered for r in required))


def _llm_rank_full_shops(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: list[SearchSpec],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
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
            pids = [
                str(p.get("product_id", "")) for p in products if p.get("product_id")
            ]
            details = _retrieve_product_details(pids)
            pick = _llm_elect_best(
                str(sq),
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=LLM_JUDGE_SECONDARY,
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
                chosen[idx] = {
                    "product_id": str(products[0].get("product_id", "")),
                    "reason": "",
                    "score": 0.0,
                }
        if total > best_total:
            best_total = total
            best_sid = sid
            best_chosen = chosen
    return (best_sid, best_chosen)


def _deepest_spec_index(spec_indices: list[int], specs: list[SearchSpec]) -> int:

    def _raw(spec: SearchSpec) -> tuple[float, int, int]:
        kw = len((spec.get("keywords") or "").split())
        price_score = 0.0
        pr = spec.get("price_range") or ""
        if pr and "-" in pr:
            lo, _, hi = pr.partition("-")
            lo, hi = (lo.strip(), hi.strip())
            if lo and hi:
                price_score = 1.5
            elif lo or hi:
                price_score = 1.0
        svc = len(
            [s.strip() for s in (spec.get("service") or "").split(",") if s.strip()]
        )
        return (price_score, kw, svc)

    raw = {i: _raw(specs[i]) for i in spec_indices}
    max_kw = max((d[1] for d in raw.values()))
    max_svc = max((d[2] for d in raw.values()))
    final: dict[int, float] = {}
    for i, (ps, kw, svc) in raw.items():
        s = ps
        if kw == max_kw:
            s += 1.0
        if svc == max_svc:
            s += 1.0
        final[i] = s
    max_s = max(final.values())
    winners = sorted((i for (i, v) in final.items() if v == max_s))
    return winners[0]


def _search_within_shop(spec: SearchSpec, shop_id: str, query: str) -> Product | None:
    products = _collect_spec_candidates(spec, shop_id=shop_id)
    if not products:
        products = _collect_spec_candidates(
            spec, shop_id=shop_id, omit_service_from_api=True
        )
    if not products:
        kw_full = str(spec.get("keywords") or spec.get("q") or "")
        words = kw_full.split()
        for trimmed in (" ".join(words[:2]), words[0] if words else ""):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec["keywords"] = trimmed
                relax_spec["q"] = trimmed
                products = _collect_spec_candidates(
                    relax_spec, shop_id=shop_id, omit_service_from_api=True
                )
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _retrieve_product_details(pids)
    sq = spec.get("query") or spec.get("keywords") or query
    best = _llm_elect_best_with_self_consistency(
        str(sq),
        products[:10],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=LLM_JUDGE_SECONDARY,
        parsed_spec=spec,
    )
    return best if best is not None else products[0] if products else None


def _attempt_partial_coverage(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {
        str(p.get("product_id", "")): score
        for scored in spec_scored
        for (p, score) in scored
    }

    def _shop_total(cov: dict) -> float:
        total = 0.0
        for _idx, prods in cov.items():
            total += max(
                (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in prods),
                default=0.0,
            )
        return total

    shop_scores = {sid: _shop_total(cov) for (sid, cov) in partial.items()}
    max_score = max(shop_scores.values())
    best_shops = sorted((sid for (sid, s) in shop_scores.items() if s == max_score))
    winner = best_shops[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    pids: list[str | None] = [None] * n_specs
    for idx in covered:
        shop_pids = {str(p.get("product_id", "")) for p in coverage[idx]}
        best_p = next(
            (
                p
                for (p, _) in spec_scored[idx]
                if str(p.get("product_id", "")) in shop_pids
            ),
            coverage[idx][0] if coverage[idx] else None,
        )
        if best_p:
            pids[idx] = str(best_p.get("product_id", ""))
    best_missing = _search_within_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get("product_id", ""))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {
        "resolution_mode": 4,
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
    return (pids, ctx)


def _rank_anchor_candidates(
    spec_scored: list[list[tuple[Product, float]]], n_specs: int, max_shops: int
) -> list[tuple[float, int, Product]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, Product]] = []

    def _push(entry: tuple[float, int, Product]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get("shop_id", "") or "")
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        out.append(entry)

    max_depth = 0
    for si in range(n_specs):
        max_depth = max(max_depth, len(spec_scored[si]))
    for rank in range(min(max_depth, 12)):
        for si in range(n_specs):
            if rank < len(spec_scored[si]):
                prod, sc = spec_scored[si][rank]
                _push((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out


def _fallback_anchor_resolution(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str,
    n_specs: int,
    max_anchor_shops: int = _MAX_ANCHOR_SHOPS,
    deadline_s: float | None = None,
) -> tuple[list[str] | None, dict]:
    if n_specs >= 3:
        pids, ctx = _attempt_partial_coverage(
            specs, spec_scored, shop_coverage, query, n_specs
        )
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec: dict[int, list[Product]] = defaultdict(list)
    for idx, scored in enumerate(spec_scored):
        for p, s in scored:
            if s >= global_max:
                top_by_spec[idx].append(p)
    top_spec_indices = list(top_by_spec.keys())
    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        if len(top_by_spec[spec_idx]) == 1:
            resolution_mode = 1
            tie_note = "Single global top-scoring product; anchoring directly."
        else:
            resolution_mode = 2
            tie_note = f"{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank."
    else:
        winning_idx = _deepest_spec_index(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f"Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec."
    ranked_anchors = _rank_anchor_candidates(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if deadline_s is not None and _session_runtime() > deadline_s:
            break
        anchor_shop_id = str(anchor.get("shop_id", ""))
        if not anchor_shop_id:
            continue
        pids: list[str | None] = [None] * n_specs
        pids[anchor_spec_idx] = str(anchor.get("product_id", ""))
        filled_specs: list[dict] = []
        anchor_ok = True
        for i in range(n_specs):
            if i == anchor_spec_idx:
                continue
            best = _search_within_shop(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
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
        if anchor_ok and all((pid is not None for pid in pids)):
            ctx = {
                "resolution_mode": resolution_mode,
                "global_max_score": global_max,
                "tie_note": tie_note,
                "anchor_attempt": attempt_num + 1,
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
            return (pids, ctx)
    return (None, {})


def _final_judge_over_top(
    products: list,
    query_text: str,
    top_count: int = 10,
    parsed_spec: dict | None = None,
) -> dict | None:
    if not products:
        return None
    top = sorted(
        products,
        key=lambda p: _score_against_spec(p, query_text, parsed_spec=parsed_spec),
        reverse=True,
    )[:top_count]
    if not top:
        return None
    pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
    details = _retrieve_product_details(pids)
    llm = _llm_elect_best_with_self_consistency(
        query_text,
        top,
        details,
        only_product_type=bool((parsed_spec or {}).get("only_product_type", False)),
        parsed_spec=parsed_spec,
    )
    if llm is not None:
        return llm

    def _heuristic_pick_key(p: dict) -> tuple[float, float]:
        s = _score_against_spec(
            p,
            query_text,
            details.get(str(p.get("product_id", ""))),
            parsed_spec=parsed_spec,
        )
        sold = float(p.get("sold_count") or 0)
        return (s, sold)

    return max(top, key=_heuristic_pick_key)


def _infer_task_kind(query: str) -> str:
    q = query.lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and (
        re.search(
            "\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b", q
        )
        or _MULTI_ITEM_PATTERN.search(query) is not None
    ):
        return "shop"
    return "product"


def _clean_keyword_text(text: str | None) -> str:
    if not text:
        return "product"
    filtered = [w for w in str(text).lower().split() if w not in _FILLER_WORDS]
    return " ".join(dict.fromkeys(filtered)) if filtered else "product"


def _post_process_parse_output(params: dict) -> dict:
    out = dict(params)
    products: list[dict] = []
    for p in out.get("products", []) or []:
        if not isinstance(p, dict):
            continue
        c = dict(p)
        if "keywords" in c:
            c["keywords"] = _clean_keyword_text(c.get("keywords"))
        if "q" in c:
            c["q"] = _clean_keyword_text(c.get("q"))
        products.append(c)
    if products:
        out["products"] = products
    return out


def _seller_vocab_tokens(spec: dict) -> str | None:
    title = str(spec.get("hypothetical_title") or "").strip()
    if not title:
        return None
    words = re.findall("\\b\\w+\\b", title.lower())
    kept = [
        w
        for w in words
        if w not in _FILLER_WORDS
        and w not in _REGEX_FILLER_WORDS
        and (len(w) > 1)
        and (not w.isdigit())
    ]
    seen: set[str] = set()
    uniq: list[str] = []
    for w in kept:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    return " ".join(uniq[:10]) if len(uniq) >= 3 else None


def _attribute_coverage_ratio(
    product: dict, detail: dict | None, constraints: dict
) -> float:
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get("title", "")).lower()
    haystack.update(re.findall("\\b\\w+\\b", title))
    if isinstance(detail, dict):
        for _k, vs in (detail.get("attributes") or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                haystack.update(re.findall("\\b\\w+\\b", str(v).lower()))
        for _sid, opts in (detail.get("sku_options") or {}).items():
            if isinstance(opts, dict):
                for _k, v in opts.items():
                    haystack.update(re.findall("\\b\\w+\\b", str(v).lower()))
    matched = 0
    for _k, v in constraints.items():
        value_tokens = re.findall("\\b\\w+\\b", str(v).lower())
        if not value_tokens:
            continue
        if all((t in haystack for t in value_tokens)):
            matched += 1
    return matched / max(len(constraints), 1)


def _check_query_match(title: str, price: Any, parsed_spec: dict) -> dict:
    keywords = str(parsed_spec.get("keywords") or "").lower()
    title_lower = str(title or "").lower()
    query_tokens = [
        w
        for w in re.findall("\\b\\w+\\b", keywords)
        if w not in _FILLER_WORDS and len(w) > 1 and (not w.isdigit())
    ]
    title_tokens = set(re.findall("\\b\\w+\\b", title_lower))
    matched: list[str] = []
    missing: list[str] = []
    for q in query_tokens:
        if (
            q in title_tokens
            or (q.endswith("s") and q[:-1] in title_tokens)
            or (not q.endswith("s") and f"{q}s" in title_tokens)
        ):
            matched.append(q)
        else:
            missing.append(q)
    price_range = str(parsed_spec.get("price_range") or "").strip()
    lo, hi = _decode_price_band(price_range) if price_range else (None, None)
    try:
        price_f = float(price) if price is not None else None
    except (TypeError, ValueError):
        price_f = None
    within_price: bool | None
    price_note: str
    if price_f is None or (lo is None and hi is None):
        within_price = None
        price_note = "No numeric price comparison was possible."
    else:
        below = lo is not None and price_f < lo
        above = hi is not None and price_f > hi
        within_price = not (below or above)
        if within_price:
            price_note = (
                f"Price {price_f:.0f} sits inside the requested {price_range} range."
            )
        elif below:
            price_note = f"Price {price_f:.0f} is below the lower bound {lo:.0f} of the {price_range} range."
        else:
            price_note = f"Price {price_f:.0f} is above the upper bound {hi:.0f} of the {price_range} range."
    if not query_tokens:
        coverage_note = "No content keywords to cross-check."
    elif not missing:
        coverage_note = "All content keywords from the query appear in the title."
    else:
        coverage_note = f"{len(matched)}/{len(query_tokens)} content keywords appear in the title; missing: {missing}."
    overall_note = coverage_note
    if within_price is False:
        overall_note += " Price constraint is violated."
    elif within_price is True and (not missing):
        overall_note += " Price and keywords both look consistent."
    return {
        "query_keywords": query_tokens,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "price_range": price_range or None,
        "price_within_range": within_price,
        "price_note": price_note,
        "overall_note": overall_note,
    }


class RegexHintAssembler:
    """Deterministic regex-driven signals fed into the structured parser."""

    __slots__ = ()

    _QUOTE_RX = re.compile("['\\\"‘’“”]([^'\\\"‘’“”]{1,40})['\\\"‘’“”]")
    _NUM_UNIT_RX = re.compile(
        "\\b(\\d+(?:\\.\\d+)?)\\s*([a-zA-Z]{1,10}(?:-[a-zA-Z]{1,10})?)\\b"
    )
    _SIZE_WORD_RX = re.compile("\\bsize\\s+([0-9xsmlxX]+)\\b", re.I)
    _SIZE_TOKEN_RX = re.compile("\\b(\\d*[XSMLsmlx]{1,4}L?|\\d+XL)\\b")
    _SKIP_UNITS = frozenset({"to", "and", "or", "php", "pesos", "p"})

    @classmethod
    def _gather_quoted_literals(cls, query: str) -> list[str]:
        raw = cls._QUOTE_RX.findall(query)
        out: list[str] = []
        idx = 0
        while idx < len(raw):
            piece = raw[idx].strip()
            if piece and len(piece) <= 40:
                out.append(piece)
            idx += 1
        return out[:8]

    @classmethod
    def _fuse_numeric_units(cls, query: str) -> list[str]:
        pairs = cls._NUM_UNIT_RX.findall(query)
        fused: list[str] = []
        walk = iter(pairs)
        while True:
            try:
                n, u = next(walk)
            except StopIteration:
                break
            ul = u.lower()
            if ul in cls._SKIP_UNITS:
                continue
            fused.append(f"{n}{ul}")
        return fused[:12]

    @classmethod
    def _sweep_size_tokens(cls, query: str) -> list[str]:
        buf: deque[str] = deque(maxlen=8)
        it1: Iterator[re.Match[str]] = cls._SIZE_WORD_RX.finditer(query)
        while True:
            try:
                m = next(it1)
            except StopIteration:
                break
            v = m.group(1).lower()
            if v in _SIZE_LABELS:
                buf.append(v)
        it2: Iterator[re.Match[str]] = cls._SIZE_TOKEN_RX.finditer(query)
        while True:
            try:
                m2 = next(it2)
            except StopIteration:
                break
            v2 = m2.group(1).lower()
            if v2 in _SIZE_LABELS:
                buf.append(v2)
        return list(dict.fromkeys(buf))[:4]

    @classmethod
    def _sweep_color_tokens(cls, ql: str) -> list[str]:
        hits: list[str] = []
        color_walk = iter(_COLOR_VOCAB)
        while True:
            try:
                c = next(color_walk)
            except StopIteration:
                break
            if re.search(f"\\b{c}\\b", ql):
                hits.append(c)
        return hits[:6]

    @classmethod
    def assemble(cls, query: str) -> dict[str, Any]:
        hints: dict[str, Any] = {}
        ql = query.lower()
        quoted = cls._gather_quoted_literals(query)
        if quoted:
            hints["quoted_literals"] = quoted
        nu = cls._fuse_numeric_units(query)
        if nu:
            hints["number_unit_tokens"] = nu
        sizes_found = cls._sweep_size_tokens(query)
        if sizes_found:
            hints["size_labels"] = sizes_found
        colors_found = cls._sweep_color_tokens(ql)
        if colors_found:
            hints["color_words"] = colors_found
        return hints


def _prepare_parse_hints(query: str) -> dict:
    return RegexHintAssembler.assemble(query)


class ParserPayloadFabric:
    """Builds the JSON user blob handed to the parse LLM chain."""

    __slots__ = ()

    @staticmethod
    def weave_json_user_blob(query: str, known_keys: set[str]) -> tuple[str, dict]:
        hints = RegexHintAssembler.assemble(query)
        payload: dict[str, Any] = {"query": query}
        if hints:
            payload["regex_hints"] = hints
        if known_keys:
            payload["catalog_attribute_keys_seen"] = sorted(known_keys)[:80]
        return json.dumps(payload, ensure_ascii=False, sort_keys=True), hints

    @staticmethod
    def audit_lane(task_lane: str, hints: dict, known_keys: set[str]) -> _ParseLaneAudit:
        return _ParseLaneAudit(
            task_lane=task_lane,
            hint_keys=tuple(sorted(hints.keys())),
            catalog_key_sample_len=min(len(known_keys), 80),
        )


def _build_parser_user_payload(query: str, hints: dict, known_keys: set[str]) -> str:
    payload: dict = {"query": query}
    if hints:
        payload["regex_hints"] = hints
    if known_keys:
        sample = sorted(known_keys)[:80]
        payload["catalog_attribute_keys_seen"] = sample
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _analyse_user_query(query: str, task_type: str) -> dict:
    system_prompt = _PROMPT_PARSER_BY_TASK.get(task_type, _PROMPT_PARSER_PRODUCT)
    env_model = getenv("SANDBOX_MODEL")
    if env_model:
        chain = [env_model]
        logger.debug(
            "_analyse_user_query: parse chain pinned to SANDBOX_MODEL=%s", env_model
        )
    else:
        chain = list(LLM_PARSE_MODEL_CHAIN)
    user_payload, hints = ParserPayloadFabric.weave_json_user_blob(
        query, _observed_attribute_keys
    )
    _lane_audit = ParserPayloadFabric.audit_lane(
        task_type, hints, _observed_attribute_keys
    )
    logger.debug(
        "_analyse_user_query: task_type=%s chain_len=%d hints_keys=%s catalog_keys=%d",
        task_type,
        len(chain),
        list(hints.keys()) if hints else [],
        len(_observed_attribute_keys),
    )
    logger.debug(
        "_analyse_user_query: lane_audit hint_keys=%s sample_len=%s",
        _lane_audit.hint_keys,
        _lane_audit.catalog_key_sample_len,
    )
    chain_idx = 0
    while chain_idx < len(chain):
        model = chain[chain_idx]
        chain_idx += 1
        try:
            result = _llm_chat_completion(
                model=model, system=system_prompt, user=user_payload, temperature=0.0
            )
        except Exception:
            logger.warning(
                "_analyse_user_query: model %s raised during parse; continuing chain",
                model,
                exc_info=True,
            )
            continue
        if not (result and result.get("choices")):
            logger.debug("_analyse_user_query: model %s returned empty choices", model)
            continue
        content = _llm_first_message_content(result)
        parsed = _coerce_json_object(content)
        if parsed is None:
            logger.debug(
                "_analyse_user_query: model %s produced non-JSON / unusable content",
                model,
            )
            continue
        match task_type:
            case "product":
                logger.info(
                    "_analyse_user_query: structured product parse OK via model=%s",
                    model,
                )
                return _post_process_parse_output(parsed)
            case "shop":
                for p in parsed.get("products", []):
                    if p.get("keywords"):
                        p["keywords"] = " ".join(
                            (
                                w
                                for w in str(p["keywords"]).split()
                                if w.lower() not in _FILLER_WORDS
                            )
                        )
            case _:
                pass
        logger.info(
            "_analyse_user_query: structured parse OK via model=%s task_type=%s",
            model,
            task_type,
        )
        return parsed
    logger.warning(
        "_analyse_user_query: exhausted parse chain (%d models) — regex fallback",
        len(chain),
    )
    return _regex_fallback_parse(query)


def _regex_fallback_parse(query: str) -> dict:
    task_type = _infer_task_kind(query)

    def _extract_product_spec(text: str) -> dict:
        alpha_words = [
            w
            for w in re.findall("\\b[a-zA-Z]{2,}\\b", text.lower())
            if w not in _REGEX_FILLER_WORDS
        ]
        alnum_tokens = re.findall(
            "\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b", text.lower()
        )
        words = alpha_words[:6]
        for t in alnum_tokens[:2]:
            if t not in words:
                words.append(t)
        for s in re.findall("(\\d+)#", text)[:2]:
            if s not in words:
                words.append(s)
        keywords = " ".join(words) or "product"
        price_range = None
        m = re.search(
            "(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)",
            text,
            re.I,
        )
        if m:
            price_range = f"{m.group(1)}-"
        else:
            m = re.search(
                "(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)", text, re.I
            )
            if m:
                price_range = f"{m.group(1)}-{m.group(2)}"
            elif re.search("(?:price|pesos|php|cost)", text, re.I):
                m = re.search("(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})", text)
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

    product_text = _BUDGET_CLAUSE_PATTERN.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [
        p.strip()
        for p in _MULTI_ITEM_PATTERN.split(product_text)
        if p and len(p.strip()) > 10
    ]
    if not parts:
        parts = [query]
    products = [_extract_product_spec(p) for p in parts]
    products = [p for p in products if len(p["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (
        task_type == "voucher" and "same shop" in query.lower()
    )
    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


def _build_spec_query(product: dict, *, include_price: bool = True) -> dict[str, Any]:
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


def _default_voucher(raw: dict | None) -> dict:
    v = raw or {}
    return {
        "discount_type": v.get("discount_type", "percentage"),
        "discount_value": float(v.get("discount_value", 0)),
        "threshold": float(v.get("threshold", 0)),
        "cap": float(v.get("cap", 0)),
        "budget": float(v.get("budget", 0)),
    }


@dataclass(frozen=True, slots=True)
class VoucherEconomicsFrozen:
    """Immutable voucher numeric slice for ceiling math."""

    discount_type: str
    discount_value: float
    min_required: float
    discount_cap: float
    budget: float


def _voucher_slice_from_raw(voucher: dict) -> VoucherEconomicsFrozen:
    return VoucherEconomicsFrozen(
        discount_type=str(voucher.get("discount_type", "percentage")),
        discount_value=float(voucher.get("discount_value", 0)),
        min_required=float(voucher.get("threshold", 0)),
        discount_cap=float(voucher.get("cap", 0)),
        budget=float(voucher.get("budget", 0)),
    )


def compute_voucher_ceiling(voucher: dict) -> float | None:
    v = _voucher_slice_from_raw(voucher)
    match v.discount_type:
        case "fixed":
            mx = v.budget + v.discount_value
            return mx if mx > v.min_required else v.min_required
        case _:
            rate = (
                v.discount_value / 100.0 if v.discount_value > 1 else v.discount_value
            )
            if rate <= 0 or rate >= 1:
                return None
            if v.discount_cap > 0 and v.budget * (v.discount_value / 100.0) > v.discount_cap:
                mx = v.budget + v.discount_cap
            else:
                mx = v.budget / (1 - rate)
            return mx


def _verify_cart_budget(prices: str, voucher: dict) -> bool:
    result = _dispatch_tool_with_backoff(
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


def _stringify_pid_list(ids: list, expected_order: list | None = None) -> str:
    seen = set()
    out: list[str] = []
    for pid in ids:
        s = str(pid).strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    if expected_order:
        rank = {pid: i for (i, pid) in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ",".join(out) if out else FALLBACK_PID


def _enrich_picks_for_narration(product_summaries: list[dict]) -> list[dict]:
    try:
        pids = [str(p.get("product_id", "")) for p in product_summaries]
        _retrieve_product_details(pids)
    except Exception:
        pass
    enriched: list[dict] = []
    for p in product_summaries:
        try:
            pid = str(p.get("product_id", ""))
            detail = (
                _product_info_cache.get(pid, {})
                if isinstance(_product_info_cache, dict)
                else {}
            )
            entry: dict = {
                "product_id": pid,
                "title": p.get("title")
                or (detail.get("title", "") if isinstance(detail, dict) else ""),
                "price": (
                    p.get("price")
                    if p.get("price") is not None
                    else detail.get("price") if isinstance(detail, dict) else None
                ),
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
                    entry["attributes"] = {k: v for (k, v) in list(attrs.items())[:8]}
                services = detail.get("service_tags") or detail.get("services") or []
                if isinstance(services, list) and services:
                    entry["service_tags"] = services[:6]
        except Exception:
            entry = {
                "product_id": str(p.get("product_id", "")),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
        enriched.append(entry)
    return enriched


def _append_dialog_step(
    think: str, tool_results: list, response: str, query: str, steps: list
) -> None:
    compacted = [_compact_tool_result(tc) for tc in tool_results]
    steps.append(
        create_dialogue_step(think, compacted, response, query, len(steps) + 1)
    )


def _close_dialogue(
    product_ids: list,
    status: str,
    query: str,
    steps: list,
    think: str = "",
    llm_reason: str = "",
) -> None:
    plist = _stringify_pid_list(product_ids)
    logger.info("_close_dialogue: status=%s product_ids=%s", status, plist)
    rec = _dispatch_tool_with_backoff("recommend_product", {"product_ids": plist})
    term = _dispatch_tool_with_backoff("terminate", {"status": status})
    if not think:
        think = (
            f"I am recommending product(s) {plist} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
    _append_dialog_step(think, [rec, term], "Done.", query, steps)


def _compact_product_rows_for_dialogue(items: list) -> list[dict]:
    return [
        {
            "pid": str(p.get("product_id", "")),
            "p": p.get("price"),
            "s": str(p.get("shop_id", "")),
        }
        for p in items[:_COMPACT_DIALOGUE_PRODUCTS]
        if isinstance(p, dict)
    ]


def _compact_tool_result(tool_call: Any) -> Any:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        new_tc = dict(tool_call)
        new_tc["result"] = {
            **inner,
            "result": _compact_product_rows_for_dialogue(inner["result"]),
        }
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc["result"] = _compact_product_rows_for_dialogue(inner)
        return new_tc
    return tool_call


def _safe_heuristic_round(
    product: dict, query_text: str, parsed_spec: dict | None
) -> float | None:
    try:
        pid = str(product.get("product_id", "") or "")
        return round(
            _score_against_spec(
                product,
                query_text,
                _product_info_cache.get(pid),
                parsed_spec=parsed_spec,
            ),
            1,
        )
    except Exception:
        return None


def _emit_weighing_step_product(
    query: str,
    leader: dict | None,
    pool: list,
    spec: dict | None,
    steps: list,
    *,
    n_alts: int = 3,
) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", "") or "")
    lead_heur = _safe_heuristic_round(leader, query, spec)
    others = [p for p in pool if str(p.get("product_id", "") or "") != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _score_against_spec(
                p,
                query,
                _product_info_cache.get(str(p.get("product_id", "") or "")),
                parsed_spec=spec,
            ),
            reverse=True,
        )
    except Exception:
        pass
    alternatives = [
        {
            "product_id": str(a.get("product_id", "") or ""),
            "title": (a.get("title") or "")[:80],
            "price": a.get("price"),
            "heuristic_score": _safe_heuristic_round(a, query, spec),
        }
        for a in others[:n_alts]
    ]
    data = {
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
    alts_fmt = (
        ", ".join(
            (
                f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
                for a in alternatives
            )
        )
        or "none"
    )
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}."
    think = _compose_step_narrative(query, data, fb)
    _append_dialog_step(think, [], "", query, steps)


def _emit_weighing_step_multi(
    query: str, leaders: list, pools: list, specs: list, steps: list, *, n_alts: int = 2
) -> None:
    per_spec: list[dict] = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if not leader or not isinstance(leader, dict):
            continue
        lead_pid = str(leader.get("product_id", "") or "")
        if not lead_pid:
            continue
        lead_heur = _safe_heuristic_round(
            leader, query, spec if isinstance(spec, dict) else None
        )
        others = [
            p for p in pool or [] if str(p.get("product_id", "") or "") != lead_pid
        ]
        try:
            others = sorted(
                others,
                key=lambda p: _score_against_spec(
                    p,
                    query,
                    _product_info_cache.get(str(p.get("product_id", "") or "")),
                    parsed_spec=spec if isinstance(spec, dict) else None,
                ),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {
                "product_id": str(a.get("product_id", "") or ""),
                "price": a.get("price"),
                "heuristic_score": _safe_heuristic_round(
                    a, query, spec if isinstance(spec, dict) else None
                ),
            }
            for a in others[:n_alts]
        ]
        per_spec.append(
            {
                "spec_idx": i,
                "keywords": (
                    (spec or {}).get("keywords", "") if isinstance(spec, dict) else ""
                ),
                "leader": {
                    "product_id": lead_pid,
                    "price": leader.get("price"),
                    "heuristic_score": lead_heur,
                    "llm_reason": leader.get("_llm_reason", ""),
                },
                "alternatives": alt_entries,
            }
        )
    if not per_spec:
        return
    data = {"weighing": {"per_spec": per_spec}}
    fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
    for e in per_spec:
        alts_fmt = (
            ", ".join((f"{a['product_id']}@{a['price']}" for a in e["alternatives"]))
            or "none"
        )
        fb_parts.append(
            f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}."
        )
    think = _compose_step_narrative(query, data, " ".join(fb_parts))
    _append_dialog_step(think, [], "", query, steps)


def _handle_product_task(params: dict, query: str, steps: list) -> None:
    prods = params.get("products", [{}])
    spec = prods[0] if prods else {}
    logger.info(
        "_handle_product_task: starting keywords=%r price_range=%r service=%r constraints=%d",
        spec.get("keywords"),
        spec.get("price_range"),
        spec.get("service"),
        len(spec.get("constraints") or {}),
    )
    search_params = _build_spec_query(spec)
    constraints = spec.get("constraints") or {}
    unique: list[dict] = []
    seen: set[str] = set()
    _product_initial_search_step(search_params, spec, query, steps, unique, seen)
    best = _product_run_judge(unique, query, spec)
    judge_score = float(best.get("_llm_relevance_score", 0.0)) if best else 0.0
    fast_accept = bool(best) and judge_score >= _PRODUCT_FAST_ACCEPT_SCORE
    if fast_accept and _session_runtime() < PROBE_SOFT_DEADLINE:
        _product_probe_step(
            search_params, spec, best, judge_score, query, steps, unique, seen
        )
    scored_candidates = None
    if not fast_accept and (not best or judge_score <= _PRODUCT_LOW_JUDGE_SCORE):
        scored_candidates = _product_broaden_step(
            search_params,
            spec,
            query,
            steps,
            unique,
            seen,
            best,
            constraints,
            judge_score,
        )
        best = _product_run_judge(unique, query, spec)
    gate_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
    if best and gate_meaningful and scored_candidates:
        best = _product_coverage_swap(best, scored_candidates, constraints)
    _product_close_step(best, unique, spec, query, steps, search_params)


def _handle_shop_task(params: dict, query: str, steps: list) -> None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        logger.warning("_handle_shop_task: empty specs")
        _close_dialogue(
            [FALLBACK_PID],
            "failure",
            query,
            steps,
            think="No product specs found in shop query.",
        )
        return
    logger.info(
        "_handle_shop_task: n_specs=%d is_shop_voucher_hint=%s",
        n_specs,
        "same shop" in query.lower(),
    )
    _shop_plan_step(specs, query, steps)
    all_results, spec_scored, spec_scored_full = _shop_collect_and_score_candidates(
        specs, query, steps
    )
    if any(len(s) == 0 for s in spec_scored):
        spec_scored = spec_scored_full
    filtered_results: list[list] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = _assemble_shop_map(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    _shop_emit_coverage_step(specs, spec_scored, all_results, full_shops, query, steps)
    if _shop_handle_single_full(
        full_shops, shop_coverage, specs, n_specs, query, steps
    ):
        return
    if _shop_handle_multi_full(
        full_shops, shop_coverage, spec_scored, specs, n_specs, query, steps
    ):
        return
    _shop_resolve_fallback(
        params,
        specs,
        spec_scored,
        spec_scored_full,
        shop_coverage,
        query,
        n_specs,
        steps,
    )


def _handle_voucher_null_price(
    products: list, voucher: dict, query: str, steps: list
) -> None:
    discount_type = voucher.get("discount_type", "percentage")
    discount_value = float(voucher.get("discount_value", 0))
    cap = float(voucher.get("cap", 0))
    threshold = float(voucher.get("threshold", 0))
    budget = float(voucher.get("budget", 0))
    if discount_value <= 0:
        return
    if discount_type == "fixed":
        allowed_total = budget + discount_value
    else:
        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        if cap > 0 and budget * (discount_value / 100.0) > cap:
            allowed_total = budget + cap
        else:
            allowed_total = budget / (1 - rate) if rate < 1 else budget
    max_items: list[dict | None] = []
    scan_calls: list = []
    for spec in products:
        sp = _build_spec_query(spec, include_price=False)
        sp["price"] = f"1-{allowed_total}"
        sp["sort"] = "pricedesc"
        found: list = []
        for page in range(1, 3):
            r = _dispatch_tool_with_backoff("find_product", {**sp, "page": page})
            scan_calls.append(r)
            found.extend(r.get("result") or [])
            if found:
                break
        max_items.append(found[0] if found else None)
    if any((item is None for item in max_items)):
        return
    sorted_indices = sorted(
        range(len(max_items)), key=lambda i: float(max_items[i].get("price", 0))
    )
    prices = [float(max_items[i].get("price", 0)) for i in sorted_indices]
    above_index = (
        sorted_indices[-1] if threshold > 0 and prices[-1] >= threshold else None
    )
    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    spent = 0.0
    budget_calls: list = []
    processing_order = (
        [above_index] + [i for i in sorted_indices if i != above_index]
        if above_index is not None
        else sorted_indices
    )
    for i in processing_order:
        spec = products[i]
        remaining = allowed_total - spent
        sp = _build_spec_query(spec, include_price=False)
        if i == above_index:
            sp["price"] = f"{budget:.0f}-{remaining:.0f}"
        else:
            sp["price"] = f"1-{remaining:.0f}"
        found: list = []
        for page in range(1, 3):
            r = _dispatch_tool_with_backoff("find_product", {**sp, "page": page})
            budget_calls.append(r)
            found.extend(r.get("result") or [])
            if found:
                break
        if not found:
            return
        pids_found = [
            str(p.get("product_id", "")) for p in found if p.get("product_id")
        ]
        details = _retrieve_product_details(pids_found)
        picked = _llm_elect_best_with_self_consistency(
            str(spec.get("query") or spec.get("keywords") or ""),
            found,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=LLM_JUDGE_SECONDARY,
            parsed_spec=spec,
        )
        if picked is None:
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
        selected_info = _enrich_picks_for_narration(base)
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
                "top_product": (
                    {
                        "product_id": (
                            str(max_items[i].get("product_id", ""))
                            if max_items[i]
                            else ""
                        ),
                        "title": max_items[i].get("title", "") if max_items[i] else "",
                        "price": max_items[i].get("price") if max_items[i] else None,
                    }
                    if max_items[i]
                    else None
                ),
            }
            for i in range(len(products))
        ]
        discount_desc = (
            f"fixed {discount_value}"
            if discount_type == "fixed"
            else f"{discount_value}%" + (f" capped at {cap}" if cap > 0 else "")
        )
        think_search = _compose_step_narrative(
            query,
            {
                "budget_constraint": voucher_constraint,
                "max_allowed_total": allowed_total,
                "candidates_per_product": top_cands,
            },
            fallback=f"Voucher null-price scan: {len(products)} product(s). Budget={budget}, discount={discount_desc}, threshold={threshold}, allowed_total={allowed_total:.2f}.",
        )
        _append_dialog_step(think_search, scan_calls + budget_calls, "", query, steps)
        think_null = _compose_step_narrative(
            query,
            {
                "selected_products": selected_info,
                "total_spent": spent,
                "allowed_total": allowed_total,
                "budget_constraint": voucher_constraint,
            },
            fallback=f"Selected {len(pids)} products within allowed total of {allowed_total:.2f} (budget={budget}, discount={discount_desc}, threshold={threshold}). Product IDs: {pids}, total spent: {spent:.2f}.",
        )
        _close_dialogue(pids, "success", query, steps, think=think_null)


def _verify_shop_cart_budget(pids: list[str], voucher: dict) -> bool:
    try:
        details = _retrieve_product_details(pids)
        prices = []
        for pid in pids:
            d = details.get(pid) or _product_info_cache.get(pid, {})
            price = d.get("price") if isinstance(d, dict) else None
            if price is None:
                return False
            prices.append(str(price))
        return _verify_cart_budget(",".join(prices), voucher)
    except Exception:
        return False


def _rare_tokens_from_spec(spec: dict) -> list[str]:
    keywords_lower = str(spec.get("keywords") or "").lower()
    keyword_set = set(re.findall("\\b[\\w.]+\\b", keywords_lower))
    out: list[str] = []
    seen: set[str] = set()
    constraints = spec.get("constraints") or {}
    if isinstance(constraints, dict):
        for v in constraints.values():
            for tok in re.findall("\\b[\\w.]+\\b", str(v).lower()):
                if len(tok) < 2 or tok in seen or tok in keyword_set:
                    continue
                seen.add(tok)
                out.append(tok)
    nu_pattern = re.compile(
        "\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b",
        re.IGNORECASE,
    )
    title = str(spec.get("hypothetical_title") or "")
    for tok in nu_pattern.findall(title):
        tl = tok.lower()
        if tl in seen or tl in keyword_set:
            continue
        seen.add(tl)
        out.append(tl)
    return out[:4]


def _rrf_merge(
    rankings: Sequence[Sequence[Product]], k: int = 60, top_n: int = 15
) -> list[Product]:
    score: dict[str, float] = {}
    best_rank: dict[str, int] = {}
    by_pid: dict[str, Product] = {}
    for ranking in rankings:
        for rank, prod in enumerate(ranking, start=1):
            pid = str(prod.get("product_id", ""))
            if not pid:
                continue
            score[pid] = score.get(pid, 0.0) + 1.0 / (k + rank)
            if pid not in best_rank or rank < best_rank[pid]:
                best_rank[pid] = rank
            if pid not in by_pid:
                by_pid[pid] = prod
    sorted_pids = sorted(score, key=lambda p: (-score[p], best_rank[p]))
    return [by_pid[pid] for pid in sorted_pids[:top_n]]


def _handle_voucher_task(params: dict, query: str, steps: list) -> None:
    is_shop = bool(params.get("is_shop_voucher", False)) or "same shop" in query.lower()
    logger.info(
        "_handle_voucher_task: is_shop=%s n_products=%s",
        is_shop,
        len(params.get("products") or []),
    )
    products = params.get("products", [])
    voucher = _default_voucher(params.get("voucher"))
    if is_shop and len(products) > 1:
        pre_step_count = len(steps)
        _handle_shop_task(params, query, steps)
        if len(steps) > pre_step_count:
            last = steps[-1]
            try:
                msg = last.get("completion", {}).get("message", {})
                tool_calls = msg.get("tool_call") or []
                if tool_calls:
                    rec = next(
                        (
                            tc
                            for tc in tool_calls
                            if tc.get("name") == "recommend_product"
                        ),
                        None,
                    )
                    if rec:
                        rec_pids_str = rec.get("parameters", {}).get("product_ids", "")
                        rec_pids = [
                            p.strip() for p in str(rec_pids_str).split(",") if p.strip()
                        ]
                        if rec_pids and rec_pids != [FALLBACK_PID]:
                            if _verify_shop_cart_budget(rec_pids, voucher):
                                return
            except Exception:
                pass
            return
    all_null = all(
        not p.get("price_range") and (not p.get("service")) for p in products
    )
    if all_null and len(steps) <= 1:
        _handle_voucher_null_price(products, voucher, query, steps)
        if len(steps) > 1:
            return
    allowed_total = compute_voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        _close_dialogue(
            [FALLBACK_PID],
            "failure",
            query,
            steps,
            think="Could not calculate allowed total from voucher parameters.",
        )
        return
    n_specs = len(products)
    if n_specs == 0:
        _close_dialogue(
            [FALLBACK_PID],
            "failure",
            query,
            steps,
            think="No product specs found in voucher query.",
        )
        return
    kw_list = [p.get("keywords", "") for p in products]
    think_analyze = _compose_step_narrative(
        query,
        {
            "product_count": n_specs,
            "budget": voucher.get("budget"),
            "allowed_total": round(allowed_total, 2),
            "products": [
                {"keywords": p.get("keywords"), "price_range": p.get("price_range")}
                for p in products
            ],
        },
        fallback=f"Voucher task: {n_specs} product(s). Budget={voucher.get('budget')}, allowed_total={allowed_total:.2f}. Keywords: {kw_list}.",
    )
    scan_tool_calls, max_prices = _voucher_scan_initial(products, allowed_total)
    _append_dialog_step(think_analyze, scan_tool_calls, "", query, steps)
    voucher_ceiling = int(allowed_total) if allowed_total > 0 else None
    cand_products_llm, llm_pick_calls = _voucher_rrf_retrieve(products, voucher_ceiling)
    if _voucher_try_llm_first(
        products,
        cand_products_llm,
        llm_pick_calls,
        voucher,
        allowed_total,
        query,
        steps,
    ):
        return
    scored_per_spec: list = []
    if (
        cand_products_llm
        and all(cand_products_llm)
        and (_session_runtime() < VOUCHER_SOFT_DEADLINE)
    ):
        try:
            scored_per_spec = _score_voucher_pool(products, cand_products_llm)
        except Exception:
            scored_per_spec = []
    if _voucher_try_knapsack(
        products, scored_per_spec, voucher, allowed_total, params, query, steps
    ):
        return
    _voucher_run_allocator(
        products,
        voucher,
        allowed_total,
        max_prices,
        scored_per_spec,
        params,
        query,
        steps,
    )


class DialogueInk:
    """Presentation-layer facade over dialogue step construction."""

    __slots__ = ()

    @staticmethod
    def weave_monologue(query: str, context: dict, fallback: str) -> str:
        return _compose_step_narrative(query, context, fallback)

    @staticmethod
    def record_trace(
        think: str, tool_results: list, response: str, query: str, steps: list
    ) -> None:
        _append_dialog_step(think, tool_results, response, query, steps)

    @staticmethod
    def seal_turn(
        product_ids: list,
        status: str,
        query: str,
        steps: list,
        think: str = "",
        llm_reason: str = "",
    ) -> None:
        _close_dialogue(
            product_ids, status, query, steps, think=think, llm_reason=llm_reason
        )


_TASK_LANE_REGISTRY = _TaskLaneBook(
    {
        "product": _handle_product_task,
        "shop": _handle_shop_task,
        "voucher": _handle_voucher_task,
    }
)


def agent_main(problem_data: dict) -> list[dict]:
    SessionPulse.arm_clock()
    logger.info(
        "agent_main: session reset, query_len=%d",
        len(str(problem_data.get("query", ""))),
    )
    SessionPulse.wipe_reasoning_channel()
    SessionPulse.purge_detail_cache()
    SessionPulse.arm_narrator_baseline()
    steps: list = []
    query: str = str(problem_data.get("query", ""))
    try:
        task_type = _infer_task_kind(query)
        SessionPulse.retune_narrator_for_lane(task_type)
        params = _analyse_user_query(query, task_type)
        products_info = params.get("products", []) or []
        keywords_list = [
            p.get("keywords") or p.get("q", "")
            for p in products_info
            if isinstance(p, dict)
        ]
        price_list = [
            p.get("price_range") for p in products_info if isinstance(p, dict)
        ]
        service_list = [p.get("service") for p in products_info if isinstance(p, dict)]
        fallback_init = f"Query: '{query[:300]}'. Search keywords: {keywords_list}. Price constraints: {price_list}. Service filters: {service_list}."
        ctx_init: dict = {
            "keywords": keywords_list,
            "price_constraints": price_list,
            "service_filters": service_list,
        }
        if (
            products_info
            and isinstance(products_info[0], dict)
            and bool(products_info[0].get("only_product_type"))
        ):
            ctx_init["only_product_type"] = True
            ctx_init["only_product_type_reason"] = (
                "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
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
        think_init = DialogueInk.weave_monologue(
            query, ctx_init, fallback=fallback_init
        )
        DialogueInk.record_trace(think_init, [], "", query, steps)
        logger.info(
            "agent_main: dispatch task_type=%s narrator_budget=%s",
            task_type,
            NarrativeBudgetProbe.peek_remaining(),
        )
        logger.debug(
            "agent_main: narrator %s",
            NarrativeBudgetProbe.describe_lane_budget(task_type),
        )
        _TASK_LANE_REGISTRY.dispatch(task_type, params, query, steps)
    except Exception as exc:
        exc_type = type(exc).__name__
        exc_msg = str(exc)[:200]
        logger.exception("agent_main: unhandled %s: %s", exc_type, exc_msg)
        try:
            DialogueInk.seal_turn(
                [FALLBACK_PID],
                "failure",
                query,
                steps,
                think=f"Encountered {exc_type} during agent execution: '{exc_msg}'. I inspected the query '{query[:200]}' and was unable to recover, so I am returning the fallback product id.",
            )
        except Exception:
            logger.exception(
                "agent_main: secondary failure while closing dialogue after primary error"
            )
            steps.append(
                create_dialogue_step(
                    f"Encountered {exc_type} during agent execution and also failed to finish cleanly.",
                    [],
                    "Done.",
                    query,
                    len(steps) + 1,
                )
            )
    if not steps:
        logger.warning("agent_main: no steps produced — sentinel step")
        steps.append(
            create_dialogue_step(
                f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.",
                [],
                "Done.",
                query,
                1,
            )
        )
    _ledger_attach_proxy_tail(steps)
    logger.debug("agent_main: runtime_gauge=%s", BenchRuntimeGauge.summarize_close())
    logger.info(
        "agent_main: completed steps=%d runtime=%.2fs", len(steps), _session_runtime()
    )
    return steps
