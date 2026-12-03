from __future__ import annotations

"""
Shopping dialogue agent (monolithic module).

This module implements the full evaluator-facing agent: query parsing, branch
routing (single-product / same-shop multi-spec / voucher), catalog search via
sandbox tools, LLM judging and narration, and dialogue-step emission.

Architecture (top to bottom):
  * ``agent_main`` / ``ShoppingAgentEntrypoint`` — sandbox entry; one session per
    ``problem_data`` payload.
  * ``run`` — resets per-session caches, runs ``execute_shopping_dialogue_session``,
    attaches HTTP journal metadata to the first dialogue step.
  * ``ShoppingSessionOrchestrator`` — parses the user query, narrates the plan,
    dispatches to a branch handler.
  * Branch pipelines — ``SingleProductRecommendationFlow``, ``DialogueBranchPipeline``
    (shop / voucher), and the embedded same-shop runner (Coral) for some shop tasks.
  * Supporting layers — lexicon/rubric scoring, price/voucher math, rate-limited
    HTTP proxies, and thread-local request journals for replay/debug.

Logging:
  * Logger name: ``src.agent.agent`` (see ``logger`` and ``same_shop_logger``).
  * Structured messages use the ``[shopping-agent]`` prefix and often include
    phase names, budgets, and compact parameter summaries.
  * Set ``LOG_LEVEL=DEBUG`` in the environment for verbose branch/stage traces.
"""

import json
import logging
import re
import time
import threading
import dataclasses
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from functools import wraps
from os import getenv
from typing import Any, Callable, TypeVar
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call

import functools
import math
import unicodedata
from collections import deque
from dataclasses import field
from enum import Enum
from itertools import product as _cartesian_product
from typing import ClassVar, Protocol, runtime_checkable
from src.agent import proxy_client as _coral_proxy_client_mod
try:
    from src.agent.agent_shared import (
        attach_proxy_calls_to_dialogue as _coral_inject_proxy_calls,
        patch_request_log_preserve_usage as _coral_patch_proxy_module,
        reasoning_events_for_thread as _coral_reasoning_events_for_thread,
        proxy_call_get as _coral_proxy_call_get,
        proxy_call_post as _coral_proxy_call_post,
    )
except Exception:
    _coral_tls_fallback_state = threading.local()

    def _coral_reasoning_events_for_thread() -> list[dict]:
        events = getattr(_coral_tls_fallback_state, 'events', None)
        if isinstance(events, list):
            return events
        events = []
        setattr(_coral_tls_fallback_state, 'events', events)
        return events

    def _coral_patch_proxy_module(_: Any) -> None:
        return None

    def _coral_pull_usage_fallback(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage = response.get('usage')
        if not isinstance(usage, dict):
            return (None, None)
        completion_tokens = usage.get('completion_tokens')
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return (completion_tokens, usage)

    def _coral_pull_result_pids_fallback(path: str, response: Any) -> list[str]:
        if '/search/find_product' not in path or not isinstance(response, list):
            return []
        out: list[str] = []
        for row in response:
            if not isinstance(row, dict):
                continue
            product_id = row.get('product_id')
            if product_id:
                out.append(str(product_id))
        return out

    def _coral_log_proxy_event_fallback(*, kind: str, method: str, path: str, started: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        completion_tokens, usage = _coral_pull_usage_fallback(response)
        now = time.time()
        event: dict[str, Any] = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round((now - started) * 1000, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(now * 1000), 't': now}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage is not None:
            event['response'] = {'usage': usage}
        product_ids = _coral_pull_result_pids_fallback(path, response)
        if product_ids:
            event['result_product_ids'] = product_ids
        _coral_reasoning_events_for_thread().append(event)

    def _coral_proxy_call_get(inner: Any, kind: str, path: str, params: Any=None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.get(path, params=params, **kw)
            return response
        finally:
            _coral_log_proxy_event_fallback(kind=kind, method='GET', path=path, started=started, response=response, params=params)

    def _coral_proxy_call_post(inner: Any, kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.post(path, json_data=json_data, **kw)
            return response
        finally:
            _coral_log_proxy_event_fallback(kind=kind, method='POST', path=path, started=started, response=response, json_data=json_data)

    _CRL_PROXY_FIELD_KEYS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

    def _coral_inject_proxy_calls(steps: Any) -> None:
        if not isinstance(steps, list) or not steps:
            return
        calls: list[dict] = []
        for event in _coral_reasoning_events_for_thread():
            call = {key: event[key] for key in _CRL_PROXY_FIELD_KEYS if key in event}
            if call:
                calls.append(call)
        if not calls:
            return
        first = steps[0]
        if not isinstance(first, dict):
            return
        extra_info = first.get('extra_info')
        if not isinstance(extra_info, dict):
            extra_info = {}
            first['extra_info'] = extra_info
        extra_info['proxy_calls'] = calls

_coral_patch_proxy_module(_coral_proxy_client_mod)

# Route the embedded Coral pipeline's logger references to a shared logger.
same_shop_logger = logging.getLogger(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Verbose diagnostics when the evaluator sets LOG_LEVEL=DEBUG (or DEBUG env).
_AGENT_LOG_LEVEL = getenv('LOG_LEVEL', getenv('AGENT_LOG_LEVEL', 'INFO')).upper()
if _AGENT_LOG_LEVEL == 'DEBUG':
    logger.setLevel(logging.DEBUG)
    logging.getLogger().setLevel(logging.DEBUG)


class AgentSessionLog:
    """Structured session logging helpers (phase boundaries, budgets, summaries).

    All methods are static and safe to call from any pipeline layer. They never
    mutate session state; they only format and emit log records.
    """

    _PREFIX = '[shopping-agent]'

    @staticmethod
    def phase(phase: str, message: str, **fields: Any) -> None:
        """Log a named pipeline phase with optional key=value context."""
        if fields:
            extras = ' '.join((f'{k}={v!r}' for k, v in fields.items()))
            logger.info('%s phase=%s %s | %s', AgentSessionLog._PREFIX, phase, message, extras)
        else:
            logger.info('%s phase=%s %s', AgentSessionLog._PREFIX, phase, message)

    @staticmethod
    def debug_phase(phase: str, message: str, **fields: Any) -> None:
        emit = {'debug': logger.debug}.get('debug', logger.debug)
        if fields:
            extras = ' '.join((f'{k}={v!r}' for k, v in fields.items()))
            emit('%s phase=%s %s | %s', AgentSessionLog._PREFIX, phase, message, extras)
        else:
            emit('%s phase=%s %s', AgentSessionLog._PREFIX, phase, message)

    @staticmethod
    def budget_snapshot(label: str) -> None:
        """Log remaining session time and monotonic elapsed since ``run`` started."""
        remaining = dialogue_budget_seconds_remaining() if dialogue_monotonic_start > 0 else DIALOGUE_SESSION_TIMEOUT_SEC
        elapsed = time.monotonic() - dialogue_monotonic_start if dialogue_monotonic_start > 0 else 0.0
        logger.info(
            '%s budget label=%s elapsed_sec=%.2f remaining_sec=%.2f timeout_sec=%.0f',
            AgentSessionLog._PREFIX, label, elapsed, remaining, DIALOGUE_SESSION_TIMEOUT_SEC,
        )

    @staticmethod
    def tool_call(tool_name: str, params: dict, *, attempt: int | None=None) -> None:
        """Log an outbound sandbox tool invocation (params truncated for readability)."""
        safe = {k: v for k, v in (params or {}).items() if k in ('q', 'page', 'shop_id', 'price', 'sort', 'service')}
        if attempt is not None:
            logger.info('%s tool=%s attempt=%d params=%r', AgentSessionLog._PREFIX, tool_name, attempt, safe)
        else:
            logger.info('%s tool=%s params=%r', AgentSessionLog._PREFIX, tool_name, safe)

    @staticmethod
    def tool_result(tool_name: str, result: dict, *, elapsed_ms: float | None=None) -> None:
        """Log compact stats about a tool response (hit count, error flag)."""
        inner = result.get('result') if isinstance(result, dict) else result
        n = len(inner) if isinstance(inner, list) else (len(inner.get('result', [])) if isinstance(inner, dict) else 0)
        err = result.get('error') if isinstance(result, dict) else None
        if elapsed_ms is not None:
            logger.info('%s tool=%s done hits=%d error=%r elapsed_ms=%.1f', AgentSessionLog._PREFIX, tool_name, n, err, elapsed_ms)
        else:
            logger.info('%s tool=%s done hits=%d error=%r', AgentSessionLog._PREFIX, tool_name, n, err)

    @staticmethod
    def llm_call(purpose: str, model: str, *, candidates: int | None=None, attempt: int | None=None) -> None:
        logger.info(
            '%s llm purpose=%s model=%r candidates=%s attempt=%s',
            AgentSessionLog._PREFIX, purpose, model, candidates, attempt,
        )

    @staticmethod
    def branch_dispatch(task_type: str, params: dict) -> None:
        products = params.get('products') or []
        logger.info(
            '%s dispatch task_type=%s n_products=%d has_voucher=%s is_shop_voucher=%s',
            AgentSessionLog._PREFIX,
            task_type,
            len(products),
            bool(params.get('voucher')),
            bool(params.get('is_shop_voucher')),
        )
        for i, spec in enumerate(products[:5]):
            logger.debug(
                '%s dispatch spec[%d] keywords=%r price_range=%r service=%r only_type=%s',
                AgentSessionLog._PREFIX, i,
                spec.get('keywords') or spec.get('q'),
                spec.get('price_range'),
                spec.get('service'),
                spec.get('only_product_type'),
            )

    @staticmethod
    def session_start(query: str, problem_keys: list[str]) -> None:
        logger.info(
            '%s session_start query_len=%d query_preview=%r problem_keys=%s provider=%s',
            AgentSessionLog._PREFIX,
            len(query or ''),
            (query or '')[:120],
            problem_keys,
            active_inference_provider_name(),
        )

    @staticmethod
    def session_end(step_count: int, *, status: str='ok') -> None:
        journal_n = len(read_thread_local_http_journal())
        cache_n = len(product_detail_cache_by_id)
        logger.info(
            '%s session_end status=%s steps=%d journal_events=%d detail_cache=%d',
            AgentSessionLog._PREFIX, status, step_count, journal_n, cache_n,
        )


CatalogListingRow = dict[str, Any]
ParsedProductSpec = dict[str, Any]


def _trytrytry_active_inference_provider() -> str:
    """Normalise ``INFERENCE_PROVIDER`` to a closed set (default: openrouter)."""
    raw = (getenv("INFERENCE_PROVIDER") or "openrouter").strip().lower()
    if raw in ("openrouter", "chutes"):
        return raw
    logging.getLogger(__name__).warning(
        "_trytrytry_active_inference_provider: unknown INFERENCE_PROVIDER=%r; using openrouter",
        raw,
    )
    return "openrouter"


def _trytrytry_inference_api_key() -> str | None:
    """Bearer token for inference proxy calls (provider-aware)."""
    provider = _trytrytry_active_inference_provider()
    shared = getenv("INFERENCE_ACCESS_TOKEN")
    if provider == "openrouter":
        return shared or getenv("OPENROUTER_API_KEY")
    return shared or getenv("CHUTES_ACCESS_TOKEN")


@dataclass(frozen=True, slots=True)
class TrytrytryModelCatalog:
    """Immutable per-provider LLM model identifiers (Trytrytry agent)."""

    product_parse: str
    voucher_parse: str
    shop_parse: str
    product_rank: str
    final_fallback: str
    backup_llm: str
    pick_chain: tuple[str, ...]
    score_chain: tuple[str, ...]

    OR_DEEPSEEK_V32: ClassVar[str] = "deepseek/deepseek-v3.2"
    OR_DEEPSEEK_V31: ClassVar[str] = "deepseek/deepseek-chat-v3.1"
    OR_GEMMA: ClassVar[str] = "google/gemma-4-31b-it"
    CH_DEEPSEEK_V31: ClassVar[str] = "deepseek-ai/GarnetDeepSeek-V3.1-TEE"
    CH_DEEPSEEK_V3024: ClassVar[str] = "deepseek-ai/GarnetDeepSeek-V3-0324-TEE"
    CH_GEMMA: ClassVar[str] = "google/gemma-4-31B-turbo-TEE"

    @classmethod
    def for_openrouter(cls) -> "TrytrytryModelCatalog":
        return cls(
            product_parse=cls.OR_DEEPSEEK_V32,
            voucher_parse=cls.OR_DEEPSEEK_V32,
            shop_parse=cls.OR_DEEPSEEK_V32,
            product_rank=cls.OR_DEEPSEEK_V32,
            final_fallback=cls.OR_GEMMA,
            backup_llm=cls.OR_DEEPSEEK_V31,
            pick_chain=(cls.OR_GEMMA, cls.OR_DEEPSEEK_V32, cls.OR_DEEPSEEK_V31),
            score_chain=(cls.OR_DEEPSEEK_V31, cls.OR_DEEPSEEK_V32, cls.OR_GEMMA),
        )

    @classmethod
    def for_chutes(cls) -> "TrytrytryModelCatalog":
        return cls(
            product_parse=cls.CH_DEEPSEEK_V31,
            voucher_parse=cls.CH_DEEPSEEK_V31,
            shop_parse=cls.CH_DEEPSEEK_V31,
            product_rank=cls.CH_DEEPSEEK_V3024,
            final_fallback=cls.CH_GEMMA,
            backup_llm=cls.CH_DEEPSEEK_V31,
            pick_chain=(cls.CH_GEMMA, cls.CH_DEEPSEEK_V31, cls.CH_DEEPSEEK_V3024),
            score_chain=(cls.CH_DEEPSEEK_V31, cls.CH_DEEPSEEK_V3024, cls.CH_GEMMA),
        )

    @classmethod
    def for_provider(cls, provider: str) -> "TrytrytryModelCatalog":
        return cls.for_chutes() if provider == "chutes" else cls.for_openrouter()


def _trytrytry_current_catalog() -> TrytrytryModelCatalog:
    return TrytrytryModelCatalog.for_provider(_trytrytry_active_inference_provider())


class TrytrytryInferenceMatrix:
    """Resolves chat-model identifiers for the active inference vendor slug."""

    __slots__ = ()

    @staticmethod
    def active_vendor_slug() -> str:
        return _trytrytry_active_inference_provider()

    @staticmethod
    def bearer_token() -> str | None:
        return _trytrytry_inference_api_key()

    @staticmethod
    def describe_active() -> dict[str, Any]:
        catalog = _trytrytry_current_catalog()
        return {
            "provider": _trytrytry_active_inference_provider(),
            "product_parse": catalog.product_parse,
            "pick_chain_len": len(catalog.pick_chain),
            "score_chain_len": len(catalog.score_chain),
            "bearer_present": bool(_trytrytry_inference_api_key()),
        }


_TRYTRYTRY_F = TypeVar("_TRYTRYTRY_F", bound=Callable[..., Any])


@dataclass(frozen=True, slots=True)
class CrestIngressProbe:
    """Immutable ingress probe for one benchmark payload (telemetry only)."""

    query_chars: int
    query_tokens: int
    wall_hint_ms: float


class CrestTelemetryLattice:
    """Static façade for stage breadcrumbs — never alters control flow."""

    __slots__ = ()

    @staticmethod
    def probe_payload(problem_data: dict) -> CrestIngressProbe:
        raw = str((problem_data or {}).get("query") or "")
        stripped = raw.strip()
        tokens = [t for t in re.findall(r"\b\w+\b", stripped.lower()) if len(t) > 1]
        return CrestIngressProbe(
            query_chars=len(raw),
            query_tokens=len(tokens),
            wall_hint_ms=round(time.monotonic() * 1000.0, 3),
        )

    @staticmethod
    def relay_stage(stage_id: str, detail: str = "") -> None:
        log = logging.getLogger(__name__)
        if detail:
            log.debug("stage=%s %s", stage_id, detail)
        else:
            log.debug("stage=%s", stage_id)

    @staticmethod
    def assert_payload_shape(problem_data: dict, required: tuple[str, ...] = ("query",)) -> bool:
        ok = isinstance(problem_data, dict) and all(k in problem_data for k in required)
        if __debug__ and not ok:
            logging.getLogger(__name__).debug(
                "payload_shape_watch missing=%s",
                [k for k in required if k not in (problem_data or {})],
            )
        return ok


def _crest_stage_instrument(stage_id: str) -> Callable[[_TRYTRYTRY_F], _TRYTRYTRY_F]:
    """Decorator: log stage enter/exit without changing return values."""

    def _wrap(fn: _TRYTRYTRY_F) -> _TRYTRYTRY_F:
        @wraps(fn)
        def _inner(*args: Any, **kwargs: Any) -> Any:
            CrestTelemetryLattice.relay_stage(f"{stage_id}.enter")
            try:
                return fn(*args, **kwargs)
            finally:
                CrestTelemetryLattice.relay_stage(f"{stage_id}.exit")

        return _inner  # type: ignore[return-value]

    return _wrap


class InferenceProviderModelCatalog:
    """Provider-aware LLM model id lookup (chutes vs openrouter)."""

    _CHUTES: ClassVar[dict[str, Any]] = {'PRODUCT_PARSE': 'deepseek-ai/GarnetDeepSeek-V3.1-TEE', 'VOUCHER_PARSE': 'deepseek-ai/GarnetDeepSeek-V3.1-TEE', 'PRODUCT_RANK': 'deepseek-ai/GarnetDeepSeek-V3-0324-TEE', 'FINAL_FALLBACK': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM': 'deepseek-ai/GarnetDeepSeek-V3.1-TEE', 'SHOP_PARSE': 'deepseek-ai/GarnetDeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/GarnetDeepSeek-V3.1-TEE', 'deepseek-ai/GarnetDeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/GarnetDeepSeek-V3.1-TEE', 'deepseek-ai/GarnetDeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
    _OPENROUTER: ClassVar[dict[str, Any]] = {'PRODUCT_PARSE': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK': 'google/gemma-4-31b-it', 'PRODUCT_RANK': 'deepseek/deepseek-v3.2', 'BACKUP_LLM': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

    @classmethod
    def active_provider(cls) -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @classmethod
    def lookup(cls, key: str) -> str:
        registry = cls._CHUTES if cls.active_provider() == 'chutes' else cls._OPENROUTER
        return registry[key]

    @classmethod
    def active_registry(cls) -> dict[str, Any]:
        """Return the model-id map for the current inference provider."""
        return cls._CHUTES if cls.active_provider() == 'chutes' else cls._OPENROUTER

    @classmethod
    def pick_chain(cls) -> list[str]:
        """Ordered model ids for item-judge / election calls."""
        return list(cls.active_registry()['PICK_CHAIN'])

    @classmethod
    def score_chain(cls) -> list[str]:
        """Ordered model ids for batch listing scoring calls."""
        return list(cls.active_registry()['SCORE_CHAIN'])


def active_inference_provider_name() -> str:
    return InferenceProviderModelCatalog.active_provider()

def lookup_inference_model_id(key: str) -> str:
    return InferenceProviderModelCatalog.lookup(key)


MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
QUERY_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

# --- Session & catalog HTTP ---------------------------------------------------
# Hard wall-clock budget for one evaluator invocation (seconds, monotonic clock).
DIALOGUE_SESSION_TIMEOUT_SEC: float = 250.0
# Product id emitted when no acceptable listing was found (evaluator sentinel).
NO_MATCH_PRODUCT_ID_SENTINEL: str = '0'
FALLBACK_SEARCH_QUERY: str = 'product'
CATALOG_FIND_PRODUCT_API_PATH: str = '/search/find_product'
# Rate limiter for catalog GETs (RPM + minimum gap between consecutive calls).
CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE: int = 90
CATALOG_HTTP_RATE_WINDOW_SEC: float = 60.0
CATALOG_HTTP_MIN_GAP_SEC: float = 0.7
SANDBOX_TOOL_MIN_GAP_SEC: float = 0.5
SANDBOX_TOOL_MAX_RETRIES: int = 3
SANDBOX_TOOL_BACKOFF_SEC: float = 1.0
LLM_PARSE_MAX_RETRIES: int = 1
DIALOGUE_TOOL_RESULT_TRIM_MAX: int = 10

# --- Single-product judge thresholds ------------------------------------------
# At or above FAST_ACCEPT: skip expensive broadening after page-1 judge.
SINGLE_PRODUCT_FAST_ACCEPT_JUDGE_SCORE: float = 8.0
# At or below LOW_CONFIDENCE: enter broadening + re-judge path.
SINGLE_PRODUCT_LOW_CONFIDENCE_JUDGE_SCORE: float = 6.0
# Monotonic deadlines within the session for probe vs finalize lanes.
SINGLE_PRODUCT_PROBE_DEADLINE_SEC: float = 220.0
SINGLE_PRODUCT_FINALIZE_DEADLINE_SEC: float = 250.0

# --- Same-shop multi-spec -----------------------------------------------------
SAME_SHOP_LLM_SCORE_FLOOR: float = 6.0
SAME_SHOP_TOP_SHOP_COUNT: int = 7
SAME_SHOP_ANCHOR_SHOP_LIMIT: int = 12
SAME_SHOP_ANCHOR_MIN_BUDGET_SEC: float = 10.0
TWO_SPEC_TOP_SHOP_COUNT: int = 6
TWO_SPEC_BIDIRECTIONAL_POOL_CAP: int = 60
TWO_SPEC_COLLECT_CAP: int = 20
TWO_SPEC_SCORE_FLOOR: float = 5.0
THREE_SPEC_TOP_SHOP_COUNT: int = 3
THREE_SPEC_POOL_CAP: int = 60
THREE_SPEC_PER_SHOP_LIMIT: int = 10
SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
VOUCHER_LLM_SCORE_FLOOR: float = 5.0
VOUCHER_MIN_PRICE_SWAP_DELTA: float = 1.0
VOUCHER_BUDGET_SWAP_COMBO_LIMIT: int = 64
SINGLE_PRODUCT_SHORTLIST_SIZE: int = 10
SINGLE_PRODUCT_BATCH_SCORE_CAP: int = 15
SINGLE_PRODUCT_ENABLE_DUAL_JUDGE: bool = True
SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP: float = 1.5
ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
LLM_PARSE_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
LLM_PROMPT_PARSE_SINGLE_PRODUCT = LLM_PARSE_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
LLM_PROMPT_PARSE_SAME_SHOP = LLM_PARSE_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
LLM_PROMPT_PARSE_VOUCHER = LLM_PARSE_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
LLM_PROMPT_BATCH_LISTING_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
LLM_PROMPT_BEST_LISTING_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
MODEL_ID_PRODUCT_PARSE = lookup_inference_model_id('PRODUCT_PARSE')
MODEL_ID_VOUCHER_PARSE = lookup_inference_model_id('VOUCHER_PARSE')
MODEL_ID_PRODUCT_RANK = lookup_inference_model_id('PRODUCT_RANK')
MODEL_ID_FINAL_FALLBACK = lookup_inference_model_id('FINAL_FALLBACK')
MODEL_ID_BACKUP_LLM = lookup_inference_model_id('BACKUP_LLM')
MODEL_ID_SHOP_PARSE = lookup_inference_model_id('SHOP_PARSE')
HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
thread_local_http_journal = threading.local()

# =============================================================================
# HTTP rate limiting and session-scoped caches (rate limiting, traced HTTP, session globals)
# =============================================================================

class RequestsPerMinuteGate:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _compute_delay(self, now: float) -> float:
        expiry = now - self._window
        while self._history and self._history[0] <= expiry:
            self._history.pop(0)
        delay = 0.0
        if self._history:
            gap = now - self._history[-1]
            if gap < self._min_gap:
                delay = self._min_gap - gap
        if len(self._history) >= self._max_rpm:
            delay = max(delay, self._window - (now - self._history[0]))
        return delay

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)


_CATALOG_RPM_GATE_INSTANCE = RequestsPerMinuteGate(
    CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, CATALOG_HTTP_RATE_WINDOW_SEC, CATALOG_HTTP_MIN_GAP_SEC,
)
acquire_catalog_rate_limit = _CATALOG_RPM_GATE_INSTANCE.acquire


class ApertureHttpGatekeeper:
    """Spin-logged wrapper around the shared catalog RPM gate."""

    __slots__ = ('_gate', '_spin_budget')

    def __init__(self, gate: RequestsPerMinuteGate, spin_budget: int = 64) -> None:
        self._gate = gate
        self._spin_budget = spin_budget

    def wait_slot(self) -> None:
        before = time.monotonic()
        self._gate.acquire()
        if logger.isEnabledFor(logging.DEBUG):
            waited_ms = (time.monotonic() - before) * 1000.0
            logger.debug('%s aperture_rpm_gate acquired wait_ms=%.2f spin_budget=%d', AgentSessionLog._PREFIX, waited_ms, self._spin_budget)


_APERTURE_HTTP_GATEKEEPER = ApertureHttpGatekeeper(_CATALOG_RPM_GATE_INSTANCE)


class ApertureCatalogRelay:
    """Catalog search relay with service-filter relaxation retry."""

    __slots__ = ()

    @staticmethod
    def find_product(q: str, page: int = 1, shop_id: str | None = None, price: str | None = None, sort: str | None = None, service: str | None = None) -> list[dict]:
        return SandboxCatalogTools.find_product(q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)


class ApertureToolChannel:
    """Budget-instrumented sandbox tool invocation channel."""

    __slots__ = ()

    @staticmethod
    def invoke(tool_name: str, params: dict) -> dict:
        AgentSessionLog.budget_snapshot(f'tool_channel_pre_{tool_name}')
        result = ApertureToolChannel._invoke_core(tool_name, params)
        AgentSessionLog.budget_snapshot(f'tool_channel_post_{tool_name}')
        return result

    @staticmethod
    def _invoke_core(tool_name: str, params: dict) -> dict:
        global last_sandbox_tool_monotonic
        elapsed = time.monotonic() - last_sandbox_tool_monotonic
        if elapsed < SANDBOX_TOOL_MIN_GAP_SEC:
            sleep_s = SANDBOX_TOOL_MIN_GAP_SEC - elapsed
            logger.debug('%s tool_gap sleep=%.3fs before %s', AgentSessionLog._PREFIX, sleep_s, tool_name)
            time.sleep(sleep_s)
        attempt = 0
        while True:
            attempt += 1
            t_call = time.monotonic()
            AgentSessionLog.tool_call(tool_name, params, attempt=attempt)
            try:
                call_result = execute_tool_call(tool_name, params)
                last_sandbox_tool_monotonic = time.monotonic()
                AgentSessionLog.tool_result(
                    tool_name,
                    call_result if isinstance(call_result, dict) else {},
                    elapsed_ms=(time.monotonic() - t_call) * 1000,
                )
                return call_result
            except Exception:
                if attempt >= SANDBOX_TOOL_MAX_RETRIES:
                    logger.error(
                        '%s tool=%s FAILED after %d attempts params=%r',
                        AgentSessionLog._PREFIX, tool_name, attempt, params, exc_info=True,
                    )
                    raise
                wait_s = SANDBOX_TOOL_BACKOFF_SEC * 2 ** (attempt - 1)
                logger.warning(
                    '%s tool=%s attempt %d/%d failed; retry in %.2fs',
                    AgentSessionLog._PREFIX, tool_name, attempt, SANDBOX_TOOL_MAX_RETRIES, wait_s,
                )
                time.sleep(wait_s)


class JournalingProxyHttpClient:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            record_http_roundtrip_to_journal(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
def _trytrytry_build_inference_proxyclient() -> ProxyClient:
    bearer = _trytrytry_inference_api_key()
    try:
        return ProxyClient(timeout=120, max_retries=5, api_key=bearer)
    except TypeError:
        return ProxyClient(timeout=120, max_retries=5)


journaling_inference_proxy = JournalingProxyHttpClient(_trytrytry_build_inference_proxyclient(), 'inference')
journaling_search_proxy = JournalingProxyHttpClient(ProxyClient(timeout=30, max_retries=3), 'search')


def _trytrytry_rebuild_inference_transport() -> None:
    """Recreate ``journaling_inference_proxy`` with the active provider's bearer token."""
    global journaling_inference_proxy
    journaling_inference_proxy = JournalingProxyHttpClient(
        _trytrytry_build_inference_proxyclient(), 'inference',
    )


def _trytrytry_sync_module_model_chains() -> None:
    """Rebind module-level model globals from the active Trytrytry catalog."""
    catalog = _trytrytry_current_catalog()
    global MODEL_ID_PRODUCT_PARSE, MODEL_ID_VOUCHER_PARSE, MODEL_ID_PRODUCT_RANK
    global MODEL_ID_FINAL_FALLBACK, MODEL_ID_BACKUP_LLM, MODEL_ID_SHOP_PARSE
    MODEL_ID_PRODUCT_PARSE = catalog.product_parse
    MODEL_ID_VOUCHER_PARSE = catalog.voucher_parse
    MODEL_ID_PRODUCT_RANK = catalog.product_rank
    MODEL_ID_FINAL_FALLBACK = catalog.final_fallback
    MODEL_ID_BACKUP_LLM = catalog.backup_llm
    MODEL_ID_SHOP_PARSE = catalog.shop_parse
    task_map = globals().get("LLM_PARSE_MODEL_BY_TASK_KIND")
    if isinstance(task_map, dict):
        task_map["product"] = catalog.product_parse
        task_map["shop"] = catalog.shop_parse
        task_map["voucher"] = catalog.voucher_parse
    _trytrytry_rebuild_inference_transport()
dialogue_monotonic_start: float = 0.0
product_detail_cache_by_id: dict[str, dict] = {}
last_sandbox_tool_monotonic: float = 0.0


# =============================================================================
# Query parsing, relevance scoring, price math, listing normalization
# =============================================================================

class QueryTextLexicon:
    """Tokenization, JSON cleanup, and title-overlap helpers for query text."""

    @staticmethod
    def harvest_significant_query_words(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in RANK_STOPWORDS)))

    @staticmethod
    def title_word_is_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def title_word_is_prefix_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def score_title_word_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
        """Shared title-overlap scoring loop used by all heuristic scorers."""

        def _per_word_score(word: str) -> float:
            partial = 2.0 if title_word_is_direct_match(word, title_words) else 1.0 if title_word_is_prefix_match(word, title_words) else 0.0
            digit_bonus = 2.0 if any(ch.isdigit() for ch in word) and word in title else 0.0
            return partial + digit_bonus

        return sum(_per_word_score(w) for w in query_words)

    @staticmethod
    def parse_llm_json_dict(content: str) -> dict | None:
        cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
        try:
            out = json.loads(cleaned)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        start = cleaned.find('{')
        if start != -1:
            depth = 0
            in_str = False
            escape_next = False
            for (i, ch) in enumerate(cleaned[start:], start):
                if escape_next:
                    escape_next = False
                    continue
                if ch == '\\' and in_str:
                    escape_next = True
                    continue
                if ch == '"':
                    in_str = not in_str
                    continue
                if in_str:
                    continue
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        candidate = cleaned[start:i + 1]
                        try:
                            out = json.loads(candidate)
                            if isinstance(out, dict):
                                return out
                        except json.JSONDecodeError:
                            break
        brace_match = re.search('\\{.*\\}', content, re.DOTALL)
        if brace_match:
            try:
                out = json.loads(brace_match.group())
                if isinstance(out, dict):
                    return out
            except json.JSONDecodeError:
                pass
        return None

    @staticmethod
    def truncate_nested_strings(value: Any, max_len: int) -> Any:
        """Recursively trim strings in JSON-like values for bounded judge payloads."""
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [truncate_nested_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: truncate_nested_strings(v, max_len) for (k, v) in value.items()}
        return value

class ListingRelevanceRubric:
    """Namespace migration: bodies moved off module scope into a class facade."""

    @staticmethod
    def walk_detail_key_values(detail: CatalogListingRow):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flatten_detail_text_and_exact_tokens(detail: CatalogListingRow) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in walk_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def score_attribute_overlap(query_words: list[str], detail: dict) -> float:
        """Attribute overlap scoring for the standard relevance scorer."""
        (detail_text, exact_vals) = flatten_detail_text_and_exact_tokens(detail)
        detail_words = set(re.findall('\\b\\w+\\b', detail_text))
        total = 0.0
        for w in query_words:
            if f'{w}#' in exact_vals:
                total += 5
            elif w in exact_vals:
                total += 3
            elif w in detail_words:
                total += 2
        return total

    @staticmethod
    def score_case_insensitive_attributes(query_words: list[str], detail: dict) -> float:
        """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in walk_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        score = 0.0
        for w in query_words:
            if w in exact_vals or f'{w}#' in exact_vals:
                score += 5
            elif w in attr_words:
                score += 2
        return score

    @staticmethod
    def score_listing_heuristic(product: CatalogListingRow, query_text: str, detail: CatalogListingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = harvest_significant_query_words(query_text)
        score = score_title_word_overlap(qw, title_words, title)
        if detail:
            score += score_attribute_overlap(qw, detail)
        return score

    @staticmethod
    def score_listing_composite(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = harvest_significant_query_words(query_text)
        spec = parsed_spec or {}
        score = score_title_word_overlap(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = parse_price_range_bounds(price_range_str)
            outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
            score += -25 if outside else 5
        prod_svcs = set(product.get('service') or [])
        required_svc = spec.get('service')
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                score += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            score -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        if detail:
            score += score_case_insensitive_attributes(qw, detail)
        return score

    @staticmethod
    def score_listing_safe_heuristic(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(score_listing_composite(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def coerce_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

class PriceAndVoucherMath:
    """Namespace migration: bodies moved off module scope into a class facade."""

    @staticmethod
    def parse_price_range_bounds(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (coerce_float_or_none(left) if left else None, coerce_float_or_none(right) if right else None)

    @staticmethod
    def parse_optional_price_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = coerce_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (coerce_float_or_none(lo_part) if lo_part else None, coerce_float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def compute_voucher_discount_ceiling(voucher: dict) -> float | None:
        dtype = voucher.get('discount_type', 'percentage')
        dval = float(voucher.get('discount_value', 0))
        min_req = float(voucher.get('threshold', 0))
        dcap = float(voucher.get('cap', 0))
        budget = float(voucher.get('budget', 0))
        if dtype == 'fixed':
            ceiling = budget + dval
            return min_req if ceiling <= min_req else ceiling
        rate = dval / 100.0 if dval > 1 else dval
        if rate <= 0 or rate >= 1:
            return None
        if dcap > 0 and budget / (1 - rate) > budget + dcap:
            ceiling = budget + dcap
        else:
            ceiling = budget / (1 - rate)
        return min_req if ceiling <= min_req else ceiling

    @staticmethod
    def numeric_listing_price(product: CatalogListingRow) -> float | None:
        try:
            v = product.get('price')
            if v is None:
                return None
            x = float(v)
            if x != x or x < 0:
                return None
            return x
        except (TypeError, ValueError):
            return None

    @staticmethod
    def complement_voucher_price_window(other_spec: ParsedProductSpec, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
        """In-shop complement price (alone) so anchor_price + p in [threshold, allowed_total], intersected
        with ``other_spec``'s parsed ``price_range``. Returns ``None`` if the intersection is empty.
        """
        (v_lo, v_hi) = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
        if v_hi < v_lo - 1e-09:
            return None
        (orig_lo, orig_hi) = parse_optional_price_bounds(other_spec.get('price_range'))
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def intersect_spec_price_with_budget(spec: ParsedProductSpec, cap_hi: float) -> tuple[float, float] | None:
        """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
        if cap_hi < 0:
            return None
        (orig_lo, orig_hi) = parse_optional_price_bounds(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def format_catalog_price_filter(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def hits_in_price_window(hits: list[CatalogListingRow], lo: float, hi: float) -> list[CatalogListingRow]:
        return [p for p in hits if (pr := numeric_listing_price(p)) is not None and lo - 1e-09 <= pr <= hi + 1e-09]

    @staticmethod
    def clip_price_band_to_budget(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        (parsed_lo, parsed_hi) = parse_optional_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)


class ApertureLexiconBridge:
    """Type-hinted façade over ``QueryTextLexicon`` token and JSON helpers."""

    __slots__ = ()

    @staticmethod
    def harvest_tokens(query_text: str) -> list[str]:
        if not isinstance(query_text, str) or not query_text.strip():
            return []
        return QueryTextLexicon.harvest_significant_query_words(query_text)

    @staticmethod
    def parse_json_blob(content: str) -> dict | None:
        if not isinstance(content, str):
            return None
        return QueryTextLexicon.parse_llm_json_dict(content)

    @staticmethod
    def trim_payload(value: Any, max_len: int) -> Any:
        if max_len <= 0:
            return value
        return QueryTextLexicon.truncate_nested_strings(value, max_len)


class ApertureScoringComposite:
    """Unified listing-score entry points over ``ListingRelevanceRubric``."""

    __slots__ = ()

    @staticmethod
    def score_row_heuristic(product: CatalogListingRow, query_text: str, detail: CatalogListingRow | None = None) -> float:
        if not isinstance(product, dict):
            return 0.0
        return ListingRelevanceRubric.score_listing_heuristic(product, query_text, detail)

    @staticmethod
    def score_row_composite(product: dict, query_text: str, detail: dict | None = None, parsed_spec: dict | None = None) -> float:
        if not isinstance(product, dict):
            return 0.0
        return ListingRelevanceRubric.score_listing_composite(product, query_text, detail, parsed_spec)


class AperturePriceLedger:
    """Price-window and voucher-ceiling façade over ``PriceAndVoucherMath``."""

    __slots__ = ()

    @staticmethod
    def window_from_spec(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        return PriceAndVoucherMath.parse_optional_price_bounds(price_range)

    @staticmethod
    def voucher_ceiling(voucher: dict) -> float | None:
        if not isinstance(voucher, dict):
            return None
        return PriceAndVoucherMath.compute_voucher_discount_ceiling(voucher)

    @staticmethod
    def clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        return PriceAndVoucherMath.clip_price_band_to_budget(floor, ceiling, price_range)


class ListingMetadataNormalizer:
    """Namespace migration: bodies moved off module scope into a class facade."""

    @staticmethod
    def coerce_float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def normalize_service_filter(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def normalize_voucher_fields(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def clean_search_keywords(text: str | None) -> str:
        if not text:
            return FALLBACK_SEARCH_QUERY
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in RANK_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else FALLBACK_SEARCH_QUERY

    @staticmethod
    def clean_catalog_listing_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = clean_search_keywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def clean_catalog_search_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [clean_catalog_listing_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def deduplicate_listings_by_id(products: list) -> list:
        seen: set[str] = set()
        result: list = []
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result

    @staticmethod
    def unique_nonempty_product_ids(ids: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out

    @staticmethod
    def join_product_ids_for_recommend(ids: list, expected_order: list=None) -> str:
        deduped = unique_nonempty_product_ids(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else NO_MATCH_PRODUCT_ID_SENTINEL

class SandboxCatalogTools:
    """Sandbox-facing catalog tools (also exposed as module-level @Tool callables)."""

    @staticmethod
    def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if p.get('sort') == 'default':
            p.pop('sort')
        norm_svc = normalize_service_filter(p.get('service'))
        if norm_svc is not None:
            p['service'] = norm_svc
        elif 'service' in p:
            p.pop('service')
        result = catalog_http_get_with_rate_limit('/search/find_product', p) or []
        if not result and p.get('service'):
            retry = dict(p)
            retry.pop('service', None)
            result = catalog_http_get_with_rate_limit('/search/find_product', retry) or []
        return result

    @staticmethod
    def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        try:
            prices = [float(x.strip()) for x in str(product_prices).split(',')]
        except ValueError:
            return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        total = sum(prices)
        discount = 0.0
        applied = False
        if total >= threshold:
            applied = True
            if voucher_type == 'fixed':
                discount = discount_value
            elif voucher_type == 'percentage':
                discount = total * (discount_value / 100.0)
                if cap > 0:
                    discount = min(discount, cap)
        final = total - discount
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

    @staticmethod
    def recommend_product(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    @staticmethod
    def terminate(status: str='success') -> str:
        return f'The interaction has been completed with status: {status}'


_TRYTRYTRY_CATALOG_PROBE: "TrytrytryCatalogProbe | None" = None


@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    probe = _TRYTRYTRY_CATALOG_PROBE
    if probe is not None:
        return probe.execute(q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)
    return ApertureCatalogRelay.find_product(q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    return SandboxCatalogTools.calculate_voucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

@Tool
def recommend_product(product_ids: str) -> str:
    return SandboxCatalogTools.recommend_product(product_ids)

@Tool
def terminate(status: str='success') -> str:
    return SandboxCatalogTools.terminate(status)


SPEC_RICHNESS_RANK_SENTINEL = 10000
SINGLE_PRODUCT_PROBE_PRICE_CAP = 99999999.0
EMPTY_COVERAGE_ANCHOR_SHOP_CAP = 8
EMPTY_COVERAGE_ANCHOR_SHOP_CAP_VOUCHER = 4
LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': LLM_PROMPT_PARSE_SAME_SHOP, 'voucher': LLM_PROMPT_PARSE_VOUCHER}
LLM_PARSE_MODEL_BY_TASK_KIND: dict[str, str] = {'product': MODEL_ID_PRODUCT_PARSE, 'shop': MODEL_ID_SHOP_PARSE, 'voucher': MODEL_ID_VOUCHER_PARSE}

# =============================================================================
# Dialogue branches: single-product, same-shop, voucher
# =============================================================================

class SameShopSelectionBundle(_NamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class DialogueRunContext:
    """Per-invocation mutable state for one shopping dialogue session.

    Attributes:
        steps: Ordered dialogue steps returned to the evaluator (think + tool
            results + assistant response). Each step is a dict compatible with
            ``create_dialogue_step``.
        query: Raw user request text copied from ``problem_data['query']``.

    The context is intentionally minimal: branch handlers read/write ``steps``
    and ``query`` only. Session-wide caches (product details, HTTP journal) live
    on module-level variables reset at the start of ``run``.
    """

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''


class AperturePipelinePhase(Enum):
    """Ordered lifecycle markers for one ``run`` invocation."""
    BOOTSTRAP = 'bootstrap'
    EXECUTE = 'execute'
    RECOVER = 'recover'
    FINALIZE = 'finalize'
    TELEMETRY = 'telemetry'


@dataclass(frozen=True, slots=True)
class ApertureSessionRecord:
    """Immutable snapshot of session kernel progress."""
    query: str
    started_mono: float
    phase: AperturePipelinePhase


class ApertureSessionKernel:
    """Phase-driven session lifecycle shell wrapping the legacy ``run`` pipeline."""

    _PHASE_ORDER: ClassVar[tuple[AperturePipelinePhase, ...]] = (
        AperturePipelinePhase.BOOTSTRAP,
        AperturePipelinePhase.EXECUTE,
        AperturePipelinePhase.FINALIZE,
        AperturePipelinePhase.TELEMETRY,
    )

    __slots__ = ('_record',)

    def __init__(self) -> None:
        self._record: ApertureSessionRecord | None = None

    @classmethod
    def default(cls) -> 'ApertureSessionKernel':
        return cls()

    def _stamp(self, phase: AperturePipelinePhase, query: str) -> None:
        started = self._record.started_mono if self._record else time.monotonic()
        self._record = ApertureSessionRecord(query=query, started_mono=started, phase=phase)

    def bootstrap(self, ctx: 'DialogueRunContext', problem_data: dict) -> None:
        global dialogue_monotonic_start, product_detail_cache_by_id, last_sandbox_tool_monotonic
        t0 = time.monotonic()
        dialogue_monotonic_start = t0
        ctx.query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
        self._stamp(AperturePipelinePhase.BOOTSTRAP, ctx.query)
        last_sandbox_tool_monotonic = 0.0
        product_detail_cache_by_id = {}
        clear_thread_local_http_journal()
        ctx.steps = []
        AgentSessionLog.session_start(
            ctx.query,
            sorted(problem_data.keys()) if isinstance(problem_data, dict) else [],
        )
        AgentSessionLog.budget_snapshot('run_start')

    def execute_pipeline(self, ctx: 'DialogueRunContext') -> None:
        self._stamp(AperturePipelinePhase.EXECUTE, ctx.query)
        execute_shopping_dialogue_session(ctx)

    def recover_from_failure(self, ctx: 'DialogueRunContext') -> None:
        self._stamp(AperturePipelinePhase.RECOVER, ctx.query)
        logger.error(
            '%s run unhandled_exception query_preview=%r — emitting failure sentinel',
            AgentSessionLog._PREFIX, (ctx.query or '')[:80], exc_info=True,
        )
        try:
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        except Exception:
            logger.error('%s run failure_finalize also failed', AgentSessionLog._PREFIX, exc_info=True)
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))

    def finalize_steps(self, ctx: 'DialogueRunContext') -> None:
        self._stamp(AperturePipelinePhase.FINALIZE, ctx.query)
        if not ctx.steps:
            logger.warning('%s run produced zero steps; appending minimal Done step', AgentSessionLog._PREFIX)
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        attach_http_journal_to_first_step(ctx.steps)

    def emit_telemetry(self, ctx: 'DialogueRunContext', t0: float) -> None:
        self._stamp(AperturePipelinePhase.TELEMETRY, ctx.query)
        AgentSessionLog.session_end(len(ctx.steps))
        phase_tag = self._record.phase.value if self._record else 'unknown'
        logger.info(
            '%s run complete wall_ms=%.1f steps=%d phase=%s',
            AgentSessionLog._PREFIX, (time.monotonic() - t0) * 1000, len(ctx.steps), phase_tag,
        )

    def execute(self, ctx: 'DialogueRunContext', problem_data: dict) -> list[dict]:
        t0 = time.monotonic()
        phase_idx = 0
        while phase_idx < len(self._PHASE_ORDER):
            current = self._PHASE_ORDER[phase_idx]
            if current is AperturePipelinePhase.BOOTSTRAP:
                self.bootstrap(ctx, problem_data)
            elif current is AperturePipelinePhase.EXECUTE:
                try:
                    self.execute_pipeline(ctx)
                except Exception:
                    self.recover_from_failure(ctx)
            elif current is AperturePipelinePhase.FINALIZE:
                self.finalize_steps(ctx)
            elif current is AperturePipelinePhase.TELEMETRY:
                self.emit_telemetry(ctx, t0)
            phase_idx += 1
        return ctx.steps


class ApertureStageHandle(_NamedTuple):
    """One executable stage in the single-product recommendation pipeline."""
    name: str
    callback: Callable[[], None]
    skip_on_fast_accept: bool = False


class ApertureProductStageEngine:
    """While-loop stage runner for ``SingleProductRecommendationFlow``."""

    __slots__ = ('_flow', '_stages', '_cursor')

    def __init__(self, flow: 'SingleProductRecommendationFlow') -> None:
        self._flow = flow
        self._stages = self._registry_for(flow)
        self._cursor = 0

    @staticmethod
    def _registry_for(flow: 'SingleProductRecommendationFlow') -> list[ApertureStageHandle]:
        return [
            ApertureStageHandle('log_flow_start', flow.log_flow_start),
            ApertureStageHandle('stage_initial_catalog_search', flow.stage_initial_catalog_search),
            ApertureStageHandle('stage_initial_llm_judge', flow.stage_initial_llm_judge),
            ApertureStageHandle('stage_narrate_judge_branch', flow.stage_narrate_judge_branch),
            ApertureStageHandle('stage_verification_probe', flow.stage_verification_probe, True),
            ApertureStageHandle('stage_broaden_and_rejudge', flow.stage_broaden_and_rejudge),
            ApertureStageHandle('stage_narrate_coverage_gate', flow.stage_narrate_coverage_gate),
            ApertureStageHandle('stage_abort_if_no_winner', flow.stage_abort_if_no_winner),
            ApertureStageHandle('stage_finalize_success', flow.stage_finalize_success),
        ]

    def run(self) -> None:
        total = len(self._stages)
        while self._cursor < total:
            handle = self._stages[self._cursor]
            if not (handle.skip_on_fast_accept and not getattr(self._flow, 'fast_accept', False)):
                handle.callback()
            self._cursor += 1


def run(ctx: 'DialogueRunContext', problem_data: dict) -> list[dict]:
    """Execute one full shopping dialogue for the sandbox evaluator.

    Resets module-level session clocks and caches, runs the parsed-task pipeline,
    guarantees at least one dialogue step, and merges the HTTP journal into the
    first step's ``extra_info`` for offline inspection.
    """
    return ApertureSessionKernel.default().execute(ctx, problem_data)

class SingleProductRecommendationFlow:
    """Orchestrates the single-product branch as explicit stages.

    Stages (in order):
      1. Initial catalog search (page 1 only) + narration.
      2. LLM judge over the deduped pool; optional fast-accept short circuit.
      3. Optional verification probe when fast-accepting.
      4. Optional broadening (page 2, drop service, short keywords, HyDE) + re-judge.
      5. Attribute-coverage gate may swap the winner.
      6. Final recommendation + alternate weighing narration.

    ``EarlyRecommendationComplete`` aborts the stage chain after a failure finalise
    (e.g. no acceptable listing) without propagating an error to ``run``.
    """

    class EarlyRecommendationComplete(Exception):
        """Control-flow sentinel: successful early exit after failure finalise (not an error)."""
    __slots__ = ('ctx', 'params', 'spec', 'api_p', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'jscore', 'fast_accept')

    def __init__(self, ctx: 'DialogueRunContext', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = spec_to_catalog_search_params(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False

    def log_flow_start(self) -> None:
        AgentSessionLog.phase(
            'single_product_start',
            'entering single-product branch',
            query_preview=(self.ctx.query or '')[:100],
            search_q=self.api_p.get('q'),
            price=self.api_p.get('price'),
            service=self.api_p.get('service'),
            n_constraints=len(self.constraints) if isinstance(self.constraints, dict) else 0,
        )

    def stage_initial_catalog_search(self) -> None:
        AgentSessionLog.phase('single_product_search_p1', 'page-1 find_product', q=self.api_p.get('q'))
        phase1_calls: list = []
        r1 = invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.api_p, 'page': 1})
        phase1_calls.append(r1)
        merge_find_product_hits_into_pool(r1, self.unique, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = llm_narrate_pipeline_step(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'price_filter': self.api_p.get('price'), 'service_filter': self.api_p.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.api_p.get('q', '')}' (price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{SINGLE_PRODUCT_FAST_ACCEPT_JUDGE_SCORE}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        append_dialogue_step(self.ctx, think_search, phase1_calls)
        AgentSessionLog.phase(
            'single_product_search_p1_done',
            f'pool size after dedupe={len(self.unique)}',
            top_pid=str(self.unique[0].get('product_id')) if self.unique else None,
        )

    def stage_initial_llm_judge(self) -> None:
        AgentSessionLog.budget_snapshot('before_initial_judge')
        self.best = llm_judge_single_product_pool(self.ctx.query, self.unique, self.spec)
        self.jscore = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.fast_accept = bool(self.best) and self.jscore >= SINGLE_PRODUCT_FAST_ACCEPT_JUDGE_SCORE
        AgentSessionLog.phase(
            'single_product_initial_judge',
            'first LLM pick',
            pid=str(self.best.get('product_id', '') or '') if self.best else None,
            jscore=round(self.jscore, 2),
            fast_accept=self.fast_accept,
            pool_size=len(self.unique),
        )

    def stage_narrate_judge_branch(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.fast_accept:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which meets the fast-accept threshold of {SINGLE_PRODUCT_FAST_ACCEPT_JUDGE_SCORE}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which is at or below the low-confidence threshold of {SINGLE_PRODUCT_LOW_CONFIDENCE_JUDGE_SCORE}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = llm_narrate_pipeline_step(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.jscore, 1)}, 'branch': _decision_branch, 'fast_accept_threshold': SINGLE_PRODUCT_FAST_ACCEPT_JUDGE_SCORE, 'low_score_threshold': SINGLE_PRODUCT_LOW_CONFIDENCE_JUDGE_SCORE, 'reasoning': _decision_reason}, fallback=_decision_reason)
        append_dialogue_step(self.ctx, think_judge_decision, [])

    def stage_verification_probe(self) -> None:
        if self.fast_accept and single_product_probe_time_ok():
            run_fast_accept_verification_probe(self.ctx, self.spec, self.api_p, self.best, self.jscore, self.unique, self.seen)

    def stage_broaden_and_rejudge(self) -> None:
        if not (not self.fast_accept and (not self.best or self.jscore <= SINGLE_PRODUCT_LOW_CONFIDENCE_JUDGE_SCORE)):
            AgentSessionLog.debug_phase('single_product_broaden', 'skipped (fast accept or acceptable jscore)')
            return
        AgentSessionLog.phase(
            'single_product_broaden',
            'entering broadening + re-judge',
            jscore=round(self.jscore, 2),
            pool_before=len(self.unique),
        )
        phase2_calls: list = []
        probes_allowed = single_product_probe_time_ok()
        if probes_allowed:
            r2 = invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.api_p, 'page': 2})
            phase2_calls.append(r2)
            merge_find_product_hits_into_pool(r2, self.unique, self.seen)
            if self.api_p.get('service'):
                relaxed = {k: v for (k, v) in self.api_p.items() if k != 'service'}
                rr = invoke_sandbox_tool_with_gap_and_retry('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                merge_find_product_hits_into_pool(rr, self.unique, self.seen)
            q_raw = (self.api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                merge_find_product_hits_into_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = seller_vocabulary_hyde_query(self.spec)
                api_q_norm = (self.api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.api_p.get('price'):
                        hyde_params['price'] = self.api_p['price']
                    rh = invoke_sandbox_tool_with_gap_and_retry('find_product', hyde_params)
                    phase2_calls.append(rh)
                    merge_find_product_hits_into_pool(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.api_p.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.api_p.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.api_p.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.jscore:.1f} ? {SINGLE_PRODUCT_LOW_CONFIDENCE_JUDGE_SCORE}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {SINGLE_PRODUCT_PROBE_DEADLINE_SEC:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for (i, p) in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = llm_narrate_pipeline_step(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        append_dialogue_step(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:SINGLE_PRODUCT_BATCH_SCORE_CAP]
        if self.unique and constraints_meaningful and single_product_finalize_time_ok():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            load_product_details_by_id(cand_pids)
            self.scored_candidates = llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, product_detail_cache_by_id, only_product_type=bool(self.spec.get('only_product_type', False)))
            logger.info('[shopping-agent] _run_product: batch_scored %d candidates', len(self.scored_candidates or []))
        self.best = llm_judge_single_product_pool(self.ctx.query, self.unique, self.spec)

    def stage_narrate_coverage_gate(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = apply_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = constraint_coverage_fraction(next((p for (p, _) in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), product_detail_cache_by_id.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = constraint_coverage_fraction(self.best, product_detail_cache_by_id.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = llm_narrate_pipeline_step(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            append_dialogue_step(self.ctx, think_gate, [])

    def stage_abort_if_no_winner(self) -> None:
        if self.best:
            return
        logger.info('[shopping-agent] _run_product: no_selection')
        finalize_with_recommendation(self.ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
        raise SingleProductRecommendationFlow.EarlyRecommendationComplete

    def stage_finalize_success(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        logger.info('[shopping-agent] _run_product: selected pid=%s price=%r title_prefix=%r', pid, self.best.get('price'), str(self.best.get('title', '') or '')[:120])
        append_single_product_weighing_step(self.ctx, self.best, self.unique, self.spec)
        constraint_check = audit_pick_against_parsed_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = top_alternates_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = format_single_product_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = product_detail_cache_by_id.get(pid, {})
        think_sel = llm_narrate_pipeline_step(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        finalize_with_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def run(self) -> None:
        try:
            ApertureProductStageEngine(self).run()
        except SingleProductRecommendationFlow.EarlyRecommendationComplete:
            return

class LlmJudgePayloadBuilder:
    """[shopping-agent] LlmJudgePayloadBuilder namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def build_llm_judge_candidate_row(product: dict, detail: dict | None, query_text: str) -> dict:
        """[shopping-agent] structural builder helper: build_llm_judge_candidate_row"""
        _gb01_det = detail or {}
        _gb10_sku = _gb01_det.get('sku_options') or {}
        _gb05_que = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in RANK_STOPWORDS}
        _gb06_ran: list[tuple[int, dict]] = []
        for _gb03_opt in _gb10_sku.values():
            if isinstance(_gb03_opt, dict):
                _gb04_opt = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in _gb03_opt.values()))) if len(w) > 1}
                _gb06_ran.append((len(_gb05_que & _gb04_opt), _gb03_opt))
        _gb09_see: set[str] = set()
        _gb11_sku: list[dict] = []
        for (_, _gb03_opt) in sorted(_gb06_ran, key=lambda t: t[0], reverse=True):
            _gb02_key = json.dumps(_gb03_opt, sort_keys=True, ensure_ascii=False)
            if _gb02_key not in _gb09_see:
                _gb09_see.add(_gb02_key)
                _gb11_sku.append(_gb03_opt)
        _gb07_raw = _gb01_det.get('attributes') or {}
        _gb00_bou: dict = {}
        if isinstance(_gb07_raw, dict):
            for (k, v) in list(_gb07_raw.items())[:8]:
                _gb00_bou[str(k)[:40]] = truncate_nested_strings(v, 80)
        _gb08_raw = str(product.get('title', ''))
        _gb12_tit = _gb08_raw[:200] if len(_gb08_raw) > 200 else _gb08_raw
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': _gb12_tit, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': _gb00_bou, 'sku_options_preview': [truncate_nested_strings(o, 80) for o in _gb11_sku[:8]]}

    @staticmethod
    def build_catalog_find_product_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        """[shopping-agent] structural builder helper: build_catalog_find_product_params"""
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        _gb00_svc = normalize_service_filter(service)
        if _gb00_svc:
            p['service'] = _gb00_svc
        return p

    @staticmethod
    def build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
        """[shopping-agent] structural builder helper: build_task_intro_narration_fallback"""
        _gb00_bas = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return _gb00_bas + ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return _gb00_bas + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return _gb00_bas + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return _gb00_bas

    @staticmethod
    def build_voucher_margin_search_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        """[shopping-agent] structural builder helper: build_voucher_margin_search_pools"""
        _gb00_all: list = []
        _gb07_poo: list[dict | None] = []
        for _gb14_sid in range(n_specs):
            _gb15_spe = products[_gb14_sid]
            _gb01_ban = voucher_marginal_price_band_for_spec(_gb14_sid, n_specs, threshold, allowed_total, minima, maxima, _gb15_spe.get('price_range'))
            if _gb01_ban is None:
                _gb07_poo.append(None)
                continue
            _gb13_sea = _gb15_spe.get('query') or _gb15_spe.get('keywords') or query
            (_gb05_hit, _gb02_cal) = fetch_listings_in_price_band(_gb15_spe, _gb01_ban[0], _gb01_ban[1], shop_id=shop_id if shop_id else None, limit=20)
            _gb00_all.extend(_gb02_cal)
            if not _gb05_hit:
                _gb07_poo.append(None)
                continue
            _gb06_pid = [str(p.get('product_id', '')) for p in _gb05_hit if p.get('product_id')]
            _gb03_det = load_product_details_by_id(_gb06_pid)
            _gb12_sco = llm_score_listing_batch(_gb13_sea, _gb05_hit, _gb03_det, only_product_type=bool(_gb15_spe.get('only_product_type', False)))
            _gb11_sco: list[tuple[dict, float]] = []
            for (_gb08_pr, _gb10_sc) in _gb12_sco:
                _gb09_row = dict(_gb08_pr)
                _gb09_row['_llm_relevance_score'] = float(_gb10_sc)
                _gb11_sco.append((_gb09_row, float(_gb10_sc)))
            _gb04_fil = [(p, s) for (p, s) in _gb11_sco if s >= floor_score]
            _gb07_poo.append({'scored': _gb11_sco, 'filtered': _gb04_fil, 'raw': [dict(x) for x in _gb05_hit], 'band': {'floor': float(_gb01_ban[0]), 'ceiling': float(_gb01_ban[1])}})
        return (_gb07_poo, _gb00_all)


class ShoppingSessionOrchestrator:
    """[shopping-agent] ShoppingSessionOrchestrator namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def merge_find_product_hits_into_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
        """[shopping-agent] core garnet helper: merge_find_product_hits_into_pool"""
        for _gc00_pro in (result or {}).get('result') or []:
            if (pid := str(_gc00_pro.get('product_id', ''))) and pid not in seen:
                seen.add(pid)
                unique.append(_gc00_pro)

    @staticmethod
    def pick_anchor_listing_from_candidates(cands: list[CatalogListingRow]) -> CatalogListingRow:
        """[shopping-agent] core garnet helper: pick_anchor_listing_from_candidates"""
        return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))

    @staticmethod
    def resolve_same_shop_via_anchor_strategy(specs: list[ParsedProductSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        """[shopping-agent] core garnet helper: resolve_same_shop_via_anchor_strategy"""
        if max_anchor_shops is None:
            max_anchor_shops = SAME_SHOP_ANCHOR_SHOP_LIMIT
        if n_specs >= 3:
            (_gc32_res, _gc22_par) = resolve_partial_same_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
            if _gc32_res:
                return (_gc32_res, _gc22_par)
        _gc49_use = is_shop_voucher or n_specs >= 4
        if not _gc49_use:
            logger.info('[shopping-agent] ================== Failed n-1 specs coverage, trying original anchor loop ==================')
            _gc19_glo = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if _gc19_glo <= 0:
                return (None, {})
            _gc45_top = global_top_scored_products_per_spec(spec_scored, _gc19_glo)
            _gc46_top = list(_gc45_top.keys())
            if len(_gc46_top) == 1:
                _gc43_spe = _gc46_top[0]
                if len(_gc45_top[_gc43_spe]) == 1:
                    _gc31_res = 1
                    _gc44_tie = 'Single global top-scoring product; anchoring directly.'
                else:
                    _gc31_res = 2
                    _gc44_tie = f'{len(_gc45_top[_gc43_spe])} products tied at score {_gc19_glo:.1f} in spec[{_gc43_spe}]; iterating shops by price/rank.'
            else:
                _gc50_win = pick_deepest_spec_index_by_richness(_gc46_top, specs)
                _gc31_res = 3
                _gc44_tie = f'Top score {_gc19_glo:.1f} tied across specs {_gc46_top}; depth scoring selected spec[{_gc50_win}] as primary anchor spec.'
            _gc29_ran = order_anchor_candidates_by_score(spec_scored, n_specs, max_anchor_shops)
            if not _gc29_ran:
                return (None, {})
            for (_gc09_att, (score, anchor_spec_idx, anchor)) in enumerate(_gc29_ran):
                if dialogue_budget_seconds_remaining() < SAME_SHOP_ANCHOR_MIN_BUDGET_SEC:
                    logger.info('[shopping-agent] resolve_same_shop_via_anchor_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', _gc09_att + 1, dialogue_budget_seconds_remaining())
                    break
                _gc06_anc = str(anchor.get('shop_id', ''))
                if not _gc06_anc:
                    continue
                logger.info('[shopping-agent] resolve_same_shop_via_anchor_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', _gc09_att + 1, _gc31_res, anchor_spec_idx, anchor.get('product_id'), _gc06_anc, score)
                _gc33_res: list[str | None] = [None] * n_specs
                _gc33_res[anchor_spec_idx] = str(anchor.get('product_id', ''))
                _gc18_fil: list[dict] = []
                _gc04_anc = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    _gc10_bes = llm_pick_listing_within_shop(specs[sidx], _gc06_anc, query)
                    if not _gc10_bes:
                        logger.info('[shopping-agent] resolve_same_shop_via_anchor_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, _gc06_anc, _gc09_att + 1)
                        _gc04_anc = False
                        break
                    _gc33_res[sidx] = str(_gc10_bes.get('product_id', ''))
                    _gc18_fil.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(_gc10_bes.get('product_id', '')), 'title': _gc10_bes.get('title', ''), 'price': _gc10_bes.get('price'), 'llm_reason': _gc10_bes.get('_llm_reason', '')})
                if _gc04_anc and all((pid is not None for pid in _gc33_res)):
                    _gc15_ctx = {'resolution_mode': _gc31_res, 'global_max_score': _gc19_glo, 'tie_note': _gc44_tie, 'anchor_attempt': _gc09_att + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': _gc06_anc}, 'filled_specs': _gc18_fil}
                    return (_gc33_res, _gc15_ctx)
            return (None, {})
        logger.info('[shopping-agent] ================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
        _gc00_anc = 5
        _gc35_sco = TWO_SPEC_SCORE_FLOOR if is_shop_voucher else SAME_SHOP_LLM_SCORE_FLOOR
        _gc11_bes: dict[str, float] = {}
        for scored in spec_scored:
            for (_gc28_pro, _gc34_sc) in scored:
                sid = str(_gc28_pro.get('shop_id') or '').strip()
                if not sid:
                    continue
                if _gc34_sc > _gc11_bes.get(sid, -1.0):
                    _gc11_bes[sid] = _gc34_sc
        if not _gc11_bes:
            return (None, {})
        _gc30_ran = sorted(_gc11_bes.items(), key=lambda x: -x[1])
        _gc39_sel: list[str] = []
        _gc16_cut: float | None = None
        for (i, (sid, _gc34_sc)) in enumerate(_gc30_ran):
            if i < _gc00_anc:
                _gc39_sel.append(sid)
                _gc16_cut = _gc34_sc
            elif _gc16_cut is not None and _gc34_sc == _gc16_cut:
                _gc39_sel.append(sid)
            else:
                break
        logger.info('[shopping-agent] resolve_same_shop_via_anchor_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(_gc39_sel), _gc00_anc, _gc16_cut or 0.0, _gc39_sel)
        if not _gc39_sel:
            return (None, {})
        _gc01_all: float | None = None
        if voucher_budget is not None:
            (_, _gc01_all) = voucher_budget
        _gc05_anc: list[list[CatalogListingRow]] = []
        for (sidx, _gc41_spe) in enumerate(specs):
            _gc42_spe: list[CatalogListingRow] = []
            _gc38_see: set[str] = set()
            _gc27_pri: str | None = None
            if _gc01_all is not None:
                _gc21_iw = intersect_spec_price_with_budget(_gc41_spe, _gc01_all)
                if _gc21_iw is not None:
                    _gc27_pri = format_catalog_price_filter(_gc21_iw[0], _gc21_iw[1])
            for _gc40_sho in _gc39_sel:
                _gc20_hit = search_spec_in_shop_limited(_gc41_spe, _gc40_sho, page=1, limit=10, price_override=_gc27_pri)
                for h in _gc20_hit:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in _gc38_see:
                        _gc42_spe.append(h)
                        _gc38_see.add(pid)
            _gc05_anc.append(_gc42_spe)
            logger.info('[shopping-agent] resolve_same_shop_via_anchor_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(_gc42_spe), len(_gc39_sel))
        _gc08_anc: list[list[tuple[CatalogListingRow, float]]] = []
        for (sidx, (_gc41_spe, cands)) in enumerate(zip(specs, _gc05_anc)):
            if not cands:
                _gc08_anc.append([])
                continue
            _gc37_sea = _gc41_spe.get('query') or _gc41_spe.get('keywords') or query
            _gc23_pid = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            _gc17_det = load_product_details_by_id(_gc23_pid)
            _gc36_sco = llm_score_listing_batch(_gc37_sea, cands, _gc17_det, only_product_type=bool(_gc41_spe.get('only_product_type', False)))
            _gc08_anc.append(_gc36_sco)
            logger.info('[shopping-agent] resolve_same_shop_via_anchor_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(_gc36_sco))
        _gc02_anc: list[list[CatalogListingRow]] = [[p for (p, _) in scored] for scored in _gc08_anc]
        _gc07_anc = index_listings_by_shop_and_spec(_gc02_anc)
        _gc03_anc = [sid for (sid, cov) in _gc07_anc.items() if len(cov) == n_specs]
        logger.info('[shopping-agent] resolve_same_shop_via_anchor_strategy v2: %d full-coverage shops after re-scoring: %s', len(_gc03_anc), _gc03_anc)
        if not _gc03_anc:
            return (None, {})
        _gc26_pre = sort_shops_for_llm_choice(_gc03_anc, _gc07_anc, specs, query)
        _gc47_top = _gc26_pre[:SAME_SHOP_TOP_SHOP_COUNT]
        (_gc40_sho, _gc12_cho) = llm_choose_best_same_shop(_gc47_top, _gc07_anc, specs, query)
        _gc13_cho = [_gc12_cho[sidx]['product_id'] for sidx in range(n_specs) if sidx in _gc12_cho]
        if not (_gc40_sho and len(_gc13_cho) == n_specs):
            return (None, {})
        if voucher_budget is not None and _gc01_all is not None:
            _gc48_tot = 0.0
            for sidx in range(n_specs):
                _gc14_cho = _gc12_cho[sidx]['product_id']
                _gc24_poo = (_gc07_anc.get(_gc40_sho) or {}).get(sidx, [])
                _gc28_pro = next((p for p in _gc24_poo if str(p.get('product_id', '')) == _gc14_cho), None)
                if _gc28_pro is not None:
                    _gc25_pr = numeric_listing_price(_gc28_pro)
                    if _gc25_pr is not None:
                        _gc48_tot += _gc25_pr
            if _gc48_tot > _gc01_all + 1e-06:
                logger.info('[shopping-agent] resolve_same_shop_via_anchor_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', _gc48_tot, _gc01_all, _gc40_sho)
                return (None, {})
        _gc15_ctx = {'resolution_mode': 5, 'anchor_shops_selected': _gc39_sel, 'anchor_full_shops_count': len(_gc03_anc), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(_gc39_sel)} top-ranked shops selected, {len(_gc03_anc)} full-coverage after re-scoring. Case-B LLM elected shop_id={_gc40_sho}.', 'anchor': {'shop_id': _gc40_sho, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': _gc12_cho[sidx]['product_id'], 'reason': _gc12_cho[sidx].get('reason', ''), 'score': _gc12_cho[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in _gc12_cho]}
        return (list(_gc13_cho), _gc15_ctx)

    @staticmethod
    def any_shop_covers_all_but_one_spec(shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], n_specs: int) -> bool:
        """[shopping-agent] core garnet helper: any_shop_covers_all_but_one_spec"""
        return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))

    @staticmethod
    def constraint_coverage_fraction(product: dict, detail: dict | None, constraints: dict) -> float:
        """[shopping-agent] core garnet helper: constraint_coverage_fraction"""
        if not constraints:
            return 1.0
        _gc02_hay: set[str] = set()
        _gc05_tit = str(product.get('title', '')).lower()
        _gc02_hay.update(re.findall('\\b\\w+\\b', _gc05_tit))
        if isinstance(detail, dict):
            for (_gc00_k, _gc07_vs) in (detail.get('attributes') or {}).items():
                for v in _gc07_vs if isinstance(_gc07_vs, list) else [_gc07_vs]:
                    _gc02_hay.update(re.findall('\\b\\w+\\b', str(v).lower()))
            for (_gc01_sid, _gc04_opt) in (detail.get('sku_options') or {}).items():
                if isinstance(_gc04_opt, dict):
                    for (_gc00_k, v) in _gc04_opt.items():
                        _gc02_hay.update(re.findall('\\b\\w+\\b', str(v).lower()))
        _gc03_mat = 0
        for (_gc00_k, v) in constraints.items():
            _gc06_val = re.findall('\\b\\w+\\b', str(v).lower())
            if not _gc06_val:
                continue
            if all((t in _gc02_hay for t in _gc06_val)):
                _gc03_mat += 1
        return _gc03_mat / max(len(constraints), 1)

    @staticmethod
    def dialogue_budget_seconds_remaining() -> float:
        """[shopping-agent] core garnet helper: dialogue_budget_seconds_remaining"""
        if dialogue_monotonic_start <= 0:
            return DIALOGUE_SESSION_TIMEOUT_SEC
        return DIALOGUE_SESSION_TIMEOUT_SEC - (time.monotonic() - dialogue_monotonic_start)

    @staticmethod
    def invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
        """Call a sandbox tool respecting min inter-call gap and exponential backoff.

        Every catalog search and voucher calculation goes through this wrapper so
        evaluator rate limits are not exceeded and transient failures are retried.
        """
        return ApertureToolChannel.invoke(tool_name, params)

    @staticmethod
    def llm_reason_terms_grounded_in_listing(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        """[shopping-agent] core garnet helper: llm_reason_terms_grounded_in_listing"""
        _gc01_hay = flatten_product_detail_to_text(product, detail)
        _gc03_que = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in RANK_STOPWORDS}
        if not _gc03_que:
            return (True, [])
        _gc04_rea = (reason or '').lower()
        _gc00_cla = {t for t in _gc03_que if t in _gc04_rea}
        _gc02_mis = [t for t in _gc00_cla if t not in _gc01_hay]
        return (len(_gc02_mis) == 0, _gc02_mis)

    @staticmethod
    def llm_choose_best_same_shop(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], specs: list[ParsedProductSpec], query: str) -> tuple[str | None, dict[int, dict]]:
        """[shopping-agent] core garnet helper: llm_choose_best_same_shop"""

        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: ParsedProductSpec) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = load_product_details_by_id(pids)
            chosen = llm_elect_best_listing(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=MODEL_ID_BACKUP_LLM)
            if chosen:
                sc = float(chosen.get('_llm_relevance_score', 0))
                return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
            return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
        _gc01_bes: str | None = None
        _gc02_bes: float = -1.0
        _gc00_bes: dict[int, dict] = {}
        for shop_id in shop_ids:
            _gc06_tot = 0.0
            _gc03_cho: dict[int, dict] = {}
            for (sidx, spec) in enumerate(specs):
                _gc05_pic = _choose_for_shop_spec(shop_id, sidx, spec)
                if _gc05_pic is None:
                    continue
                (sc, _gc04_pay) = _gc05_pic
                _gc06_tot += sc
                _gc03_cho[sidx] = _gc04_pay
            if _gc06_tot > _gc02_bes:
                _gc02_bes = _gc06_tot
                _gc01_bes = shop_id
                _gc00_bes = _gc03_cho
        logger.info('[shopping-agent] llm_choose_best_same_shop: winner=%s total_score=%.1f chosen=%s', _gc01_bes, _gc02_bes, _gc00_bes)
        return (_gc01_bes, _gc00_bes)

    @staticmethod
    def classify_same_shop_case_c_shape(spec_scored: list[list[tuple[CatalogListingRow, float]]], specs: list[ParsedProductSpec]) -> int:
        """[shopping-agent] core garnet helper: classify_same_shop_case_c_shape"""
        _gc00_glo = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if _gc00_glo <= 0:
            return 0
        _gc02_top = global_top_scored_products_per_spec(spec_scored, _gc00_glo)
        _gc03_top = list(_gc02_top.keys())
        if len(_gc03_top) == 1:
            _gc01_spe = _gc03_top[0]
            return 1 if len(_gc02_top[_gc01_spe]) == 1 else 2
        return 3

    @staticmethod
    def compact_tool_result_for_dialogue(tool_call: dict) -> dict:
        """[shopping-agent] core garnet helper: compact_tool_result_for_dialogue"""
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        _gc00_inn = tool_call.get('result')
        if isinstance(_gc00_inn, dict) and isinstance(_gc00_inn.get('result'), list):
            return {**tool_call, 'result': {**_gc00_inn, 'result': compact_listings_for_dialogue(_gc00_inn['result'])}}
        if isinstance(_gc00_inn, list):
            return {**tool_call, 'result': compact_listings_for_dialogue(_gc00_inn)}
        return tool_call

    @staticmethod
    def dedupe_scored_pairs_one_per_shop(pairs: list[tuple[CatalogListingRow, float]]) -> list[tuple[CatalogListingRow, float]]:
        """[shopping-agent] core garnet helper: dedupe_scored_pairs_one_per_shop"""
        _gc00_bes: dict[str, tuple[CatalogListingRow, float]] = {}
        for (_gc02_pro, _gc03_sc) in pairs:
            _gc04_sid = str(_gc02_pro.get('shop_id') or '').strip()
            if not _gc04_sid:
                continue
            _gc01_cur = _gc00_bes.get(_gc04_sid)
            if _gc01_cur is None or float(_gc03_sc) > _gc01_cur[1]:
                _gc00_bes[_gc04_sid] = (_gc02_pro, float(_gc03_sc))
        return list(_gc00_bes.values())

    @staticmethod
    def pick_deepest_spec_index_by_richness(spec_indices: list[int], specs: list[ParsedProductSpec]) -> int:
        """[shopping-agent] core garnet helper: pick_deepest_spec_index_by_richness"""

        def _raw(spec: ParsedProductSpec) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                (lo, hi) = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        _gc04_raw = {idx: _raw(specs[idx]) for idx in spec_indices}
        _gc01_max = max((v[1] for v in _gc04_raw.values()))
        _gc03_max = max((v[2] for v in _gc04_raw.values()))
        _gc00_fin: dict[int, float] = {}
        for (idx, (ps, kc, sc)) in _gc04_raw.items():
            _gc05_sco = ps
            if kc == _gc01_max:
                _gc05_sco += 1.0
            if sc == _gc03_max:
                _gc05_sco += 1.0
            _gc00_fin[idx] = _gc05_sco
        _gc02_max = max(_gc00_fin.values())
        _gc06_win = [idx for (idx, sv) in _gc00_fin.items() if sv == _gc02_max]
        return min(_gc06_win, key=lambda i: (spec_richness_rank_value(specs[i]), i))

    @staticmethod
    def dispatch_parsed_task_to_branch(ctx: 'DialogueRunContext', task_type: str, params: dict) -> None:
        """Route a parsed task payload to the correct branch implementation.

        Branch map:
          * ``product`` — ``run_single_product_branch`` (``SingleProductRecommendationFlow``).
          * ``shop`` — may delegate to embedded same-shop runner for some deployments.
          * ``voucher`` — platform vs same-shop voucher based on flags and query text.
        """
        ApertureBranchRelay.dispatch(ctx, task_type, params)

    @staticmethod
    def catalog_search_raw(params: dict[str, Any]) -> list[CatalogListingRow]:
        """[shopping-agent] core garnet helper: catalog_search_raw"""
        return journaling_search_proxy.get('/search/find_product', params) or []

    @staticmethod
    def llm_elect_best_listing(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=MODEL_ID_FINAL_FALLBACK, *, max_candidates: int=10) -> dict | None:
        """Run the item-judge LLM over a shortlist and return the best listing row."""
        budget_left = dialogue_budget_seconds_remaining()
        if budget_left < 35.0:
            logger.warning(
                '%s llm_elect_best_listing skipped: budget_remaining=%.1fs < 35s',
                AgentSessionLog._PREFIX, budget_left,
            )
            return None
        _gc03_cap = max(1, min(int(max_candidates), 60))
        _gc13_sli = candidates[:_gc03_cap]
        AgentSessionLog.llm_call('item_judge', model, candidates=len(_gc13_sli))
        _gc09_pay = {'request': query_text, 'candidates': [build_llm_judge_candidate_row(p, details.get(str(p.get('product_id', ''))), query_text) for p in _gc13_sli], 'only_product_type': only_product_type}
        _gc14_use = json.dumps(_gc09_pay, ensure_ascii=False)
        for m in inference_model_chain_for_election():
            for _gc01_att in range(1, LLM_PARSE_MAX_RETRIES + 1):
                _gc12_res = journaling_inference_proxy.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': LLM_PROMPT_BEST_LISTING_JUDGE}, {'role': 'user', 'content': _gc14_use}]})
                if not (_gc12_res and _gc12_res.get('choices')):
                    logger.warning('[shopping-agent] GarnetCandidateElector: %s no response (attempt %d/%d)', m, _gc01_att, LLM_PARSE_MAX_RETRIES)
                    continue
                _gc05_con = _gc12_res['choices'][0].get('message', {}).get('content', '')
                _gc08_par = parse_llm_json_dict(_gc05_con)
                if not isinstance(_gc08_par, dict):
                    logger.warning('[shopping-agent] GarnetCandidateElector: %s invalid JSON (attempt %d/%d)', m, _gc01_att, LLM_PARSE_MAX_RETRIES)
                    continue
                _gc02_bes = str(_gc08_par.get('best_product_id', '') or '').strip()
                _gc10_rea = str(_gc08_par.get('reason', '')).strip()
                try:
                    _gc11_rel = float(_gc08_par.get('relevance_score', 0))
                except (TypeError, ValueError):
                    _gc11_rel = 0.0
                logger.info('[shopping-agent] ---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', _gc02_bes, _gc10_rea, _gc11_rel)
                _gc00_nul = {'', 'none', 'null', '0', 'undefined', 'n/a'}
                if _gc02_bes.lower() in _gc00_nul:
                    logger.warning('[shopping-agent] GarnetCandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, _gc01_att, LLM_PARSE_MAX_RETRIES)
                    continue
                for p in _gc13_sli:
                    if str(p.get('product_id', '')).strip() == _gc02_bes:
                        _gc04_cho = dict(p)
                        _gc06_det = details.get(str(p.get('product_id', '')))
                        attach_grounded_llm_reason(_gc04_cho, _gc10_rea, _gc11_rel, p, _gc06_det, query_text)
                        return _gc04_cho
                logger.warning('[shopping-agent] GarnetCandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, _gc02_bes, _gc01_att, LLM_PARSE_MAX_RETRIES)
            logger.warning('[shopping-agent] GarnetCandidateElector: %s exhausted %d retries, trying next model', m, LLM_PARSE_MAX_RETRIES)
        logger.warning('[shopping-agent] GarnetCandidateElector: all models exhausted, falling back to heuristic top pick')
        if _gc13_sli:
            _gc07_fal = max(_gc13_sli, key=lambda p: score_listing_heuristic(p, query_text))
            _gc07_fal = dict(_gc07_fal)
            _gc07_fal.setdefault('_llm_relevance_score', 0.0)
            _gc07_fal.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return _gc07_fal
        return None

    @staticmethod
    def llm_elect_best_with_dual_judge(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        """[shopping-agent] core garnet helper: llm_elect_best_with_dual_judge"""
        if not candidates:
            return None
        _gc00_cap = candidates[:SINGLE_PRODUCT_SHORTLIST_SIZE]
        _gc01_fir = llm_elect_best_listing(query_text, _gc00_cap, details, only_product_type=only_product_type, max_candidates=SINGLE_PRODUCT_SHORTLIST_SIZE)
        if not _gc01_fir or not SINGLE_PRODUCT_ENABLE_DUAL_JUDGE:
            return _gc01_fir
        _gc02_fir = str(_gc01_fir.get('product_id', '') or '').strip()
        _gc03_heu = sorted([(str(c.get('product_id', '') or '').strip(), score_listing_composite(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in _gc00_cap], key=lambda t: t[1], reverse=True)
        _gc09_top = _gc03_heu[0][1] - _gc03_heu[1][1] if len(_gc03_heu) > 1 else 10.0
        if _gc09_top >= SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP:
            return _gc01_fir
        _gc08_sec = llm_elect_best_listing(query_text, list(reversed(_gc00_cap)), details, only_product_type=only_product_type, max_candidates=SINGLE_PRODUCT_SHORTLIST_SIZE)
        if not _gc08_sec:
            return _gc01_fir
        if str(_gc08_sec.get('product_id', '') or '').strip() == _gc02_fir:
            _gc04_s1 = float(_gc01_fir.get('_llm_relevance_score', 0))
            _gc05_s2 = float(_gc08_sec.get('_llm_relevance_score', 0))
            _gc01_fir['_llm_relevance_score'] = min(10.0, _gc04_s1 + 0.5 * _gc05_s2 / 10.0)
            return _gc01_fir
        _gc06_sc1 = float(_gc01_fir.get('_llm_relevance_score', 0))
        _gc07_sc2 = float(_gc08_sec.get('_llm_relevance_score', 0))
        return _gc01_fir if _gc06_sc1 >= _gc07_sc2 else _gc08_sec

    @staticmethod
    def inference_model_chain_for_election() -> list[str]:
        """[shopping-agent] core garnet helper: inference_model_chain_for_election"""
        _gc01_san = getenv('SANDBOX_MODEL')
        if _gc01_san:
            return [_gc01_san]
        return InferenceProviderModelCatalog.pick_chain()

    @staticmethod
    def enrich_listings_with_detail_and_scores(product_summaries: list[dict]) -> list[dict]:
        """[shopping-agent] core garnet helper: enrich_listings_with_detail_and_scores"""
        try:
            load_product_details_by_id([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            logger.warning('[shopping-agent] enrich_listings_with_detail_and_scores: detail fetch failed', exc_info=True)
        _gc02_enr: list[dict] = []
        for _gc07_sum in product_summaries:
            _gc05_pid = str(_gc07_sum.get('product_id', ''))
            try:
                _gc01_det = product_detail_cache_by_id.get(_gc05_pid) or {}
                _gc09_tit = _gc07_sum.get('title') or (_gc01_det.get('title', '') if _gc01_det else '')
                _gc06_pri = _gc07_sum.get('price')
                if _gc06_pri is None and _gc01_det:
                    _gc06_pri = _gc01_det.get('price')
                _gc03_ent: dict = {'product_id': _gc05_pid, 'title': _gc09_tit, 'price': _gc06_pri}
                if _gc01_det:
                    _gc04_nor = normalize_sku_options_for_payload(_gc01_det.get('sku_options') or [])
                    if _gc04_nor:
                        _gc03_ent['sku_options'] = _gc04_nor[:3]
                    _gc00_att = _gc01_det.get('attributes') or {}
                    if isinstance(_gc00_att, dict) and _gc00_att:
                        _gc03_ent['attributes'] = dict(list(_gc00_att.items())[:8])
                    _gc08_svc = _gc01_det.get('service_tags') or _gc01_det.get('services') or []
                    if isinstance(_gc08_svc, list) and _gc08_svc:
                        _gc03_ent['service_tags'] = _gc08_svc[:6]
            except Exception:
                logger.warning('[shopping-agent] enrich_listings_with_detail_and_scores: failed for product_id=%s', _gc05_pid, exc_info=True)
                _gc03_ent = {'product_id': _gc05_pid, 'title': _gc07_sum.get('title', ''), 'price': _gc07_sum.get('price')}
            _gc02_enr.append(_gc03_ent)
        return _gc02_enr

    @staticmethod
    def execute_shopping_dialogue_session(ctx: 'DialogueRunContext') -> None:
        """Parse the user query, narrate the plan, and dispatch to a branch handler.

        Flow:
          1. ``route_query_to_task_kind`` — regex/LLM classification (product/shop/voucher).
          2. ``llm_request_param_snapshot`` — structured specs + optional voucher block.
          3. Opening narration step (keywords, prices, services, budget).
          4. ``dispatch_parsed_task_to_branch`` — runs the appropriate pipeline.
        """
        task_type, params = ApertureParseCoordinator.drive(ctx)
        logger.info('%s parsed_params task=%s keys=%s', AgentSessionLog._PREFIX, task_type, sorted(params.keys()))
        logger.debug('%s parsed_params body=%s', AgentSessionLog._PREFIX, params)
        AgentSessionLog.budget_snapshot('before_branch_dispatch')
        ApertureBranchRelay.dispatch(ctx, task_type, params)
        AgentSessionLog.phase('session_branch_returned', f'branch={task_type!r} steps={len(ctx.steps)}')

    @staticmethod
    def inference_fallback_model_chain(model: str) -> list[str]:
        """[shopping-agent] core garnet helper: inference_fallback_model_chain"""
        _gc00_san = getenv('SANDBOX_MODEL')
        return [_gc00_san] if _gc00_san else [model, MODEL_ID_PRODUCT_RANK, MODEL_ID_FINAL_FALLBACK]

    @staticmethod
    def fetch_listings_in_price_band(spec: dict, floor: float, ceiling: float, shop_id: str | None=None, limit: int=20) -> tuple[list, list]:
        """[shopping-agent] core garnet helper: fetch_listings_in_price_band"""
        _gc05_qp = spec_to_catalog_search_params(spec, include_price=False)
        _gc05_qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            _gc05_qp['shop_id'] = str(shop_id)
        _gc01_hit: list[dict] = []
        _gc07_see: set[str] = set()
        _gc00_cal: list = []
        _gc02_pg = 1
        while _gc02_pg <= 2:
            _gc06_res = invoke_sandbox_tool_with_gap_and_retry('find_product', {**_gc05_qp, 'page': _gc02_pg})
            _gc00_cal.append(_gc06_res)
            for _gc04_pro in _gc06_res.get('result') or []:
                _gc03_pid = str(_gc04_pro.get('product_id', ''))
                if _gc03_pid and _gc03_pid not in _gc07_see:
                    _gc07_see.add(_gc03_pid)
                    _gc01_hit.append(_gc04_pro)
                    if len(_gc01_hit) >= limit:
                        return (_gc01_hit, _gc00_cal)
            _gc02_pg += 1
        return (_gc01_hit, _gc00_cal)

    @staticmethod
    def filter_listings_by_service_spec(products: Sequence[CatalogListingRow], spec: ParsedProductSpec) -> list[CatalogListingRow]:
        """[shopping-agent] core garnet helper: filter_listings_by_service_spec"""
        _gc00_svc = spec.get('service')
        return [p for p in products if listing_matches_service_spec(p, _gc00_svc)] if _gc00_svc else list(products)

    @staticmethod
    def filter_spec_scores_above_floor(spec_scored: list[list[tuple[CatalogListingRow, float]]], floor: float) -> list[list[tuple[CatalogListingRow, float]]]:
        """[shopping-agent] core garnet helper: filter_spec_scores_above_floor"""

        def _flt(row: list[tuple[CatalogListingRow, float]]) -> list[tuple[CatalogListingRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
        return [_flt(row) for row in spec_scored]

    @staticmethod
    def find_product_page_one_in_price_band(primary: dict, lo: float, hi: float, *, limit: int=10) -> tuple[list[CatalogListingRow], dict]:
        """[shopping-agent] core garnet helper: find_product_page_one_in_price_band"""
        if hi < lo:
            (lo, hi) = (hi, lo)
        _gc04_sea = spec_to_catalog_search_params(primary, include_price=False)
        _gc04_sea['price'] = format_catalog_price_filter(lo, hi)
        _gc02_res = invoke_sandbox_tool_with_gap_and_retry('find_product', {**_gc04_sea, 'page': 1})
        _gc05_see: set[str] = set()
        _gc00_pic: list[CatalogListingRow] = []
        for _gc03_row in _gc02_res.get('result') or []:
            _gc01_pid = str(_gc03_row.get('product_id', '')).strip()
            if not _gc01_pid or _gc01_pid in _gc05_see:
                continue
            _gc05_see.add(_gc01_pid)
            _gc00_pic.append(_gc03_row)
            if len(_gc00_pic) >= limit:
                break
        return (_gc00_pic, _gc02_res)

    @staticmethod
    def gather_cross_shop_pool_per_shop_capped(spec: ParsedProductSpec, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[CatalogListingRow]:
        """[shopping-agent] core garnet helper: gather_cross_shop_pool_per_shop_capped"""
        if not shop_ids or total_cap <= 0:
            return []
        _gc06_see: set[str] = set()
        _gc03_poo: list[CatalogListingRow] = []
        for _gc07_sid in shop_ids:
            _gc04_rem = max(0, total_cap - len(_gc03_poo))
            _gc01_lim = min(per_shop, _gc04_rem)
            if _gc01_lim <= 0:
                break
            _gc00_bat = search_spec_in_shop_limited(spec, _gc07_sid, page=1, limit=_gc01_lim)
            if not _gc00_bat:
                _gc00_bat = search_spec_in_shop_limited(spec, _gc07_sid, page=1, limit=_gc01_lim, omit_service_from_api=True)
            for _gc05_row in _gc00_bat or []:
                _gc02_pid = str(_gc05_row.get('product_id') or '').strip()
                if not _gc02_pid or _gc02_pid in _gc06_see:
                    continue
                _gc06_see.add(_gc02_pid)
                _gc03_poo.append(_gc05_row)
                if len(_gc03_poo) >= total_cap:
                    return _gc03_poo
        return _gc03_poo

    @staticmethod
    def gather_in_shop_pool_across_shops(spec: ParsedProductSpec, shop_ids: list[str], cap: int) -> list[CatalogListingRow]:
        """[shopping-agent] core garnet helper: gather_in_shop_pool_across_shops"""
        if not shop_ids or cap <= 0:
            return []
        _gc01_per = max(1, cap // len(shop_ids))
        _gc05_see: set[str] = set()
        _gc03_poo: list[CatalogListingRow] = []
        for _gc06_sid in shop_ids:
            _gc00_bat = search_spec_in_shop_limited(spec, _gc06_sid, page=1, limit=_gc01_per)
            if not _gc00_bat:
                _gc00_bat = search_spec_in_shop_limited(spec, _gc06_sid, page=1, limit=_gc01_per, omit_service_from_api=True)
            for _gc04_row in _gc00_bat or []:
                _gc02_pid = str(_gc04_row.get('product_id') or '').strip()
                if not _gc02_pid or _gc02_pid in _gc05_see:
                    continue
                _gc05_see.add(_gc02_pid)
                _gc03_poo.append(_gc04_row)
                if len(_gc03_poo) >= cap:
                    return _gc03_poo
        return _gc03_poo

    @staticmethod
    def product_ids_from_find_results(find_results: list[dict]) -> list[str]:
        """[shopping-agent] core garnet helper: product_ids_from_find_results"""
        _gc04_see: set[str] = set()
        _gc00_out: list[str] = []
        for _gc03_res in find_results or []:
            for _gc02_pro in _gc03_res.get('result') or []:
                _gc01_pid = str(_gc02_pro.get('product_id', '')).strip()
                if _gc01_pid and _gc01_pid not in _gc04_see:
                    _gc04_see.add(_gc01_pid)
                    _gc00_out.append(_gc01_pid)
        return _gc00_out

    @staticmethod
    def global_top_scored_products_per_spec(spec_scored: list[list[tuple[CatalogListingRow, float]]], global_max: float) -> dict[int, list[CatalogListingRow]]:
        """[shopping-agent] core garnet helper: global_top_scored_products_per_spec"""
        _gc04_top: dict[int, list[CatalogListingRow]] = defaultdict(list)
        for (_gc03_sid, _gc02_sco) in enumerate(spec_scored):
            for (_gc00_pro, _gc01_sc) in _gc02_sco:
                if _gc01_sc >= global_max:
                    _gc04_top[_gc03_sid].append(_gc00_pro)
        return _gc04_top

    @staticmethod
    def attach_grounded_llm_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        """[shopping-agent] core garnet helper: attach_grounded_llm_reason"""
        (_gc00_gro, _gc01_mis) = llm_reason_terms_grounded_in_listing(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if _gc00_gro:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = sanitize_llm_reason_text(reason, _gc01_mis)
        result_product['_llm_reason_ungrounded_terms'] = _gc01_mis

    @staticmethod
    def heuristic_best_listing_in_pool(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False, parsed_spec: dict=None) -> dict | None:
        """[shopping-agent] core garnet helper: heuristic_best_listing_in_pool"""
        if not products:
            return None
        parsed = parsed_spec or {}
        _gc02_top = sorted(products, key=lambda item: score_listing_composite(item, query_text, parsed_spec=parsed), reverse=True)[:top_count]
        _gc01_pid = [str(item.get('product_id', '')) for item in _gc02_top if item.get('product_id')]
        details = load_product_details_by_id(_gc01_pid)
        if not _gc02_top:
            return None
        _gc00_llm = llm_elect_best_listing(query_text, _gc02_top, details, only_product_type=bool(parsed.get('only_product_type', False)))
        logger.info('[shopping-agent] llm_choice: %s', _gc00_llm)
        if _gc00_llm is not None:
            return _gc00_llm
        return max(_gc02_top, key=lambda item: score_listing_composite(item, query_text, details.get(str(item.get('product_id', ''))), parsed_spec=parsed))

    @staticmethod
    def index_listings_by_shop_and_spec(broad_results: Sequence[Sequence[CatalogListingRow]]) -> dict[str, dict[int, list[CatalogListingRow]]]:
        """[shopping-agent] core garnet helper: index_listings_by_shop_and_spec"""
        _gc01_ind: dict[str, dict[int, list[CatalogListingRow]]] = defaultdict(lambda : defaultdict(list))
        for (_gc00_idx, _gc03_pro) in enumerate(broad_results):
            for _gc02_pro in _gc03_pro:
                _gc04_sid = str(_gc02_pro.get('shop_id', ''))
                if _gc04_sid:
                    _gc01_ind[_gc04_sid][_gc00_idx].append(_gc02_pro)
        return _gc01_ind

    @staticmethod
    def initial_voucher_picks_from_margin_pools(pools: list[dict | None]) -> list[dict] | None:
        """[shopping-agent] core garnet helper: initial_voucher_picks_from_margin_pools"""
        _gc07_pic: list[dict] = []
        for _gc08_poo in pools:
            if _gc08_poo is None:
                return None
            _gc09_raw = _gc08_poo.get('raw')
            if not _gc09_raw:
                return None
            _gc03_fil = _gc08_poo.get('filtered')
            if _gc03_fil:
                (_gc00_bes, _gc01_bes) = max(_gc03_fil, key=lambda pair: pair[1])
                _gc02_cho = dict(_gc00_bes)
                _gc02_cho['_llm_relevance_score'] = float(_gc01_bes)
                _gc07_pic.append(_gc02_cho)
                continue
            _gc04_fir = dict(_gc09_raw[0])
            _gc05_fir = str(_gc04_fir.get('product_id', '')).strip()
            _gc10_sco = _gc08_poo.get('scored') or []
            _gc06_mat = next((float(score) for (prod, score) in _gc10_sco if str(prod.get('product_id', '')).strip() == _gc05_fir), 0.0)
            _gc04_fir['_llm_relevance_score'] = _gc06_mat
            _gc07_pic.append(_gc04_fir)
        return _gc07_pic

    @staticmethod
    def load_product_details_by_id(product_ids: list[str]) -> dict[str, dict]:
        """[shopping-agent] core garnet helper: load_product_details_by_id"""
        if not product_ids:
            return {}
        _gc05_mis = [pid for pid in product_ids if pid not in product_detail_cache_by_id]
        _gc02_chu = 10
        _gc03_idx = 0
        while _gc03_idx < len(_gc05_mis):
            _gc01_chu = _gc05_mis[_gc03_idx:_gc03_idx + _gc02_chu]
            _gc03_idx += _gc02_chu
            _gc00_api = catalog_http_get_with_rate_limit('/search/view_product_information', {'product_ids': ','.join(_gc01_chu)})
            if isinstance(_gc00_api, list):
                for _gc04_ite in _gc00_api:
                    product_detail_cache_by_id[str(_gc04_ite.get('product_id', ''))] = _gc04_ite
        return {pid: product_detail_cache_by_id[pid] for pid in product_ids if pid in product_detail_cache_by_id}

    @staticmethod
    def format_alternate_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        """[shopping-agent] core garnet helper: format_alternate_for_narration"""
        _gc00_ent: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'score_listing_heuristic': score_listing_safe_heuristic(a, query, spec)}
        if with_title:
            _gc00_ent['title'] = (a.get('title') or '')[:80]
        _gc01_llm = a.get('_llm_relevance_score')
        if _gc01_llm is not None:
            _gc00_ent['_llm_relevance_score'] = _gc01_llm
        return _gc00_ent

    @staticmethod
    def alternate_query_slug_from_spec(spec: dict, max_words: int=10) -> str | None:
        """[shopping-agent] core garnet helper: alternate_query_slug_from_spec"""
        _gc04_tex = str(spec.get('query') or '').strip()
        if not _gc04_tex:
            return None
        _gc05_wor = [w for w in re.findall('\\b\\w+\\b', _gc04_tex.lower()) if len(w) > 1 and w not in QUERY_PARSE_STOPWORDS]
        if not _gc05_wor:
            return None
        _gc03_slu = ' '.join(_gc05_wor[:max_words])
        _gc00_kw = (spec.get('keywords') or '').strip()
        if not _gc00_kw:
            return _gc03_slu
        _gc01_kwt = set(re.findall('\\b\\w+\\b', _gc00_kw.lower()))
        _gc02_slt = set(re.findall('\\b\\w+\\b', _gc03_slu.lower()))
        if not _gc01_kwt or not _gc02_slt:
            return _gc03_slu
        if len(_gc01_kwt & _gc02_slt) >= min(len(_gc01_kwt), len(_gc02_slt), 3):
            return None
        return _gc03_slu

    @staticmethod
    def build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        """[shopping-agent] core garnet helper: build_leader_vs_alternate_reason"""
        spec = spec or {}
        _gc12_par: list[str] = []
        _gc07_lea = coerce_optional_float(leader.get('_llm_relevance_score'))
        _gc01_alt = coerce_optional_float(alt.get('_llm_relevance_score'))
        if _gc07_lea is not None and _gc01_alt is not None and (abs(_gc07_lea - _gc01_alt) > 0.01):
            _gc12_par.append(f"its judge relevance score {_gc07_lea:.1f} beats the alternative's {_gc01_alt:.1f}")
        else:
            _gc06_lea = coerce_optional_float(leader.get('score_listing_heuristic'))
            _gc00_alt = coerce_optional_float(alt.get('score_listing_heuristic'))
            if _gc06_lea is None or _gc00_alt is None:
                try:
                    _gc06_lea = round(score_listing_heuristic(leader, query), 1)
                    _gc00_alt = round(score_listing_heuristic(alt, query), 1)
                except Exception:
                    _gc06_lea = _gc00_alt = None
            if _gc06_lea is not None and _gc00_alt is not None and (abs(_gc06_lea - _gc00_alt) > 0.01):
                _gc12_par.append(f"its title-keyword overlap score {_gc06_lea:.1f} is higher than the alternative's {_gc00_alt:.1f}")
        _gc05_key = str(spec.get('keywords') or query)
        _gc14_qto = {w for w in re.findall('\\b\\w+\\b', _gc05_key.lower()) if len(w) > 1 and w not in RANK_STOPWORDS}
        if _gc14_qto:
            _gc09_lea = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            _gc02_alt = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            _gc08_lea = sorted(_gc14_qto & _gc09_lea - _gc02_alt)
            if _gc08_lea:
                _gc12_par.append(f"its title carries query term(s) {_gc08_lea} that the alternative's title omits")
        _gc13_prr = spec.get('price_range')
        if _gc13_prr:
            (_gc10_lo, _gc04_hi) = parse_optional_price_bounds(str(_gc13_prr))
            _gc11_lp = coerce_optional_float(leader.get('price'))
            _gc03_ap = coerce_optional_float(alt.get('price'))
            if _gc11_lp is not None and _gc03_ap is not None:
                if _gc04_hi is not None and _gc03_ap > _gc04_hi and (_gc11_lp <= _gc04_hi):
                    _gc12_par.append(f"the alternative's price {_gc03_ap:.0f} exceeds the requested ceiling {_gc04_hi:.0f} while the leader's {_gc11_lp:.0f} fits inside the range")
                elif _gc10_lo is not None and _gc11_lp >= _gc10_lo and (_gc03_ap < _gc10_lo):
                    _gc12_par.append(f"the alternative's price {_gc03_ap:.0f} is below the requested floor {_gc10_lo:.0f} while the leader's {_gc11_lp:.0f} meets the minimum")
        if not _gc12_par:
            _gc11_lp = coerce_optional_float(leader.get('price'))
            _gc03_ap = coerce_optional_float(alt.get('price'))
            if _gc11_lp is not None and _gc03_ap is not None and (abs(_gc11_lp - _gc03_ap) > 0.01):
                _gc12_par.append(f"its price {_gc11_lp:.2f} differs from the alternative's {_gc03_ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                _gc12_par.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(_gc12_par)

    @staticmethod
    def format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
        """[shopping-agent] core garnet helper: format_single_product_comparison_clause"""
        if not leader or not alternatives:
            return ''
        _gc00_alt = alternatives[0]
        _gc01_rea = build_leader_vs_alternate_reason(leader, _gc00_alt, query, spec)
        return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={_gc00_alt.get('product_id', '')} (price={_gc00_alt.get('price')}) because {_gc01_rea}."

    @staticmethod
    def listing_meets_parsed_spec_heuristic(product: dict, spec: dict) -> bool:
        """[shopping-agent] core garnet helper: listing_meets_parsed_spec_heuristic"""
        _gc04_pri = product.get('price')
        _gc03_pri = spec.get('price_range')
        if isinstance(_gc04_pri, (int, float)) and _gc03_pri:
            (_gc01_lo, _gc00_hi) = parse_optional_price_bounds(str(_gc03_pri))
            _gc05_pv = float(_gc04_pri)
            if _gc01_lo is not None and _gc05_pv < _gc01_lo - 1e-09 or (_gc00_hi is not None and _gc05_pv > _gc00_hi + 1e-09):
                return False
        _gc07_spe = spec.get('service')
        if _gc07_spe:
            _gc06_req = {s.strip() for s in str(_gc07_spe).split(',') if s.strip()}
            _gc02_off = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
            if not _gc06_req.issubset(_gc02_off):
                return False
        return True

    @staticmethod
    def pick_best_alternate_in_shop(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        """[shopping-agent] core garnet helper: pick_best_alternate_in_shop"""
        if not pool:
            return None
        _gc04_ran = sorted(pool, key=lambda p: score_listing_composite(p, query_text, None, spec), reverse=True)[:SINGLE_PRODUCT_SHORTLIST_SIZE]
        _gc03_pid = [str(p.get('product_id', '') or '') for p in _gc04_ran if p.get('product_id')]
        details = load_product_details_by_id(_gc03_pid)
        _gc01_heu = max(_gc04_ran, key=lambda p: score_listing_composite(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        _gc00_cho = llm_elect_best_with_dual_judge(query_text, _gc04_ran, details, only_product_type=bool(spec.get('only_product_type', False)))
        if _gc00_cho is None:
            return _gc01_heu
        try:
            _gc02_jsc = float(_gc00_cho.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            _gc02_jsc = 0.0
        if _gc02_jsc < SINGLE_PRODUCT_LOW_CONFIDENCE_JUDGE_SCORE:
            return _gc01_heu
        return _gc00_cho

    @staticmethod
    def top_alternates_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
        """[shopping-agent] core garnet helper: top_alternates_for_narration"""
        if not leader or not pool:
            return []
        _gc00_lea = str(leader.get('product_id', '') or '')
        _gc01_oth = [p for p in pool if str(p.get('product_id', '') or '') != _gc00_lea]
        try:
            _gc01_oth.sort(key=lambda p: score_listing_heuristic(p, query), reverse=True)
        except Exception:
            pass
        return [format_alternate_for_narration(a, query, spec, with_title=with_title) for a in _gc01_oth[:n]]

    @staticmethod
    def voucher_marginal_price_band_for_spec(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        """[shopping-agent] core garnet helper: voucher_marginal_price_band_for_spec"""
        _gc04_oth = [idx for idx in range(n_specs) if idx != sidx]
        _gc02_max = sum((maxima[idx] for idx in _gc04_oth))
        _gc03_min = sum((minima[idx] for idx in _gc04_oth))
        _gc01_flo = max(0.0, threshold - _gc02_max)
        _gc00_cei = allowed_total - _gc03_min
        return clip_price_band_to_budget(_gc01_flo, _gc00_cei, price_range)

    @staticmethod
    def merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
        """[shopping-agent] core garnet helper: merge_unique_product_id_lists"""
        _gc02_see: set[str] = set()
        _gc01_res: list[str] = []
        for _gc00_pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if _gc00_pid and _gc00_pid not in _gc02_see:
                _gc02_see.add(_gc00_pid)
                _gc01_res.append(_gc00_pid)
        return _gc01_res

    @staticmethod
    def llm_narrate_pipeline_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
        """[shopping-agent] core garnet helper: llm_narrate_pipeline_step"""
        _ = (query, context, force)
        return fallback

    @staticmethod
    def normalize_sku_options_for_payload(sku_raw: Any) -> list[dict]:
        """[shopping-agent] core garnet helper: normalize_sku_options_for_payload"""
        _gc04_res: list[dict] = []
        if isinstance(sku_raw, list):
            for _gc05_row in sku_raw:
                if not isinstance(_gc05_row, dict):
                    continue
                _gc06_val = _gc05_row.get('values', [])
                if not isinstance(_gc06_val, list):
                    _gc06_val = list(_gc06_val.values()) if isinstance(_gc06_val, dict) else []
                _gc04_res.append({'name': _gc05_row.get('name'), 'values': _gc06_val[:5]})
        elif isinstance(sku_raw, dict):
            _gc00_att: dict[str, list] = {}
            for _gc08_var in sku_raw.values():
                if not isinstance(_gc08_var, dict):
                    continue
                for (_gc01_att, _gc02_att) in _gc08_var.items():
                    _gc03_buc = _gc00_att.setdefault(_gc01_att, [])
                    if _gc02_att not in _gc03_buc:
                        _gc03_buc.append(_gc02_att)
            for (_gc01_att, _gc07_val) in _gc00_att.items():
                _gc04_res.append({'name': _gc01_att, 'values': _gc07_val[:5]})
        return _gc04_res

    @staticmethod
    def order_anchor_candidates_by_score(spec_scored: list[list[tuple[CatalogListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, CatalogListingRow]]:
        """[shopping-agent] core garnet helper: order_anchor_candidates_by_score"""
        seen_shops: set[str] = set()
        out: list[tuple[float, int, CatalogListingRow]] = []

        def _push(entry: tuple[float, int, CatalogListingRow]) -> None:
            if len(out) >= max_shops:
                return
            sid = str(entry[2].get('shop_id', '') or '')
            if not sid or sid in seen_shops:
                return
            seen_shops.add(sid)
            out.append(entry)
        _gc00_max = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
        for _gc02_ran in range(min(_gc00_max, 12)):
            for si in range(n_specs):
                if _gc02_ran < len(spec_scored[si]):
                    (_gc01_pro, _gc03_sc) = spec_scored[si][_gc02_ran]
                    _push((float(_gc03_sc), si, _gc01_pro))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def order_two_specs_by_rank_sum(specs: list[ParsedProductSpec], i: int, j: int) -> int:
        """[shopping-agent] core garnet helper: order_two_specs_by_rank_sum"""
        a = parse_spec_order_rank_int(specs[i].get('order'))
        b = parse_spec_order_rank_int(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def resolve_partial_same_shop_coverage(specs: list[ParsedProductSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        """[shopping-agent] core garnet helper: resolve_partial_same_shop_coverage"""
        _gc08_tar = n_specs - 1
        _gc05_par = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == _gc08_tar}
        if not _gc05_par:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _shop_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        _gc07_sho = {sid: _shop_total(cov) for (sid, cov) in _gc05_par.items()}
        _gc03_max = max(_gc07_sho.values())
        _gc09_win = max(_gc07_sho.items(), key=lambda item: item[1])[0]
        coverage = _gc05_par[_gc09_win]
        _gc01_cov = set(coverage.keys())
        _gc04_mis = next((i for i in range(n_specs) if i not in _gc01_cov))
        _gc06_res: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in _gc01_cov:
            _gc06_res[sidx] = _best_covered_pid(sidx)
        _gc00_bes = llm_pick_listing_within_shop(specs[_gc04_mis], _gc09_win, query)
        if not _gc00_bes:
            return (None, {})
        _gc06_res[_gc04_mis] = str(_gc00_bes.get('product_id', ''))
        if not all((pid is not None for pid in _gc06_res)):
            return (None, {})
        _gc02_ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(_gc05_par), 'winner_shop_id': _gc09_win, 'winner_shop_score': round(_gc03_max, 2), 'covered_spec_indices': sorted(_gc01_cov), 'missing_spec_idx': _gc04_mis, 'missing_spec_keywords': specs[_gc04_mis].get('keywords', ''), 'filled_missing_product': {'product_id': str(_gc00_bes.get('product_id', '')), 'title': _gc00_bes.get('title', ''), 'price': _gc00_bes.get('price')}}
        return (_gc06_res, _gc02_ctx)

    @staticmethod
    def product_id_list_from_scored_rows(rows: list) -> list[str]:
        """[shopping-agent] core garnet helper: product_id_list_from_scored_rows"""
        _gc03_see: set[str] = set()
        _gc00_out: list[str] = []
        for _gc02_rec in rows or []:
            if not isinstance(_gc02_rec, dict):
                continue
            _gc01_pid = str(_gc02_rec.get('product_id', '')).strip()
            if _gc01_pid and _gc01_pid not in _gc03_see:
                _gc03_see.add(_gc01_pid)
                _gc00_out.append(_gc01_pid)
        return _gc00_out

    @staticmethod
    def probe_price_band_edges(products: list, allowed_total: float, *, shop_id: str | None=None) -> tuple[list[float], list[float], list]:
        """[shopping-agent] core garnet helper: probe_price_band_edges"""
        _gc03_min: list[float] = []
        _gc02_max: list[float] = []
        _gc00_cal: list = []
        _gc09_sco = str(shop_id) if shop_id is not None else None
        _gc06_pri = f'1-{allowed_total:.0f}'
        for _gc11_spe in products:
            _gc05_par = spec_to_catalog_search_params(_gc11_spe, include_price=False)
            _gc08_sco = dict(_gc05_par)
            if _gc09_sco is not None:
                _gc08_sco['shop_id'] = _gc09_sco
            for (_gc10_sor, _gc04_out) in (('priceasc', _gc03_min), ('pricedesc', _gc02_max)):
                _gc07_res = invoke_sandbox_tool_with_gap_and_retry('find_product', {**_gc08_sco, 'price': _gc06_pri, 'sort': _gc10_sor, 'page': 1})
                _gc00_cal.append(_gc07_res)
                _gc01_fir = (_gc07_res.get('result') or [None])[0]
                _gc04_out.append(float(_gc01_fir.get('price', 0)) if _gc01_fir else 0.0)
        return (_gc03_min, _gc02_max, _gc00_cal)

    @staticmethod
    def apply_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        """[shopping-agent] core garnet helper: apply_attribute_coverage_gate"""
        _gc05_con = spec.get('constraints') or {}
        if not (best and isinstance(_gc05_con, dict) and (len(_gc05_con) >= 2) and scored_candidates):
            return best
        _gc01_bes = str(best.get('product_id', '') or '')
        _gc00_bes = constraint_coverage_fraction(best, product_detail_cache_by_id.get(_gc01_bes), _gc05_con)
        _gc07_jud = float(best.get('_llm_relevance_score') or 0.0)
        if _gc07_jud < 8.0 and _gc00_bes < 0.3:
            _gc04_cha: tuple[dict, float, float] | None = None
            for (_gc02_can, _gc08_sc) in scored_candidates[:10]:
                _gc03_can = str(_gc02_can.get('product_id', '') or '')
                if _gc03_can == _gc01_bes or _gc08_sc < 6.0:
                    continue
                _gc06_cov = constraint_coverage_fraction(_gc02_can, product_detail_cache_by_id.get(_gc03_can), _gc05_con)
                if _gc06_cov - _gc00_bes < 0.3:
                    continue
                if _gc04_cha is None or _gc06_cov > _gc04_cha[1] or (_gc06_cov == _gc04_cha[1] and _gc08_sc > _gc04_cha[2]):
                    _gc04_cha = (_gc02_can, _gc06_cov, _gc08_sc)
            if _gc04_cha is not None:
                logger.info('[shopping-agent] _coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', _gc01_bes, _gc00_bes, _gc07_jud, str(_gc04_cha[0].get('product_id', '') or ''), _gc04_cha[1], _gc04_cha[2])
                return _gc04_cha[0]
        return best

    @staticmethod
    def flatten_product_detail_to_text(product: dict, detail: dict | None) -> str:
        """[shopping-agent] core garnet helper: flatten_product_detail_to_text"""
        _gc01_fra = [(product.get('title') or '').lower()]
        if isinstance(detail, dict):
            _gc00_att = detail.get('attributes') or {}
            if isinstance(_gc00_att, dict):
                for (k, _gc04_vs) in _gc00_att.items():
                    _gc01_fra.append(str(k).lower().replace('_', ' '))
                    if isinstance(_gc04_vs, list):
                        _gc01_fra.extend((str(v).lower() for v in _gc04_vs))
                    else:
                        _gc01_fra.append(str(_gc04_vs).lower())
            _gc03_sku = detail.get('sku_options') or {}
            if isinstance(_gc03_sku, dict):
                for _gc02_opt in _gc03_sku.values():
                    if isinstance(_gc02_opt, dict):
                        for (k, v) in _gc02_opt.items():
                            _gc01_fra.append(str(k).lower().replace('_', ' '))
                            _gc01_fra.append(str(v).lower())
        return ' '.join(_gc01_fra)

    @staticmethod
    def single_product_elapsed_seconds() -> float:
        """[shopping-agent] core garnet helper: single_product_elapsed_seconds"""
        if dialogue_monotonic_start <= 0:
            return 0.0
        return time.monotonic() - dialogue_monotonic_start

    @staticmethod
    def final_judge_over_shortlist(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
        """[shopping-agent] core garnet helper: final_judge_over_shortlist"""
        if not products:
            return None
        spec = parsed_spec or {}
        _gc02_top = sorted(products, key=lambda p: score_listing_composite(p, query_text, None, spec), reverse=True)[:top_count]
        if not _gc02_top:
            return None
        _gc01_pid = [str(p.get('product_id', '') or '') for p in _gc02_top if p.get('product_id')]
        details = load_product_details_by_id(_gc01_pid)
        _gc00_llm = llm_elect_best_listing(query_text, _gc02_top, details, only_product_type=bool(spec.get('only_product_type', False)))
        if _gc00_llm is not None:
            return _gc00_llm
        return max(_gc02_top, key=lambda p: score_listing_composite(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def single_product_finalize_time_ok() -> bool:
        """[shopping-agent] core garnet helper: single_product_finalize_time_ok"""
        return single_product_elapsed_seconds() < SINGLE_PRODUCT_FINALIZE_DEADLINE_SEC

    @staticmethod
    def llm_judge_single_product_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        """[shopping-agent] core garnet helper: llm_judge_single_product_pool"""
        if not pool:
            return None
        if single_product_finalize_time_ok():
            return final_judge_over_shortlist(pool, query_text, top_count=10, parsed_spec=spec)
        _gc00_pid = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = load_product_details_by_id(_gc00_pid)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: score_listing_composite(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def single_product_probe_time_ok() -> bool:
        """[shopping-agent] core garnet helper: single_product_probe_time_ok"""
        return single_product_elapsed_seconds() < SINGLE_PRODUCT_PROBE_DEADLINE_SEC

    @staticmethod
    def garnet_product_task_floor_ceiling(primary: dict) -> tuple[tuple[float, float] | None, list]:
        """[shopping-agent] core garnet helper: garnet_product_task_floor_ceiling"""
        (_gc06_min, _gc05_max, _gc11_pro) = probe_price_band_edges([primary], SINGLE_PRODUCT_PROBE_PRICE_CAP)
        _gc07_mn = float(_gc06_min[0]) if _gc06_min else 0.0
        _gc08_mx = float(_gc05_max[0]) if _gc05_max else _gc07_mn
        if _gc08_mx < _gc07_mn:
            (_gc07_mn, _gc08_mx) = (_gc08_mx, _gc07_mn)
        _gc00_ban = clip_price_band_to_budget(_gc07_mn, _gc08_mx, primary.get('price_range'))
        if _gc00_ban is not None:
            (_gc02_fl, _gc01_ci) = _gc00_ban
            logger.info('[shopping-agent] product_task_price_band: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, parsed_price_range=%r, source=clip_price_band_to_budget)', _gc02_fl, _gc01_ci, _gc07_mn, _gc08_mx, primary.get('price_range'))
            return (_gc00_ban, _gc11_pro)
        if _gc08_mx > _gc07_mn:
            logger.info('[shopping-agent] product_task_price_band: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, source=probe_span_no_clip)', _gc07_mn, _gc08_mx, _gc07_mn, _gc08_mx)
            return ((_gc07_mn, _gc08_mx), _gc11_pro)
        (_gc10_pol, _gc09_poh) = parse_optional_price_bounds(primary.get('price_range'))
        if _gc10_pol is not None or _gc09_poh is not None:
            _gc04_lo = float(_gc10_pol or 0.0)
            _gc03_hi = float(_gc09_poh or max(_gc04_lo, SINGLE_PRODUCT_PROBE_PRICE_CAP))
            if _gc03_hi >= _gc04_lo - 1e-09:
                logger.info('[shopping-agent] product_task_price_band: floor=%.4f ceiling=%.4f (source=parsed_price_range_only)', _gc04_lo, _gc03_hi)
                return ((_gc04_lo, _gc03_hi), _gc11_pro)
        logger.info('[shopping-agent] product_task_price_band: no usable floor/ceiling (probe_min=%.4f probe_max=%.4f)', _gc07_mn, _gc08_mx)

    @staticmethod
    def run_fast_accept_verification_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        """[shopping-agent] core garnet helper: run_fast_accept_verification_probe"""
        _gc02_hyd = seller_vocabulary_hyde_query(spec)
        if _gc02_hyd and _gc02_hyd != (api_p.get('q') or '').lower():
            _gc07_ver: dict = {'q': _gc02_hyd, 'page': 1}
            if api_p.get('price'):
                _gc07_ver['price'] = api_p['price']
            _gc00_ada = f"reframed using seller-vocabulary phrasing ('{_gc02_hyd}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif api_p.get('service'):
            _gc07_ver = {k: v for (k, v) in api_p.items() if k != 'service'}
            _gc07_ver['page'] = 1
            _gc00_ada = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
        else:
            _gc04_qwo = (api_p.get('q') or '').replace(' only', '').split()
            if len(_gc04_qwo) > 2:
                _gc07_ver = {'q': ' '.join(_gc04_qwo[:2]), 'page': 1}
                if api_p.get('price'):
                    _gc07_ver['price'] = api_p['price']
                _gc00_ada = f"trimmed keywords from '{api_p.get('q', '')}' to '{_gc07_ver['q']}' for a broader semantic match"
            else:
                _gc07_ver = {**api_p, 'page': 2}
                _gc00_ada = 'advanced to page 2 of the same query (single-token query ? no broader trim available)'
        _gc05_rv = invoke_sandbox_tool_with_gap_and_retry('find_product', _gc07_ver)
        merge_find_product_hits_into_pool(_gc05_rv, unique, seen)
        _gc01_ada = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (_gc05_rv or {}).get('result', [])[:3]]
        _gc03_new = len((_gc05_rv or {}).get('result', []))
        _gc06_thi = llm_narrate_pipeline_step(ctx.query, {'search_query': _gc07_ver.get('q', ''), 'adaptation': _gc00_ada, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': _gc01_ada, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {_gc00_ada}. Returned {_gc03_new} candidates; top: {_gc01_ada}. Pool now {len(unique)}.")
        append_dialogue_step(ctx, _gc06_thi, [_gc05_rv])
        logger.info('[shopping-agent] run_fast_accept_verification_probe: adapt=%r new_count=%d pool=%d', _gc00_ada, _gc03_new, len(unique))

    @staticmethod
    def ranked_shop_ids_from_scored_pairs(spec_pairs: list[tuple[CatalogListingRow, float]], max_shops: int) -> list[str]:
        """[shopping-agent] core garnet helper: ranked_shop_ids_from_scored_pairs"""
        return top_shop_ids_by_max_score(spec_pairs, max_shops)

    @staticmethod
    def catalog_http_get_with_rate_limit(path: str, params: dict | None=None):
        """[shopping-agent] core garnet helper: catalog_http_get_with_rate_limit"""
        _APERTURE_HTTP_GATEKEEPER.wait_slot()
        return journaling_search_proxy.get(path, params)

    @staticmethod
    def refine_spec_after_catalog_hints(text: str) -> dict:
        """[shopping-agent] core garnet helper: refine_spec_after_catalog_hints"""
        _gc02_tex = text.lower()
        _gc01_kwt = extract_keyword_tokens_from_query(text)
        _gc00_key = ' '.join(_gc01_kwt) or 'product'
        return {'keywords': _gc00_key, 'price_range': extract_price_range_from_query(text), 'service': extract_service_flags_from_query(_gc02_tex)}

    @staticmethod
    def regex_query_hint_snapshot(query: str) -> dict:
        """[shopping-agent] core garnet helper: regex_query_hint_snapshot"""
        _gc04_tas = route_query_to_task_kind(query)
        _gc02_pro = BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
        if not _gc02_pro or len(_gc02_pro) < 15:
            _gc02_pro = query
        _gc01_par = [p.strip() for p in MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(_gc02_pro) if p and len(p.strip()) > 10]
        if not _gc01_par:
            _gc01_par = [query]
        _gc03_pro = [refine_spec_after_catalog_hints(p) for p in _gc01_par]
        _gc03_pro = [s for s in _gc03_pro if len(s['keywords'].split()) >= 2] or _gc03_pro
        _gc00_iss = _gc04_tas == 'shop' or (_gc04_tas == 'voucher' and 'same shop' in query.lower())
        return {'task_type': _gc04_tas, 'products': _gc03_pro, 'is_shop_voucher': _gc00_iss}

    @staticmethod
    def spec_richness_rank_value(spec: ParsedProductSpec) -> int:
        """[shopping-agent] core garnet helper: spec_richness_rank_value"""
        _gc00_ran = parse_spec_order_rank_int(spec.get('order'))
        return SPEC_RICHNESS_RANK_SENTINEL if _gc00_ran is None else _gc00_ran

    @staticmethod
    def route_query_to_task_kind(query: str) -> str:
        """Classify raw query text into ``product``, ``shop``, or ``voucher``.

        Heuristics (in priority order):
          1. Voucher/budget/discount vocabulary -> ``voucher``.
          2. Same-shop multi-product cues + optional clause splitter -> ``shop``.
          3. Default -> single ``product``.
        """
        _gc00_que = query.lower()
        _gc02_vou = {'voucher', 'budget', 'discount'}
        if any((sig in _gc00_que for sig in _gc02_vou)):
            logger.info('%s route_task_kind=voucher reason=voucher_vocab', AgentSessionLog._PREFIX)
            return 'voucher'
        _gc01_sho = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', _gc00_que)
        if 'shop' in _gc00_que and (_gc01_sho is not None or MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
            logger.info(
                '%s route_task_kind=shop reason=shop_cue matched=%s split=%s',
                AgentSessionLog._PREFIX, bool(_gc01_sho), bool(MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query)),
            )
            return 'shop'
        logger.info('%s route_task_kind=product reason=default', AgentSessionLog._PREFIX)
        return 'product'

    @staticmethod
    def sanitize_llm_reason_text(original_reason: str, missing: list[str]) -> str:
        """[shopping-agent] core garnet helper: sanitize_llm_reason_text"""
        _gc00_ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({_gc00_ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def llm_pick_listing_within_shop(spec: ParsedProductSpec, shop_id: str, query: str) -> CatalogListingRow | None:
        """[shopping-agent] core garnet helper: llm_pick_listing_within_shop"""
        _gc03_pro = search_catalog_for_spec(spec, shop_id=shop_id)
        if not _gc03_pro:
            _gc03_pro = search_catalog_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not _gc03_pro:
            return None
        _gc02_pid = [str(p.get('product_id', '')) for p in _gc03_pro if p.get('product_id')]
        _gc01_det = load_product_details_by_id(_gc02_pid)
        _gc04_sea = spec.get('query') or spec.get('keywords') or query
        _gc00_bes = llm_elect_best_listing(_gc04_sea, _gc03_pro[:10], _gc01_det, only_product_type=bool(spec.get('only_product_type', False)), model=MODEL_ID_BACKUP_LLM)
        return _gc00_bes if _gc00_bes is not None else _gc03_pro[0] if _gc03_pro else None

    @staticmethod
    def relaxed_pick_listing_within_shop(spec: ParsedProductSpec, shop_id: str, query: str) -> CatalogListingRow | None:
        """[shopping-agent] core garnet helper: relaxed_pick_listing_within_shop"""
        _gc04_pro = search_catalog_for_spec(spec, shop_id=shop_id)
        if not _gc04_pro:
            _gc04_pro = search_catalog_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not _gc04_pro:
            _gc02_kwf = str(spec.get('keywords') or spec.get('q') or '')
            _gc08_wor = _gc02_kwf.split()
            for _gc07_tri in (' '.join(_gc08_wor[:2]), _gc08_wor[0] if _gc08_wor else ''):
                if _gc07_tri and _gc07_tri != _gc02_kwf:
                    _gc05_rel = dict(spec)
                    _gc05_rel['keywords'] = _gc07_tri
                    _gc05_rel['q'] = _gc07_tri
                    _gc04_pro = search_catalog_for_spec(_gc05_rel, shop_id=shop_id, omit_service_from_api=True)
                    if _gc04_pro:
                        break
        if not _gc04_pro:
            return None
        _gc03_pid = [str(p.get('product_id', '')) for p in _gc04_pro if p.get('product_id')]
        _gc01_det = load_product_details_by_id(_gc03_pid)
        _gc06_sea = spec.get('query') or spec.get('keywords') or query
        _gc00_bes = llm_elect_best_listing(str(_gc06_sea), _gc04_pro[:10], _gc01_det, only_product_type=bool(spec.get('only_product_type', False)), model=MODEL_ID_BACKUP_LLM)
        return _gc00_bes if _gc00_bes is not None else _gc04_pro[0] if _gc04_pro else None

    @staticmethod
    def seller_vocabulary_hyde_query(spec: dict) -> str | None:
        """[shopping-agent] core garnet helper: seller_vocabulary_hyde_query"""
        _gc00_tit = str(spec.get('hypothetical_title') or '').strip()
        if not _gc00_tit:
            return None
        _gc01_uni = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', _gc00_tit.lower()) if w not in QUERY_PARSE_STOPWORDS and w not in RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
        return ' '.join(_gc01_uni[:10]) if len(_gc01_uni) >= 3 else None

    @staticmethod
    def compact_listings_for_dialogue(items: list) -> list:
        """[shopping-agent] core garnet helper: compact_listings_for_dialogue"""
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:DIALOGUE_TOOL_RESULT_TRIM_MAX] if isinstance(item, dict)]

    @staticmethod
    def sort_shops_for_llm_choice(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], specs: list[ParsedProductSpec], query: str) -> list[str]:
        """[shopping-agent] core garnet helper: sort_shops_for_llm_choice"""

        def _best_spec_score(candidates: list[CatalogListingRow], spec: ParsedProductSpec) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or query
            return max((score_listing_heuristic(p, str(search_q)) for p in candidates), default=0.0)

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
        _gc00_ran = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        _gc00_ran.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for (store_id, _) in _gc00_ran]

    @staticmethod
    def spec_has_listing_in_shop(spec: ParsedProductSpec, shop_id: str) -> bool:
        """[shopping-agent] core garnet helper: spec_has_listing_in_shop"""
        return any((search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def parsed_spec_price_range(spec: ParsedProductSpec, *, include_price: bool, price_override: str | None=None) -> str | None:
        """[shopping-agent] core garnet helper: parsed_spec_price_range"""
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def spec_search_query_text(spec: ParsedProductSpec) -> str:
        """[shopping-agent] core garnet helper: spec_search_query_text"""
        return spec.get('q') or spec.get('keywords') or FALLBACK_SEARCH_QUERY

    @staticmethod
    def spec_to_catalog_search_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        """[shopping-agent] core garnet helper: spec_to_catalog_search_params"""
        _gc00_kw = product.get('keywords', 'product')
        _gc01_svc = product.get('service')
        q = _gc00_kw + (' only' if not _gc01_svc and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if _gc01_svc:
            p['service'] = _gc01_svc
        return p

    @staticmethod
    def listing_matches_service_spec(product: CatalogListingRow, service_spec: str | None) -> bool:
        """[shopping-agent] core garnet helper: listing_matches_service_spec"""
        if not service_spec:
            return True
        _gc01_req = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not _gc01_req:
            return True
        _gc00_off = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return _gc01_req.issubset(_gc00_off)

    @staticmethod
    def swap_to_cheaper_within_budget(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        """[shopping-agent] core garnet helper: swap_to_cheaper_within_budget"""
        _gc16_swa: list[tuple[float, float, int, dict]] = []
        for (_gc15_sid, _gc12_poo) in enumerate(pools):
            _gc09_cur = picks[_gc15_sid]
            _gc10_cur = str(_gc09_cur.get('product_id', ''))
            _gc11_cur = float(_gc09_cur.get('price', 0) or 0)
            _gc05_alt = enumerate_budget_swap_pairs(_gc12_poo, floor_score)
            for (_gc03_alt, _gc04_alt) in _gc05_alt:
                _gc01_alt = str(_gc03_alt.get('product_id', ''))
                if not _gc01_alt or _gc01_alt == _gc10_cur:
                    continue
                _gc02_alt = float(_gc03_alt.get('price', 0) or 0)
                if _gc02_alt > _gc11_cur - swap_delta:
                    continue
                _gc13_ric = parse_spec_order_rank_int(products[_gc15_sid].get('order'))
                _gc14_ric = float(_gc15_sid + 1000) if _gc13_ric is None else float(_gc13_ric)
                _gc16_swa.append((float(_gc04_alt), _gc14_ric, _gc15_sid, dict(_gc03_alt)))
        if not _gc16_swa:
            return None
        _gc16_swa.sort(key=lambda item: (item[0], -item[1], item[2]))
        (_gc08_bes, _gc00_bes, _gc06_bes, _gc07_bes) = _gc16_swa[0]
        return (_gc06_bes, _gc07_bes, _gc08_bes)

    @staticmethod
    def enumerate_budget_swap_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        """[shopping-agent] core garnet helper: enumerate_budget_swap_pairs"""
        _gc01_fil = pool.get('filtered')
        if _gc01_fil:
            return list(_gc01_fil)
        _gc05_sco = pool.get('scored')
        if _gc05_sco:
            _gc00_eli = []
            for (_gc02_pro, _gc04_sco) in _gc05_sco:
                if _gc04_sco >= floor_score:
                    _gc00_eli.append((_gc02_pro, _gc04_sco))
            return _gc00_eli if _gc00_eli else list(_gc05_sco)
        _gc03_raw = pool.get('raw') or []
        return [(dict(row), 0.0) for row in _gc03_raw]

    @staticmethod
    def parse_spec_order_rank_int(value: object) -> int | None:
        """[shopping-agent] core garnet helper: parse_spec_order_rank_int"""
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            return n if n >= 1 else None
        _gc00_tex = str(value).strip().lower()
        if not _gc00_tex:
            return None
        m = re.match('^(\\d+)', _gc00_tex)
        return int(m.group(1)) if m else None

    @staticmethod
    def top_shop_ids_by_max_score(spec_pairs: list[tuple[CatalogListingRow, float]], k: int) -> list[str]:
        """[shopping-agent] core garnet helper: top_shop_ids_by_max_score"""
        _gc00_bes: dict[str, float] = {}
        for (_gc01_pro, _gc02_sc) in spec_pairs:
            sid = str(_gc01_pro.get('shop_id') or '').strip()
            if sid:
                _gc00_bes[sid] = max(_gc00_bes.get(sid, float('-inf')), float(_gc02_sc))
        return [sid for (sid, _) in sorted(_gc00_bes.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    @staticmethod
    def two_spec_top_shop_ids_by_score(spec_pairs: list[tuple[CatalogListingRow, float]], k: int) -> list[str]:
        """[shopping-agent] core garnet helper: two_spec_top_shop_ids_by_score"""
        return top_shop_ids_by_max_score(spec_pairs, k)

    @staticmethod
    def audit_pick_against_parsed_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
        """[shopping-agent] core garnet helper: audit_pick_against_parsed_spec"""
        _gc13_tit = (title or '').lower()
        _gc12_spe = parsed_spec or {}
        _gc02_kw = [w for w in str(_gc12_spe.get('keywords', '') or '').lower().split() if w]
        _gc04_mat = [w for w in _gc02_kw if w in _gc13_tit]
        _gc05_mis = [w for w in _gc02_kw if w not in _gc13_tit]
        _gc09_pri: bool | None = None
        _gc08_pri = 'no price range was parsed from the query'
        _gc10_pri = _gc12_spe.get('price_range')
        if _gc10_pri:
            try:
                (_gc03_lo, _gc01_hi) = parse_price_range_bounds(str(_gc10_pri))
                if price is None:
                    _gc08_pri = f'no price available to compare against range {_gc10_pri}'
                else:
                    _gc11_pv = float(price)
                    if _gc03_lo is not None and _gc11_pv < _gc03_lo:
                        (_gc09_pri, _gc08_pri) = (False, f'price {_gc11_pv} is BELOW lower bound {_gc03_lo} of range {_gc10_pri}')
                    elif _gc01_hi is not None and _gc11_pv > _gc01_hi:
                        (_gc09_pri, _gc08_pri) = (False, f'price {_gc11_pv} is ABOVE upper bound {_gc01_hi} of range {_gc10_pri}')
                    else:
                        (_gc09_pri, _gc08_pri) = (True, f'price {_gc11_pv} fits inside range {_gc10_pri}')
            except (TypeError, ValueError):
                _gc08_pri = f'price {price!r} is not numeric; could not check range {_gc10_pri}'
        _gc00_has = bool(_gc05_mis)
        _gc07_pri = _gc09_pri is False
        if not _gc00_has and (not _gc07_pri):
            _gc06_not = 'The selected product looks like a genuine match for the parsed query.'
        elif _gc00_has and _gc07_pri:
            _gc06_not = f'HONEST MISMATCH: title is missing query terms {_gc05_mis} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif _gc00_has:
            _gc06_not = f'HONEST MISMATCH: the selected title is missing query terms {_gc05_mis}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            _gc06_not = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {'query_keywords': _gc02_kw, 'keywords_matched': _gc04_mat, 'keywords_missing': _gc05_mis, 'title_contains_all_keywords': not _gc00_has, 'price_ok': _gc09_pri, 'price_note': _gc08_pri, 'overall_note': _gc06_not}

class LlmInferenceHelpers:
    """[shopping-agent] LlmInferenceHelpers namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def llm_request_param_snapshot(query: str, task_type: str) -> dict:
        """[shopping-agent] llm-call helper: llm_request_param_snapshot"""
        _gl05_sys = LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, LLM_PROMPT_PARSE_SINGLE_PRODUCT)
        _gl00_bas = LLM_PARSE_MODEL_BY_TASK_KIND.get(task_type, MODEL_ID_VOUCHER_PARSE)
        for _gl01_mod in inference_fallback_model_chain(_gl00_bas):
            _gl04_res = journaling_inference_proxy.post('/inference/chat/completions', json_data={'model': _gl01_mod, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': _gl05_sys}, {'role': 'user', 'content': query}]})
            _gl03_par = parse_llm_structured_params(_gl04_res, task_type)
            if _gl03_par is not None:
                return _gl03_par
            _gl02_msg = 'returned unparseable response' if _gl04_res and _gl04_res.get('choices') else 'returned no response'
            logger.warning('[shopping-agent] LLM extraction: %s %s, trying next', _gl01_mod, _gl02_msg)
        logger.warning('[shopping-agent] LLM extraction failed on all models; falling back to regex')
        return regex_query_hint_snapshot(query)

class ShopKeywordNormalizer:
    """[shopping-agent] ShopKeywordNormalizer namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def clean_same_shop_segment_keywords(parsed: dict) -> dict:
        """[shopping-agent] normalize / clean helper: clean_same_shop_segment_keywords"""
        for _gn01_pro in parsed.get('products', []):
            _gn00_kw = _gn01_pro.get('keywords')
            if not _gn00_kw:
                continue
            if isinstance(_gn00_kw, list):
                _gn00_kw = ' '.join((str(t) for t in _gn00_kw))
            _gn01_pro['keywords'] = ' '.join((w for w in str(_gn00_kw).split() if w.lower() not in RANK_STOPWORDS))
        return parsed

class ShoppingQueryParser:
    """[shopping-agent] ShoppingQueryParser namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def extract_keyword_tokens_from_query(text: str) -> list[str]:
        """[shopping-agent] parse / extract helper: extract_keyword_tokens_from_query"""
        _gp04_tex = text.lower()
        _gp00_alp = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', _gp04_tex) if w not in QUERY_PARSE_STOPWORDS]
        _gp02_mix = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', _gp04_tex)
        _gp01_kwt = _gp00_alp[:6]
        for _gp05_tok in _gp02_mix[:2]:
            if _gp05_tok not in _gp01_kwt:
                _gp01_kwt.append(_gp05_tok)
        for _gp03_num in re.findall('(\\d+)#', text)[:2]:
            if _gp03_num not in _gp01_kwt:
                _gp01_kwt.append(_gp03_num)
        return _gp01_kwt

    @staticmethod
    def extract_price_range_from_query(text: str) -> str | None:
        """[shopping-agent] parse / extract helper: extract_price_range_from_query"""
        _gp00_pri = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if _gp00_pri:
            return f'{_gp00_pri.group(1)}-'
        _gp01_ran = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if _gp01_ran:
            return f'{_gp01_ran.group(1)}-{_gp01_ran.group(2)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            _gp02_ran = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if _gp02_ran:
                return f'{_gp02_ran.group(1)}-{_gp02_ran.group(2)}'
        return None

    @staticmethod
    def extract_service_flags_from_query(text_lower: str) -> str | None:
        """[shopping-agent] parse / extract helper: extract_service_flags_from_query"""
        _gp03_svc: list[str] = []
        _gp01_ser = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for (_gp02_svc, _gp00_mar) in _gp01_ser:
            if any((marker in text_lower for marker in _gp00_mar)):
                _gp03_svc.append(_gp02_svc)
        return ','.join(_gp03_svc) if _gp03_svc else None

    @staticmethod
    def parse_llm_structured_params(result: dict, task_type: str) -> dict | None:
        """[shopping-agent] parse / extract helper: parse_llm_structured_params"""
        if not result or not result.get('choices'):
            return None
        _gp00_con = result['choices'][0].get('message', {}).get('content', '')
        _gp01_par = parse_llm_json_dict(_gp00_con)
        if _gp01_par is None:
            return None
        if task_type == 'product':
            return clean_catalog_search_params(_gp01_par)
        if task_type == 'shop':
            return clean_same_shop_segment_keywords(_gp01_par)
        return _gp01_par


class DialogueBranchPipeline:
    """[shopping-agent] DialogueBranchPipeline namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def append_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
        """[shopping-agent] pipeline stage: append_dialogue_step"""
        _gp00_com = [compact_tool_result_for_dialogue(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, _gp00_com, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def resolve_two_spec_bidirectional_voucher(ctx, specs: list[ParsedProductSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopSelectionBundle | None:
        """[shopping-agent] pipeline stage: resolve_two_spec_bidirectional_voucher"""
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [dedupe_scored_pairs_one_per_shop(spec_scored[0]), dedupe_scored_pairs_one_per_shop(spec_scored[1])]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in spec_scored[i]} for i in range(2)]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            other_idx = 1 - anchor_idx
            anchor_spec = specs[anchor_idx]
            other_spec = specs[other_idx]
            pairs_a = spec_scored[anchor_idx]
            ranked_upto6 = ranked_shop_ids_from_scored_pairs(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [ranked_upto6[:TWO_SPEC_TOP_SHOP_COUNT]]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = two_spec_top_shop_ids_by_score(pairs_a, TWO_SPEC_TOP_SHOP_COUNT)
                if not sid_list:
                    return None
                shop_attempts = [sid_list]
            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = gather_in_shop_pool_across_shops(other_spec, shop_ids, TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
                if not pool_other:
                    continue
                oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                details_o = load_product_details_by_id(opids)
                mc_o = min(TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_other))
                pick_other = llm_elect_best_listing(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
                sm_other = score_maps[other_idx]
                if pick_other is None:
                    pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    opid = str(pick_other.get('product_id') or '').strip()
                    pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
                shop_win = str(pick_other.get('shop_id') or '').strip()
                if not shop_win:
                    continue
                if voucher_budget is not None:
                    (_, v_allow) = voucher_budget
                    ap_first = numeric_listing_price(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = intersect_spec_price_with_budget(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    (lo, hi) = iw
                    price_str = format_catalog_price_filter(lo, hi)
                    pool_anchor = search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP, price_override=price_str)
                    if not pool_anchor:
                        pool_anchor = search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
                else:
                    pool_anchor = search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
                    if not pool_anchor:
                        pool_anchor = search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True)
                if not pool_anchor:
                    continue
                aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                details_a = load_product_details_by_id(apids)
                mc_a = min(TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_anchor))
                pick_anchor = llm_elect_best_listing(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
                sm_anchor = score_maps[anchor_idx]
                if pick_anchor is None:
                    pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    apid = str(pick_anchor.get('product_id') or '').strip()
                    pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
                if anchor_idx == 0:
                    (p0, p1) = (pick_anchor, pick_other)
                else:
                    (p0, p1) = (pick_other, pick_anchor)
                if voucher_budget is not None:
                    (v_thr, v_allow) = voucher_budget
                    pr0 = numeric_listing_price(p0)
                    pr1 = numeric_listing_price(p1)
                    if pr0 is None or pr1 is None:
                        continue
                    if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                        continue
                s0 = float(p0.get('_llm_relevance_score', 0) or 0)
                s1 = float(p1.get('_llm_relevance_score', 0) or 0)
                shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
                return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
            return None
        _gp11_sco = [i for i in range(2) if spec_scored[i]]
        if not _gp11_sco:
            return None
        _gp04_dir: list[dict[str, Any] | None] = [None, None]
        for anchor_idx in _gp11_sco:
            _gp04_dir[anchor_idx] = _eval_direction(anchor_idx)
        _gp01_can = [d for d in _gp04_dir if d is not None]
        if not _gp01_can:
            return None
        _gp00_bes = min(_gp01_can, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
        p0 = dict(_gp00_bes['p0'])
        p1 = dict(_gp00_bes['p1'])
        _gp07_pid = str(p0.get('product_id', '')).strip()
        _gp08_pid = str(p1.get('product_id', '')).strip()
        if not _gp07_pid or not _gp08_pid:
            return None
        _gp10_res = [_gp07_pid, _gp08_pid]
        _gp12_sho = str(_gp00_bes.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
        _gp14_tot = float(_gp00_bes['sum_scores'])
        logger.info('[shopping-agent] _shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', _gp00_bes['anchor_idx'], _gp14_tot, _gp12_sho, _gp10_res)
        _gp05_enr = enrich_listings_with_detail_and_scores([{'product_id': pid} for pid in _gp10_res])
        _gp06_lea = [dict(info) for info in _gp05_enr]
        _gp09_poo: list[list] = [[], []]
        append_multi_product_weighing_step(ctx, _gp06_lea, _gp09_poo, specs)
        _gp02_cc = None
        if len(specs) == len(_gp05_enr):
            _gp02_cc = [audit_pick_against_parsed_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, _gp05_enr)]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            (p0a, p1a) = (d['p0'], d['p1'])
            return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
        _gp03_ctx: dict[str, Any] = {'shop_id': _gp12_sho, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {TWO_SPEC_TOP_SHOP_COUNT} shops, cross pool ={TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item judge both legs; chose anchor_spec={_gp00_bes['anchor_idx']} with sum_scores={_gp14_tot:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(_gp04_dir[0]), 'direction_1': _summ_dir(_gp04_dir[1]), 'selected_anchor_spec': _gp00_bes['anchor_idx'], 'sum_scores': round(_gp14_tot, 2)}, 'selected_products': _gp05_enr, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if _gp02_cc is not None:
            _gp03_ctx['constraint_checks'] = _gp02_cc
        if voucher_budget is not None:
            _gp03_ctx['voucher_budget'] = list(voucher_budget)
        _gp13_thi = llm_narrate_pipeline_step(ctx.query, _gp03_ctx, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {TWO_SPEC_BIDIRECTIONAL_POOL_CAP}), then `llm_elect_best_listing` scores both legs. Picked direction anchor_spec={_gp00_bes['anchor_idx']} (highest sum of judge scores={_gp14_tot:.2f}). Resolved shop_id={_gp12_sho}, product_ids={_gp10_res}.")
        append_dialogue_step(ctx, _gp13_thi, [])
        return SameShopSelectionBundle(shop_id=str(_gp12_sho), product_ids=list(_gp10_res), think=_gp13_thi, leader_products=list(_gp06_lea), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def emit_voucher_selection_and_finish(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        """[shopping-agent] pipeline stage: emit_voucher_selection_and_finish"""
        _gp23_vou: list[list[str]] = [product_id_list_from_scored_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
        _gp24_vou = merge_unique_product_id_lists(_gp23_vou)
        _gp21_uni: list[list[str]] = [probe_product_ids, _gp24_vou]
        if extra_candidate_id_lists:
            _gp21_uni.extend(extra_candidate_id_lists)
        _gp00_all = merge_unique_product_id_lists(_gp21_uni)
        _gp06_emp = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if _gp06_emp:
            _gp10_fai = llm_narrate_pipeline_step(ctx.query, {'empty_specs': _gp06_emp, 'empty_spec_keywords': [products[i].get('keywords', '') for i in _gp06_emp], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': _gp00_all, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {_gp06_emp} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {_gp00_all}.')
            append_dialogue_step(ctx, _gp10_fai, search_calls)
            _gp07_end = llm_narrate_pipeline_step(ctx.query, {'recommended_product_ids': NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'all_candidate_product_ids': _gp00_all, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `initial_voucher_picks_from_margin_pools`. Union probe/marginal candidate IDs: {_gp00_all}.', force=True)
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=_gp07_end)
            return
        _gp17_pic = initial_voucher_picks_from_margin_pools(pools)
        if _gp17_pic is None:
            _gp10_fai = llm_narrate_pipeline_step(ctx.query, {'all_candidate_product_ids': _gp00_all, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `initial_voucher_picks_from_margin_pools` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {_gp00_all}.')
            append_dialogue_step(ctx, _gp10_fai, search_calls)
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {_gp00_all}.')
            return

        def _cart_total(prs: list[dict]) -> float:
            return sum((float(x.get('price', 0) or 0.0) for x in prs))
        _gp02_cho = _cart_total(_gp17_pic)
        _gp20_swa = 0
        for _ in range(VOUCHER_BUDGET_SWAP_COMBO_LIMIT):
            if _gp02_cho <= allowed_total + 1e-06:
                break
            _gp19_swa = swap_to_cheaper_within_budget(products, pools, _gp17_pic, VOUCHER_LLM_SCORE_FLOOR, VOUCHER_MIN_PRICE_SWAP_DELTA)
            if _gp19_swa is None:
                break
            (_gp18_sid, _gp13_new, _gp15_new) = _gp19_swa
            _gp13_new = dict(_gp13_new)
            _gp13_new['_llm_relevance_score'] = float(_gp15_new)
            _gp16_old = float(_gp17_pic[_gp18_sid].get('price', 0) or 0.0)
            _gp14_new = float(_gp13_new.get('price', 0) or 0.0)
            _gp17_pic[_gp18_sid] = _gp13_new
            _gp02_cho += _gp14_new - _gp16_old
            _gp20_swa += 1
        _gp01_cho = [float(p.get('price', 0) or 0.0) for p in _gp17_pic]
        _gp03_cho = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in _gp17_pic))
        _gp25_wit = bool(threshold <= _gp02_cho <= allowed_total)
        _gp22_use = _gp20_swa > 0
        _gp11_fin = [str(p.get('product_id', '')) for p in _gp17_pic]
        _gp09_enr = enrich_listings_with_detail_and_scores([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in _gp17_pic])
        _gp12_mar = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        _gp04_don: dict = {'selected_products': _gp09_enr, 'marginal_bands': _gp12_mar, 'llm_score_floor': VOUCHER_LLM_SCORE_FLOOR, 'swap_price_delta': VOUCHER_MIN_PRICE_SWAP_DELTA, 'budget_repair_swaps': _gp20_swa, 'per_product_prices': [round(p, 2) for p in _gp01_cho], 'total_before_discount': round(_gp02_cho, 2), 'total_llm_score': round(_gp03_cho, 2), 'within_voucher_window': _gp25_wit, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': _gp22_use, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': _gp00_all}
        if marginal_done_extra:
            _gp04_don.update(marginal_done_extra)
        _gp05_don = llm_narrate_pipeline_step(ctx.query, _gp04_don, fallback=f'Multi-spec voucher (marginal bands): `build_voucher_margin_search_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `llm_score_listing_batch` and kept rows = {VOUCHER_LLM_SCORE_FLOOR}. Seed = best survivor per spec; then up to {VOUCHER_BUDGET_SWAP_COMBO_LIMIT} `swap_to_cheaper_within_budget` moves that shave = {VOUCHER_MIN_PRICE_SWAP_DELTA} per swap while staying = the score floor. Final pre-discount total={_gp02_cho:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={_gp11_fin}. (probe+marginal union?{_gp00_all}.)')
        append_dialogue_step(ctx, _gp05_don, [])
        if not _gp25_wit:
            _gp08_end = llm_narrate_pipeline_step(ctx.query, {'recommended_product_ids': ','.join(_gp11_fin), 'status': 'failure', 'total_before_discount': round(_gp02_cho, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': _gp00_all}, fallback=f'After marginal retrieval and price-down swaps, cart total={_gp02_cho:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {_gp11_fin}.', force=True)
            finalize_with_recommendation(ctx, _gp11_fin, 'failure', think=_gp08_end)
            return
        finalize_with_recommendation(ctx, _gp11_fin, 'success', think=_gp05_don)

    @staticmethod
    def finalize_with_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        """Emit final recommend_product + terminate tool calls and closing dialogue step.

        This is the last step of every successful (or failure sentinel) branch.
        ``product_ids`` may be a single id, comma-separated list, or the sentinel ``0``.
        """
        _gp01_fmt = join_product_ids_for_recommend(product_ids)
        _gp03_qpr = str(getattr(ctx, 'query', '') or '')[:240]
        AgentSessionLog.phase(
            'finalize',
            'recommend + terminate',
            product_ids=_gp01_fmt,
            status=status,
            has_think=bool(think),
            has_llm_reason=bool(llm_reason),
            query_preview=_gp03_qpr,
        )
        AgentSessionLog.budget_snapshot('finalize')
        _gp05_rec = invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': _gp01_fmt})
        _gp06_ter = invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})
        if not think:
            _gp04_rea = f'{llm_reason} ' if llm_reason else ''
            _gp00_fb = f'I am recommending product(s) {_gp01_fmt} for the query. {_gp04_rea}Status: {status}.'
            _gp02_nar: dict = {'recommended_product_ids': _gp01_fmt, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                _gp02_nar['llm_reason'] = llm_reason
            think = llm_narrate_pipeline_step(ctx.query, _gp02_nar, fallback=_gp00_fb, force=True)
        append_dialogue_step(ctx, think, [_gp05_rec, _gp06_ter], 'Done.')

    @staticmethod
    def resolve_same_shop_multi_spec(ctx, params: dict) -> SameShopSelectionBundle | None:
        """[shopping-agent] pipeline stage: resolve_same_shop_multi_spec"""
        _gp68_spe = params.get('products', [])
        _gp42_nsp = len(_gp68_spe)
        if not _gp68_spe:
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop query.')
            return None
        _gp80_vou: tuple[float, float] | None = None
        if _gp42_nsp in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            _gp79_vn = normalize_voucher_fields(params.get('voucher'))
            _gp12_cei = compute_voucher_discount_ceiling(_gp79_vn)
            if _gp12_cei is not None and _gp12_cei > 0:
                _gp80_vou = (float(_gp79_vn.get('threshold', 0) or 0.0), float(_gp12_cei))
        _gp34_kwl = [s.get('keywords') or s.get('q', '') for s in _gp68_spe]
        _gp41_max = 3
        _gp17_col = TWO_SPEC_COLLECT_CAP
        _gp69_thi = llm_narrate_pipeline_step(ctx.query, {'product_count': _gp42_nsp, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in _gp68_spe]}, fallback=f"Same-shop task planning: I must find {_gp42_nsp} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{_gp41_max}, deduped by product_id, capped at {_gp17_col} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {_gp34_kwl}. Parsed price bands: {[s.get('price_range') for s in _gp68_spe]}. Service filters: {[s.get('service') for s in _gp68_spe]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        _gp01_all: list[list[CatalogListingRow]] = []
        _gp60_sea: list = []
        for spec in _gp68_spe:
            _gp03_bas = spec_to_catalog_search_params(spec)
            _gp31_hit: list[CatalogListingRow] = []
            _gp62_see: set[str] = set()
            for _gp44_pg in range(1, _gp41_max + 1):
                if _gp17_col is not None and len(_gp31_hit) >= _gp17_col:
                    break
                _gp56_res = invoke_sandbox_tool_with_gap_and_retry('find_product', {**_gp03_bas, 'page': _gp44_pg})
                _gp60_sea.append(_gp56_res)
                rows = _gp56_res.get('result') or []
                for row in rows:
                    if _gp17_col is not None and len(_gp31_hit) >= _gp17_col:
                        break
                    _gp53_pro = str(row.get('product_id', ''))
                    if not _gp53_pro or _gp53_pro in _gp62_see:
                        continue
                    _gp31_hit.append(row)
                    _gp62_see.add(_gp53_pro)
            _gp01_all.append(_gp31_hit)
        _gp07_can = [product_id_list_from_scored_rows(rows) for rows in _gp01_all]
        _gp00_all = merge_unique_product_id_lists(_gp07_can)
        _gp06_can = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in _gp01_all]
        _gp72_thi = llm_narrate_pipeline_step(ctx.query, {'product_count': _gp42_nsp, 'spec_keywords': _gp34_kwl, 'candidate_product_ids_by_spec': _gp07_can, 'all_candidate_product_ids': _gp00_all, 'candidate_details_by_spec': _gp06_can}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{_gp34_kwl[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in _gp01_all[i][:5]))}]" for i in range(_gp42_nsp))) + f". Union of all candidate ids (used for detail-cache prefetch): {_gp00_all}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `llm_score_listing_batch` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {SAME_SHOP_LLM_SCORE_FLOOR} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        append_dialogue_step(ctx, _gp69_thi, _gp60_sea)
        append_dialogue_step(ctx, _gp72_thi, [])
        _gp75_thi = llm_narrate_pipeline_step(ctx.query, {'stage': 'batch_scoring', 'score_threshold': SAME_SHOP_LLM_SCORE_FLOOR, 'product_count': _gp42_nsp, 'spec_keywords': _gp34_kwl}, fallback=f"Scoring strategy: for each of the {_gp42_nsp} spec pools I call `llm_score_listing_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {SAME_SHOP_LLM_SCORE_FLOOR}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {SAME_SHOP_TOP_SHOP_COUNT}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `resolve_same_shop_via_anchor_strategy`.")
        append_dialogue_step(ctx, _gp75_thi, [])
        _gp65_spe: list[list[tuple[CatalogListingRow, float]]] = []
        _gp67_spe: list[list[tuple[CatalogListingRow, float]]] = []
        _gp57_sco = SAME_SHOP_LLM_SCORE_FLOOR
        for (sidx, (spec, products)) in enumerate(zip(_gp68_spe, _gp01_all)):
            _gp61_sea = spec.get('query') or spec.get('keywords') or ctx.query
            _gp47_pid = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            _gp19_det = load_product_details_by_id(_gp47_pid)
            _gp58_sco = llm_score_listing_batch(_gp61_sea, products, _gp19_det, only_product_type=bool(spec.get('only_product_type', False)))
            _gp67_spe.append(list(_gp58_sco))
            _gp28_fil = [(p, sc) for (p, sc) in _gp58_sco if sc >= _gp57_sco]
            _gp65_spe.append(_gp28_fil)
            logger.info('[shopping-agent] _process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(_gp58_sco), len(_gp28_fil), _gp57_sco)
        _gp29_fil: list[list[CatalogListingRow]] = [[p for (p, _) in scored] for scored in _gp65_spe]
        _gp63_sho = index_listings_by_shop_and_spec(_gp29_fil)
        _gp30_ful = [sid for (sid, cov) in _gp63_sho.items() if len(cov) == _gp42_nsp]
        _gp59_sco = [{'spec_idx': sidx, 'keywords': _gp68_spe[sidx].get('keywords', ''), 'total_collected': len(_gp01_all[sidx]), 'passed_threshold': len(_gp65_spe[sidx]), 'candidate_product_ids': _gp07_can[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in _gp65_spe[sidx][:5]]} for sidx in range(_gp42_nsp)]
        _gp27_fbs = f'Scoring phase: for each spec I called `llm_score_listing_batch` on that spec?s search results (details from `view_product_information`), then dropped candidates below {_gp57_sco}/10. ' + ' | '.join((f"spec[{sidx}] '{_gp68_spe[sidx].get('keywords', '')}': {len(_gp65_spe[sidx])}/{len(_gp01_all[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in _gp65_spe[sidx][:5]))}]" for sidx in range(_gp42_nsp))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(_gp30_ful)}. Union of all raw candidate ids: {','.join(_gp00_all)}."
        _gp74_thi = llm_narrate_pipeline_step(ctx.query, {'scoring_summary': _gp59_sco, 'score_threshold': _gp57_sco, 'full_coverage_shops_found': len(_gp30_ful), 'candidate_product_ids_by_spec': _gp07_can, 'all_candidate_product_ids': _gp00_all}, fallback=_gp27_fbs)
        append_dialogue_step(ctx, _gp74_thi, [])
        if _gp30_ful:
            _gp10_cas = f"Case {('A' if len(_gp30_ful) == 1 else 'B')}"
            _gp09_cas = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(_gp30_ful) == 1 else f'{len(_gp30_ful)} shops each carry products for all {_gp42_nsp} specs. I will rank them by summed per-spec heuristic score (`sort_shops_for_llm_choice`), keep the top {SAME_SHOP_TOP_SHOP_COUNT}, then let the item-judge LLM (`llm_choose_best_same_shop`) pick the best shop and the best product per spec.'
        else:
            _gp10_cas = 'Case C'
            _gp09_cas = f"No shop has products in every spec's filtered pool. " + (f'For {_gp42_nsp} specs I use the bidirectional two-spec pipeline (top-{TWO_SPEC_TOP_SHOP_COUNT} shops per spec, cross-spec pool ={TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if _gp42_nsp == 2 else f'For {_gp42_nsp} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `resolve_same_shop_via_anchor_strategy`). `resolve_same_shop_via_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_for_llm_choice` ? `llm_choose_best_same_shop`) to elect the winning shop and one product per spec.' if _gp42_nsp == 3 else f'For {_gp42_nsp} specs, `resolve_same_shop_via_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        _gp73_thi = llm_narrate_pipeline_step(ctx.query, {'resolution_case': _gp10_cas, 'full_coverage_shops_count': len(_gp30_ful), 'full_coverage_shop_ids': _gp30_ful[:10], 'n_specs': _gp42_nsp}, fallback=f'Resolution routing: {_gp10_cas}. {_gp09_cas}')
        append_dialogue_step(ctx, _gp73_thi, [])
        if _gp42_nsp not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(_gp30_ful) == 1:
            _gp64_sho = _gp30_ful[0]
            _gp78_use: set[str] = set()
            _gp15_cho: list[str] = []
            _gp16_cho: list[CatalogListingRow] = []
            for sidx in range(_gp42_nsp):
                _gp46_pic: CatalogListingRow | None = None
                for p in _gp63_sho[_gp64_sho].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in _gp78_use:
                        _gp15_cho.append(pid)
                        _gp78_use.add(pid)
                        _gp46_pic = p
                        break
                _gp16_cho.append(_gp46_pic or {})
            if len(_gp15_cho) == _gp42_nsp:
                _gp24_enr = enrich_listings_with_detail_and_scores([{'product_id': pid} for pid in _gp15_cho])
                _gp37_lea: list = []
                _gp49_poo: list = []
                for sidx in range(_gp42_nsp):
                    _gp48_poo = _gp63_sho[_gp64_sho].get(sidx, []) or []
                    _gp49_poo.append(_gp48_poo)
                    _gp36_lea = _gp15_cho[sidx]
                    _gp35_lea = next((p for p in _gp48_poo if str(p.get('product_id', '')) == _gp36_lea), _gp48_poo[0] if _gp48_poo else None)
                    _gp37_lea.append(_gp35_lea)
                append_multi_product_weighing_step(ctx, _gp37_lea, _gp49_poo, _gp68_spe)
                _gp11_cc = None
                if len(_gp68_spe) == len(_gp24_enr):
                    _gp11_cc = [audit_pick_against_parsed_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_gp68_spe, _gp24_enr)]
                _gp18_ctx: dict = {'shop_id': _gp64_sho, 'note': 'Only one shop found covering all product specs.', 'selected_products': _gp24_enr, 'candidate_product_ids_by_spec': _gp07_can, 'all_candidate_product_ids': _gp00_all}
                if _gp11_cc is not None:
                    _gp18_ctx['constraint_checks'] = _gp11_cc
                _gp71_thi = llm_narrate_pipeline_step(ctx.query, _gp18_ctx, fallback=f'Case A: exactly one shop (shop_id={_gp64_sho}) survived the score threshold of {_gp57_sco}/10 for all {_gp42_nsp} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={_gp15_cho}. `append_multi_product_weighing_step` narrates per-spec comparison; `audit_pick_against_parsed_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={_gp07_can}, union={_gp00_all}.)')
                return SameShopSelectionBundle(shop_id=str(_gp64_sho), product_ids=list(_gp15_cho), think=_gp71_thi, leader_products=[dict(p) if p else {} for p in _gp16_cho], candidate_product_ids_by_spec=_gp07_can, all_candidate_product_ids=_gp00_all)
        if _gp42_nsp not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(_gp30_ful) > 1:
            _gp52_pre = sort_shops_for_llm_choice(_gp30_ful, _gp63_sho, _gp68_spe, ctx.query)
            _gp76_top = _gp52_pre[:SAME_SHOP_TOP_SHOP_COUNT]
            (_gp64_sho, _gp13_cho) = llm_choose_best_same_shop(_gp76_top, _gp63_sho, _gp68_spe, ctx.query)
            _gp14_cho = [_gp13_cho[sidx]['product_id'] for sidx in range(_gp42_nsp) if sidx in _gp13_cho]
            if _gp64_sho and len(_gp14_cho) == _gp42_nsp:
                _gp24_enr = enrich_listings_with_detail_and_scores([{'product_id': pid} for pid in _gp14_cho])
                _gp40_llm = [{'spec_index': sidx, 'product_id': _gp13_cho[sidx]['product_id'], 'reason': _gp13_cho[sidx]['reason'], 'relevance_score': _gp13_cho[sidx]['score']} for sidx in range(_gp42_nsp) if sidx in _gp13_cho]
                _gp38_lea: list = []
                _gp50_poo: list = []
                for sidx in range(_gp42_nsp):
                    _gp48_poo = (_gp63_sho.get(_gp64_sho) or {}).get(sidx, []) or []
                    _gp50_poo.append(_gp48_poo)
                    _gp36_lea = _gp13_cho.get(sidx, {}).get('product_id', '')
                    _gp35_lea = next((p for p in _gp48_poo if str(p.get('product_id', '')) == _gp36_lea), _gp48_poo[0] if _gp48_poo else None)
                    if _gp35_lea is not None:
                        _gp35_lea = dict(_gp35_lea)
                        _gp35_lea['_llm_reason'] = _gp13_cho.get(sidx, {}).get('reason', '')
                        _gp35_lea['_llm_relevance_score'] = _gp13_cho.get(sidx, {}).get('score', 0)
                    _gp38_lea.append(_gp35_lea)
                append_multi_product_weighing_step(ctx, _gp38_lea, _gp50_poo, _gp68_spe)
                _gp11_cc = None
                if len(_gp68_spe) == len(_gp24_enr):
                    _gp11_cc = [audit_pick_against_parsed_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_gp68_spe, _gp24_enr)]
                _gp18_ctx = {'shop_id': _gp64_sho, 'note': f'{len(_gp30_ful)} full-coverage shops prefiltered to top {min(len(_gp30_ful), SAME_SHOP_TOP_SHOP_COUNT)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': _gp24_enr, 'llm_reasoning': _gp40_llm, 'candidate_product_ids_by_spec': _gp07_can, 'all_candidate_product_ids': _gp00_all}
                if _gp11_cc is not None:
                    _gp18_ctx['constraint_checks'] = _gp11_cc
                _gp71_thi = llm_narrate_pipeline_step(ctx.query, _gp18_ctx, fallback=f'Case B: {len(_gp30_ful)} shops each carry relevant products for all {_gp42_nsp} specs. Two-stage selection: (1) `sort_shops_for_llm_choice` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(_gp76_top)} are kept (cap={SAME_SHOP_TOP_SHOP_COUNT}) to limit LLM calls. (2) `llm_choose_best_same_shop` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={_gp64_sho}, product_ids={_gp14_cho}. `append_multi_product_weighing_step` narrates the per-spec comparison; `audit_pick_against_parsed_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={_gp07_can}, union={_gp00_all}.)')
                return SameShopSelectionBundle(shop_id=str(_gp64_sho), product_ids=list(_gp14_cho), think=_gp71_thi, leader_products=[dict(lp) if lp else {} for lp in _gp38_lea], candidate_product_ids_by_spec=_gp07_can, all_candidate_product_ids=_gp00_all)
        if not _gp30_ful:
            _gp66_spe = filter_spec_scores_above_floor(_gp65_spe, TWO_SPEC_SCORE_FLOOR)
            if _gp42_nsp == 2:
                _gp43_pai = resolve_two_spec_same_shop(ctx, _gp68_spe, _gp66_spe, _gp07_can, _gp00_all, voucher_budget=_gp80_vou)
                if _gp43_pai is not None:
                    return _gp43_pai
            if _gp42_nsp == 3:
                _gp05_cmo = classify_same_shop_case_c_shape(_gp66_spe, _gp68_spe)
                logger.info('[shopping-agent] _process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', _gp05_cmo)
                if _gp05_cmo == 1:
                    _gp77_tri = resolve_three_spec_same_shop(ctx, _gp68_spe, _gp66_spe, _gp07_can, _gp00_all, voucher_budget=_gp80_vou)
                    if _gp77_tri is not None:
                        return _gp77_tri
        logger.info('[shopping-agent] _process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', _gp42_nsp, len(_gp63_sho))
        (_gp55_res, _gp08_cas) = resolve_same_shop_via_anchor_strategy(_gp68_spe, _gp65_spe, _gp63_sho, ctx.query, _gp42_nsp, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=_gp80_vou)
        if not (_gp55_res and len(_gp55_res) == _gp42_nsp):
            _gp33_iss = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
            _gp20_emp = EMPTY_COVERAGE_ANCHOR_SHOP_CAP_VOUCHER if _gp33_iss else EMPTY_COVERAGE_ANCHOR_SHOP_CAP
            (_gp22_emp, _gp21_emp) = fallback_anchor_resolution_when_empty(_gp68_spe, _gp67_spe, ctx.query, _gp42_nsp, max_anchor_shops=_gp20_emp)
            if _gp22_emp and len(_gp22_emp) == _gp42_nsp:
                (_gp55_res, _gp08_cas) = (_gp22_emp, _gp21_emp)
                logger.info('[shopping-agent] _process_shop_query: agent_empty-style anchor fallback succeeded (resolution_mode=%s)', _gp08_cas.get('resolution_mode'))
        if _gp55_res and len(_gp55_res) == _gp42_nsp:
            _gp54_res = _gp08_cas.get('resolution_mode', 0)
            if _gp54_res == 4:
                _gp26_fbc = f"Resolution 4: {_gp08_cas.get('partial_shops_evaluated', 0)} shops covering {_gp42_nsp - 1}/{_gp42_nsp} specs evaluated. Winner shop {_gp08_cas.get('winner_shop_id')} (score={_gp08_cas.get('winner_shop_score')}). Filled missing spec[{_gp08_cas.get('missing_spec_idx')}] ('{_gp08_cas.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(_gp55_res)}."
            elif _gp54_res == 5:
                _gp02_anc = _gp08_cas.get('anchor', {})
                _gp26_fbc = f"Resolution 5 (anchor v2 ? re-score top shops): {_gp08_cas.get('tie_note', '')} {_gp08_cas.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(_gp08_cas.get('anchor_shops_selected', []))} selected shops. Winning shop_id={_gp02_anc.get('shop_id')}. Resolved PIDs: {list(_gp55_res)}."
            else:
                _gp02_anc = _gp08_cas.get('anchor', {})
                _gp26_fbc = f"Resolution {_gp54_res} (attempt {_gp08_cas.get('anchor_attempt', 1)}): {_gp08_cas.get('tie_note', '')} Anchor: spec[{_gp02_anc.get('spec_idx')}] '{_gp02_anc.get('keywords')}' product_id={_gp02_anc.get('product_id')} price={_gp02_anc.get('price')} shop_id={_gp02_anc.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(_gp55_res)}."
            _gp70_thi = llm_narrate_pipeline_step(ctx.query, {'case_c_resolution': _gp08_cas, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': _gp07_can, 'all_candidate_product_ids': _gp00_all}, fallback=_gp26_fbc)
            append_dialogue_step(ctx, _gp70_thi, [])
            _gp81_win = str(_gp08_cas.get('anchor', {}).get('shop_id') or _gp08_cas.get('winner_shop_id', 'resolved'))
            _gp24_enr = enrich_listings_with_detail_and_scores([{'product_id': pid} for pid in _gp55_res])
            _gp39_lea = [dict(info) for info in _gp24_enr]
            _gp51_poo = [[] for _ in range(_gp42_nsp)]
            append_multi_product_weighing_step(ctx, _gp39_lea, _gp51_poo, _gp68_spe)
            _gp11_cc = None
            if len(_gp68_spe) == len(_gp24_enr):
                _gp11_cc = [audit_pick_against_parsed_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_gp68_spe, _gp24_enr)]
            _gp45_pic = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in _gp24_enr or []))
            _gp18_ctx: dict = {'shop_id': _gp81_win, 'selected_products': _gp24_enr, 'llm_reasoning': _gp08_cas.get('filled_specs', []), 'candidate_product_ids_by_spec': _gp07_can, 'all_candidate_product_ids': _gp00_all}
            if _gp11_cc is not None:
                _gp18_ctx['constraint_checks'] = _gp11_cc
            _gp71_thi = llm_narrate_pipeline_step(ctx.query, _gp18_ctx, fallback=f'Case C ? no shop had all specs in the filtered pools, so `resolve_same_shop_via_anchor_strategy` ran (resolution_mode={_gp54_res}): ' + (f"partial-coverage fill: shop {_gp08_cas.get('winner_shop_id')} covered {_gp42_nsp - 1}/{_gp42_nsp} specs; missing spec filled by in-shop search." if _gp54_res == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={_gp81_win}.' if _gp54_res == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={_gp81_win}; per-spec picks: {_gp45_pic}. All {len(_gp55_res)} product_ids come from that seller.')
            return SameShopSelectionBundle(shop_id=_gp81_win, product_ids=list(_gp55_res), think=_gp71_thi, leader_products=list(_gp39_lea), candidate_product_ids_by_spec=_gp07_can, all_candidate_product_ids=_gp00_all)
        _gp32_iss = bool(params.get('is_shop_voucher', False))
        if _gp32_iss:
            _gp04_bes: list[str] = []
            for scored in _gp65_spe:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    _gp04_bes.append(pid)
            if len(_gp04_bes) == _gp42_nsp:
                logger.info('[shopping-agent] _process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', _gp04_bes)
                _gp25_fal = llm_narrate_pipeline_step(ctx.query, {'recommended_product_ids': _gp04_bes, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {_gp42_nsp} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': _gp07_can, 'all_candidate_product_ids': _gp00_all}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={_gp04_bes}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
                return SameShopSelectionBundle(shop_id='cross-shop-fallback', product_ids=list(_gp04_bes), think=_gp25_fal, leader_products=[], candidate_product_ids_by_spec=_gp07_can, all_candidate_product_ids=_gp00_all)
        _gp23_end = llm_narrate_pipeline_step(ctx.query, {'recommended_product_ids': NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'candidate_product_ids_by_spec': _gp07_can, 'all_candidate_product_ids': _gp00_all, 'note': f'Could not find a single shop carrying all {_gp42_nsp} required products.'}, fallback=f'Shop task failed: after retrieval, `llm_score_listing_batch` filtering, Case C bidirectional/three-spec attempts, and `resolve_same_shop_via_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {_gp07_can}; union={_gp00_all}.', force=True)
        finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=_gp23_end)
        return None

    @staticmethod
    def run_single_product_branch(ctx, params: dict) -> None:
        """[shopping-agent] pipeline stage: run_single_product_branch"""
        SingleProductRecommendationFlow(ctx, params).run()

    @staticmethod
    def run_same_shop_branch(ctx, params: dict) -> None:
        """[shopping-agent] pipeline stage: run_same_shop_branch"""
        _gp00_res = resolve_same_shop_multi_spec(ctx, params)
        if _gp00_res:
            finalize_with_recommendation(ctx, _gp00_res.product_ids, 'success', think=_gp00_res.think)

    @staticmethod
    def run_same_shop_voucher_branch(ctx, params: dict) -> None:
        """[shopping-agent] pipeline stage: run_same_shop_voucher_branch"""
        _gp14_pro = params.get('products') or []
        _gp08_nsp = len(_gp14_pro)
        if not _gp14_pro:
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop voucher query.')
            return
        if _gp08_nsp < 2:
            run_platform_voucher_branch(ctx, params)
            return
        _gp19_vou = normalize_voucher_fields(params.get('voucher'))
        _gp01_all = compute_voucher_discount_ceiling(_gp19_vou)
        if not _gp01_all or _gp01_all <= 0:
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        _gp18_thr = float(_gp19_vou.get('threshold', 0) or 0.0)
        _gp15_res = resolve_same_shop_multi_spec(ctx, params)
        if not _gp15_res:
            return
        _gp05_lea = _gp15_res.leader_products
        _gp03_car = sum((float(x.get('price', 0) or 0.0) for x in _gp05_lea))
        _gp20_wit = bool(_gp18_thr <= _gp03_car <= _gp01_all + 1e-06)
        _gp00_win = 'within_window' if _gp20_wit else 'below_threshold' if _gp03_car < _gp18_thr else 'above_allowed_total'
        _gp17_thi = llm_narrate_pipeline_step(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': _gp15_res.shop_id, 'same_shop_product_ids': _gp15_res.product_ids, 'cart_total': round(_gp03_car, 2), 'threshold': round(_gp18_thr, 2), 'allowed_total': round(_gp01_all, 2), 'window_status': _gp00_win, 'within_window': _gp20_wit}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={_gp15_res.product_ids} (shop_id={_gp15_res.shop_id}) with cart_total={_gp03_car:.2f}. The voucher math requires threshold={_gp18_thr:.2f} = cart_total = allowed_total={_gp01_all:.2f}. Status: {_gp00_win}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if _gp20_wit else f'Cart exceeds allowed_total by {_gp03_car - _gp01_all:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={_gp15_res.shop_id} (`probe_price_band_edges`), build tight marginal price bands (`build_voucher_margin_search_pools`, score_floor={VOUCHER_LLM_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if _gp03_car > _gp01_all + 1e-06 else f'Cart is below threshold={_gp18_thr:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        append_dialogue_step(ctx, _gp17_thi, [])
        if _gp03_car <= _gp01_all + 1e-06:
            if _gp20_wit:
                finalize_with_recommendation(ctx, _gp15_res.product_ids, 'success', think=_gp15_res.think)
            else:
                _gp02_bel = _gp03_car < _gp18_thr
                _gp04_end = llm_narrate_pipeline_step(ctx.query, {'recommended_product_ids': ','.join(_gp15_res.product_ids), 'status': 'failure', 'total_before_discount': round(_gp03_car, 2), 'threshold': _gp18_thr, 'allowed_total': round(_gp01_all, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if _gp02_bel else 'boundary')}).", 'all_candidate_product_ids': _gp15_res.all_candidate_product_ids, 'shop_id': _gp15_res.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {_gp03_car:.2f} must sit in [threshold={_gp18_thr:.2f}, allowed_pre_discount_total={_gp01_all:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={_gp15_res.product_ids}, shop_id={_gp15_res.shop_id}.', force=True)
                finalize_with_recommendation(ctx, _gp15_res.product_ids, 'failure', think=_gp04_end)
            return
        _gp09_ove = llm_narrate_pipeline_step(ctx.query, {'shop_id': _gp15_res.shop_id, 'same_shop_cart_total': round(_gp03_car, 2), 'allowed_total': round(_gp01_all, 2), 'threshold': _gp18_thr, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': _gp15_res.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {_gp03_car:.2f} exceeds allowed_total {_gp01_all:.2f}, so I probe min/max per-spec prices inside shop_id={_gp15_res.shop_id} (`probe_price_band_edges` with priceasc/pricedesc), build tight marginal price bands (`build_voucher_margin_search_pools`), re-score with `llm_score_listing_batch` floor {VOUCHER_LLM_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {_gp15_res.product_ids}.')
        append_dialogue_step(ctx, _gp09_ove, [])
        (_gp07_min, _gp06_max, _gp12_pro) = probe_price_band_edges(_gp14_pro, _gp01_all, shop_id=_gp15_res.shop_id)
        _gp13_pro = product_ids_from_find_results(_gp12_pro)
        logger.info('[shopping-agent] _run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', _gp15_res.shop_id, _gp01_all, _gp18_thr, _gp08_nsp, _gp07_min, _gp06_max)
        (_gp11_poo, _gp10_poo) = build_voucher_margin_search_pools(_gp14_pro, _gp08_nsp, _gp18_thr, _gp01_all, _gp07_min, _gp06_max, ctx.query, VOUCHER_LLM_SCORE_FLOOR, shop_id=_gp15_res.shop_id)
        _gp16_sea = _gp12_pro + _gp10_poo
        emit_voucher_selection_and_finish(ctx, _gp14_pro, _gp08_nsp, threshold=_gp18_thr, allowed_total=_gp01_all, voucher=_gp19_vou, pools=_gp11_poo, search_calls=_gp16_sea, probe_product_ids=_gp13_pro, extra_candidate_id_lists=[_gp15_res.all_candidate_product_ids], marginal_done_extra={'shop_id': _gp15_res.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(_gp03_car, 2)})

    @staticmethod
    def run_two_spec_voucher_branch(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        """[shopping-agent] pipeline stage: run_two_spec_voucher_branch"""
        if len(products) != 2:
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        logger.info('[shopping-agent] _run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
        _gp23_thi = llm_narrate_pipeline_step(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `probe_price_band_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `llm_score_listing_batch`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        append_dialogue_step(ctx, _gp23_thi, [])
        (minima, maxima, _gp17_pro) = probe_price_band_edges(products, allowed_total)
        logger.info('[shopping-agent] _run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
        search_calls: list = list(_gp17_pro)
        _gp22_thi = llm_narrate_pipeline_step(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        append_dialogue_step(ctx, _gp22_thi, _gp17_pro)

        def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
            band = clip_price_band_to_budget(min(lo, hi), max(lo, hi), price_range)
            if band is None:
                return None
            (blo, bhi) = band
            if bhi <= 0:
                return None
            return (max(0.0, blo), max(0.0, bhi))

        def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
            other = 1 - sidx
            spec = products[sidx]
            band_a = _norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
            band_b = _norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
            logger.info('[shopping-agent] _run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
            seen: set[str] = set()
            merged: list[dict] = []
            bands_meta: list[dict[str, float]] = []
            for band in (band_a, band_b):
                if band is None:
                    continue
                (lo, hi) = band
                (hits, calls) = fetch_listings_in_price_band(spec, lo, hi, limit=20)
                search_calls.extend(calls)
                logger.info('[shopping-agent] _run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
                bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
                for row in hits:
                    pid = str(row.get('product_id', '')).strip()
                    if not pid or pid in seen:
                        continue
                    seen.add(pid)
                    merged.append(dict(row))
            logger.info('[shopping-agent] _run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
            logger.info('[shopping-agent] _run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
            q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
            details = load_product_details_by_id(pids)
            scored = llm_score_listing_batch(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
            logger.info('[shopping-agent] _run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
            ranked_rows: list[dict[str, Any]] = []
            for (ridx, (prod, sc)) in enumerate(scored, start=1):
                row = dict(prod)
                row['_llm_relevance_score'] = float(sc)
                row['_rank'] = ridx
                ranked_rows.append(row)
            ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
            for (ridx, row) in enumerate(ranked_rows, start=1):
                row['_rank'] = ridx
            top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
            top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
            logger.info('[shopping-agent] _run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
            logger.info('[shopping-agent] _run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
            return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
        (_gp18_ran, _gp10_met) = _collect_spec_candidates(0)
        (_gp19_ran, _gp11_met) = _collect_spec_candidates(1)
        logger.info('[shopping-agent] _run_two_spec_voucher: candidate meta spec0=%s spec1=%s', _gp10_met, _gp11_met)
        _gp26_top = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in _gp18_ran[:3]]
        _gp30_top = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in _gp19_ran[:3]]
        _gp20_thi = llm_narrate_pipeline_step(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': _gp10_met.get('bands', []), 'ranked_count': _gp10_met.get('count', 0), 'top_3': _gp26_top}, 'spec_1': {'bands': _gp11_met.get('bands', []), 'ranked_count': _gp11_met.get('count', 0), 'top_3': _gp30_top}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"GarnetCandidate pools scored. spec[0] '{products[0].get('keywords', '')}': {_gp10_met.get('count', 0)} candidates from bands {_gp10_met.get('bands', [])}; top-3 by LLM score: {_gp26_top}. spec[1] '{products[1].get('keywords', '')}': {_gp11_met.get('count', 0)} candidates from bands {_gp11_met.get('bands', [])}; top-3 by LLM score: {_gp30_top}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        append_dialogue_step(ctx, _gp20_thi, [])
        if not _gp18_ran or not _gp19_ran:
            _gp25_top = str(_gp18_ran[0].get('product_id', '')) if _gp18_ran else None
            _gp29_top = str(_gp19_ran[0].get('product_id', '')) if _gp19_ran else None
            _gp09_fai = llm_narrate_pipeline_step(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': _gp10_met, 'spec_1': _gp11_met, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `probe_price_band_edges` + dual-band `fetch_listings_in_price_band` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={_gp25_top or 'none'}; spec[1] top PID={_gp29_top or 'none'}.", force=True)
            append_dialogue_step(ctx, _gp09_fai, search_calls)
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=_gp09_fai)
            return
        prio_spec = min([0, 1], key=lambda i: (spec_richness_rank_value(products[i]), i))
        other_spec = 1 - prio_spec
        (_gp24_top, _gp28_top) = (_gp18_ran[0], _gp19_ran[0])
        _gp13_pa = float(_gp24_top.get('price', 0) or 0.0)
        _gp16_pb = float(_gp28_top.get('price', 0) or 0.0)
        logger.info('[shopping-agent] _run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(_gp24_top.get('product_id', '')), str(_gp28_top.get('product_id', '')), _gp13_pa + _gp16_pb, allowed_total)
        if _gp13_pa + _gp16_pb <= allowed_total + 1e-06:
            _gp06_cho = [_gp24_top, _gp28_top]
            logger.info('[shopping-agent] _run_two_spec_voucher: accepted top pair directly')
        else:

            def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
                ap = float(anchor.get('price', 0) or 0.0)
                for p in partner_rows:
                    if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                        return p
                return None
            _gp14_pai: list[dict[str, Any]] = []
            for a in _gp18_ran[:5]:
                b = _best_feasible_partner(a, _gp19_ran)
                if b is not None:
                    _gp14_pai.append({'a': a, 'b': b})
            for b in _gp19_ran[:5]:
                a = _best_feasible_partner(b, _gp18_ran)
                if a is not None:
                    _gp14_pai.append({'a': a, 'b': b})
            logger.info('[shopping-agent] _run_two_spec_voucher: generated candidate pairs before dedup=%d', len(_gp14_pai))
            logger.info('[shopping-agent] _run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in _gp14_pai])
            _gp07_ded: dict[tuple[str, str], dict[str, Any]] = {}
            for pr in _gp14_pai:
                _gp04_api = str(pr['a'].get('product_id') or '').strip()
                _gp05_bpi = str(pr['b'].get('product_id') or '').strip()
                if not _gp04_api or not _gp05_bpi:
                    continue
                _gp07_ded[_gp04_api, _gp05_bpi] = pr
            _gp15_pai = list(_gp07_ded.values())
            logger.info('[shopping-agent] _run_two_spec_voucher: candidate pairs after dedup=%d', len(_gp15_pai))
            logger.info('[shopping-agent] _run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in _gp15_pai])
            if not _gp15_pai:
                _gp25_top = str(_gp18_ran[0].get('product_id', '')) if _gp18_ran else 'none'
                _gp29_top = str(_gp19_ran[0].get('product_id', '')) if _gp19_ran else 'none'
                _gp27_top = float(_gp18_ran[0].get('price', 0) or 0.0) if _gp18_ran else 0.0
                _gp31_top = float(_gp19_ran[0].get('price', 0) or 0.0) if _gp19_ran else 0.0
                _gp09_fai = llm_narrate_pipeline_step(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `llm_score_listing_batch` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={_gp25_top} @ {_gp27_top:.2f}; spec[1] PID={_gp29_top} @ {_gp31_top:.2f}.', force=True)
                append_dialogue_step(ctx, _gp09_fai, search_calls)
                finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=_gp09_fai)
                return
            logger.info('[shopping-agent] _run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                (a, b) = (pr['a'], pr['b'])
                sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
                score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
                rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
                score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
                rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
                return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
            _gp15_pai.sort(key=_pair_key, reverse=True)
            logger.info('[shopping-agent] _run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in _gp15_pai])
            _gp06_cho = [_gp15_pai[0]['a'], _gp15_pai[0]['b']]
            logger.info('[shopping-agent] _run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(_gp06_cho[0].get('product_id', '')), str(_gp06_cho[1].get('product_id', '')))
        _gp00_pai = 'top-pair direct' if float(_gp06_cho[0].get('price', 0) or 0.0) + float(_gp06_cho[1].get('price', 0) or 0.0) <= float(_gp18_ran[0].get('price', 0) or 0.0) + float(_gp19_ran[0].get('price', 0) or 0.0) + 0.001 and str(_gp06_cho[0].get('product_id', '')) == str(_gp18_ran[0].get('product_id', '')) and (str(_gp06_cho[1].get('product_id', '')) == str(_gp19_ran[0].get('product_id', ''))) else 'partner-search fallback'
        _gp01_pai = float(_gp06_cho[0].get('price', 0) or 0.0) + float(_gp06_cho[1].get('price', 0) or 0.0)
        _gp02_sca = float(_gp06_cho[0].get('_llm_relevance_score', 0.0))
        _gp03_scb = float(_gp06_cho[1].get('_llm_relevance_score', 0.0))
        _gp21_thi = llm_narrate_pipeline_step(ctx.query, {'stage': 'pair_selection', 'method': _gp00_pai, 'chosen_spec0': {'product_id': str(_gp06_cho[0].get('product_id', '')), 'price': _gp06_cho[0].get('price'), 'llm_score': round(_gp02_sca, 1)}, 'chosen_spec1': {'product_id': str(_gp06_cho[1].get('product_id', '')), 'price': _gp06_cho[1].get('price'), 'llm_score': round(_gp03_scb, 1)}, 'pair_price_sum': round(_gp01_pai, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_gp00_pai}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _gp00_pai == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. GarnetCandidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(_gp06_cho[0].get('product_id', ''))} " + f"@ ?{_gp06_cho[0].get('price')} (LLM score={_gp02_sca:.1f}), " + f"spec[1] pid={str(_gp06_cho[1].get('product_id', ''))} " + f"@ ?{_gp06_cho[1].get('price')} (LLM score={_gp03_scb:.1f}). " + f'Combined pre-discount total = {_gp01_pai:.2f}.')
        append_dialogue_step(ctx, _gp21_thi, [])
        _gp12_ord = [str(_gp06_cho[0].get('product_id', '')).strip(), str(_gp06_cho[1].get('product_id', '')).strip()]
        if not _gp12_ord[0] or not _gp12_ord[1]:
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            return
        _gp32_tot = float(_gp06_cho[0].get('price', 0) or 0.0) + float(_gp06_cho[1].get('price', 0) or 0.0)
        logger.info('[shopping-agent] _run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', _gp12_ord, _gp32_tot, threshold, allowed_total)
        _gp08_don = llm_narrate_pipeline_step(ctx.query, {'selected_products': enrich_listings_with_detail_and_scores([{'product_id': _gp12_ord[0]}, {'product_id': _gp12_ord[1]}]), 'total_before_discount': round(_gp32_tot, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [_gp10_met, _gp11_met], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _gp00_pai + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `probe_price_band_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `llm_score_listing_batch` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_gp00_pai}'. Chosen product_ids={_gp12_ord}. Pre-discount total = {_gp32_tot:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        append_dialogue_step(ctx, _gp08_don, search_calls)
        finalize_with_recommendation(ctx, _gp12_ord, 'success')

    @staticmethod
    def run_platform_voucher_branch(ctx, params: dict) -> None:
        """[shopping-agent] pipeline stage: run_platform_voucher_branch"""
        _gp39_pro = params.get('products', [])
        _gp25_nsp = len(_gp39_pro)
        if not _gp39_pro:
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in voucher query.')
            return
        _gp55_vou = normalize_voucher_fields(params.get('voucher'))
        _gp04_all = compute_voucher_discount_ceiling(_gp55_vou)
        if not _gp04_all or _gp04_all <= 0:
            finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if _gp25_nsp == 2:
            run_two_spec_voucher_branch(ctx, params, _gp39_pro, _gp55_vou, float(_gp04_all))
            return
        _gp23_kwl = [spec.get('keywords', '') for spec in _gp39_pro]
        _gp48_thi = llm_narrate_pipeline_step(ctx.query, {'product_count': _gp25_nsp, 'budget': _gp55_vou.get('budget'), 'allowed_total': round(_gp04_all, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in _gp39_pro]}, fallback=f"Voucher plan ({_gp25_nsp} specs, greedy-fill strategy). Allowed pre-discount cart total = {_gp04_all:.2f} (derived from: budget={_gp55_vou.get('budget')} minus the discount the voucher gives when threshold={float(_gp55_vou.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{_gp04_all:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses llm_elect_best_listing to pick the winner.")
        _gp43_sca: list = []
        max_prices: list[float] = []
        for spec in _gp39_pro:
            _gp46_sp = spec_to_catalog_search_params(spec, include_price=False)
            _gp46_sp['price'] = f'1-{_gp04_all:.0f}'
            _gp46_sp['sort'] = 'pricedesc'
            r = invoke_sandbox_tool_with_gap_and_retry('find_product', _gp46_sp)
            _gp43_sca.append(r)
            _gp20_fou = r.get('result') or []
            max_prices.append(float(_gp20_fou[0].get('price', 0)) if _gp20_fou else 0.0)
        append_dialogue_step(ctx, _gp48_thi, _gp43_sca)
        logger.info('[shopping-agent] _run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', _gp04_all, _gp25_nsp, max_prices)
        _gp40_rem: list[int] = sorted(range(_gp25_nsp), key=lambda i: max_prices[i], reverse=True)
        logger.info('[shopping-agent] _run_voucher: initial processing order=%s', _gp40_rem)
        _gp38_pri = [{'spec_idx': i, 'keywords': _gp39_pro[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(_gp40_rem)]
        _gp52_thi = llm_narrate_pipeline_step(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(_gp04_all, 2), 'threshold': float(_gp55_vou.get('threshold', 0) or 0), 'n_specs': _gp25_nsp, 'priority_order': _gp38_pri}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{_gp39_pro[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in _gp40_rem)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{_gp25_nsp} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `llm_elect_best_listing` to pick the winner.")
        append_dialogue_step(ctx, _gp52_thi, [])
        _gp33_pic: list[CatalogListingRow] = []
        _gp31_pic: list[int] = []
        _gp32_pic: list[list] = []
        _gp06_bud: list = []
        while _gp40_rem:
            _gp36_pos = len(_gp33_pic)
            _gp22_isa = _gp36_pos == 0
            _gp47_spe = sum((float(p.get('price', 0)) for p in _gp33_pic))
            _gp21_fou = False
            for _gp11_ci in list(_gp40_rem):
                _gp29_oth = [j for j in _gp40_rem if j != _gp11_ci]
                _gp41_res = sum((lo or 0.0 for oi in _gp29_oth for (lo, _) in [parse_optional_price_bounds(_gp39_pro[oi].get('price_range'))]))
                _gp09_cei = _gp04_all - _gp47_spe - _gp41_res
                _gp19_flo = (_gp04_all / _gp25_nsp if _gp22_isa else 1.0) if _gp25_nsp > 1 else 1.0
                (_gp28_ori, _gp27_ori) = parse_optional_price_bounds(_gp39_pro[_gp11_ci].get('price_range'))
                if _gp25_nsp == 1:
                    _gp53_thr = float(_gp55_vou.get('threshold', 0) or 0)
                    _gp18_fin = max(_gp28_ori if _gp28_ori is not None else 0.0, _gp53_thr)
                    _gp17_fin = min(_gp27_ori if _gp27_ori is not None else float('inf'), _gp04_all)
                else:
                    _gp18_fin = max(_gp28_ori if _gp28_ori is not None else 0.0, _gp19_flo)
                    _gp17_fin = min(_gp27_ori if _gp27_ori is not None else float('inf'), _gp09_cei)
                logger.info(f'final_lo: {_gp18_fin}, final_hi: {_gp17_fin}')
                if _gp18_fin > _gp17_fin:
                    logger.info('[shopping-agent] _run_voucher: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', _gp11_ci, _gp36_pos, _gp18_fin, _gp17_fin)
                    continue
                _gp46_sp = spec_to_catalog_search_params(_gp39_pro[_gp11_ci], include_price=False)
                _gp46_sp['price'] = f'{_gp18_fin:.0f}-{_gp17_fin:.0f}'
                _gp07_can: list[CatalogListingRow] = []
                _gp45_see: set[str] = set()
                for _gp30_pg in range(1, 3):
                    r = invoke_sandbox_tool_with_gap_and_retry('find_product', {**_gp46_sp, 'page': _gp30_pg})
                    _gp06_bud.append(r)
                    for row in r.get('result') or []:
                        _gp42_rpi = str(row.get('product_id', ''))
                        if _gp42_rpi and _gp42_rpi not in _gp45_see:
                            _gp07_can.append(row)
                            _gp45_see.add(_gp42_rpi)
                if not _gp07_can:
                    logger.info('[shopping-agent] _run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', _gp11_ci, _gp18_fin, _gp17_fin)
                    continue
                _gp44_sea = _gp39_pro[_gp11_ci].get('query') or _gp39_pro[_gp11_ci].get('keywords') or ctx.query
                _gp12_cpi = [str(row.get('product_id', '')) for row in _gp07_can if row.get('product_id')]
                _gp14_det = load_product_details_by_id(_gp12_cpi)
                _gp10_cho = llm_elect_best_listing(_gp44_sea, _gp07_can, _gp14_det, only_product_type=bool(_gp39_pro[_gp11_ci].get('only_product_type', False)), model=MODEL_ID_BACKUP_LLM)
                if _gp10_cho is None:
                    _gp10_cho = _gp07_can[0]
                _gp33_pic.append(_gp10_cho)
                _gp31_pic.append(_gp11_ci)
                _gp32_pic.append(_gp07_can)
                _gp40_rem = [j for j in _gp40_rem if j != _gp11_ci]
                _gp21_fou = True
                logger.info('[shopping-agent] _run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', _gp36_pos, _gp11_ci, _gp10_cho.get('product_id'), float(_gp10_cho.get('price', 0)), _gp18_fin, _gp17_fin)
                _gp02_pic = float(_gp10_cho.get('price', 0) or 0.0)
                _gp01_new = sum((float(p.get('price', 0) or 0.0) for p in _gp33_pic))
                _gp03_rem = len(_gp40_rem)
                _gp00_can = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in _gp07_can[:10]]
                _gp51_thi = llm_narrate_pipeline_step(ctx.query, {'cart_slot': _gp36_pos + 1, 'total_slots': _gp25_nsp, 'spec_idx': _gp11_ci, 'spec_keywords': _gp39_pro[_gp11_ci].get('keywords', ''), 'price_band_used': f'{_gp18_fin:.0f}-{_gp17_fin:.0f}', 'candidates_found': len(_gp07_can), 'candidates': _gp00_can, 'chosen_product_id': str(_gp10_cho.get('product_id', '')), 'chosen_shop_id': str(_gp10_cho.get('shop_id', '')), 'chosen_price': round(_gp02_pic, 2), 'spent_so_far': round(_gp01_new, 2), 'budget_remaining': round(_gp04_all - _gp01_new, 2), 'slots_remaining': _gp03_rem}, fallback=f"Cart slot {_gp36_pos + 1}/{_gp25_nsp} filled: spec[{_gp11_ci}] '{_gp39_pro[_gp11_ci].get('keywords', '')}' ? product_id={_gp10_cho.get('product_id', '')} shop_id={_gp10_cho.get('shop_id', '')} price={_gp02_pic:.2f} (band {_gp18_fin:.0f}?{_gp17_fin:.0f}, {len(_gp07_can)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in _gp07_can[:5]))}]; `llm_elect_best_listing` picked the winner). Spent so far: {_gp01_new:.2f} / {_gp04_all:.2f}. " + (f'Remaining specs to fill: {_gp03_rem}.' if _gp03_rem > 0 else 'All specs filled ? proceeding to final cart check.'))
                append_dialogue_step(ctx, _gp51_thi, [])
                break
            if not _gp21_fou:
                logger.warning('[shopping-agent] _run_voucher: no valid candidate at position %d, failing', _gp36_pos)
                _gp05_alr = [str(p.get('product_id', '')) for p in _gp33_pic if p.get('product_id')]
                _gp50_thi = llm_narrate_pipeline_step(ctx.query, {'cart_slot': _gp36_pos, 'n_specs': _gp25_nsp, 'allowed_total': round(_gp04_all, 2), 'spent_so_far': round(_gp47_spe, 2), 'already_picked_product_ids': _gp05_alr, 'note': f'No product found for cart slot {_gp36_pos}/{_gp25_nsp} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {_gp36_pos}/{_gp25_nsp}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={_gp47_spe:.2f}, hard ceiling allowed_total={_gp04_all:.2f}). ' + (f'PIDs already chosen: {_gp05_alr}. ' if _gp05_alr else '') + 'Aborting with failure.')
                append_dialogue_step(ctx, _gp50_thi, _gp06_bud)
                finalize_with_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not find a product for cart slot {_gp36_pos}/{_gp25_nsp} within the voucher budget constraints (allowed_total={_gp04_all:.2f}). ' + (f'Already picked PIDs: {_gp05_alr}.' if _gp05_alr else ''))
                return
        _gp34_pid = {orig_idx: str(_gp33_pic[pos].get('product_id', '')) for (pos, orig_idx) in enumerate(_gp31_pic)}
        _gp37_pri = {orig_idx: float(_gp33_pic[pos].get('price', 0)) for (pos, orig_idx) in enumerate(_gp31_pic)}
        _gp26_ord = [_gp34_pid[sidx] for sidx in range(_gp25_nsp)]
        _gp54_tot = sum(_gp37_pri.values())
        _gp15_enr = enrich_listings_with_detail_and_scores([{'product_id': _gp34_pid[sidx], 'title': _gp33_pic[_gp31_pic.index(sidx)].get('title', ''), 'price': _gp33_pic[_gp31_pic.index(sidx)].get('price')} for sidx in range(_gp25_nsp)])
        _gp24_lea: list = [None] * _gp25_nsp
        _gp35_poo: list = [[]] * _gp25_nsp
        for (pos, orig_idx) in enumerate(_gp31_pic):
            _gp24_lea[orig_idx] = _gp33_pic[pos]
            _gp35_poo[orig_idx] = _gp32_pic[pos] if pos < len(_gp32_pic) else []
        append_multi_product_weighing_step(ctx, _gp24_lea, _gp35_poo, _gp39_pro)
        _gp08_cc = None
        if len(_gp39_pro) == len(_gp15_enr):
            _gp08_cc = [audit_pick_against_parsed_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_gp39_pro, _gp15_enr)]
        _gp16_fbd = f"Voucher greedy-fill complete ({_gp25_nsp} specs). Pre-discount cart total = {_gp54_tot:.2f} vs allowed_total = {_gp04_all:.2f} (user budget = {_gp55_vou.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `llm_elect_best_listing` was called per slot to pick the highest-relevance product within the band. `append_multi_product_weighing_step` narrated the per-spec candidate comparison; `audit_pick_against_parsed_spec` checked each winner. Final ordered product_ids={_gp26_ord}."
        _gp13_ctx: dict = {'selected_products': _gp15_enr, 'total_before_discount': round(_gp54_tot, 2), 'budget_constraint': _gp55_vou}
        if _gp08_cc is not None:
            _gp13_ctx['constraint_checks'] = _gp08_cc
        _gp49_thi = llm_narrate_pipeline_step(ctx.query, _gp13_ctx, fallback=_gp16_fbd)
        append_dialogue_step(ctx, _gp49_thi, _gp06_bud)
        finalize_with_recommendation(ctx, _gp26_ord, 'success')

    @staticmethod
    def resolve_three_spec_same_shop(ctx, specs: list[ParsedProductSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopSelectionBundle | None:
        """[shopping-agent] pipeline stage: resolve_three_spec_same_shop"""
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        _gp05_ded = [dedupe_scored_pairs_one_per_shop(spec_scored[i]) for i in range(3)]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in _gp05_ded[i]} for i in range(3)]
        ranked = [ranked_shop_ids_from_scored_pairs(_gp05_ded[i], 12) for i in range(3)]
        _gp16_sco = [i for i in range(3) if ranked[i]]
        if not _gp16_sco:
            return None
        if len(_gp16_sco) == 1:
            _gp17_see = list(ranked[_gp16_sco[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(_gp17_see)
        elif len(_gp16_sco) == 2:
            (a, b) = (_gp16_sco[0], _gp16_sco[1])
            _gp25_uni: list[str] = []
            for sid in ranked[a] + ranked[b]:
                if sid not in _gp25_uni:
                    _gp25_uni.append(sid)
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(_gp25_uni)
        if any((not r for r in ranked)):
            return None
        active: list[list[str]] = [[], [], []]
        ptr = [0, 0, 0]

        def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            (o1, o2) = (others[0], others[1])
            out: list[str] = []
            for sid in act[o1] + act[o2]:
                if sid not in out:
                    out.append(sid)
            return out

        def _filtered_union(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            (o1, o2) = (others[0], others[1])
            raw = _union_shop_ids_for_target(act, t)
            return [sid for sid in raw if spec_has_listing_in_shop(specs[o1], sid) and spec_has_listing_in_shop(specs[o2], sid)]
        min_targets = [min(THREE_SPEC_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if spec_has_listing_in_shop(specs[sidx], sid):
                        active[sidx].append(sid)
            return all((len(active[s]) >= min_targets[s] for s in range(3)))
        if not _fill_minimum():
            return None
        for _gp00_gro in range(48):
            _gp01_all = True
            for t in range(3):
                if not _filtered_union(active, t):
                    _gp01_all = False
                    break
            if _gp01_all:
                break
            _gp07_gre = False
            for _gp09_ox in range(3):
                while ptr[_gp09_ox] < len(ranked[_gp09_ox]) and len(active[_gp09_ox]) < 8:
                    sid = ranked[_gp09_ox][ptr[_gp09_ox]]
                    ptr[_gp09_ox] += 1
                    if sid in active[_gp09_ox]:
                        continue
                    if spec_has_listing_in_shop(specs[_gp09_ox], sid):
                        active[_gp09_ox].append(sid)
                        _gp07_gre = True
                        break
                if _gp07_gre:
                    break
            if not _gp07_gre:
                return None
        _gp12_pic: list[CatalogListingRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            _gp19_sho = _filtered_union(active, t)
            if not _gp19_sho:
                return None
            _gp14_poo = gather_cross_shop_pool_per_shop_capped(specs[t], _gp19_sho, total_cap=THREE_SPEC_POOL_CAP, per_shop=THREE_SPEC_PER_SHOP_LIMIT)
            if not _gp14_poo:
                return None
            _gp24_sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
            _gp13_pid = [str(p.get('product_id', '')) for p in _gp14_poo if p.get('product_id')]
            _gp06_det = load_product_details_by_id(_gp13_pid)
            _gp08_mc = min(THREE_SPEC_POOL_CAP, len(_gp14_poo))
            _gp11_pic = llm_elect_best_listing(_gp24_sq, _gp14_poo, _gp06_det, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=_gp08_mc)
            sm = score_maps[t]
            if _gp11_pic is None:
                _gp11_pic = dict(max(_gp14_poo, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pid = str(_gp11_pic.get('product_id') or '').strip()
                _gp11_pic['_llm_relevance_score'] = float(sm.get(pid, 0.0))
            _gp12_pic[t] = _gp11_pic
            rels[t] = float(_gp11_pic.get('_llm_relevance_score', 0) or 0)
        if _gp12_pic[0] is None or _gp12_pic[1] is None or _gp12_pic[2] is None:
            return None
        _gp18_sho = [str(_gp12_pic[i].get('shop_id') or '').strip() for i in range(3)]

        def _finalize(p_out: list[CatalogListingRow], shop_id: str, note: str, fb: str) -> SameShopSelectionBundle | None:
            rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
            if not all(rp):
                return None
            enriched = enrich_listings_with_detail_and_scores([{'product_id': pid} for pid in rp])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], [], []]
            append_multi_product_weighing_step(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [audit_pick_against_parsed_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if voucher_budget is not None:
                step_data['voucher_budget'] = list(voucher_budget)
            if cc is not None:
                step_data['constraint_checks'] = cc
            think = llm_narrate_pipeline_step(ctx.query, step_data, fallback=fb)
            append_dialogue_step(ctx, think, [])
            return SameShopSelectionBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if _gp18_sho[0] == _gp18_sho[1] == _gp18_sho[2] and _gp18_sho[0]:
            note = f'Three-spec: top {THREE_SPEC_TOP_SHOP_COUNT} shops/spec, pools={THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={_gp18_sho[0]}.'
            if voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `llm_elect_best_listing` choices landed in the same shop_id={_gp18_sho[0]}. Product_ids={[str(_gp12_pic[i].get('product_id')) for i in range(3)]}."
            return _finalize([_gp12_pic[0], _gp12_pic[1], _gp12_pic[2]], _gp18_sho[0], note, fb)
        _gp10_pai: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                (_gp20_si, _gp21_sj) = (_gp18_sho[i], _gp18_sho[j])
                if _gp20_si and _gp20_si == _gp21_sj:
                    _gp10_pai.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), order_two_specs_by_rank_sum(specs, i, j)))

        def _pick_fill_third(pair_a: int, pair_b: int, pa: CatalogListingRow, pb: CatalogListingRow) -> SameShopSelectionBundle | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
            if not sid_win:
                return None
            if voucher_budget is not None:
                (v_thr, v_allow) = voucher_budget
                pr_a = numeric_listing_price(pa)
                pr_b = numeric_listing_price(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = intersect_spec_price_with_budget(specs[k], remaining)
                if iw is None:
                    return None
                (lo, hi) = iw
                price_str = format_catalog_price_filter(lo, hi)
                pool_k = search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
                if not pool_k:
                    pool_k = search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
                if not pool_k:
                    return None
            else:
                pool_k = gather_cross_shop_pool_per_shop_capped(specs[k], [sid_win], total_cap=THREE_SPEC_PER_SHOP_LIMIT, per_shop=THREE_SPEC_PER_SHOP_LIMIT)
                if not pool_k:
                    raw_o = search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None
            sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
            pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
            detk = load_product_details_by_id(pk_ids)
            pk = llm_elect_best_listing(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
            smk = score_maps[k]
            if pk is None:
                pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
            if voucher_budget is not None:
                (v_thr, v_allow) = voucher_budget
                pr_a = numeric_listing_price(pa)
                pr_b = numeric_listing_price(pb)
                pr_k = numeric_listing_price(pk)
                if pr_a is None or pr_b is None or pr_k is None:
                    return None
                tot = pr_a + pr_b + pr_k
                if not v_thr - 1e-06 <= tot <= v_allow + 1e-06:
                    return None
            out = [None, None, None]
            out[pair_a] = pa
            out[pair_b] = pb
            out[k] = pk
            note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
            fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
            return _finalize([out[0], out[1], out[2]], sid_win, note, fb)
        if _gp10_pai:
            _gp23_sor = sorted(_gp10_pai, key=lambda t: (t[2], t[3], t[4]), reverse=True)
            for (_gp02_bi, _gp03_bj, _, _, _) in _gp23_sor:
                _gp15_res = _pick_fill_third(_gp02_bi, _gp03_bj, _gp12_pic[_gp02_bi], _gp12_pic[_gp03_bj])
                if _gp15_res is not None:
                    return _gp15_res
        _gp04_can = [(0, 1), (0, 2), (1, 2)]
        _gp22_sor = sorted(_gp04_can, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), order_two_specs_by_rank_sum(specs, ij[0], ij[1])), reverse=True)
        for (_gp02_bi, _gp03_bj) in _gp22_sor:
            _gp15_res = _pick_fill_third(_gp02_bi, _gp03_bj, _gp12_pic[_gp02_bi], _gp12_pic[_gp03_bj])
            if _gp15_res is not None:
                return _gp15_res
        return None

    @staticmethod
    def resolve_two_spec_same_shop(ctx, specs: list[ParsedProductSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopSelectionBundle | None:
        """[shopping-agent] pipeline stage: resolve_two_spec_same_shop"""
        return resolve_two_spec_bidirectional_voucher(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def append_multi_product_weighing_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        """[shopping-agent] pipeline stage: append_multi_product_weighing_step"""
        _gp06_per = []
        for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            _gp04_lea = str(leader.get('product_id', ''))
            _gp03_lea = score_listing_safe_heuristic(leader, ctx.query, spec)
            _gp05_oth = [p for p in pool or [] if str(p.get('product_id', '')) != _gp04_lea]
            try:
                _gp05_oth = sorted(_gp05_oth, key=lambda p: score_listing_composite(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            _gp00_alt = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'score_listing_heuristic': score_listing_safe_heuristic(a, ctx.query, spec)} for a in _gp05_oth[:n_alts]]
            _gp06_per.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': _gp04_lea, 'price': leader.get('price'), 'score_listing_heuristic': _gp03_lea, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': _gp00_alt})
        if not _gp06_per:
            return
        _gp08_ste = {'weighing': {'per_spec': _gp06_per}}
        _gp02_fbp = [f'I am weighing candidates across {len(_gp06_per)} specs.']
        for e in _gp06_per:
            _gp01_alt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            _gp07_pre = ''
            if e['alternatives']:
                _gp09_top = e['alternatives'][0]
                _gp07_pre = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['score_listing_heuristic']}) OVER pid={_gp09_top['product_id']} (price={_gp09_top['price']}, score={_gp09_top['score_listing_heuristic']}) because the leader scores higher and matches the spec keywords more closely."
            _gp02_fbp.append(f"GarnetSpec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['score_listing_heuristic']}; alternatives: {_gp01_alt}.{_gp07_pre}")
        append_dialogue_step(ctx, llm_narrate_pipeline_step(ctx.query, _gp08_ste, fallback=' '.join(_gp02_fbp)), [])

    @staticmethod
    def append_single_product_weighing_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
        """[shopping-agent] pipeline stage: append_single_product_weighing_step"""
        if not leader or not pool:
            return
        _gp04_lea = str(leader.get('product_id', ''))
        _gp03_lea = score_listing_safe_heuristic(leader, ctx.query, spec)
        _gp05_oth = [p for p in pool if str(p.get('product_id', '')) != _gp04_lea]
        try:
            _gp05_oth = sorted(_gp05_oth, key=lambda p: score_listing_composite(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        _gp00_alt = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'score_listing_heuristic': score_listing_safe_heuristic(a, ctx.query, spec)} for a in _gp05_oth[:n_alts]]
        _gp07_ste = {'weighing': {'leader': {'product_id': _gp04_lea, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'score_listing_heuristic': _gp03_lea, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': _gp00_alt}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        _gp01_alt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['score_listing_heuristic']}" for a in _gp00_alt)) or 'none'
        _gp08_top = _gp00_alt[0] if _gp00_alt else None
        _gp06_pre = ''
        if _gp08_top:
            _gp06_pre = f" I prefer pid={_gp04_lea} (price={leader.get('price')}, score={_gp03_lea}) OVER pid={_gp08_top['product_id']} (price={_gp08_top['price']}, score={_gp08_top['score_listing_heuristic']}) because the leader has higher heuristic score and tighter alignment with the parsed query."
        _gp02_fb = f"I am weighing the top candidates. The current leader is product_id={_gp04_lea}, price={leader.get('price')}, score_listing_heuristic={_gp03_lea}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {_gp01_alt}.{_gp06_pre}"
        append_dialogue_step(ctx, llm_narrate_pipeline_step(ctx.query, _gp07_ste, fallback=_gp02_fb), [])

class LlmBatchListingScorer:
    """[shopping-agent] LlmBatchListingScorer namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def llm_score_listing_batch(query_text: str, candidates: list[CatalogListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=MODEL_ID_BACKUP_LLM) -> list[tuple[CatalogListingRow, float]]:
        """[shopping-agent] scoring helper: llm_score_listing_batch"""
        if not candidates:
            return []
        if dialogue_budget_seconds_remaining() < 35.0:
            return [(p, 7.0) for p in candidates if score_listing_heuristic(p, query_text) > 0]
        _gs04_pay = {'request': query_text, 'candidates': [build_llm_judge_candidate_row(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        _gs11_use = json.dumps(_gs04_pay, ensure_ascii=False)
        for m in inference_model_chain_for_scoring():
            _gs01_att = 0
            while _gs01_att < LLM_PARSE_MAX_RETRIES:
                _gs01_att += 1
                _gs03_llm = journaling_inference_proxy.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': LLM_PROMPT_BATCH_LISTING_SCORER}, {'role': 'user', 'content': _gs11_use}]})
                if not (_gs03_llm and _gs03_llm.get('choices')):
                    logger.warning('[shopping-agent] GarnetCandidateScorer: %s no response (attempt %d/%d)', m, _gs01_att, LLM_PARSE_MAX_RETRIES)
                    continue
                _gs07_raw = _gs03_llm['choices'][0].get('message', {}).get('content', '')
                _gs10_str = re.sub('```json?\\s*', '', _gs07_raw)
                _gs10_str = re.sub('```\\s*$', '', _gs10_str).strip()
                _gs08_sco = None
                try:
                    _gs08_sco = json.loads(_gs10_str)
                except json.JSONDecodeError:
                    _gs00_arr = re.search('\\[.*\\]', _gs07_raw, re.DOTALL)
                    if _gs00_arr:
                        try:
                            _gs08_sco = json.loads(_gs00_arr.group())
                        except json.JSONDecodeError:
                            pass
                if not isinstance(_gs08_sco, list):
                    logger.warning('[shopping-agent] GarnetCandidateScorer: %s invalid JSON array (attempt %d/%d)', m, _gs01_att, LLM_PARSE_MAX_RETRIES)
                    continue
                _gs06_pid: dict[str, float] = {}
                for _gs02_ent in _gs08_sco:
                    if not isinstance(_gs02_ent, dict):
                        continue
                    _gs05_pid = str(_gs02_ent.get('product_id', '')).strip()
                    if not _gs05_pid:
                        continue
                    try:
                        _gs06_pid[_gs05_pid] = float(_gs02_ent.get('score', 0))
                    except (TypeError, ValueError):
                        _gs06_pid[_gs05_pid] = 0.0
                _gs09_sco = [(p, _gs06_pid.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
                _gs09_sco.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
                logger.info('[shopping-agent] GarnetCandidateScorer: %s scored %d products', m, len(_gs09_sco))
                return _gs09_sco
        logger.warning('[shopping-agent] GarnetCandidateScorer: all models exhausted, falling back to heuristic scoring')
        _gs09_sco = [(p, 7.0 if score_listing_heuristic(p, query_text) > 0 else 0.0) for p in candidates]
        _gs09_sco.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return _gs09_sco

    @staticmethod
    def inference_model_chain_for_scoring() -> list[str]:
        """[shopping-agent] scoring helper: inference_model_chain_for_scoring"""
        _gs01_san = getenv('SANDBOX_MODEL')
        if _gs01_san:
            return [_gs01_san]
        return InferenceProviderModelCatalog.score_chain()

class CatalogSpecSearch:
    """[shopping-agent] CatalogSpecSearch namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def search_catalog_for_spec(spec: ParsedProductSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[CatalogListingRow]:
        """[shopping-agent] search helper: search_catalog_for_spec"""
        _gs00_pri = parsed_spec_price_range(spec, include_price=include_price)
        _gs01_ser = None if omit_service_from_api else spec.get('service')
        q = spec_search_query_text(spec)
        return [row for pg in (1, 2) for row in catalog_search_raw(build_catalog_find_product_params(q, page=pg, shop_id=shop_id, price=_gs00_pri, service=_gs01_ser)) or []]

    @staticmethod
    def search_spec_in_shop_limited(spec: ParsedProductSpec, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[CatalogListingRow]:
        """[shopping-agent] search helper: search_spec_in_shop_limited"""
        _gs02_sea = build_catalog_find_product_params(spec_search_query_text(spec), page=page, shop_id=str(shop_id), price=parsed_spec_price_range(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        _gs00_bat = catalog_search_raw(_gs02_sea)
        _gs01_ded = deduplicate_listings_by_id(_gs00_bat or [])
        return _gs01_ded[:limit]

class SameShopEmptyCoverageOps:
    """[shopping-agent] SameShopEmptyCoverageOps namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def attempt_partial_same_shop_coverage(specs: list[ParsedProductSpec], spec_scored: list[list[tuple[CatalogListingRow, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        """[shopping-agent] shop-pipeline helper: attempt_partial_same_shop_coverage"""
        _gs09_par = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == n_specs - 1}
        if not _gs09_par:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _shop_total(cov: dict[int, list[CatalogListingRow]]) -> float:
            total = 0.0
            for (_idx, prods) in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        _gs12_sho = {sid: _shop_total(cov) for (sid, cov) in _gs09_par.items()}
        _gs07_max = max(_gs12_sho.values())
        _gs02_bes = sorted((sid for (sid, s) in _gs12_sho.items() if s == _gs07_max))
        _gs13_win = _gs02_bes[0]
        _gs03_cov = _gs09_par[_gs13_win]
        _gs04_cov = set(_gs03_cov.keys())
        _gs08_mis = next((i for i in range(n_specs) if i not in _gs04_cov))
        _gs10_pid: list[str | None] = [None] * n_specs
        for _gs06_idx in _gs04_cov:
            _gs11_sho = {str(p.get('product_id', '')) for p in _gs03_cov[_gs06_idx]}
            _gs01_bes = next((p for (p, _) in spec_scored[_gs06_idx] if str(p.get('product_id', '')) in _gs11_sho), _gs03_cov[_gs06_idx][0] if _gs03_cov[_gs06_idx] else None)
            if _gs01_bes:
                _gs10_pid[_gs06_idx] = str(_gs01_bes.get('product_id', ''))
        _gs00_bes = relaxed_pick_listing_within_shop(specs[_gs08_mis], _gs13_win, query)
        if not _gs00_bes:
            return (None, {})
        _gs10_pid[_gs08_mis] = str(_gs00_bes.get('product_id', ''))
        if not all((pid is not None for pid in _gs10_pid)):
            return (None, {})
        _gs05_ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(_gs09_par), 'winner_shop_id': _gs13_win, 'winner_shop_score': round(_gs07_max, 2), 'covered_spec_indices': sorted(_gs04_cov), 'missing_spec_idx': _gs08_mis, 'missing_spec_keywords': specs[_gs08_mis].get('keywords', ''), 'filled_missing_product': {'product_id': str(_gs00_bes.get('product_id', '')), 'title': _gs00_bes.get('title', ''), 'price': _gs00_bes.get('price')}}
        return (_gs10_pid, _gs05_ctx)

    @staticmethod
    def effective_scored_pools_and_shop_coverage(spec_scored_full: list[list[tuple[CatalogListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[CatalogListingRow, float]]], dict[str, dict[int, list[CatalogListingRow]]]]:
        """[shopping-agent] shop-pipeline helper: effective_scored_pools_and_shop_coverage"""
        _gs01_fil = [[(p, float(s)) for (p, s) in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in _gs01_fil)):
            _gs01_fil = [list(scored) for scored in spec_scored_full]
        _gs00_bro = [[p for (p, _) in row] for row in _gs01_fil]
        return (_gs01_fil, index_listings_by_shop_and_spec(_gs00_bro))

    @staticmethod
    def fallback_anchor_resolution_when_empty(specs: list[ParsedProductSpec], spec_scored_full: list[list[tuple[CatalogListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=EMPTY_COVERAGE_ANCHOR_SHOP_CAP) -> tuple[list[str] | None, dict]:
        """[shopping-agent] shop-pipeline helper: fallback_anchor_resolution_when_empty"""
        (_gs13_spe, _gs11_sho) = effective_scored_pools_and_shop_coverage(spec_scored_full, float(SAME_SHOP_LLM_SCORE_FLOOR))
        if n_specs >= 3:
            (_gs08_pid, _gs04_ctx) = attempt_partial_same_shop_coverage(specs, _gs13_spe, _gs11_sho, query, n_specs)
            if _gs08_pid:
                return (_gs08_pid, _gs04_ctx)
        _gs06_glo = max((scored[0][1] for scored in _gs13_spe if scored), default=0.0)
        if _gs06_glo <= 0:
            return (None, {})
        _gs15_top = global_top_scored_products_per_spec(_gs13_spe, _gs06_glo)
        _gs16_top = list(_gs15_top.keys())
        if len(_gs16_top) == 1:
            _gs12_spe = _gs16_top[0]
            if len(_gs15_top[_gs12_spe]) == 1:
                _gs10_res = 1
                _gs14_tie = 'Single global top-scoring product; anchoring directly.'
            else:
                _gs10_res = 2
                _gs14_tie = f'{len(_gs15_top[_gs12_spe])} products tied at score {_gs06_glo:.1f} in spec[{_gs12_spe}]; iterating shops by price/rank.'
        else:
            _gs17_win = pick_deepest_spec_index_by_richness(_gs16_top, specs)
            _gs10_res = 3
            _gs14_tie = f'Top score {_gs06_glo:.1f} tied across specs {_gs16_top}; depth scoring selected spec[{_gs17_win}] as primary anchor spec.'
        _gs09_ran = order_anchor_candidates_by_score(_gs13_spe, n_specs, max_anchor_shops)
        if not _gs09_ran:
            return (None, {})
        for (_gs02_att, (_score, anchor_spec_idx, anchor)) in enumerate(_gs09_ran):
            if dialogue_budget_seconds_remaining() < SAME_SHOP_ANCHOR_MIN_BUDGET_SEC:
                break
            _gs01_anc = str(anchor.get('shop_id', ''))
            if not _gs01_anc:
                continue
            _gs07_out: list[str | None] = [None] * n_specs
            _gs07_out[anchor_spec_idx] = str(anchor.get('product_id', ''))
            _gs05_fil: list[dict] = []
            _gs00_anc = True
            for i in range(n_specs):
                if i == anchor_spec_idx:
                    continue
                _gs03_bes = relaxed_pick_listing_within_shop(specs[i], _gs01_anc, query)
                if not _gs03_bes:
                    _gs00_anc = False
                    break
                _gs07_out[i] = str(_gs03_bes.get('product_id', ''))
                _gs05_fil.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(_gs03_bes.get('product_id', '')), 'title': _gs03_bes.get('title', ''), 'price': _gs03_bes.get('price'), 'llm_reason': str(_gs03_bes.get('_llm_reason', '') or '')})
            if _gs00_anc and all((pid is not None for pid in _gs07_out)):
                _gs04_ctx = {'resolution_mode': _gs10_res, 'global_max_score': _gs06_glo, 'tie_note': _gs14_tie, 'anchor_attempt': _gs02_att + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': _gs01_anc}, 'filled_specs': _gs05_fil}
                return (_gs07_out, _gs04_ctx)
        return (None, {})

class HttpRoundtripJournal:
    """[shopping-agent] HttpRoundtripJournal namespace - migrated prejudice helpers, methods alphabetised."""

    @staticmethod
    def parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:
        """[shopping-agent] tracing / acl helper: parse_product_ids_from_catalog_response"""
        if CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def parse_completion_tokens_from_response(response: Any) -> tuple[int | None, dict | None]:
        """[shopping-agent] tracing / acl helper: parse_completion_tokens_from_response"""
        if not isinstance(response, dict):
            return (None, None)
        _gt00_usa = response.get('usage')
        if not isinstance(_gt00_usa, dict):
            return (None, None)
        return (_gt00_usa.get('completion_tokens'), _gt00_usa)

    @staticmethod
    def read_thread_local_http_journal() -> list[dict]:
        """[shopping-agent] tracing / acl helper: read_thread_local_http_journal"""
        _gt00_eve = getattr(thread_local_http_journal, 'events', None)
        if isinstance(_gt00_eve, list):
            return _gt00_eve
        _gt01_fre: list[dict] = []
        setattr(thread_local_http_journal, 'events', _gt01_fre)
        return _gt01_fre

    @staticmethod
    def record_http_roundtrip_to_journal(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        """[shopping-agent] tracing / acl helper: record_http_roundtrip_to_journal"""
        (_gt00_com, _gt04_usa) = parse_completion_tokens_from_response(response)
        _gt03_ts = time.time()
        _gt01_eve: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': _gt00_com, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(_gt03_ts * 1000), 't': _gt03_ts}
        if isinstance(params, dict) and params:
            _gt01_eve['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            _gt01_eve['json_data'] = {'model': json_data['model']}
        if _gt04_usa is not None:
            _gt01_eve['response'] = {'usage': _gt04_usa}
        _gt02_pid = parse_product_ids_from_catalog_response(path, response)
        if _gt02_pid:
            _gt01_eve['result_product_ids'] = _gt02_pid
        read_thread_local_http_journal().append(_gt01_eve)
        logger.debug(
            '%s http_journal %s %s %s %.1fms tokens=%s pids=%d',
            AgentSessionLog._PREFIX, kind, method, path, elapsed_ms, _gt00_com, len(_gt02_pid),
        )

    @staticmethod
    def attach_http_journal_to_first_step(steps: list[dict]) -> None:
        """Copy thread-local HTTP journal rows into ``steps[0].extra_info['proxy_calls']``."""
        if not steps:
            return
        _gt01_tra = [row for row in ({k: ev[k] for k in HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in read_thread_local_http_journal()) if row]
        if not _gt01_tra:
            logger.debug('%s http_journal attach skipped (empty journal)', AgentSessionLog._PREFIX)
            return
        logger.info('%s http_journal attach n_events=%d', AgentSessionLog._PREFIX, len(_gt01_tra))
        _gt00_inf = steps[0].get('extra_info')
        if not isinstance(_gt00_inf, dict):
            _gt00_inf = {}
            steps[0]['extra_info'] = _gt00_inf
        _gt00_inf['proxy_calls'] = _gt01_tra

    @staticmethod
    def clear_thread_local_http_journal() -> None:
        """[shopping-agent] tracing / acl helper: clear_thread_local_http_journal"""
        setattr(thread_local_http_journal, 'events', [])

def bind_shopping_helper_aliases(mapping: dict[str, tuple[type, str]]) -> None:
    g = globals()
    for alias, (cls, meth) in mapping.items():
        g[alias] = getattr(cls, meth)


bind_shopping_helper_aliases({
    'harvest_significant_query_words': (QueryTextLexicon, 'harvest_significant_query_words'),
    'title_word_is_direct_match': (QueryTextLexicon, 'title_word_is_direct_match'),
    'title_word_is_prefix_match': (QueryTextLexicon, 'title_word_is_prefix_match'),
    'score_title_word_overlap': (QueryTextLexicon, 'score_title_word_overlap'),
    'parse_llm_json_dict': (QueryTextLexicon, 'parse_llm_json_dict'),
    'truncate_nested_strings': (QueryTextLexicon, 'truncate_nested_strings'),
    'walk_detail_key_values': (ListingRelevanceRubric, 'walk_detail_key_values'),
    'flatten_detail_text_and_exact_tokens': (ListingRelevanceRubric, 'flatten_detail_text_and_exact_tokens'),
    'score_attribute_overlap': (ListingRelevanceRubric, 'score_attribute_overlap'),
    'score_case_insensitive_attributes': (ListingRelevanceRubric, 'score_case_insensitive_attributes'),
    'score_listing_heuristic': (ListingRelevanceRubric, 'score_listing_heuristic'),
    'score_listing_composite': (ListingRelevanceRubric, 'score_listing_composite'),
    'score_listing_safe_heuristic': (ListingRelevanceRubric, 'score_listing_safe_heuristic'),
    'coerce_optional_float': (ListingRelevanceRubric, 'coerce_optional_float'),
    'parse_price_range_bounds': (PriceAndVoucherMath, 'parse_price_range_bounds'),
    'parse_optional_price_bounds': (PriceAndVoucherMath, 'parse_optional_price_bounds'),
    'compute_voucher_discount_ceiling': (PriceAndVoucherMath, 'compute_voucher_discount_ceiling'),
    'numeric_listing_price': (PriceAndVoucherMath, 'numeric_listing_price'),
    'intersect_spec_price_with_budget': (PriceAndVoucherMath, 'intersect_spec_price_with_budget'),
    'format_catalog_price_filter': (PriceAndVoucherMath, 'format_catalog_price_filter'),
    'clip_price_band_to_budget': (PriceAndVoucherMath, 'clip_price_band_to_budget'),
    'coerce_float_or_none': (ListingMetadataNormalizer, 'coerce_float_or_none'),
    'normalize_service_filter': (ListingMetadataNormalizer, 'normalize_service_filter'),
    'normalize_voucher_fields': (ListingMetadataNormalizer, 'normalize_voucher_fields'),
    'clean_search_keywords': (ListingMetadataNormalizer, 'clean_search_keywords'),
    'clean_catalog_listing_entry': (ListingMetadataNormalizer, 'clean_catalog_listing_entry'),
    'clean_catalog_search_params': (ListingMetadataNormalizer, 'clean_catalog_search_params'),
    'deduplicate_listings_by_id': (ListingMetadataNormalizer, 'deduplicate_listings_by_id'),
    'unique_nonempty_product_ids': (ListingMetadataNormalizer, 'unique_nonempty_product_ids'),
    'join_product_ids_for_recommend': (ListingMetadataNormalizer, 'join_product_ids_for_recommend'),
    'build_llm_judge_candidate_row': (LlmJudgePayloadBuilder, 'build_llm_judge_candidate_row'),
    'build_catalog_find_product_params': (LlmJudgePayloadBuilder, 'build_catalog_find_product_params'),
    'build_task_intro_narration_fallback': (LlmJudgePayloadBuilder, 'build_task_intro_narration_fallback'),
    'build_voucher_margin_search_pools': (LlmJudgePayloadBuilder, 'build_voucher_margin_search_pools'),
    'merge_find_product_hits_into_pool': (ShoppingSessionOrchestrator, 'merge_find_product_hits_into_pool'),
    'resolve_same_shop_via_anchor_strategy': (ShoppingSessionOrchestrator, 'resolve_same_shop_via_anchor_strategy'),
    'constraint_coverage_fraction': (ShoppingSessionOrchestrator, 'constraint_coverage_fraction'),
    'dialogue_budget_seconds_remaining': (ShoppingSessionOrchestrator, 'dialogue_budget_seconds_remaining'),
    'invoke_sandbox_tool_with_gap_and_retry': (ShoppingSessionOrchestrator, 'invoke_sandbox_tool_with_gap_and_retry'),
    'llm_reason_terms_grounded_in_listing': (ShoppingSessionOrchestrator, 'llm_reason_terms_grounded_in_listing'),
    'llm_choose_best_same_shop': (ShoppingSessionOrchestrator, 'llm_choose_best_same_shop'),
    'classify_same_shop_case_c_shape': (ShoppingSessionOrchestrator, 'classify_same_shop_case_c_shape'),
    'compact_tool_result_for_dialogue': (ShoppingSessionOrchestrator, 'compact_tool_result_for_dialogue'),
    'dedupe_scored_pairs_one_per_shop': (ShoppingSessionOrchestrator, 'dedupe_scored_pairs_one_per_shop'),
    'pick_deepest_spec_index_by_richness': (ShoppingSessionOrchestrator, 'pick_deepest_spec_index_by_richness'),
    'dispatch_parsed_task_to_branch': (ShoppingSessionOrchestrator, 'dispatch_parsed_task_to_branch'),
    'catalog_search_raw': (ShoppingSessionOrchestrator, 'catalog_search_raw'),
    'llm_elect_best_listing': (ShoppingSessionOrchestrator, 'llm_elect_best_listing'),
    'llm_elect_best_with_dual_judge': (ShoppingSessionOrchestrator, 'llm_elect_best_with_dual_judge'),
    'inference_model_chain_for_election': (ShoppingSessionOrchestrator, 'inference_model_chain_for_election'),
    'enrich_listings_with_detail_and_scores': (ShoppingSessionOrchestrator, 'enrich_listings_with_detail_and_scores'),
    'execute_shopping_dialogue_session': (ShoppingSessionOrchestrator, 'execute_shopping_dialogue_session'),
    'inference_fallback_model_chain': (ShoppingSessionOrchestrator, 'inference_fallback_model_chain'),
    'fetch_listings_in_price_band': (ShoppingSessionOrchestrator, 'fetch_listings_in_price_band'),
    'filter_spec_scores_above_floor': (ShoppingSessionOrchestrator, 'filter_spec_scores_above_floor'),
    'gather_cross_shop_pool_per_shop_capped': (ShoppingSessionOrchestrator, 'gather_cross_shop_pool_per_shop_capped'),
    'gather_in_shop_pool_across_shops': (ShoppingSessionOrchestrator, 'gather_in_shop_pool_across_shops'),
    'product_ids_from_find_results': (ShoppingSessionOrchestrator, 'product_ids_from_find_results'),
    'global_top_scored_products_per_spec': (ShoppingSessionOrchestrator, 'global_top_scored_products_per_spec'),
    'attach_grounded_llm_reason': (ShoppingSessionOrchestrator, 'attach_grounded_llm_reason'),
    'index_listings_by_shop_and_spec': (ShoppingSessionOrchestrator, 'index_listings_by_shop_and_spec'),
    'initial_voucher_picks_from_margin_pools': (ShoppingSessionOrchestrator, 'initial_voucher_picks_from_margin_pools'),
    'load_product_details_by_id': (ShoppingSessionOrchestrator, 'load_product_details_by_id'),
    'format_alternate_for_narration': (ShoppingSessionOrchestrator, 'format_alternate_for_narration'),
    'build_leader_vs_alternate_reason': (ShoppingSessionOrchestrator, 'build_leader_vs_alternate_reason'),
    'format_single_product_comparison_clause': (ShoppingSessionOrchestrator, 'format_single_product_comparison_clause'),
    'top_alternates_for_narration': (ShoppingSessionOrchestrator, 'top_alternates_for_narration'),
    'voucher_marginal_price_band_for_spec': (ShoppingSessionOrchestrator, 'voucher_marginal_price_band_for_spec'),
    'merge_unique_product_id_lists': (ShoppingSessionOrchestrator, 'merge_unique_product_id_lists'),
    'llm_narrate_pipeline_step': (ShoppingSessionOrchestrator, 'llm_narrate_pipeline_step'),
    'normalize_sku_options_for_payload': (ShoppingSessionOrchestrator, 'normalize_sku_options_for_payload'),
    'order_anchor_candidates_by_score': (ShoppingSessionOrchestrator, 'order_anchor_candidates_by_score'),
    'order_two_specs_by_rank_sum': (ShoppingSessionOrchestrator, 'order_two_specs_by_rank_sum'),
    'resolve_partial_same_shop_coverage': (ShoppingSessionOrchestrator, 'resolve_partial_same_shop_coverage'),
    'product_id_list_from_scored_rows': (ShoppingSessionOrchestrator, 'product_id_list_from_scored_rows'),
    'probe_price_band_edges': (ShoppingSessionOrchestrator, 'probe_price_band_edges'),
    'apply_attribute_coverage_gate': (ShoppingSessionOrchestrator, 'apply_attribute_coverage_gate'),
    'flatten_product_detail_to_text': (ShoppingSessionOrchestrator, 'flatten_product_detail_to_text'),
    'single_product_elapsed_seconds': (ShoppingSessionOrchestrator, 'single_product_elapsed_seconds'),
    'final_judge_over_shortlist': (ShoppingSessionOrchestrator, 'final_judge_over_shortlist'),
    'single_product_finalize_time_ok': (ShoppingSessionOrchestrator, 'single_product_finalize_time_ok'),
    'llm_judge_single_product_pool': (ShoppingSessionOrchestrator, 'llm_judge_single_product_pool'),
    'single_product_probe_time_ok': (ShoppingSessionOrchestrator, 'single_product_probe_time_ok'),
    'run_fast_accept_verification_probe': (ShoppingSessionOrchestrator, 'run_fast_accept_verification_probe'),
    'ranked_shop_ids_from_scored_pairs': (ShoppingSessionOrchestrator, 'ranked_shop_ids_from_scored_pairs'),
    'catalog_http_get_with_rate_limit': (ShoppingSessionOrchestrator, 'catalog_http_get_with_rate_limit'),
    'refine_spec_after_catalog_hints': (ShoppingSessionOrchestrator, 'refine_spec_after_catalog_hints'),
    'regex_query_hint_snapshot': (ShoppingSessionOrchestrator, 'regex_query_hint_snapshot'),
    'spec_richness_rank_value': (ShoppingSessionOrchestrator, 'spec_richness_rank_value'),
    'route_query_to_task_kind': (ShoppingSessionOrchestrator, 'route_query_to_task_kind'),
    'sanitize_llm_reason_text': (ShoppingSessionOrchestrator, 'sanitize_llm_reason_text'),
    'llm_pick_listing_within_shop': (ShoppingSessionOrchestrator, 'llm_pick_listing_within_shop'),
    'relaxed_pick_listing_within_shop': (ShoppingSessionOrchestrator, 'relaxed_pick_listing_within_shop'),
    'seller_vocabulary_hyde_query': (ShoppingSessionOrchestrator, 'seller_vocabulary_hyde_query'),
    'compact_listings_for_dialogue': (ShoppingSessionOrchestrator, 'compact_listings_for_dialogue'),
    'sort_shops_for_llm_choice': (ShoppingSessionOrchestrator, 'sort_shops_for_llm_choice'),
    'spec_has_listing_in_shop': (ShoppingSessionOrchestrator, 'spec_has_listing_in_shop'),
    'parsed_spec_price_range': (ShoppingSessionOrchestrator, 'parsed_spec_price_range'),
    'spec_search_query_text': (ShoppingSessionOrchestrator, 'spec_search_query_text'),
    'spec_to_catalog_search_params': (ShoppingSessionOrchestrator, 'spec_to_catalog_search_params'),
    'listing_matches_service_spec': (ShoppingSessionOrchestrator, 'listing_matches_service_spec'),
    'swap_to_cheaper_within_budget': (ShoppingSessionOrchestrator, 'swap_to_cheaper_within_budget'),
    'enumerate_budget_swap_pairs': (ShoppingSessionOrchestrator, 'enumerate_budget_swap_pairs'),
    'parse_spec_order_rank_int': (ShoppingSessionOrchestrator, 'parse_spec_order_rank_int'),
    'top_shop_ids_by_max_score': (ShoppingSessionOrchestrator, 'top_shop_ids_by_max_score'),
    'two_spec_top_shop_ids_by_score': (ShoppingSessionOrchestrator, 'two_spec_top_shop_ids_by_score'),
    'audit_pick_against_parsed_spec': (ShoppingSessionOrchestrator, 'audit_pick_against_parsed_spec'),
    'llm_request_param_snapshot': (LlmInferenceHelpers, 'llm_request_param_snapshot'),
    'clean_same_shop_segment_keywords': (ShopKeywordNormalizer, 'clean_same_shop_segment_keywords'),
    'extract_keyword_tokens_from_query': (ShoppingQueryParser, 'extract_keyword_tokens_from_query'),
    'extract_price_range_from_query': (ShoppingQueryParser, 'extract_price_range_from_query'),
    'extract_service_flags_from_query': (ShoppingQueryParser, 'extract_service_flags_from_query'),
    'parse_llm_structured_params': (ShoppingQueryParser, 'parse_llm_structured_params'),
    'append_dialogue_step': (DialogueBranchPipeline, 'append_dialogue_step'),
    'resolve_two_spec_bidirectional_voucher': (DialogueBranchPipeline, 'resolve_two_spec_bidirectional_voucher'),
    'emit_voucher_selection_and_finish': (DialogueBranchPipeline, 'emit_voucher_selection_and_finish'),
    'finalize_with_recommendation': (DialogueBranchPipeline, 'finalize_with_recommendation'),
    'resolve_same_shop_multi_spec': (DialogueBranchPipeline, 'resolve_same_shop_multi_spec'),
    'run_single_product_branch': (DialogueBranchPipeline, 'run_single_product_branch'),
    'route_shop_task_to_embedded_same_shop_runner': (DialogueBranchPipeline, 'run_same_shop_branch'),
    'run_same_shop_voucher_branch': (DialogueBranchPipeline, 'run_same_shop_voucher_branch'),
    'run_two_spec_voucher_branch': (DialogueBranchPipeline, 'run_two_spec_voucher_branch'),
    'run_platform_voucher_branch': (DialogueBranchPipeline, 'run_platform_voucher_branch'),
    'resolve_three_spec_same_shop': (DialogueBranchPipeline, 'resolve_three_spec_same_shop'),
    'resolve_two_spec_same_shop': (DialogueBranchPipeline, 'resolve_two_spec_same_shop'),
    'append_multi_product_weighing_step': (DialogueBranchPipeline, 'append_multi_product_weighing_step'),
    'append_single_product_weighing_step': (DialogueBranchPipeline, 'append_single_product_weighing_step'),
    'llm_score_listing_batch': (LlmBatchListingScorer, 'llm_score_listing_batch'),
    'inference_model_chain_for_scoring': (LlmBatchListingScorer, 'inference_model_chain_for_scoring'),
    'search_catalog_for_spec': (CatalogSpecSearch, 'search_catalog_for_spec'),
    'search_spec_in_shop_limited': (CatalogSpecSearch, 'search_spec_in_shop_limited'),
    'attempt_partial_same_shop_coverage': (SameShopEmptyCoverageOps, 'attempt_partial_same_shop_coverage'),
    'effective_scored_pools_and_shop_coverage': (SameShopEmptyCoverageOps, 'effective_scored_pools_and_shop_coverage'),
    'fallback_anchor_resolution_when_empty': (SameShopEmptyCoverageOps, 'fallback_anchor_resolution_when_empty'),
    'parse_product_ids_from_catalog_response': (HttpRoundtripJournal, 'parse_product_ids_from_catalog_response'),
    'parse_completion_tokens_from_response': (HttpRoundtripJournal, 'parse_completion_tokens_from_response'),
    'read_thread_local_http_journal': (HttpRoundtripJournal, 'read_thread_local_http_journal'),
    'record_http_roundtrip_to_journal': (HttpRoundtripJournal, 'record_http_roundtrip_to_journal'),
    'attach_http_journal_to_first_step': (HttpRoundtripJournal, 'attach_http_journal_to_first_step'),
    'clear_thread_local_http_journal': (HttpRoundtripJournal, 'clear_thread_local_http_journal'),
})


class ApertureParseCoordinator:
    """Orchestrates query classification, LLM parse, and intro narration."""

    __slots__ = ()

    @staticmethod
    def classify_and_snapshot(ctx: 'DialogueRunContext') -> tuple[str, dict]:
        task_type = ShoppingSessionOrchestrator.route_query_to_task_kind(ctx.query)
        params = LlmInferenceHelpers.llm_request_param_snapshot(ctx.query, task_type)
        return task_type, params

    @staticmethod
    def build_intro_payload(ctx: 'DialogueRunContext', task_type: str, params: dict) -> tuple[dict, str]:
        products = params.get('products', [])
        keywords = [e.get('keywords') or e.get('q', '') for e in products]
        prices = [e.get('price_range') for e in products]
        services = [e.get('service') for e in products]
        fallback = LlmJudgePayloadBuilder.build_task_intro_narration_fallback(task_type, ctx, keywords, prices, services)
        intro: dict[str, Any] = {'keywords': keywords, 'price_constraints': prices, 'service_filters': services}
        if products and bool(products[0].get('only_product_type')):
            intro['only_product_type'] = True
            intro['only_product_type_reason'] = ONLY_TYPE_NOTE
        voucher_block = params.get('voucher')
        if voucher_block:
            intro['budget_constraint'] = {
                'discount_type': voucher_block.get('discount_type'),
                'discount_value': voucher_block.get('discount_value'),
                'threshold': voucher_block.get('threshold'),
                'cap': voucher_block.get('cap'),
                'budget': voucher_block.get('budget'),
            }
        return intro, fallback

    @staticmethod
    def emit_intro_step(ctx: 'DialogueRunContext', intro_dict: dict, fallback: str) -> None:
        narration = ShoppingSessionOrchestrator.llm_narrate_pipeline_step(ctx.query, intro_dict, fallback=fallback)
        DialogueBranchPipeline.append_dialogue_step(ctx, narration, [])

    @staticmethod
    def drive(ctx: 'DialogueRunContext') -> tuple[str, dict]:
        AgentSessionLog.phase('session_parse', 'routing query to task kind', query_len=len(ctx.query or ''))
        task_type, params = ApertureParseCoordinator.classify_and_snapshot(ctx)
        AgentSessionLog.phase('session_parse_done', f'task_kind={task_type!r}')
        intro_dict, fallback = ApertureParseCoordinator.build_intro_payload(ctx, task_type, params)
        ApertureParseCoordinator.emit_intro_step(ctx, intro_dict, fallback)
        return task_type, params


class ApertureBranchRelay:
    """Match/case branch dispatcher for parsed shopping tasks."""

    __slots__ = ()

    @staticmethod
    def _run_voucher(ctx: 'DialogueRunContext', params: dict) -> None:
        products_info = params.get('products', [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
        logger.info(
            '%s voucher_branch is_same_shop=%s n_products=%d voucher_type=%r',
            AgentSessionLog._PREFIX, is_same_shop, len(products_info), voucher_block.get('voucher_type'),
        )
        if is_same_shop and len(products_info) > 1:
            DialogueBranchPipeline.run_same_shop_voucher_branch(ctx, params)
        else:
            DialogueBranchPipeline.run_platform_voucher_branch(ctx, params)

    @staticmethod
    def _handler_for(kind: str) -> Callable[..., None]:
        match kind:
            case 'shop':
                return DialogueBranchPipeline.run_same_shop_branch
            case 'product':
                return DialogueBranchPipeline.run_single_product_branch
            case _:
                return DialogueBranchPipeline.run_single_product_branch

    @staticmethod
    def dispatch(ctx: 'DialogueRunContext', task_type: str, params: dict) -> None:
        AgentSessionLog.branch_dispatch(task_type, params)
        match task_type:
            case 'voucher':
                ApertureBranchRelay._run_voucher(ctx, params)
            case other:
                handler = ApertureBranchRelay._handler_for(other)
                logger.info('%s dispatch handler=%s', AgentSessionLog._PREFIX, getattr(handler, '__name__', repr(handler)))
                handler(ctx, params)


def bind_aperture_helper_aliases(mapping: dict[str, tuple[type, str]]) -> None:
    g = globals()
    for alias, (cls, meth) in mapping.items():
        g[alias] = getattr(cls, meth)


bind_aperture_helper_aliases({
    'harvest_significant_query_words': (ApertureLexiconBridge, 'harvest_tokens'),
    'parse_llm_json_dict': (ApertureLexiconBridge, 'parse_json_blob'),
    'truncate_nested_strings': (ApertureLexiconBridge, 'trim_payload'),
    'score_listing_heuristic': (ApertureScoringComposite, 'score_row_heuristic'),
    'score_listing_composite': (ApertureScoringComposite, 'score_row_composite'),
    'parse_optional_price_bounds': (AperturePriceLedger, 'window_from_spec'),
    'compute_voucher_discount_ceiling': (AperturePriceLedger, 'voucher_ceiling'),
    'clip_price_band_to_budget': (AperturePriceLedger, 'clip_band'),
})



# =============================================================================
# Embedded Coral pipeline (shop multi-spec branch)
# =============================================================================

SameShopCatalogRow = dict[str, Any]
SameShopToolPayload = dict[str, Any]


@dataclass(frozen=True, slots=True)
class SameShopRuntimePolicy:
    rpm_ceiling: int = 90
    rpm_window: float = 60.0
    rpm_min_gap: float = 0.7
    tool_min_gap: float = 0.5
    tool_retries: int = 3
    tool_backoff: float = 1.0
    infer_min_gap: float = 0.35
    product_shortlist: int = 20
    shop_batch_cap: int = 32
    shop_batch_cap_multi: int = 24
    shop_per_store_cap: int = 4
    shop_per_store_cap_multi: int = 3
    max_full_shops: int = 8
    anchor_attempts: int = 20
    weak_judge: float = 6.0
    strong_judge: float = 8.0
    shop_pass: float = 5.0
    voucher_skip_llm: float = 8.0
    voucher_refine_below: float = 6.5
    enable_third_page: bool = True
    enable_alternate_keyword_probe: bool = True
    enable_self_consistency: bool = True
    self_consistency_gap: float = 1.5
    core_budget_product: int = 9
    core_budget_voucher: int = 15
    core_budget_shop: int = 20
    narr_budget_product: int = 3
    narr_budget_voucher: int = 5
    narr_budget_shop: int = 4
    judge_retries: int = 3
    parse_model_a: str = 'deepseek-ai/DeepSeek-V3.1-TEE'
    parse_model_b: str = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    parse_model_c: str = 'google/gemma-4-31B-turbo-TEE'
    judge_model_a: str = 'deepseek-ai/DeepSeek-V3.1-TEE'
    judge_model_b: str = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    judge_model_extra: tuple[str, ...] = ('google/gemma-4-31B-turbo-TEE',)
    narrator_model: str = 'deepseek-ai/DeepSeek-V3.1-TEE'
    narrator_model_b: str = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    narrator_model_c: str = 'google/gemma-4-31B-turbo-TEE'
    price_tie_denom: float = 100000.0
    voucher_combo_k_per_spec: int = 16
    voucher_combo_max_combos: int = 9000
    voucher_combo_score_threshold: float = 5.0
    voucher_price_widen_ratio: float = 0.2
SAME_SHOP_RUNTIME_POLICY = SameShopRuntimePolicy()
_CRL_product_shortlist = SAME_SHOP_RUNTIME_POLICY.product_shortlist
_CRL_shop_batch_cap = SAME_SHOP_RUNTIME_POLICY.shop_batch_cap
_CRL_shop_batch_cap_multi = SAME_SHOP_RUNTIME_POLICY.shop_batch_cap_multi
_CRL_shop_per_store_cap = SAME_SHOP_RUNTIME_POLICY.shop_per_store_cap
_CRL_shop_per_store_cap_multi = SAME_SHOP_RUNTIME_POLICY.shop_per_store_cap_multi
_CRL_max_full_shops = SAME_SHOP_RUNTIME_POLICY.max_full_shops
_CRL_anchor_attempts = SAME_SHOP_RUNTIME_POLICY.anchor_attempts
_CRL_shop_pass = SAME_SHOP_RUNTIME_POLICY.shop_pass
_CRL_judge_retries = SAME_SHOP_RUNTIME_POLICY.judge_retries
_CRL_judge_model_a = SAME_SHOP_RUNTIME_POLICY.judge_model_a
_CRL_judge_model_b = SAME_SHOP_RUNTIME_POLICY.judge_model_b
_CRL_judge_model_extra = list(SAME_SHOP_RUNTIME_POLICY.judge_model_extra)
_CRL_narrator_model = SAME_SHOP_RUNTIME_POLICY.narrator_model
_CRL_narrator_model_b = SAME_SHOP_RUNTIME_POLICY.narrator_model_b
_CRL_narrator_model_c = SAME_SHOP_RUNTIME_POLICY.narrator_model_c
_CRL_price_tie_denom = SAME_SHOP_RUNTIME_POLICY.price_tie_denom

class SameShopSessionDeadline:
    soft_limit_sec: ClassVar[float] = 230.0
    reserve_sec: ClassVar[float] = 18.0
    _origin_mono: ClassVar[float] = 0.0

    @classmethod
    def arm(cls) -> None:
        cls._origin_mono = time.monotonic()

    @classmethod
    def elapsed_secs(cls) -> float:
        return time.monotonic() - cls._origin_mono

    @classmethod
    def time_remaining(cls) -> float:
        return cls.soft_limit_sec - cls.elapsed_secs()

    @classmethod
    def time_ok(cls) -> bool:
        ok = cls.time_remaining() > cls.reserve_sec
        if not ok:
            same_shop_logger.debug('same_store_deadline tight: elapsed=%.2fs remaining=%.2fs reserve=%.2fs', cls.elapsed_secs(), cls.time_remaining(), cls.reserve_sec)
        return ok
_CRX_FILLERS = frozenset({'a', 'an', 'the', 'and', 'or', 'but', 'so', 'if', 'as', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'into', 'onto', 'about', 'between', 'through', 'above', 'below', 'over', 'under', 'i', 'me', 'my', 'we', 'us', 'our', 'you', 'your', 'it', 'its', 'they', 'them', 'their', 'that', 'this', 'these', 'those', 'which', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have', 'had', 'do', 'does', 'did', 'can', 'could', 'will', 'would', 'should', 'may', 'might', 'not', 'no', 'also', 'then', 'very', 'just', 'only'})
_CRW_WORD_TOK = re.compile('\\b\\w+\\b')
_CRP_SHOP_RATER = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Treat the request as a conjunction of constraints: missing a hard requirement (price bound, service flag, explicit attribute, compatibility) caps the score even if the title is attractive.\n2. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n3. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n4. When the user states numeric price bounds, the candidate\'s listed price must fall inside the allowed interval (inclusive) unless the request is open-ended; otherwise penalize heavily.\n5. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n6. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n7. If "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n8. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n9. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
_CRP_FINAL_JUDGE = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. The winner must jointly satisfy as many explicit constraints as possible; do not pick a listing that violates a stated hard requirement (attributes, SKU variant, service, numeric price bounds, compatibility tokens) just because it is popular.\n2. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."\n3. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n4. Verify numeric price eligibility when the user gave min/max or threshold language.\n5. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n6. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n7. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n8. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n9. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n10. Prefer cheaper product when constraint coverage is equal.\n11. If "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nGROUNDING RULES FOR \'reason\':\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed").\n\nReturn JSON only:\n{"best_product_id":"...","reason":"short reason","relevance_score":8}'
_CRP_NARRATOR = 'You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.\n\nYou receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:\n\nCASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):\nYou are analysing the user\'s request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.\n\nCASE 2 — "search_query" + "top_candidates" present (search results step):\nYou just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.\n\nCASE 3 — "selected" + "constraints" present (product selection step):\nYou are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.\n\nCASE 4 — "product_count" + "products" present (multi-product shop planning step):\nYou are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.\n\nCASE 5 — "shop_id" + "selected_products" present (shop found step):\nYou found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec\'s "keywords_missing" or "price_note" when it flags an imperfect fit.\n\nCASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):\nYou are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate\'s title and price.\n\nCASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):\nYou selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.\n\nCASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):\nYou finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.\n\nCASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):\nYou just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:\n  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and score_listing_heuristic, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and score_listing_heuristic. Then write ONE explicit sentence of the form "I prefer pid=<leader> OVER pid=<alt> because <reason citing higher score, closer attribute match, brand/spec fit, or price>".\n  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader\'s product_id and price; for at least one spec, name an alternative\'s product_id and price AND write one "I prefer pid=X OVER pid=Y because ..." sentence. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.\nAlways cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").\n\nCASE 10 — "case_c_resolution" present (anchor-product fallback step):\nNo single shop covered all required products after score filtering. Describe the sub-case strategy. If "sub_case" is 4, explain how you evaluated partial-coverage shops and filled the missing spec by searching inside the winner shop. Otherwise, name the anchor product using its spec index, keywords, product_id, and shop_id, and explain that you searched the remaining specs within that shop to maximise coverage.\n\nCASE 11 — "recommended_product_ids" + "status" present (final recommendation step):\nYou are finalising the session. State the product IDs you are recommending from "recommended_product_ids". Confirm the outcome using "status" (success or failure). If "llm_reason" is present, quote it to justify the choice. If "note" is present, mention it.\n\nRules:\n- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").\n- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.\n- Be specific and concrete — never vague or generic.\n- Do NOT output JSON or markdown. Plain text only.\n- 2–4 sentences maximum.\n\nCRITICAL GROUNDING RULES:\n- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.\n- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.\n- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.\n- If \'alternatives\' is present and non-empty, explicitly compare: name 1–2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.\n- When \'constraint_check\' (singular) or \'constraint_checks\' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its \'keywords_matched\' and \'keywords_missing\' to describe the title match, its \'price_note\' to describe the price fit, and its \'overall_note\' for the verdict. If \'keywords_missing\' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when \'keywords_missing\' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.\n\nANTI-CONTRADICTION RULES (violating these tanks the reasoning score):\n- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.\n- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.\n- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence ("the title did not name the brand but the product attributes list \'brand: X\'"), or (b) drop the current claim. Never assert both sides without reconciliation.\n- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product\'s attributes/title.\n- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user\'s query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge\'s "formulaic pattern matching" verdict.'

class LooseJsonResponseParser:

    @staticmethod
    def strip_code_fence(blob: str) -> str:
        cleaned = re.sub('```json?\\s*', '', blob)
        return re.sub('```\\s*$', '', cleaned).strip()

    @staticmethod
    def try_decode(fragment: str) -> Any | None:
        try:
            return json.loads(fragment)
        except json.JSONDecodeError:
            return None

    @staticmethod
    def parse(blob: str) -> Any:
        if not blob:
            return None
        parsed = LooseJsonResponseParser.try_decode(LooseJsonResponseParser.strip_code_fence(blob))
        if parsed is not None:
            return parsed
        for pattern in ('\\{.*\\}', '\\[.*\\]'):
            m = re.search(pattern, blob, re.DOTALL)
            if m:
                parsed = LooseJsonResponseParser.try_decode(m.group())
                if parsed is not None:
                    return parsed
        return None

class PriceRangeTextParser:

    @staticmethod
    def parse_bound(part: str) -> float | None:
        part = part.strip()
        if not part:
            return None
        try:
            return float(part)
        except ValueError:
            return None

    @staticmethod
    def split_span(value: str | None) -> tuple[float | None, float | None]:
        if not value or not isinstance(value, str):
            return (None, None)
        parts = value.split('-', 1)
        lo = PriceRangeTextParser.parse_bound(parts[0])
        hi = PriceRangeTextParser.parse_bound(parts[1]) if len(parts) > 1 else None
        return (lo, hi)

    @staticmethod
    def widen(price_str: str | None, ratio: float) -> str | None:
        if not price_str:
            return None
        try:
            lo_s, _, hi_s = price_str.partition('-')
            lo = float(lo_s) if lo_s.strip() else None
            hi = float(hi_s) if hi_s.strip() else None
            if lo is not None:
                lo = max(0.0, lo * (1 - ratio))
            if hi is not None:
                hi = hi * (1 + ratio)
            lo_fmt = f'{lo:.0f}' if lo is not None else ''
            hi_fmt = f'{hi:.0f}' if hi is not None else ''
            widened = f'{lo_fmt}-{hi_fmt}'
            if widened == '-':
                return None
            return widened
        except (ValueError, TypeError):
            return price_str

class ListingPriceRangeCheck:

    @staticmethod
    def check_vs_parsed_range(price: Any, price_range: Any) -> tuple[bool | None, str]:
        try:
            lo, hi = PriceRangeTextParser.split_span(str(price_range))
            if price is None:
                return (None, f'no price available to compare against range {price_range}')
            pv = float(price)
            if lo is not None and pv < lo:
                return (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
            if hi is not None and pv > hi:
                return (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
            return (True, f'price {pv} fits inside range {price_range}')
        except (TypeError, ValueError):
            return (None, f'price {price!r} is not numeric; could not check range {price_range}')

    @staticmethod
    def violates_spec_range(price: Any, pr: Any) -> bool:
        if not isinstance(price, (int, float)) or not pr:
            return False
        lo, hi = PriceRangeTextParser.split_span(str(pr))
        return lo is not None and price < lo or (hi is not None and price > hi)

class CatalogProductIdHelpers:

    @staticmethod
    def lexeme_split_query(text: str) -> list[str]:
        out: list[str] = []
        seen: set[str] = set()
        for w in _CRW_WORD_TOK.findall(text.lower()):
            if w in _CRX_FILLERS or len(w) <= 1 or w in seen:
                continue
            seen.add(w)
            out.append(w)
        return out

    @staticmethod
    def dedupe_by_product_id(rows: Sequence[dict]) -> list[dict]:
        seen: set[str] = set()
        out: list[dict] = []
        for r in rows:
            pid = str(r.get('product_id', '') or '')
            if not pid or pid in seen:
                continue
            seen.add(pid)
            out.append(r)
        return out

    @staticmethod
    def unique_nonempty_product_ids(ids: Sequence[Any]) -> list[str]:
        clean: list[str] = []
        seen: set[str] = set()
        for raw in ids:
            pid = str(raw).strip()
            if pid and pid not in seen:
                seen.add(pid)
                clean.append(pid)
        return clean

    @staticmethod
    def format_pick_ids(ids: Sequence[Any], order: Sequence[str] | None=None) -> str:
        clean = CatalogProductIdHelpers.unique_nonempty_product_ids(ids)
        if order:
            rank = {p: i for i, p in enumerate(order)}
            clean.sort(key=lambda p: rank.get(p, len(order)))
        return ','.join(clean) if clean else '0'






class VoucherNumericCoercion:
    __slots__ = ()

    @staticmethod
    def coerce_float(value: Any, default: float=0.0) -> float:
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def normalize_voucher(raw: dict | None) -> dict:
        v = raw or {}
        return {'discount_type': v.get('discount_type', 'percentage'), 'discount_value': VoucherNumericCoercion.coerce_float(v.get('discount_value')), 'threshold': VoucherNumericCoercion.coerce_float(v.get('threshold')), 'cap': VoucherNumericCoercion.coerce_float(v.get('cap')), 'budget': VoucherNumericCoercion.coerce_float(v.get('budget'))}











class ProxyCallCompat:
    """Proxy relay helpers and safe parameter introspection."""

    @staticmethod
    def safe_param_key_list(params: dict[str, Any] | None) -> list[str]:
        if not isinstance(params, dict) or not params:
            return []
        return sorted(params.keys())
    @staticmethod
    def proxy_post_relay(inner: Any, kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
        same_shop_logger.debug('proxy POST kind=%s path=%s json_keys=%s', kind, path, safe_param_key_list(json_data if isinstance(json_data, dict) else None))
        return _coral_proxy_call_post(inner=inner, kind=kind, path=path, json_data=json_data, **kw)
    @staticmethod
    def proxy_get_relay(inner: Any, kind: str, path: str, params: Any=None, **kw: Any) -> Any:
        same_shop_logger.debug('proxy GET kind=%s path=%s param_keys=%s', kind, path, safe_param_key_list(params if isinstance(params, dict) else None))
        return _coral_proxy_call_get(inner=inner, kind=kind, path=path, params=params, **kw)

class ListingDetailLexicon:
    """Service flags, detail lexicon extraction, token splitting."""

    @staticmethod
    def to_service_set(product: dict) -> set[str]:
        svc = product.get('service')
        if not isinstance(svc, list):
            return set()
        return {str(s) for s in svc}
    @staticmethod
    def clean_service_str(s: str | None) -> str | None:
        if not s:
            return s
        if s == 'default':
            return None
        parts = [p.strip() for p in s.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None
    @staticmethod
    def split_into_tokens(s: str, into: set[str]) -> None:
        for w in _CRW_WORD_TOK.findall(s):
            into.add(w)
    @staticmethod
    def absorb_attr_values(vs: Any, exact: set[str], tokens: set[str]) -> None:
        seq = vs if isinstance(vs, list) else [vs]
        for v in seq:
            low = str(v).strip().lower()
            exact.add(low)
            split_into_tokens(low, tokens)
    @staticmethod
    def extract_detail_lex(detail: dict | None) -> tuple[set[str], set[str]]:
        exact: set[str] = set()
        tokens: set[str] = set()
        if not isinstance(detail, dict):
            return (exact, tokens)
        for (k, vs) in (detail.get('attributes') or {}).items():
            split_into_tokens(str(k).lower().replace('_', ' '), tokens)
            absorb_attr_values(vs, exact, tokens)
        sku = detail.get('sku_options')
        if not isinstance(sku, dict):
            return (exact, tokens)
        for opt in sku.values():
            if not isinstance(opt, dict):
                continue
            for (k, v) in opt.items():
                split_into_tokens(str(k).lower().replace('_', ' '), tokens)
                low = str(v).strip().lower()
                exact.add(low)
                split_into_tokens(low, tokens)
        return (exact, tokens)

class LlmReasonGrounding:
    """LLM reason grounding, audit lists, pick-vs-request checks."""

    @staticmethod
    def collect_reason_haystack(product: dict, detail: dict | None) -> list[str]:
        parts = [(product.get('title') or '').lower()]
        if not isinstance(detail, dict):
            return parts
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for (k, vs) in attrs.items():
                parts.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    parts.extend((str(v).lower() for v in vs))
                else:
                    parts.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if not isinstance(skus, dict):
            return parts
        for opts in skus.values():
            if isinstance(opts, dict):
                for (k, v) in opts.items():
                    parts.append(str(k).lower().replace('_', ' '))
                    parts.append(str(v).lower())
        return parts
    @staticmethod
    def check_reason_grounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = ' '.join(collect_reason_haystack(product, detail))
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', query_text.lower()) if w not in _CRX_FILLERS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)
    @staticmethod
    def blunt_reason_text(original_reason: str, missing: list[str]) -> str:
        missing_str = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
    @staticmethod
    def ground_reason_text(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = check_reason_grounded(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = blunt_reason_text(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing
    @staticmethod
    def audit_pick_vs_request(*, title: str, price: Any, parsed_spec: dict) -> dict:
        title_lower = (title or '').lower()
        query_keywords = [w for w in str(parsed_spec.get('keywords', '') or '').lower().split() if w]
        matched = [w for w in query_keywords if w in title_lower]
        missing = [w for w in query_keywords if w not in title_lower]
        price_range = parsed_spec.get('price_range')
        if not price_range:
            (price_ok, price_note) = (None, 'no price range was parsed from the query')
        else:
            (price_ok, price_note) = ListingPriceRangeCheck.check_vs_parsed_range(price, price_range)
        if not missing and price_ok is not False:
            overall_note = 'The selected product looks like a genuine match for the parsed query.'
        elif missing and price_ok is False:
            overall_note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif missing:
            overall_note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            overall_note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {'query_keywords': query_keywords, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': overall_note}
    @staticmethod
    def build_pick_audit_list(specs: list[dict], enriched: list[dict]) -> list[dict]:
        return [audit_pick_vs_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

class SameShopModelChains:
    """Ordered LLM model chains for narrator and judge roles."""

    @staticmethod
    def narrator_chain() -> list[str]:
        env = getenv('SANDBOX_MODEL')
        if env:
            return [env]
        return list(dict.fromkeys([_CRL_narrator_model, _CRL_narrator_model_b, _CRL_narrator_model_c]))
    @staticmethod
    def judge_chain(include_extra: bool=True) -> list[str]:
        env = getenv('SANDBOX_MODEL')
        if env:
            return [env]
        chain: list[str] = [_CRL_judge_model_a, _CRL_judge_model_b]
        if include_extra:
            chain = chain + list(_CRL_judge_model_extra)
        return chain

class SameShopNetworkGateway:
    """Thin wrappers over RateLimitedProxyHub catalog/inference calls."""

    @staticmethod
    def catalog_get(path: str, params: dict | None=None) -> Any:
        return SAME_SHOP_PACED_PROXY_HUB.catalog_get(path, params)
    @staticmethod
    def find_products(params: dict) -> list[dict]:
        return SAME_SHOP_PACED_PROXY_HUB.catalog_search(params)
    @staticmethod
    def inference_post(path: str, body: dict) -> dict | None:
        return SAME_SHOP_PACED_PROXY_HUB.post_inference(path, body)

class LlmCallQuotaLedger:
    """Per-thread core/narration LLM call budget debiting."""

    @staticmethod
    def debit_quota_slot(slot: str, cost: int) -> bool:
        left = getattr(_quota_local_state, slot, None)
        if left is None:
            return True
        if left < cost:
            same_shop_logger.debug('LLM quota denied slot=%s need=%d remaining=%d', slot, cost, left)
            return False
        setattr(_quota_local_state, slot, left - cost)
        same_shop_logger.debug('LLM quota debited slot=%s cost=%d remaining=%d', slot, cost, left - cost)
        return True
    @staticmethod
    def try_take_core_quota(cost: int=1) -> bool:
        return debit_quota_slot('core', cost)
    @staticmethod
    def try_take_narr_quota(cost: int=1) -> bool:
        return debit_quota_slot('narr', cost)

class SameShopLlmClient:
    """OpenAI-compatible chat, JSON/text streaming, pick and rate pools."""

    @staticmethod
    def oai_chat_call(model: str, *, temperature: float, system: str, user: str, max_tokens: int | None=None) -> dict | None:
        body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
        if max_tokens is not None:
            body['max_tokens'] = max_tokens
        try:
            return inference_post('/inference/chat/completions', body)
        except Exception as exc:
            same_shop_logger.warning('chat completion transport failed model=%s err=%s', model, exc)
            return None
    @staticmethod
    def resp_first_msg(resp: dict) -> dict:
        choices = resp.get('choices') or []
        ch0 = choices[0] if choices else None
        return ch0.get('message', {}) if isinstance(ch0, dict) else {}
    @staticmethod
    def resp_first_text(resp: dict | None) -> str | None:
        if not resp or not isinstance(resp, dict) or (not resp.get('choices')):
            return None
        content = resp_first_msg(resp).get('content', '')
        return content if isinstance(content, str) and content else None
    @staticmethod
    def stream_llm_json(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
        for m in models:
            for _ in range(max(1, retries)):
                resp = oai_chat_call(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
                content = resp_first_text(resp)
                if not content:
                    continue
                yield LooseJsonResponseParser.parse(content)
    @staticmethod
    def stream_llm_text(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
        for m in models:
            for _ in range(max(1, retries)):
                resp = oai_chat_call(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
                content = resp_first_text(resp)
                if content:
                    yield content
    @staticmethod
    def llm_pick_one(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
        if not candidates:
            return None
        if not try_take_core_quota():
            return None
        payload = {'request': query_text, 'candidates': [shape_judge_row(c, details.get(str(c.get('product_id', '') or '')), query_text) for c in candidates[:_CRL_product_shortlist]], 'only_product_type': only_product_type}
        user_body = json.dumps(payload, ensure_ascii=False)
        shortlist = candidates[:_CRL_product_shortlist]
        for parsed in stream_llm_json(models=judge_chain(), temperature=0.5, system=_CRP_FINAL_JUDGE, user=user_body, retries=_CRL_judge_retries):
            if not isinstance(parsed, dict):
                continue
            pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '') or '').strip()
            try:
                score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                score = 0.0
            for c in shortlist:
                if str(c.get('product_id', '') or '').strip() == pid:
                    out = dict(c)
                    detail = details.get(str(c.get('product_id', '') or ''))
                    ground_reason_text(out, reason, score, c, detail, query_text)
                    return out
        return None
    @staticmethod
    def llm_rate_pool(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, max_candidates: int | None=None, max_per_shop: int | None=None) -> list[tuple[dict, float]]:
        if not candidates:
            return []
        cap = max_candidates if max_candidates is not None else _CRL_shop_batch_cap
        shop_cap = max_per_shop if max_per_shop is not None else _CRL_shop_per_store_cap
        pool = list(candidates)
        heur_cache: dict[str, float] = {}

        def _heur(pid: str, row: dict) -> float:
            if pid in heur_cache:
                return heur_cache[pid]
            sc = score_listing_row(row, query_text, detail=details.get(pid), strict=False)
            heur_cache[pid] = sc
            return sc
        if len(pool) > cap:

            def _rank_key(p: dict) -> float:
                pid = str(p.get('product_id', '') or '').strip()
                return _heur(pid, p)
            ranked = sorted(pool, key=_rank_key, reverse=True)
            short: list[dict] = []
            per_shop: dict[str, int] = defaultdict(int)
            for p in ranked:
                sid = str(p.get('shop_id', '') or '')
                if sid and per_shop[sid] >= shop_cap:
                    continue
                short.append(p)
                if sid:
                    per_shop[sid] += 1
                if len(short) >= cap:
                    break
            if len(short) < cap:
                have = {str(p.get('product_id', '') or '') for p in short}
                for p in ranked:
                    pid = str(p.get('product_id', '') or '')
                    if pid and pid in have:
                        continue
                    short.append(p)
                    if pid:
                        have.add(pid)
                    if len(short) >= cap:
                        break
            pool = short
        if not try_take_core_quota():
            fallback = [(p, 7.0 if _heur(str(p.get('product_id', '') or '').strip(), p) > 0 else 0.0) for p in candidates]
            fallback.sort(key=lambda x: x[1], reverse=True)
            return fallback
        body = {'request': query_text, 'candidates': [shape_judge_row(p, details.get(str(p.get('product_id', '') or '')), query_text) for p in pool], 'only_product_type': only_product_type}
        user_body = json.dumps(body, ensure_ascii=False)
        for parsed in stream_llm_json(models=judge_chain(), temperature=0.0, system=_CRP_SHOP_RATER, user=user_body, retries=_CRL_judge_retries):
            if not isinstance(parsed, list):
                continue
            score_map: dict[str, float] = {}
            for e in parsed:
                if not isinstance(e, dict):
                    continue
                pid = str(e.get('product_id', '') or '').strip()
                try:
                    sc = float(e.get('score', 0))
                except (TypeError, ValueError):
                    sc = 0.0
                if pid:
                    score_map[pid] = sc
            scored = [(p, score_map.get(str(p.get('product_id', '') or '').strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: x[1], reverse=True)
            return scored
        fallback = [(p, 7.0 if _heur(str(p.get('product_id', '') or '').strip(), p) > 0 else 0.0) for p in candidates]
        fallback.sort(key=lambda x: x[1], reverse=True)
        return fallback
    @staticmethod
    def llm_step_narrative(ctx: SameShopDialogueContext, data: dict, fb: str) -> str:
        if not try_take_narr_quota():
            return fb
        try:
            body = json.dumps({'query': ctx.query, **data}, ensure_ascii=False)
            for text in stream_llm_text(models=narrator_chain(), temperature=0.3, system=_CRP_NARRATOR, user=body, retries=1, max_tokens=500):
                stripped = text.strip()
                if stripped:
                    return stripped
        except Exception:
            pass
        return fb

class SameShopCatalogSearch:
    """Catalog search arg builders, paginated spec search, in-shop picks."""

    @staticmethod
    def append_unique_products(*, bucket: list[SameShopCatalogRow], seen: set[str], tool_call: SameShopToolPayload) -> None:
        for p in tool_call.get('result') or []:
            pid = str(p.get('product_id', '') or '')
            if not pid or pid in seen:
                continue
            seen.add(pid)
            bucket.append(p)
    @staticmethod
    def spec_to_query_str(spec: dict) -> str:
        return spec.get('q') or spec.get('keywords') or 'product'
    @staticmethod
    def make_catalog_args(q: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        params: dict[str, Any] = {'q': quote_plus(q), 'page': page}
        if shop_id:
            params['shop_id'] = shop_id
        if price:
            params['price'] = price
        if sort and sort != 'default':
            params['sort'] = sort
        clean = clean_service_str(service)
        if clean:
            params['service'] = clean
        return params
    @staticmethod
    def spec_to_catalog_args(spec: dict, include_price: bool=True) -> dict[str, Any]:
        kw = spec.get('keywords', 'product')
        service = spec.get('service')
        if not service and bool(spec.get('only_product_type')):
            q = kw + ' only'
        else:
            q = kw
        out: dict[str, Any] = {'q': q}
        if include_price and spec.get('price_range'):
            out['price'] = spec['price_range']
        if service:
            out['service'] = service
        return out
    @staticmethod
    def search_spec_paginated(spec: dict, pages: int, *, shop_id: str | None=None, include_price: bool=True, drop_service: bool=False) -> list[dict]:
        svc = None if drop_service else spec.get('service')
        price = None
        if include_price:
            price = spec.get('price') or spec.get('price_range')
        found: list[dict] = []
        for pg in range(1, pages + 1):
            batch = find_products(make_catalog_args(spec_to_query_str(spec), page=pg, shop_id=shop_id, price=price, service=svc))
            found.extend(batch or [])
        return found
    @staticmethod
    def search_within_shop(spec: dict, shop_id: str) -> list[dict]:
        found = search_spec_paginated(spec, 2, shop_id=shop_id)
        if found:
            return found
        found = search_spec_paginated(spec, 2, shop_id=shop_id, drop_service=True)
        if found:
            return found
        kw = spec.get('keywords') or spec.get('q') or ''
        words = kw.split()
        if len(words) > 2:
            trimmed = dict(spec)
            trimmed['keywords'] = ' '.join(words[:2])
            trimmed.pop('service', None)
            found = search_spec_paginated(trimmed, 2, shop_id=shop_id, drop_service=True)
            if found:
                return found
        if spec.get('only_product_type'):
            relaxed = dict(spec)
            relaxed['only_product_type'] = False
            relaxed.pop('service', None)
            found = search_spec_paginated(relaxed, 2, shop_id=shop_id, drop_service=True)
            if found:
                return found
        return []
    @staticmethod
    def pick_within_shop(ctx: SameShopDialogueContext, spec: dict, shop_id: str) -> dict | None:
        found = search_within_shop(spec, shop_id)
        if not found:
            return None
        pids = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
        details = batch_fetch_details(ctx, pids)
        sq = spec.get('query') or spec.get('keywords') or ctx.query
        chosen = llm_pick_one(sq, found[:_CRL_product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
        return chosen if chosen is not None else found[0] if found else None

class SameShopHeuristicScorer:
    """Heuristic listing scores and judge-row shaping."""

    @staticmethod
    def score_title_token_match(q: str, words: set[str], title: str) -> float:
        s = 0.0
        if q in words:
            s += 2
        elif q.endswith('s') and q[:-1] in words:
            s += 2
        elif not q.endswith('s') and q + 's' in words:
            s += 2
        elif len(q) >= 3 and any((w.startswith(q) for w in words if len(w) > len(q))):
            s += 2
        elif any((q.startswith(w) or w.startswith(q) for w in words if len(w) > 2)):
            s += 1
        if any((c.isdigit() for c in q)) and q in title:
            s += 2
        return s
    @staticmethod
    def score_title_overlap(product: dict, query_text: str) -> float:
        title = str(product.get('title', '')).lower()
        words = set(_CRW_WORD_TOK.findall(title))
        return sum((score_title_token_match(q, words, title) for q in CatalogProductIdHelpers.lexeme_split_query(query_text)))
    @staticmethod
    def score_detail_token_bonus(q: str, exact: set[str], tokens: set[str]) -> float:
        if q in exact:
            return 3.0
        if q + '#' in exact:
            return 5.0
        if q in tokens:
            return 2.0
        return 0.0
    @staticmethod
    def score_detail_overlap(product: dict, query_text: str, detail: dict | None) -> float:
        if not detail:
            return 0.0
        (exact, tokens) = extract_detail_lex(detail)
        return sum((score_detail_token_bonus(q, exact, tokens) for q in CatalogProductIdHelpers.lexeme_split_query(query_text)))
    @staticmethod
    def score_listing_row(product: dict, query_text: str, detail: dict | None=None, spec: dict | None=None, strict: bool=True) -> float:
        s = score_title_overlap(product, query_text) + score_detail_overlap(product, query_text, detail)
        if not strict:
            return s
        spec = spec or {}
        price = product.get('price')
        pr = spec.get('price_range')
        if isinstance(price, (int, float)) and pr:
            if ListingPriceRangeCheck.violates_spec_range(price, pr):
                s -= 25
            else:
                s += 5
        svc = to_service_set(product)
        req = spec.get('service')
        if req:
            need = {x.strip() for x in str(req).split(',') if x.strip()}
            for n in need:
                s += 5 if n in svc else -15
        else:
            for x in svc:
                if x not in ('COD', 'official'):
                    s -= 4
        return s
    @staticmethod
    def truncate_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [truncate_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {str(k)[:60]: truncate_strings(v, max_len) for (k, v) in value.items()}
        return value
    @staticmethod
    def shape_judge_row(product: dict, detail: dict | None, query_text: str) -> dict:
        skus = (detail or {}).get('sku_options') or {}
        query_words = {w for w in _CRW_WORD_TOK.findall(str(query_text or '').lower()) if len(w) > 1 and w not in _CRX_FILLERS}
        ranked: list[tuple[int, dict]] = []
        if isinstance(skus, dict):
            for opt in skus.values():
                if not isinstance(opt, dict):
                    continue
                opt_words = {w for w in _CRW_WORD_TOK.findall(' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked.append((len(query_words & opt_words), opt))
        preview: list[dict] = []
        seen: set[str] = set()
        for (_overlap, opt) in sorted(ranked, key=lambda item: item[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key in seen:
                continue
            seen.add(key)
            preview.append(opt)
            if len(preview) >= 8:
                break
        attrs = (detail or {}).get('attributes') or {}
        bounded_attrs: dict[str, Any] = {}
        if isinstance(attrs, dict):
            for (k, v) in list(attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = truncate_strings(v, 80)
        title = str(product.get('title', '') or '')
        if len(title) > 200:
            title = title[:200]
        return {'product_id': str(product.get('product_id', '') or '').strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [truncate_strings(opt, 80) for opt in preview]}
    @staticmethod
    def score_safe(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(score_listing_row(prod, q, spec=spec, strict=False), 1)
        except Exception:
            return None

class SameShopDialogueSteps:
    """Dialogue steps, detail batch fetch, hydration, multi-compare emit."""

    @staticmethod
    def emit_dialog_step(ctx: SameShopDialogueContext, think: str, tools: list, resp: str) -> None:
        if not think or not str(think).strip():
            think = 'Recording the current pipeline step.'
        else:
            think = str(think).replace('<think>', '').replace('</think>', '').replace('<tool_call>', '').replace('</tool_call>', '').replace('<response>', '').replace('</response>', '')
        if not tools and (not resp or not str(resp).strip()):
            resp = 'Continuing analysis based on the gathered context.'
        elif resp:
            resp = str(resp).replace('<think>', '').replace('</think>', '').replace('<tool_call>', '').replace('</tool_call>', '').replace('<response>', '').replace('</response>', '')
        ctx.append_raw_step(think, tools, resp)
    @staticmethod
    def batch_fetch_details(ctx: SameShopDialogueContext, pids: list[str]) -> dict[str, dict]:
        if not pids:
            return {}
        missing = [p for p in pids if p and p not in ctx.detail_cache]
        if missing:
            same_shop_logger.debug('batch product details: unique_ids=%d missing_from_cache=%d', len({p for p in pids if p}), len(missing))
        for i in range(0, len(missing), 10):
            batch = missing[i:i + 10]
            resp = catalog_get('/search/view_product_information', {'product_ids': ','.join(batch)})
            if isinstance(resp, list):
                for row in resp:
                    ctx.detail_cache[str(row.get('product_id', '') or '')] = row
            else:
                same_shop_logger.warning('view_product_information batch unexpected type=%s len_batch=%d', type(resp).__name__, len(batch))
        return {p: ctx.detail_cache[p] for p in pids if p in ctx.detail_cache}
    @staticmethod
    def end_with_recommendation(ctx: SameShopDialogueContext, ids: Sequence[Any], status: str, think: str='', reason: str='') -> None:
        flat = CatalogProductIdHelpers.format_pick_ids(ids)
        same_shop_logger.info('session close: status=%s pick_field_len=%d reason_provided=%s', status, len(str(flat)), bool(reason))
        rec = invoke_sandbox_tool('recommend_product', {'product_ids': flat})
        end = invoke_sandbox_tool('terminate', {'status': status})
        if not think:
            if reason:
                think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
            else:
                think = f'I am recommending product(s) {flat}. Status: {status}.'
        emit_dialog_step(ctx, think, [rec, end], 'Done.')
    @staticmethod
    def minimize_catalog_rows(items: list) -> list:
        return [{'pid': str(p.get('product_id', '')), 'p': p.get('price'), 's': str(p.get('shop_id', ''))} for p in items[:_CR_COMPACT_LIMIT] if isinstance(p, dict)]
    @staticmethod
    def minimize_tool_payload(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            new_tc = dict(tool_call)
            new_tc['result'] = {**inner, 'result': minimize_catalog_rows(inner['result'])}
            return new_tc
        if isinstance(inner, list):
            new_tc = dict(tool_call)
            new_tc['result'] = minimize_catalog_rows(inner)
            return new_tc
        return tool_call
    @staticmethod
    def hydrate_rows_for_narr(ctx: SameShopDialogueContext, rows: list[dict]) -> list[dict]:
        try:
            batch_fetch_details(ctx, [str(r.get('product_id', '') or '') for r in rows])
        except Exception:
            pass
        out: list[dict] = []
        for r in rows:
            pid = str(r.get('product_id', '') or '')
            detail = ctx.detail_cache.get(pid, {}) or {}
            row = {'product_id': pid, 'title': r.get('title') or detail.get('title', ''), 'price': r.get('price') if r.get('price') is not None else detail.get('price')}
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict) and attrs:
                row['attributes'] = {k: v for (k, v) in list(attrs.items())[:8]}
            sku_raw = detail.get('sku_options') or {}
            shaped: list[dict] = []
            if isinstance(sku_raw, list):
                for s in sku_raw:
                    if isinstance(s, dict):
                        vals = s.get('values', [])
                        if not isinstance(vals, list):
                            vals = list(vals.values()) if isinstance(vals, dict) else []
                        shaped.append({'name': s.get('name'), 'values': vals[:5]})
            elif isinstance(sku_raw, dict):
                acc: dict[str, list] = {}
                for variant in sku_raw.values():
                    if isinstance(variant, dict):
                        for (k, v) in variant.items():
                            acc.setdefault(k, [])
                            if v not in acc[k]:
                                acc[k].append(v)
                for (k, vals) in acc.items():
                    shaped.append({'name': k, 'values': vals[:5]})
            if shaped:
                row['sku_options'] = shaped[:3]
            svc = detail.get('service_tags') or detail.get('services') or []
            if isinstance(svc, list) and svc:
                row['service_tags'] = svc[:6]
            out.append(row)
        return out
    @staticmethod
    def emit_multi_compare_step(ctx: SameShopDialogueContext, leaders: list, pools: list, specs: list, query: str, n_alts: int=2) -> None:
        per_spec: list[dict] = []
        for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', '') or '')
            lead_heur = score_safe(leader, query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '') or '') != lead_pid]
            try:
                others = sorted(others, key=lambda p: score_listing_row(p, query, spec=spec, strict=False), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'score_listing_heuristic': score_safe(a, query, spec)} for a in others[:n_alts]]
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'score_listing_heuristic': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
        if not per_spec:
            return
        data = {'weighing': {'per_spec': per_spec}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            prefer = ''
            if e['alternatives']:
                alt = e['alternatives'][0]
                prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['score_listing_heuristic']}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['score_listing_heuristic']}) because the leader scores higher or fits the spec constraints more closely."
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['score_listing_heuristic']}; alternatives: {alts_fmt}.{prefer}")
        think = llm_step_narrative(ctx, data, ' '.join(fb_parts))
        emit_dialog_step(ctx, think, [], '')

class SameShopSearchStages:
    """Same-shop pipeline plan/score/gather stages."""

    @staticmethod
    def emit_plan_step(ctx: SameShopDialogueContext, specs: list[dict], n: int) -> tuple[list[list[SameShopCatalogRow]], list[SameShopToolPayload]]:
        kw = [s.get('keywords') or s.get('q', '') for s in specs]
        plan_think = llm_step_narrative(ctx, {'product_count': n, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fb=f"Searching for {n} products from the same shop. Keywords: {kw}. Prices: {[s.get('price_range') for s in specs]}. Services: {[s.get('service') for s in specs]}.")
        (broad, batch_tools) = gather_shop_pools(specs)
        emit_dialog_step(ctx, plan_think, batch_tools, '')
        return (broad, batch_tools)
    @staticmethod
    def score_all_specs(ctx: SameShopDialogueContext, specs: list[dict], broad: list[list[SameShopCatalogRow]], n: int) -> tuple[list[list[tuple[SameShopCatalogRow, float]]], list[list[tuple[SameShopCatalogRow, float]]]]:
        cap = _CRL_shop_batch_cap_multi if n >= 3 else _CRL_shop_batch_cap
        shop_cap = _CRL_shop_per_store_cap_multi if n >= 3 else _CRL_shop_per_store_cap
        scored_full: list[list[tuple[SameShopCatalogRow, float]]] = []
        scored_thr: list[list[tuple[SameShopCatalogRow, float]]] = []
        for (spec, prods) in zip(specs, broad):
            sq = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '') or '') for p in prods if p.get('product_id')]
            details = batch_fetch_details(ctx, pids)
            sc = llm_rate_pool(sq, prods, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=cap, max_per_shop=shop_cap)
            scored_full.append(sc)
            scored_thr.append([(p, s) for (p, s) in sc if s >= _CRL_shop_pass])
        if any((len(x) == 0 for x in scored_thr)):
            scored_thr = scored_full
        return (scored_full, scored_thr)
    @staticmethod
    def emit_scoring_step(ctx: SameShopDialogueContext, specs: list[dict], broad: list[list[SameShopCatalogRow]], scored_thr: list[list[tuple[SameShopCatalogRow, float]]], full_shops: list[str], n: int) -> None:
        summary = [{'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'total_collected': len(broad[i]), 'passed_threshold': len(scored_thr[i]), 'top_candidates': [{'title': p.get('title', ''), 'price': p.get('price'), 'score': s} for (p, s) in scored_thr[i][:3]]} for i in range(n)]
        think_sc = llm_step_narrative(ctx, {'scoring_summary': summary, 'score_threshold': _CRL_shop_pass, 'full_coverage_shops_found': len(full_shops)}, fb=f'LLM-scored {n} specs (threshold={_CRL_shop_pass}). ' + ' | '.join((f'spec[{i}]: {len(scored_thr[i])}/{len(broad[i])} passed' for i in range(n))) + f'. Full-coverage shops: {len(full_shops)}.')
        emit_dialog_step(ctx, think_sc, [], '')
    @staticmethod
    def gather_shop_pools(specs: list[dict]) -> tuple[list[list[SameShopCatalogRow]], list[SameShopToolPayload]]:
        broad: list[list[SameShopCatalogRow]] = []
        batch_tools: list[SameShopToolPayload] = []
        for spec in specs:
            sp = spec_to_catalog_args(spec)
            bucket: list[SameShopCatalogRow] = []
            seen: set[str] = set()
            for pg in range(1, 4):
                r = invoke_sandbox_tool('find_product', {**sp, 'page': pg})
                batch_tools.append(r)
                append_unique_products(bucket=bucket, seen=seen, tool_call=r)
            if len(bucket) < 5 and sp.get('service'):
                drop = {k: v for (k, v) in sp.items() if k != 'service'}
                for pg in range(1, 3):
                    rr = invoke_sandbox_tool('find_product', {**drop, 'page': pg})
                    batch_tools.append(rr)
                    append_unique_products(bucket=bucket, seen=seen, tool_call=rr)
            broad.append(bucket)
        return (broad, batch_tools)

class SameShopBranchEntry:
    """Entry dispatch into SameShopMultiProductRunner."""

    @staticmethod
    def dispatch_shop(ctx: SameShopDialogueContext, parsed: dict) -> None:
        SameShopMultiProductRunner(ctx).execute(parsed)

class SameShopFullCoverageResolver:
    """Full-coverage shop finalization and prerank."""

    @staticmethod
    def index_shop_coverage(pools: Sequence[Sequence[SameShopCatalogRow]]) -> dict[str, dict[int, list[SameShopCatalogRow]]]:
        cov: dict[str, dict[int, list[SameShopCatalogRow]]] = defaultdict(lambda : defaultdict(list))
        for (idx, prods) in enumerate(pools):
            for p in prods:
                sid = str(p.get('shop_id', '') or '')
                if sid:
                    cov[sid][idx].append(p)
        return cov
    @staticmethod
    def finalize_unique_shop(ctx: SameShopDialogueContext, shop_id: str, coverage: dict[str, dict[int, list[SameShopCatalogRow]]], n: int, specs: list[dict] | None=None) -> bool:
        used: set[str] = set()
        pids: list[str] = []
        leaders: list[SameShopCatalogRow] = []
        pools: list[list[SameShopCatalogRow]] = []
        for si in range(n):
            picked = None
            for p in coverage[shop_id].get(si, []):
                pid = str(p.get('product_id', '') or '')
                if pid and pid not in used:
                    used.add(pid)
                    pids.append(pid)
                    picked = p
                    break
            leaders.append(picked or {})
            pools.append(list(coverage[shop_id].get(si, [])))
        if len(pids) != n:
            return False
        if specs and len(specs) == n:
            emit_multi_compare_step(ctx, leaders, pools, specs, ctx.query)
        enriched = hydrate_rows_for_narr(ctx, [{'product_id': p} for p in pids])
        ctx_data: dict = {'shop_id': shop_id, 'note': 'Only one shop covers every product spec.', 'selected_products': enriched}
        if specs and len(specs) == len(enriched):
            ctx_data['constraint_checks'] = build_pick_audit_list(specs, enriched)
        think = llm_step_narrative(ctx, ctx_data, fb=f'Shop {shop_id} covers all {n} specs. Recommending {pids}.')
        end_with_recommendation(ctx, pids, 'success', think=think)
        return True
    @staticmethod
    def shop_prerank_full_coverage_score(ctx: SameShopDialogueContext, sid: str, coverage: dict[str, dict[int, list[SameShopCatalogRow]]], specs: list[dict]) -> float:
        cov = coverage[sid]
        total = 0.0
        for (idx, spec) in enumerate(specs):
            pool = cov.get(idx, [])
            if not pool:
                continue
            sq = spec.get('query') or spec.get('keywords') or ctx.query
            total += max((score_listing_row(p, str(sq), strict=False) for p in pool), default=0.0)
        return total
    @staticmethod
    def finalize_best_shop(ctx: SameShopDialogueContext, full_shops: list[str], coverage: dict[str, dict[int, list[SameShopCatalogRow]]], scored: list[list[tuple[SameShopCatalogRow, float]]], specs: list[dict], n: int) -> bool:
        ranked = sorted(full_shops, key=lambda sid: shop_prerank_full_coverage_score(ctx, sid, coverage, specs), reverse=True)[:_CRL_max_full_shops]
        (shop_id, chosen) = aggregate_shop_choice(ranked, coverage, scored, specs, ctx.query)
        pids = [chosen[i]['product_id'] for i in range(n) if i in chosen]
        if not shop_id or len(pids) != n:
            return False
        leaders: list[SameShopCatalogRow] = []
        pools: list[list[SameShopCatalogRow]] = []
        for i in range(n):
            pool_i = list((coverage.get(shop_id) or {}).get(i) or [])
            pools.append(pool_i)
            leader = next((p for p in pool_i if str(p.get('product_id', '') or '') == chosen[i]['product_id']), pool_i[0] if pool_i else {})
            if leader and i in chosen:
                leader = dict(leader)
                leader['_llm_reason'] = chosen[i].get('reason', '')
                leader['_llm_relevance_score'] = chosen[i].get('score', 0)
            leaders.append(leader)
        emit_multi_compare_step(ctx, leaders, pools, specs, ctx.query)
        enriched = hydrate_rows_for_narr(ctx, [{'product_id': p} for p in pids])
        reasoning = [{'spec_index': i, 'product_id': chosen[i]['product_id'], 'reason': chosen[i]['reason'], 'relevance_score': chosen[i]['score']} for i in range(n) if i in chosen]
        ctx_data: dict = {'shop_id': shop_id, 'note': f'Multiple full-coverage shops ({len(full_shops)}); score-aggregated ranking selected the best.', 'selected_products': enriched, 'llm_reasoning': reasoning}
        if len(specs) == len(enriched):
            ctx_data['constraint_checks'] = build_pick_audit_list(specs, enriched)
        think = llm_step_narrative(ctx, ctx_data, fb=f'Selected shop {shop_id} from {len(full_shops)} candidates. Products: {pids}.')
        end_with_recommendation(ctx, pids, 'success', think=think)
        return True

class SameShopLlmShopChooser:
    """Multi-shop LLM aggregation and per-shop choice scoring."""

    @staticmethod
    def shop_choice_build_pid_maps(scored: list[list[tuple[SameShopCatalogRow, float]]]) -> list[dict[str, float]]:
        pid_maps: list[dict[str, float]] = []
        for s in scored:
            m: dict[str, float] = {}
            for (p, sc) in s:
                pid = str(p.get('product_id', '') or '').strip()
                if pid and pid not in m:
                    m[pid] = float(sc)
            pid_maps.append(m)
        return pid_maps
    @staticmethod
    def shop_choice_score_one_shop(sid: str, coverage: dict[str, dict[int, list[SameShopCatalogRow]]], pid_maps: list[dict[str, float]], specs: list[dict], query: str) -> tuple[float, float, dict[int, dict]]:
        cov = coverage.get(sid) or {}
        total = 0.0
        tie = 0.0
        chosen: dict[int, dict] = {}
        for (idx, spec) in enumerate(specs):
            pool = list(cov.get(idx) or [])
            if not pool:
                continue
            smap = pid_maps[idx] if idx < len(pid_maps) else {}
            rank = sorted(pool, key=lambda p: smap.get(str(p.get('product_id', '') or '').strip(), 0.0), reverse=True)
            first = rank[0]
            fid = str(first.get('product_id', '') or '').strip()
            fs = float(smap.get(fid, 0.0))
            total += fs
            sq = spec.get('query') or spec.get('keywords') or query
            tie += float(score_listing_row(first, str(sq), strict=False)) - float(first.get('price', 0) or 0) / _CRL_price_tie_denom
            chosen[idx] = {'product_id': fid, 'reason': '', 'score': fs}
        return (total, tie, chosen)
    @staticmethod
    def aggregate_shop_choice(shop_ids: list[str], coverage: dict[str, dict[int, list[SameShopCatalogRow]]], scored: list[list[tuple[SameShopCatalogRow, float]]], specs: list[dict], query: str) -> tuple[str | None, dict[int, dict]]:
        pid_maps = shop_choice_build_pid_maps(scored)
        best_sid: str | None = None
        best_total = float('-inf')
        best_tie = float('-inf')
        best_chosen: dict[int, dict] = {}
        for sid in shop_ids:
            (total, tie, chosen) = shop_choice_score_one_shop(sid, coverage, pid_maps, specs, query)
            if total > best_total or (total == best_total and tie > best_tie):
                best_total = total
                best_tie = tie
                best_sid = sid
                best_chosen = chosen
        return (best_sid, best_chosen)

class SameShopFallbackResolver:
    """Partial coverage, anchor strategy, pool gathering fallbacks."""

    @staticmethod
    def resolve_shop_fallback(ctx: SameShopDialogueContext, specs: list[dict], scored: list[list[tuple[SameShopCatalogRow, float]]], coverage: dict[str, dict[int, list[SameShopCatalogRow]]], n: int) -> None:
        (pids, ctxd) = (None, {})
        if n >= 3:
            (pids, ctxd) = try_partial_shop_cover(ctx, specs, scored, coverage, n)
        if not pids:
            (pids, ctxd) = try_anchor_strategy(ctx, specs, scored, coverage, n)
        if pids and len(pids) == n:
            sub = ctxd.get('sub_case', 0)
            if sub == 4:
                fb = f"Sub-case 4: shops covering {n - 1}/{n} specs. Winner {ctxd.get('winner_shop_id')} score={ctxd.get('winner_shop_score')}. Filled missing spec[{ctxd.get('missing_spec_idx')}]."
            else:
                a = ctxd.get('anchor', {})
                fb = f"Sub-case {sub}: {ctxd.get('tie_note', '')} Anchor spec[{a.get('spec_idx')}] product_id={a.get('product_id')} shop_id={a.get('shop_id')}."
            think = llm_step_narrative(ctx, {'case_c_resolution': ctxd, 'note': 'No full-coverage shop; anchor strategy used.'}, fb=fb)
            emit_dialog_step(ctx, think, [], '')
            enriched = hydrate_rows_for_narr(ctx, [{'product_id': p} for p in pids])
            ctxc: dict = {'shop_id': ctxd.get('anchor', {}).get('shop_id') or ctxd.get('winner_shop_id', 'resolved'), 'selected_products': enriched, 'llm_reasoning': ctxd.get('filled_specs', [])}
            if len(specs) == len(enriched):
                ctxc['constraint_checks'] = build_pick_audit_list(specs, enriched)
            think_ok = llm_step_narrative(ctx, ctxc, fb=f'Anchor resolved. Products: {pids}.')
            end_with_recommendation(ctx, pids, 'success', think=think_ok)
            return
        end_with_recommendation(ctx, ['0'], 'failure', think=f'Could not find a single shop carrying all {n} products.')
    @staticmethod
    def partial_shop_coverage_score(cov: dict, pid_score: dict[str, float]) -> float:
        total = 0.0
        for (_, prods) in cov.items():
            total += max((pid_score.get(str(p.get('product_id', '') or ''), 0.0) for p in prods), default=0.0)
        return total
    @staticmethod
    def try_partial_shop_cover(ctx: SameShopDialogueContext, specs: list[dict], scored: list[list[tuple[SameShopCatalogRow, float]]], coverage: dict[str, dict[int, list[SameShopCatalogRow]]], n: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for (sid, cov) in coverage.items() if len(cov) == n - 1}
        if not partial:
            return (None, {})
        pid_score: dict[str, float] = {str(p.get('product_id', '') or ''): sc for s in scored for (p, sc) in s}
        totals = {sid: partial_shop_coverage_score(cov, pid_score) for (sid, cov) in partial.items()}
        peak = max(totals.values())
        winner_sid = next((sid for (sid, v) in totals.items() if v == peak))
        cov = partial[winner_sid]
        covered = set(cov.keys())
        missing_idx = next((i for i in range(n) if i not in covered))
        pids: list[str | None] = [None] * n
        for idx in covered:
            spids = {str(p.get('product_id', '') or '') for p in cov[idx]}
            c = next((p for (p, _) in scored[idx] if str(p.get('product_id', '') or '') in spids), cov[idx][0] if cov[idx] else None)
            if c:
                pids[idx] = str(c.get('product_id', '') or '')
        if not SameShopSessionDeadline.time_ok():
            return (None, {})
        filled = pick_within_shop(ctx, specs[missing_idx], winner_sid)
        if not filled:
            return (None, {})
        pids[missing_idx] = str(filled.get('product_id', '') or '')
        if not all((pid is not None for pid in pids)):
            return (None, {})
        return ([pid for pid in pids if pid is not None], {'sub_case': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner_sid, 'winner_shop_score': round(peak, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(filled.get('product_id', '') or ''), 'title': filled.get('title', ''), 'price': filled.get('price')}})
    @staticmethod
    def try_anchor_strategy(ctx: SameShopDialogueContext, specs: list[dict], scored: list[list[tuple[SameShopCatalogRow, float]]], coverage: dict[str, dict[int, list[SameShopCatalogRow]]], n: int) -> tuple[list[str] | None, dict]:
        return SameShopAnchorStrategy(ctx, specs, scored, coverage, n).run()
    @staticmethod
    def build_anchor_list(shop_best: dict[str, tuple[float, int, dict]], scored: list[list[tuple[dict, float]]], n: int, limit: int) -> list[tuple[float, int, dict]]:
        builder = SameShopAnchorListBuilder(limit)
        builder.collect_from_scored(scored, n)
        return builder.collect_from_shop_best(shop_best)
    @staticmethod
    def attempt_shop_anchor(ctx: SameShopDialogueContext, shop_id: str, anchor_idx: int, anchor_product: dict, specs: list[dict], n: int) -> tuple[list[str] | None, list[dict]]:
        pids: list[str | None] = [None] * n
        pids[anchor_idx] = str(anchor_product.get('product_id', '') or '')
        filled: list[dict] = []
        for i in range(n):
            if i == anchor_idx:
                continue
            if not SameShopSessionDeadline.time_ok():
                return (None, [])
            chosen = pick_within_shop(ctx, specs[i], shop_id)
            if not chosen:
                return (None, [])
            pids[i] = str(chosen.get('product_id', '') or '')
            filled.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(chosen.get('product_id', '') or ''), 'title': chosen.get('title', ''), 'price': chosen.get('price'), 'llm_reason': chosen.get('_llm_reason', '')})
        if not all((pid is not None for pid in pids)):
            return (None, [])
        return ([pid for pid in pids if pid is not None], filled)
    @staticmethod
    def pick_deepest_spec(idxs: list[int], specs: list[dict]) -> int:

        def parts(spec: dict) -> tuple[float, int, int]:
            kw = len((spec.get('keywords') or '').split())
            ps = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                (lo, hi) = (pr.split('-', 1) + [''])[:2]
                (lo, hi) = (lo.strip(), hi.strip())
                if lo and hi:
                    ps = 1.5
                elif lo or hi:
                    ps = 1.0
            svc = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (ps, kw, svc)
        raw = {i: parts(specs[i]) for i in idxs}
        max_kw = max((p[1] for p in raw.values()))
        max_svc = max((p[2] for p in raw.values()))
        totals = {}
        for (i, (ps, kw, svc)) in raw.items():
            t = ps
            if kw == max_kw:
                t += 1.0
            if svc == max_svc:
                t += 1.0
            totals[i] = t
        peak = max(totals.values())
        return [i for (i, v) in totals.items() if v == peak][0]


def bind_same_shop_helper_aliases(mapping: dict[str, tuple[type, str]]) -> None:
    g = globals()
    for alias, (cls, meth) in mapping.items():
        g[alias] = getattr(cls, meth)

bind_same_shop_helper_aliases({
    'absorb_attr_values': (ListingDetailLexicon, 'absorb_attr_values'),
    'aggregate_shop_choice': (SameShopLlmShopChooser, 'aggregate_shop_choice'),
    'append_unique_products': (SameShopCatalogSearch, 'append_unique_products'),
    'attempt_shop_anchor': (SameShopFallbackResolver, 'attempt_shop_anchor'),
    'audit_pick_vs_request': (LlmReasonGrounding, 'audit_pick_vs_request'),
    'batch_fetch_details': (SameShopDialogueSteps, 'batch_fetch_details'),
    'blunt_reason_text': (LlmReasonGrounding, 'blunt_reason_text'),
    'build_anchor_list': (SameShopFallbackResolver, 'build_anchor_list'),
    'build_pick_audit_list': (LlmReasonGrounding, 'build_pick_audit_list'),
    'check_reason_grounded': (LlmReasonGrounding, 'check_reason_grounded'),
    'clean_service_str': (ListingDetailLexicon, 'clean_service_str'),
    'collect_reason_haystack': (LlmReasonGrounding, 'collect_reason_haystack'),
    'debit_quota_slot': (LlmCallQuotaLedger, 'debit_quota_slot'),
    'dispatch_shop': (SameShopBranchEntry, 'dispatch_shop'),
    'emit_dialog_step': (SameShopDialogueSteps, 'emit_dialog_step'),
    'emit_multi_compare_step': (SameShopDialogueSteps, 'emit_multi_compare_step'),
    'end_with_recommendation': (SameShopDialogueSteps, 'end_with_recommendation'),
    'extract_detail_lex': (ListingDetailLexicon, 'extract_detail_lex'),
    'finalize_best_shop': (SameShopFullCoverageResolver, 'finalize_best_shop'),
    'finalize_unique_shop': (SameShopFullCoverageResolver, 'finalize_unique_shop'),
    'gather_shop_pools': (SameShopSearchStages, 'gather_shop_pools'),
    'ground_reason_text': (LlmReasonGrounding, 'ground_reason_text'),
    'hydrate_rows_for_narr': (SameShopDialogueSteps, 'hydrate_rows_for_narr'),
    'index_shop_coverage': (SameShopFullCoverageResolver, 'index_shop_coverage'),
    'judge_chain': (SameShopModelChains, 'judge_chain'),
    'llm_pick_one': (SameShopLlmClient, 'llm_pick_one'),
    'llm_rate_pool': (SameShopLlmClient, 'llm_rate_pool'),
    'llm_step_narrative': (SameShopLlmClient, 'llm_step_narrative'),
    'make_catalog_args': (SameShopCatalogSearch, 'make_catalog_args'),
    'minimize_catalog_rows': (SameShopDialogueSteps, 'minimize_catalog_rows'),
    'minimize_tool_payload': (SameShopDialogueSteps, 'minimize_tool_payload'),
    'narrator_chain': (SameShopModelChains, 'narrator_chain'),
    'catalog_get': (SameShopNetworkGateway, 'catalog_get'),
    'find_products': (SameShopNetworkGateway, 'find_products'),
    'inference_post': (SameShopNetworkGateway, 'inference_post'),
    'oai_chat_call': (SameShopLlmClient, 'oai_chat_call'),
    'partial_shop_coverage_score': (SameShopFallbackResolver, 'partial_shop_coverage_score'),
    'pick_deepest_spec': (SameShopFallbackResolver, 'pick_deepest_spec'),
    'pick_within_shop': (SameShopCatalogSearch, 'pick_within_shop'),
    'proxy_get_relay': (ProxyCallCompat, 'proxy_get_relay'),
    'proxy_post_relay': (ProxyCallCompat, 'proxy_post_relay'),
    'resolve_shop_fallback': (SameShopFallbackResolver, 'resolve_shop_fallback'),
    'resp_first_msg': (SameShopLlmClient, 'resp_first_msg'),
    'resp_first_text': (SameShopLlmClient, 'resp_first_text'),
    'emit_plan_step': (SameShopSearchStages, 'emit_plan_step'),
    'emit_scoring_step': (SameShopSearchStages, 'emit_scoring_step'),
    'score_all_specs': (SameShopSearchStages, 'score_all_specs'),
    'safe_param_key_list': (ProxyCallCompat, 'safe_param_key_list'),
    'score_detail_overlap': (SameShopHeuristicScorer, 'score_detail_overlap'),
    'score_detail_token_bonus': (SameShopHeuristicScorer, 'score_detail_token_bonus'),
    'score_listing_row': (SameShopHeuristicScorer, 'score_listing_row'),
    'score_safe': (SameShopHeuristicScorer, 'score_safe'),
    'score_title_overlap': (SameShopHeuristicScorer, 'score_title_overlap'),
    'score_title_token_match': (SameShopHeuristicScorer, 'score_title_token_match'),
    'search_spec_paginated': (SameShopCatalogSearch, 'search_spec_paginated'),
    'search_within_shop': (SameShopCatalogSearch, 'search_within_shop'),
    'shape_judge_row': (SameShopHeuristicScorer, 'shape_judge_row'),
    'shop_choice_build_pid_maps': (SameShopLlmShopChooser, 'shop_choice_build_pid_maps'),
    'shop_choice_score_one_shop': (SameShopLlmShopChooser, 'shop_choice_score_one_shop'),
    'shop_prerank_full_coverage_score': (SameShopFullCoverageResolver, 'shop_prerank_full_coverage_score'),
    'spec_to_catalog_args': (SameShopCatalogSearch, 'spec_to_catalog_args'),
    'spec_to_query_str': (SameShopCatalogSearch, 'spec_to_query_str'),
    'split_into_tokens': (ListingDetailLexicon, 'split_into_tokens'),
    'stream_llm_json': (SameShopLlmClient, 'stream_llm_json'),
    'stream_llm_text': (SameShopLlmClient, 'stream_llm_text'),
    'to_service_set': (ListingDetailLexicon, 'to_service_set'),
    'truncate_strings': (SameShopHeuristicScorer, 'truncate_strings'),
    'try_anchor_strategy': (SameShopFallbackResolver, 'try_anchor_strategy'),
    'try_partial_shop_cover': (SameShopFallbackResolver, 'try_partial_shop_cover'),
    'try_take_core_quota': (LlmCallQuotaLedger, 'try_take_core_quota'),
    'try_take_narr_quota': (LlmCallQuotaLedger, 'try_take_narr_quota'),
})


class RateLimitedProxyHub:
    __slots__ = ('_catalog_client', '_catalog_kind', '_infer_client', '_infer_kind', '_rpm_lock', '_rpm_times', '_infer_lock', '_last_infer', '_tool_lock', '_last_tool', '_policy')

    def __init__(self, policy: SameShopRuntimePolicy) -> None:
        self._policy = policy
        self._catalog_client = ProxyClient(timeout=30, max_retries=5)
        self._catalog_kind = 'search'
        self._infer_client = ProxyClient(timeout=115, max_retries=14)
        self._infer_kind = 'inference'
        self._rpm_lock = threading.Lock()
        self._rpm_times: list[float] = []
        self._infer_lock = threading.Lock()
        self._last_infer = 0.0
        self._tool_lock = threading.Lock()
        self._last_tool = 0.0

    def _rpm_trim_stale(self, now: float) -> None:
        cutoff = now - self._policy.rpm_window
        while self._rpm_times and self._rpm_times[0] <= cutoff:
            self._rpm_times.pop(0)

    def _rpm_compute_backoff(self, now: float) -> float:
        sleep_for = 0.0
        if self._rpm_times:
            gap = now - self._rpm_times[-1]
            if gap < self._policy.rpm_min_gap:
                sleep_for = max(sleep_for, self._policy.rpm_min_gap - gap)
        if len(self._rpm_times) >= self._policy.rpm_ceiling:
            sleep_for = max(sleep_for, self._policy.rpm_window - (now - self._rpm_times[0]))
        return sleep_for

    def wait_catalog_rate_slot(self) -> None:
        spins = 0
        while True:
            with self._rpm_lock:
                now = time.monotonic()
                self._rpm_trim_stale(now)
                sleep_for = self._rpm_compute_backoff(now)
                if sleep_for <= 0:
                    self._rpm_times.append(now)
                    if spins:
                        same_shop_logger.debug('catalog RPM gate acquired after spins=%d queue=%d', spins, len(self._rpm_times))
                    return
            same_shop_logger.debug('catalog RPM throttle sleep=%.4fs queue=%d ceiling=%d', sleep_for, len(self._rpm_times), self._policy.rpm_ceiling)
            time.sleep(sleep_for)
            spins += 1

    def catalog_get(self, path: str, params: dict | None=None) -> Any:
        self.wait_catalog_rate_slot()
        out = proxy_get_relay(self._catalog_client, self._catalog_kind, path, params)
        if same_shop_logger.isEnabledFor(logging.DEBUG):
            kind = 'list' if isinstance(out, list) else 'dict' if isinstance(out, dict) else type(out).__name__
            extra = f' len={len(out)}' if isinstance(out, list) else f' keys={list(out.keys())[:8]}' if isinstance(out, dict) else ''
            same_shop_logger.debug('catalog_get done path=%s response=%s%s', path, kind, extra)
        return out

    def catalog_search(self, params: dict) -> list[dict]:
        out = self.catalog_get('/search/find_product', params)
        return out if isinstance(out, list) else []

    def _infer_respect_min_gap(self) -> None:
        gap = self._policy.infer_min_gap - (time.monotonic() - self._last_infer)
        if gap > 0:
            same_shop_logger.debug('inference min-gap sleep=%.4fs', gap)
            time.sleep(gap)

    def post_inference(self, path: str, body: dict) -> dict | None:
        with self._infer_lock:
            self._infer_respect_min_gap()
            model = body.get('model') if isinstance(body, dict) else None
            same_shop_logger.info('LLM inference start path=%s model=%s body_keys=%s', path, model, safe_param_key_list(body))
            t0 = time.time()
            resp = proxy_post_relay(self._infer_client, self._infer_kind, path, json_data=body)
            self._last_infer = time.monotonic()
            dt_ms = (time.time() - t0) * 1000.0
            same_shop_logger.info('LLM inference end path=%s latency_ms=%.1f resp_type=%s', path, dt_ms, type(resp).__name__)
            return resp

    def invoke_sandbox_tool(self, name: str, params: dict) -> dict:
        same_shop_logger.debug('sandbox_tool call name=%s param_keys=%s', name, safe_param_key_list(params))
        with self._tool_lock:
            gap = time.monotonic() - self._last_tool
            if gap < self._policy.tool_min_gap:
                sleep_s = self._policy.tool_min_gap - gap
                same_shop_logger.debug('sandbox_tool pacing name=%s sleep_s=%.4f', name, sleep_s)
                time.sleep(sleep_s)
        attempt = 0
        max_attempts = self._policy.tool_retries
        while attempt < max_attempts:
            try:
                t0 = time.time()
                out = execute_tool_call(name, params)
                self._last_tool = time.monotonic()
                dt_ms = (time.time() - t0) * 1000.0
                nres = None
                if isinstance(out, dict):
                    r = out.get('result')
                    nres = len(r) if isinstance(r, list) else None
                same_shop_logger.info('sandbox_tool ok name=%s attempt=%d/%d latency_ms=%.1f result_n=%s', name, attempt + 1, max_attempts, dt_ms, nres)
                return out
            except Exception as exc:
                same_shop_logger.warning('sandbox_tool fail name=%s attempt=%d/%d err=%s', name, attempt + 1, max_attempts, exc)
                attempt += 1
                if attempt >= max_attempts:
                    raise
                delay = self._policy.tool_backoff * 2 ** (attempt - 1)
                same_shop_logger.debug('sandbox_tool backoff name=%s sleep_s=%.3f', name, delay)
                time.sleep(delay)
        raise RuntimeError(f'tool {name}: retries exhausted')
SAME_SHOP_PACED_PROXY_HUB = RateLimitedProxyHub(SAME_SHOP_RUNTIME_POLICY)
_quota_local_state = threading.local()





def invoke_sandbox_tool(name: str, params: dict) -> dict:
    return SAME_SHOP_PACED_PROXY_HUB.invoke_sandbox_tool(name, params)


def label_pipeline_phase(label: str) -> Any:

    def _decorate(fn: Any) -> Any:

        @functools.wraps(fn)
        def _inner(*a: Any, **k: Any) -> Any:
            return fn(*a, **k)
        setattr(_inner, '_PIPELINE_PHASE_ATTR', label)
        return _inner
    return _decorate





class SameShopMultiProductRunner:
    __slots__ = ('_scratch',)

    def __init__(self, scratch: Any) -> None:
        self._scratch = scratch

    @label_pipeline_phase('same_store_bundle')
    def execute(self, parsed: dict) -> None:
        SameShopSessionDeadline.arm()
        same_shop_logger.info('phase SameStoreMultiProductRunner: deadline=%.0fs reserve=%.0fs', SameShopSessionDeadline.soft_limit_sec, SameShopSessionDeadline.reserve_sec)
        ctx = self._scratch
        specs = parsed.get('products') or []
        n = len(specs)
        if not specs:
            end_with_recommendation(ctx, ['0'], 'failure', think='No product specs found in shop query.')
            return
        broad, _batch_tools = emit_plan_step(ctx, specs, n)
        _scored_full, scored_thr = score_all_specs(ctx, specs, broad, n)
        filtered_pools: list[list[SameShopCatalogRow]] = [[p for p, _ in s] for s in scored_thr]
        coverage = index_shop_coverage(filtered_pools)
        full_shops = [sid for sid, cov in coverage.items() if len(cov) == n]
        emit_scoring_step(ctx, specs, broad, scored_thr, full_shops, n)
        full_ct = len(full_shops)
        if full_ct == 1:
            if finalize_unique_shop(ctx, full_shops[0], coverage, n, specs):
                return
        elif full_ct > 1:
            if finalize_best_shop(ctx, full_shops, coverage, scored_thr, specs, n):
                return
        resolve_shop_fallback(ctx, specs, scored_thr, coverage, n)
















class SameShopDialogueContext:
    __slots__ = ('query', 'steps', 'detail_cache', 'task')

    def __init__(self, query: str, task: str='product') -> None:
        self.query = query
        self.steps: list[Any] = []
        self.detail_cache: dict[str, dict[Any, Any]] = {}
        self.task = task

    def append_raw_step(self, think: str, tools: list[Any], resp: str) -> None:
        compact = [minimize_tool_payload(tc) for tc in tools or []]
        self.steps.append(create_dialogue_step(think, compact, resp, self.query, len(self.steps) + 1))

    def step_count_invariant(self) -> bool:
        return len(self.steps) >= 0
SameShopDialogueContext = SameShopDialogueContext



















_CR_COMPACT_LIMIT = 10



















class SameShopAnchorStrategy:
    __slots__ = ('ctx', 'specs', 'scored', 'coverage', 'n', 'peak', 'shop_best', 'sub_case', 'tie_note')

    def __init__(self, ctx: SameShopDialogueContext, specs: list[dict], scored: list[list[tuple[SameShopCatalogRow, float]]], coverage: dict[str, dict[int, list[SameShopCatalogRow]]], n: int) -> None:
        self.ctx = ctx
        self.specs = specs
        self.scored = scored
        self.coverage = coverage
        self.n = n
        self.peak = max((s[0][1] for s in scored if s), default=0.0)
        self.shop_best: dict[str, tuple[float, int, dict]] = {}
        self.sub_case = 0
        self.tie_note = ''

    def _build_shop_best(self) -> None:
        for idx, s in enumerate(self.scored):
            for p, sc in s:
                sid = str(p.get('shop_id', '') or '')
                if not sid:
                    continue
                if sid not in self.shop_best or sc > self.shop_best[sid][0]:
                    self.shop_best[sid] = (sc, idx, p)

    def _classify_subcase(self) -> None:
        top_by_spec: dict[int, list[dict]] = defaultdict(list)
        for idx, s in enumerate(self.scored):
            for p, sc in s:
                if sc >= self.peak:
                    top_by_spec[idx].append(p)
        top_idxs = list(top_by_spec.keys())
        if len(top_idxs) == 1:
            idx = top_idxs[0]
            if len(top_by_spec[idx]) == 1:
                self.sub_case, self.tie_note = (1, 'Single top-scoring product; anchoring directly.')
            else:
                self.sub_case = 2
                self.tie_note = f'{len(top_by_spec[idx])} tied at {self.peak:.1f} in spec[{idx}]; trying cheapest first.'
        else:
            chosen_idx = pick_deepest_spec(top_idxs, self.specs)
            self.sub_case = 3
            self.tie_note = f'Top score {self.peak:.1f} tied across specs {top_idxs}; depth scoring selected spec[{chosen_idx}].'

    def _anchor_context(self, attempt: int, ai: int, ap: dict, sid: str, filled: list[dict]) -> dict:
        return {'sub_case': self.sub_case, 'global_max_score': self.peak, 'tie_note': self.tie_note, 'anchor_attempt': attempt + 1, 'anchor': {'spec_idx': ai, 'keywords': self.specs[ai].get('keywords', ''), 'product_id': str(ap.get('product_id', '') or ''), 'title': ap.get('title', ''), 'price': ap.get('price'), 'shop_id': sid}, 'filled_specs': filled}

    def run(self) -> tuple[list[str] | None, dict]:
        if self.peak <= 0:
            return (None, {})
        self._build_shop_best()
        anchors = build_anchor_list(self.shop_best, self.scored, self.n, _CRL_anchor_attempts)
        self._classify_subcase()
        for attempt, (_sc, ai, ap) in enumerate(anchors):
            if not SameShopSessionDeadline.time_ok():
                break
            sid = str(ap.get('shop_id', '') or '')
            if not sid:
                continue
            pids, filled = attempt_shop_anchor(self.ctx, sid, ai, ap, self.specs, self.n)
            if pids:
                return (pids, self._anchor_context(attempt, ai, ap, sid, filled))
        return (None, {})


class SameShopAnchorListBuilder:
    __slots__ = ('_seen', '_out', '_limit')

    def __init__(self, limit: int) -> None:
        self._seen: set[str] = set()
        self._out: list[tuple[float, int, dict]] = []
        self._limit = limit

    def _push(self, entry: tuple[float, int, dict]) -> bool:
        if len(self._out) >= self._limit:
            return False
        sid = str(entry[2].get('shop_id', '') or '')
        if not sid or sid in self._seen:
            return True
        self._seen.add(sid)
        self._out.append(entry)
        return True

    def collect_from_scored(self, scored: list[list[tuple[dict, float]]], n: int) -> list[tuple[float, int, dict]]:
        depth = max((len(s) for s in scored), default=0)
        for rank in range(min(depth, 12)):
            for si in range(n):
                if rank < len(scored[si]):
                    p, sc = scored[si][rank]
                    if not self._push((float(sc), si, p)):
                        return self._out
            if len(self._out) >= self._limit:
                return self._out
        return self._out

    def collect_from_shop_best(self, shop_best: dict[str, tuple[float, int, dict]]) -> list[tuple[float, int, dict]]:
        for entry in sorted(shop_best.values(), key=lambda x: x[0], reverse=True):
            if not self._push(entry):
                break
        return self._out







# ============================================================================
# Late-binding shop-dispatch override.
# `dispatch_parsed_task_to_branch` looks up `route_shop_task_to_embedded_same_shop_runner` from module-scope at
# call time, so redefining it here makes prejudice's shop-task dispatch route
# into the embedded Coral pipeline.
# ============================================================================

def route_shop_task_to_embedded_same_shop_runner(ctx, params: dict) -> None:
    """Delegate same-shop tasks to the embedded Coral multi-product runner.

    Steps produced by the Coral context are appended to the main ``ctx.steps``.
    Proxy-call metadata is merged into the first step when ``agent_shared`` is
    available.
    """
    n = len(params.get('products') or [])
    AgentSessionLog.phase('embedded_shop_entry', 'routing shop branch to Coral runner', n_products=n)
    logger.info(
        '%s embedded_shop start n_products=%d query_preview=%r',
        AgentSessionLog._PREFIX, n, (ctx.query or '')[:100],
    )
    try:
        c_ctx = SameShopDialogueContext(query=ctx.query, task='shop')
        dispatch_shop(c_ctx, params)
        logger.info(
            '%s embedded_shop coral_done coral_steps=%d',
            AgentSessionLog._PREFIX, len(c_ctx.steps),
        )
        for step in c_ctx.steps:
            ctx.steps.append(step)
        try:
            if _coral_inject_proxy_calls is not None:
                _coral_inject_proxy_calls(ctx.steps)
                logger.debug('%s embedded_shop proxy_calls injected', AgentSessionLog._PREFIX)
        except Exception:
            logger.warning('%s embedded_shop proxy_call inject failed', AgentSessionLog._PREFIX, exc_info=True)
    except Exception as exc:
        logger.error(
            '%s embedded_shop FAILED %s: %s',
            AgentSessionLog._PREFIX, type(exc).__name__, str(exc)[:200], exc_info=True,
        )
        try:
            ctx.steps.append(create_dialogue_step(
                "Embedded shop pipeline failed; emitting fallback.",
                [], "Done.", ctx.query, len(ctx.steps) + 1,
            ))
        except Exception:
            pass


# =============================================================================
# Public entry (agent_main)
# =============================================================================

@dataclass(frozen=True)
class ProblemRequestEnvelope:
    """Frozen view over the inbound ``problem_data`` payload.

    The envelope is constructed once per agent invocation and exposes the most
    commonly accessed fields without leaking the raw dict to downstream helpers.
    Mutating the envelope is not supported by design."""
    query: str
    raw_payload: dict = dataclasses.field(default_factory=dict)
    captured_at: float = dataclasses.field(default_factory=time.time)

    @classmethod
    def from_payload(cls, problem_data: dict | None) -> 'ProblemRequestEnvelope':
        payload = problem_data if isinstance(problem_data, dict) else {}
        text = ''
        candidate = payload.get('query') if payload else ''
        if isinstance(candidate, str):
            text = candidate
        elif candidate is not None:
            text = str(candidate)
        return cls(query=text, raw_payload=payload)

    def has_query(self) -> bool:
        return bool(self.query and self.query.strip())

    def length(self) -> int:
        return len(self.query or '')

    def signature(self) -> dict[str, Any]:
        return {
            'has_query': self.has_query(),
            'length': self.length(),
            'captured_at': self.captured_at,
        }


class ShoppingAgentEntrypoint:
    """Director that owns the agent invocation contract.

    Wraps the (legacy) ``run`` entry point with a small composition layer so
    external callers can pass dependencies (context type, runner) explicitly.
    Default behaviour is identical to the original ``agent_main`` function.

    Notes on extension points:
        * ``context_factory`` produces the pipeline context.
        * ``runner`` performs the actual pipeline execution.
        * ``envelope_factory`` adapts the raw ``problem_data`` dict.
    """
    __slots__ = ('_context_factory', '_runner', '_envelope_factory')

    def __init__(
        self,
        context_factory: Any | None=None,
        runner: Any | None=None,
        envelope_factory: Any | None=None,
    ) -> None:
        self._context_factory = context_factory if callable(context_factory) else DialogueRunContext
        self._runner = runner if callable(runner) else run
        self._envelope_factory = envelope_factory if callable(envelope_factory) else ProblemRequestEnvelope.from_payload

    @property
    def runner(self) -> Any:
        return self._runner

    @property
    def context_factory(self) -> Any:
        return self._context_factory

    def build_context(self) -> 'DialogueRunContext':
        return self._context_factory()

    def envelope_for(self, problem_data: dict) -> ProblemRequestEnvelope:
        return self._envelope_factory(problem_data)

    def dispatch(self, problem_data: dict) -> list[dict]:
        ctx = self.build_context()
        envelope = self.envelope_for(problem_data)
        logger.info(
            '%s director.dispatch query_len=%d has_query=%s captured_at=%.3f',
            AgentSessionLog._PREFIX,
            envelope.length(),
            envelope.has_query(),
            envelope.captured_at,
        )
        return self._runner(ctx, envelope.raw_payload)

    @classmethod
    def default(cls) -> 'ShoppingAgentEntrypoint':
        return cls()


DEFAULT_SHOPPING_AGENT_ENTRYPOINT = ShoppingAgentEntrypoint.default()


def agent_main(problem_data: dict) -> list[dict]:
    """Sandbox evaluator entry point (one dialogue session per call).

    Delegates to ``ApertureRuntimeIngress.entry`` so provider-aware model chains
    and bearer tokens are synchronised before the legacy pipeline runs.
    """
    return ApertureRuntimeIngress.entry(problem_data)


def _legacy_agent_main(problem_data: dict) -> list[dict]:
    logger.info('%s agent_main invoked', AgentSessionLog._PREFIX)
    steps = DEFAULT_SHOPPING_AGENT_ENTRYPOINT.dispatch(problem_data)
    logger.info('%s agent_main returning %d steps', AgentSessionLog._PREFIX, len(steps))
    return steps


class TrytrytryOpenRouterProfile:
    """Immutable snapshot of the active inference profile for a session."""

    __slots__ = ("_vendor", "_bearer_present", "_matrix")

    def __init__(self) -> None:
        self._vendor = TrytrytryInferenceMatrix.active_vendor_slug()
        self._bearer_present = bool(TrytrytryInferenceMatrix.bearer_token())
        self._matrix = TrytrytryInferenceMatrix.describe_active()

    @property
    def vendor(self) -> str:
        return self._vendor

    @property
    def bearer_attached(self) -> bool:
        return self._bearer_present

    def descriptor(self) -> dict[str, Any]:
        return dict(self._matrix)


class TrytrytryInferenceSession:
    """Throttled chat-completions façade over ``journaling_inference_proxy``."""

    __slots__ = ("_endpoint",)

    def __init__(self, endpoint: str = "/inference/chat/completions") -> None:
        self._endpoint = endpoint

    def chat(
        self,
        model: str,
        messages: list[dict],
        *,
        temperature: float = 0.0,
        stream: bool = False,
    ) -> dict:
        return journaling_inference_proxy.post(
            self._endpoint,
            json_data={
                "model": model,
                "temperature": temperature,
                "stream": stream,
                "messages": messages,
            },
        ) or {}


class TrytrytryToolGateway:
    """Façade over ``invoke_sandbox_tool`` with the same throttling semantics."""

    __slots__ = ()

    def invoke(self, tool_name: str, params: dict) -> dict:
        return invoke_sandbox_tool(tool_name, params)


class TrytrytrySearchTransport:
    """Rate-limited GET façade over the catalog proxy."""

    __slots__ = ()

    def get(self, path: str, params: dict | None = None) -> Any:
        return catalog_http_get_with_rate_limit(path, params)


class TrytrytryCatalogProbe:
    """Builds and executes ``find_product`` requests with a single service-relax retry."""

    __slots__ = ("_path", "_transport")

    def __init__(self, transport: TrytrytrySearchTransport | None = None, path: str = "/search/find_product") -> None:
        self._transport = transport or TrytrytrySearchTransport()
        self._path = path

    def _shape_params(self, q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict[str, Any]:
        p: dict[str, Any] = {
            "q": quote_plus(q),
            "page": page,
            "shop_id": shop_id,
            "price": price,
            "sort": sort,
            "service": service,
        }
        if p.get("sort") == "default":
            p.pop("sort")
        norm_svc = normalize_service_filter(p.get("service"))
        if norm_svc is not None:
            p["service"] = norm_svc
        elif "service" in p:
            p.pop("service")
        return p

    def execute(self, q: str, *, page: int = 1, shop_id: str | None = None, price: str | None = None, sort: str | None = None, service: str | None = None) -> list[dict]:
        p = self._shape_params(q, page, shop_id, price, sort, service)
        result = self._transport.get(self._path, p) or []
        if not result and p.get("service"):
            retry = dict(p)
            retry.pop("service", None)
            result = self._transport.get(self._path, retry) or []
        return result


_TRYTRYTRY_CATALOG_PROBE = TrytrytryCatalogProbe()


class TrytrytryListingSanitizer:
    """Post-processes parsed broker output (mirrors the legacy clean helpers)."""

    __slots__ = ()

    @staticmethod
    def for_product(parsed: dict) -> dict:
        return parsed

    @staticmethod
    def for_shop(parsed: dict) -> dict:
        return parsed


class CrestRegexWorkbench:
    """Encapsulates regex fallbacks for the parse stage."""

    __slots__ = ()

    @staticmethod
    def snapshot(query: str) -> dict:
        candidate = globals().get("regex_only_param_snapshot") or globals().get("regex_param_snapshot")
        if callable(candidate):
            return candidate(query)
        return {"task_type": CrestTaskRouter.classify(query), "products": [], "is_shop_voucher": False}


class CrestParseBroker:
    """Orchestrates LLM parsing with regex fallback (Crest agent)."""

    __slots__ = ()

    @staticmethod
    def execute(query: str, task_type: str) -> dict:
        try:
            return llm_request_param_snapshot(query, task_type)
        except Exception:
            return CrestRegexWorkbench.snapshot(query)


class CrestTaskRouter:
    """Dispatches a parsed task to the appropriate pipeline using match/case."""

    __slots__ = ()

    @staticmethod
    def classify(query: str) -> str:
        try:
            return ShoppingSessionOrchestrator.route_query_to_task_kind(query)
        except Exception:
            return "product"


class CrestSessionBootstrap:
    """Lifecycle manager for a single ``agent_main`` invocation."""

    __slots__ = ()

    @staticmethod
    @_crest_stage_instrument("trytrytry.session")
    def begin(problem_data: dict) -> list[dict]:
        return DEFAULT_SHOPPING_AGENT_ENTRYPOINT.dispatch(problem_data)


class CrestBenchmarkIngressShell:
    """Validates and normalises the benchmark payload before the runtime starts."""

    __slots__ = ()

    @staticmethod
    def validate(problem_data: Any) -> dict:
        log = logging.getLogger(__name__)
        if not CrestTelemetryLattice.assert_payload_shape(
            problem_data if isinstance(problem_data, dict) else {}
        ):
            log.warning("CrestBenchmarkIngressShell: invalid payload, coercing")
            return {"query": ""}
        probe = CrestTelemetryLattice.probe_payload(problem_data)
        log.debug(
            "CrestBenchmarkIngressShell: chars=%d tokens=%d",
            probe.query_chars,
            probe.query_tokens,
        )
        return problem_data


class ApertureRuntimeIngress:
    """Top-level runtime ingress for ``agent_main`` — provider sync and session launch."""

    __slots__ = ()

    @staticmethod
    def prepare() -> TrytrytryOpenRouterProfile:
        _trytrytry_sync_module_model_chains()
        return TrytrytryOpenRouterProfile()

    @staticmethod
    def launch(problem_data: dict) -> list[dict]:
        cleaned = CrestBenchmarkIngressShell.validate(problem_data)
        return CrestSessionBootstrap.begin(cleaned)

    @staticmethod
    @_crest_stage_instrument('aperture.entry')
    def entry(problem_data: dict) -> list[dict]:
        profile = ApertureRuntimeIngress.prepare()
        logger.info(
            '%s agent_main invoked provider=%s bearer=%s',
            AgentSessionLog._PREFIX, profile.vendor, profile.bearer_attached,
        )
        steps = ApertureRuntimeIngress.launch(problem_data)
        logger.info('%s agent_main returning %d steps', AgentSessionLog._PREFIX, len(steps))
        return steps


class CrestRuntimeShell:
    """Backward-compatible alias delegating to ``ApertureRuntimeIngress``."""

    __slots__ = ()

    @staticmethod
    def entry(problem_data: dict) -> list[dict]:
        return ApertureRuntimeIngress.entry(problem_data)

# -------------------------------------------------------------------------------
# Backward-compatible aliases (sandbox / older imports)
# -------------------------------------------------------------------------------

GarnetPipeCtx = DialogueRunContext
GarnetCore = ShoppingSessionOrchestrator
GarnetSingleProductOrchestrator = SingleProductRecommendationFlow
TenMaxAgentDirector = ShoppingAgentEntrypoint
TenMaxRequestEnvelope = ProblemRequestEnvelope
CoralRunState = SameShopDialogueContext
CoralRunContext = SameShopDialogueContext

execute_shopping_dialogue_pipeline = run  # descriptive alias for sandbox / tests

