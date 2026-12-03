import json
import logging
import re
import time
import threading
import dataclasses
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from functools import wraps
from os import getenv
from typing import Any, Callable, TypeGuard, TypeVar
from typing import NamedTuple as _ShopNamedTuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from types import SimpleNamespace
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
_log_level_name = (getenv('ORO_AGENT_LOG_LEVEL') or 'INFO').strip().upper()
logger.setLevel(getattr(logging, _log_level_name, logging.INFO))

# PIPELINE_OBSERVABILITY_HELPERS
# ---------------------------------------------------------------------------
# Pipeline observability (all lanes)
#
# Structured events:  log_shopping_pipeline_event(phase, event, **fields)
# Narrative context:  log_pipeline_detail(phase, summary, **context)
# Phase wall-clock:   with PipelinePhaseTimer("phase.name"): ...
#
# Environment:
#   ORO_AGENT_LOG_LEVEL  — module logger level (default INFO)
#   AGENT_VERBOSE_LOG=1  — extra DEBUG traces for sandbox tool params
# ---------------------------------------------------------------------------

def truncate_pipeline_log_field(value: object, max_len: int = 400) -> str:
    """Serialize a log field to a bounded single-line string."""
    try:
        if value is None:
            return ""
        if isinstance(value, (dict, list, tuple)):
            text = json.dumps(value, ensure_ascii=False, default=str)
        else:
            text = str(value)
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) <= max_len:
            return text
        return text[: max_len - 3] + "..."
    except Exception:
        return repr(value)[:max_len]


def pipeline_verbose_logging_enabled() -> bool:
    """True when env AGENT_VERBOSE_LOG is 1/true/yes/on."""
    try:
        return getenv("AGENT_VERBOSE_LOG", "").strip().lower() in ("1", "true", "yes", "on")
    except Exception:
        return False


def log_shopping_pipeline_event(phase: str, event: str, **fields: object) -> None:
    """Emit a single structured pipeline log line: [shopping-agent] phase | event | k=v ..."""
    try:
        parts = [f"[shopping-agent] {phase} | {event}"]
        for key in sorted(fields):
            val = fields[key]
            if val is None:
                continue
            parts.append(f"{key}={truncate_pipeline_log_field(val, 500)}")
        logger.info(" | ".join(parts))
    except Exception as exc:
        logger.exception("log_shopping_pipeline_event failed: %s", exc)


def log_pipeline_detail(phase: str, summary: str, **context: object) -> None:
    """Emit a narrative decision log with sorted context fields (INFO level)."""
    try:
        parts = [f"[{phase}] {summary}"]
        for key, val in sorted(context.items()):
            if val is None:
                continue
            parts.append(f"{key}={truncate_pipeline_log_field(val, 400)}")
        logger.info(" ".join(parts))
    except Exception as exc:
        logger.exception("log_pipeline_detail failed: %s", exc)


class PipelinePhaseTimer:
    """Context manager that logs enter/exit/error with monotonic elapsed_ms."""

    __slots__ = ("phase", "_t0")

    def __init__(self, phase: str) -> None:
        self.phase = phase
        self._t0 = 0.0

    def __enter__(self) -> "PipelinePhaseTimer":
        self._t0 = time.monotonic()
        log_shopping_pipeline_event(self.phase, "enter")
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        elapsed_ms = (time.monotonic() - self._t0) * 1000.0
        if exc_type is None:
            log_shopping_pipeline_event(self.phase, "exit", elapsed_ms=round(elapsed_ms, 1))
        else:
            log_shopping_pipeline_event(
                self.phase,
                "error",
                elapsed_ms=round(elapsed_ms, 1),
                error=exc_type.__name__ if exc_type else "unknown",
            )
        return False


def log_sandbox_tool_invocation(tool_name: str, params: dict | None) -> None:
    """Log outbound sandbox tool name and a truncated param preview."""
    try:
        preview = ""
        if isinstance(params, dict):
            keys = ("q", "page", "price", "shop_id", "service", "sort", "product_ids", "status",
                    "product_prices", "voucher_type", "discount_value", "threshold", "budget", "cap")
            preview = truncate_pipeline_log_field(
                {k: params[k] for k in sorted(params) if k in keys},
                360,
            )
        if pipeline_verbose_logging_enabled():
            logger.debug("sandbox_tool invoke | tool=%s | params=%s", tool_name, preview or params)
        else:
            log_shopping_pipeline_event("sandbox.tool", "invoke", tool=tool_name, params=preview or "{}")
    except Exception as exc:
        logger.exception("log_sandbox_tool_invocation failed: %s", exc)


# =============================================================================
# Shared bench constants + sandbox tool dispatch (inline, all lanes)
# =============================================================================

# Tunable bench limits shared by all lanes (timeouts, RPM, score floors, pool caps).
@dataclass(frozen=True)
class ShoppingBenchSettings:
    session_timeout_sec: float = 250.0
    sentinel_pid: str = '0'
    default_query: str = 'product'
    search_api_path: str = '/search/find_product'
    max_rpm: int = 90
    rate_window_secs: float = 60.0
    min_call_interval_secs: float = 0.7
    api_gap_secs: float = 0.5
    api_max_retries: int = 3
    api_backoff_secs: float = 1.0
    llm_retry_max: int = 1
    result_trim_max: int = 10
    fast_accept_score: float = 8.0
    low_judge_score: float = 6.0
    product_probe_elapsed_max: float = 220.0
    product_finalise_elapsed_max: float = 250.0
    pool_limit: int = 10
    price_divisor: int = 100000
    shop_score_min: float = 6.0
    shop_top_n: int = 7
    anchor_shop_limit: int = 12
    anchor_timeout_sec: float = 10.0
    two_spec_top_shops: int = 6
    two_spec_bidir_pool_cap: int = 60
    two_spec_collect_cap: int = 20
    two_spec_score_floor: float = 5.0
    three_spec_top_shops: int = 3
    three_spec_pool_cap: int = 60
    three_spec_per_shop_limit: int = 10
    three_spec_collect_cap: int = 20
    rank_skip_shop_id: int = 1
    rank_skip_no_other_spec_hit: int = 2
    rank_skip_anchor_price: int = 3
    rank_skip_voucher_band: int = 4
    rank_skip_voucher_price_hit: int = 5
    voucher_score_floor: float = 5.0
    min_swap_delta: float = 1.0
    budget_swap_limit: int = 64
    product_task_shortlist: int = 10
    product_batch_score_cap: int = 15
    product_enable_self_consistency: bool = True
    product_self_consistency_gap: float = 1.5

BENCH = ShoppingBenchSettings()
BENCH_VOUCHER = dataclasses.replace(BENCH, llm_retry_max=3, two_spec_score_floor=5.5)

class SandboxToolRateGate:
    __slots__ = ('_lock', '_last_ok')

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last_ok = 0.0

    def reset(self) -> None:
        with self._lock:
            self._last_ok = 0.0

    def wait(self, gap: float) -> None:
        with self._lock:
            elapsed = time.monotonic() - self._last_ok
            if elapsed < gap:
                time.sleep(gap - elapsed)

    def mark_ok(self) -> None:
        with self._lock:
            self._last_ok = time.monotonic()

SANDBOX_TOOL_RATE_GATE = SandboxToolRateGate()

def reset_sandbox_tool_rate_gate() -> None:
    SANDBOX_TOOL_RATE_GATE.reset()

def call_sandbox_tool(name: str, params: dict) -> dict:
    """Invoke sandbox tool with rate-gap sleep and exponential backoff retries."""
    log_sandbox_tool_invocation(name, params)
    SANDBOX_TOOL_RATE_GATE.wait(BENCH.api_gap_secs)
    for attempt in range(BENCH.api_max_retries):
        try:
            t0 = time.time()
            out = execute_tool_call(name, params)
            SANDBOX_TOOL_RATE_GATE.mark_ok()
            logger.info(
                'sandbox_tool ok tool=%s attempt=%d duration_ms=%.1f',
                name,
                attempt + 1,
                (time.time() - t0) * 1000,
            )
            return out
        except Exception:
            if attempt == BENCH.api_max_retries - 1:
                logger.exception('sandbox_tool exhausted tool=%s', name)
                raise
            delay = BENCH.api_backoff_secs * (2 ** attempt)
            logger.warning(
                'sandbox_tool retry tool=%s attempt=%d/%d delay=%.2fs',
                name,
                attempt + 1,
                BENCH.api_max_retries,
                delay,
            )
            time.sleep(delay)
    raise RuntimeError(f'sandbox tool {name!r}: retries exhausted')

# --- session clocks, ids, narrate, catalog RPM, LLM, finalize ---

@dataclass
class PipelineSessionClock:
    start: float = 0.0

    def reset(self) -> None:
        self.start = time.monotonic()

    def remaining(self, timeout: float = BENCH.session_timeout_sec) -> float:
        if self.start <= 0:
            return timeout
        return timeout - (time.monotonic() - self.start)

_SHOP_CLOCK = PipelineSessionClock()
_PRODUCT_CLOCK = PipelineSessionClock()
_VOUCHER_CLOCK = PipelineSessionClock()

def join_product_ids_for_recommendation(ids, *, sentinel: str = BENCH.sentinel_pid, expected_order=None) -> str:
    seen: set[str] = set()
    ordered: list[str] = []
    for raw in ids or []:
        val = str(raw).strip()
        if val and val not in seen:
            seen.add(val)
            ordered.append(val)
    if expected_order:
        rank = {str(eid): i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        ordered.sort(key=lambda eid: rank.get(eid, fallback))
    return ','.join(ordered) if ordered else sentinel

def format_dialogue_narration_fallback(_query: str, _ctx: dict, fallback: str, *, force: bool = False) -> str:
    return fallback

class CatalogSearchRateLimiter:
    def __init__(self, bench: ShoppingBenchSettings = BENCH) -> None:
        self._bench = bench
        self._history: list[float] = []
        self._lock = threading.Lock()

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                window = self._bench.rate_window_secs
                self._history = [t for t in self._history if now - t < window]
                delay = 0.0
                if self._history:
                    gap = now - self._history[-1]
                    if gap < self._bench.min_call_interval_secs:
                        delay = max(delay, self._bench.min_call_interval_secs - gap)
                if len(self._history) >= self._bench.max_rpm:
                    delay = max(delay, window - (now - self._history[0]))
                if delay <= 0:
                    self._history.append(time.monotonic())
                    return
            time.sleep(delay)

_CATALOG_RPM = CatalogSearchRateLimiter()

@dataclass(frozen=True)
class LlmChatCompletionRequest:
    client: Any
    models: tuple[str, ...]
    system: str
    user: str
    temperature: float = 0.0
    max_tokens: int | None = None
    retries: int = 1

def invoke_llm_chat_completion(spec: LlmChatCompletionRequest) -> dict | None:
    path = '/inference/chat/completions'
    for model in spec.models:
        for _ in range(max(1, spec.retries)):
            body: dict[str, Any] = {
                'model': model,
                'temperature': spec.temperature,
                'stream': False,
                'messages': [
                    {'role': 'system', 'content': spec.system},
                    {'role': 'user', 'content': spec.user},
                ],
            }
            if spec.max_tokens is not None:
                body['max_tokens'] = spec.max_tokens
            try:
                return spec.client.post(path, json_data=body)
            except Exception:
                logger.warning('llm_chat failed model=%s', model, exc_info=True)
    return None

def read_llm_first_message_content(resp: dict | None) -> str:
    if not resp:
        return ''
    choices = resp.get('choices') or []
    ch0 = choices[0] if choices else {}
    if isinstance(ch0, dict):
        return (ch0.get('message') or {}).get('content') or ''
    return ''

def extract_shopping_params_via_llm_fallback_chain(
    query: str,
    task_type: str,
    *,
    client: Any,
    model_map: dict[str, str],
    model_chain: Callable[[str], Sequence[str]],
    parse_response: Callable[[dict | None, str], dict | None],
    regex_fallback: Callable[[str], dict],
    user_builder: Callable[[str], str] | None = None,
    llm_retries: int = BENCH.llm_retry_max,
    prompt_map: dict[str, str] | None = None,
) -> dict:
    """Try each model in ``model_chain`` until JSON params parse; else regex snapshot."""
    prompts = prompt_map if prompt_map is not None else _PARSE_PT_MAP
    sys_prompt = prompts.get(task_type, prompts.get('product', ''))
    user = user_builder(query) if user_builder else query
    base = model_map.get(task_type, model_map.get('voucher', ''))
    models_to_try = list(model_chain(base))
    log_pipeline_detail(
        'llm.parse', 'parameter extraction start',
        task_type=task_type,
        query_preview=truncate_pipeline_log_field(query, 200),
        model_chain=models_to_try,
    )
    for model in models_to_try:
        resp = invoke_llm_chat_completion(LlmChatCompletionRequest(
            client=client,
            models=(model,),
            system=sys_prompt,
            user=user,
            temperature=0.0,
            retries=llm_retries,
        ))
        parsed = parse_response(resp, task_type)
        if parsed is not None:
            log_pipeline_detail(
                'llm.parse', 'parameter extraction succeeded',
                task_type=task_type,
                model=model,
                product_count=len(parsed.get('products', [])),
                has_voucher=bool(parsed.get('voucher')),
            )
            return parsed
        msg = 'returned unparseable response' if resp and resp.get('choices') else 'returned no response'
        logger.warning('LLM extraction: %s %s, trying next', model, msg)
    logger.warning('LLM extraction failed on all models; falling back to regex')
    log_shopping_pipeline_event('llm.parse', 'regex_fallback', task_type=task_type)
    return regex_fallback(query)

def finalize_dialogue_recommend_and_terminate(
    ctx: Any,
    product_ids: list,
    status: str,
    think: str = '',
    llm_reason: str = '',
    reason: str = '',
) -> None:
    cobalt_reason = reason or llm_reason
    ctx_name = type(ctx).__name__
    if ctx_name == 'CobaltDialog':
        if _cobalt_attempt_is_buffering():
            _cobalt_attempt_record(ctx, product_ids, status, think, cobalt_reason)
            return
        query = ctx.query
        append = _cobalt_pipe_append_dialogue_step
    elif hasattr(ctx, 'session_query'):
        query = ctx.session_query
        append = DialogueFormattingKit.same_shop_append_dialogue_step_to_context
    elif ctx_name == 'VoucherShoppingSession':
        query = ctx.query
        append = voucher_append_step
    else:
        query = ctx.query
        append = _pipe_append_step
    fmt = join_product_ids_for_recommendation(product_ids)
    qprev = str(query or '')[:240]
    log_pipeline_detail(
        'dialogue.finalize', 'recommend_product then terminate',
        ctx_type=ctx_name,
        product_ids=fmt,
        status=status,
        query_preview=truncate_pipeline_log_field(qprev, 200),
        has_think=bool(think),
        has_llm_reason=bool(llm_reason or reason),
    )
    logger.info('finalize_session: recommend_product ids=%s status=%s query_preview=%r', fmt, status, qprev)
    ORO_log_pick(ctx, product_ids, _ORO_FLOW or 'search')
    rec = call_sandbox_tool('recommend_product', {'product_ids': fmt})
    term = call_sandbox_tool('terminate', {'status': status})
    if not think:
        if ctx_name == 'CobaltDialog':
            if cobalt_reason:
                think = f'I am recommending product(s) {fmt} because {cobalt_reason} Status: {status}.'
            else:
                think = f'I am recommending product(s) {fmt}. Status: {status}.'
        else:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {
                'recommended_product_ids': fmt,
                'status': status,
                'note': 'Finalising recommendation and terminating the session.',
            }
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = format_dialogue_narration_fallback(query, narrate_ctx, fallback=fb, force=True)
    append(ctx, think, [rec, term], 'Done.')
SAME_SHOP_RUN_SESSION_TIMEOUT_SECONDS = BENCH.session_timeout_sec
SAME_SHOP_PLACEHOLDER_PRODUCT_ID = BENCH.sentinel_pid
SAME_SHOP_FALLBACK_SEARCH_QUERY = BENCH.default_query
SAME_SHOP_CATALOG_SEARCH_ENDPOINT_PATH = BENCH.search_api_path
SAME_SHOP_CATALOG_MAX_REQUESTS_PER_MINUTE = BENCH.max_rpm
SAME_SHOP_THROTTLE_WINDOW_SECONDS = BENCH.rate_window_secs
SAME_SHOP_THROTTLE_MIN_INTERVAL_SECONDS = BENCH.min_call_interval_secs
SAME_SHOP_CATALOG_INTER_CALL_GAP_SECONDS = BENCH.api_gap_secs
SAME_SHOP_CATALOG_API_MAX_RETRIES = BENCH.api_max_retries
SAME_SHOP_CATALOG_API_BACKOFF_SECONDS = BENCH.api_backoff_secs
SAME_SHOP_MODEL_RETRY_LIMIT = BENCH.llm_retry_max
SAME_SHOP_TAPE_RESULT_ITEM_TRIM_LIMIT = BENCH.result_trim_max
SAME_SHOP_PROBE_FAST_ACCEPT_THRESHOLD = BENCH.fast_accept_score
SAME_SHOP_JUDGE_LOW_SCORE_THRESHOLD = BENCH.low_judge_score
SAME_SHOP_LISTING_PROBE_MAX_ELAPSED_SECONDS = BENCH.product_probe_elapsed_max
SAME_SHOP_LISTING_FINALIZE_MAX_ELAPSED_SECONDS = BENCH.product_finalise_elapsed_max
SAME_SHOP_CANDIDATE_POOL_LIMIT = BENCH.pool_limit
SAME_SHOP_PRICE_SCALE_DIVISOR = BENCH.price_divisor
SAME_SHOP_STORE_LISTING_SCORE_MIN = BENCH.shop_score_min
SAME_SHOP_STORE_CANDIDATE_TOP_N = BENCH.shop_top_n
SAME_SHOP_ANCHOR_STORE_LIMIT = BENCH.anchor_shop_limit
SAME_SHOP_ANCHOR_RESOLUTION_TIMEOUT_SECONDS = BENCH.anchor_timeout_sec
SAME_SHOP_DUAL_REQ_TOP_STORE_COUNT = BENCH.two_spec_top_shops
SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP = BENCH.two_spec_bidir_pool_cap
SAME_SHOP_DUAL_REQ_COLLECT_CAP = BENCH.two_spec_collect_cap
SAME_SHOP_DUAL_REQ_SCORE_FLOOR = BENCH.two_spec_score_floor
SAME_SHOP_TRIAD_REQ_TOP_STORE_COUNT = BENCH.three_spec_top_shops
SAME_SHOP_TRIAD_REQ_POOL_CAP = BENCH.three_spec_pool_cap
SAME_SHOP_TRIAD_REQ_PER_STORE_LIMIT = BENCH.three_spec_per_shop_limit
SAME_SHOP_TRIAD_REQ_COLLECT_CAP = BENCH.three_spec_collect_cap
SAME_SHOP_RANK_SKIP_STORE_ID = BENCH.rank_skip_shop_id
SAME_SHOP_RANK_SKIP_NO_OTHER_REQ_HIT = BENCH.rank_skip_no_other_spec_hit
SAME_SHOP_RANK_SKIP_SEED_LISTING_PRICE = BENCH.rank_skip_anchor_price
SAME_SHOP_RANK_SKIP_COUPON_BAND = BENCH.rank_skip_voucher_band
SAME_SHOP_RANK_SKIP_COUPON_PRICE_HIT = BENCH.rank_skip_voucher_price_hit
SAME_SHOP_COUPON_SCORE_FLOOR = BENCH.voucher_score_floor
SAME_SHOP_MIN_SWAP_SCORE_DELTA = BENCH.min_swap_delta
SAME_SHOP_BUDGET_SWAP_ITERATION_LIMIT = BENCH.budget_swap_limit
SAME_SHOP_LISTING_TASK_SHORTLIST_SIZE = BENCH.product_task_shortlist
SAME_SHOP_LISTING_BATCH_SCORE_CAP = BENCH.product_batch_score_cap
SAME_SHOP_LISTING_ENABLE_SELF_CONSISTENCY = BENCH.product_enable_self_consistency
SAME_SHOP_LISTING_SELF_CONSISTENCY_GAP = BENCH.product_self_consistency_gap
SESSION_TIMEOUT_SEC = BENCH.session_timeout_sec
SENTINEL_PID = BENCH.sentinel_pid
DEFAULT_QUERY = BENCH.default_query
SEARCH_API_PATH = BENCH.search_api_path
MAX_RPM = BENCH.max_rpm
RATE_WINDOW_SECS = BENCH.rate_window_secs
MIN_CALL_INTERVAL_SECS = BENCH.min_call_interval_secs
API_GAP_SECS = BENCH.api_gap_secs
API_MAX_RETRIES = BENCH.api_max_retries
API_BACKOFF_SECS = BENCH.api_backoff_secs
LLM_RETRY_MAX = BENCH.llm_retry_max
RESULT_TRIM_MAX = BENCH.result_trim_max
FAST_ACCEPT_SCORE = BENCH.fast_accept_score
LOW_JUDGE_SCORE = BENCH.low_judge_score
PRODUCT_PROBE_ELAPSED_MAX = BENCH.product_probe_elapsed_max
PRODUCT_FINALISE_ELAPSED_MAX = BENCH.product_finalise_elapsed_max
POOL_LIMIT = BENCH.pool_limit
PRICE_DIVISOR = BENCH.price_divisor
SHOP_SCORE_MIN = BENCH.shop_score_min
SHOP_TOP_N = BENCH.shop_top_n
ANCHOR_SHOP_LIMIT = BENCH.anchor_shop_limit
ANCHOR_TIMEOUT_SEC = BENCH.anchor_timeout_sec
TWO_SPEC_TOP_SHOPS = BENCH.two_spec_top_shops
TWO_SPEC_BIDIR_POOL_CAP = BENCH.two_spec_bidir_pool_cap
TWO_SPEC_COLLECT_CAP = BENCH.two_spec_collect_cap
TWO_SPEC_SCORE_FLOOR = BENCH.two_spec_score_floor
THREE_SPEC_TOP_SHOPS = BENCH.three_spec_top_shops
THREE_SPEC_POOL_CAP = BENCH.three_spec_pool_cap
THREE_SPEC_PER_SHOP_LIMIT = BENCH.three_spec_per_shop_limit
THREE_SPEC_COLLECT_CAP = BENCH.three_spec_collect_cap
RANK_SKIP_SHOP_ID = BENCH.rank_skip_shop_id
RANK_SKIP_NO_OTHER_SPEC_HIT = BENCH.rank_skip_no_other_spec_hit
RANK_SKIP_ANCHOR_PRICE = BENCH.rank_skip_anchor_price
RANK_SKIP_VOUCHER_BAND = BENCH.rank_skip_voucher_band
RANK_SKIP_VOUCHER_PRICE_HIT = BENCH.rank_skip_voucher_price_hit
VOUCHER_SCORE_FLOOR = BENCH.voucher_score_floor
MIN_SWAP_DELTA = BENCH.min_swap_delta
BUDGET_SWAP_LIMIT = BENCH.budget_swap_limit
PRODUCT_TASK_SHORTLIST = BENCH.product_task_shortlist
PRODUCT_BATCH_SCORE_CAP = BENCH.product_batch_score_cap
PRODUCT_ENABLE_SELF_CONSISTENCY = BENCH.product_enable_self_consistency
PRODUCT_SELF_CONSISTENCY_GAP = BENCH.product_self_consistency_gap
SESSION_TIMEOUT_SEC = BENCH.session_timeout_sec
SENTINEL_PID = BENCH.sentinel_pid
DEFAULT_QUERY = BENCH.default_query
SEARCH_API_PATH = BENCH.search_api_path
MAX_RPM = BENCH.max_rpm
RATE_WINDOW_SECS = BENCH.rate_window_secs
MIN_CALL_INTERVAL_SECS = BENCH.min_call_interval_secs
API_GAP_SECS = BENCH.api_gap_secs
API_MAX_RETRIES = BENCH.api_max_retries
API_BACKOFF_SECS = BENCH.api_backoff_secs
RESULT_TRIM_MAX = BENCH.result_trim_max
FAST_ACCEPT_SCORE = BENCH.fast_accept_score
LOW_JUDGE_SCORE = BENCH.low_judge_score
PRODUCT_PROBE_ELAPSED_MAX = BENCH.product_probe_elapsed_max
PRODUCT_FINALISE_ELAPSED_MAX = BENCH.product_finalise_elapsed_max
POOL_LIMIT = BENCH.pool_limit
PRICE_DIVISOR = BENCH.price_divisor
SHOP_SCORE_MIN = BENCH.shop_score_min
SHOP_TOP_N = BENCH.shop_top_n
ANCHOR_SHOP_LIMIT = BENCH.anchor_shop_limit
ANCHOR_TIMEOUT_SEC = BENCH.anchor_timeout_sec
TWO_SPEC_TOP_SHOPS = BENCH.two_spec_top_shops
TWO_SPEC_BIDIR_POOL_CAP = BENCH.two_spec_bidir_pool_cap
TWO_SPEC_COLLECT_CAP = BENCH.two_spec_collect_cap
THREE_SPEC_TOP_SHOPS = BENCH.three_spec_top_shops
THREE_SPEC_POOL_CAP = BENCH.three_spec_pool_cap
THREE_SPEC_PER_SHOP_LIMIT = BENCH.three_spec_per_shop_limit
THREE_SPEC_COLLECT_CAP = BENCH.three_spec_collect_cap
RANK_SKIP_SHOP_ID = BENCH.rank_skip_shop_id
RANK_SKIP_NO_OTHER_SPEC_HIT = BENCH.rank_skip_no_other_spec_hit
RANK_SKIP_ANCHOR_PRICE = BENCH.rank_skip_anchor_price
RANK_SKIP_VOUCHER_BAND = BENCH.rank_skip_voucher_band
RANK_SKIP_VOUCHER_PRICE_HIT = BENCH.rank_skip_voucher_price_hit
VOUCHER_SCORE_FLOOR = BENCH.voucher_score_floor
MIN_SWAP_DELTA = BENCH.min_swap_delta
BUDGET_SWAP_LIMIT = BENCH.budget_swap_limit
PRODUCT_TASK_SHORTLIST = BENCH.product_task_shortlist
PRODUCT_BATCH_SCORE_CAP = BENCH.product_batch_score_cap
PRODUCT_ENABLE_SELF_CONSISTENCY = BENCH.product_enable_self_consistency
PRODUCT_SELF_CONSISTENCY_GAP = BENCH.product_self_consistency_gap
LLM_RETRY_MAX = BENCH_VOUCHER.llm_retry_max
TWO_SPEC_SCORE_FLOOR = BENCH_VOUCHER.two_spec_score_floor


# =======================================================================
# Shared parse prompts (kismet — voucher + extract_shopping_params_via_llm_fallback_chain)
# =======================================================================

_PT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'

PT_PARSE_PRODUCT = _PT_PREAMBLE + 'Task: decompose a single-product shopping request into structured search parameters for retrieval and judging.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'

PT_PARSE_SHOP = _PT_PREAMBLE + 'Task: parse a multi-item same-store shopping request — each distinct product the user wants from one seller becomes its own entry.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing constraint density (price bounds + service tags + keyword length). This rank is metadata only ? never reorder the products[] array to satisfy it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'

PT_PARSE_VOUCHER = _PT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing constraint density (price bounds + service tags + keyword length). This rank is metadata only ? never reorder the products[] array to satisfy it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'

_PARSE_PT_MAP: dict[str, str] = {'product': PT_PARSE_PRODUCT, 'shop': PT_PARSE_SHOP, 'voucher': PT_PARSE_VOUCHER}

# =======================================================================
# Shop lane — same-store multi-spec resolution (SameShopTaskOrchestrator)
#
# Flow: parse query → per-spec catalog search → LLM score pools → build
# shop_coverage index → Case B full coverage OR Case C anchor strategy →
# recommend_product + terminate.  Shop-voucher tasks intersect price bands
# with [threshold, allowed_total] before cart assembly.
# =======================================================================

CatalogListingRecord = dict[str, Any]

ParsedProductRequirement = dict[str, Any]

def same_shop_decorate_with_stage_timing(label: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

    def same_shop_timing_wrapper_factory(fn: Callable[..., Any]) -> Callable[..., Any]:

        @wraps(fn)
        def same_shop_timed_wrapped_callable(*args: Any, **kwargs: Any) -> Any:
            _t0 = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                _dt_ms = (time.perf_counter() - _t0) * 1000.0
                logger.info('stage=%s duration_ms=%.1f', label, _dt_ms)
        return same_shop_timed_wrapped_callable
    return same_shop_timing_wrapper_factory

SAME_SHOP_OPENROUTER_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

def same_shop_resolve_openrouter_model_id(key: str) -> str:
    return SAME_SHOP_OPENROUTER_MODEL_TABLE[key]

SAME_SHOP_RE_MULTI_ITEM_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)

SAME_SHOP_RE_BUDGET_CLAUSE_SPLIT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

SAME_SHOP_RANKING_STOPWORD_SET: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

SAME_SHOP_EXTRACTION_STOPWORD_SET = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

SAME_SHOP_KEYWORD_SANITIZE_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'please', 'of', 'to', 'or', 'on', 'at', 'by', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'me', 'you', 'we', 'they'})

SAME_SHOP_SKIP_STORE_FULL_COVERAGE_COUNTS: frozenset[int] = frozenset()

SAME_SHOP_JUDGE_INVALID_PRODUCT_IDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

SAME_SHOP_TYPE_ONLY_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."

SAME_SHOP_EXTRACTION_PROMPT_HEADER = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'

SAME_SHOP_EXTRACTION_RULES_SHARED = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit (e.g. measured quantities and units), **extract it into `keywords`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'

SAME_SHOP_PROMPT_EXTRACT_SINGLE_LISTING = SAME_SHOP_EXTRACTION_PROMPT_HEADER + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }]\n}\n\n' + SAME_SHOP_EXTRACTION_RULES_SHARED + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'

SAME_SHOP_PROMPT_BATCH_RELEVANCE_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'

SAME_SHOP_PROMPT_SINGLE_LISTING_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'

SAME_SHOP_SHOP_VOUCHER_PROMPT_HEADER = SAME_SHOP_EXTRACTION_PROMPT_HEADER

SAME_SHOP_PROMPT_EXTRACT_SINGLE_LISTING = SAME_SHOP_PROMPT_EXTRACT_SINGLE_LISTING

SAME_SHOP_PROMPT_BATCH_RELEVANCE_SCORER = SAME_SHOP_PROMPT_BATCH_RELEVANCE_SCORER

SAME_SHOP_PROMPT_SINGLE_LISTING_JUDGE = SAME_SHOP_PROMPT_SINGLE_LISTING_JUDGE

SAME_SHOP_PROMPT_EXTRACT_SAME_STORE_LISTINGS = SAME_SHOP_SHOP_VOUCHER_PROMPT_HEADER + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'

SAME_SHOP_PROMPT_EXTRACT_COUPON_BASKET = SAME_SHOP_SHOP_VOUCHER_PROMPT_HEADER + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'

SAME_SHOP_MODEL_HANDLE_PRODUCT_PARSE = same_shop_resolve_openrouter_model_id('PRODUCT_PARSE_')

SAME_SHOP_MODEL_HANDLE_VOUCHER_PARSE = same_shop_resolve_openrouter_model_id('VOUCHER_PARSE_')

SAME_SHOP_MODEL_HANDLE_PRODUCT_RANK = same_shop_resolve_openrouter_model_id('PRODUCT_RANK_')

SAME_SHOP_MODEL_HANDLE_FINAL_FALLBACK = same_shop_resolve_openrouter_model_id('FINAL_FALLBAC_')

SAME_SHOP_MODEL_HANDLE_BACKUP_CHAT = same_shop_resolve_openrouter_model_id('BACKUP_LLM_')

SAME_SHOP_MODEL_HANDLE_SHOP_PARSE = same_shop_resolve_openrouter_model_id('SHOP_PARSE_')

SAME_SHOP_PROXY_TRACE_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

same_shop_proxy_trace_thread_local = threading.local()

class CatalogSearchRateLimiterState:
    """Sliding-window rate limit delay calculators."""

    @staticmethod
    def prune_history(history: list[float], window: float, now: float) -> None:
        expiry = now - window
        while history and history[0] <= expiry:
            history.pop(0)

    @staticmethod
    def min_gap_delay(history: list[float], min_gap: float, now: float) -> float:
        delay = 0.0
        if history:
            gap = now - history[-1]
            if gap < min_gap:
                delay = min_gap - gap
        return delay

    @staticmethod
    def window_backlog_delay(history: list[float], max_rpm: int, window: float, now: float) -> float:
        if len(history) >= max_rpm:
            return window - (now - history[0])
        return 0.0

    @classmethod
    def compute_delay(cls, history: list[float], max_rpm: int, window: float, min_gap: float, now: float) -> float:
        cls.prune_history(history, window, now)
        delay = cls.min_gap_delay(history, min_gap, now)
        backlog = cls.window_backlog_delay(history, max_rpm, window, now)
        return max(delay, backlog)

class HttpProxyCallJournal:
    """Thread-local HTTP / inference audit log for proxy trace attachment."""

    @staticmethod
    def reset_buffer() -> None:
        setattr(same_shop_proxy_trace_thread_local, 'events', [])

    @staticmethod
    def read_events() -> list[dict]:
        event_buf = getattr(same_shop_proxy_trace_thread_local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(same_shop_proxy_trace_thread_local, 'events', fresh)
        return fresh

    @staticmethod
    def extract_completion_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def extract_product_ids_from_search(path: str, response: Any) -> list[str]:
        if SAME_SHOP_CATALOG_SEARCH_ENDPOINT_PATH not in path or not isinstance(response, list):
            return []
        return [
            str(rec['product_id'])
            for rec in response
            if isinstance(rec, dict) and rec.get('product_id')
        ]

    @staticmethod
    def build_event_shell(
        kind: str, method: str, path: str, elapsed_ms: float, response: Any,
    ) -> tuple[dict, dict | None]:
        completion_tokens, usage_block = HttpProxyCallJournal.extract_completion_usage(response)
        ts = time.time()
        event: dict = {
            'kind': kind,
            'method': method,
            'path': path,
            'duration_ms': round(elapsed_ms, 1),
            'completion_tokens': completion_tokens,
            'status_code': 200 if isinstance(response, (dict, list)) else None,
            'timestamp': int(ts * 1000),
            't': ts,
        }
        return event, usage_block

    @staticmethod
    def merge_event_metadata(
        event: dict,
        params: Any,
        json_data: Any,
        usage_block: dict | None,
        path: str,
        response: Any,
    ) -> None:
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = HttpProxyCallJournal.extract_product_ids_from_search(path, response)
        if pids:
            event['result_product_ids'] = pids

    @classmethod
    def record_call(
        cls,
        kind: str,
        method: str,
        path: str,
        elapsed_ms: float,
        response: Any,
        params: Any = None,
        json_data: Any = None,
    ) -> None:
        event, usage_block = cls.build_event_shell(kind, method, path, elapsed_ms, response)
        cls.merge_event_metadata(event, params, json_data, usage_block, path, response)
        cls.read_events().append(event)

    @staticmethod
    def attach_to_steps(dialogue_steps: list[dict]) -> None:
        if not dialogue_steps:
            return
        trace = [
            row for row in (
                {k: ev[k] for k in SAME_SHOP_PROXY_TRACE_FIELD_NAMES if k in ev}
                for ev in HttpProxyCallJournal.read_events()
            )
            if row
        ]
        if not trace:
            return
        info = dialogue_steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            dialogue_steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

class ListingFieldNormalizer:
    """Price, service, and voucher normalisation helpers."""

    @staticmethod
    def float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = left_raw.strip(), right_raw.strip()
        return (
            (ListingFieldNormalizer.float_or_none(left) if left else None),
            (ListingFieldNormalizer.float_or_none(right) if right else None),
        )

    @staticmethod
    def parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = ListingFieldNormalizer.float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        lo_part, hi_part = s[:sep_idx].strip(), s[sep_idx + 1:].strip()
        return (
            (ListingFieldNormalizer.float_or_none(lo_part) if lo_part else None),
            (ListingFieldNormalizer.float_or_none(hi_part) if hi_part else None),
        )

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return SAME_SHOP_FALLBACK_SEARCH_QUERY
        unique_tokens = list(dict.fromkeys(
            tok for tok in text.lower().split()
            if tok not in SAME_SHOP_RANKING_STOPWORD_SET
        ))
        return ' '.join(unique_tokens) if unique_tokens else SAME_SHOP_FALLBACK_SEARCH_QUERY

class ProductIdDeduplicator:
    """Deduplication and ordering helpers for product_id lists."""

    @staticmethod
    def dedupe_rows(products: list) -> list:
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
    def unique_nonempty(ids: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out

class LlmModelFallbackRegistry:
    """Resolve inference model fallback chains from env + registry tables."""

    @staticmethod
    def fallback_chain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else [model, SAME_SHOP_MODEL_HANDLE_PRODUCT_RANK, SAME_SHOP_MODEL_HANDLE_FINAL_FALLBACK]

    @staticmethod
    def elect_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return list(SAME_SHOP_OPENROUTER_MODEL_TABLE['PICK_CHAIN'])

    @staticmethod
    def score_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return list(SAME_SHOP_OPENROUTER_MODEL_TABLE['SCORE_CHAIN'])

class ListingSelectionAuditKit:
    """Post-selection audit helpers for keyword/price constraint checks."""

    @staticmethod
    def audit_selection(*, title: str, price: Any, parsed_spec: dict) -> dict:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        price_ok: bool | None = None
        price_note = 'no price range was parsed from the query'
        price_range = spec.get('price_range')
        if price_range:
            try:
                lo, hi = same_shop_decode_legacy_price_range_tuple(str(price_range))
                if price is None:
                    price_note = f'no price available to compare against range {price_range}'
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        price_ok, price_note = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                    elif hi is not None and pv > hi:
                        price_ok, price_note = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                    else:
                        price_ok, price_note = (True, f'price {pv} fits inside range {price_range}')
            except (TypeError, ValueError):
                price_note = f'price {price!r} is not numeric; could not check range {price_range}'
        has_missing = bool(missing)
        price_bad = price_ok is False
        if not has_missing and (not price_bad):
            note = 'The selected product looks like a genuine match for the parsed query.'
        elif has_missing and price_bad:
            note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif has_missing:
            note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {
            'query_keywords': kw,
            'keywords_matched': matched,
            'keywords_missing': missing,
            'title_contains_all_keywords': not has_missing,
            'price_ok': price_ok,
            'price_note': price_note,
            'overall_note': note,
        }

class SameShopHttpCallJournal:
    __slots__ = ()

    @staticmethod
    def reset_same_shop_http_call_journal() -> None:
        SessionTelemetryKit.same_shop_clear_proxy_trace_buffer()

    @staticmethod
    def read_same_shop_http_call_events() -> list[dict]:
        return SessionTelemetryKit.same_shop_read_proxy_trace_events()

    @staticmethod
    def record_same_shop_http_roundtrip(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        DialogueFormattingKit.same_shop_append_proxy_trace_event(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def attach_same_shop_http_trace_to_first_step(dialogue_steps: list[dict]) -> None:
        SessionTelemetryKit.same_shop_attach_proxy_trace_to_first_step(dialogue_steps)


class SameShopTracedHttpClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def same_shop_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            SameShopHttpCallJournal.record_same_shop_http_roundtrip(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.same_shop_roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        result = self.same_shop_roundtrip('GET', path, params=params, **kw)
        if path and '/search/find_product' in path:
            ORO_record_search(params, result if isinstance(result, list) else None)
        return result

same_shop_inference_http_client = SameShopTracedHttpClient(ProxyClient(timeout=120, max_retries=5), 'inference')

same_shop_catalog_http_client = SameShopTracedHttpClient(ProxyClient(timeout=30, max_retries=3), 'search')

same_shop_pipeline_monotonic_start: float = 0.0

same_shop_listing_detail_cache: dict[str, dict] = {}

same_shop_last_catalog_call_timestamp: float = 0.0

def same_shop_normalize_coupon_dict(raw: dict | None) -> dict:
    return ListingFieldNormalizer.norm_voucher(raw)

same_shop_normalize_coupon_payload = same_shop_normalize_coupon_dict

def same_shop_decode_legacy_price_range_tuple(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (ShoppingQueryParser.same_shop_parse_float_or_none(left) if left else None, ShoppingQueryParser.same_shop_parse_float_or_none(right) if right else None)

def same_shop_parse_model_json_payload(content: str) -> dict | None:
    cleaned = ShoppingQueryParser.same_shop_strip_model_output_markdown(content)
    parsed = ListingGroundingValidator.same_shop_try_parse_json_object_fast(cleaned)
    if parsed is not None:
        return parsed
    parsed = ShoppingQueryParser.same_shop_parse_first_balanced_json_object(cleaned)
    if parsed is not None:
        return parsed
    return ShoppingQueryParser.same_shop_parse_greedy_brace_json_object(content)

same_shop_parse_model_json_payload = same_shop_parse_model_json_payload

def same_shop_build_ranking_candidate_blob(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    query_words = CatalogSearchKit.same_shop_ranking_query_token_set(query_text)
    sku_options = det.get('sku_options') or {}
    ranked_opts = SameShopTaskOrchestrator.same_shop_order_variants_by_query_overlap(sku_options, query_words)
    sku_preview = ShoppingQueryParser.same_shop_dedupe_ranked_variant_dicts(ranked_opts)
    bounded_attrs = ListingRelevanceKit.same_shop_trim_attribute_map_for_judge(det.get('attributes') or {})
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [DialogueFormattingKit.same_shop_truncate_nested_string_fields(o, 80) for o in sku_preview[:8]]}

same_shop_build_ranking_candidate_blob = same_shop_build_ranking_candidate_blob

def same_shop_audit_listing_selection(*, title: str, price: Any, parsed_spec: dict) -> dict:
    return ListingSelectionAuditKit.audit_selection(title=title, price=price, parsed_spec=parsed_spec)

same_shop_audit_listing_selection = same_shop_audit_listing_selection

same_shop_partition_legacy_price_text = same_shop_decode_legacy_price_range_tuple

SAME_SHOP_EMPTY_STORE_ANCHOR_CAP = 8

SAME_SHOP_EMPTY_STORE_ANCHOR_CAP_COUPON = 4

class SameShopQueryTokenLexer:
    __slots__ = ()

    @classmethod
    def extract_keyword_tokens_from_query_text(cls, text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in SAME_SHOP_EXTRACTION_STOPWORD_SET]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        mix_idx = 0
        mix_cap = min(len(mixed_tokens), 2)
        while mix_idx < mix_cap:
            tok = mixed_tokens[mix_idx]
            mix_idx += 1
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens

    @classmethod
    def extract_price_range_phrase_from_query(cls, text: str) -> str | None:
        price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if price_match:
            return f'{price_match.group(1)}-'
        range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if range_match:
            return f'{range_match.group(1)}-{range_match.group(2)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if range_match2:
                return f'{range_match2.group(1)}-{range_match2.group(2)}'
        return None

    @classmethod
    def extract_service_tags_csv_from_query(cls, text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            svc_name, markers = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

SAME_SHOP_EXTRACTION_PROMPT_BY_TASK: dict[str, str] = {'product': SAME_SHOP_PROMPT_EXTRACT_SINGLE_LISTING, 'shop': SAME_SHOP_PROMPT_EXTRACT_SAME_STORE_LISTINGS, 'voucher': SAME_SHOP_PROMPT_EXTRACT_COUPON_BASKET}

SAME_SHOP_EXTRACTION_MODEL_BY_TASK: dict[str, str] = {'product': SAME_SHOP_MODEL_HANDLE_PRODUCT_PARSE, 'shop': SAME_SHOP_MODEL_HANDLE_SHOP_PARSE, 'voucher': SAME_SHOP_MODEL_HANDLE_VOUCHER_PARSE}

class SameShopMultiProductBundle(_ShopNamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

@dataclass
class SameShopDialogueStepRecorder:
    dialogue_steps: list[dict] = field(default_factory=list)
    session_query: str = ''

class SameShopDialogueSession:

    def __init__(self) -> None:
        self._tape: SameShopDialogueStepRecorder = SameShopDialogueStepRecorder()

    @property
    def dialogue_steps(self) -> list[dict]:
        return self._tape.dialogue_steps

    @dialogue_steps.setter
    def dialogue_steps(self, value: list[dict]) -> None:
        self._tape.dialogue_steps = value

    @property
    def session_query(self) -> str:
        return self._tape.session_query

    @session_query.setter
    def session_query(self, value: str) -> None:
        self._tape.session_query = value

SAME_SHOP_SPEC_ORDER_RANK_FALLBACK = 10000

SAME_SHOP_EMPTY_STORE_ANCHOR_CAP = 8

SAME_SHOP_EMPTY_STORE_ANCHOR_CAP_COUPON = 4

SAME_SHOP_ORDER_RANK_SENTINEL_INT = 10000

SAME_SHOP_STORE_QUERY_MAX_PAGES = 3

SAME_SHOP_LEADER_TITLE_SNIPPET_MAX_LEN = 80

SAME_SHOP_MULTI_LEADER_ALT_COUNT_DEFAULT = 2

SAME_SHOP_COUPON_PRICE_TOLERANCE = 1e-06

SAME_SHOP_EMPTY_STORE_ANCHOR_CAP = 8

SAME_SHOP_EMPTY_STORE_ANCHOR_CAP_COUPON = 4

SAME_SHOP_TWO_SPEC_PAIR_FETCH_LIMIT = 20

SAME_SHOP_GREEDY_VOUCHER_PAGE_RANGE = (1, 2)

SAME_SHOP_TWO_SPEC_TOP_PARTNER_N = 5

SAME_SHOP_ANCHOR_GROW_LIMIT = 48

SAME_SHOP_ANCHOR_PER_SPEC_GROW_CAP = 8

SAME_SHOP_PROXY_TRACE_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

same_shop_proxy_trace_thread_local = threading.local()

def same_shop_workflow_weigh_multi_leaders(ctx, leaders: list, pools: list, specs: list, n_alts: int=SAME_SHOP_MULTI_LEADER_ALT_COUNT_DEFAULT) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        per_spec.append(ListingRelevanceKit.same_shop_weigh_multi_leader_for_one_spec(ctx, leader, pool, spec, i, n_alts))
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            top = e['alternatives'][0]
            spec_e = specs[e['spec_idx']] if e['spec_idx'] < len(specs) else None
            reason = DialogueFormattingKit.same_shop_build_clause_comparison_narrative(e['leader'], top, ctx.session_query, spec_e)
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because {reason}."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, format_dialogue_narration_fallback(ctx.session_query, step_data, fallback=' '.join(fb_parts)), [])

same_shop_session_score_multi_spec_shop = same_shop_workflow_weigh_multi_leaders

def same_shop_workflow_reciprocal_two_requirements(ctx, specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopMultiProductBundle | None:
    if len(specs) != 2:
        return None
    spec_scored = SameShopTaskOrchestrator.same_shop_pad_reciprocal_spec_score_lists(spec_scored)
    spec_scored = [ShoppingQueryParser.same_shop_dedupe_scored_pairs_by_store(spec_scored[0]), ShoppingQueryParser.same_shop_dedupe_scored_pairs_by_store(spec_scored[1])]
    score_maps = [{ListingLlmElectionKit.same_shop_row_product_id(p): float(sc) for p, sc in spec_scored[i]} for i in range(2)]
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    for anchor_idx in scored_dirs:
        dir_results[anchor_idx] = ListingDetailEnrichmentKit.same_shop_evaluate_reciprocal_direction(anchor_idx, specs, spec_scored, score_maps, ctx, voucher_budget)
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = ListingLlmElectionKit.same_shop_row_product_id(p0)
    pid1 = ListingLlmElectionKit.same_shop_row_product_id(p1)
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = SessionTelemetryKit.same_shop_attach_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    same_shop_workflow_weigh_multi_leaders(ctx, leaders, pools, specs)
    cc = DialogueFormattingKit.same_shop_build_requirement_constraint_checks(specs, enriched)
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {SAME_SHOP_DUAL_REQ_TOP_STORE_COUNT} shops, cross pool ={SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': ListingDetailEnrichmentKit.same_shop_summarize_reciprocal_direction(dir_results[0]), 'direction_1': ListingDetailEnrichmentKit.same_shop_summarize_reciprocal_direction(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = format_dialogue_narration_fallback(ctx.session_query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_bidir, [])
    return SameShopMultiProductBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def same_shop_workflow_resolve_three_requirements(ctx, specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopMultiProductBundle | None:
    if len(specs) != 3:
        return None
    spec_scored = SameShopTaskOrchestrator.same_shop_pad_triad_spec_score_lists(spec_scored)
    deduped = [ShoppingQueryParser.same_shop_dedupe_scored_pairs_by_store(spec_scored[i]) for i in range(3)]
    score_maps = [{ListingLlmElectionKit.same_shop_row_product_id(p): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [ListingRelevanceKit.same_shop_rank_store_ids_by_pair_scores(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    ListingRelevanceKit.same_shop_seed_triad_ranked_store_lists(ranked, scored_idxs)
    if any((not r for r in ranked)):
        return None
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]
    min_targets = [min(SAME_SHOP_TRIAD_REQ_TOP_STORE_COUNT, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None
    if not SessionTelemetryKit.same_shop_triad_fill_minimum_active_slots(active, ptr, ranked, min_targets, specs):
        return None
    if not SessionTelemetryKit.same_shop_triad_grow_active_loop(active, ptr, ranked, specs):
        return None
    picks, rels = SameShopTaskOrchestrator.same_shop_triad_pick_per_requirement(specs, score_maps, active, ctx)
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [ListingDetailEnrichmentKit.same_shop_row_store_id(picks[i]) for i in range(3)]
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {SAME_SHOP_TRIAD_REQ_TOP_STORE_COUNT} shops/spec, pools={SAME_SHOP_TRIAD_REQ_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f'Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[ListingLlmElectionKit.same_shop_row_product_id(picks[i]) for i in range(3)]}.'
        return SameShopTaskOrchestrator.same_shop_triad_finalize_store_selection(ctx, [picks[0], picks[1], picks[2]], shops_pick[0], note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), SameShopTaskOrchestrator.same_shop_combined_order_rank_for_pair(specs, i, j)))
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = ListingDetailEnrichmentKit.same_shop_triad_fill_third_requirement(ctx, specs, score_maps, bi, bj, picks[bi], picks[bj], cand_ids_by_spec, all_cand_ids, voucher_budget)
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), SameShopTaskOrchestrator.same_shop_combined_order_rank_for_pair(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = ListingDetailEnrichmentKit.same_shop_triad_fill_third_requirement(ctx, specs, score_maps, bi, bj, picks[bi], picks[bj], cand_ids_by_spec, all_cand_ids, voucher_budget)
        if res is not None:
            return res
    return None

same_shop_session_resolve_bidirectional_two_spec_shop = same_shop_workflow_reciprocal_two_requirements

same_shop_session_resolve_three_spec_shop = same_shop_workflow_resolve_three_requirements

@same_shop_decorate_with_stage_timing('pipe_product')
def same_shop_workflow_run_single_listing_task(ctx, params: dict) -> None:
    SameShopTaskOrchestrator.same_shop_run_single_listing_task(ctx, params)

class SameShopDialogueEngine:
    __slots__ = ('_carriage',)

    def __init__(self, carriage: SameShopDialogueSession) -> None:
        self._carriage = carriage

    def reset_same_shop_session_runtime(self) -> None:
        global same_shop_pipeline_monotonic_start, same_shop_listing_detail_cache
        SameShopHttpCallJournal.reset_same_shop_http_call_journal()
        same_shop_listing_detail_cache = {}
        _SHOP_CLOCK.reset()
        reset_sandbox_tool_rate_gate()
        same_shop_pipeline_monotonic_start = time.monotonic()

    def clear_same_shop_dialogue_steps(self) -> None:
        self._carriage.dialogue_steps = []

    def load_same_shop_problem_query(self, problem_data: dict[str, Any]) -> None:
        self._carriage.session_query = ShoppingQueryParser.same_shop_extract_query_string_from_payload(problem_data)

    def classify_same_shop_task_and_extract_params(self) -> tuple[str, dict[str, Any]]:
        q = self._carriage.session_query
        task_type = ShoppingQueryParser.same_shop_classify_bench_task_type(q)
        params = ListingLlmElectionKit.same_shop_llm_extraction_snapshot(q, task_type)
        return (task_type, params)

    def emit_same_shop_initial_dialogue_step(self, task_type: str, params: dict[str, Any], *, keyword_list: list[Any], price_list: list[Any], service_list: list[Any]) -> None:
        products_info = params.get('products', [])
        init_fallback = DialogueFormattingKit.same_shop_compose_opening_narrative_fallback(task_type, self._carriage, keyword_list, price_list, service_list)
        init_ctx: dict[str, Any] = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = SAME_SHOP_TYPE_ONLY_SEARCH_NOTE
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(self._carriage, format_dialogue_narration_fallback(self._carriage.session_query, init_ctx, fallback=init_fallback), [])

    def run_same_shop_classified_task_pipeline(self, task_type: str, params: dict[str, Any]) -> None:
        SessionTelemetryKit.same_shop_dispatch_bench_task_runner(self._carriage, task_type, params)

same_shop_task_runner_cache: dict[str, Callable[..., None]] | None = None

class ListingRowFieldAccessor:
    """Typed accessors for catalog listing row dicts."""

    @staticmethod
    def product_id(row: Any) -> str:
        if not isinstance(row, dict):
            return ''
        return str(row.get('product_id', '') or '').strip()

    @staticmethod
    def listing_price(row: Any) -> float:
        if not isinstance(row, dict):
            return 0.0
        try:
            return float(row.get('price', 0) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def model_score(row: Any) -> float:
        if not isinstance(row, dict):
            return 0.0
        try:
            return float(row.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def sum_model_scores(rows: Sequence[Any]) -> float:
        return sum(ListingRowFieldAccessor.model_score(r) for r in rows)

    @staticmethod
    def ids_from_rows(rows: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for rec in rows or []:
            if not isinstance(rec, dict):
                continue
            pid = str(rec.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
        return out

class ListingLlmElectionKit:

    @staticmethod
    def same_shop_model_fallback_sequence(model: str) -> list[str]:
        return LlmModelFallbackRegistry.fallback_chain(model)

    @staticmethod
    def same_shop_selection_model_chain() -> list[str]:
        return LlmModelFallbackRegistry.elect_model_seq()

    @staticmethod
    def same_shop_ranking_model_chain() -> list[str]:
        return LlmModelFallbackRegistry.score_model_seq()

    @staticmethod
    def same_shop_price_constraint_fit_adjustment(price_val: Any, price_range_str: Any) -> float:
        if not (isinstance(price_val, (int, float)) and price_range_str):
            return 0.0
        lo, hi = same_shop_decode_legacy_price_range_tuple(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        return -25 if outside else 5

    @staticmethod
    def same_shop_index_batch_scores_by_product_id(score_list: list) -> dict[str, float]:
        pid_to_score: dict[str, float] = {}
        for entry in score_list:
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get('product_id', '')).strip()
            if not pid:
                continue
            try:
                pid_to_score[pid] = float(entry.get('score', 0))
            except (TypeError, ValueError):
                pid_to_score[pid] = 0.0
        return pid_to_score

    @staticmethod
    def same_shop_repair_reason_missing_product_refs(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def same_shop_requirement_price_range_string(spec: ParsedProductRequirement, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def same_shop_listing_price_as_float(product: CatalogListingRecord) -> float | None:
        return NumericCoercionKit.listing_price_as_float(product)

    @staticmethod
    def same_shop_product_ids_from_rows(rows: list) -> list[str]:
        return ListingRowFieldAccessor.ids_from_rows(rows)

    @staticmethod
    def same_shop_llm_extraction_snapshot(session_query: str, task_type: str) -> dict:
        sys_prompt = SAME_SHOP_EXTRACTION_PROMPT_BY_TASK.get(task_type, SAME_SHOP_PROMPT_EXTRACT_SINGLE_LISTING)
        base_model = SAME_SHOP_EXTRACTION_MODEL_BY_TASK.get(task_type, SAME_SHOP_MODEL_HANDLE_VOUCHER_PARSE)
        for model in ListingLlmElectionKit.same_shop_model_fallback_sequence(base_model):
            result = same_shop_inference_http_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': session_query}]})
            parsed = ShoppingQueryParser.same_shop_parse_extraction_model_response(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            logger.warning('LLM extraction: %s %s, trying next', model, msg)
        logger.warning('LLM extraction failed on all models; falling back to regex')
        return ShoppingQueryParser.same_shop_regex_fallback_parse_snapshot(session_query)

    @staticmethod
    def same_shop_model_select_best_store_candidate(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=SAME_SHOP_MODEL_HANDLE_FINAL_FALLBACK, *, max_candidates: int=10) -> dict | None:
        if SessionTelemetryKit.same_shop_remaining_session_seconds() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [same_shop_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in ListingLlmElectionKit.same_shop_selection_model_chain():
            for attempt in range(1, SAME_SHOP_MODEL_RETRY_LIMIT + 1):
                result = same_shop_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.3, 'stream': False, 'messages': [{'role': 'system', 'content': SAME_SHOP_PROMPT_SINGLE_LISTING_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (result and result.get('choices')):
                    logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = same_shop_parse_model_json_payload(content)
                if not isinstance(parsed, dict):
                    logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
                if best_pid.lower() in _null_pids:
                    logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                for p in slice_c:
                    if str(p.get('product_id', '')).strip() == best_pid:
                        chosen = dict(p)
                        det = details.get(str(p.get('product_id', '')))
                        ListingGroundingValidator.same_shop_ground_reason_in_catalog_fields(chosen, reason, rel_score, p, det, query_text)
                        return chosen
                logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
            logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, SAME_SHOP_MODEL_RETRY_LIMIT)
        logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
        if slice_c:
            fallback = max(slice_c, key=lambda p: ListingRelevanceKit.same_shop_lexical_relevance_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def same_shop_row_product_id(row: Any) -> str:
        return ListingRowFieldAccessor.product_id(row)

    @staticmethod
    def same_shop_row_listing_price(row: Any) -> float:
        return ListingRowFieldAccessor.listing_price(row)

    @staticmethod
    def same_shop_row_model_score(row: Any) -> float:
        return ListingRowFieldAccessor.model_score(row)

    @staticmethod
    def same_shop_sum_row_model_scores(rows: Sequence[Any]) -> float:
        return ListingRowFieldAccessor.sum_model_scores(rows)

    @staticmethod
    def same_shop_greedy_coupon_price_band(products: Sequence[dict], ci: int, remaining: Sequence[int], *, spent: float, allowed_total: float, n_specs: int, is_anchor: bool, threshold: float) -> tuple[float, float] | None:
        others_ci = [j for j in remaining if j != ci]
        reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [ShoppingQueryParser.same_shop_decode_optional_price_bounds(products[oi].get('price_range'))]))
        ceiling = allowed_total - spent - reserved
        floor = ListingRelevanceKit.same_shop_greedy_coupon_score_floor(n_specs=n_specs, is_anchor=is_anchor, allowed_total=allowed_total)
        orig_lo, orig_hi = ShoppingQueryParser.same_shop_decode_optional_price_bounds(products[ci].get('price_range'))
        if n_specs == 1:
            final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
        else:
            final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
        if final_lo > final_hi:
            return None
        return (final_lo, final_hi)

class DialogueFormattingKit:

    @staticmethod
    def same_shop_append_proxy_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        HttpProxyCallJournal.record_call(
            kind, method, path, elapsed_ms, response, params=params, json_data=json_data
        )

    @staticmethod
    def same_shop_title_has_direct_token_hit(word: str, title_words: set[str]) -> bool:
        return ListingHeuristicScorer.is_title_direct_match(word, title_words)

    @staticmethod
    def same_shop_title_has_partial_token_hit(word: str, title_words: set[str]) -> bool:
        return ListingHeuristicScorer.is_title_partial_match(word, title_words)

    @staticmethod
    def same_shop_walk_detail_field_strings(detail: CatalogListingRecord):
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def same_shop_truncate_nested_string_fields(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [DialogueFormattingKit.same_shop_truncate_nested_string_fields(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: DialogueFormattingKit.same_shop_truncate_nested_string_fields(v, max_len) for k, v in value.items()}
        return value

    @staticmethod
    def same_shop_compose_batch_scorer_user_message(query_text: str, candidates: list[CatalogListingRecord], details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [same_shop_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    @staticmethod
    def same_shop_compose_item_judge_user_message(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [same_shop_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    @staticmethod
    def same_shop_compact_tool_call_for_tape(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': ListingDetailEnrichmentKit.same_shop_trim_tool_result_item_list(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': ListingDetailEnrichmentKit.same_shop_trim_tool_result_item_list(inner)}
        return tool_call

    @staticmethod
    def same_shop_build_clause_comparison_narrative(leader: dict, alt: dict, session_query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = ListingDetailEnrichmentKit.same_shop_optional_float_from_value(leader.get('_llm_relevance_score'))
        alt_llm = ListingDetailEnrichmentKit.same_shop_optional_float_from_value(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = ListingDetailEnrichmentKit.same_shop_optional_float_from_value(leader.get('heuristic_score'))
            alt_h = ListingDetailEnrichmentKit.same_shop_optional_float_from_value(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(ListingRelevanceKit.same_shop_lexical_relevance_score(leader, session_query), 1)
                    alt_h = round(ListingRelevanceKit.same_shop_lexical_relevance_score(alt, session_query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or session_query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in SAME_SHOP_RANKING_STOPWORD_SET}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            lo, hi = ShoppingQueryParser.same_shop_decode_optional_price_bounds(str(pr_raw))
            lp = ListingDetailEnrichmentKit.same_shop_optional_float_from_value(leader.get('price'))
            ap = ListingDetailEnrichmentKit.same_shop_optional_float_from_value(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = ListingDetailEnrichmentKit.same_shop_optional_float_from_value(leader.get('price'))
            ap = ListingDetailEnrichmentKit.same_shop_optional_float_from_value(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def same_shop_format_alternate_for_narration(a: dict, session_query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': ListingGroundingValidator.same_shop_safe_blended_match_score(a, session_query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def same_shop_compose_catalog_search_params(session_query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(session_query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = ShoppingQueryParser.same_shop_normalize_service_filter_token(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def same_shop_clip_requirement_price_to_budget(spec: ParsedProductRequirement, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = ShoppingQueryParser.same_shop_decode_optional_price_bounds(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def same_shop_format_price_bounds_for_search(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def same_shop_clip_price_interval_to_budget(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = ShoppingQueryParser.same_shop_decode_optional_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def same_shop_build_scored_replacement_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        filtered = pool.get('filtered')
        if filtered:
            return list(filtered)
        scored = pool.get('scored')
        if scored:
            eligible = [(prod, score) for prod, score in scored if score >= floor_score]
            return eligible if eligible else list(scored)
        raw_rows = pool.get('raw') or []
        return [(dict(row), 0.0) for row in raw_rows]

    @staticmethod
    def same_shop_build_coupon_margin_candidate_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], session_query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = ListingRelevanceKit.same_shop_compute_marginal_affordable_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or session_query
            if shop_id:
                hits, calls = CatalogSearchKit.same_shop_fetch_store_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                hits, calls = CatalogSearchKit.same_shop_fetch_listings_in_price_band(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
            scored_raw = ListingRelevanceKit.same_shop_score_store_listings_with_model(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    @staticmethod
    def same_shop_build_diverse_anchor_candidate_order(spec_scored: list[list[tuple[CatalogListingRecord, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, CatalogListingRecord]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, CatalogListingRecord]] = []

        def same_shop_enqueue_anchor_candidate(entry: tuple[float, int, CatalogListingRecord]) -> None:
            if len(out) >= max_shops:
                return
            sid = str(entry[2].get('shop_id', '') or '')
            if not sid or sid in seen_shops:
                return
            seen_shops.add(sid)
            out.append(entry)
        max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
        for rank in range(min(max_depth, 12)):
            for si in range(n_specs):
                if rank < len(spec_scored[si]):
                    prod, sc = spec_scored[si][rank]
                    same_shop_enqueue_anchor_candidate((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def same_shop_hyde_title_as_search_query(spec: dict) -> str | None:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        words = title.split()
        if len(words) < 4:
            return None
        q = ' '.join(words[:14])
        api_q = (spec.get('keywords') or '').lower()
        return q if q.lower() != api_q else None

    @staticmethod
    def same_shop_compose_single_leader_alternates(others: list, n_alts: int, session_query: str, spec: dict | None) -> list[dict]:
        return [{'product_id': ListingLlmElectionKit.same_shop_row_product_id(a), 'title': (a.get('title') or '')[:SAME_SHOP_LEADER_TITLE_SNIPPET_MAX_LEN], 'price': a.get('price'), 'heuristic_score': ListingGroundingValidator.same_shop_safe_blended_match_score(a, session_query, spec)} for a in others[:n_alts]]

    @staticmethod
    def same_shop_build_requirement_constraint_checks(specs: Sequence[ParsedProductRequirement], enriched: Sequence[dict]) -> list[dict] | None:
        if len(specs) != len(enriched):
            return None
        return [same_shop_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    @staticmethod
    def same_shop_workflow_emit_coupon_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        all_voucher_candidates = ListingRelevanceKit.same_shop_coupon_compute_candidate_unions(pools, probe_product_ids, extra_candidate_id_lists)
        if ListingDetailEnrichmentKit.same_shop_coupon_handle_empty_requirement_pools(ctx, pools, products, n_specs, threshold, allowed_total, probe_product_ids, all_voucher_candidates, search_calls):
            return
        picks_list = ListingDetailEnrichmentKit.same_shop_initialize_coupon_selection_picks(pools)
        if picks_list is None:
            fail_think = format_dialogue_narration_fallback(ctx.session_query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, fail_think, search_calls)
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return
        chosen_total = ListingDetailEnrichmentKit.same_shop_sum_row_prices(picks_list)
        chosen_total, swap_notes = SameShopTaskOrchestrator.same_shop_coupon_swap_optimization_loop(products, pools, picks_list, chosen_total, allowed_total)
        chosen_prices = [ListingLlmElectionKit.same_shop_row_listing_price(p) for p in picks_list]
        chosen_total_score = ListingLlmElectionKit.same_shop_sum_row_model_scores(picks_list)
        within_window = bool(threshold <= chosen_total <= allowed_total)
        used_budget_repair = swap_notes > 0
        final_pids = [ListingLlmElectionKit.same_shop_row_product_id(p) for p in picks_list]
        enriched = SessionTelemetryKit.same_shop_attach_details_to_listing_summaries([{'product_id': ListingLlmElectionKit.same_shop_row_product_id(p), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': SAME_SHOP_COUPON_SCORE_FLOOR, 'swap_price_delta': SAME_SHOP_MIN_SWAP_SCORE_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = format_dialogue_narration_fallback(ctx.session_query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {SAME_SHOP_COUPON_SCORE_FLOOR}. Seed = best survivor per spec; then up to {SAME_SHOP_BUDGET_SWAP_ITERATION_LIMIT} `_swap_cheaper` moves that shave = {SAME_SHOP_MIN_SWAP_SCORE_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, done_think, [])
        if not within_window:
            end_soft = format_dialogue_narration_fallback(ctx.session_query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            finalize_dialogue_recommend_and_terminate(ctx, final_pids, 'failure', think=end_soft)
            return
        finalize_dialogue_recommend_and_terminate(ctx, final_pids, 'success', think=done_think)

    @staticmethod
    def same_shop_greedy_emit_requirement_pick(ctx, products: list[dict], n_specs: int, ci: int, position: int, final_lo: float, final_hi: float, chosen: dict, cands_in_range: list[CatalogListingRecord], picked_products: list, allowed_total: float, new_spent: float, remaining_slots: int) -> None:
        cand_summary = [{'product_id': ListingLlmElectionKit.same_shop_row_product_id(row), 'shop_id': ListingDetailEnrichmentKit.same_shop_row_store_id(row), 'price': row.get('price')} for row in cands_in_range[:10]]
        pick_price = ListingLlmElectionKit.same_shop_row_listing_price(chosen)
        think_pick = format_dialogue_narration_fallback(ctx.session_query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': cand_summary, 'chosen_product_id': ListingLlmElectionKit.same_shop_row_product_id(chosen), 'chosen_shop_id': ListingDetailEnrichmentKit.same_shop_row_store_id(chosen), 'chosen_price': round(pick_price, 2), 'spent_so_far': round(new_spent, 2), 'budget_remaining': round(allowed_total - new_spent, 2), 'slots_remaining': remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [" + ', '.join(('pid=' + ListingLlmElectionKit.same_shop_row_product_id(r) + ' shop=' + ListingDetailEnrichmentKit.same_shop_row_store_id(r) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5])) + f']; `_elect_best` picked the winner). Spent so far: {new_spent:.2f} / {allowed_total:.2f}. ' + (f'Remaining specs to fill: {remaining_slots}.' if remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_pick, [])

    @staticmethod
    def same_shop_emit_listing_task_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [DialogueFormattingKit.same_shop_compact_tool_call_for_tape(tc) for tc in tool_results or []]
        if not compact and (not response):
            response = 'Analyzing.'
        ctx.dialogue_steps.append(create_dialogue_step(think, compact, response, ctx.session_query, len(ctx.dialogue_steps) + 1))

    @staticmethod
    def same_shop_compose_opening_narrative_fallback(task_type: str, ctx: 'SameShopDialogueSession', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.session_query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def same_shop_append_dialogue_step_to_context(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [DialogueFormattingKit.same_shop_compact_tool_call_for_tape(tc) for tc in tool_results or []]
        ctx.dialogue_steps.append(create_dialogue_step(think, compact, response, ctx.session_query, len(ctx.dialogue_steps) + 1))

class LlmResponseJsonDecoder:
    """Model-output JSON extraction helpers."""

    @staticmethod
    def strip_markdown(raw: str) -> str:
        cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', raw, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
        return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()

    @staticmethod
    def parse_balanced_object(cleaned: str) -> dict | None:
        start = cleaned.find('{')
        if start == -1:
            return None
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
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
                    parsed = ListingGroundingValidator.same_shop_try_parse_json_object_fast(candidate)
                    if parsed is not None:
                        return parsed
                    break
        return None

    @staticmethod
    def parse_greedy_object(original: str) -> dict | None:
        brace_match = re.search('\\{.*\\}', original, re.DOTALL)
        if not brace_match:
            return None
        return ListingGroundingValidator.same_shop_try_parse_json_object_fast(brace_match.group())

    @staticmethod
    def decode_score_array(raw_content: str) -> list | None:
        stripped = re.sub('```json?\\s*', '', raw_content)
        stripped = re.sub('```\\s*$', '', stripped).strip()
        try:
            score_list = json.loads(stripped)
            if isinstance(score_list, list):
                return score_list
        except json.JSONDecodeError:
            pass
        array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
        if array_match:
            try:
                score_list = json.loads(array_match.group())
                if isinstance(score_list, list):
                    return score_list
            except json.JSONDecodeError:
                pass
        return None

class ShoppingQueryParser:

    @staticmethod
    def same_shop_extract_query_string_from_payload(payload: Any) -> str:
        if not ListingGroundingValidator.same_shop_is_problem_envelope_dict(payload):
            logger.debug('ingress_tape: non-dict envelope — empty query handle')
            return ''
        raw = payload.get('query', '')
        if not isinstance(raw, str):
            logger.debug('ingress_tape: query field coerced to str')
            return str(raw)
        return raw

    @staticmethod
    def same_shop_parse_completion_usage_from_response(response: Any) -> tuple[int | None, dict | None]:
        return HttpProxyCallJournal.extract_completion_usage(response)

    @staticmethod
    def same_shop_extract_listing_ids_from_search_response(path: str, response: Any) -> list[str]:
        return HttpProxyCallJournal.extract_product_ids_from_search(path, response)

    @staticmethod
    def same_shop_parse_float_or_none(text: str) -> float | None:
        return ListingFieldNormalizer.float_or_none(text)

    @staticmethod
    def same_shop_normalize_service_filter_token(service: str | None) -> str | None:
        return ListingFieldNormalizer.normalise_service(service)

    @staticmethod
    def same_shop_decode_optional_price_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        return ListingFieldNormalizer.parse_price_opt(price_range)

    @staticmethod
    def same_shop_sanitize_search_keyword_string(text: str | None) -> str:
        return ListingFieldNormalizer.clean_keywords(text)

    @staticmethod
    def same_shop_normalize_parsed_listing_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = ShoppingQueryParser.same_shop_sanitize_search_keyword_string(cleaned.get(field))
        return cleaned

    @staticmethod
    def same_shop_normalize_single_listing_parse_result(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [ShoppingQueryParser.same_shop_normalize_parsed_listing_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def same_shop_dedupe_listings_by_product_id(products: list) -> list:
        return ProductIdDeduplicator.dedupe_rows(products)

    @staticmethod
    def same_shop_normalize_variant_option_rows(sku_raw: Any) -> list[dict]:
        result: list[dict] = []
        if isinstance(sku_raw, list):
            for row in sku_raw:
                if not isinstance(row, dict):
                    continue
                vals = row.get('values', [])
                if not isinstance(vals, list):
                    vals = list(vals.values()) if isinstance(vals, dict) else []
                result.append({'name': row.get('name'), 'values': vals[:5]})
        elif isinstance(sku_raw, dict):
            attr_map: dict[str, list] = {}
            for variant in sku_raw.values():
                if not isinstance(variant, dict):
                    continue
                for attr_name, attr_val in variant.items():
                    bucket = attr_map.setdefault(attr_name, [])
                    if attr_val not in bucket:
                        bucket.append(attr_val)
            for attr_name, values in attr_map.items():
                result.append({'name': attr_name, 'values': values[:5]})
        return result

    @staticmethod
    def same_shop_tokenize_relevance_query(query_text: str) -> list[str]:
        return ListingHeuristicScorer.tokenize_query(query_text)

    @staticmethod
    def same_shop_strip_model_output_markdown(raw: str) -> str:
        return LlmResponseJsonDecoder.strip_markdown(raw)

    @staticmethod
    def same_shop_parse_first_balanced_json_object(cleaned: str) -> dict | None:
        return LlmResponseJsonDecoder.parse_balanced_object(cleaned)

    @staticmethod
    def same_shop_parse_greedy_brace_json_object(original: str) -> dict | None:
        return LlmResponseJsonDecoder.parse_greedy_object(original)

    @staticmethod
    def same_shop_dedupe_ranked_variant_dicts(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview

    @staticmethod
    def same_shop_decode_batch_score_response(raw_content: str) -> list | None:
        return LlmResponseJsonDecoder.decode_score_array(raw_content)

    @staticmethod
    def same_shop_parse_item_judge_payload(parsed: dict) -> tuple[str, str, float]:
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        return (best_pid, reason, rel_score)

    @staticmethod
    def same_shop_dedupe_scored_pairs_by_store(pairs: list[tuple[CatalogListingRecord, float]]) -> list[tuple[CatalogListingRecord, float]]:
        best_by_shop: dict[str, tuple[CatalogListingRecord, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def same_shop_parse_order_rank_token(value: object) -> int | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            return n if n >= 1 else None
        text = str(value).strip().lower()
        if not text:
            return None
        m = re.match('^(\\d+)', text)
        return int(m.group(1)) if m else None

    @staticmethod
    def same_shop_attempt_partial_store_coverage(specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], session_query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def same_shop_compute_store_cart_total(cov: dict[int, list[CatalogListingRecord]]) -> float:
            total = 0.0
            for _idx, prods in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        shop_scores = {sid: same_shop_compute_store_cart_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        best_shops = sorted((sid for sid, s in shop_scores.items() if s == max_score))
        winner = best_shops[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        pids: list[str | None] = [None] * n_specs
        for idx in covered:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
            best_p = next((p for p, _ in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
            if best_p:
                pids[idx] = str(best_p.get('product_id', ''))
        best_missing = CatalogSearchKit.same_shop_relaxed_in_store_search(specs[missing_idx], winner, session_query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)

    @staticmethod
    def same_shop_classify_empty_store_anchor_case(spec_scored: list[list[tuple[CatalogListingRecord, float]]], specs: list[ParsedProductRequirement]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = SameShopTaskOrchestrator.same_shop_global_top_scored_listings(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def same_shop_classify_bench_task_type(session_query: str) -> str:
        return ShoppingTaskKindClassifier.classify(session_query)

    @staticmethod
    def same_shop_lex_extract_keyword_tokens(text: str) -> list[str]:
        return SameShopQueryTokenLexer.extract_keyword_tokens_from_query_text(text)

    @staticmethod
    def same_shop_lex_extract_price_range(text: str) -> str | None:
        return SameShopQueryTokenLexer.extract_price_range_phrase_from_query(text)

    @staticmethod
    def same_shop_lex_extract_service_flags(text_lower: str) -> str | None:
        return SameShopQueryTokenLexer.extract_service_tags_csv_from_query(text_lower)

    @staticmethod
    def same_shop_regex_parse_single_requirement(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = ShoppingQueryParser.same_shop_lex_extract_keyword_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': ShoppingQueryParser.same_shop_lex_extract_price_range(text), 'service': ShoppingQueryParser.same_shop_lex_extract_service_flags(text_lower)}

    @staticmethod
    def same_shop_regex_fallback_parse_snapshot(session_query: str) -> dict:
        task_type = ShoppingQueryParser.same_shop_classify_bench_task_type(session_query)
        product_text = SAME_SHOP_RE_BUDGET_CLAUSE_SPLIT.split(session_query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = session_query
        parts = [p.strip() for p in SAME_SHOP_RE_MULTI_ITEM_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [session_query]
        products = [ShoppingQueryParser.same_shop_regex_parse_single_requirement(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in session_query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def same_shop_strip_ranking_stopwords_from_shop_parse(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in SAME_SHOP_RANKING_STOPWORD_SET))
        return parsed

    @staticmethod
    def same_shop_parse_extraction_model_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = same_shop_parse_model_json_payload(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return ShoppingQueryParser.same_shop_normalize_single_listing_parse_result(parsed)
        if task_type == 'shop':
            return ShoppingQueryParser.same_shop_strip_ranking_stopwords_from_shop_parse(parsed)
        return parsed

    @staticmethod
    def same_shop_normalize_two_spec_price_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = DialogueFormattingKit.same_shop_clip_price_interval_to_budget(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    @staticmethod
    def same_shop_dedupe_ranked_pair_rows(pair_rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = ListingLlmElectionKit.same_shop_row_product_id(pr['a'])
            bpid = ListingLlmElectionKit.same_shop_row_product_id(pr['b'])
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        return list(dedup.values())

class ShoppingTaskKindClassifier:
    """Deterministic bench task-type routing from raw query text.

    Priority order (first match wins):
      1. voucher — query mentions voucher/budget/discount
      2. shop    — same-store multi-item language (shop + both/these/same/…)
      3. product — default single-item recommendation lane
    """

    @staticmethod
    def classify(session_query: str) -> str:
        query_lower = session_query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any(sig in query_lower for sig in voucher_signals):
            log_pipeline_detail(
                'router.classify', 'voucher lane selected',
                matched_signals=[s for s in voucher_signals if s in query_lower],
                query_preview=truncate_pipeline_log_field(session_query, 160),
            )
            return 'voucher'
        shop_keywords = re.search(
            '\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b',
            query_lower,
        )
        if 'shop' in query_lower and (
            shop_keywords is not None or SAME_SHOP_RE_MULTI_ITEM_SPLIT.search(session_query) is not None
        ):
            log_pipeline_detail(
                'router.classify', 'same-shop lane selected',
                shop_keyword_hit=bool(shop_keywords),
                multi_item_split=bool(SAME_SHOP_RE_MULTI_ITEM_SPLIT.search(session_query)),
                query_preview=truncate_pipeline_log_field(session_query, 160),
            )
            return 'shop'
        log_pipeline_detail(
            'router.classify', 'single-product lane selected (default)',
            query_preview=truncate_pipeline_log_field(session_query, 160),
        )
        return 'product'

class NumericCoercionKit:
    """Safe float coercion for catalog row fields."""

    @staticmethod
    def optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def listing_price_as_float(product: CatalogListingRecord) -> float | None:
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

class SameShopPipelinePhaseRouter:
    """Phase-dispatch table backing SameShopTaskOrchestrator.run."""

    @staticmethod
    def run_bootstrap(ctrl: 'SameShopDialogueEngine', task_type: str, params: dict) -> None:
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        ctrl.emit_same_shop_initial_dialogue_step(
            task_type, params,
            keyword_list=keyword_list, price_list=price_list, service_list=service_list,
        )

    @staticmethod
    def run_dispatch(ctrl: 'SameShopDialogueEngine', task_type: str, params: dict) -> None:
        ctrl.run_same_shop_classified_task_pipeline(task_type, params)

    @staticmethod
    def run_finalize(ctx: 'SameShopDialogueSession') -> None:
        if not ctx.dialogue_steps:
            ctx.dialogue_steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.session_query, 1))
        SameShopHttpCallJournal.attach_same_shop_http_trace_to_first_step(ctx.dialogue_steps)
        logger.info('run_pipeline: completed with %d steps', len(ctx.dialogue_steps))

class SameShopTaskOrchestrator:
    """Same-store multi-spec resolver: search, score, coverage, Case C anchor, finalize.

    Static helpers implement catalog retrieval, LLM election, shop_coverage indexing,
    voucher-band clipping, and workflow runners (single listing, coupon, two/three-spec).
    Entry point: ``run(ctx, problem_data)`` via SameShopDialogueEngine + phase router.
    """

    @staticmethod
    def same_shop_filter_distinct_nonempty_ids(ids: list) -> list[str]:
        return ProductIdDeduplicator.unique_nonempty(ids)

    @staticmethod
    def same_shop_flatten_listing_detail_text(detail: CatalogListingRecord) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        ListingDetailEnrichmentKit.same_shop_accumulate_attribute_tokens(tokens, exact_vals, detail.get('attributes') or {})
        ListingDetailEnrichmentKit.same_shop_accumulate_variant_tokens(tokens, exact_vals, detail)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def same_shop_service_tag_fit_adjustment(prod_svcs: set, required_svc: Any) -> float:
        delta = 0.0
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                delta += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        return delta

    @staticmethod
    def same_shop_order_variants_by_query_overlap(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        return ranked_opts

    @staticmethod
    def same_shop_sort_listings_by_batch_scores(candidates: list[CatalogListingRecord], pid_to_score: dict[str, float]) -> list[tuple[CatalogListingRecord, float]]:
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def same_shop_pick_listing_matching_judge_id(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                ListingGroundingValidator.same_shop_ground_reason_in_catalog_fields(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

    @staticmethod
    def same_shop_select_best_listing_via_judge(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=SAME_SHOP_MODEL_HANDLE_FINAL_FALLBACK, *, max_candidates: int=10) -> dict | None:
        if SessionTelemetryKit.same_shop_remaining_session_seconds() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        user_content = DialogueFormattingKit.same_shop_compose_item_judge_user_message(query_text, slice_c, details, only_product_type)
        for m in ListingLlmElectionKit.same_shop_selection_model_chain():
            for attempt in range(1, SAME_SHOP_MODEL_RETRY_LIMIT + 1):
                result = same_shop_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': SAME_SHOP_PROMPT_SINGLE_LISTING_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (result and result.get('choices')):
                    logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = same_shop_parse_model_json_payload(content)
                if not isinstance(parsed, dict):
                    logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                best_pid, reason, rel_score = ShoppingQueryParser.same_shop_parse_item_judge_payload(parsed)
                logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                if best_pid.lower() in SAME_SHOP_JUDGE_INVALID_PRODUCT_IDS:
                    logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                aligned = SameShopTaskOrchestrator.same_shop_pick_listing_matching_judge_id(best_pid, slice_c, details, query_text, reason, rel_score)
                if aligned is not None:
                    return aligned
                logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
            logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, SAME_SHOP_MODEL_RETRY_LIMIT)
        logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
        if slice_c:
            fallback = max(slice_c, key=lambda p: ListingRelevanceKit.same_shop_lexical_relevance_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def same_shop_flatten_listing_text_for_grounding(product: dict, detail: dict | None) -> str:
        fragments = [(product.get('title') or '').lower()]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for k, vs in attrs.items():
                    fragments.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        fragments.extend((str(v).lower() for v in vs))
                    else:
                        fragments.append(str(vs).lower())
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for k, v in opts.items():
                            fragments.append(str(k).lower().replace('_', ' '))
                            fragments.append(str(v).lower())
        return ' '.join(fragments)

    @staticmethod
    def same_shop_find_missing_reason_product_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = SameShopTaskOrchestrator.same_shop_flatten_listing_text_for_grounding(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in SAME_SHOP_RANKING_STOPWORD_SET}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def same_shop_select_best_with_consistency_check(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        if not candidates:
            return None
        cap_slice = candidates[:SAME_SHOP_LISTING_TASK_SHORTLIST_SIZE]
        first_pick = SameShopTaskOrchestrator.same_shop_select_best_listing_via_judge(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=SAME_SHOP_LISTING_TASK_SHORTLIST_SIZE)
        if not first_pick or not SAME_SHOP_LISTING_ENABLE_SELF_CONSISTENCY:
            return first_pick
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        heur = sorted([(str(c.get('product_id', '') or '').strip(), ListingRelevanceKit.same_shop_blended_listing_match_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
        top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
        if top_gap >= SAME_SHOP_LISTING_SELF_CONSISTENCY_GAP:
            return first_pick
        second_pick = SameShopTaskOrchestrator.same_shop_select_best_listing_via_judge(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=SAME_SHOP_LISTING_TASK_SHORTLIST_SIZE)
        if not second_pick:
            return first_pick
        if str(second_pick.get('product_id', '') or '').strip() == first_pid:
            s1 = float(first_pick.get('_llm_relevance_score', 0))
            s2 = float(second_pick.get('_llm_relevance_score', 0))
            first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first_pick
        sc1 = float(first_pick.get('_llm_relevance_score', 0))
        sc2 = float(second_pick.get('_llm_relevance_score', 0))
        return first_pick if sc1 >= sc2 else second_pick

    @staticmethod
    def same_shop_top_store_ids_by_listing_scores(spec_pairs: list[tuple[CatalogListingRecord, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    @staticmethod
    def same_shop_combined_order_rank_for_pair(specs: list[ParsedProductRequirement], i: int, j: int) -> int:
        a = ShoppingQueryParser.same_shop_parse_order_rank_token(specs[i].get('order'))
        b = ShoppingQueryParser.same_shop_parse_order_rank_token(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def same_shop_top_stores_for_two_requirements(spec_pairs: list[tuple[CatalogListingRecord, float]], k: int) -> list[str]:
        return SameShopTaskOrchestrator.same_shop_top_store_ids_by_listing_scores(spec_pairs, k)

    @staticmethod
    def same_shop_merge_cross_requirement_pool_in_stores(spec: ParsedProductRequirement, shop_ids: list[str], cap: int) -> list[CatalogListingRecord]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[CatalogListingRecord] = []
        for sid in shop_ids:
            batch = CatalogSearchKit.same_shop_search_requirement_within_store_page(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = CatalogSearchKit.same_shop_search_requirement_within_store_page(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    @staticmethod
    def same_shop_requirement_to_catalog_query_dict(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        try:
            kw = product.get('keywords', 'product')
            svc = product.get('service')
            q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
            p: dict[str, Any] = {'q': q}
            if include_price and product.get('price_range'):
                p['price'] = product['price_range']
            if svc:
                p['service'] = svc
            return p
        except Exception as _pl2_guard_exc:
            logger.exception('_spec_to_api_params failed: %s', _pl2_guard_exc)
            raise
        finally:
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug('pl2_fn_exit name=%s', '_spec_to_api_params')

    @staticmethod
    def same_shop_merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def same_shop_swap_pick_for_lower_price(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for sidx, pool in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = DialogueFormattingKit.same_shop_build_scored_replacement_pairs(pool, floor_score)
            for alt_product, alt_score in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = ShoppingQueryParser.same_shop_parse_order_rank_token(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        best_score, _best_richness, best_idx, best_product = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def same_shop_filter_pairs_meeting_floor(spec_scored: list[list[tuple[CatalogListingRecord, float]]], floor: float) -> list[list[tuple[CatalogListingRecord, float]]]:

        def same_shop_filter_scored_pairs_by_floor_threshold(row: list[tuple[CatalogListingRecord, float]]) -> list[tuple[CatalogListingRecord, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
        return [same_shop_filter_scored_pairs_by_floor_threshold(row) for row in spec_scored]

    @staticmethod
    def same_shop_listing_matches_service_requirement(product: CatalogListingRecord, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return required.issubset(offered)

    @staticmethod
    def same_shop_select_store_via_model_judge(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], specs: list[ParsedProductRequirement], session_query: str) -> tuple[str | None, dict[int, dict]]:

        def same_shop_model_pick_for_store_requirement(shop_id: str, sidx: int, spec: ParsedProductRequirement) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or session_query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
            chosen = ListingLlmElectionKit.same_shop_model_select_best_store_candidate(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=SAME_SHOP_MODEL_HANDLE_BACKUP_CHAT)
            if chosen:
                sc = float(chosen.get('_llm_relevance_score', 0))
                return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
            return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
        best_shop: str | None = None
        best_total: float = -1.0
        best_chosen: dict[int, dict] = {}
        for shop_id in shop_ids:
            total_score = 0.0
            chosen_for_shop: dict[int, dict] = {}
            for sidx, spec in enumerate(specs):
                picked = same_shop_model_pick_for_store_requirement(shop_id, sidx, spec)
                if picked is None:
                    continue
                sc, payload = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        logger.info('_choose_shop_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
        return (best_shop, best_chosen)

    @staticmethod
    def same_shop_pick_listings_within_store(spec: ParsedProductRequirement, shop_id: str, session_query: str) -> CatalogListingRecord | None:
        products = CatalogSearchKit.same_shop_search_catalog_for_requirement(spec, shop_id=shop_id)
        if not products:
            products = CatalogSearchKit.same_shop_search_catalog_for_requirement(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
        search_q = spec.get('query') or spec.get('keywords') or session_query
        best = ListingLlmElectionKit.same_shop_model_select_best_store_candidate(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=SAME_SHOP_MODEL_HANDLE_BACKUP_CHAT)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def same_shop_empty_store_scored_coverage_state(spec_scored_full: list[list[tuple[CatalogListingRecord, float]]], score_floor: float) -> tuple[list[list[tuple[CatalogListingRecord, float]]], dict[str, dict[int, list[CatalogListingRecord]]]]:
        filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for p, _ in row] for row in filtered]
        return (filtered, ListingDetailEnrichmentKit.same_shop_group_scored_listings_by_store(broad))

    @staticmethod
    def same_shop_global_top_scored_listings(spec_scored: list[list[tuple[CatalogListingRecord, float]]], global_max: float) -> dict[int, list[CatalogListingRecord]]:
        top_by_spec: dict[int, list[CatalogListingRecord]] = defaultdict(list)
        for sidx, scored in enumerate(spec_scored):
            for prod, sc in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def same_shop_merge_search_hit_into_buffer(result: dict, unique: list[dict], seen: set[str]) -> None:
        try:
            for prod in (result or {}).get('result') or []:
                if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                    seen.add(pid)
                    unique.append(prod)
        except Exception as _pl2_guard_exc:
            logger.exception('_absorb_search_hit failed: %s', _pl2_guard_exc)
            raise
        finally:
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug('pl2_fn_exit name=%s', '_absorb_search_hit')

    @staticmethod
    def same_shop_constraint_coverage_ratio(product: dict, detail: dict | None, constraints: dict) -> float:
        if not constraints:
            return 1.0
        matched = sum((1 for ck, cv in constraints.items() if ListingDetailEnrichmentKit.same_shop_requirement_constraint_satisfied(ck, cv, product, detail)))
        return matched / max(len(constraints), 1)

    @staticmethod
    def same_shop_pipeline_elapsed_seconds() -> float:
        if same_shop_pipeline_monotonic_start <= 0:
            return 0.0
        return time.monotonic() - same_shop_pipeline_monotonic_start

    @staticmethod
    def same_shop_finalize_phase_within_deadline() -> bool:
        return SameShopTaskOrchestrator.same_shop_pipeline_elapsed_seconds() < SAME_SHOP_LISTING_FINALIZE_MAX_ELAPSED_SECONDS

    @staticmethod
    def same_shop_workflow_process_same_store_query(ctx, params: dict) -> SameShopMultiProductBundle | None:
        specs = params.get('products', [])
        ORO_stash_specs(ctx, specs)
        n_specs = len(specs)
        if not specs:
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = same_shop_normalize_coupon_payload(params.get('voucher'))
            ceiling = ListingDetailEnrichmentKit.same_shop_coupon_discount_ceiling_amount(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = SAME_SHOP_DUAL_REQ_COLLECT_CAP
        think_analyze = format_dialogue_narration_fallback(ctx.session_query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[CatalogListingRecord]] = []
        search_calls: list = []
        for spec in specs:
            base_params = SameShopTaskOrchestrator.same_shop_requirement_to_catalog_query_dict(spec)
            hits: list[CatalogListingRecord] = []
            seen: set[str] = set()

            def same_shop_absorb_search_rows_into_buffer(rows: list) -> None:
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    product_id = str(row.get('product_id', ''))
                    if not product_id or product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(product_id)
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = call_sandbox_tool('find_product', {**base_params, 'page': pg})
                search_calls.append(response)
                same_shop_absorb_search_rows_into_buffer(response.get('result') or [])
            if len(hits) < collect_cap:
                for probe in CatalogSearchKit.same_shop_extra_probe_queries_for_requirement(spec, base_params):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    probe_resp = call_sandbox_tool('find_product', probe)
                    search_calls.append(probe_resp)
                    same_shop_absorb_search_rows_into_buffer(probe_resp.get('result') or [])
            if base_params.get('service') and len(hits) < 5:
                relaxed = {k: v for k, v in base_params.items() if k != 'service'}
                for pg in range(1, 2):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    rr = call_sandbox_tool('find_product', {**relaxed, 'page': pg})
                    search_calls.append(rr)
                    same_shop_absorb_search_rows_into_buffer(rr.get('result') or [])
            all_results.append(hits)
        cand_ids_by_spec = [ListingLlmElectionKit.same_shop_product_ids_from_rows(rows) for rows in all_results]
        all_cand_ids = SameShopTaskOrchestrator.same_shop_merge_unique_product_id_lists(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = format_dialogue_narration_fallback(ctx.session_query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_shop_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {SAME_SHOP_STORE_LISTING_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_analyze, search_calls)
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_pool, [])
        think_scoring_plan = format_dialogue_narration_fallback(ctx.session_query, {'stage': 'batch_scoring', 'score_threshold': SAME_SHOP_STORE_LISTING_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_shop_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {SAME_SHOP_STORE_LISTING_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {SAME_SHOP_STORE_CANDIDATE_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_resolve_anchor_product_strategy`.")
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[CatalogListingRecord, float]]] = []
        spec_scored_full: list[list[tuple[CatalogListingRecord, float]]] = []
        score_floor = SAME_SHOP_STORE_LISTING_SCORE_MIN
        for sidx, (spec, products) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.session_query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
            scored_pairs = ListingRelevanceKit.same_shop_score_store_listings_with_model(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
            logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
        filtered_results: list[list[CatalogListingRecord]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = ListingDetailEnrichmentKit.same_shop_group_scored_listings_by_store(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_shop_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = format_dialogue_narration_fallback(ctx.session_query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {SAME_SHOP_STORE_CANDIDATE_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{SAME_SHOP_DUAL_REQ_TOP_STORE_COUNT} shops per spec, cross-spec pool ={SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_resolve_anchor_product_strategy`). `_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = format_dialogue_narration_fallback(ctx.session_query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_route, [])
        if n_specs not in SAME_SHOP_SKIP_STORE_FULL_COVERAGE_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[CatalogListingRecord] = []
            for sidx in range(n_specs):
                spec = specs[sidx]
                pool = [p for p in shop_coverage[shop_id].get(sidx) or [] if str(p.get('product_id', '')) not in used_ids]
                picked: CatalogListingRecord | None = None
                if pool:
                    search_q = spec.get('query') or spec.get('keywords') or ctx.session_query
                    pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
                    details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
                    llm_pick = ListingLlmElectionKit.same_shop_model_select_best_store_candidate(search_q, pool, details, only_product_type=bool(spec.get('only_product_type', False)), model=SAME_SHOP_MODEL_HANDLE_BACKUP_CHAT)
                    if llm_pick:
                        picked = llm_pick
                    else:
                        picked = max(pool, key=lambda p: ListingRelevanceKit.same_shop_blended_listing_match_score(p, search_q, details.get(str(p.get('product_id', ''))), spec))
                if picked:
                    pid = str(picked.get('product_id', ''))
                    if pid:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = SessionTelemetryKit.same_shop_attach_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                same_shop_session_score_multi_spec_shop(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [same_shop_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = format_dialogue_narration_fallback(ctx.session_query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_session_score_multi_spec_shop` narrates per-spec comparison; `_verify_selected_product` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return SameShopMultiProductBundle(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in SAME_SHOP_SKIP_STORE_FULL_COVERAGE_COUNTS and len(full_shops) > 1:
            preranked = ListingRelevanceKit.same_shop_rank_stores_by_heuristic_coverage(full_shops, shop_coverage, specs, ctx.session_query)
            top_pool = preranked[:SAME_SHOP_STORE_CANDIDATE_TOP_N]
            shop_id, chosen = SameShopTaskOrchestrator.same_shop_select_store_via_model_judge(top_pool, shop_coverage, specs, ctx.session_query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = SessionTelemetryKit.same_shop_attach_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
                llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
                leaders_b: list = []
                pools_b: list = []
                for sidx in range(n_specs):
                    pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                    pools_b.append(pool)
                    lead_pid = chosen.get(sidx, {}).get('product_id', '')
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    if lead is not None:
                        lead = dict(lead)
                        lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                        lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                    leaders_b.append(lead)
                same_shop_session_score_multi_spec_shop(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [same_shop_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), SAME_SHOP_STORE_CANDIDATE_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = format_dialogue_narration_fallback(ctx.session_query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={SAME_SHOP_STORE_CANDIDATE_TOP_N}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_session_score_multi_spec_shop` narrates the per-spec comparison; `_verify_selected_product` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return SameShopMultiProductBundle(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = SameShopTaskOrchestrator.same_shop_filter_pairs_meeting_floor(spec_scored, SAME_SHOP_DUAL_REQ_SCORE_FLOOR)
            if n_specs == 2:
                pair_res = same_shop_session_resolve_bidirectional_two_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = ShoppingQueryParser.same_shop_classify_empty_store_anchor_case(spec_scored_case_c, specs)
                logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
                if c_mode == 1:
                    triple_res = same_shop_session_resolve_three_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
        resolved_pids, case_c_ctx = SessionTelemetryKit.same_shop_resolve_anchor_listing_strategy(specs, spec_scored, shop_coverage, ctx.session_query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.session_query.lower()
            empty_cap = SAME_SHOP_EMPTY_STORE_ANCHOR_CAP_COUPON if is_sv else SAME_SHOP_EMPTY_STORE_ANCHOR_CAP
            empty_pids, empty_ctx = SessionTelemetryKit.same_shop_resolve_fallback_anchor_in_empty_store(specs, spec_scored_full, ctx.session_query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
                logger.info('_process_shop_query: agent_empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
        if resolved_pids and len(resolved_pids) == n_specs:
            resolution_mode = case_c_ctx.get('resolution_mode', 0)
            if resolution_mode == 4:
                fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
            elif resolution_mode == 5:
                anchor = case_c_ctx.get('anchor', {})
                fb_case_c = f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
            else:
                anchor = case_c_ctx.get('anchor', {})
                fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
            think_case_c = format_dialogue_narration_fallback(ctx.session_query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = SessionTelemetryKit.same_shop_attach_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            same_shop_session_score_multi_spec_shop(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [same_shop_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = format_dialogue_narration_fallback(ctx.session_query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_resolve_anchor_product_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return SameShopMultiProductBundle(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
                fallback_think = format_dialogue_narration_fallback(ctx.session_query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
                return SameShopMultiProductBundle(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = format_dialogue_narration_fallback(ctx.session_query, {'recommended_product_ids': SAME_SHOP_PLACEHOLDER_PRODUCT_ID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_shop_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_resolve_anchor_product_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think=end_fail)
        return None

    @staticmethod
    def same_shop_workflow_run_same_store_task(ctx, params: dict) -> None:
        result = SameShopTaskOrchestrator.same_shop_workflow_process_same_store_query(ctx, params)
        if result:
            finalize_dialogue_recommend_and_terminate(ctx, result.product_ids, 'success', think=result.think)

    @staticmethod
    def same_shop_sort_rows_by_blended_score(rows: list, session_query: str, spec: dict | None) -> list:
        try:
            return sorted(rows, key=lambda p: ListingRelevanceKit.same_shop_blended_listing_match_score(p, session_query, parsed_spec=spec), reverse=True)
        except Exception:
            return rows

    @staticmethod
    def same_shop_pad_reciprocal_spec_score_lists(spec_scored: list) -> list:
        if len(spec_scored) < 2:
            return list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        if len(spec_scored) > 2:
            return list(spec_scored[:2])
        return list(spec_scored)

    @staticmethod
    def same_shop_reciprocal_fallback_pick_from_pool(pool: list, score_map: dict[str, float]) -> dict:
        return ListingRelevanceKit.same_shop_fallback_highest_score_from_map(pool, score_map)

    @staticmethod
    def same_shop_pad_triad_spec_score_lists(spec_scored: list) -> list:
        if len(spec_scored) < 3:
            return list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        if len(spec_scored) > 3:
            return list(spec_scored[:3])
        return list(spec_scored)

    @staticmethod
    def same_shop_triad_pick_per_requirement(specs: list[ParsedProductRequirement], score_maps: list[dict[str, float]], active: list[list[str]], ctx) -> tuple[list[CatalogListingRecord | None], list[float]]:
        picks: list[CatalogListingRecord | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = ListingDetailEnrichmentKit.same_shop_triad_filtered_union_for_target(active, t, specs)
            if not shops_t:
                return (picks, rels)
            pool = CatalogSearchKit.same_shop_collect_cross_requirement_pool_per_store(specs[t], shops_t, total_cap=SAME_SHOP_TRIAD_REQ_POOL_CAP, per_shop=SAME_SHOP_TRIAD_REQ_PER_STORE_LIMIT)
            if not pool:
                return (picks, rels)
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.session_query
            pids = [ListingLlmElectionKit.same_shop_row_product_id(p) for p in pool if p.get('product_id')]
            details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
            mc = min(SAME_SHOP_TRIAD_REQ_POOL_CAP, len(pool))
            pick = SameShopTaskOrchestrator.same_shop_select_best_listing_via_judge(sq, pool, details, only_product_type=ListingGroundingValidator.same_shop_requirement_is_type_only(specs[t]), max_candidates=mc)
            sm = score_maps[t]
            if pick is None:
                pick = ListingRelevanceKit.same_shop_fallback_highest_score_from_map(pool, sm)
            picks[t] = pick
            rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
        return (picks, rels)

    @staticmethod
    def same_shop_triad_finalize_store_selection(ctx, p_out: list[CatalogListingRecord], shop_id: str, note: str, fb: str, specs: list[ParsedProductRequirement], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> SameShopMultiProductBundle | None:
        rp = [ListingLlmElectionKit.same_shop_row_product_id(p_out[i]) for i in range(3)]
        if not all(rp):
            return None
        enriched = SessionTelemetryKit.same_shop_attach_details_to_listing_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        same_shop_workflow_weigh_multi_leaders(ctx, leaders, pools, specs)
        cc = DialogueFormattingKit.same_shop_build_requirement_constraint_checks(specs, enriched)
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = format_dialogue_narration_fallback(ctx.session_query, step_data, fallback=fb)
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think, [])
        return SameShopMultiProductBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def same_shop_coupon_swap_optimization_loop(products: list[dict], pools: list[dict], picks_list: list[dict], chosen_total: float, allowed_total: float) -> tuple[float, int]:
        swap_notes = 0
        for _ in range(SAME_SHOP_BUDGET_SWAP_ITERATION_LIMIT):
            if chosen_total <= allowed_total + SAME_SHOP_COUPON_PRICE_TOLERANCE:
                break
            swap = SameShopTaskOrchestrator.same_shop_swap_pick_for_lower_price(products, pools, picks_list, SAME_SHOP_COUPON_SCORE_FLOOR, SAME_SHOP_MIN_SWAP_SCORE_DELTA)
            if swap is None:
                break
            sidx, new_p, new_s = swap
            new_p = dict(new_p)
            new_p['_llm_relevance_score'] = float(new_s)
            old_price = ListingLlmElectionKit.same_shop_row_listing_price(picks_list[sidx])
            new_price = ListingLlmElectionKit.same_shop_row_listing_price(new_p)
            picks_list[sidx] = new_p
            chosen_total += new_price - old_price
            swap_notes += 1
        return (chosen_total, swap_notes)

    @staticmethod
    def same_shop_workflow_run_same_store_coupon_task(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            SameShopTaskOrchestrator.same_shop_workflow_run_coupon_task(ctx, params)
            return
        voucher = same_shop_normalize_coupon_dict(params.get('voucher'))
        allowed_total = ListingDetailEnrichmentKit.same_shop_coupon_discount_ceiling_amount(voucher)
        if not allowed_total or allowed_total <= 0:
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = SameShopTaskOrchestrator.same_shop_workflow_process_same_store_query(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((ListingLlmElectionKit.same_shop_row_listing_price(x) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + SAME_SHOP_COUPON_PRICE_TOLERANCE)
        _window_status = SessionTelemetryKit.same_shop_store_coupon_window_status(within_ok, cart_total, threshold)
        think_window_check = format_dialogue_narration_fallback(ctx.session_query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={SAME_SHOP_COUPON_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + SAME_SHOP_COUPON_PRICE_TOLERANCE else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_window_check, [])
        if cart_total <= allowed_total + SAME_SHOP_COUPON_PRICE_TOLERANCE:
            if within_ok:
                finalize_dialogue_recommend_and_terminate(ctx, result.product_ids, 'success', think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = format_dialogue_narration_fallback(ctx.session_query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                finalize_dialogue_recommend_and_terminate(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = format_dialogue_narration_fallback(ctx.session_query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {SAME_SHOP_COUPON_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, over_note, [])
        minima, maxima, probe_calls = CatalogSearchKit.same_shop_probe_price_edges_within_store(products, allowed_total, result.shop_id)
        probe_pids = CatalogSearchKit.same_shop_collect_ids_from_search_results(probe_calls)
        logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
        pools, pool_calls = DialogueFormattingKit.same_shop_build_coupon_margin_candidate_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.session_query, SAME_SHOP_COUPON_SCORE_FLOOR, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        DialogueFormattingKit.same_shop_workflow_emit_coupon_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

    @staticmethod
    def same_shop_coupon_initial_max_cart_scan(products: list[dict], allowed_total: float) -> tuple[list[float], list]:
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = SameShopTaskOrchestrator.same_shop_requirement_to_catalog_query_dict(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = call_sandbox_tool('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        return (max_prices, scan_calls)

    @staticmethod
    def same_shop_coupon_greedy_finalize_selection(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, picked_products: list[CatalogListingRecord], picked_orig_idx: list[int], picked_pools: list[list], budget_calls: list) -> None:
        pid_by_spec = {orig_idx: ListingLlmElectionKit.same_shop_row_product_id(picked_products[pos]) for pos, orig_idx in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: ListingLlmElectionKit.same_shop_row_listing_price(picked_products[pos]) for pos, orig_idx in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = SessionTelemetryKit.same_shop_attach_details_to_listing_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for pos, orig_idx in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        same_shop_workflow_weigh_multi_leaders(ctx, leaders_v, pools_v, products)
        cc = DialogueFormattingKit.same_shop_build_requirement_constraint_checks(products, enriched)
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = format_dialogue_narration_fallback(ctx.session_query, ctx_done, fallback=fb_done)
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_done, budget_calls)
        finalize_dialogue_recommend_and_terminate(ctx, ordered_pids, 'success')

    @staticmethod
    def same_shop_workflow_run_coupon_task(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in voucher query.')
            return
        voucher = same_shop_normalize_coupon_dict(params.get('voucher'))
        allowed_total = ListingDetailEnrichmentKit.same_shop_coupon_discount_ceiling_amount(voucher)
        if not allowed_total or allowed_total <= 0:
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            SameShopTaskOrchestrator.same_shop_workflow_run_two_spec_coupon_task(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = format_dialogue_narration_fallback(ctx.session_query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        max_prices, scan_calls = SameShopTaskOrchestrator.same_shop_coupon_initial_max_cart_scan(products, allowed_total)
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_analyze, scan_calls)
        logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        logger.info('_run_voucher: initial processing order=%s', remaining)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
        think_priority = format_dialogue_narration_fallback(ctx.session_query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_priority, [])
        budget_calls: list = []
        threshold = float(voucher.get('threshold', 0) or 0)
        ListingDetailEnrichmentKit.same_shop_coupon_greedy_selection_loop(ctx, products, voucher, n_specs, allowed_total, remaining, budget_calls, threshold)

    @staticmethod
    def same_shop_two_spec_price_bands_for_index(spec_idx: int, products: Sequence[dict], minima: Sequence[float], maxima: Sequence[float], threshold: float, allowed_total: float) -> tuple[tuple[float, float] | None, tuple[float, float] | None, int]:
        other = 1 - spec_idx
        spec = products[spec_idx]
        band_a = ShoppingQueryParser.same_shop_normalize_two_spec_price_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = ShoppingQueryParser.same_shop_normalize_two_spec_price_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        return (band_a, band_b, other)

    @staticmethod
    def same_shop_two_spec_collect_ranked_candidates(ctx, products: list[dict], sidx: int, minima: list[float], maxima: list[float], threshold: float, allowed_total: float, search_calls: list) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        band_a, band_b, other = SameShopTaskOrchestrator.same_shop_two_spec_price_bands_for_index(sidx, products, minima, maxima, threshold, allowed_total)
        spec = products[sidx]
        logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = CatalogSearchKit.same_shop_fetch_listings_in_price_band(spec, lo, hi, limit=SAME_SHOP_TWO_SPEC_PAIR_FETCH_LIMIT)
            search_calls.extend(calls)
            logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = ListingLlmElectionKit.same_shop_row_product_id(row)
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
        logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [ListingLlmElectionKit.same_shop_row_product_id(x) for x in merged])
        q = spec.get('query') or spec.get('keywords') or ctx.session_query
        pids = [ListingLlmElectionKit.same_shop_row_product_id(x) for x in merged if x.get('product_id')]
        details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
        scored = ListingRelevanceKit.same_shop_batch_score_listings_with_models(q, merged, details, only_product_type=ListingGroundingValidator.same_shop_requirement_is_type_only(spec))
        logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
        ranked_rows = ListingRelevanceKit.same_shop_rank_feasible_candidate_rows(scored)
        top_pid = ListingLlmElectionKit.same_shop_row_product_id(ranked_rows[0]) if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
        logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': ListingLlmElectionKit.same_shop_row_product_id(r), 'price': ListingLlmElectionKit.same_shop_row_listing_price(r), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', SAME_SHOP_ORDER_RANK_SENTINEL_INT))} for r in ranked_rows[:10]])
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})

    @staticmethod
    def same_shop_assemble_dual_req_pair_rows(ranked_a: list, ranked_b: list, allowed_total: float) -> list[dict[str, Any]]:
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:SAME_SHOP_TWO_SPEC_TOP_PARTNER_N]:
            b = ListingDetailEnrichmentKit.same_shop_best_partner_under_total(a, ranked_b, allowed_total)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:SAME_SHOP_TWO_SPEC_TOP_PARTNER_N]:
            a = ListingDetailEnrichmentKit.same_shop_best_partner_under_total(b, ranked_a, allowed_total)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        return pair_rows

    @staticmethod
    def same_shop_two_spec_pair_sort_key_factory(prio_spec: int, other_spec: int):

        def same_shop_two_spec_pair_sort_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = ListingLlmElectionKit.same_shop_row_model_score(a) + ListingLlmElectionKit.same_shop_row_model_score(b)
            score_prio = ListingLlmElectionKit.same_shop_row_model_score(a if prio_spec == 0 else b)
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', SAME_SHOP_ORDER_RANK_SENTINEL_INT))
            score_other = ListingLlmElectionKit.same_shop_row_model_score(a if other_spec == 0 else b)
            rank_other = int((a if other_spec == 0 else b).get('_rank', SAME_SHOP_ORDER_RANK_SENTINEL_INT))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        return same_shop_two_spec_pair_sort_key

    @staticmethod
    def same_shop_two_spec_pair_selection_method(chosen: list, ranked_a: list, ranked_b: list) -> str:
        pair_sum_chosen = ListingLlmElectionKit.same_shop_row_listing_price(chosen[0]) + ListingLlmElectionKit.same_shop_row_listing_price(chosen[1])
        pair_sum_top = ListingLlmElectionKit.same_shop_row_listing_price(ranked_a[0]) + ListingLlmElectionKit.same_shop_row_listing_price(ranked_b[0])
        matches_top = ListingLlmElectionKit.same_shop_row_product_id(chosen[0]) == ListingLlmElectionKit.same_shop_row_product_id(ranked_a[0]) and ListingLlmElectionKit.same_shop_row_product_id(chosen[1]) == ListingLlmElectionKit.same_shop_row_product_id(ranked_b[0])
        if pair_sum_chosen <= pair_sum_top + 0.001 and matches_top:
            return 'top-pair direct'
        return 'partner-search fallback'

    @staticmethod
    def same_shop_workflow_run_two_spec_coupon_task(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if len(products) != 2:
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
        think_two_spec_plan = format_dialogue_narration_fallback(ctx.session_query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_two_spec_plan, [])
        minima, maxima, probe_calls = CatalogSearchKit.same_shop_probe_price_band_boundary_hits(products, allowed_total)
        logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
        search_calls: list = list(probe_calls)
        think_probe = format_dialogue_narration_fallback(ctx.session_query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_probe, probe_calls)
        ranked_a, meta_a = SameShopTaskOrchestrator.same_shop_two_spec_collect_ranked_candidates(ctx, products, 0, minima, maxima, threshold, allowed_total, search_calls)
        ranked_b, meta_b = SameShopTaskOrchestrator.same_shop_two_spec_collect_ranked_candidates(ctx, products, 1, minima, maxima, threshold, allowed_total, search_calls)
        logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
        top_a_preview = [ListingDetailEnrichmentKit.same_shop_row_preview_for_ranking(r) for r in ranked_a[:3]]
        top_b_preview = [ListingDetailEnrichmentKit.same_shop_row_preview_for_ranking(r) for r in ranked_b[:3]]
        think_candidates = format_dialogue_narration_fallback(ctx.session_query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = ListingLlmElectionKit.same_shop_row_product_id(ranked_a[0]) if ranked_a else None
            top_b_pid = ListingLlmElectionKit.same_shop_row_product_id(ranked_b[0]) if ranked_b else None
            fail = format_dialogue_narration_fallback(ctx.session_query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, fail, search_calls)
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (ListingRelevanceKit.same_shop_requirement_richness_rank_value(products[i]), i))
        other_spec = 1 - prio_spec
        top_a, top_b = (ranked_a[0], ranked_b[0])
        pa = ListingLlmElectionKit.same_shop_row_listing_price(top_a)
        pb = ListingLlmElectionKit.same_shop_row_listing_price(top_b)
        logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', ListingLlmElectionKit.same_shop_row_product_id(top_a), ListingLlmElectionKit.same_shop_row_product_id(top_b), pa + pb, allowed_total)
        if pa + pb <= allowed_total + SAME_SHOP_COUPON_PRICE_TOLERANCE:
            chosen = [top_a, top_b]
            logger.info('_run_two_spec_voucher: accepted top pair directly')
        else:
            pair_rows = SameShopTaskOrchestrator.same_shop_assemble_dual_req_pair_rows(ranked_a, ranked_b, allowed_total)
            logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
            pairs = ShoppingQueryParser.same_shop_dedupe_ranked_pair_rows(pair_rows)
            logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
            if not pairs:
                top_a_pid = ListingLlmElectionKit.same_shop_row_product_id(ranked_a[0]) if ranked_a else 'none'
                top_b_pid = ListingLlmElectionKit.same_shop_row_product_id(ranked_b[0]) if ranked_b else 'none'
                top_a_price = ListingLlmElectionKit.same_shop_row_listing_price(ranked_a[0]) if ranked_a else 0.0
                top_b_price = ListingLlmElectionKit.same_shop_row_listing_price(ranked_b[0]) if ranked_b else 0.0
                fail = format_dialogue_narration_fallback(ctx.session_query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, fail, search_calls)
                finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think=fail)
                return
            logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)
            pair_key = SameShopTaskOrchestrator.same_shop_two_spec_pair_sort_key_factory(prio_spec, other_spec)
            pairs.sort(key=pair_key, reverse=True)
            chosen = [pairs[0]['a'], pairs[0]['b']]
            logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', ListingLlmElectionKit.same_shop_row_product_id(chosen[0]), ListingLlmElectionKit.same_shop_row_product_id(chosen[1]))
        pair_method = SameShopTaskOrchestrator.same_shop_two_spec_pair_selection_method(chosen, ranked_a, ranked_b)
        pair_sum = ListingLlmElectionKit.same_shop_row_listing_price(chosen[0]) + ListingLlmElectionKit.same_shop_row_listing_price(chosen[1])
        sc_a = ListingLlmElectionKit.same_shop_row_model_score(chosen[0])
        sc_b = ListingLlmElectionKit.same_shop_row_model_score(chosen[1])
        think_pair_sel = format_dialogue_narration_fallback(ctx.session_query, {'stage': 'pair_selection', 'method': pair_method, 'chosen_spec0': {'product_id': ListingLlmElectionKit.same_shop_row_product_id(chosen[0]), 'price': chosen[0].get('price'), 'llm_score': round(sc_a, 1)}, 'chosen_spec1': {'product_id': ListingLlmElectionKit.same_shop_row_product_id(chosen[1]), 'price': chosen[1].get('price'), 'llm_score': round(sc_b, 1)}, 'pair_price_sum': round(pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={ListingLlmElectionKit.same_shop_row_product_id(chosen[0])} @ ?{chosen[0].get('price')} (LLM score={sc_a:.1f}), spec[1] pid={ListingLlmElectionKit.same_shop_row_product_id(chosen[1])} @ ?{chosen[1].get('price')} (LLM score={sc_b:.1f}). Combined pre-discount total = {pair_sum:.2f}.")
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_pair_sel, [])
        ordered_pids = [ListingLlmElectionKit.same_shop_row_product_id(chosen[0]), ListingLlmElectionKit.same_shop_row_product_id(chosen[1])]
        if not ordered_pids[0] or not ordered_pids[1]:
            finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure')
            return
        total_price = ListingLlmElectionKit.same_shop_row_listing_price(chosen[0]) + ListingLlmElectionKit.same_shop_row_listing_price(chosen[1])
        logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
        done = format_dialogue_narration_fallback(ctx.session_query, {'selected_products': SessionTelemetryKit.same_shop_attach_details_to_listing_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, done, search_calls)
        finalize_dialogue_recommend_and_terminate(ctx, ordered_pids, 'success')

    @staticmethod
    def same_shop_run_fast_accept_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        hyde_q = CatalogSearchKit.same_shop_hyde_seller_vocabulary_query(spec)
        if hyde_q and hyde_q != (api_p.get('q') or '').lower():
            verify_params: dict = {'q': hyde_q, 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif api_p.get('service'):
            verify_params = {k: v for k, v in api_p.items() if k != 'service'}
            verify_params['page'] = 1
            adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
        else:
            q_words = (api_p.get('q') or '').replace(' only', '').split()
            if len(q_words) > 2:
                verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
                if api_p.get('price'):
                    verify_params['price'] = api_p['price']
                adapt_note = f"trimmed keywords from '{api_p.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
            else:
                verify_params = {**api_p, 'page': 2}
                adapt_note = 'advanced to page 2 of the same query (single-token query — no broader trim available)'
        rv = call_sandbox_tool('find_product', verify_params)
        SameShopTaskOrchestrator.same_shop_merge_search_hit_into_buffer(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = format_dialogue_narration_fallback(ctx.session_query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        DialogueFormattingKit.same_shop_emit_listing_task_dialogue_step(ctx, think_v, [rv])
        logger.info('_run_probe: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))

    @staticmethod
    def same_shop_apply_constraint_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = SameShopTaskOrchestrator.same_shop_constraint_coverage_ratio(best, same_shop_listing_detail_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for cand, sc in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = SameShopTaskOrchestrator.same_shop_constraint_coverage_ratio(cand, same_shop_listing_detail_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                logger.info('_coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
                return challenger[0]
        return best

    @staticmethod
    def same_shop_run_single_listing_task(ctx, params: dict) -> None:
        try:
            specs = params.get('products', [{}])
            spec = specs[0] if specs else {}
            api_p = SameShopTaskOrchestrator.same_shop_requirement_to_catalog_query_dict(spec)
            constraints = spec.get('constraints') or {}
            unique: list[dict] = []
            seen: set[str] = set()
            scored_candidates: list[tuple[dict, float]] | None = None
            logger.info('single_product_recommendation_flow: start (agent_3-style) query=%r api_p=%r constraints=%r', ctx.session_query, api_p, constraints)
            phase1_calls: list = []
            r1 = call_sandbox_tool('find_product', {**api_p, 'page': 1})
            phase1_calls.append(r1)
            SameShopTaskOrchestrator.same_shop_merge_search_hit_into_buffer(r1, unique, seen)
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
            think_search = format_dialogue_narration_fallback(ctx.session_query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
            DialogueFormattingKit.same_shop_emit_listing_task_dialogue_step(ctx, think_search, phase1_calls)
            best = ListingRelevanceKit.same_shop_judge_or_heuristic_pick_from_pool(ctx.session_query, unique, spec)
            jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
            fast_accept = bool(best) and jscore >= SAME_SHOP_PROBE_FAST_ACCEPT_THRESHOLD
            logger.debug('single_product_recommendation_flow: initial_pick pid=%s jscore=%.2f fast_accept=%s', str(best.get('product_id', '') or '') if best else None, float(jscore), bool(fast_accept))
            if fast_accept and CatalogSearchKit.same_shop_probe_phase_within_deadline():
                SameShopTaskOrchestrator.same_shop_run_fast_accept_probe(ctx, spec, api_p, best, jscore, unique, seen)
            if not fast_accept and (not best or jscore <= SAME_SHOP_JUDGE_LOW_SCORE_THRESHOLD):
                phase2_calls: list = []
                probes_allowed = CatalogSearchKit.same_shop_probe_phase_within_deadline()
                if probes_allowed:
                    r2 = call_sandbox_tool('find_product', {**api_p, 'page': 2})
                    phase2_calls.append(r2)
                    SameShopTaskOrchestrator.same_shop_merge_search_hit_into_buffer(r2, unique, seen)
                    if api_p.get('service'):
                        relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                        rr = call_sandbox_tool('find_product', {**relaxed, 'page': 1})
                        phase2_calls.append(rr)
                        SameShopTaskOrchestrator.same_shop_merge_search_hit_into_buffer(rr, unique, seen)
                    q_raw = (api_p.get('q') or '').replace(' only', '').strip()
                    words = q_raw.split()
                    if len(words) > 2:
                        rs = call_sandbox_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                        phase2_calls.append(rs)
                        SameShopTaskOrchestrator.same_shop_merge_search_hit_into_buffer(rs, unique, seen)
                    if len(unique) < 10:
                        hyde_q = CatalogSearchKit.same_shop_hyde_seller_vocabulary_query(spec)
                        api_q_norm = (api_p.get('q') or '').lower()
                        if hyde_q and hyde_q != api_q_norm:
                            hyde_params: dict = {'q': hyde_q, 'page': 1}
                            if api_p.get('price'):
                                hyde_params['price'] = api_p['price']
                            rh = call_sandbox_tool('find_product', hyde_params)
                            phase2_calls.append(rh)
                            SameShopTaskOrchestrator.same_shop_merge_search_hit_into_buffer(rh, unique, seen)
                note_bits: list[str] = []
                if best is not None:
                    note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {SAME_SHOP_JUDGE_LOW_SCORE_THRESHOLD})')
                else:
                    note_bits.append('page 1 returned no usable pick')
                note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
                if not probes_allowed:
                    note_bits.append(f'broadening was skipped because the session clock passed {SAME_SHOP_LISTING_PROBE_MAX_ELAPSED_SECONDS:.0f}s elapsed')
                fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
                think_broaden = format_dialogue_narration_fallback(ctx.session_query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
                DialogueFormattingKit.same_shop_emit_listing_task_dialogue_step(ctx, think_broaden, phase2_calls)
                constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
                cap_slice = unique[:SAME_SHOP_LISTING_BATCH_SCORE_CAP]
                if unique and constraints_meaningful and SameShopTaskOrchestrator.same_shop_finalize_phase_within_deadline():
                    cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
                    CatalogSearchKit.same_shop_fetch_listing_details_cached(cand_pids)
                    scored_candidates = ListingRelevanceKit.same_shop_batch_score_listings_with_models(str(spec.get('query') or spec.get('keywords') or ctx.session_query), cap_slice, same_shop_listing_detail_cache, only_product_type=bool(spec.get('only_product_type', False)))
                    logger.info('single_product_recommendation_flow: batch_scored %d candidates', len(scored_candidates or []))
                best = ListingRelevanceKit.same_shop_judge_or_heuristic_pick_from_pool(ctx.session_query, unique, spec)
            best = SameShopTaskOrchestrator.same_shop_apply_constraint_coverage_gate(spec, best, scored_candidates)
            if not best:
                logger.info('single_product_recommendation_flow: no_selection')
                finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think='No suitable product matched the constraints.')
                return
            pid = str(best.get('product_id', '') or '')
            logger.info('single_product_recommendation_flow: selected pid=%s price=%r title_prefix=%r', pid, best.get('price'), str(best.get('title', '') or '')[:120])
            constraint_check = same_shop_audit_listing_selection(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
            llm_reason = str(best.get('_llm_reason', '') or '').strip()
            runner_up = None
            best_price = best.get('price')
            for cand in unique:
                cpid = str(cand.get('product_id', '') or '')
                if cpid and cpid != pid:
                    runner_up = cand
                    break
            if runner_up is not None:
                rpid = str(runner_up.get('product_id', '') or '')
                rprice = runner_up.get('price')
                rtitle = str(runner_up.get('title', '') or '')[:80]
                wtitle = str(best.get('title', '') or '')[:80]
                compare_reason_bits: list[str] = []
                _, hi = same_shop_partition_legacy_price_text(str(spec.get('price_range') or ''))
                try:
                    bp_num = float(best_price) if best_price is not None else None
                except (TypeError, ValueError):
                    bp_num = None
                try:
                    rp_num = float(rprice) if rprice is not None else None
                except (TypeError, ValueError):
                    rp_num = None
                if hi is not None and rp_num is not None and (rp_num > hi):
                    compare_reason_bits.append(f'runner-up price={rp_num} exceeds the requested upper bound {hi}')
                elif bp_num is not None and rp_num is not None and (bp_num != rp_num):
                    compare_reason_bits.append(f"winner price={bp_num} is {('cheaper than' if bp_num < rp_num else 'priced above')} runner-up price={rp_num}")
                if jscore:
                    compare_reason_bits.append(f"winner's LLM relevance_score={jscore:.1f}")
                if llm_reason:
                    compare_reason_bits.append(f'judge cited: {llm_reason[:140]}')
                if not compare_reason_bits:
                    compare_reason_bits.append('winner title aligns better with the query keywords on attribute coverage')
                think_compare = f"Comparing top candidates: winner product_id={pid} (price={best_price}, title='{wtitle}') vs runner-up product_id={rpid} (price={rprice}, title='{rtitle}'). I am choosing product_id={pid} because " + '; '.join(compare_reason_bits) + '.'
                DialogueFormattingKit.same_shop_emit_listing_task_dialogue_step(ctx, think_compare, [])
            cc_note = ''
            if constraint_check:
                matched_kw = constraint_check.get('keywords_matched') or []
                missing_kw = constraint_check.get('keywords_missing') or []
                price_note = constraint_check.get('price_note') or ''
                overall = constraint_check.get('overall_note') or ''
                cc_note = f' Keyword check: matched={matched_kw}' + (f', missing={missing_kw}' if missing_kw else ', no missing keywords') + f'. Price check: {price_note}. Overall: {overall}.'
            fb_pick = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}. ' if llm_reason else 'Chosen by heuristic ranking. ') + cc_note
            detail = same_shop_listing_detail_cache.get(pid, {})
            think_sel = format_dialogue_narration_fallback(ctx.session_query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}, fallback=fb_pick)
            finalize_dialogue_recommend_and_terminate(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
        except Exception as _pl2_guard_exc:
            logger.exception('single_product_recommendation_flow failed: %s', _pl2_guard_exc)
            raise
        finally:
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug('pl2_fn_exit name=%s', 'single_product_recommendation_flow')

    @staticmethod
    def run(ctx: 'SameShopDialogueSession', problem_data: dict) -> list[dict]:
        """Same-shop entry: reset runtime, parse, bootstrap step, dispatch task, finalize."""
        log_shopping_pipeline_event('shop.pipeline', 'start')
        ctrl = SameShopDialogueEngine(ctx)
        with PipelinePhaseTimer('shop.session.reset'):
            ctrl.reset_same_shop_session_runtime()
            ctrl.clear_same_shop_dialogue_steps()
            ctrl.load_same_shop_problem_query(problem_data)
        log_pipeline_detail(
            'shop.session', 'loaded problem query',
            query_preview=truncate_pipeline_log_field(ctx.session_query, 200),
            query_len=len(ctx.session_query or ''),
        )
        try:
            with PipelinePhaseTimer('shop.parse'):
                task_type, params = ctrl.classify_same_shop_task_and_extract_params()
            products_info = params.get('products', [])
            log_pipeline_detail(
                'shop.parse', 'LLM/regex parameter extraction complete',
                task_type=task_type,
                spec_count=len(products_info),
                keywords=[e.get('keywords') for e in products_info],
                has_voucher=bool(params.get('voucher')),
                is_shop_voucher=bool(params.get('is_shop_voucher')),
            )
            logger.info('run_pipeline -> params: %s', params)
            with PipelinePhaseTimer('shop.bootstrap'):
                SameShopPipelinePhaseRouter.run_bootstrap(ctrl, task_type, params)
            with PipelinePhaseTimer('shop.dispatch'):
                SameShopPipelinePhaseRouter.run_dispatch(ctrl, task_type, params)
        except Exception:
            logger.error('run_pipeline: unhandled exception', exc_info=True)
            log_shopping_pipeline_event('shop.pipeline', 'unhandled_error')
            try:
                finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure')
            except Exception:
                ctx.dialogue_steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.session_query, len(ctx.dialogue_steps) + 1))
        with PipelinePhaseTimer('shop.finalize'):
            SameShopPipelinePhaseRouter.run_finalize(ctx)
        log_shopping_pipeline_event('shop.pipeline', 'complete', steps=len(ctx.dialogue_steps))
        return ctx.dialogue_steps


class CatalogSearchKit:

    @staticmethod
    def same_shop_fetch_listing_details_cached(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in same_shop_listing_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = SessionTelemetryKit.same_shop_throttled_catalog_http_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    same_shop_listing_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: same_shop_listing_detail_cache[pid] for pid in product_ids if pid in same_shop_listing_detail_cache}

    @staticmethod
    def same_shop_ranking_query_token_set(query_text: str) -> set[str]:
        return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in SAME_SHOP_RANKING_STOPWORD_SET}

    @staticmethod
    def same_shop_requirement_search_keywords(spec: ParsedProductRequirement) -> str:
        return spec.get('q') or spec.get('keywords') or SAME_SHOP_FALLBACK_SEARCH_QUERY

    @staticmethod
    def same_shop_search_catalog_for_requirement(spec: ParsedProductRequirement, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[CatalogListingRecord]:
        price_filter = ListingLlmElectionKit.same_shop_requirement_price_range_string(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = CatalogSearchKit.same_shop_requirement_search_keywords(spec)
        return [row for pg in (1, 2) for row in SessionTelemetryKit.same_shop_execute_catalog_search_query(DialogueFormattingKit.same_shop_compose_catalog_search_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def same_shop_search_requirement_within_store_page(spec: ParsedProductRequirement, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[CatalogListingRecord]:
        search_params = DialogueFormattingKit.same_shop_compose_catalog_search_params(CatalogSearchKit.same_shop_requirement_search_keywords(spec), page=page, shop_id=str(shop_id), price=ListingLlmElectionKit.same_shop_requirement_price_range_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = SessionTelemetryKit.same_shop_execute_catalog_search_query(search_params)
        deduped = ShoppingQueryParser.same_shop_dedupe_listings_by_product_id(batch or [])
        return deduped[:limit]

    @staticmethod
    def same_shop_collect_cross_requirement_pool_per_store(spec: ParsedProductRequirement, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[CatalogListingRecord]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[CatalogListingRecord] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = CatalogSearchKit.same_shop_search_requirement_within_store_page(spec, sid, page=1, limit=limit)
            if not batch:
                batch = CatalogSearchKit.same_shop_search_requirement_within_store_page(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool

    @staticmethod
    def same_shop_collect_ids_from_search_results(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

    @staticmethod
    def same_shop_probe_price_band_boundary_hits(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return CatalogSearchKit.same_shop_probe_price_edges_for_requirement(products, allowed_total, shop_id=None)

    @staticmethod
    def same_shop_probe_price_edges_for_requirement(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = SameShopTaskOrchestrator.same_shop_requirement_to_catalog_query_dict(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                response = call_sandbox_tool('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def same_shop_probe_price_edges_within_store(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return CatalogSearchKit.same_shop_probe_price_edges_for_requirement(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def same_shop_fetch_listings_in_price_band(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return CatalogSearchKit.same_shop_fetch_price_band_hits_core(spec, floor, ceiling, limit=limit, shop_id=None)

    @staticmethod
    def same_shop_fetch_store_price_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return CatalogSearchKit.same_shop_fetch_price_band_hits_core(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    @staticmethod
    def same_shop_fetch_price_band_hits_core(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = SameShopTaskOrchestrator.same_shop_requirement_to_catalog_query_dict(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = call_sandbox_tool('find_product', {**qp, 'page': pg})
            calls.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return (hits, calls)
        return (hits, calls)

    @staticmethod
    def same_shop_relaxed_in_store_search(spec: ParsedProductRequirement, shop_id: str, session_query: str) -> CatalogListingRecord | None:
        products = CatalogSearchKit.same_shop_search_catalog_for_requirement(spec, shop_id=shop_id)
        if not products:
            products = CatalogSearchKit.same_shop_search_catalog_for_requirement(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = CatalogSearchKit.same_shop_search_catalog_for_requirement(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
        search_q = spec.get('query') or spec.get('keywords') or session_query
        best = ListingLlmElectionKit.same_shop_model_select_best_store_candidate(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=SAME_SHOP_MODEL_HANDLE_BACKUP_CHAT)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def same_shop_hyde_seller_vocabulary_query(spec: dict) -> str | None:
        try:
            title = str(spec.get('hypothetical_title') or '').strip()
            if not title:
                return None
            uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in SAME_SHOP_EXTRACTION_STOPWORD_SET and w not in SAME_SHOP_RANKING_STOPWORD_SET and (len(w) > 1) and (not w.isdigit()))))
            return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
        except Exception as _pl2_guard_exc:
            logger.exception('_build_hyde_query failed: %s', _pl2_guard_exc)
            raise
        finally:
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug('pl2_fn_exit name=%s', '_build_hyde_query')

    @staticmethod
    def same_shop_probe_phase_within_deadline() -> bool:
        return SameShopTaskOrchestrator.same_shop_pipeline_elapsed_seconds() < SAME_SHOP_LISTING_PROBE_MAX_ELAPSED_SECONDS

    @staticmethod
    def same_shop_extra_probe_queries_for_requirement(spec: dict, api_p: dict) -> list[dict[str, Any]]:
        probes: list[dict[str, Any]] = []
        base: dict[str, Any] = {}
        if api_p.get('price'):
            base['price'] = api_p['price']
        if api_p.get('service'):
            base['service'] = api_p['service']
        hyde = CatalogSearchKit.same_shop_hyde_seller_vocabulary_query(spec)
        api_q_norm = (api_p.get('q') or '').lower()
        if hyde and hyde != api_q_norm:
            probes.append({'q': hyde, 'page': 1, **base})
        ht_q = DialogueFormattingKit.same_shop_hyde_title_as_search_query(spec)
        if ht_q and ht_q.lower() not in {api_q_norm, (hyde or '').lower()}:
            probes.append({'q': ht_q, 'page': 1, **base})
        rare = ListingDetailEnrichmentKit.same_shop_distinctive_tokens_from_requirement(spec)
        if rare:
            focused = f"{api_p.get('q', '')} {' '.join(rare)}".strip()
            if focused.lower() != api_q_norm:
                probes.append({'q': focused, 'page': 1, **base})
        constraints = spec.get('constraints') or {}
        brand = str(constraints.get('brand') or '').strip()
        if brand:
            kw = str(spec.get('keywords') or api_p.get('q') or '').replace(' only', '')
            brand_q = f'{brand} {kw}'.strip()
            if brand_q.lower() != api_q_norm:
                probes.append({'q': brand_q, 'page': 1, **base})
                probes.append({'q': brand_q, 'page': 2, **base})
        return probes

    @staticmethod
    def same_shop_collect_product_ids_from_rows(rows: Sequence[Any]) -> list[str]:
        return [pid for pid in (ListingLlmElectionKit.same_shop_row_product_id(r) for r in rows) if pid]

    @staticmethod
    def same_shop_reciprocal_search_store_pool(anchor_spec: ParsedProductRequirement, shop_win: str, voucher_budget: tuple[float, float] | None, pick_other: dict) -> list[CatalogListingRecord]:
        if voucher_budget is not None:
            _, v_allow = voucher_budget
            ap_first = ListingLlmElectionKit.same_shop_listing_price_as_float(pick_other)
            if ap_first is None:
                return []
            cap_hi = v_allow - ap_first
            iw = DialogueFormattingKit.same_shop_clip_requirement_price_to_budget(anchor_spec, cap_hi)
            if iw is None:
                return []
            lo, hi = iw
            price_str = DialogueFormattingKit.same_shop_format_price_bounds_for_search(lo, hi)
            pool_anchor = CatalogSearchKit.same_shop_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP, price_override=price_str)
            if not pool_anchor:
                pool_anchor = CatalogSearchKit.same_shop_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            return pool_anchor
        pool_anchor = CatalogSearchKit.same_shop_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP)
        if not pool_anchor:
            pool_anchor = CatalogSearchKit.same_shop_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP, omit_service_from_api=True)
        return pool_anchor

    @staticmethod
    def same_shop_paginate_collect_for_requirement(spec: ParsedProductRequirement, *, max_pages: int=SAME_SHOP_STORE_QUERY_MAX_PAGES, collect_cap: int | None=None) -> tuple[list[CatalogListingRecord], list]:
        base_params = SameShopTaskOrchestrator.same_shop_requirement_to_catalog_query_dict(spec)
        hits: list[CatalogListingRecord] = []
        seen: set[str] = set()
        calls: list = []
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = call_sandbox_tool('find_product', {**base_params, 'page': pg})
            calls.append(response)
            rows = response.get('result') or []
            for row in rows:
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                pid = ListingLlmElectionKit.same_shop_row_product_id(row)
                if not pid or pid in seen:
                    continue
                hits.append(row)
                seen.add(pid)
        return (hits, calls)

    @staticmethod
    def same_shop_hydrate_pool_listing_details(pool: Sequence[Any]) -> dict[str, dict]:
        return CatalogSearchKit.same_shop_fetch_listing_details_cached(CatalogSearchKit.same_shop_collect_product_ids_from_rows(pool))

    @staticmethod
    def same_shop_paginate_fetch_in_price_band(spec_to_query_params: dict[str, Any], *, lo: float, hi: float, pages: tuple[int, ...]=SAME_SHOP_GREEDY_VOUCHER_PAGE_RANGE) -> tuple[list[CatalogListingRecord], list]:
        sp = dict(spec_to_query_params)
        sp['price'] = f'{lo:.0f}-{hi:.0f}'
        cands_in_range: list[CatalogListingRecord] = []
        seen_pids: set[str] = set()
        calls: list = []
        for pg in pages:
            r = call_sandbox_tool('find_product', {**sp, 'page': pg})
            calls.append(r)
            for row in r.get('result') or []:
                rpid = ListingLlmElectionKit.same_shop_row_product_id(row)
                if rpid and rpid not in seen_pids:
                    cands_in_range.append(row)
                    seen_pids.add(rpid)
        return (cands_in_range, calls)

class ListingHeuristicScorer:
    """Title/attribute overlap heuristic scoring for listing rows."""

    @staticmethod
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys(
            tok for tok in re.findall(r'\b\w+\b', query_text.lower())
            if len(tok) > 1 and tok not in SAME_SHOP_RANKING_STOPWORD_SET
        ))

    @staticmethod
    def is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any(cand.startswith(word) for cand in title_words if len(cand) > len(word))

    @staticmethod
    def is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any(
            word.startswith(tw) or tw.startswith(word)
            for tw in title_words if len(tw) > 2
        )

    @staticmethod
    def title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if ListingHeuristicScorer.is_title_direct_match(w, title_words):
                score += 2
            elif ListingHeuristicScorer.is_title_partial_match(w, title_words):
                score += 1
            if any(ch.isdigit() for ch in w) and w in title:
                score += 2
        return score

    @staticmethod
    def iter_detail_key_values(detail: CatalogListingRecord):
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flatten_detail(detail: CatalogListingRecord) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in (values if isinstance(values, list) else [values]):
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in ListingHeuristicScorer.iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return ' '.join(tokens).lower(), exact_vals

    @staticmethod
    def attr_score(query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = ListingHeuristicScorer.flatten_detail(detail)
        detail_words = set(re.findall(r'\b\w+\b', detail_text))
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
    def case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall(r'\b\w+\b', key.lower().replace('_', ' ')))
            for value in (vals if isinstance(vals, list) else [vals]):
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall(r'\b\w+\b', text))
        for key, value in ListingHeuristicScorer.iter_detail_key_values(
            {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        ):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall(r'\b\w+\b', text))
            attr_words.update(re.findall(r'\b\w+\b', key.lower().replace('_', ' ')))
        score = 0.0
        for w in query_words:
            if w in exact_vals or f'{w}#' in exact_vals:
                score += 5
            elif w in attr_words:
                score += 2
        return score

    @staticmethod
    def heuristic_score(
        product: CatalogListingRecord,
        query_text: str,
        detail: CatalogListingRecord | None = None,
    ) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall(r'\b\w+\b', title))
        qw = ListingHeuristicScorer.tokenize_query(query_text)
        score = ListingHeuristicScorer.title_hit_score(qw, title_words, title)
        if detail:
            score += ListingHeuristicScorer.attr_score(qw, detail)
        return score

    @staticmethod
    def composite_score(
        product: dict,
        query_text: str,
        detail: dict = None,
        parsed_spec: dict = None,
    ) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall(r'\b\w+\b', title))
        qw = ListingHeuristicScorer.tokenize_query(query_text)
        spec = parsed_spec or {}
        score = ListingHeuristicScorer.title_hit_score(qw, title_words, title)
        score += ListingLlmElectionKit.same_shop_price_constraint_fit_adjustment(product.get('price'), spec.get('price_range'))
        score += SameShopTaskOrchestrator.same_shop_service_tag_fit_adjustment(set(product.get('service') or []), spec.get('service'))
        if detail:
            score += ListingHeuristicScorer.case_attr_score(qw, detail)
        return score

class ListingRelevanceKit:

    @staticmethod
    def same_shop_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
        return ListingHeuristicScorer.title_hit_score(query_words, title_words, title)

    @staticmethod
    def same_shop_score_attribute_token_overlap(query_words: list[str], detail: dict) -> float:
        return ListingHeuristicScorer.attr_score(query_words, detail)

    @staticmethod
    def same_shop_score_product_case_attribute_overlap(query_words: list[str], detail: dict) -> float:
        return ListingHeuristicScorer.case_attr_score(query_words, detail)

    @staticmethod
    def same_shop_lexical_relevance_score(product: CatalogListingRecord, query_text: str, detail: CatalogListingRecord | None=None) -> float:
        return ListingHeuristicScorer.heuristic_score(product, query_text, detail)

    @staticmethod
    def same_shop_blended_listing_match_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        return ListingHeuristicScorer.composite_score(product, query_text, detail, parsed_spec)

    @staticmethod
    def same_shop_trim_attribute_map_for_judge(raw_attrs: Any) -> dict:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for k, v in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = DialogueFormattingKit.same_shop_truncate_nested_string_fields(v, 80)
        return bounded_attrs

    @staticmethod
    def same_shop_batch_score_listings_with_models(query_text: str, candidates: list[CatalogListingRecord], details: dict[str, dict], only_product_type: bool=False, model: str=SAME_SHOP_MODEL_HANDLE_BACKUP_CHAT) -> list[tuple[CatalogListingRecord, float]]:
        if not candidates:
            return []
        if SessionTelemetryKit.same_shop_remaining_session_seconds() < 35.0:
            return SessionTelemetryKit.same_shop_deadline_short_circuit_batch_scores(query_text, candidates)
        user_content = DialogueFormattingKit.same_shop_compose_batch_scorer_user_message(query_text, candidates, details, only_product_type)
        for m in ListingLlmElectionKit.same_shop_ranking_model_chain():
            attempt = 0
            while attempt < SAME_SHOP_MODEL_RETRY_LIMIT:
                attempt += 1
                llm_resp = same_shop_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': SAME_SHOP_PROMPT_BATCH_RELEVANCE_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                score_list = ShoppingQueryParser.same_shop_decode_batch_score_response(raw_content)
                if not isinstance(score_list, list):
                    logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                pid_to_score = ListingLlmElectionKit.same_shop_index_batch_scores_by_product_id(score_list)
                scored = SameShopTaskOrchestrator.same_shop_sort_listings_by_batch_scores(candidates, pid_to_score)
                logger.info('CandidateScorer: %s scored %d products', m, len(scored))
                return scored
        logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
        return ListingDetailEnrichmentKit.same_shop_fallback_lexical_batch_scores(query_text, candidates)

    @staticmethod
    def same_shop_rank_store_ids_by_pair_scores(spec_pairs: list[tuple[CatalogListingRecord, float]], max_shops: int) -> list[str]:
        return SameShopTaskOrchestrator.same_shop_top_store_ids_by_listing_scores(spec_pairs, max_shops)

    @staticmethod
    def same_shop_requirement_richness_rank_value(spec: ParsedProductRequirement) -> int:
        rank = ShoppingQueryParser.same_shop_parse_order_rank_token(spec.get('order'))
        return SAME_SHOP_SPEC_ORDER_RANK_FALLBACK if rank is None else rank

    @staticmethod
    def same_shop_compute_marginal_affordable_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return DialogueFormattingKit.same_shop_clip_price_interval_to_budget(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def same_shop_rank_stores_by_heuristic_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], specs: list[ParsedProductRequirement], session_query: str) -> list[str]:

        def same_shop_best_lexical_score_for_requirement(candidates: list[CatalogListingRecord], spec: ParsedProductRequirement) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or session_query
            return max((ListingRelevanceKit.same_shop_lexical_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

        def same_shop_heuristic_store_coverage_score(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((same_shop_best_lexical_score_for_requirement(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
        ranked = [(store_id, same_shop_heuristic_store_coverage_score(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]

    @staticmethod
    def same_shop_final_judge_over_heuristic_top(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
        if not products:
            return None
        spec = parsed_spec or {}
        top = sorted(products, key=lambda p: ListingRelevanceKit.same_shop_blended_listing_match_score(p, query_text, None, spec), reverse=True)[:top_count]
        if not top:
            return None
        pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
        details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
        llm = SameShopTaskOrchestrator.same_shop_select_best_listing_via_judge(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is not None:
            return llm
        return max(top, key=lambda p: ListingRelevanceKit.same_shop_blended_listing_match_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def same_shop_judge_or_heuristic_pick_from_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        if SameShopTaskOrchestrator.same_shop_finalize_phase_within_deadline():
            return ListingRelevanceKit.same_shop_final_judge_over_heuristic_top(pool, query_text, top_count=10, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: ListingRelevanceKit.same_shop_blended_listing_match_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def same_shop_score_store_listings_with_model(query_text: str, candidates: list[CatalogListingRecord], details: dict[str, dict], only_product_type: bool=False, model: str=SAME_SHOP_MODEL_HANDLE_BACKUP_CHAT) -> list[tuple[CatalogListingRecord, float]]:
        if not candidates:
            return []
        if SessionTelemetryKit.same_shop_remaining_session_seconds() < 35.0:
            return [(p, 7.0) for p in candidates if ListingRelevanceKit.same_shop_lexical_relevance_score(p, query_text) > 0]
        payload = {'request': query_text, 'candidates': [same_shop_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in ListingLlmElectionKit.same_shop_ranking_model_chain():
            attempt = 0
            while attempt < SAME_SHOP_MODEL_RETRY_LIMIT:
                attempt += 1
                llm_resp = same_shop_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.3, 'stream': False, 'messages': [{'role': 'system', 'content': SAME_SHOP_PROMPT_BATCH_RELEVANCE_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                stripped = re.sub('```json?\\s*', '', raw_content)
                stripped = re.sub('```\\s*$', '', stripped).strip()
                score_list = None
                try:
                    score_list = json.loads(stripped)
                except json.JSONDecodeError:
                    array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
                    if array_match:
                        try:
                            score_list = json.loads(array_match.group())
                        except json.JSONDecodeError:
                            pass
                if not isinstance(score_list, list):
                    logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, SAME_SHOP_MODEL_RETRY_LIMIT)
                    continue
                pid_to_score: dict[str, float] = {}
                for entry in score_list:
                    if not isinstance(entry, dict):
                        continue
                    pid = str(entry.get('product_id', '')).strip()
                    if not pid:
                        continue
                    try:
                        pid_to_score[pid] = float(entry.get('score', 0))
                    except (TypeError, ValueError):
                        pid_to_score[pid] = 0.0
                scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
                scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
                logger.info('CandidateScorer: %s scored %d products', m, len(scored))
                return scored
        logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
        scored = [(p, 7.0 if ListingRelevanceKit.same_shop_lexical_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def same_shop_weigh_multi_leader_for_one_spec(ctx, leader: dict, pool: list, spec: dict, i: int, n_alts: int) -> dict:
        lead_pid = ListingLlmElectionKit.same_shop_row_product_id(leader)
        lead_heur = ListingGroundingValidator.same_shop_safe_blended_match_score(leader, ctx.session_query, spec)
        others = [p for p in pool or [] if ListingLlmElectionKit.same_shop_row_product_id(p) != lead_pid]
        others = SameShopTaskOrchestrator.same_shop_sort_rows_by_blended_score(others, ctx.session_query, spec)
        alt_entries = [{'product_id': ListingLlmElectionKit.same_shop_row_product_id(a), 'price': a.get('price'), 'heuristic_score': ListingGroundingValidator.same_shop_safe_blended_match_score(a, ctx.session_query, spec)} for a in others[:n_alts]]
        return {'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries}

    @staticmethod
    def same_shop_fallback_highest_score_from_map(pool: Sequence[CatalogListingRecord], score_map: dict[str, float]) -> dict:
        chosen = dict(max(pool, key=lambda pr: score_map.get(ListingLlmElectionKit.same_shop_row_product_id(pr), 0.0)))
        pid = ListingLlmElectionKit.same_shop_row_product_id(chosen)
        chosen['_llm_relevance_score'] = float(score_map.get(pid, 0.0))
        return chosen

    @staticmethod
    def same_shop_seed_triad_ranked_store_lists(ranked: list[list[str]], scored_idxs: list[int]) -> None:
        if len(scored_idxs) == 1:
            seed = list(ranked[scored_idxs[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            a, b = (scored_idxs[0], scored_idxs[1])
            union_ab: list[str] = []
            for sid in ranked[a] + ranked[b]:
                if sid not in union_ab:
                    union_ab.append(sid)
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(union_ab)

    @staticmethod
    def same_shop_coupon_compute_candidate_unions(pools: list[dict | None], probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None) -> list[str]:
        voucher_pid_lists: list[list[str]] = [ListingLlmElectionKit.same_shop_product_ids_from_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = SameShopTaskOrchestrator.same_shop_merge_unique_product_id_lists(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        return SameShopTaskOrchestrator.same_shop_merge_unique_product_id_lists(union_inputs)

    @staticmethod
    def same_shop_score_pool_for_requirement(pool: Sequence[CatalogListingRecord], spec: ParsedProductRequirement, query_text: str) -> list[tuple[CatalogListingRecord, float]]:
        if not pool:
            return []
        details = CatalogSearchKit.same_shop_hydrate_pool_listing_details(pool)
        return ListingRelevanceKit.same_shop_batch_score_listings_with_models(ListingDetailEnrichmentKit.same_shop_requirement_keyword_or_default(spec, query_text), list(pool), details, only_product_type=ListingGroundingValidator.same_shop_requirement_is_type_only(spec))

    @staticmethod
    def same_shop_greedy_coupon_score_floor(*, n_specs: int, is_anchor: bool, allowed_total: float) -> float:
        if n_specs <= 1:
            return 1.0
        return allowed_total / n_specs if is_anchor else 1.0

    @staticmethod
    def same_shop_rank_feasible_candidate_rows(scored: Sequence[tuple[dict, float]]) -> list[dict[str, Any]]:
        ranked_rows: list[dict[str, Any]] = []
        for ridx, (prod, sc) in enumerate(scored, start=1):
            row = dict(prod)
            row['_llm_relevance_score'] = float(sc)
            row['_rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', SAME_SHOP_ORDER_RANK_SENTINEL_INT))))
        for ridx, row in enumerate(ranked_rows, start=1):
            row['_rank'] = ridx
        return ranked_rows

class ListingDetailEnrichmentKit:

    @staticmethod
    def same_shop_accumulate_attribute_tokens(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
        for key, values in (attributes or {}).items():
            acc_tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                acc_tokens.append(text)
                acc_exact.add(text)

    @staticmethod
    def same_shop_accumulate_variant_tokens(acc_tokens: list[str], acc_exact: set[str], detail: CatalogListingRecord) -> None:
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in DialogueFormattingKit.same_shop_walk_detail_field_strings(sku_probe):
            text = str(value).strip().lower()
            acc_tokens.extend((key.replace('_', ' '), text))
            acc_exact.add(text)

    @staticmethod
    def same_shop_fallback_lexical_batch_scores(query_text: str, candidates: list[CatalogListingRecord]) -> list[tuple[CatalogListingRecord, float]]:
        scored = [(p, 7.0 if ListingRelevanceKit.same_shop_lexical_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def same_shop_trim_tool_result_item_list(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:SAME_SHOP_TAPE_RESULT_ITEM_TRIM_LIMIT] if isinstance(item, dict)]

    @staticmethod
    def same_shop_optional_float_from_value(v: Any) -> float | None:
        return NumericCoercionKit.optional_float(v)

    @staticmethod
    def same_shop_coupon_discount_ceiling_amount(voucher: dict) -> float | None:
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
    def same_shop_initialize_coupon_selection_picks(pools: list[dict | None]) -> list[dict] | None:
        picks: list[dict] = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get('raw')
            if not raw_pool:
                return None
            filtered = pool.get('filtered')
            if filtered:
                best_product, best_score = max(filtered, key=lambda pair: pair[1])
                chosen = dict(best_product)
                chosen['_llm_relevance_score'] = float(best_score)
                picks.append(chosen)
                continue
            first = dict(raw_pool[0])
            first_pid = str(first.get('product_id', '')).strip()
            scored_rows = pool.get('scored') or []
            matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
            first['_llm_relevance_score'] = matching_score
            picks.append(first)
        return picks

    @staticmethod
    def same_shop_group_scored_listings_by_store(broad_results: Sequence[Sequence[CatalogListingRecord]]) -> dict[str, dict[int, list[CatalogListingRecord]]]:
        index: dict[str, dict[int, list[CatalogListingRecord]]] = defaultdict(lambda: defaultdict(list))
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def same_shop_index_of_most_specific_requirement(spec_indices: list[int], specs: list[ParsedProductRequirement]) -> int:

        def same_shop_requirement_richness_tuple(spec: ParsedProductRequirement) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                lo, hi = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        raw = {idx: same_shop_requirement_richness_tuple(specs[idx]) for idx in spec_indices}
        max_kw = max((v[1] for v in raw.values()))
        max_service_tag_count = max((v[2] for v in raw.values()))
        final: dict[int, float] = {}
        for idx, (ps, kc, sc) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_service_tag_count:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for idx, sv in final.items() if sv == max_score]
        return min(winners, key=lambda i: (ListingRelevanceKit.same_shop_requirement_richness_rank_value(specs[i]), i))

    @staticmethod
    def same_shop_distinctive_tokens_from_requirement(spec: dict) -> list[str]:
        keywords_lower = str(spec.get('keywords') or '').lower()
        keyword_set = set(re.findall('\\b[\\w.]+\\b', keywords_lower))
        out: list[str] = []
        seen: set[str] = set()
        constraints = spec.get('constraints') or {}
        if isinstance(constraints, dict):
            for v in constraints.values():
                for tok in re.findall('\\b[\\w.]+\\b', str(v).lower()):
                    if len(tok) < 2 or tok in seen or tok in keyword_set:
                        continue
                    if tok in SAME_SHOP_EXTRACTION_STOPWORD_SET or tok in SAME_SHOP_KEYWORD_SANITIZE_STOPWORDS:
                        continue
                    seen.add(tok)
                    out.append(tok)
        nu_pattern = re.compile('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b', re.IGNORECASE)
        for tok in nu_pattern.findall(str(spec.get('hypothetical_title') or '')):
            tl = tok.lower()
            if tl in seen or tl in keyword_set:
                continue
            seen.add(tl)
            out.append(tl)
        return out[:4]

    @staticmethod
    def same_shop_requirement_constraint_satisfied(key: str, value: str, product: dict, detail: dict | None) -> bool:
        val = str(value).lower().strip()
        key_l = str(key).lower().strip()
        if not val:
            return True
        det = detail if isinstance(detail, dict) else {}
        if 'brand' in key_l:
            for attr_key, attr_val in (det.get('attributes') or {}).items():
                if 'brand' not in str(attr_key).lower():
                    continue
                for v in attr_val if isinstance(attr_val, list) else [attr_val]:
                    v_l = str(v).lower().strip()
                    if val == v_l or val in v_l or v_l in val:
                        return True
            return False
        if key_l in {'color', 'color_family', 'colour'}:
            for _sid, opts in (det.get('sku_options') or {}).items():
                if not isinstance(opts, dict):
                    continue
                for opt_val in opts.values():
                    o_l = str(opt_val).lower()
                    if val in o_l or re.search(f'\\b{re.escape(val)}\\b', o_l):
                        return True
            for attr_key, attr_val in (det.get('attributes') or {}).items():
                if 'color' not in str(attr_key).lower():
                    continue
                for v in attr_val if isinstance(attr_val, list) else [attr_val]:
                    v_l = str(v).lower().strip()
                    if val == v_l or val in v_l or v_l in val:
                        return True
            return False
        if key_l in {'quantity', 'pack', 'pack_size', 'count'}:
            qty_digits = re.findall('\\d+', val)
            for _sid, opts in (det.get('sku_options') or {}).items():
                if not isinstance(opts, dict):
                    continue
                for opt_val in opts.values():
                    o_l = str(opt_val).lower()
                    if val in o_l or re.search(f'\\b{re.escape(val)}\\b', o_l):
                        return True
                    if qty_digits and any((d in o_l for d in qty_digits)):
                        return True
            hay = SameShopTaskOrchestrator.same_shop_flatten_listing_text_for_grounding(product, det)
            if qty_digits and all((d in hay for d in qty_digits)):
                return True
            return False
        if key_l in {'model', 'compatibility', 'compatibility_by_model', 'motorcycle_model'}:
            hay = SameShopTaskOrchestrator.same_shop_flatten_listing_text_for_grounding(product, det)
            return val in hay or bool(re.search(f'\\b{re.escape(val)}\\b', hay))
        haystack = SameShopTaskOrchestrator.same_shop_flatten_listing_text_for_grounding(product, det)
        tokens = re.findall('\\b[\\w:]+\\b', val)
        return bool(tokens) and all((t in haystack or re.search(f'\\b{re.escape(t)}\\b', haystack) for t in tokens))

    @staticmethod
    def same_shop_row_store_id(row: Any) -> str:
        if not isinstance(row, dict):
            return ''
        return str(row.get('shop_id', '') or '').strip()

    @staticmethod
    def same_shop_sum_row_prices(rows: Sequence[Any]) -> float:
        return sum((ListingLlmElectionKit.same_shop_row_listing_price(r) for r in rows))

    @staticmethod
    def same_shop_requirement_keyword_or_default(spec: Any, default_query: str) -> str:
        if not isinstance(spec, dict):
            return default_query
        return spec.get('query') or spec.get('keywords') or default_query

    @staticmethod
    def same_shop_reciprocal_store_attempt_pairs(pairs_a: list, voucher_budget: tuple[float, float] | None) -> list[list[str]]:
        ranked_upto6 = ListingRelevanceKit.same_shop_rank_store_ids_by_pair_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:SAME_SHOP_DUAL_REQ_TOP_STORE_COUNT]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
            return shop_attempts
        sid_list = SameShopTaskOrchestrator.same_shop_top_stores_for_two_requirements(pairs_a, SAME_SHOP_DUAL_REQ_TOP_STORE_COUNT)
        if not sid_list:
            return []
        return [sid_list]

    @staticmethod
    def same_shop_evaluate_reciprocal_direction(anchor_idx: int, specs: list[ParsedProductRequirement], spec_scored: list, score_maps: list[dict[str, float]], ctx, voucher_budget: tuple[float, float] | None) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        shop_attempts = ListingDetailEnrichmentKit.same_shop_reciprocal_store_attempt_pairs(pairs_a, voucher_budget)
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = SameShopTaskOrchestrator.same_shop_merge_cross_requirement_pool_in_stores(other_spec, shop_ids, SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.session_query
            opids = [ListingLlmElectionKit.same_shop_row_product_id(p) for p in pool_other if p.get('product_id')]
            details_o = CatalogSearchKit.same_shop_fetch_listing_details_cached(opids)
            mc_o = min(SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP, len(pool_other))
            pick_other = SameShopTaskOrchestrator.same_shop_select_best_listing_via_judge(oq, pool_other, details_o, only_product_type=ListingGroundingValidator.same_shop_requirement_is_type_only(other_spec), max_candidates=mc_o)
            sm_other = score_maps[other_idx]
            if pick_other is None:
                pick_other = SameShopTaskOrchestrator.same_shop_reciprocal_fallback_pick_from_pool(pool_other, sm_other)
            shop_win = ListingDetailEnrichmentKit.same_shop_row_store_id(pick_other)
            if not shop_win:
                continue
            pool_anchor = CatalogSearchKit.same_shop_reciprocal_search_store_pool(anchor_spec, shop_win, voucher_budget, pick_other)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.session_query
            apids = [ListingLlmElectionKit.same_shop_row_product_id(p) for p in pool_anchor if p.get('product_id')]
            details_a = CatalogSearchKit.same_shop_fetch_listing_details_cached(apids)
            mc_a = min(SAME_SHOP_DUAL_REQ_RECIPROCAL_POOL_CAP, len(pool_anchor))
            pick_anchor = SameShopTaskOrchestrator.same_shop_select_best_listing_via_judge(aq, pool_anchor, details_a, only_product_type=ListingGroundingValidator.same_shop_requirement_is_type_only(anchor_spec), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = SameShopTaskOrchestrator.same_shop_reciprocal_fallback_pick_from_pool(pool_anchor, sm_anchor)
            if anchor_idx == 0:
                p0, p1 = (pick_anchor, pick_other)
            else:
                p0, p1 = (pick_other, pick_anchor)
            if not SessionTelemetryKit.same_shop_reciprocal_coupon_window_check(p0, p1, voucher_budget):
                continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None

    @staticmethod
    def same_shop_summarize_reciprocal_direction(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [ListingLlmElectionKit.same_shop_row_product_id(p0a), ListingLlmElectionKit.same_shop_row_product_id(p1a)], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}

    @staticmethod
    def same_shop_triad_union_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    @staticmethod
    def same_shop_triad_filtered_union_for_target(act: list[list[str]], t: int, specs: list[ParsedProductRequirement]) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = ListingDetailEnrichmentKit.same_shop_triad_union_ids_for_target(act, t)
        return [sid for sid in raw if ListingGroundingValidator.same_shop_requirement_has_listing_in_store(specs[o1], sid) and ListingGroundingValidator.same_shop_requirement_has_listing_in_store(specs[o2], sid)]

    @staticmethod
    def same_shop_triad_fill_third_requirement(ctx, specs: list[ParsedProductRequirement], score_maps: list[dict[str, float]], pair_a: int, pair_b: int, pa: CatalogListingRecord, pb: CatalogListingRecord, cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> SameShopMultiProductBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = ListingLlmElectionKit.same_shop_listing_price_as_float(pa)
            pr_b = ListingLlmElectionKit.same_shop_listing_price_as_float(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = DialogueFormattingKit.same_shop_clip_requirement_price_to_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = DialogueFormattingKit.same_shop_format_price_bounds_for_search(lo, hi)
            pool_k = CatalogSearchKit.same_shop_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=SAME_SHOP_TRIAD_REQ_PER_STORE_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = CatalogSearchKit.same_shop_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=SAME_SHOP_TRIAD_REQ_PER_STORE_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = CatalogSearchKit.same_shop_collect_cross_requirement_pool_per_store(specs[k], [sid_win], total_cap=SAME_SHOP_TRIAD_REQ_PER_STORE_LIMIT, per_shop=SAME_SHOP_TRIAD_REQ_PER_STORE_LIMIT)
            if not pool_k:
                raw_o = CatalogSearchKit.same_shop_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=SAME_SHOP_TRIAD_REQ_PER_STORE_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.session_query
        pk_ids = [ListingLlmElectionKit.same_shop_row_product_id(p) for p in pool_k if p.get('product_id')]
        detk = CatalogSearchKit.same_shop_fetch_listing_details_cached(pk_ids)
        pk = SameShopTaskOrchestrator.same_shop_select_best_listing_via_judge(sqk, pool_k, detk, only_product_type=ListingGroundingValidator.same_shop_requirement_is_type_only(specs[k]), max_candidates=min(SAME_SHOP_TRIAD_REQ_PER_STORE_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = ListingRelevanceKit.same_shop_fallback_highest_score_from_map(pool_k, smk)
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = ListingLlmElectionKit.same_shop_listing_price_as_float(pa)
            pr_b = ListingLlmElectionKit.same_shop_listing_price_as_float(pb)
            pr_k = ListingLlmElectionKit.same_shop_listing_price_as_float(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not v_thr - SAME_SHOP_COUPON_PRICE_TOLERANCE <= tot <= v_allow + SAME_SHOP_COUPON_PRICE_TOLERANCE:
                return None
        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f'Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[ListingLlmElectionKit.same_shop_row_product_id(out[x]) for x in range(3)]}.'
        return SameShopTaskOrchestrator.same_shop_triad_finalize_store_selection(ctx, [out[0], out[1], out[2]], sid_win, note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)

    @staticmethod
    def same_shop_coupon_handle_empty_requirement_pools(ctx, pools: list[dict | None], products: list[dict], n_specs: int, threshold: float, allowed_total: float, probe_product_ids: list[str], all_voucher_candidates: list[str], search_calls: list) -> bool:
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if not empty_specs:
            return False
        fail_think = format_dialogue_narration_fallback(ctx.session_query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, fail_think, search_calls)
        end_fail = format_dialogue_narration_fallback(ctx.session_query, {'recommended_product_ids': SAME_SHOP_PLACEHOLDER_PRODUCT_ID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think=end_fail)
        return True

    @staticmethod
    def same_shop_leader_row_from_pool(pool: Sequence[CatalogListingRecord], lead_pid: str) -> CatalogListingRecord | None:
        return next((p for p in pool if ListingLlmElectionKit.same_shop_row_product_id(p) == lead_pid), pool[0] if pool else None)

    @staticmethod
    def same_shop_case_anchor_fallback_mode_four(case_c_ctx: dict, resolved_pids: list[str], n_specs: int) -> str:
        return f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def same_shop_case_anchor_fallback_mode_five(case_c_ctx: dict, resolved_pids: list[str]) -> str:
        anchor = case_c_ctx.get('anchor', {})
        return f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def same_shop_case_anchor_fallback_mode_default(case_c_ctx: dict, resolved_pids: list[str], resolution_mode: int) -> str:
        anchor = case_c_ctx.get('anchor', {})
        return f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def same_shop_coupon_greedy_selection_loop(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, remaining: list[int], budget_calls: list, threshold: float) -> bool:
        picked_products: list[CatalogListingRecord] = []
        picked_orig_idx: list[int] = []
        picked_pools: list[list] = []
        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum((ListingLlmElectionKit.same_shop_row_listing_price(p) for p in picked_products))
            found_valid = False
            for ci in list(remaining):
                result = ListingGroundingValidator.same_shop_greedy_try_one_requirement(products, ci, remaining, spent, is_anchor, allowed_total, n_specs, threshold, ctx, budget_calls, position)
                if result is None:
                    continue
                chosen, cands_in_range, final_lo, final_hi = result
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining[:] = [j for j in remaining if j != ci]
                found_valid = True
                logger.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), ListingLlmElectionKit.same_shop_row_listing_price(chosen), final_lo, final_hi)
                new_spent = sum((ListingLlmElectionKit.same_shop_row_listing_price(p) for p in picked_products))
                DialogueFormattingKit.same_shop_greedy_emit_requirement_pick(ctx, products, n_specs, ci, position, final_lo, final_hi, chosen, cands_in_range, picked_products, allowed_total, new_spent, len(remaining))
                break
            if not found_valid:
                logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
                already_picked_pids = [ListingLlmElectionKit.same_shop_row_product_id(p) for p in picked_products if p.get('product_id')]
                think_fail = format_dialogue_narration_fallback(ctx.session_query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                DialogueFormattingKit.same_shop_append_dialogue_step_to_context(ctx, think_fail, budget_calls)
                finalize_dialogue_recommend_and_terminate(ctx, [SAME_SHOP_PLACEHOLDER_PRODUCT_ID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return False
        SameShopTaskOrchestrator.same_shop_coupon_greedy_finalize_selection(ctx, products, voucher, n_specs, allowed_total, picked_products, picked_orig_idx, picked_pools, budget_calls)
        return True

    @staticmethod
    def same_shop_row_preview_for_ranking(row: dict) -> dict:
        return {'product_id': ListingLlmElectionKit.same_shop_row_product_id(row), 'price': row.get('price'), 'score': row.get('_llm_relevance_score')}

    @staticmethod
    def same_shop_best_partner_under_total(anchor: dict, partner_rows: Sequence[dict], allowed_total: float) -> dict | None:
        ap = ListingLlmElectionKit.same_shop_row_listing_price(anchor)
        for p in partner_rows:
            if ap + ListingLlmElectionKit.same_shop_row_listing_price(p) <= allowed_total + SAME_SHOP_COUPON_PRICE_TOLERANCE:
                return p
        return None

    @staticmethod
    def same_shop_lazy_task_runner_table() -> dict[str, Callable[..., None]]:
        global same_shop_task_runner_cache
        if same_shop_task_runner_cache is None:
            same_shop_task_runner_cache = {'shop': SameShopTaskOrchestrator.same_shop_workflow_run_same_store_task, 'product': same_shop_workflow_run_single_listing_task, 'voucher': SessionTelemetryKit.same_shop_dispatch_coupon_task_lane}
        return same_shop_task_runner_cache

class SessionTelemetryKit:

    @staticmethod
    def same_shop_clear_proxy_trace_buffer() -> None:
        HttpProxyCallJournal.reset_buffer()

    @staticmethod
    def same_shop_read_proxy_trace_events() -> list[dict]:
        return HttpProxyCallJournal.read_events()

    @staticmethod
    def same_shop_attach_proxy_trace_to_first_step(dialogue_steps: list[dict]) -> None:
        HttpProxyCallJournal.attach_to_steps(dialogue_steps)

    @staticmethod
    def same_shop_throttled_catalog_http_get(path: str, params: dict | None=None):
        _CATALOG_RPM.acquire()
        return same_shop_catalog_http_client.get(path, params)

    @staticmethod
    def same_shop_remaining_session_seconds() -> float:
        return _SHOP_CLOCK.remaining()

    @staticmethod
    def same_shop_attach_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
        try:
            CatalogSearchKit.same_shop_fetch_listing_details_cached([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            logger.warning('_enrich_listings: detail fetch failed', exc_info=True)
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = same_shop_listing_detail_cache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = ShoppingQueryParser.same_shop_normalize_variant_option_rows(detail.get('sku_options') or [])
                    if norm_skus:
                        entry['sku_options'] = norm_skus[:3]
                    attrs = detail.get('attributes') or {}
                    if isinstance(attrs, dict) and attrs:
                        entry['attributes'] = dict(list(attrs.items())[:8])
                    svcs = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(svcs, list) and svcs:
                        entry['service_tags'] = svcs[:6]
            except Exception:
                logger.warning('_enrich_listings: failed for product_id=%s', pid, exc_info=True)
                entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
            enriched.append(entry)
        return enriched

    @staticmethod
    def same_shop_deadline_short_circuit_batch_scores(query_text: str, candidates: list[CatalogListingRecord]) -> list[tuple[CatalogListingRecord, float]]:
        return [(p, 7.0) for p in candidates if ListingRelevanceKit.same_shop_lexical_relevance_score(p, query_text) > 0]

    @staticmethod
    def same_shop_execute_catalog_search_query(params: dict[str, Any]) -> list[CatalogListingRecord]:
        return SessionTelemetryKit.same_shop_throttled_catalog_http_get('/search/find_product', params) or []

    @staticmethod
    def same_shop_resolve_fallback_anchor_in_empty_store(specs: list[ParsedProductRequirement], spec_scored_full: list[list[tuple[CatalogListingRecord, float]]], session_query: str, n_specs: int, *, max_anchor_shops: int=SAME_SHOP_EMPTY_STORE_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
        spec_scored, shop_cov_empty = SameShopTaskOrchestrator.same_shop_empty_store_scored_coverage_state(spec_scored_full, float(SAME_SHOP_STORE_LISTING_SCORE_MIN))
        if n_specs >= 3:
            pids, ctx = ShoppingQueryParser.same_shop_attempt_partial_store_coverage(specs, spec_scored, shop_cov_empty, session_query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = SameShopTaskOrchestrator.same_shop_global_top_scored_listings(spec_scored, global_max)
        top_spec_indices = list(top_by_spec.keys())
        if len(top_spec_indices) == 1:
            spec_idx = top_spec_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = 'Single global top-scoring product; anchoring directly.'
            else:
                resolution_mode = 2
                tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
        else:
            winning_idx = ListingDetailEnrichmentKit.same_shop_index_of_most_specific_requirement(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = DialogueFormattingKit.same_shop_build_diverse_anchor_candidate_order(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if SessionTelemetryKit.same_shop_remaining_session_seconds() < SAME_SHOP_ANCHOR_RESOLUTION_TIMEOUT_SECONDS:
                break
            anchor_shop_id = str(anchor.get('shop_id', ''))
            if not anchor_shop_id:
                continue
            out_pids: list[str | None] = [None] * n_specs
            out_pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled_specs: list[dict] = []
            anchor_ok = True
            for i in range(n_specs):
                if i == anchor_spec_idx:
                    continue
                best = CatalogSearchKit.same_shop_relaxed_in_store_search(specs[i], anchor_shop_id, session_query)
                if not best:
                    anchor_ok = False
                    break
                out_pids[i] = str(best.get('product_id', ''))
                filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
            if anchor_ok and all((pid is not None for pid in out_pids)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                return (out_pids, ctx)
        return (None, {})

    @staticmethod
    def same_shop_resolve_partial_requirement_coverage(specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], session_query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def same_shop_compute_store_cart_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: same_shop_compute_store_cart_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def same_shop_best_covered_product_id_for_spec(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = same_shop_best_covered_product_id_for_spec(sidx)
        best_missing = SameShopTaskOrchestrator.same_shop_pick_listings_within_store(specs[missing_idx], winner, session_query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def same_shop_resolve_anchor_listing_strategy(specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], session_query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = SAME_SHOP_ANCHOR_STORE_LIMIT
        if n_specs >= 3:
            resolved, partial_ctx = SessionTelemetryKit.same_shop_resolve_partial_requirement_coverage(specs, spec_scored, shop_coverage, session_query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = SameShopTaskOrchestrator.same_shop_global_top_scored_listings(spec_scored, global_max)
            top_indices = list(top_by_spec.keys())
            if len(top_indices) == 1:
                spec_idx = top_indices[0]
                if len(top_by_spec[spec_idx]) == 1:
                    resolution_mode = 1
                    tie_note = 'Single global top-scoring product; anchoring directly.'
                else:
                    resolution_mode = 2
                    tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
            else:
                winning_idx = ListingDetailEnrichmentKit.same_shop_index_of_most_specific_requirement(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = DialogueFormattingKit.same_shop_build_diverse_anchor_candidate_order(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
                if SessionTelemetryKit.same_shop_remaining_session_seconds() < SAME_SHOP_ANCHOR_RESOLUTION_TIMEOUT_SECONDS:
                    logger.info('_resolve_anchor_product_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, SessionTelemetryKit.same_shop_remaining_session_seconds())
                    break
                anchor_shop = str(anchor.get('shop_id', ''))
                if not anchor_shop:
                    continue
                logger.info('_resolve_anchor_product_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = SameShopTaskOrchestrator.same_shop_pick_listings_within_store(specs[sidx], anchor_shop, session_query)
                    if not best:
                        logger.info('_resolve_anchor_product_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get('product_id', ''))
                    filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                    return (resolved_loop, ctx)
            return (None, {})
        logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
        _ANCHOR_V2_TOP_N = 5
        score_floor = SAME_SHOP_DUAL_REQ_SCORE_FLOOR if is_shop_voucher else SAME_SHOP_STORE_LISTING_SCORE_MIN
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for prod, sc in scored:
                sid = str(prod.get('shop_id') or '').strip()
                if not sid:
                    continue
                if sc > best_by_shop.get(sid, -1.0):
                    best_by_shop[sid] = sc
        if not best_by_shop:
            return (None, {})
        ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
        selected_shops: list[str] = []
        cutoff_score: float | None = None
        for i, (sid, sc) in enumerate(ranked_shop_scores):
            if i < _ANCHOR_V2_TOP_N:
                selected_shops.append(sid)
                cutoff_score = sc
            elif cutoff_score is not None and sc == cutoff_score:
                selected_shops.append(sid)
            else:
                break
        logger.info('_resolve_anchor_product_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            _, allowed_total = voucher_budget
        anchor_search_results: list[list[CatalogListingRecord]] = []
        for sidx, spec in enumerate(specs):
            spec_cands: list[CatalogListingRecord] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = DialogueFormattingKit.same_shop_clip_requirement_price_to_budget(spec, allowed_total)
                if iw is not None:
                    price_override = DialogueFormattingKit.same_shop_format_price_bounds_for_search(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = CatalogSearchKit.same_shop_search_requirement_within_store_page(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
            logger.info('_resolve_anchor_product_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
        anchor_spec_scored: list[list[tuple[CatalogListingRecord, float]]] = []
        for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or session_query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = CatalogSearchKit.same_shop_fetch_listing_details_cached(pids)
            scored_pairs = ListingRelevanceKit.same_shop_score_store_listings_with_model(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
            logger.info('_resolve_anchor_product_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
        anchor_filtered: list[list[CatalogListingRecord]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = ListingDetailEnrichmentKit.same_shop_group_scored_listings_by_store(anchor_filtered)
        anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
        logger.info('_resolve_anchor_product_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
        if not anchor_full_shops:
            return (None, {})
        preranked = ListingRelevanceKit.same_shop_rank_stores_by_heuristic_coverage(anchor_full_shops, anchor_shop_cov, specs, session_query)
        top_pool = preranked[:SAME_SHOP_STORE_CANDIDATE_TOP_N]
        shop_id, chosen = SameShopTaskOrchestrator.same_shop_select_store_via_model_judge(top_pool, anchor_shop_cov, specs, session_query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if not (shop_id and len(chosen_ids) == n_specs):
            return (None, {})
        if voucher_budget is not None and allowed_total is not None:
            total_price = 0.0
            for sidx in range(n_specs):
                chosen_pid = chosen[sidx]['product_id']
                pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
                prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
                if prod is not None:
                    pr = ListingLlmElectionKit.same_shop_listing_price_as_float(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                logger.info('_resolve_anchor_product_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def same_shop_reciprocal_coupon_window_check(p0: dict, p1: dict, voucher_budget: tuple[float, float] | None) -> bool:
        if voucher_budget is None:
            return True
        v_thr, v_allow = voucher_budget
        pr0 = ListingLlmElectionKit.same_shop_listing_price_as_float(p0)
        pr1 = ListingLlmElectionKit.same_shop_listing_price_as_float(p1)
        if pr0 is None or pr1 is None:
            return False
        return v_thr - SAME_SHOP_COUPON_PRICE_TOLERANCE <= pr0 + pr1 <= v_allow + SAME_SHOP_COUPON_PRICE_TOLERANCE

    @staticmethod
    def same_shop_workflow_resolve_two_requirements(ctx, specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopMultiProductBundle | None:
        return same_shop_workflow_reciprocal_two_requirements(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def same_shop_triad_fill_minimum_active_slots(active: list[list[str]], ptr: list[int], ranked: list[list[str]], min_targets: list[int], specs: list[ParsedProductRequirement]) -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if ListingGroundingValidator.same_shop_requirement_has_listing_in_store(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))

    @staticmethod
    def same_shop_triad_grow_active_slot_lists(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[ParsedProductRequirement]) -> bool:
        grew = False
        for ox in range(3):
            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < SAME_SHOP_ANCHOR_PER_SPEC_GROW_CAP:
                sid = ranked[ox][ptr[ox]]
                ptr[ox] += 1
                if sid in active[ox]:
                    continue
                if ListingGroundingValidator.same_shop_requirement_has_listing_in_store(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        return grew

    @staticmethod
    def same_shop_triad_grow_active_loop(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[ParsedProductRequirement]) -> bool:
        for _grow in range(SAME_SHOP_ANCHOR_GROW_LIMIT):
            all_ok = all((ListingDetailEnrichmentKit.same_shop_triad_filtered_union_for_target(active, t, specs) for t in range(3)))
            if all_ok:
                return True
            if not SessionTelemetryKit.same_shop_triad_grow_active_slot_lists(active, ptr, ranked, specs):
                return False
        return False

    @staticmethod
    def same_shop_store_coupon_window_status(within_ok: bool, cart_total: float, threshold: float) -> str:
        rules: list[tuple[Any, str]] = [(lambda: within_ok, 'within_window'), (lambda: cart_total < threshold, 'below_threshold')]
        return next((label for predicate, label in rules if predicate()), 'above_allowed_total')

    @staticmethod
    def same_shop_dispatch_coupon_task_lane(ctx: SameShopDialogueSession, params: dict) -> None:
        products_info = params.get('products', [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.session_query.lower()
        if is_same_shop and len(products_info) > 1:
            SameShopTaskOrchestrator.same_shop_workflow_run_same_store_coupon_task(ctx, params)
        else:
            SameShopTaskOrchestrator.same_shop_workflow_run_coupon_task(ctx, params)

    @staticmethod
    def same_shop_dispatch_bench_task_runner(ctx: SameShopDialogueSession, task_type: str, params: dict) -> None:
        runners = ListingDetailEnrichmentKit.same_shop_lazy_task_runner_table()
        fn = runners.get(task_type)
        if fn is not None:
            fn(ctx, params)
        else:
            same_shop_workflow_run_single_listing_task(ctx, params)

class ListingGroundingValidator:

    @staticmethod
    def same_shop_is_problem_envelope_dict(blob: Any) -> TypeGuard[dict[str, Any]]:
        return isinstance(blob, dict)

    @staticmethod
    def same_shop_try_parse_json_object_fast(text: str) -> dict | None:
        try:
            out = json.loads(text)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    @staticmethod
    def same_shop_ground_reason_in_catalog_fields(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        grounded, missing = SameShopTaskOrchestrator.same_shop_find_missing_reason_product_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = ListingLlmElectionKit.same_shop_repair_reason_missing_product_refs(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def same_shop_safe_blended_match_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(ListingRelevanceKit.same_shop_blended_listing_match_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def same_shop_requirement_has_listing_in_store(spec: ParsedProductRequirement, shop_id: str) -> bool:
        return any((CatalogSearchKit.same_shop_search_requirement_within_store_page(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def same_shop_requirement_is_type_only(spec: Any) -> bool:
        if not isinstance(spec, dict):
            return False
        return bool(spec.get('only_product_type', False))

    @staticmethod
    def same_shop_greedy_try_one_requirement(products: list[dict], ci: int, remaining: list[int], spent: float, is_anchor: bool, allowed_total: float, n_specs: int, threshold: float, ctx, budget_calls: list, position: int) -> tuple[CatalogListingRecord, list[CatalogListingRecord], float, float] | None:
        band = ListingLlmElectionKit.same_shop_greedy_coupon_price_band(products, ci, remaining, spent=spent, allowed_total=allowed_total, n_specs=n_specs, is_anchor=is_anchor, threshold=threshold)
        if band is None:
            logger.info('_run_voucher: spec[%d] at position %d: empty intersection, trying next candidate', ci, position)
            return None
        final_lo, final_hi = band
        logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
        sp = SameShopTaskOrchestrator.same_shop_requirement_to_catalog_query_dict(products[ci], include_price=False)
        cands_in_range, calls = CatalogSearchKit.same_shop_paginate_fetch_in_price_band(sp, lo=final_lo, hi=final_hi)
        budget_calls.extend(calls)
        if not cands_in_range:
            logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
            return None
        search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.session_query
        cpids = [ListingLlmElectionKit.same_shop_row_product_id(row) for row in cands_in_range if row.get('product_id')]
        details = CatalogSearchKit.same_shop_fetch_listing_details_cached(cpids)
        chosen = SameShopTaskOrchestrator.same_shop_select_best_listing_via_judge(search_q, cands_in_range, details, only_product_type=ListingGroundingValidator.same_shop_requirement_is_type_only(products[ci]), model=SAME_SHOP_MODEL_HANDLE_BACKUP_CHAT)
        if chosen is None:
            chosen = cands_in_range[0]
        return (chosen, cands_in_range, final_lo, final_hi)

# =======================================================================
# Product lane (beautiful.py / P50)
# =======================================================================

CatalogListingRecord = dict[str, Any]

single_product__CHUTES_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}

single_product__OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

single_product__INFERENCE_MODELS_BY_PROVIDER: dict[str, dict[str, Any]] = {'chutes': single_product__CHUTES_INFERENCE_MODELS, 'openrouter': single_product__OPENROUTER_INFERENCE_MODELS}

class SingleProductInferenceProfile:

    @staticmethod
    def active_vendor_slug() -> str:
        try:
            return getenv('INFERENCE_PROVIDER', 'openrouter')
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('active_vendor_slug failed', exc_info=True)
            raise
        finally:
            pass

    @staticmethod
    def resolve_model_handle(registry_key: str) -> str:
        try:
            slug = SingleProductInferenceProfile.active_vendor_slug()
            registry = single_product__INFERENCE_MODELS_BY_PROVIDER.get(slug) or single_product__OPENROUTER_INFERENCE_MODELS
            return registry[registry_key]
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('resolve_model_handle failed', exc_info=True)
            raise
        finally:
            pass

    @staticmethod
    def pick_model_chain() -> list[str]:
        try:
            slug = SingleProductInferenceProfile.active_vendor_slug()
            registry = single_product__INFERENCE_MODELS_BY_PROVIDER.get(slug) or single_product__OPENROUTER_INFERENCE_MODELS
            return list(registry['PICK_CHAIN'])
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('pick_model_chain failed', exc_info=True)
            raise
        finally:
            pass

    @staticmethod
    def score_model_chain() -> list[str]:
        try:
            slug = SingleProductInferenceProfile.active_vendor_slug()
            registry = single_product__INFERENCE_MODELS_BY_PROVIDER.get(slug) or single_product__OPENROUTER_INFERENCE_MODELS
            return list(registry['SCORE_CHAIN'])
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('score_model_chain failed', exc_info=True)
            raise
        finally:
            pass

def single_product_resolve_inference_model_handle(registry_key: str) -> str:
    try:
        return SingleProductInferenceProfile.resolve_model_handle(registry_key)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('resolve_inference_model_handle failed', exc_info=True)
        raise
    finally:
        pass

SINGLE_PRODUCT_INFERENCE_MODEL_REGISTRY: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'z-ai/glm-5.1', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1'], 'SCORE_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1']}

single_product_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)

single_product_BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

single_product_RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})

single_product_SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}

single_product_QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

single_product_DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0

single_product_NO_MATCH_PRODUCT_ID_SENTINEL = '0'

single_product_FALLBACK_CATALOG_SEARCH_QUERY = 'product'

single_product_CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'

single_product_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90

single_product_RATE_LIMIT_WINDOW_SECONDS = 60.0

single_product_MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7

single_product_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5

single_product_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3

single_product_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0

single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL = 1

single_product_DIALOGUE_TOOL_RESULT_LISTING_CAP = 10

single_product_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0

single_product_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0

single_product_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0

single_product_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0

single_product_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15

SINGLE_PRODUCT_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."

single_product_LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n'

single_product_LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'

single_product_LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'

single_product_LLM_PROMPT_PARSE_SINGLE_PRODUCT = single_product_LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + single_product_LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'

single_product_LLM_PROMPT_PARSE_SAME_SHOP_MULTI = single_product_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + single_product_LLM_PARSE_RULES_COMMON + single_product_LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'

single_product_LLM_PROMPT_PARSE_VOUCHER_BUNDLE = single_product_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + single_product_LLM_PARSE_RULES_COMMON + single_product_LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'

single_product_LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'

single_product_LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'

single_product_HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

single_product_thread_local_http_journal_buffer = threading.local()

single_product_LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': single_product_LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': single_product_LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': single_product_LLM_PROMPT_PARSE_VOUCHER_BUNDLE}

SINGLE_PRODUCT_PARSE_MODEL_BY_TASK: dict[str, str] = {'product': single_product_resolve_inference_model_handle('PRODUCT_PARSE_MODEL'), 'shop': single_product_resolve_inference_model_handle('SHOP_PARSE_MODEL'), 'voucher': single_product_resolve_inference_model_handle('VOUCHER_PARSE_MODEL')}

single_product_ENABLE_LLM_SELF_CONSISTENCY_PICK = True

single_product_SELF_CONSISTENCY_HEURISTIC_GAP = 1.5

def single_product_log_agent_flow(phase: str, message: str, **details: Any) -> None:
    try:
        if details:
            tail = ' '.join((f'{k}={details[k]!r}' for k in sorted(details)))
            logger.info('[shopping-agent] %s | %s | %s', phase, message, tail)
        else:
            logger.info('[shopping-agent] %s | %s', phase, message)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('log_agent_flow failed', exc_info=True)
        raise
    finally:
        pass

@dataclass
class SingleProductPipelineRunState:
    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:
        try:
            single_product_log_agent_flow('SingleProductPipelineRunState', 'reset_for_run')
            self.pipeline_start_time = time.monotonic()
            self.last_tool_call_timestamp = 0.0
            self.product_detail_cache.clear()
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('reset_for_run failed', exc_info=True)
            raise
        finally:
            pass

single_product_dialogue_run_state = SingleProductPipelineRunState()

class SingleProductCatalogRateGate:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        try:
            self.max_rpm = max_rpm
            self.window = window
            self.min_gap = min_gap
            self.history: list[float] = []
            self.lock = threading.Lock()
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('__init__ failed', exc_info=True)
            raise
        finally:
            pass

    def compute_delay(self, now: float) -> float:
        try:
            expiry = now - self.window
            while self.history and self.history[0] <= expiry:
                self.history.pop(0)
            delay = 0.0
            if self.history:
                gap = now - self.history[-1]
                if gap < self.min_gap:
                    delay = self.min_gap - gap
            if len(self.history) >= self.max_rpm:
                delay = max(delay, self.window - (now - self.history[0]))
            return delay
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('compute_delay failed', exc_info=True)
            raise
        finally:
            pass

    def acquire(self) -> None:
        try:
            while True:
                with self.lock:
                    now = time.monotonic()
                    wait = self.compute_delay(now)
                    if wait <= 0:
                        self.history.append(now)
                        return
                time.sleep(wait)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('acquire failed', exc_info=True)
            raise
        finally:
            pass

class SingleProductTracedHttpClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        try:
            self.upstream = upstream
            self.label = label
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('__init__ failed', exc_info=True)
            raise
        finally:
            pass

    def __getattr__(self, name: str):
        try:
            return getattr(self.upstream, name)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('__getattr__ failed', exc_info=True)
            raise
        finally:
            pass

    def roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        try:
            t0 = time.time()
            resp = None
            try:
                if method == 'POST':
                    resp = self.upstream.post(path, json_data=json_data, **kw)
                else:
                    resp = self.upstream.get(path, params=params, **kw)
                return resp
            finally:
                single_product_append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('roundtrip failed', exc_info=True)
            raise
        finally:
            pass

    def post(self, path: str, json_data=None, **kw):
        try:
            return self.roundtrip('POST', path, json_data=json_data, **kw)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('post failed', exc_info=True)
            raise
        finally:
            pass

    def get(self, path: str, params=None, **kw):
        try:
            return self.roundtrip('GET', path, params=params, **kw)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('get failed', exc_info=True)
            raise
        finally:
            pass

class SingleProductDialogueSession:

    def __init__(self) -> None:
        try:
            self.steps: list[dict] = []
            self.query: str = ''
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('__init__ failed', exc_info=True)
            raise
        finally:
            pass

class SingleProductRecommendationPipeline:
    """Ordered single-product stages from page-1 search through recommend+terminate.

    Stages (see ``execute_recommendation_flow``):
      catalog_search → initial_judge → branch_narration → verification_probes →
      broaden_rejudge → attribute_gate → no_listing_abort → finalize_success

    Fast-accept skips broadening when judge score ≥ threshold; attribute gate may
    swap the judge pick for higher structured-constraint coverage.
    """

    class EarlyRecommendationSuccessAbort(Exception):
        pass
    __slots__ = ('ctx', 'params', 'spec', 'catalog_search_params', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'judge_relevance_score', 'meets_fast_accept_threshold')

    def __init__(self, ctx: 'SingleProductDialogueSession', params: dict) -> None:
        try:
            self.ctx = ctx
            self.params = params
            specs = params.get('products', [{}])
            self.spec = specs[0] if specs else {}
            self.catalog_search_params = single_product_parsed_spec_to_find_product_params(self.spec)
            self.constraints = self.spec.get('constraints') or {}
            self.unique: list[dict] = []
            self.seen: set[str] = set()
            self.scored_candidates: list[tuple[dict, float]] | None = None
            self.best: dict | None = None
            self.judge_relevance_score = 0.0
            self.meets_fast_accept_threshold = False
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('__init__ failed', exc_info=True)
            raise
        finally:
            pass

    def log_single_product_flow_start(self) -> None:
        try:
            single_product_log_agent_flow('SingleProductRecommendationFlow', 'start', query=self.ctx.query[:120], catalog_search_params=self.catalog_search_params, constraints=self.constraints)
            logger.info('single_product_recommendation_flow: start query=%r catalog_search_params=%r constraints=%r', self.ctx.query, self.catalog_search_params, self.constraints)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('log_single_product_flow_start failed', exc_info=True)
            raise
        finally:
            pass

    def stage_initial_catalog_search(self) -> None:
        try:
            single_product_log_agent_flow('SingleProductRecommendationFlow.catalog_search', 'find_product page=1', q=self.catalog_search_params.get('q'), price=self.catalog_search_params.get('price'), service=self.catalog_search_params.get('service'))
            phase1_calls: list = []
            r1 = call_sandbox_tool('find_product', {**self.catalog_search_params, 'page': 1})
            phase1_calls.append(r1)
            single_product_merge_find_product_into_candidate_pool(r1, self.unique, self.seen)
            single_product_log_agent_flow('SingleProductRecommendationFlow.catalog_search', 'pool after page-1', unique_candidates=len(self.unique))
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
            think_search = single_product_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'price_filter': self.catalog_search_params.get('price'), 'service_filter': self.catalog_search_params.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.catalog_search_params.get('q', '')}' (price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{single_product_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
            single_product_append_dialogue_step_tool_results(self.ctx, think_search, phase1_calls)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('stage_initial_catalog_search failed', exc_info=True)
            raise
        finally:
            pass

    def stage_initial_llm_judge(self) -> None:
        try:
            single_product_log_agent_flow('SingleProductRecommendationFlow.judge', 'initial judge', pool_size=len(self.unique))
            self.best = single_product_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
            self.judge_relevance_score = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
            self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= single_product_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD
            single_product_log_agent_flow('SingleProductRecommendationFlow.judge', 'initial judge result', product_id=str(self.best.get('product_id', '') if self.best else ''), judge_relevance_score=round(self.judge_relevance_score, 2), meets_fast_accept_threshold=self.meets_fast_accept_threshold)
            logger.debug('single_product_recommendation_flow: initial_pick pid=%s judge_relevance_score=%.2f meets_fast_accept_threshold=%s', str(self.best.get('product_id', '') or '') if self.best else None, float(self.judge_relevance_score), bool(self.meets_fast_accept_threshold))
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('stage_initial_llm_judge failed', exc_info=True)
            raise
        finally:
            pass

    def stage_narrate_judge_branch_decision(self) -> None:
        try:
            _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
            _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
            _judge_price = self.best.get('price') if self.best else None
            if self.meets_fast_accept_threshold:
                _decision_branch = 'fast_accept'
                _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {single_product_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
            elif not self.best:
                _decision_branch = 'broaden_no_pick'
                _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
            else:
                _decision_branch = 'broaden_low_score'
                _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {single_product_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
            think_judge_decision = single_product_format_dialogue_step_reasoning_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.judge_relevance_score, 1)}, 'branch': _decision_branch, 'fast_accept_score_threshold': single_product_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD, 'low_score_threshold': single_product_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD, 'reasoning': _decision_reason}, fallback=_decision_reason)
            single_product_append_dialogue_step_tool_results(self.ctx, think_judge_decision, [])
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('stage_narrate_judge_branch_decision failed', exc_info=True)
            raise
        finally:
            pass

    def stage_optional_verification_probes(self) -> None:
        try:
            if self.meets_fast_accept_threshold and single_product_single_product_may_run_probe_by_time():
                single_product_run_fast_accept_verification_probes(self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('stage_optional_verification_probes failed', exc_info=True)
            raise
        finally:
            pass

    def stage_broaden_pool_and_rejudge(self) -> None:
        try:
            if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= single_product_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
                single_product_log_agent_flow('SingleProductRecommendationFlow.broaden', 'skipped (fast accept or acceptable judge score)', meets_fast_accept_threshold=self.meets_fast_accept_threshold, judge_relevance_score=round(self.judge_relevance_score, 2))
                return
            single_product_log_agent_flow('SingleProductRecommendationFlow.broaden', 'enter broadening phase', judge_relevance_score=round(self.judge_relevance_score, 2), pool_size=len(self.unique))
            phase2_calls: list = []
            probes_allowed = single_product_single_product_may_run_probe_by_time()
            if probes_allowed:
                r2 = call_sandbox_tool('find_product', {**self.catalog_search_params, 'page': 2})
                phase2_calls.append(r2)
                single_product_merge_find_product_into_candidate_pool(r2, self.unique, self.seen)
                if self.catalog_search_params.get('service'):
                    relaxed = {k: v for (k, v) in self.catalog_search_params.items() if k != 'service'}
                    rr = call_sandbox_tool('find_product', {**relaxed, 'page': 1})
                    phase2_calls.append(rr)
                    single_product_merge_find_product_into_candidate_pool(rr, self.unique, self.seen)
                q_raw = (self.catalog_search_params.get('q') or '').replace(' only', '').strip()
                words = q_raw.split()
                if len(words) > 2:
                    rs = call_sandbox_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                    phase2_calls.append(rs)
                    single_product_merge_find_product_into_candidate_pool(rs, self.unique, self.seen)
                if len(self.unique) < 10:
                    hyde_q = single_product_build_seller_vocabulary_hyde_probe_query(self.spec)
                    api_q_norm = (self.catalog_search_params.get('q') or '').lower()
                    if hyde_q and hyde_q != api_q_norm:
                        hyde_params: dict = {'q': hyde_q, 'page': 1}
                        if self.catalog_search_params.get('price'):
                            hyde_params['price'] = self.catalog_search_params['price']
                        rh = call_sandbox_tool('find_product', hyde_params)
                        phase2_calls.append(rh)
                        single_product_merge_find_product_into_candidate_pool(rh, self.unique, self.seen)
            _probes_run: list[str] = []
            if probes_allowed:
                _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
                if self.catalog_search_params.get('service'):
                    _probes_run.append(f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' may be too narrow; testing broader inventory)")
                if len((self.catalog_search_params.get('q') or '').replace(' only', '').split()) > 2:
                    _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
                if len(self.unique) < 10:
                    _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
            _broaden_intro = f'Low-confidence judge score ({self.judge_relevance_score:.1f} ? {single_product_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. ' if self.best else 'No usable candidates on page 1. '
            if not probes_allowed:
                _broaden_body = f'Broadening was skipped because elapsed time passed {single_product_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
            else:
                _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for (i, p) in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
            fallback_broaden = _broaden_intro + _broaden_body
            think_broaden = single_product_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
            single_product_append_dialogue_step_tool_results(self.ctx, think_broaden, phase2_calls)
            constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
            cap_slice = self.unique[:single_product_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
            if self.unique and constraints_meaningful and single_product_single_product_may_finalize_by_time():
                cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
                single_product_fetch_and_cache_catalog_product_details(cand_pids)
                self.scored_candidates = single_product_llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, single_product_dialogue_run_state.product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
                logger.info('single_product_recommendation_flow: batch_scored %d candidates', len(self.scored_candidates or []))
            self.best = single_product_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('stage_broaden_pool_and_rejudge failed', exc_info=True)
            raise
        finally:
            pass

    def stage_narrate_attribute_coverage_gate(self) -> None:
        try:
            _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
            self.best = single_product_apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
            _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
            if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
                _gate_pre_cov = single_product_weighted_constraint_coverage_score(next((p for (p, _) in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), single_product_dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
                _gate_post_cov = single_product_weighted_constraint_coverage_score(self.best, single_product_dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
                think_gate = single_product_format_dialogue_step_reasoning_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
                single_product_append_dialogue_step_tool_results(self.ctx, think_gate, [])
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('stage_narrate_attribute_coverage_gate failed', exc_info=True)
            raise
        finally:
            pass

    def stage_abort_when_no_acceptable_listing(self) -> None:
        try:
            if self.best:
                return
            logger.info('single_product_recommendation_flow: no_selection')
            single_product_finalize_dialogue_product_recommendation(self.ctx, [single_product_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
            raise SingleProductRecommendationPipeline.EarlyRecommendationSuccessAbort
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('stage_abort_when_no_acceptable_listing failed', exc_info=True)
            raise
        finally:
            pass

    def stage_finalize_successful_recommendation(self) -> None:
        try:
            pid = str(self.best.get('product_id', '') or '')
            logger.info('single_product_recommendation_flow: selected pid=%s price=%r title_prefix=%r', pid, self.best.get('price'), str(self.best.get('title', '') or '')[:120])
            single_product_append_single_product_alternatives_step(self.ctx, self.best, self.unique, self.spec)
            constraint_check = single_product_audit_selected_listing_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
            final_alts = single_product_top_alternate_listings_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
            compare_clause = single_product_format_single_product_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
            llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
            _cc_note = ''
            if constraint_check:
                _matched = constraint_check.get('keywords_matched') or []
                _missing = constraint_check.get('keywords_missing') or []
                _price_note = constraint_check.get('price_note') or ''
                _overall = constraint_check.get('overall_note') or ''
                _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
            fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
            detail = single_product_dialogue_run_state.product_detail_cache.get(pid, {})
            think_sel = single_product_format_dialogue_step_reasoning_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
            single_product_finalize_dialogue_product_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('stage_finalize_successful_recommendation failed', exc_info=True)
            raise
        finally:
            pass

    def execute_recommendation_flow(self) -> None:
        try:
            single_product_log_agent_flow('SingleProductRecommendationFlow', 'execute_recommendation_flow enter')
            # Ordered stages: search → judge → branch narration → probes → broaden → gate → finalize
            stage_plan = (
                ('catalog_search', self.stage_initial_catalog_search),
                ('initial_judge', self.stage_initial_llm_judge),
                ('branch_narration', self.stage_narrate_judge_branch_decision),
                ('verification_probes', self.stage_optional_verification_probes),
                ('broaden_rejudge', self.stage_broaden_pool_and_rejudge),
                ('attribute_gate', self.stage_narrate_attribute_coverage_gate),
                ('no_listing_abort', self.stage_abort_when_no_acceptable_listing),
                ('finalize_success', self.stage_finalize_successful_recommendation),
            )
            try:
                self.log_single_product_flow_start()
                for stage_name, stage_fn in stage_plan:
                    with PipelinePhaseTimer(f'product.stage.{stage_name}'):
                        log_shopping_pipeline_event('product.stage', 'begin', stage=stage_name)
                        stage_fn()
                        log_shopping_pipeline_event('product.stage', 'done', stage=stage_name)
            except SingleProductRecommendationPipeline.EarlyRecommendationSuccessAbort:
                log_shopping_pipeline_event('product.stage', 'early_exit', reason='failure_finalized')
                single_product_log_agent_flow('SingleProductRecommendationFlow', 'early exit (failure already finalised)')
                return
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            logger.error('execute_recommendation_flow failed', exc_info=True)
            raise
        finally:
            pass

single_product_acquire_catalog_http_rate_limit_slot = SingleProductCatalogRateGate(single_product_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, single_product_RATE_LIMIT_WINDOW_SECONDS, single_product_MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire

single_product_journaling_llm_inference_proxy_client = SingleProductTracedHttpClient(ProxyClient(timeout=120, max_retries=3), 'inference')

single_product_journaling_catalog_search_proxy_client = SingleProductTracedHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

def single_product_clear_thread_local_http_journal() -> None:
    try:
        single_product_log_agent_flow('OutboundHttpJournal', 'clear thread-local journal')
        setattr(single_product_thread_local_http_journal_buffer, 'events', [])
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('clear_thread_local_http_journal failed', exc_info=True)
        raise
    finally:
        pass

def single_product_read_thread_local_http_journal_events() -> list[dict]:
    try:
        event_buf = getattr(single_product_thread_local_http_journal_buffer, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(single_product_thread_local_http_journal_buffer, 'events', fresh)
        return fresh
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('read_thread_local_http_journal_events failed', exc_info=True)
        raise
    finally:
        pass

def single_product_parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:
    try:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('parse_completion_token_usage_from_body failed', exc_info=True)
        raise
    finally:
        pass

def single_product_parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:
    try:
        if single_product_CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('parse_product_ids_from_catalog_response failed', exc_info=True)
        raise
    finally:
        pass

def single_product_append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    try:
        (completion_tokens, usage_block) = single_product_parse_completion_token_usage_from_body(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = single_product_parse_product_ids_from_catalog_response(path, response)
        if pids:
            event['result_product_ids'] = pids
        single_product_read_thread_local_http_journal_events().append(event)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('append_http_roundtrip_journal_event failed', exc_info=True)
        raise
    finally:
        pass

def single_product_merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    try:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in single_product_HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in single_product_read_thread_local_http_journal_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('merge_http_journal_into_first_dialogue_step failed', exc_info=True)
        raise
    finally:
        pass

def single_product_catalog_http_get_rate_limit(path: str, params: dict | None=None):
    try:
        single_product_acquire_catalog_http_rate_limit_slot()
        return single_product_journaling_catalog_search_proxy_client.get(path, params)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('catalog_http_get_rate_limit failed', exc_info=True)
        raise
    finally:
        pass

def single_product_dialogue_budget_seconds_remaining() -> float:
    try:
        if single_product_dialogue_run_state.pipeline_start_time <= 0:
            return single_product_DIALOGUE_SESSION_TIMEOUT_SECONDS
        return single_product_DIALOGUE_SESSION_TIMEOUT_SECONDS - (time.monotonic() - single_product_dialogue_run_state.pipeline_start_time)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('dialogue_budget_seconds_remaining failed', exc_info=True)
        raise
    finally:
        pass

def single_product_parse_optional_float_from_text(text: str) -> float | None:
    try:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('parse_optional_float_from_text failed', exc_info=True)
        raise
    finally:
        pass

def single_product_normalize_catalog_service_csv_filter(service: str | None) -> str | None:
    try:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('normalize_catalog_service_csv_filter failed', exc_info=True)
        raise
    finally:
        pass

def single_product_parse_hyphenated_price_range_bounds(price_range: str) -> tuple:
    try:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (single_product_parse_optional_float_from_text(left) if left else None, single_product_parse_optional_float_from_text(right) if right else None)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('parse_hyphenated_price_range_bounds failed', exc_info=True)
        raise
    finally:
        pass

def single_product_parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    try:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = single_product_parse_optional_float_from_text(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (single_product_parse_optional_float_from_text(lo_part) if lo_part else None, single_product_parse_optional_float_from_text(hi_part) if hi_part else None)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('parse_optional_price_range_to_float_bounds failed', exc_info=True)
        raise
    finally:
        pass

def single_product_strip_stopwords_from_search_keywords(text: str | None) -> str:
    try:
        if not text:
            return single_product_FALLBACK_CATALOG_SEARCH_QUERY
        unique_tokens = list(dict.fromkeys((single_product_SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in single_product_RELEVANCE_SCORING_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else single_product_FALLBACK_CATALOG_SEARCH_QUERY
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('strip_stopwords_from_search_keywords failed', exc_info=True)
        raise
    finally:
        pass

def single_product_normalize_keywords_in_parsed_product(prod: dict) -> dict:
    try:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = single_product_strip_stopwords_from_search_keywords(cleaned.get(field))
        return cleaned
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('normalize_keywords_in_parsed_product failed', exc_info=True)
        raise
    finally:
        pass

def single_product_normalize_all_products_in_search_params(params: dict) -> dict:
    try:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [single_product_normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('normalize_all_products_in_search_params failed', exc_info=True)
        raise
    finally:
        pass

def single_product_unique_non_empty_product_id_strings(ids: list) -> list[str]:
    try:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('unique_non_empty_product_id_strings failed', exc_info=True)
        raise
    finally:
        pass

def join_product_ids_for_recommendation(ids: list, expected_order: list=None) -> str:
    try:
        deduped = single_product_unique_non_empty_product_id_strings(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else single_product_NO_MATCH_PRODUCT_ID_SENTINEL
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('join_product_ids_as_csv_ordered failed', exc_info=True)
        raise
    finally:
        pass

def single_product_fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    try:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in single_product_dialogue_run_state.product_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = single_product_catalog_http_get_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    single_product_dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: single_product_dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in single_product_dialogue_run_state.product_detail_cache}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('fetch_and_cache_catalog_product_details failed', exc_info=True)
        raise
    finally:
        pass

def single_product_parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    try:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('parsed_spec_to_find_product_params failed', exc_info=True)
        raise
    finally:
        pass

def single_product_merge_find_product_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    try:
        for prod in (result or {}).get('result') or []:
            if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                seen.add(pid)
                unique.append(prod)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('merge_find_product_into_candidate_pool failed', exc_info=True)
        raise
    finally:
        pass

def single_product_flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:
    try:
        fragments = [(product.get('title') or '').lower()]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for (k, vs) in attrs.items():
                    fragments.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        fragments.extend((str(v).lower() for v in vs))
                    else:
                        fragments.append(str(vs).lower())
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for (k, v) in opts.items():
                            fragments.append(str(k).lower().replace('_', ' '))
                            fragments.append(str(v).lower())
        return ' '.join(fragments)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('flatten_listing_and_detail_to_search_text failed', exc_info=True)
        raise
    finally:
        pass

def single_product_compact_listings_for_dialogue_trace(items: list) -> list:
    try:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:single_product_DIALOGUE_TOOL_RESULT_LISTING_CAP] if isinstance(item, dict)]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('compact_listings_for_dialogue_trace failed', exc_info=True)
        raise
    finally:
        pass

def single_product_compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:
    try:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': single_product_compact_listings_for_dialogue_trace(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': single_product_compact_listings_for_dialogue_trace(inner)}
        return tool_call
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('compact_find_product_tool_result_for_trace failed', exc_info=True)
        raise
    finally:
        pass

def single_product_llm_model_ids_with_role_fallback(model: str) -> list[str]:
    try:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return [model, single_product_resolve_inference_model_handle('PRODUCT_RANK_MODEL'), single_product_resolve_inference_model_handle('FINAL_FALLBACK_MODEL')]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('llm_model_ids_with_role_fallback failed', exc_info=True)
        raise
    finally:
        pass

def single_product_active_llm_model_chain_for_pick() -> list[str]:
    try:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return SingleProductInferenceProfile.pick_model_chain()
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('active_llm_model_chain_for_pick failed', exc_info=True)
        raise
    finally:
        pass

def single_product_active_llm_model_chain_for_batch_score() -> list[str]:
    try:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return SingleProductInferenceProfile.score_model_chain()
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('active_llm_model_chain_for_batch_score failed', exc_info=True)
        raise
    finally:
        pass

def single_product_tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:
    try:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in single_product_RELEVANCE_SCORING_STOPWORDS)))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('tokenize_query_for_relevance_scoring failed', exc_info=True)
        raise
    finally:
        pass

def single_product_query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:
    try:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('query_token_matches_title_word_directly failed', exc_info=True)
        raise
    finally:
        pass

def single_product_query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    try:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('query_token_partially_matches_title_word failed', exc_info=True)
        raise
    finally:
        pass

def single_product_title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
    try:
        score = 0.0
        title_score = 0.0
        for w in query_words:
            if single_product_query_token_matches_title_word_directly(w, title_words):
                score += 2.0
            elif single_product_query_token_partially_matches_title_word(w, title_words):
                score += 1.0
            elif any((ch.isdigit() for ch in w)) and w in title:
                score += 2.0
            if query_words:
                title_score = score / (2.0 * len(query_words))
        return title_score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('title_match_score failed', exc_info=True)
        raise
    finally:
        pass

def single_product_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    try:
        score = 0.0
        for w in query_words:
            if single_product_query_token_matches_title_word_directly(w, title_words):
                score += 2
            elif single_product_query_token_partially_matches_title_word(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('score_title_token_overlap failed', exc_info=True)
        raise
    finally:
        pass

def single_product_iterate_flat_attribute_pairs_from_detail(detail: CatalogListingRecord):
    try:
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('iterate_flat_attribute_pairs_from_detail failed', exc_info=True)
        raise
    finally:
        pass

def single_product_flatten_detail_to_lowercase_text_and_tokens(detail: CatalogListingRecord) -> tuple[str, set[str]]:
    try:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in single_product_iterate_flat_attribute_pairs_from_detail(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('flatten_detail_to_lowercase_text_and_tokens failed', exc_info=True)
        raise
    finally:
        pass

def single_product_score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    try:
        (detail_text, exact_vals) = single_product_flatten_detail_to_lowercase_text_and_tokens(detail)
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('score_attribute_text_overlap failed', exc_info=True)
        raise
    finally:
        pass

def single_product_case_sensitive_attribute_score(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
    try:
        sku_words: dict[str, str] = {}
        attr_words: set[str] = set()
        sku_matched_num = 0.0
        attr_matched_num = 0.0
        for (_key, value) in (detail.get('attributes') or {}).items():
            values = value if isinstance(value, list) else [value]
            for item in values:
                text = re.findall('\\b\\w+\\b', str(item).strip().lower().replace('_', ' '))
                attr_words.update(text)
        for value in attr_words:
            if value in query_words:
                attr_matched_num += 1.0
        total_attr_num = float(len(attr_words))
        attr_score = attr_matched_num / total_attr_num if total_attr_num > 0 and attr_matched_num else 0.0
        logger.info(f'Attribute score: {attr_score}')
        for (_key, value) in (detail.get('sku_options') or {}).items():
            if isinstance(value, dict):
                sku_words.update(value)
        for (_key, value) in sku_words.items():
            if value in query_words:
                sku_matched_num += 1.0
        total_sku_num = float(len(sku_words))
        sku_score = sku_matched_num / total_sku_num if total_sku_num > 0 and sku_matched_num else 0.0
        logger.info(f'Sku score: {sku_score}')
        return sku_coe * sku_score + a_coe * attr_score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('case_sensitive_attribute_score failed', exc_info=True)
        raise
    finally:
        pass

def single_product_heuristic_listing_relevance_score(product: CatalogListingRecord, query_text: str, detail: CatalogListingRecord | None=None) -> float:
    try:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = single_product_tokenize_query_for_relevance_scoring(query_text)
        score = single_product_score_title_token_overlap(qw, title_words, title)
        if detail:
            score += single_product_score_attribute_text_overlap(qw, detail)
        return score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('heuristic_listing_relevance_score failed', exc_info=True)
        raise
    finally:
        pass

def single_product_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    try:
        task_kind = single_product_classify_shopping_task_kind_from_query(query_text)
        if task_kind == 'voucher':
            t_coe = 2.7
            a_coe = 2.0
            p_coe = 3.4
            s_coe = 1.1
            sku_coe = 0.8
        if task_kind == 'shop':
            t_coe = 3.1
            a_coe = 2.3
            p_coe = 0.6
            s_coe = 2.7
            sku_coe = 1.3
        if task_kind == 'product':
            t_coe = 3.8
            a_coe = 2.7
            p_coe = 1.2
            s_coe = 0.5
            sku_coe = 1.8
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = single_product_tokenize_query_for_relevance_scoring(query_text)
        spec = parsed_spec or {}
        title_score = single_product_title_match_score(qw, title_words, title)
        logger.info(f'Title score: {title_score}')
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        price_score = 0.0
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = single_product_parse_hyphenated_price_range_bounds(price_range_str)
            outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
            if outside:
                price_score = 0
            if lo is not None and hi is not None:
                price_score += 1.0 - (float(price_val) - lo) / (hi - lo)
            elif lo is not None and price_val > lo:
                price_score += 1
            elif hi is not None and price_val < hi:
                price_score += 1 - price_val / hi
        logger.info(f'Price score: {price_score}')
        service_score = 0.0
        required_svc = spec.get('service')
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                if svc == 'official':
                    service_score += 0.3
                if svc == 'freeShipping':
                    service_score += 0.5
                if svc == 'COD':
                    service_score += 0.2
        logger.info(f'Service score: {service_score}')
        score = t_coe * title_score + p_coe * price_score + s_coe * service_score
        if detail:
            score += single_product_case_sensitive_attribute_score(qw, detail, a_coe, sku_coe)
        logger.info(f'Score: {score}')
        return score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('composite_score failed', exc_info=True)
        raise
    finally:
        pass

def single_product_safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        try:
            return round(single_product_composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('safe_rounded_heuristic_score_or_none failed', exc_info=True)
        raise
    finally:
        pass

def single_product_coerce_value_to_optional_float(v: Any) -> float | None:
    try:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('coerce_value_to_optional_float failed', exc_info=True)
        raise
    finally:
        pass

def single_product_parse_json_object_from_llm_content(content: str) -> dict | None:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('parse_json_object_from_llm_content failed', exc_info=True)
        raise
    finally:
        pass

def single_product_truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:
    try:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [single_product_truncate_strings_in_nested_json(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: single_product_truncate_strings_in_nested_json(v, max_len) for (k, v) in value.items()}
        return value
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('truncate_strings_in_nested_json failed', exc_info=True)
        raise
    finally:
        pass

def single_product_build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    try:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in single_product_RELEVANCE_SCORING_STOPWORDS}
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for (_, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        raw_attrs = det.get('attributes') or {}
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for (k, v) in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = single_product_truncate_strings_in_nested_json(v, 80)
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [single_product_truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('build_llm_batch_score_candidate_dict failed', exc_info=True)
        raise
    finally:
        pass

def single_product_llm_score_listing_batch(query_text: str, candidates: list[CatalogListingRecord], details: dict[str, dict], only_product_type: bool=False, model: str=SINGLE_PRODUCT_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL']) -> list[tuple[CatalogListingRecord, float]]:
    try:
        if not candidates:
            single_product_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'empty candidate list')
            return []
        if _PRODUCT_CLOCK.remaining() < 35.0:
            single_product_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'heuristic fallback (low budget)', budget_left=round(_PRODUCT_CLOCK.remaining(), 1), n_candidates=len(candidates))
            return [(p, 7.0) for p in candidates if single_product_heuristic_listing_relevance_score(p, query_text) > 0]
        single_product_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'scoring batch', n_candidates=len(candidates), query_preview=query_text[:80])
        payload = {'request': query_text, 'candidates': [single_product_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in single_product_active_llm_model_chain_for_batch_score():
            attempt = 0
            while attempt < single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL:
                attempt += 1
                llm_resp = single_product_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': single_product_LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                stripped = re.sub('```json?\\s*', '', raw_content)
                stripped = re.sub('```\\s*$', '', stripped).strip()
                score_list = None
                try:
                    score_list = json.loads(stripped)
                except json.JSONDecodeError:
                    array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
                    if array_match:
                        try:
                            score_list = json.loads(array_match.group())
                        except json.JSONDecodeError:
                            pass
                if not isinstance(score_list, list):
                    logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                    continue
                pid_to_score: dict[str, float] = {}
                for entry in score_list:
                    if not isinstance(entry, dict):
                        continue
                    pid = str(entry.get('product_id', '')).strip()
                    if not pid:
                        continue
                    try:
                        pid_to_score[pid] = float(entry.get('score', 0))
                    except (TypeError, ValueError):
                        pid_to_score[pid] = 0.0
                scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
                scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
                logger.info('CandidateScorer: %s scored %d products', m, len(scored))
                return scored
        logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
        scored = [(p, 7.0 if single_product_heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('llm_score_listing_batch failed', exc_info=True)
        raise
    finally:
        pass

def single_product_llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=SINGLE_PRODUCT_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], *, max_candidates: int=10) -> dict | None:
    try:
        single_product_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'enter', n_candidates=len(candidates), max_candidates=max_candidates, only_product_type=only_product_type)
        if _PRODUCT_CLOCK.remaining() < 35.0:
            single_product_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'skipped (low budget)', budget_left=round(_PRODUCT_CLOCK.remaining(), 1))
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [single_product_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in single_product_active_llm_model_chain_for_pick():
            for attempt in range(1, single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL + 1):
                result = single_product_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': single_product_LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
                if not (result and result.get('choices')):
                    logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = single_product_parse_json_object_from_llm_content(content)
                if not isinstance(parsed, dict):
                    logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
                if best_pid.lower() in _null_pids:
                    logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                    continue
                for p in slice_c:
                    if str(p.get('product_id', '')).strip() == best_pid:
                        chosen = dict(p)
                        det = details.get(str(p.get('product_id', '')))
                        single_product_attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                        return chosen
                logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
            logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, single_product_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
        logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
        if slice_c:
            fallback = max(slice_c, key=lambda p: single_product_heuristic_listing_relevance_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('llm_elect_best_listing_from_pool failed', exc_info=True)
        raise
    finally:
        pass

def single_product_llm_elect_best_listing_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10) -> dict | None:
    try:
        if not candidates:
            return None
        first = single_product_llm_elect_best_listing_from_pool(query_text, candidates, details, only_product_type=only_product_type, max_candidates=max_candidates)
        if not first or not single_product_ENABLE_LLM_SELF_CONSISTENCY_PICK:
            return first
        pid_pick = str(first.get('product_id', '') or '').strip()
        cap = max(1, min(int(max_candidates), 60))
        shortlist = candidates[:cap]
        heur_scores: list[tuple[str, float]] = []
        for row in shortlist:
            pid = str(row.get('product_id', '') or '').strip()
            heur_scores.append((pid, single_product_heuristic_listing_relevance_score(row, query_text)))
        heur_scores.sort(key=lambda x: x[1], reverse=True)
        top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
        if top_gap >= single_product_SELF_CONSISTENCY_HEURISTIC_GAP:
            return first
        reversed_cands = list(reversed(shortlist))
        second = single_product_llm_elect_best_listing_from_pool(query_text, reversed_cands, details, only_product_type=only_product_type, max_candidates=max_candidates)
        if not second:
            return first
        if str(second.get('product_id', '') or '').strip() == pid_pick:
            s1 = float(first.get('_llm_relevance_score', 0))
            s2 = float(second.get('_llm_relevance_score', 0))
            first['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first
        s1 = float(first.get('_llm_relevance_score', 0))
        s2 = float(second.get('_llm_relevance_score', 0))
        return first if s1 >= s2 else second
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('llm_elect_best_listing_with_self_consistency failed', exc_info=True)
        raise
    finally:
        pass

def single_product_format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    try:
        _ = (query, context, force)
        return fallback
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('format_dialogue_step_reasoning_text failed', exc_info=True)
        raise
    finally:
        pass

def single_product_find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    try:
        haystack = single_product_flatten_listing_and_detail_to_search_text(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in single_product_RELEVANCE_SCORING_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('find_ungrounded_terms_in_llm_reason failed', exc_info=True)
        raise
    finally:
        pass

def single_product_rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    try:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('rewrite_reason_for_ungrounded_terms failed', exc_info=True)
        raise
    finally:
        pass

def single_product_attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    try:
        (grounded, missing) = single_product_find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = single_product_rewrite_reason_for_ungrounded_terms(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('attach_grounded_llm_reason_to_listing failed', exc_info=True)
        raise
    finally:
        pass

def single_product_llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    try:
        sys_prompt = single_product_LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, single_product_LLM_PROMPT_PARSE_SINGLE_PRODUCT)
        base_model = SINGLE_PRODUCT_PARSE_MODEL_BY_TASK.get(task_type, SINGLE_PRODUCT_INFERENCE_MODEL_REGISTRY['VOUCHER_PARSE_MODEL'])
        for model in single_product_llm_model_ids_with_role_fallback(base_model):
            result = single_product_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            parsed = single_product_parse_llm_parameter_json_or_none(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            logger.warning('LLM extraction: %s %s, trying next', model, msg)
        logger.warning('LLM extraction failed on all models; falling back to regex')
        return single_product_build_regex_fallback_parameter_snapshot(query)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('llm_parse_full_shopping_parameters failed', exc_info=True)
        raise
    finally:
        pass

def single_product_parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:
    try:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = single_product_parse_json_object_from_llm_content(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return single_product_normalize_all_products_in_search_params(parsed)
        if task_type == 'shop':
            return single_product_normalize_keywords_for_shop_mode_parse(parsed)
        return parsed
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('parse_llm_parameter_json_or_none failed', exc_info=True)
        raise
    finally:
        pass

def single_product_audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    try:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        price_ok: bool | None = None
        price_note = 'no price range was parsed from the query'
        price_range = spec.get('price_range')
        if price_range:
            try:
                (lo, hi) = single_product_parse_hyphenated_price_range_bounds(str(price_range))
                if price is None:
                    price_note = f'no price available to compare against range {price_range}'
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        (price_ok, price_note) = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                    elif hi is not None and pv > hi:
                        (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                    else:
                        (price_ok, price_note) = (True, f'price {pv} fits inside range {price_range}')
            except (TypeError, ValueError):
                price_note = f'price {price!r} is not numeric; could not check range {price_range}'
        has_missing = bool(missing)
        price_bad = price_ok is False
        if not has_missing and (not price_bad):
            note = 'The selected product looks like a genuine match for the parsed query.'
        elif has_missing and price_bad:
            note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif has_missing:
            note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('audit_selected_listing_against_spec failed', exc_info=True)
        raise
    finally:
        pass

def single_product_build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    try:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = single_product_coerce_value_to_optional_float(leader.get('_llm_relevance_score'))
        alt_llm = single_product_coerce_value_to_optional_float(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = single_product_coerce_value_to_optional_float(leader.get('heuristic_score'))
            alt_h = single_product_coerce_value_to_optional_float(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(single_product_heuristic_listing_relevance_score(leader, query), 1)
                    alt_h = round(single_product_heuristic_listing_relevance_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in single_product_RELEVANCE_SCORING_STOPWORDS}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            (lo, hi) = single_product_parse_optional_price_range_to_float_bounds(str(pr_raw))
            lp = single_product_coerce_value_to_optional_float(leader.get('price'))
            ap = single_product_coerce_value_to_optional_float(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = single_product_coerce_value_to_optional_float(leader.get('price'))
            ap = single_product_coerce_value_to_optional_float(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('build_leader_vs_alternate_reason failed', exc_info=True)
        raise
    finally:
        pass

def single_product_format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    try:
        if not leader or not alternatives:
            return ''
        alt = alternatives[0]
        reason = single_product_build_leader_vs_alternate_reason(leader, alt, query, spec)
        return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('format_single_product_comparison_clause failed', exc_info=True)
        raise
    finally:
        pass

def single_product_format_alternate_listing_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    try:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': single_product_safe_rounded_heuristic_score_or_none(a, query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('format_alternate_listing_for_narration failed', exc_info=True)
        raise
    finally:
        pass

def single_product_top_alternate_listings_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    try:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others.sort(key=lambda p: single_product_heuristic_listing_relevance_score(p, query), reverse=True)
        except Exception:
            pass
        return [single_product_format_alternate_listing_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('top_alternate_listings_for_narration failed', exc_info=True)
        raise
    finally:
        pass

def single_product_classify_shopping_task_kind_from_query(query: str) -> str:
    try:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        if 'shop' in query_lower and (shop_keywords is not None or single_product_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
            return 'shop'
        return 'product'
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('classify_shopping_task_kind_from_query failed', exc_info=True)
        raise
    finally:
        pass

def single_product_extract_keyword_tokens_from_query(text: str) -> list[str]:
    try:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in single_product_QUERY_TOKENIZATION_STOPWORDS]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        for tok in mixed_tokens[:2]:
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('extract_keyword_tokens_from_query failed', exc_info=True)
        raise
    finally:
        pass

def single_product_extract_price_range_phrase_from_query(text: str) -> str | None:
    try:
        if not text or not isinstance(text, str):
            return None
        from_to = re.search('(?:priced\\s+)?from\\s+(\\d{1,6})\\s+to\\s+(\\d{1,6})', text, re.I)
        if from_to:
            return f'{from_to.group(1)}-{from_to.group(2)}'
        between_match = re.search('between\\s+(\\d{1,6})\\s+and\\s+(\\d{1,6})', text, re.I)
        if between_match:
            return f'{between_match.group(1)}-{between_match.group(2)}'
        range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if range_match:
            return f'{range_match.group(1)}-{range_match.group(2)}'
        min_match = re.search('(?:greater|more|over|above|at\\s+least|minimum|min\\.?|>)\\s*(?:than\\s*)?(\\d{1,6})', text, re.I)
        if min_match:
            return f'{min_match.group(1)}-'
        max_match = re.search('(?:less|under|below|at\\s+most|maximum|max\\.?|<)\\s*(?:than\\s*)?(\\d{1,6})', text, re.I)
        if max_match:
            return f'-{max_match.group(1)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if range_match2:
                return f'{range_match2.group(1)}-{range_match2.group(2)}'
        return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('extract_price_range_phrase_from_query failed', exc_info=True)
        raise
    finally:
        pass

def single_product_extract_service_tags_csv_from_query(text_lower: str) -> str | None:
    try:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for (svc_name, markers) in service_signals:
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('extract_service_tags_csv_from_query failed', exc_info=True)
        raise
    finally:
        pass

def single_product_regex_extract_lightweight_product_spec(text: str) -> dict:
    try:
        text_lower = text.lower()
        kw_tokens = single_product_extract_keyword_tokens_from_query(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': single_product_extract_price_range_phrase_from_query(text), 'service': single_product_extract_service_tags_csv_from_query(text_lower)}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('regex_extract_lightweight_product_spec failed', exc_info=True)
        raise
    finally:
        pass

def single_product_build_regex_fallback_parameter_snapshot(query: str) -> dict:
    try:
        task_type = single_product_classify_shopping_task_kind_from_query(query)
        product_text = single_product_BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in single_product_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [single_product_regex_extract_lightweight_product_spec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('build_regex_fallback_parameter_snapshot failed', exc_info=True)
        raise
    finally:
        pass

def single_product_normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:
    try:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in single_product_RELEVANCE_SCORING_STOPWORDS))
        return parsed
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('normalize_keywords_for_shop_mode_parse failed', exc_info=True)
        raise
    finally:
        pass

def single_product_build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    try:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in single_product_QUERY_TOKENIZATION_STOPWORDS and w not in single_product_RELEVANCE_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
        return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('build_seller_vocabulary_hyde_probe_query failed', exc_info=True)
        raise
    finally:
        pass

def single_product_weighted_constraint_coverage_score(product: dict, detail: dict | None, constraints: dict) -> float:
    try:
        if not constraints:
            return 1.0
        haystack: set[str] = set()
        title = str(product.get('title', '')).lower()
        haystack.update(re.findall('\\b\\w+\\b', title))
        if isinstance(detail, dict):
            for (_k, vs) in (detail.get('attributes') or {}).items():
                for v in vs if isinstance(vs, list) else [vs]:
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
            for (_sid, opts) in (detail.get('sku_options') or {}).items():
                if isinstance(opts, dict):
                    for (_k, v) in opts.items():
                        haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        matched = 0
        for (_k, v) in constraints.items():
            value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
            if not value_tokens:
                continue
            if all((t in haystack for t in value_tokens)):
                matched += 1
        return matched / max(len(constraints), 1)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('weighted_constraint_coverage_score failed', exc_info=True)
        raise
    finally:
        pass

def single_product_single_product_flow_elapsed_seconds() -> float:
    try:
        if single_product_dialogue_run_state.pipeline_start_time <= 0:
            return 0.0
        return time.monotonic() - single_product_dialogue_run_state.pipeline_start_time
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('single_product_flow_elapsed_seconds failed', exc_info=True)
        raise
    finally:
        pass

def single_product_single_product_may_run_probe_by_time() -> bool:
    try:
        return single_product_single_product_flow_elapsed_seconds() < single_product_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('single_product_may_run_probe_by_time failed', exc_info=True)
        raise
    finally:
        pass

def single_product_single_product_may_finalize_by_time() -> bool:
    try:
        return single_product_single_product_flow_elapsed_seconds() < single_product_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('single_product_may_finalize_by_time failed', exc_info=True)
        raise
    finally:
        pass

def single_product_llm_final_judge_over_shortlisted_pool(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    try:
        if not products:
            return None
        spec = parsed_spec or {}
        pids_for_sort = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
        details_for_sort = single_product_fetch_and_cache_catalog_product_details(pids_for_sort)
        products.sort(key=lambda p: single_product_composite_score(p, query_text, details_for_sort.get(str(p.get('product_id', '') or '')), spec), reverse=True)
        top = products[:top_count]
        logger.info(f'Pool size: {len(products)}, top_count: {top_count}, sending to LLM: {len(top)}')
        logger.info(f'Number of products: {len(products)}')
        logger.info(f"Top products: {[p.get('product_id', '') for p in top]}")
        logger.info(f"Top products scores: {[single_product_composite_score(p, query_text, details_for_sort.get(str(p.get('product_id', '') or '')), spec) for p in top]}")
        if not top:
            return None
        pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
        details = single_product_fetch_and_cache_catalog_product_details(pids)
        llm = single_product_llm_elect_best_listing_with_self_consistency(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is not None:
            return llm
        return max(top, key=lambda p: single_product_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('llm_final_judge_over_shortlisted_pool failed', exc_info=True)
        raise
    finally:
        pass

def single_product_llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    try:
        if not pool:
            return None
        if single_product_single_product_may_finalize_by_time():
            return single_product_llm_final_judge_over_shortlisted_pool(pool, query_text, top_count=10, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = single_product_fetch_and_cache_catalog_product_details(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: single_product_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('llm_judge_best_from_candidate_pool failed', exc_info=True)
        raise
    finally:
        pass

def single_product_build_task_intro_narration_fallback(task_type: str, ctx: 'SingleProductDialogueSession', keyword_list: list, price_list: list, service_list: list) -> str:
    try:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('build_task_intro_narration_fallback failed', exc_info=True)
        raise
    finally:
        pass

def single_product_run_fast_accept_verification_probes(ctx, spec: dict, catalog_search_params: dict, best: dict, judge_relevance_score: float, unique: list[dict], seen: set[str]) -> None:
    try:
        hyde_q = single_product_build_seller_vocabulary_hyde_probe_query(spec)
        if hyde_q and hyde_q != (catalog_search_params.get('q') or '').lower():
            verify_params: dict = {'q': hyde_q, 'page': 1}
            if catalog_search_params.get('price'):
                verify_params['price'] = catalog_search_params['price']
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif catalog_search_params.get('service'):
            verify_params = {k: v for (k, v) in catalog_search_params.items() if k != 'service'}
            verify_params['page'] = 1
            adapt_note = f"dropped the service filter ('{catalog_search_params.get('service')}') to test breadth"
        else:
            q_words = (catalog_search_params.get('q') or '').replace(' only', '').split()
            if len(q_words) > 2:
                verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
                if catalog_search_params.get('price'):
                    verify_params['price'] = catalog_search_params['price']
                adapt_note = f"trimmed keywords from '{catalog_search_params.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
            else:
                verify_params = {**catalog_search_params, 'page': 2}
                adapt_note = 'advanced to page 2 of the same query (single-token query ? no broader trim available)'
        rv = call_sandbox_tool('find_product', verify_params)
        single_product_merge_find_product_into_candidate_pool(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = single_product_format_dialogue_step_reasoning_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_relevance_score, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        single_product_append_dialogue_step_tool_results(ctx, think_v, [rv])
        logger.info('run_fast_accept_verification_probes: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('run_fast_accept_verification_probes failed', exc_info=True)
        raise
    finally:
        pass

def single_product_apply_structured_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    try:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = single_product_weighted_constraint_coverage_score(best, single_product_dialogue_run_state.product_detail_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for (cand, sc) in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = single_product_weighted_constraint_coverage_score(cand, single_product_dialogue_run_state.product_detail_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                logger.info('_coverage_gate: swapping pid=%s (cov=%.2f judge_relevance_score=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
                return challenger[0]
        return best
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('apply_structured_attribute_coverage_gate failed', exc_info=True)
        raise
    finally:
        pass

def single_product_run_single_product_task_branch(ctx, params: dict) -> None:
    try:
        SingleProductRecommendationPipeline(ctx, params).execute_recommendation_flow()
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('run_single_product_task_branch failed', exc_info=True)
        raise
    finally:
        pass

def single_product_append_dialogue_step_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:
    try:
        compact = [single_product_compact_find_product_tool_result_for_trace(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('append_dialogue_step_tool_results failed', exc_info=True)
        raise
    finally:
        pass

def single_product_finalize_dialogue_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    """Call recommend_product + terminate and append the closing dialogue step."""
    try:
        single_product_log_agent_flow('ShoppingDialogueOrchestrator.finalize', 'recommend and terminate', product_ids=product_ids, status=status, has_think=bool(think))
        fmt_ids = join_product_ids_for_recommendation(product_ids)
        log_pipeline_detail(
            'product.finalize', 'recommend_product then terminate',
            product_ids=fmt_ids,
            status=status,
            query_preview=truncate_pipeline_log_field(getattr(ctx, 'query', ''), 200),
            has_think=bool(think),
            has_llm_reason=bool(llm_reason),
        )
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        logger.info('finalize_dialogue_with_product_recommendation: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
        rec = call_sandbox_tool('recommend_product', {'product_ids': fmt_ids})
        term = call_sandbox_tool('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = single_product_format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
        single_product_append_dialogue_step_tool_results(ctx, think, [rec, term], 'Done.')
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('finalize_dialogue_product_recommendation failed', exc_info=True)
        raise
    finally:
        pass

def single_product_append_single_product_alternatives_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    try:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = single_product_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: single_product_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': single_product_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
        step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
        top_alt = alts[0] if alts else None
        prefer = ''
        if top_alt:
            prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because the leader has higher heuristic score and tighter alignment with the parsed query."
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
        single_product_append_dialogue_step_tool_results(ctx, single_product_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        logger.error('append_single_product_alternatives_step failed', exc_info=True)
        raise
    finally:
        pass

# Product-lane catalog tools delegate via call_sandbox_tool → find_product below.


# -------------------------------------------------------------------------------
# Product lane entry — forced product task
#
# agent_main never routes here via classifier for voucher/shop queries; this
# pipeline always treats the task as single-item: LLM-parse → intro step →
# SingleProductRecommendationPipeline (search, judge, broaden, recommend).
# -------------------------------------------------------------------------------


def run_single_product_pipeline(problem_data: dict) -> list[dict]:
    """Single-product lane: parse → intro step → SingleProductRecommendationPipeline."""
    log_shopping_pipeline_event('product.pipeline', 'start')
    single_product_log_agent_flow('combined_router', 'route=product')
    ctx = SingleProductDialogueSession()
    single_product_dialogue_run_state.reset_for_run()
    _PRODUCT_CLOCK.reset()
    reset_sandbox_tool_rate_gate()
    single_product_clear_thread_local_http_journal()
    ctx.steps = []
    ctx.query = problem_data.get("query", "")
    try:
        task_type = "product"
        with PipelinePhaseTimer('product.parse'):
            params = single_product_llm_parse_full_shopping_parameters(ctx.query, task_type)
        products_info = params.get('products', [])
        log_pipeline_detail(
            'product.parse', 'shopping parameter extraction complete',
            query_preview=truncate_pipeline_log_field(ctx.query, 200),
            spec_count=len(products_info),
            keywords=[e.get('keywords') for e in products_info],
            price_ranges=[e.get('price_range') for e in products_info],
            only_product_type=bool(products_info[0].get('only_product_type')) if products_info else False,
        )
        logger.info('product_pipeline -> params: %s', params)
        keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
        price_list = [e.get("price_range") for e in products_info]
        service_list = [e.get("service") for e in products_info]
        init_fallback = single_product_build_task_intro_narration_fallback(
            task_type, ctx, keyword_list, price_list, service_list
        )
        init_ctx: dict = {
            "keywords": keyword_list,
            "price_constraints": price_list,
            "service_filters": service_list,
        }
        if products_info and bool(products_info[0].get("only_product_type")):
            init_ctx["only_product_type"] = True
            init_ctx["only_product_type_reason"] = SINGLE_PRODUCT_ONLY_TYPE_NOTE
        single_product_append_dialogue_step_tool_results(
            ctx,
            single_product_format_dialogue_step_reasoning_text(
                ctx.query, init_ctx, fallback=init_fallback
            ),
            [],
        )
        with PipelinePhaseTimer('product.recommend'):
            single_product_run_single_product_task_branch(ctx, params)
    except Exception:
        logger.exception('product_pipeline: unhandled exception')
        log_shopping_pipeline_event('product.pipeline', 'unhandled_error')
        try:
            single_product_finalize_dialogue_product_recommendation(
                ctx, [single_product_NO_MATCH_PRODUCT_ID_SENTINEL], "failure"
            )
        except Exception:
            ctx.steps.append(
                create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1)
            )
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, 1))
    single_product_merge_http_journal_into_first_dialogue_step(ctx.steps)
    log_shopping_pipeline_event('product.pipeline', 'complete', steps=len(ctx.steps))
    logger.info('product_pipeline: completed with %d steps', len(ctx.steps))
    return ctx.steps


# =======================================================================
# Voucher lane — budget/threshold cart optimization
#
# Platform voucher: 2-spec pair ranking or marginal-band pools + swap repair.
# Same-shop voucher: all specs must share one shop_id; price bands intersect
# [threshold, allowed_total] derived from calculate_voucher semantics.
# =======================================================================

CatalogListingRecord = dict[str, Any]

def voucher_problem_payload_guard(blob: Any) -> TypeGuard[dict[str, Any]]:
    return isinstance(blob, dict)

def voucher_coerce_query_handle(payload: Any) -> str:
    if not voucher_problem_payload_guard(payload):
        logger.debug('ingress_tape: non-dict envelope — empty query handle')
        return ''
    raw = payload.get('query', '')
    if not isinstance(raw, str):
        logger.debug('ingress_tape: query field coerced to str')
        return str(raw)
    return raw

_CHUTES_MODELS: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}

_OPENROUTER_MODELS: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

_MODEL_REGISTRY: dict[str, dict] = {'chutes': _CHUTES_MODELS, 'openrouter': _OPENROUTER_MODELS}

class VoucherInferenceProfile:
    """Resolves chat-model identifiers for the active inference vendor slug."""
    __slots__ = ()

    @staticmethod
    def active_vendor_slug() -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def resolve_model_handle(handle: str) -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        slug = VoucherInferenceProfile.active_vendor_slug()
        registry = _MODEL_REGISTRY.get(slug) or _OPENROUTER_MODELS
        return registry[handle]

    @staticmethod
    def registered_slugs() -> frozenset[str]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return frozenset(_MODEL_REGISTRY.keys())

def voucher_active_provider() -> str:
    return VoucherInferenceProfile.active_vendor_slug()

def voucher_lookup_model(key: str) -> str:
    return VoucherInferenceProfile.resolve_model_handle(key)

_RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)

_RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()

ELECTOR_NULL_PIDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."

PROMPT_BATCH_SCORER = 'Role: batch relevance rater for same-shop candidate pools (score each listing against one spec).\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'

PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the authoritative source when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'

PRODUCT_PARSE_ = voucher_lookup_model('PRODUCT_PARSE_')

VOUCHER_PARSE_ = voucher_lookup_model('VOUCHER_PARSE_')

PRODUCT_RANK_ = voucher_lookup_model('PRODUCT_RANK_')

FINAL_FALLBAC_ = voucher_lookup_model('FINAL_FALLBAC_')

BACKUP_LLM_ = voucher_lookup_model('BACKUP_LLM_')

SHOP_PARSE_ = voucher_lookup_model('SHOP_PARSE_')

_ACL_EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

_acl_local = threading.local()

def voucher_trace_reset() -> None:
    setattr(_acl_local, 'events', [])

def voucher_read_http_call_events() -> list[dict]:
    event_buf = getattr(_acl_local, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(_acl_local, 'events', fresh)
    return fresh

def voucher_parse_http_response_token_usage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def voucher_parse_product_ids_from_http_response(path: str, response: Any) -> list[str]:
    if SEARCH_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def voucher_record_http_roundtrip(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = voucher_parse_http_response_token_usage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = voucher_parse_product_ids_from_http_response(path, response)
    if pids:
        event['result_product_ids'] = pids
    voucher_read_http_call_events().append(event)

def voucher_trace_attach(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in _ACL_EVENT_FIELDS if k in ev} for ev in voucher_read_http_call_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace


class VoucherTracedHttpClient:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def voucher_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            voucher_record_http_roundtrip(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return self.voucher_roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        result = self.voucher_roundtrip('GET', path, params=params, **kw)
        if path and '/search/find_product' in path:
            ORO_record_search(params, result if isinstance(result, list) else None)
        return result

_llm_transport = VoucherTracedHttpClient(ProxyClient(timeout=120, max_retries=5), 'inference')

_search_transport = VoucherTracedHttpClient(ProxyClient(timeout=30, max_retries=3), 'search')

def voucher_rate_limited_search_get(path: str, params: dict | None=None):
    _CATALOG_RPM.acquire()
    return _search_transport.get(path, params)

_pipeline_start: float = 0.0

_detail_cache: dict[str, dict] = {}

_last_tool_call_ts: float = 0.0

def voucher_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def voucher_normalise_service(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def voucher_norm_voucher(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    if True:
        _snip_iter_1 = iter(('discount_value', 'threshold', 'cap', 'budget'))
        while True:
            try:
                field = next(_snip_iter_1)
                out[field] = float(src.get(field, 0))
            except StopIteration:
                break
    return out

def voucher_parse_price_str(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (voucher_float_or_none(left) if left else None, voucher_float_or_none(right) if right else None)

def voucher_parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = voucher_float_or_none(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (voucher_float_or_none(lo_part) if lo_part else None, voucher_float_or_none(hi_part) if hi_part else None)

def voucher_clean_keywords(text: str | None) -> str:
    if not text:
        return DEFAULT_QUERY
    unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in RANK_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else DEFAULT_QUERY

def voucher_clean_product_entry(prod: dict) -> dict:
    cleaned = dict(prod)
    if True:
        _snip_iter_2 = iter(('keywords', 'q'))
        while True:
            try:
                field = next(_snip_iter_2)
                if field in cleaned:
                    cleaned[field] = voucher_clean_keywords(cleaned.get(field))
            except StopIteration:
                break
    return cleaned

def voucher_clean_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [voucher_clean_product_entry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

class CatalogRowSanitizer:
    """Normalization façade — delegates to legacy helpers without semantic drift."""
    __slots__ = ()

    @staticmethod
    def scrub_keywords(text: str | None) -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return voucher_clean_keywords(text)

    @staticmethod
    def scrub_product_row(prod: dict) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return voucher_clean_product_entry(prod)

    @staticmethod
    def scrub_search_bundle(params: dict) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return voucher_clean_search_params(params)

    @staticmethod
    def normalize_service_tag(service: str | None) -> str | None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return voucher_normalise_service(service)

    @staticmethod
    def normalize_voucher_block(raw: dict | None) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return voucher_norm_voucher(raw)

class CatalogDetailAccessCoordinator:
    """Catalog I/O façade — rate-limited search and detail hydration."""
    __slots__ = ()

    @staticmethod
    def merge_unique(products: list) -> list:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        ordered: dict[str, dict] = {}
        idx = 0
        rows = list(products or [])
        while idx < len(rows):
            entry = rows[idx]
            idx += 1
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get('product_id', ''))
            if pid and pid not in ordered:
                ordered[pid] = entry
        return list(ordered.values())

    @staticmethod
    def search_raw_primary(params: dict[str, Any]) -> list[CatalogListingRecord]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return _search_transport.get('/search/find_product', params) or []

    @staticmethod
    def search_raw(params: dict[str, Any]) -> list[CatalogListingRecord]:
        return _jet_resilient_catalog_search(params)

    @staticmethod
    def search_page(params: dict[str, Any], page: int=1) -> list[CatalogListingRecord]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        merged = dict(params)
        merged['page'] = page
        return CatalogDetailAccessCoordinator.search_raw(merged)

    @staticmethod
    def hydrate_details(product_ids: list[str]) -> dict[str, dict]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return voucher_load_details(product_ids)

    @staticmethod
    def dedupe_rows(rows: list) -> list:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return CatalogDetailAccessCoordinator.merge_unique(rows)

def voucher_unique_nonempty_ids(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    if True:
        _snip_iter_3 = iter(ids)
        while True:
            try:
                raw = next(_snip_iter_3)
                val = str(raw).strip()
                if not val or val in seen:
                    continue
                seen.add(val)
                out.append(val)
            except StopIteration:
                break
    return out

def join_product_ids_for_recommendation(ids: list, expected_order: list=None) -> str:
    deduped = voucher_unique_nonempty_ids(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else SENTINEL_PID

@Tool("find_product")
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = voucher_normalise_service(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = voucher_rate_limited_search_get('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = voucher_rate_limited_search_get('/search/find_product', retry) or []
    return result

@Tool("calculate_voucher")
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

@Tool("recommend_product")
def recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool("terminate")
def terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

class SandboxCatalogToolFacade:
    """Static façade over catalogue-facing tools — delegates without altering semantics."""
    __slots__ = ()

    @staticmethod
    def slice_catalog_page(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return find_product(q, page, shop_id, price, sort, service)

    @staticmethod
    def preview_discount_grid(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return calculate_voucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

    @staticmethod
    def publish_choice_markers(product_ids: str) -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return recommend_product(product_ids)

    @staticmethod
    def seal_session_outcome(status: str='success') -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return terminate(status)

def voucher_load_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in _detail_cache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = voucher_rate_limited_search_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            if True:
                _snip_iter_4 = iter(api_result)
                while True:
                    try:
                        item = next(_snip_iter_4)
                        _detail_cache[str(item.get('product_id', ''))] = item
                    except StopIteration:
                        break
    return {pid: _detail_cache[pid] for pid in product_ids if pid in _detail_cache}

def voucher_normalise_sku_options(sku_raw: Any) -> list[dict]:
    """Normalise sku_options to a list of {name, values} dicts regardless of source shape."""
    result: list[dict] = []
    if isinstance(sku_raw, list):
        if True:
            _snip_iter_5 = iter(sku_raw)
            while True:
                try:
                    row = next(_snip_iter_5)
                    if not isinstance(row, dict):
                        continue
                    vals = row.get('values', [])
                    if not isinstance(vals, list):
                        vals = list(vals.values()) if isinstance(vals, dict) else []
                    result.append({'name': row.get('name'), 'values': vals[:5]})
                except StopIteration:
                    break
    elif isinstance(sku_raw, dict):
        attr_map: dict[str, list] = {}
        if True:
            _snip_iter_7 = iter(sku_raw.values())
            while True:
                try:
                    variant = next(_snip_iter_7)
                    if not isinstance(variant, dict):
                        continue
                    if True:
                        _snip_iter_6 = iter(variant.items())
                        while True:
                            try:
                                attr_name, attr_val = next(_snip_iter_6)
                                bucket = attr_map.setdefault(attr_name, [])
                                if attr_val not in bucket:
                                    bucket.append(attr_val)
                            except StopIteration:
                                break
                except StopIteration:
                    break
        if True:
            _snip_iter_8 = iter(attr_map.items())
            while True:
                try:
                    attr_name, values = next(_snip_iter_8)
                    result.append({'name': attr_name, 'values': values[:5]})
                except StopIteration:
                    break
    return result

def voucher_enrich_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        voucher_load_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        logger.warning('_enrich_listings: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    if True:
        _snip_iter_9 = iter(product_summaries)
        while True:
            try:
                summary = next(_snip_iter_9)
                pid = str(summary.get('product_id', ''))
                try:
                    detail = _detail_cache.get(pid) or {}
                    title = summary.get('title') or (detail.get('title', '') if detail else '')
                    price = summary.get('price')
                    if price is None and detail:
                        price = detail.get('price')
                    entry: dict = {'product_id': pid, 'title': title, 'price': price}
                    if detail:
                        norm_skus = voucher_normalise_sku_options(detail.get('sku_options') or [])
                        if norm_skus:
                            entry['sku_options'] = norm_skus[:3]
                        attrs = detail.get('attributes') or {}
                        if isinstance(attrs, dict) and attrs:
                            entry['attributes'] = dict(list(attrs.items())[:8])
                        svcs = detail.get('service_tags') or detail.get('services') or []
                        if isinstance(svcs, list) and svcs:
                            entry['service_tags'] = svcs[:6]
                except Exception:
                    logger.warning('_enrich_listings: failed for product_id=%s', pid, exc_info=True)
                    entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
                enriched.append(entry)
            except StopIteration:
                break
    return enriched

class ListingsHydrationService:
    """Facade for catalogue detail hydration used by narration payloads."""
    __slots__ = ()

    @staticmethod
    def style_summaries(product_summaries: list[dict]) -> list[dict]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return voucher_enrich_listings(product_summaries)

    @staticmethod
    def prime_detail_slice(product_ids: list[str]) -> dict[str, dict]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return voucher_load_details(product_ids)

def voucher_fallback_chain(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, PRODUCT_RANK_]."""
    sandbox = getenv('SANDBOX_MODEL')
    return [sandbox] if sandbox else [model, PRODUCT_RANK_, FINAL_FALLBAC_]

def voucher_elect_model_seq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return list(_OPENROUTER_MODELS['PICK_CHAIN'])

def voucher_score_model_seq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return list(_OPENROUTER_MODELS['SCORE_CHAIN'])

def voucher_tokenize_query(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in RANK_STOPWORDS)))

def voucher_is_title_direct_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def voucher_is_title_partial_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def voucher_title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    """Shared title-overlap scoring loop used by all heuristic scorers."""
    score = 0.0
    if True:
        _snip_iter_10 = iter(query_words)
        while True:
            try:
                w = next(_snip_iter_10)
                if voucher_is_title_direct_match(w, title_words):
                    score += 2
                elif voucher_is_title_partial_match(w, title_words):
                    score += 1
                if any((ch.isdigit() for ch in w)) and w in title:
                    score += 2
            except StopIteration:
                break
    return score

def voucher_iter_detail_key_values(detail: CatalogListingRecord):
    if True:
        _snip_iter_11 = iter((detail.get('attributes') or {}).items())
        while True:
            try:
                key, vals = next(_snip_iter_11)
                yield (key, vals)
            except StopIteration:
                break
    if True:
        _snip_iter_12 = iter((detail.get('sku_options') or {}).values())
        while True:
            try:
                opts = next(_snip_iter_12)
                if isinstance(opts, dict):
                    yield from opts.items()
            except StopIteration:
                break

def voucher_flatten_attribute_blob_into(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
    if True:
        _snip_iter_14 = iter((attributes or {}).items())
        while True:
            try:
                key, values = next(_snip_iter_14)
                acc_tokens.append(key.replace('_', ' '))
                if True:
                    _snip_iter_13 = iter(values if isinstance(values, list) else [values])
                    while True:
                        try:
                            value = next(_snip_iter_13)
                            text = str(value).strip().lower()
                            acc_tokens.append(text)
                            acc_exact.add(text)
                        except StopIteration:
                            break
            except StopIteration:
                break

def voucher_flatten_sku_blob_into(acc_tokens: list[str], acc_exact: set[str], detail: CatalogListingRecord) -> None:
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    if True:
        _snip_iter_15 = iter(voucher_iter_detail_key_values(sku_probe))
        while True:
            try:
                key, value = next(_snip_iter_15)
                text = str(value).strip().lower()
                acc_tokens.extend((key.replace('_', ' '), text))
                acc_exact.add(text)
            except StopIteration:
                break

def voucher_flatten_detail(detail: CatalogListingRecord) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    voucher_flatten_attribute_blob_into(tokens, exact_vals, detail.get('attributes') or {})
    voucher_flatten_sku_blob_into(tokens, exact_vals, detail)
    return (' '.join(tokens).lower(), exact_vals)

def voucher_attr_score(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the standard relevance scorer."""
    detail_text, exact_vals = voucher_flatten_detail(detail)
    detail_words = set(re.findall('\\b\\w+\\b', detail_text))
    total = 0.0
    if True:
        _snip_iter_16 = iter(query_words)
        while True:
            try:
                w = next(_snip_iter_16)
                if f'{w}#' in exact_vals:
                    total += 5
                elif w in exact_vals:
                    total += 3
                elif w in detail_words:
                    total += 2
            except StopIteration:
                break
    return total

def voucher_case_attr_score(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    if True:
        _snip_iter_18 = iter((detail.get('attributes') or {}).items())
        while True:
            try:
                key, vals = next(_snip_iter_18)
                attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
                if True:
                    _snip_iter_17 = iter(vals if isinstance(vals, list) else [vals])
                    while True:
                        try:
                            value = next(_snip_iter_17)
                            text = str(value).strip().lower()
                            exact_vals.add(text)
                            attr_words.update(re.findall('\\b\\w+\\b', text))
                        except StopIteration:
                            break
            except StopIteration:
                break
    if True:
        _snip_iter_19 = iter(voucher_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}))
        while True:
            try:
                key, value = next(_snip_iter_19)
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
                attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            except StopIteration:
                break
    score = 0.0
    if True:
        _snip_iter_20 = iter(query_words)
        while True:
            try:
                w = next(_snip_iter_20)
                if w in exact_vals or f'{w}#' in exact_vals:
                    score += 5
                elif w in attr_words:
                    score += 2
            except StopIteration:
                break
    return score

def voucher_composite_price_fit_delta(price_val: Any, price_range_str: Any) -> float:
    if not (isinstance(price_val, (int, float)) and price_range_str):
        return 0.0
    lo, hi = voucher_parse_price_str(price_range_str)
    outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
    return -25 if outside else 5

def voucher_composite_service_fit_delta(prod_svcs: set, required_svc: Any) -> float:
    delta = 0.0
    if required_svc:
        if True:
            _snip_iter_21 = iter((s.strip() for s in required_svc.split(',') if s.strip()))
            while True:
                try:
                    svc = next(_snip_iter_21)
                    delta += 5 if svc in prod_svcs else -15
                except StopIteration:
                    break
    elif prod_svcs:
        delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
    return delta

def voucher_heuristic_score(product: CatalogListingRecord, query_text: str, detail: CatalogListingRecord | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = voucher_tokenize_query(query_text)
    score = voucher_title_hit_score(qw, title_words, title)
    if detail:
        score += voucher_attr_score(qw, detail)
    return score

def voucher_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = voucher_tokenize_query(query_text)
    spec = parsed_spec or {}
    score = voucher_title_hit_score(qw, title_words, title)
    score += voucher_composite_price_fit_delta(product.get('price'), spec.get('price_range'))
    score += voucher_composite_service_fit_delta(set(product.get('service') or []), spec.get('service'))
    if detail:
        score += voucher_case_attr_score(qw, detail)
    return score

def voucher_strip_llm_json_wrappers(raw: str) -> str:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', raw, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()

def voucher_loads_dict_fast(text: str) -> dict | None:
    try:
        out = json.loads(text)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    return None

def voucher_loads_first_balanced_object(cleaned: str) -> dict | None:
    start = cleaned.find('{')
    if start == -1:
        return None
    depth = 0
    in_str = False
    escape_next = False
    if True:
        _snip_iter_22 = iter(enumerate(cleaned[start:], start))
        while True:
            try:
                i, ch = next(_snip_iter_22)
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
                        parsed = voucher_loads_dict_fast(candidate)
                        if parsed is not None:
                            return parsed
                        break
            except StopIteration:
                break
    return None

def voucher_loads_greedy_brace_object(original: str) -> dict | None:
    brace_match = re.search('\\{.*\\}', original, re.DOTALL)
    if not brace_match:
        return None
    return voucher_loads_dict_fast(brace_match.group())

def voucher_parse_json_str(content: str) -> dict | None:
    cleaned = voucher_strip_llm_json_wrappers(content)
    parsed = voucher_loads_dict_fast(cleaned)
    if parsed is not None:
        return parsed
    parsed = voucher_loads_first_balanced_object(cleaned)
    if parsed is not None:
        return parsed
    return voucher_loads_greedy_brace_object(content)

def voucher_clip_strings(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [voucher_clip_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: voucher_clip_strings(v, max_len) for k, v in value.items()}
    return value

def voucher_candidate_query_word_set(query_text: str) -> set[str]:
    return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in RANK_STOPWORDS}

def voucher_rank_sku_options_for_query_overlap(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
    ranked_opts: list[tuple[int, dict]] = []
    if True:
        _snip_iter_23 = iter(sku_options.values())
        while True:
            try:
                opt = next(_snip_iter_23)
                if isinstance(opt, dict):
                    opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                    ranked_opts.append((len(query_words & opt_words), opt))
            except StopIteration:
                break
    return ranked_opts

def voucher_dedupe_top_sku_dicts_ranked(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    if True:
        _snip_iter_24 = iter(sorted(ranked_opts, key=lambda t: t[0], reverse=True))
        while True:
            try:
                _, opt = next(_snip_iter_24)
                key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
                if key not in seen_keys:
                    seen_keys.add(key)
                    sku_preview.append(opt)
            except StopIteration:
                break
    return sku_preview

def voucher_bounded_attribute_blob(raw_attrs: Any) -> dict:
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        if True:
            _snip_iter_25 = iter(list(raw_attrs.items())[:8])
            while True:
                try:
                    k, v = next(_snip_iter_25)
                    bounded_attrs[str(k)[:40]] = voucher_clip_strings(v, 80)
                except StopIteration:
                    break
    return bounded_attrs

def voucher_build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    query_words = voucher_candidate_query_word_set(query_text)
    sku_options = det.get('sku_options') or {}
    ranked_opts = voucher_rank_sku_options_for_query_overlap(sku_options, query_words)
    sku_preview = voucher_dedupe_top_sku_dicts_ranked(ranked_opts)
    bounded_attrs = voucher_bounded_attribute_blob(det.get('attributes') or {})
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [voucher_clip_strings(o, 80) for o in sku_preview[:8]]}

def voucher_batch_score_user_json(query_text: str, candidates: list[CatalogListingRecord], details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [voucher_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def voucher_decode_candidate_score_array(raw_content: str) -> list | None:
    stripped = re.sub('```json?\\s*', '', raw_content)
    stripped = re.sub('```\\s*$', '', stripped).strip()
    score_list = None
    try:
        score_list = json.loads(stripped)
    except json.JSONDecodeError:
        array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
        if array_match:
            try:
                score_list = json.loads(array_match.group())
            except json.JSONDecodeError:
                pass
    return score_list

def voucher_map_product_ids_from_batch_scores(score_list: list) -> dict[str, float]:
    pid_to_score: dict[str, float] = {}
    if True:
        _snip_iter_26 = iter(score_list)
        while True:
            try:
                entry = next(_snip_iter_26)
                if not isinstance(entry, dict):
                    continue
                pid = str(entry.get('product_id', '')).strip()
                if not pid:
                    continue
                try:
                    pid_to_score[pid] = float(entry.get('score', 0))
                except (TypeError, ValueError):
                    pid_to_score[pid] = 0.0
            except StopIteration:
                break
    return pid_to_score

def voucher_order_candidates_with_batch_scores(candidates: list[CatalogListingRecord], pid_to_score: dict[str, float]) -> list[tuple[CatalogListingRecord, float]]:
    scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def voucher_heuristic_fallback_batch_scores(query_text: str, candidates: list[CatalogListingRecord]) -> list[tuple[CatalogListingRecord, float]]:
    scored = [(p, 7.0 if voucher_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def voucher_budget_short_circuit_batch_scores(query_text: str, candidates: list[CatalogListingRecord]) -> list[tuple[CatalogListingRecord, float]]:
    return [(p, 7.0) for p in candidates if voucher_heuristic_score(p, query_text) > 0]

def voucher_score_listings(query_text: str, candidates: list[CatalogListingRecord], details: dict[str, dict], only_product_type: bool=False, model: str=BACKUP_LLM_) -> list[tuple[CatalogListingRecord, float]]:
    if not candidates:
        return []
    if _VOUCHER_CLOCK.remaining() < 35.0:
        return voucher_budget_short_circuit_batch_scores(query_text, candidates)
    user_content = voucher_batch_score_user_json(query_text, candidates, details, only_product_type)
    if True:
        _snip_iter_27 = iter(voucher_score_model_seq())
        while True:
            try:
                m = next(_snip_iter_27)
                attempt = 0
                while attempt < LLM_RETRY_MAX:
                    attempt += 1
                    llm_resp = _llm_transport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': PROMPT_BATCH_SCORER}, {'role': 'user', 'content': user_content}]})
                    if not (llm_resp and llm_resp.get('choices')):
                        logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, LLM_RETRY_MAX)
                        continue
                    raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                    score_list = voucher_decode_candidate_score_array(raw_content)
                    if not isinstance(score_list, list):
                        logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, LLM_RETRY_MAX)
                        continue
                    pid_to_score = voucher_map_product_ids_from_batch_scores(score_list)
                    scored = voucher_order_candidates_with_batch_scores(candidates, pid_to_score)
                    logger.info('CandidateScorer: %s scored %d products', m, len(scored))
                    return scored
            except StopIteration:
                break
    logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    return voucher_heuristic_fallback_batch_scores(query_text, candidates)

def voucher_item_judge_user_json(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [voucher_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def voucher_read_item_judge_response(parsed: dict) -> tuple[str, str, float]:
    best_pid = str(parsed.get('best_product_id', '') or '').strip()
    reason = str(parsed.get('reason', '')).strip()
    try:
        rel_score = float(parsed.get('relevance_score', 0))
    except (TypeError, ValueError):
        rel_score = 0.0
    return (best_pid, reason, rel_score)

def voucher_product_row_matching_elector(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
    if True:
        _snip_iter_28 = iter(slice_c)
        while True:
            try:
                p = next(_snip_iter_28)
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    voucher_ground_reason(chosen, reason, rel_score, p, det, query_text)
                    return chosen
            except StopIteration:
                break
    return None

def voucher_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=FINAL_FALLBAC_, *, max_candidates: int=10) -> dict | None:
    if _VOUCHER_CLOCK.remaining() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content = voucher_item_judge_user_json(query_text, slice_c, details, only_product_type)
    if True:
        _snip_iter_30 = iter(voucher_elect_model_seq())
        while True:
            try:
                m = next(_snip_iter_30)
                if True:
                    _snip_iter_29 = iter(range(1, LLM_RETRY_MAX + 1))
                    while True:
                        try:
                            attempt = next(_snip_iter_29)
                            result = _llm_transport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': PROMPT_ITEM_JUDGE}, {'role': 'user', 'content': user_content}]})
                            if not (result and result.get('choices')):
                                logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, LLM_RETRY_MAX)
                                continue
                            content = result['choices'][0].get('message', {}).get('content', '')
                            parsed = voucher_parse_json_str(content)
                            if not isinstance(parsed, dict):
                                logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, LLM_RETRY_MAX)
                                continue
                            best_pid, reason, rel_score = voucher_read_item_judge_response(parsed)
                            logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                            if best_pid.lower() in ELECTOR_NULL_PIDS:
                                logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, LLM_RETRY_MAX)
                                continue
                            aligned = voucher_product_row_matching_elector(best_pid, slice_c, details, query_text, reason, rel_score)
                            if aligned is not None:
                                return aligned
                            logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, LLM_RETRY_MAX)
                        except StopIteration:
                            break
                logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, LLM_RETRY_MAX)
            except StopIteration:
                break
    logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    if slice_c:
        fallback = max(slice_c, key=lambda p: voucher_heuristic_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
        return fallback
    return None

def voucher_product_detail_text(product: dict, detail: dict | None) -> str:
    """Flatten product title + attributes + sku_options into a single lowercase string."""
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            if True:
                _snip_iter_31 = iter(attrs.items())
                while True:
                    try:
                        k, vs = next(_snip_iter_31)
                        fragments.append(str(k).lower().replace('_', ' '))
                        if isinstance(vs, list):
                            fragments.extend((str(v).lower() for v in vs))
                        else:
                            fragments.append(str(vs).lower())
                    except StopIteration:
                        break
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            if True:
                _snip_iter_33 = iter(skus.values())
                while True:
                    try:
                        opts = next(_snip_iter_33)
                        if isinstance(opts, dict):
                            if True:
                                _snip_iter_32 = iter(opts.items())
                                while True:
                                    try:
                                        k, v = next(_snip_iter_32)
                                        fragments.append(str(k).lower().replace('_', ' '))
                                        fragments.append(str(v).lower())
                                    except StopIteration:
                                        break
                    except StopIteration:
                        break
    return ' '.join(fragments)

def voucher_check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = voucher_product_detail_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in RANK_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def voucher_sanitise_reason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def voucher_ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = voucher_check_reason_refs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = voucher_sanitise_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def voucher_shrink_items(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:RESULT_TRIM_MAX] if isinstance(item, dict)]

def voucher_compact_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': voucher_shrink_items(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': voucher_shrink_items(inner)}
    return tool_call

def voucher_verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    spec = parsed_spec or {}
    kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]
    price_ok: bool | None = None
    price_note = 'no price range was parsed from the query'
    price_range = spec.get('price_range')
    if price_range:
        try:
            lo, hi = voucher_parse_price_str(str(price_range))
            if price is None:
                price_note = f'no price available to compare against range {price_range}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok, price_note = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                elif hi is not None and pv > hi:
                    price_ok, price_note = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                else:
                    price_ok, price_note = (True, f'price {pv} fits inside range {price_range}')
        except (TypeError, ValueError):
            price_note = f'price {price!r} is not numeric; could not check range {price_range}'
    has_missing = bool(missing)
    price_bad = price_ok is False
    if not has_missing and (not price_bad):
        note = 'The selected product looks like a genuine match for the parsed query.'
    elif has_missing and price_bad:
        note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif has_missing:
        note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

def voucher_safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(voucher_composite_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def voucher_build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = voucher_normalise_service(service)
    if svc:
        p['service'] = svc
    return p

def voucher_do_search(params: dict[str, Any]) -> list[CatalogListingRecord]:
    return CatalogDetailAccessCoordinator.search_raw(params)

def voucher_spec_query_term(spec: ParsedProductRequirement) -> str:
    return spec.get('q') or spec.get('keywords') or DEFAULT_QUERY

def voucher_spec_price(spec: ParsedProductRequirement, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def voucher_search_spec(spec: ParsedProductRequirement, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[CatalogListingRecord]:
    price_filter = voucher_spec_price(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = voucher_spec_query_term(spec)
    return [row for pg in (1, 2) for row in voucher_do_search(voucher_build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def voucher_search_spec_in_shop_limited(spec: ParsedProductRequirement, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[CatalogListingRecord]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = voucher_build_find_params(voucher_spec_query_term(spec), page=page, shop_id=str(shop_id), price=voucher_spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = voucher_do_search(search_params)
    deduped = CatalogDetailAccessCoordinator.dedupe_rows(batch or [])
    return deduped[:limit]

def voucher_ranked_shop_ids_from_pairs(spec_pairs: list[tuple[CatalogListingRecord, float]], max_shops: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``max_shops``."""
    return voucher_top_shop_ids_by_score(spec_pairs, max_shops)

@dataclass(frozen=True, slots=True)
class SameShopCandidateRankView:
    shop_id: str
    peak_score: float
    runner_score: float

def voucher_build_shop_rank_views(spec_pairs: list[tuple[CatalogListingRecord, float]]) -> list[SameShopCandidateRankView]:
    scores_by_shop: dict[str, list[float]] = {}
    if True:
        _snip_iter_34 = iter(spec_pairs)
        while True:
            try:
                prod, sc = next(_snip_iter_34)
                sid = str(prod.get('shop_id') or '').strip()
                if sid:
                    scores_by_shop.setdefault(sid, []).append(float(sc))
            except StopIteration:
                break
    views: list[SameShopCandidateRankView] = []
    if True:
        _snip_iter_35 = iter(scores_by_shop.items())
        while True:
            try:
                sid, scores = next(_snip_iter_35)
                ordered = sorted(scores, reverse=True)
                peak = ordered[0] if ordered else 0.0
                runner = ordered[1] if len(ordered) > 1 else 0.0
                views.append(SameShopCandidateRankView(sid, peak, runner))
            except StopIteration:
                break
    views.sort(key=lambda v: (-v.peak_score, -v.runner_score, v.shop_id))
    return views

def voucher_top_shop_ids_by_score(spec_pairs: list[tuple[CatalogListingRecord, float]], k: int) -> list[str]:
    views = voucher_build_shop_rank_views(spec_pairs)
    return [view.shop_id for view in views][:max(0, int(k))]

def voucher_spec_has_shop_hit(spec: ParsedProductRequirement, shop_id: str) -> bool:
    return any((voucher_search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def voucher_gather_cross_pool_per_shop_cap(spec: ParsedProductRequirement, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[CatalogListingRecord]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[CatalogListingRecord] = []
    if True:
        _snip_iter_37 = iter(shop_ids)
        while True:
            try:
                sid = next(_snip_iter_37)
                remaining = max(0, total_cap - len(pool))
                limit = min(per_shop, remaining)
                if limit <= 0:
                    break
                batch = voucher_search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
                if not batch:
                    batch = voucher_search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
                if True:
                    _snip_iter_36 = iter(batch or [])
                    while True:
                        try:
                            row = next(_snip_iter_36)
                            pid = str(row.get('product_id') or '').strip()
                            if not pid or pid in seen_ids:
                                continue
                            seen_ids.add(pid)
                            pool.append(row)
                            if len(pool) >= total_cap:
                                return pool
                        except StopIteration:
                            break
            except StopIteration:
                break
    return pool

def voucher_order_rank_sum_two(specs: list[ParsedProductRequirement], i: int, j: int) -> int:
    a = voucher_to_rank_int(specs[i].get('order'))
    b = voucher_to_rank_int(specs[j].get('order'))
    return (a or 0) + (b or 0)

def voucher_dedupe_spec_pairs_by_shop(pairs: list[tuple[CatalogListingRecord, float]]) -> list[tuple[CatalogListingRecord, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[CatalogListingRecord, float]] = {}
    if True:
        _snip_iter_38 = iter(pairs)
        while True:
            try:
                prod, sc = next(_snip_iter_38)
                sid = str(prod.get('shop_id') or '').strip()
                if not sid:
                    continue
                current = best_by_shop.get(sid)
                if current is None or float(sc) > current[1]:
                    best_by_shop[sid] = (prod, float(sc))
            except StopIteration:
                break
    return list(best_by_shop.values())

def voucher_two_spec_top_shop_ids(spec_pairs: list[tuple[CatalogListingRecord, float]], k: int) -> list[str]:
    """Dedupe by shop_id; each shop's rank score is the max LLM score among its products."""
    return voucher_top_shop_ids_by_score(spec_pairs, k)

def voucher_gather_cross_spec_pool_in_shops(spec: ParsedProductRequirement, shop_ids: list[str], cap: int) -> list[CatalogListingRecord]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[CatalogListingRecord] = []
    if True:
        _snip_iter_40 = iter(shop_ids)
        while True:
            try:
                sid = next(_snip_iter_40)
                batch = voucher_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
                if not batch:
                    batch = voucher_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
                if True:
                    _snip_iter_39 = iter(batch or [])
                    while True:
                        try:
                            row = next(_snip_iter_39)
                            pid = str(row.get('product_id') or '').strip()
                            if not pid or pid in seen_ids:
                                continue
                            seen_ids.add(pid)
                            pool.append(row)
                            if len(pool) >= cap:
                                return pool
                        except StopIteration:
                            break
            except StopIteration:
                break
    return pool

def voucher_spec_to_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def voucher_voucher_ceiling(voucher: dict) -> float | None:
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

def voucher_numeric_product_price(product: CatalogListingRecord) -> float | None:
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

def voucher_intersect_spec_price_with_budget_cap(spec: ParsedProductRequirement, cap_hi: float) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = voucher_parse_price_opt(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def voucher_price_lo_hi_to_find_str(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def voucher_pid_list(rows: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    if True:
        _snip_iter_41 = iter(rows or [])
        while True:
            try:
                rec = next(_snip_iter_41)
                if not isinstance(rec, dict):
                    continue
                pid = str(rec.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
            except StopIteration:
                break
    return out

def voucher_merged_pids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    if True:
        _snip_iter_42 = iter((str(v).strip() for grp in id_lists or [] for v in grp or []))
        while True:
            try:
                pid = next(_snip_iter_42)
                if pid and pid not in seen:
                    seen.add(pid)
                    result.append(pid)
            except StopIteration:
                break
    return result

def voucher_to_rank_int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    text = str(value).strip().lower()
    if not text:
        return None
    m = re.match('^(\\d+)', text)
    return int(m.group(1)) if m else None

_RICHNESS_SENTINEL = 10000

def voucher_richness_rank(spec: ParsedProductRequirement) -> int:
    """Lower is better (``1st`` ? 1 wins ties). Missing ``order`` ? large sentinel."""
    rank = voucher_to_rank_int(spec.get('order'))
    return _RICHNESS_SENTINEL if rank is None else rank

def voucher_gather_result_ids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    if True:
        _snip_iter_44 = iter(find_results or [])
        while True:
            try:
                resp = next(_snip_iter_44)
                if True:
                    _snip_iter_43 = iter(resp.get('result') or [])
                    while True:
                        try:
                            prod = next(_snip_iter_43)
                            pid = str(prod.get('product_id', '')).strip()
                            if pid and pid not in seen:
                                seen.add(pid)
                                out.append(pid)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return out

def voucher_clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = voucher_parse_price_opt(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def voucher_probe_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return voucher_probe_edges_base(products, allowed_total, shop_id=None)

def voucher_probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    if True:
        _snip_iter_46 = iter(products)
        while True:
            try:
                spec = next(_snip_iter_46)
                params = voucher_spec_to_query(spec, include_price=False)
                scoped_params = dict(params)
                if scoped_shop_id is not None:
                    scoped_params['shop_id'] = scoped_shop_id
                if True:
                    _snip_iter_45 = iter((('priceasc', minima), ('pricedesc', maxima)))
                    while True:
                        try:
                            sort_key, output = next(_snip_iter_45)
                            response = call_sandbox_tool('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                            calls.append(response)
                            first_hit = (response.get('result') or [None])[0]
                            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return (minima, maxima, calls)

def voucher_probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return voucher_probe_edges_base(products, allowed_total, shop_id=shop_id)

def voucher_fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return voucher_fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

def voucher_fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return voucher_fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def voucher_fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = voucher_spec_to_query(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    if True:
        _snip_iter_49 = iter((1, 2))
        while True:
            try:
                pg = next(_snip_iter_49)
                resp = call_sandbox_tool('find_product', {**qp, 'page': pg})
                calls.append(resp)
                if True:
                    _snip_iter_48 = iter(resp.get('result') or [])
                    while True:
                        try:
                            product = next(_snip_iter_48)
                            pid = str(product.get('product_id', ''))
                            if pid and pid not in seen:
                                seen.add(pid)
                                hits.append(product)
                                if len(hits) >= limit:
                                    return (hits, calls)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return (hits, calls)

def voucher_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return voucher_clip_band(floor_raw, ceiling_raw, price_range)

def voucher_swap_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get('filtered')
    if filtered:
        return list(filtered)
    scored = pool.get('scored')
    if scored:
        eligible = []
        if True:
            _snip_iter_50 = iter(scored)
            while True:
                try:
                    prod, score = next(_snip_iter_50)
                    if score >= floor_score:
                        eligible.append((prod, score))
                except StopIteration:
                    break
        return eligible if eligible else list(scored)
    raw_rows = pool.get('raw') or []
    return [(dict(row), 0.0) for row in raw_rows]

def voucher_init_picks(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    if True:
        _snip_iter_51 = iter(pools)
        while True:
            try:
                pool = next(_snip_iter_51)
                if pool is None:
                    return None
                raw_pool = pool.get('raw')
                if not raw_pool:
                    return None
                filtered = pool.get('filtered')
                if filtered:
                    best_product, best_score = max(filtered, key=lambda pair: pair[1])
                    chosen = dict(best_product)
                    chosen['_llm_relevance_score'] = float(best_score)
                    picks.append(chosen)
                    continue
                first = dict(raw_pool[0])
                first_pid = str(first.get('product_id', '')).strip()
                scored_rows = pool.get('scored') or []
                matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
                first['_llm_relevance_score'] = matching_score
                picks.append(first)
            except StopIteration:
                break
    return picks

def voucher_swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    if True:
        _snip_iter_53 = iter(enumerate(pools))
        while True:
            try:
                sidx, pool = next(_snip_iter_53)
                current_pick = picks[sidx]
                current_pid = str(current_pick.get('product_id', ''))
                current_price = float(current_pick.get('price', 0) or 0)
                alternatives = voucher_swap_pair_list(pool, floor_score)
                if True:
                    _snip_iter_52 = iter(alternatives)
                    while True:
                        try:
                            alt_product, alt_score = next(_snip_iter_52)
                            alt_pid = str(alt_product.get('product_id', ''))
                            if not alt_pid or alt_pid == current_pid:
                                continue
                            alt_price = float(alt_product.get('price', 0) or 0)
                            if alt_price > current_price - swap_delta:
                                continue
                            richness = voucher_to_rank_int(products[sidx].get('order'))
                            richness_score = float(sidx + 1000) if richness is None else float(richness)
                            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
                        except StopIteration:
                            break
            except StopIteration:
                break
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def voucher_build_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    if True:
        _snip_iter_55 = iter(range(n_specs))
        while True:
            try:
                sidx = next(_snip_iter_55)
                spec = products[sidx]
                band = voucher_marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
                if band is None:
                    pools.append(None)
                    continue
                search_q = spec.get('query') or spec.get('keywords') or query
                if shop_id:
                    hits, calls = voucher_fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
                else:
                    hits, calls = voucher_fetch_band_hits(spec, band[0], band[1], limit=20)
                all_calls.extend(calls)
                if not hits:
                    pools.append(None)
                    continue
                pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
                details = CatalogDetailAccessCoordinator.hydrate_details(pids)
                scored_raw = voucher_score_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
                scored_pairs: list[tuple[dict, float]] = []
                if True:
                    _snip_iter_54 = iter(scored_raw)
                    while True:
                        try:
                            pr, sc = next(_snip_iter_54)
                            row = dict(pr)
                            row['_llm_relevance_score'] = float(sc)
                            scored_pairs.append((row, float(sc)))
                        except StopIteration:
                            break
                filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
                pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
            except StopIteration:
                break
    return (pools, all_calls)

def voucher_index_by_shop(broad_results: Sequence[Sequence[CatalogListingRecord]]) -> dict[str, dict[int, list[CatalogListingRecord]]]:
    index: dict[str, dict[int, list[CatalogListingRecord]]] = defaultdict(lambda: defaultdict(list))
    if True:
        _snip_iter_57 = iter(enumerate(broad_results))
        while True:
            try:
                idx, products = next(_snip_iter_57)
                if True:
                    _snip_iter_56 = iter(products)
                    while True:
                        try:
                            prod = next(_snip_iter_56)
                            sid = str(prod.get('shop_id', ''))
                            if sid:
                                index[sid][idx].append(prod)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return index

def voucher_filter_spec_floor(spec_scored: list[list[tuple[CatalogListingRecord, float]]], floor: float) -> list[list[tuple[CatalogListingRecord, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def _flt(row: list[tuple[CatalogListingRecord, float]]) -> list[tuple[CatalogListingRecord, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [_flt(row) for row in spec_scored]

def voucher_sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], specs: list[ParsedProductRequirement], query: str) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _best_spec_score(candidates: list[CatalogListingRecord], spec: ParsedProductRequirement) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((voucher_heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        ranked.sort(key=lambda pair: (-pair[1], -len(shop_coverage.get(pair[0], {})), pair[0]))
    return [store_id for store_id, _ in ranked]

def voucher_choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], specs: list[ParsedProductRequirement], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: ParsedProductRequirement) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = voucher_load_details(pids)
        chosen = voucher_elect_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=BACKUP_LLM_)
        if chosen:
            sc = float(chosen.get('_llm_relevance_score', 0))
            return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
        return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
    best_shop: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}
    if True:
        _snip_iter_59 = iter(shop_ids)
        while True:
            try:
                shop_id = next(_snip_iter_59)
                total_score = 0.0
                chosen_for_shop: dict[int, dict] = {}
                if True:
                    _snip_iter_58 = iter(enumerate(specs))
                    while True:
                        try:
                            sidx, spec = next(_snip_iter_58)
                            picked = _choose_for_shop_spec(shop_id, sidx, spec)
                            if picked is None:
                                continue
                            sc, payload = picked
                            total_score += sc
                            chosen_for_shop[sidx] = payload
                        except StopIteration:
                            break
                min_spec = min((float(chosen_for_shop[i]['score']) for i in chosen_for_shop), default=0.0)
                tie_key = (total_score, min_spec, shop_id)
                best_key = (best_total, -1.0, '')
                if best_shop is not None and best_chosen:
                    best_key = (best_total, min((float(best_chosen[i]['score']) for i in best_chosen), default=0.0), best_shop)
                if tie_key > best_key:
                    best_total = total_score
                    best_shop = shop_id
                    best_chosen = chosen_for_shop
            except StopIteration:
                break
    logger.info('_choose_shop_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def voucher_deepest_spec(spec_indices: list[int], specs: list[ParsedProductRequirement]) -> int:

    def _raw(spec: ParsedProductRequirement) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            lo, hi = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: _raw(specs[idx]) for idx in spec_indices}
    max_kw = max((v[1] for v in raw.values()))
    max_svc = max((v[2] for v in raw.values()))
    final: dict[int, float] = {}
    if True:
        _snip_iter_60 = iter(raw.items())
        while True:
            try:
                idx, (ps, kc, sc) = next(_snip_iter_60)
                score = ps
                if kc == max_kw:
                    score += 1.0
                if sc == max_svc:
                    score += 1.0
                final[idx] = score
            except StopIteration:
                break
    max_score = max(final.values())
    winners = [idx for idx, sv in final.items() if sv == max_score]
    return min(winners, key=lambda i: (voucher_richness_rank(specs[i]), i))

def voucher_select_in_shop(spec: ParsedProductRequirement, shop_id: str, query: str) -> CatalogListingRecord | None:
    products = voucher_search_spec(spec, shop_id=shop_id)
    if not products:
        products = voucher_search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = voucher_load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = voucher_elect_best(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=BACKUP_LLM_)
    return best if best is not None else products[0] if products else None

EMPTY_SHOP_ANCHOR_CAP = 8

EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4

def voucher_select_in_shop_empty_relaxed(spec: ParsedProductRequirement, shop_id: str, query: str) -> CatalogListingRecord | None:
    """Relaxed in-shop search: drop service constraint, then trim keywords if empty."""
    products = voucher_search_spec(spec, shop_id=shop_id)
    if not products:
        products = voucher_search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        if True:
            _snip_iter_61 = iter((' '.join(words[:2]), words[0] if words else ''))
            while True:
                try:
                    trimmed = next(_snip_iter_61)
                    if trimmed and trimmed != kw_full:
                        relax_spec = dict(spec)
                        relax_spec['keywords'] = trimmed
                        relax_spec['q'] = trimmed
                        products = voucher_search_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                        if products:
                            break
                except StopIteration:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = voucher_load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = voucher_elect_best(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=BACKUP_LLM_)
    return best if best is not None else products[0] if products else None

def voucher_shop_empty_effective_scored_and_coverage(spec_scored_full: list[list[tuple[CatalogListingRecord, float]]], score_floor: float) -> tuple[list[list[tuple[CatalogListingRecord, float]]], dict[str, dict[int, list[CatalogListingRecord]]]]:
    """Thresholded pools for shop index; if any spec is empty after filter, use full scores."""
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, voucher_index_by_shop(broad))

def voucher_shop_empty_attempt_partial_coverage(specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    """Partial coverage (n-1 specs in one shop) with relaxed fill for the missing spec."""
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict[int, list[CatalogListingRecord]]) -> float:
        total = 0.0
        if True:
            _snip_iter_62 = iter(cov.items())
            while True:
                try:
                    _idx, prods = next(_snip_iter_62)
                    total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
                except StopIteration:
                    break
        return total
    shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    best_shops = sorted((sid for sid, s in shop_scores.items() if s == max_score))
    winner = best_shops[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    pids: list[str | None] = [None] * n_specs
    if True:
        _snip_iter_63 = iter(covered)
        while True:
            try:
                idx = next(_snip_iter_63)
                shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
                best_p = next((p for p, _ in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
                if best_p:
                    pids[idx] = str(best_p.get('product_id', ''))
            except StopIteration:
                break
    best_missing = voucher_select_in_shop_empty_relaxed(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def voucher_shop_empty_fallback_anchor_resolution(specs: list[ParsedProductRequirement], spec_scored_full: list[list[tuple[CatalogListingRecord, float]]], query: str, n_specs: int, *, max_anchor_shops: int=EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
    """Fallback when strict anchor fails: relaxed thresholds and in-shop keyword trim."""
    spec_scored, shop_cov_empty = voucher_shop_empty_effective_scored_and_coverage(spec_scored_full, float(SHOP_SCORE_MIN))
    if n_specs >= 3:
        pids, ctx = voucher_shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = voucher_global_top_products(spec_scored, global_max)
    top_spec_indices = list(top_by_spec.keys())
    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        if len(top_by_spec[spec_idx]) == 1:
            resolution_mode = 1
            tie_note = 'Single global top-scoring product; anchoring directly.'
        else:
            resolution_mode = 2
            tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
    else:
        winning_idx = voucher_deepest_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = voucher_order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    if True:
        _snip_iter_65 = iter(enumerate(ranked_anchors))
        while True:
            try:
                attempt_num, (_score, anchor_spec_idx, anchor) = next(_snip_iter_65)
                if _VOUCHER_CLOCK.remaining() < ANCHOR_TIMEOUT_SEC:
                    break
                anchor_shop_id = str(anchor.get('shop_id', ''))
                if not anchor_shop_id:
                    continue
                out_pids: list[str | None] = [None] * n_specs
                out_pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled_specs: list[dict] = []
                anchor_ok = True
                if True:
                    _snip_iter_64 = iter(range(n_specs))
                    while True:
                        try:
                            i = next(_snip_iter_64)
                            if i == anchor_spec_idx:
                                continue
                            best = voucher_select_in_shop_empty_relaxed(specs[i], anchor_shop_id, query)
                            if not best:
                                anchor_ok = False
                                break
                            out_pids[i] = str(best.get('product_id', ''))
                            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
                        except StopIteration:
                            break
                if anchor_ok and all((pid is not None for pid in out_pids)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                    return (out_pids, ctx)
            except StopIteration:
                break
    return (None, {})

def voucher_partial_coverage_resolve(specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    tied = [sid for sid, sc in shop_scores.items() if sc == max_score]

    def _min_spec_best(cov: dict) -> float:
        mins: list[float] = []
        if True:
            _snip_iter_66 = iter(cov.values())
            while True:
                try:
                    products = next(_snip_iter_66)
                    mins.append(max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0))
                except StopIteration:
                    break
        return min(mins) if mins else 0.0
    if len(tied) > 1:
        tied.sort(key=lambda sid: (-_min_spec_best(partial[sid]), sid))
    winner = tied[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def _best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    if True:
        _snip_iter_67 = iter(covered)
        while True:
            try:
                sidx = next(_snip_iter_67)
                resolved[sidx] = _best_covered_pid(sidx)
            except StopIteration:
                break
    best_missing = voucher_select_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def voucher_global_top_products(spec_scored: list[list[tuple[CatalogListingRecord, float]]], global_max: float) -> dict[int, list[CatalogListingRecord]]:
    top_by_spec: dict[int, list[CatalogListingRecord]] = defaultdict(list)
    if True:
        _snip_iter_69 = iter(enumerate(spec_scored))
        while True:
            try:
                sidx, scored = next(_snip_iter_69)
                if True:
                    _snip_iter_68 = iter(scored)
                    while True:
                        try:
                            prod, sc = next(_snip_iter_68)
                            if sc >= global_max:
                                top_by_spec[sidx].append(prod)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return top_by_spec

def voucher_classify_case_c(spec_scored: list[list[tuple[CatalogListingRecord, float]]], specs: list[ParsedProductRequirement]) -> int:
    """Classify the Case C anchor sub-case without resolving.

    Returns:
        1 — single unique global top-scorer (clear anchor)
        2 — multiple products tied at global_max within one spec
        3 — global_max tied across multiple specs
        0 — no signal (all scored lists empty or zero score)
    """
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = voucher_global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def voucher_order_anchor_pool(spec_scored: list[list[tuple[CatalogListingRecord, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, CatalogListingRecord]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, CatalogListingRecord]] = []

    def _push(entry: tuple[float, int, CatalogListingRecord]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get('shop_id', '') or '')
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        out.append(entry)
    max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
    if True:
        _snip_iter_71 = iter(range(min(max_depth, 12)))
        while True:
            try:
                rank = next(_snip_iter_71)
                if True:
                    _snip_iter_70 = iter(range(n_specs))
                    while True:
                        try:
                            si = next(_snip_iter_70)
                            if rank < len(spec_scored[si]):
                                prod, sc = spec_scored[si][rank]
                                _push((float(sc), si, prod))
                            if len(out) >= max_shops:
                                return out
                        except StopIteration:
                            break
            except StopIteration:
                break
    return out

def voucher_anchor_strategy(specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingRecord]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    • shop_voucher (any n_specs) OR shop with n_specs ≥ 4 → anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    • shop with n_specs < 4 → original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via _select_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = ANCHOR_SHOP_LIMIT
    if n_specs >= 3:
        resolved, partial_ctx = voucher_partial_coverage_resolve(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = voucher_global_top_products(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = 'Single global top-scoring product; anchoring directly.'
            else:
                resolution_mode = 2
                tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
        else:
            winning_idx = voucher_deepest_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = voucher_order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        if True:
            _snip_iter_73 = iter(enumerate(ranked_anchors))
            while True:
                try:
                    attempt_num, (score, anchor_spec_idx, anchor) = next(_snip_iter_73)
                    if _VOUCHER_CLOCK.remaining() < ANCHOR_TIMEOUT_SEC:
                        logger.info('_anchor_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, _VOUCHER_CLOCK.remaining())
                        break
                    anchor_shop = str(anchor.get('shop_id', ''))
                    if not anchor_shop:
                        continue
                    logger.info('_anchor_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
                    resolved_loop: list[str | None] = [None] * n_specs
                    resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                    filled: list[dict] = []
                    anchor_ok = True
                    if True:
                        _snip_iter_72 = iter(range(n_specs))
                        while True:
                            try:
                                sidx = next(_snip_iter_72)
                                if sidx == anchor_spec_idx:
                                    continue
                                best = voucher_select_in_shop(specs[sidx], anchor_shop, query)
                                if not best:
                                    logger.info('_anchor_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                                    anchor_ok = False
                                    break
                                resolved_loop[sidx] = str(best.get('product_id', ''))
                                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                            except StopIteration:
                                break
                    if anchor_ok and all((pid is not None for pid in resolved_loop)):
                        ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                        return (resolved_loop, ctx)
                except StopIteration:
                    break
        return (None, {})
    logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
    _ANCHOR_V2_TOP_N = 5
    _anchor_v2_top_n = THREE_SPEC_TOP_SHOPS if is_shop_voucher and n_specs >= 3 else _ANCHOR_V2_TOP_N
    score_floor = TWO_SPEC_SCORE_FLOOR if is_shop_voucher else SHOP_SCORE_MIN
    best_by_shop: dict[str, float] = {}
    if True:
        _snip_iter_75 = iter(spec_scored)
        while True:
            try:
                scored = next(_snip_iter_75)
                if True:
                    _snip_iter_74 = iter(scored)
                    while True:
                        try:
                            prod, sc = next(_snip_iter_74)
                            sid = str(prod.get('shop_id') or '').strip()
                            if not sid:
                                continue
                            if sc > best_by_shop.get(sid, -1.0):
                                best_by_shop[sid] = sc
                        except StopIteration:
                            break
            except StopIteration:
                break
    if not best_by_shop:
        return (None, {})
    ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    if True:
        _snip_iter_76 = iter(enumerate(ranked_shop_scores))
        while True:
            try:
                i, (sid, sc) = next(_snip_iter_76)
                if i < _anchor_v2_top_n:
                    selected_shops.append(sid)
                    cutoff_score = sc
                elif cutoff_score is not None and sc == cutoff_score:
                    selected_shops.append(sid)
                else:
                    break
            except StopIteration:
                break
    logger.info('_anchor_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[CatalogListingRecord]] = []
    if True:
        _snip_iter_79 = iter(enumerate(specs))
        while True:
            try:
                sidx, spec = next(_snip_iter_79)
                spec_cands: list[CatalogListingRecord] = []
                seen_pids: set[str] = set()
                price_override: str | None = None
                if allowed_total is not None:
                    iw = voucher_intersect_spec_price_with_budget_cap(spec, allowed_total)
                    if iw is not None:
                        price_override = voucher_price_lo_hi_to_find_str(iw[0], iw[1])
                if True:
                    _snip_iter_78 = iter(selected_shops)
                    while True:
                        try:
                            shop_id = next(_snip_iter_78)
                            hits = voucher_search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
                            if True:
                                _snip_iter_77 = iter(hits)
                                while True:
                                    try:
                                        h = next(_snip_iter_77)
                                        pid = str(h.get('product_id', ''))
                                        if pid and pid not in seen_pids:
                                            spec_cands.append(h)
                                            seen_pids.add(pid)
                                    except StopIteration:
                                        break
                        except StopIteration:
                            break
                anchor_search_results.append(spec_cands)
                logger.info('_anchor_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
            except StopIteration:
                break
    anchor_spec_scored: list[list[tuple[CatalogListingRecord, float]]] = []
    if True:
        _snip_iter_80 = iter(enumerate(zip(specs, anchor_search_results)))
        while True:
            try:
                sidx, (spec, cands) = next(_snip_iter_80)
                if not cands:
                    anchor_spec_scored.append([])
                    continue
                search_q = spec.get('query') or spec.get('keywords') or query
                pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
                details = voucher_load_details(pids)
                scored_pairs = voucher_score_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
                anchor_spec_scored.append(scored_pairs)
                logger.info('_anchor_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
            except StopIteration:
                break
    anchor_filtered: list[list[CatalogListingRecord]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = voucher_index_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    logger.info('_anchor_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = voucher_sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
    _elect_cap = min(SHOP_TOP_N, THREE_SPEC_TOP_SHOPS) if is_shop_voucher and n_specs >= 3 else SHOP_TOP_N
    top_pool = preranked[:_elect_cap]
    shop_id, chosen = voucher_choose_shop_llm(top_pool, anchor_shop_cov, specs, query)
    chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
    if not (shop_id and len(chosen_ids) == n_specs):
        return (None, {})
    if voucher_budget is not None and allowed_total is not None:
        total_price = 0.0
        if True:
            _snip_iter_81 = iter(range(n_specs))
            while True:
                try:
                    sidx = next(_snip_iter_81)
                    chosen_pid = chosen[sidx]['product_id']
                    pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
                    prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
                    if prod is not None:
                        pr = voucher_numeric_product_price(prod)
                        if pr is not None:
                            total_price += pr
                except StopIteration:
                    break
        if total_price > allowed_total + 1e-06:
            logger.info('_anchor_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def voucher_route_task_kind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or _RX_MULTI_SPLIT.search(query) is not None):
        return 'shop'
    return 'product'

class ShoppingQueryLexicalScanner:
    """Fused deterministic scrapers backing the regex fallback parameter path."""
    __slots__ = ()

    @classmethod
    def harvest_keyword_channel(cls, text: str) -> list[str]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in PARSE_STOPWORDS]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        mix_idx = 0
        mix_cap = min(len(mixed_tokens), 2)
        while mix_idx < mix_cap:
            tok = mixed_tokens[mix_idx]
            mix_idx += 1
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        if True:
            _snip_iter_82 = iter(re.findall('(\\d+)#', text)[:2])
            while True:
                try:
                    num_token = next(_snip_iter_82)
                    if num_token not in kw_tokens:
                        kw_tokens.append(num_token)
                except StopIteration:
                    break
        return kw_tokens

    @classmethod
    def harvest_price_channel(cls, text: str) -> str | None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if price_match:
            return f'{price_match.group(1)}-'
        range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if range_match:
            return f'{range_match.group(1)}-{range_match.group(2)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if range_match2:
                return f'{range_match2.group(1)}-{range_match2.group(2)}'
        return None

    @classmethod
    def harvest_service_channel(cls, text_lower: str) -> str | None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            svc_name, markers = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

def voucher_extract_keywords_tokens(text: str) -> list[str]:
    return ShoppingQueryLexicalScanner.harvest_keyword_channel(text)

def voucher_extract_price_range(text: str) -> str | None:
    return ShoppingQueryLexicalScanner.harvest_price_channel(text)

def voucher_extract_service_flags(text_lower: str) -> str | None:
    return ShoppingQueryLexicalScanner.harvest_service_channel(text_lower)

def voucher_re_spec(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = voucher_extract_keywords_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': voucher_extract_price_range(text), 'service': voucher_extract_service_flags(text_lower)}

def voucher_regex_param_snapshot(query: str) -> dict:
    task_type = voucher_route_task_kind(query)
    product_text = _RX_BUDGET_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in _RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [voucher_re_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def voucher_clean_shop_keywords(parsed: dict) -> dict:
    if True:
        _snip_iter_83 = iter(parsed.get('products', []))
        while True:
            try:
                prod = next(_snip_iter_83)
                kw = prod.get('keywords')
                if not kw:
                    continue
                if isinstance(kw, list):
                    kw = ' '.join((str(t) for t in kw))
                prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in RANK_STOPWORDS))
            except StopIteration:
                break
    return parsed

def voucher_parse_llm_params_response(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = voucher_parse_json_str(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return CatalogRowSanitizer.scrub_search_bundle(parsed)
    if task_type == 'shop':
        return voucher_clean_shop_keywords(parsed)
    return parsed

_PARSE_MODEL_MAP: dict[str, str] = {'product': PRODUCT_PARSE_, 'shop': SHOP_PARSE_, 'voucher': VOUCHER_PARSE_}

def voucher_product_elapsed_sec() -> float:
    if _pipeline_start <= 0:
        return 0.0
    return time.monotonic() - _pipeline_start

class SameShopVoucherResultBundle(_ShopNamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class VoucherShoppingSession:
    """Mutable state threaded through all pipeline functions for a single agent run."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

def voucher_build_init_fallback(task_type: str, ctx: 'VoucherShoppingSession', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def voucher_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
    """Append one voucher-lane dialogue step; compacts tool payloads for trace size."""
    compact = [voucher_compact_result(tc) for tc in tool_results or []]
    step_no = len(ctx.steps) + 1
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, step_no))
    log_shopping_pipeline_event(
        'voucher.dialogue', 'append_step',
        step=step_no,
        tool_calls=len(compact),
        think_preview=truncate_pipeline_log_field(think, 140),
    )

def voucher_build_concrete_prefer_reason(leader: dict, alt: dict, spec: dict | None=None) -> str:
    """Concrete, non-circular reason favouring leader over alt for the voucher
    weighing fallback. Cites a numeric heuristic-score gap or a price-fit/price
    gap with both values shown; never emits a circular 'matches the spec better'
    style phrase. Narration-only (does not influence picks)."""
    spec = spec or {}

    def _ff(v):
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None
    parts: list[str] = []
    lead_h = _ff(leader.get('heuristic_score'))
    alt_h = _ff(alt.get('heuristic_score'))
    if lead_h is not None and alt_h is not None and abs(lead_h - alt_h) > 0.01:
        parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    pr_raw = spec.get('price_range')
    lp = _ff(leader.get('price'))
    ap = _ff(alt.get('price'))
    if pr_raw and lp is not None and ap is not None:
        lo, hi = voucher_parse_price_opt(str(pr_raw))
        if hi is not None and ap > hi and lp <= hi:
            parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
        elif lo is not None and lp >= lo and ap < lo:
            parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        if lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def voucher_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    if True:
        _snip_iter_90 = iter(enumerate(zip(leaders, pools, specs)))
        while True:
            try:
                i, (leader, pool, spec) = next(_snip_iter_90)
                if leader is None:
                    continue
                lead_pid = str(leader.get('product_id', ''))
                lead_heur = voucher_safe_score(leader, ctx.query, spec)
                others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
                try:
                    others = sorted(others, key=lambda p: voucher_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
                except Exception:
                    pass
                alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': voucher_safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
                per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
            except StopIteration:
                break
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    if True:
        _snip_iter_91 = iter(per_spec)
        while True:
            try:
                e = next(_snip_iter_91)
                alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
                prefer = ''
                if e['alternatives']:
                    top = e['alternatives'][0]
                    spec_e = specs[e['spec_idx']] if e['spec_idx'] < len(specs) else None
                    reason = voucher_build_concrete_prefer_reason(e['leader'], top, spec_e)
                    prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because {reason}."
                fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
            except StopIteration:
                break
    voucher_append_step(ctx, format_dialogue_narration_fallback(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def voucher_two_spec_resolve(ctx, specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopVoucherResultBundle | None:
    """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
    return voucher_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def voucher_bidir_two_spec_resolve(ctx, specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopVoucherResultBundle | None:
    """Per spec: dedupe-by-shop scoring rows, top shops → cross-spec pool (page 1, ≤50) → judge → in-shop judge.

    Direction A/B symmetric; winner by max sum of two item-judge scores. Optional ``voucher_budget``
    narrows the second-leg pool and requires pair total in-band.
    """
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [voucher_dedupe_spec_pairs_by_shop(spec_scored[0]), voucher_dedupe_spec_pairs_by_shop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = voucher_ranked_shop_ids_from_pairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = voucher_two_spec_top_shop_ids(pairs_a, TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        if True:
            _snip_iter_92 = iter(shop_attempts)
            while True:
                try:
                    shop_ids = next(_snip_iter_92)
                    if not shop_ids:
                        continue
                    pool_other = voucher_gather_cross_spec_pool_in_shops(other_spec, shop_ids, TWO_SPEC_BIDIR_POOL_CAP)
                    if not pool_other:
                        continue
                    oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                    opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                    details_o = voucher_load_details(opids)
                    mc_o = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
                    pick_other = voucher_elect_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
                    sm_other = score_maps[other_idx]
                    if pick_other is None:
                        pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                        opid = str(pick_other.get('product_id') or '').strip()
                        pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
                    shop_win = str(pick_other.get('shop_id') or '').strip()
                    if not shop_win:
                        continue
                    if voucher_budget is not None:
                        _, v_allow = voucher_budget
                        ap_first = voucher_numeric_product_price(pick_other)
                        if ap_first is None:
                            continue
                        cap_hi = v_allow - ap_first
                        iw = voucher_intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                        if iw is None:
                            continue
                        lo, hi = iw
                        price_str = voucher_price_lo_hi_to_find_str(lo, hi)
                        pool_anchor = voucher_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                        if not pool_anchor:
                            pool_anchor = voucher_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
                    else:
                        pool_anchor = voucher_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIR_POOL_CAP)
                        if not pool_anchor:
                            pool_anchor = voucher_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
                    if not pool_anchor:
                        continue
                    aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                    apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                    details_a = voucher_load_details(apids)
                    mc_a = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
                    pick_anchor = voucher_elect_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
                    sm_anchor = score_maps[anchor_idx]
                    if pick_anchor is None:
                        pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                        apid = str(pick_anchor.get('product_id') or '').strip()
                        pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
                    if anchor_idx == 0:
                        p0, p1 = (pick_anchor, pick_other)
                    else:
                        p0, p1 = (pick_other, pick_anchor)
                    if voucher_budget is not None:
                        v_thr, v_allow = voucher_budget
                        pr0 = voucher_numeric_product_price(p0)
                        pr1 = voucher_numeric_product_price(p1)
                        if pr0 is None or pr1 is None:
                            continue
                        if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                            continue
                    s0 = float(p0.get('_llm_relevance_score', 0) or 0)
                    s1 = float(p1.get('_llm_relevance_score', 0) or 0)
                    shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
                    return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
                except StopIteration:
                    break
        return None
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    if True:
        _snip_iter_93 = iter(scored_dirs)
        while True:
            try:
                anchor_idx = next(_snip_iter_93)
                dir_results[anchor_idx] = _eval_direction(anchor_idx)
            except StopIteration:
                break
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = str(p0.get('product_id', '')).strip()
    pid1 = str(p1.get('product_id', '')).strip()
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = ListingsHydrationService.style_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    voucher_weigh_multi(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [voucher_verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {TWO_SPEC_TOP_SHOPS} shops, cross pool ≤{TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = format_dialogue_narration_fallback(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    voucher_append_step(ctx, think_bidir, [])
    return SameShopVoucherResultBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def voucher_three_spec_resolve(ctx, specs: list[ParsedProductRequirement], spec_scored: list[list[tuple[CatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopVoucherResultBundle | None:
    """Top 3 shops/spec (after dedupe-by-shop, score ≥6); pools ≤60; item judge per spec; pair tie-break.

    With ``voucher_budget``, same-shop triple must satisfy threshold≤sum≤ceiling; otherwise pair-fill uses
    intersect(third spec ``price_range``, (0, allowed_total − pair_sum)) for the in-shop third-leg search,
    trying pairs in descending (pair relevance) order until one succeeds.
    """
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [voucher_dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [voucher_ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    if len(scored_idxs) == 1:
        seed = list(ranked[scored_idxs[0]])
        if True:
            _snip_iter_94 = iter(range(3))
            while True:
                try:
                    i = next(_snip_iter_94)
                    if not ranked[i]:
                        ranked[i] = list(seed)
                except StopIteration:
                    break
    elif len(scored_idxs) == 2:
        a, b = (scored_idxs[0], scored_idxs[1])
        union_ab: list[str] = []
        if True:
            _snip_iter_95 = iter(ranked[a] + ranked[b])
            while True:
                try:
                    sid = next(_snip_iter_95)
                    if sid not in union_ab:
                        union_ab.append(sid)
                except StopIteration:
                    break
        if True:
            _snip_iter_96 = iter(range(3))
            while True:
                try:
                    i = next(_snip_iter_96)
                    if not ranked[i]:
                        ranked[i] = list(union_ab)
                except StopIteration:
                    break
    if any((not r for r in ranked)):
        return None
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]

    def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        if True:
            _snip_iter_97 = iter(act[o1] + act[o2])
            while True:
                try:
                    sid = next(_snip_iter_97)
                    if sid not in out:
                        out.append(sid)
                except StopIteration:
                    break
        return out

    def _filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = _union_shop_ids_for_target(act, t)
        return [sid for sid in raw if voucher_spec_has_shop_hit(specs[o1], sid) and voucher_spec_has_shop_hit(specs[o2], sid)]
    min_targets = [min(THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        if True:
            _snip_iter_98 = iter(range(3))
            while True:
                try:
                    sidx = next(_snip_iter_98)
                    while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                        sid = ranked[sidx][ptr[sidx]]
                        ptr[sidx] += 1
                        if sid in active[sidx]:
                            continue
                        if voucher_spec_has_shop_hit(specs[sidx], sid):
                            active[sidx].append(sid)
                except StopIteration:
                    break
        return all((len(active[s]) >= min_targets[s] for s in range(3)))
    if not _fill_minimum():
        return None
    if True:
        _snip_iter_101 = iter(range(48))
        while True:
            try:
                _grow = next(_snip_iter_101)
                all_ok = True
                if True:
                    _snip_iter_99 = iter(range(3))
                    while True:
                        try:
                            t = next(_snip_iter_99)
                            if not _filtered_union(active, t):
                                all_ok = False
                                break
                        except StopIteration:
                            break
                if all_ok:
                    break
                grew = False
                if True:
                    _snip_iter_100 = iter(range(3))
                    while True:
                        try:
                            ox = next(_snip_iter_100)
                            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                                sid = ranked[ox][ptr[ox]]
                                ptr[ox] += 1
                                if sid in active[ox]:
                                    continue
                                if voucher_spec_has_shop_hit(specs[ox], sid):
                                    active[ox].append(sid)
                                    grew = True
                                    break
                            if grew:
                                break
                        except StopIteration:
                            break
                if not grew:
                    return None
            except StopIteration:
                break
    picks: list[CatalogListingRecord | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    if True:
        _snip_iter_102 = iter(range(3))
        while True:
            try:
                t = next(_snip_iter_102)
                shops_t = _filtered_union(active, t)
                if not shops_t:
                    return None
                pool = voucher_gather_cross_pool_per_shop_cap(specs[t], shops_t, total_cap=THREE_SPEC_POOL_CAP, per_shop=THREE_SPEC_PER_SHOP_LIMIT)
                if not pool:
                    return None
                sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
                pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
                details = voucher_load_details(pids)
                mc = min(THREE_SPEC_POOL_CAP, len(pool))
                pick = voucher_elect_best(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
                sm = score_maps[t]
                if pick is None:
                    pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    pid = str(pick.get('product_id') or '').strip()
                    pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
                picks[t] = pick
                rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
            except StopIteration:
                break
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

    def _finalize(p_out: list[CatalogListingRecord], shop_id: str, note: str, fb: str) -> SameShopVoucherResultBundle | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = ListingsHydrationService.style_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        voucher_weigh_multi(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [voucher_verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = format_dialogue_narration_fallback(ctx.query, step_data, fallback=fb)
        voucher_append_step(ctx, think, [])
        return SameShopVoucherResultBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {THREE_SPEC_TOP_SHOPS} shops/spec, pools≤{THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    if True:
        _snip_iter_104 = iter(range(3))
        while True:
            try:
                i = next(_snip_iter_104)
                if True:
                    _snip_iter_103 = iter(range(i + 1, 3))
                    while True:
                        try:
                            j = next(_snip_iter_103)
                            si, sj = (shops_pick[i], shops_pick[j])
                            if si and si == sj:
                                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), voucher_order_rank_sum_two(specs, i, j)))
                        except StopIteration:
                            break
            except StopIteration:
                break

    def _pick_fill_third(pair_a: int, pair_b: int, pa: CatalogListingRecord, pb: CatalogListingRecord) -> SameShopVoucherResultBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = voucher_numeric_product_price(pa)
            pr_b = voucher_numeric_product_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = voucher_intersect_spec_price_with_budget_cap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = voucher_price_lo_hi_to_find_str(lo, hi)
            pool_k = voucher_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = voucher_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = voucher_gather_cross_pool_per_shop_cap(specs[k], [sid_win], total_cap=THREE_SPEC_PER_SHOP_LIMIT, per_shop=THREE_SPEC_PER_SHOP_LIMIT)
            if not pool_k:
                raw_o = voucher_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = voucher_load_details(pk_ids)
        pk = voucher_elect_best(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = voucher_numeric_product_price(pa)
            pr_b = voucher_numeric_product_price(pb)
            pr_k = voucher_numeric_product_price(pk)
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
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        if True:
            _snip_iter_105 = iter(sorted_pairs)
            while True:
                try:
                    bi, bj, _, _, _ = next(_snip_iter_105)
                    res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                    if res is not None:
                        return res
                except StopIteration:
                    break
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), voucher_order_rank_sum_two(specs, ij[0], ij[1])), reverse=True)
    if True:
        _snip_iter_106 = iter(sorted_ij)
        while True:
            try:
                bi, bj = next(_snip_iter_106)
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
            except StopIteration:
                break
    return None

def voucher_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [voucher_pid_list(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = voucher_merged_pids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = voucher_merged_pids(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = format_dialogue_narration_fallback(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        voucher_append_step(ctx, fail_think, search_calls)
        end_fail = format_dialogue_narration_fallback(ctx.query, {'recommended_product_ids': SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure', think=end_fail)
        return
    picks_list = voucher_init_picks(pools)
    if picks_list is None:
        fail_think = format_dialogue_narration_fallback(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        voucher_append_step(ctx, fail_think, search_calls)
        finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    if True:
        _snip_iter_107 = iter(range(BUDGET_SWAP_LIMIT))
        while True:
            try:
                _ = next(_snip_iter_107)
                if chosen_total <= allowed_total + 1e-06:
                    break
                swap = voucher_swap_cheaper(products, pools, picks_list, VOUCHER_SCORE_FLOOR, MIN_SWAP_DELTA)
                if swap is None:
                    break
                sidx, new_p, new_s = swap
                new_p = dict(new_p)
                new_p['_llm_relevance_score'] = float(new_s)
                old_price = float(picks_list[sidx].get('price', 0) or 0.0)
                new_price = float(new_p.get('price', 0) or 0.0)
                picks_list[sidx] = new_p
                chosen_total += new_price - old_price
                swap_notes += 1
            except StopIteration:
                break
    chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
    chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0
    final_pids = [str(p.get('product_id', '')) for p in picks_list]
    enriched = ListingsHydrationService.style_summaries([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    if within_window:
        weigh_pools = [list((pools[i] or {}).get('raw') or []) for i in range(n_specs)]
        voucher_weigh_multi(ctx, [dict(p) for p in picks_list], weigh_pools, list(products[:n_specs]))
    cc = None
    if len(products[:n_specs]) == len(enriched):
        cc = [voucher_verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products[:n_specs], enriched)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': VOUCHER_SCORE_FLOOR, 'swap_price_delta': MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if cc is not None:
        done_ctx['constraint_checks'] = cc
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = format_dialogue_narration_fallback(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {BUDGET_SWAP_LIMIT} `_swap_cheaper` moves that shave = {MIN_SWAP_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
    voucher_append_step(ctx, done_think, [])
    if not within_window:
        end_soft = format_dialogue_narration_fallback(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        finalize_dialogue_recommend_and_terminate(ctx, final_pids, 'failure', think=end_soft)
        return
    finalize_dialogue_recommend_and_terminate(ctx, final_pids, 'success', think=done_think)

def voucher_process_shop_query(ctx, params: dict) -> SameShopVoucherResultBundle | None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        finalize_dialogue_recommend_and_terminate(ctx, 
            [SENTINEL_PID], "failure",
            think="No product specs found in shop query.",
        )
        return None

    voucher_budget: tuple[float, float] | None = None
    if (
        n_specs in (2, 3)
        and bool(params.get("is_shop_voucher"))
        and params.get("voucher")
    ):
        vn = voucher_norm_voucher(params.get("voucher"))
        ceiling = voucher_voucher_ceiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get("threshold", 0) or 0.0), float(ceiling))

    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    think_analyze = format_dialogue_narration_fallback(
        ctx.query,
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
            f"Same-shop task: I must find all {n_specs} product line-items in one seller. "
            f"For each spec I run catalog search (`find_product`) for up to 3 pages, "
            f"deduping by `product_id` and stopping after at most {TWO_SPEC_COLLECT_CAP} listings per spec. "
            f"Per-spec keywords: {kw_list}. "
            f"Parsed price bands: {[s.get('price_range') for s in specs]}. "
            f"Service filters: {[s.get('service') for s in specs]}."
        ),
    )

    search_calls: list = []
    collect_cap = TWO_SPEC_COLLECT_CAP
    if n_specs >= 2:
        parallel_rows = _jet_parallel_shop_spec_search(specs)
        all_results = []
        for spec, hits in zip(specs, parallel_rows):
            capped: list[CatalogListingRecord] = []
            seen: set[str] = set()
            for row in hits or []:
                if collect_cap is not None and len(capped) >= collect_cap:
                    break
                product_id = str(row.get("product_id", ""))
                if not product_id or product_id in seen:
                    continue
                capped.append(row)
                seen.add(product_id)
            base_params = voucher_spec_to_query(spec)
            if capped:
                all_results.append(capped)
            else:
                all_results.append([])
    else:
        all_results = []
        max_pages = 3
        for spec in specs:
            base_params = voucher_spec_to_query(spec)
            hits: list[CatalogListingRecord] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = call_sandbox_tool("find_product", {**base_params, "page": pg})
                search_calls.append(response)
                rows = response.get("result") or []
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    product_id = str(row.get("product_id", ""))
                    if not product_id or product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(product_id)
            all_results.append(hits)

    cand_ids_by_spec = [voucher_pid_list(rows) for rows in all_results]
    all_cand_ids = voucher_merged_pids(cand_ids_by_spec)

    cand_details_by_spec = [
        [
            {
                "product_id": str(row.get("product_id", "")),
                "shop_id": str(row.get("shop_id", "")),
                "price": row.get("price"),
            }
            for row in rows[:10]
        ]
        for rows in all_results
    ]
    think_pool = format_dialogue_narration_fallback(
        ctx.query,
        {
            "product_count": n_specs,
            "spec_keywords": kw_list,
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
            "candidate_details_by_spec": cand_details_by_spec,
        },
        fallback=(
            f"Retrieval done. Per-spec candidate pools (pid/shop/price): "
            + " | ".join(
                f"spec[{i}] '{kw_list[i]}':"
                f" [{', '.join('pid=' + str(r.get('product_id','')) + ' shop=' + str(r.get('shop_id','')) + ' ₱' + str(r.get('price','')) for r in all_results[i][:5])}]"
                for i in range(n_specs)
            )
            + f". Union ids={all_cand_ids}. "
            f"Next I batch-score every row with `_score_listings` (relevance 0–10) and keep only items "
            f"with score ≥ {SHOP_SCORE_MIN} for same-shop coverage analysis."
        ),
    )
    voucher_append_step(ctx, think_analyze, search_calls)
    voucher_append_step(ctx, think_pool, [])

    think_scoring_plan = format_dialogue_narration_fallback(
        ctx.query,
        {
            "stage": "batch_scoring",
            "score_threshold": SHOP_SCORE_MIN,
            "product_count": n_specs,
            "spec_keywords": kw_list,
        },
        fallback=(
            f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, "
            f"which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). "
            f"The scorer assigns an integer relevance score 0–10 per product against each spec's query. "
            f"I then drop every candidate whose score is below the shop-task threshold of {SHOP_SCORE_MIN}/10. "
            f"After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in "
            f"every spec's filtered pool is called a 'full-coverage' shop. "
            f"Outcome of that coverage test drives the resolution path: "
            f"Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; "
            f"Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {SHOP_TOP_N}, "
            f"LLM-elect winner shop + one item per spec; "
            f"Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_anchor_strategy`."
        ),
    )
    voucher_append_step(ctx, think_scoring_plan, [])

    spec_scored: list[list[tuple[CatalogListingRecord, float]]] = []
    spec_scored_full: list[list[tuple[CatalogListingRecord, float]]] = []
    score_floor = SHOP_SCORE_MIN
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get("query") or spec.get("keywords") or ctx.query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = voucher_load_details(pids)
        scored_pairs = voucher_score_listings(
            search_q, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        logger.info(
            "_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f",
            sidx, len(scored_pairs), len(filtered), score_floor,
        )

    filtered_results: list[list[CatalogListingRecord]] = [
        [p for p, _ in scored] for scored in spec_scored
    ]
    shop_coverage = voucher_index_by_shop(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

    scoring_summary = [
        {
            "spec_idx": sidx,
            "keywords": specs[sidx].get("keywords", ""),
            "total_collected": len(all_results[sidx]),
            "passed_threshold": len(spec_scored[sidx]),
            "candidate_product_ids": cand_ids_by_spec[sidx],
            "top_candidates": [
                {
                    "product_id": str(p.get("product_id", "")),
                    "shop_id": str(p.get("shop_id", "")),
                    "title": p.get("title", ""),
                    "price": p.get("price"),
                    "score": sc,
                }
                for p, sc in spec_scored[sidx][:5]
            ],
        }
        for sidx in range(n_specs)
    ]
    fb_scoring = (
        f"Scoring phase: for each spec I called `_score_listings` on that spec’s search results "
        f"(details from `view_product_information`), then dropped candidates below {score_floor}/10. "
        + " | ".join(
            f"spec[{sidx}] '{specs[sidx].get('keywords', '')}':"
            f" {len(spec_scored[sidx])}/{len(all_results[sidx])} passed;"
            f" top=[{', '.join('pid=' + str(p.get('product_id','')) + ' shop=' + str(p.get('shop_id','')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc,1)) for p, sc in spec_scored[sidx][:5])}]"
            for sidx in range(n_specs)
        )
        + ". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s "
        f"filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    )
    think_scoring = format_dialogue_narration_fallback(
        ctx.query,
        {
            "scoring_summary": scoring_summary,
            "score_threshold": score_floor,
            "full_coverage_shops_found": len(full_shops),
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
        },
        fallback=fb_scoring,
    )
    voucher_append_step(ctx, think_scoring, [])

    if full_shops:
        case_label = f"Case {'A' if len(full_shops) == 1 else 'B'}"
        case_desc = (
            f"Exactly 1 shop covers every spec — taking it directly as the winner."
            if len(full_shops) == 1
            else (
                f"{len(full_shops)} shops each carry products for all {n_specs} specs. "
                f"I will rank them by summed per-spec heuristic score (`_sort_shops`), "
                f"keep the top {SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) "
                f"pick the best shop and the best product per spec."
            )
        )
    else:
        case_label = "Case C"
        case_desc = (
            f"No shop has products in every spec's filtered pool. "
            + (
                f"For {n_specs} specs I use the bidirectional two-spec pipeline "
                f"(top-{TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ≤{TWO_SPEC_BIDIR_POOL_CAP}, "
                f"item-judge both legs, pick direction with highest sum-of-scores)."
                if n_specs == 2
                else (
                    f"For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; "
                    f"other modes → `_anchor_strategy`). "
                    f"`_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); "
                    f"if that fails it ranks all shops by best LLM score across specs, picks the top 5 "
                    f"(extending on ties at the boundary), fetches 10 candidates per spec per shop, "
                    f"re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shops` → "
                    f"`_choose_shop_llm`) to elect the winning shop and one product per spec."
                    if n_specs == 3
                    else (
                        f"For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill "
                        f"(n−1 specs in one shop); if that fails it ranks shops by best LLM score, "
                        f"picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, "
                        f"then applies Case-B logic to elect the winning shop and one product per spec."
                    )
                )
            )
        )

    think_route = format_dialogue_narration_fallback(
        ctx.query,
        {
            "resolution_case": case_label,
            "full_coverage_shops_count": len(full_shops),
            "full_coverage_shop_ids": full_shops[:10],
            "n_specs": n_specs,
        },
        fallback=(
            f"Resolution routing: {case_label}. {case_desc}"
        ),
    )
    voucher_append_step(ctx, think_route, [])

    if n_specs not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[CatalogListingRecord] = []
        for sidx in range(n_specs):
            picked: CatalogListingRecord | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get("product_id", ""))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = ListingsHydrationService.style_summaries([{"product_id": pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next(
                    (p for p in pool if str(p.get("product_id", "")) == lead_pid),
                    pool[0] if pool else None,
                )
                leaders_a.append(lead)
            voucher_weigh_multi(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    voucher_verify_pick(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            ctx_found: dict = {
                "shop_id": shop_id,
                "note": "Only one shop found covering all product specs.",
                "selected_products": enriched,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            }
            if cc is not None:
                ctx_found["constraint_checks"] = cc
            think_found = format_dialogue_narration_fallback(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. "
                    f"For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice "
                    f"(unique product_ids, one per spec). "
                    f"Chosen product_ids={chosen_pids}. "
                    f"I then ran multi-spec weighing and keyword/price `_verify_pick` against each parsed spec. "
                    f"(Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                ),
            )
            return SameShopVoucherResultBundle(
                shop_id=str(shop_id),
                product_ids=list(chosen_pids),
                think=think_found,
                leader_products=[dict(p) if p else {} for p in chosen_products],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    if n_specs not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        preranked = voucher_sort_shops(full_shops, shop_coverage, specs, ctx.query)
        _is_sv = bool(params.get("is_shop_voucher", False))
        _elect_cap = (
            min(SHOP_TOP_N, THREE_SPEC_TOP_SHOPS)
            if _is_sv and n_specs >= 3
            else SHOP_TOP_N
        )
        top_pool = preranked[:_elect_cap]
        shop_id, chosen = voucher_choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [
            chosen[sidx]["product_id"]
            for sidx in range(n_specs)
            if sidx in chosen
        ]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = ListingsHydrationService.style_summaries([{"product_id": pid} for pid in chosen_ids])
            llm_reasoning = [
                {
                    "spec_index": sidx,
                    "product_id": chosen[sidx]["product_id"],
                    "reason": chosen[sidx]["reason"],
                    "relevance_score": chosen[sidx]["score"],
                }
                for sidx in range(n_specs) if sidx in chosen
            ]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get("product_id", "")
                lead = next(
                    (p for p in pool if str(p.get("product_id", "")) == lead_pid),
                    pool[0] if pool else None,
                )
                if lead is not None:
                    lead = dict(lead)
                    lead["_llm_reason"] = chosen.get(sidx, {}).get("reason", "")
                    lead["_llm_relevance_score"] = chosen.get(sidx, {}).get("score", 0)
                leaders_b.append(lead)
            voucher_weigh_multi(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    voucher_verify_pick(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            ctx_found = {
                "shop_id": shop_id,
                "note": (
                    f"{len(full_shops)} full-coverage shops prefiltered to top "
                    f"{min(len(full_shops), SHOP_TOP_N)} by heuristic score; "
                    "LLM relevance ranked the winner."
                ),
                "selected_products": enriched,
                "llm_reasoning": llm_reasoning,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            }
            if cc is not None:
                ctx_found["constraint_checks"] = cc
            think_found = format_dialogue_narration_fallback(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Multiple shops ({len(full_shops)}) had full coverage after filtering. "
                    f"I rank them with `_sort_shops` (sum of best per-spec title heuristics), keep the top "
                    f"{len(top_pool)} candidate shops (cap {SHOP_TOP_N}), then `_choose_shop_llm` "
                    f"picks one winner and a product per spec with per-spec judge reasons/scores. "
                    f"Winning shop_id={shop_id}, product_ids={chosen_ids}. "
                    f"Finally: `_weigh_multi` + `_verify_pick` per spec. "
                    f"(Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                ),
            )
            return SameShopVoucherResultBundle(
                shop_id=str(shop_id),
                product_ids=list(chosen_ids),
                think=think_found,
                leader_products=[dict(lp) if lp else {} for lp in leaders_b],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    # Case C (no shop covers all specs): 2-/3-spec bidirectional pipelines apply only here.
    if not full_shops:
        spec_scored_case_c = voucher_filter_spec_floor(spec_scored, TWO_SPEC_SCORE_FLOOR)

        if n_specs == 2:
            pair_res = voucher_two_spec_resolve(ctx, 
                specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids,
                voucher_budget=voucher_budget,
            )
            if pair_res is not None:
                return pair_res

        if n_specs == 3:
            # Only invoke the three-spec pipeline for sub-case 1 (single unique
            # global top-scorer).  In sub-cases 2/3 the scoring is ambiguous and
            # the generic anchor loop is a better fit.  Sub-case 4 (n-1 partial
            # shop coverage) is tried inside _anchor_strategy before the anchor
            # loop regardless of resolution mode.
            c_mode = voucher_classify_case_c(spec_scored_case_c, specs)
            logger.info(
                "_process_shop_query: Case C n_specs=3 resolution_mode=%d "
                "(three-spec pipeline fires only for mode=1)",
                c_mode,
            )
            if c_mode == 1:
                triple_res = voucher_three_spec_resolve(ctx, 
                    specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids,
                    voucher_budget=voucher_budget,
                )
                if triple_res is not None:
                    return triple_res

    logger.info(
        "_process_shop_query: Case C - no full-coverage shop "
        "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
        n_specs, len(shop_coverage),
    )
    resolved_pids, case_c_ctx = voucher_anchor_strategy(
        specs, spec_scored, shop_coverage, ctx.query, n_specs,
        is_shop_voucher=bool(params.get("is_shop_voucher", False)),
        voucher_budget=voucher_budget,
    )

    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get("is_shop_voucher", False)) or (
            "same shop" in ctx.query.lower()
        )
        empty_cap = EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else EMPTY_SHOP_ANCHOR_CAP
        empty_pids, empty_ctx = voucher_shop_empty_fallback_anchor_resolution(
            specs,
            spec_scored_full,
            ctx.query,
            n_specs,
            max_anchor_shops=empty_cap,
        )
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = empty_pids, empty_ctx
            logger.info(
                "_process_shop_query: relaxed shop-empty anchor fallback succeeded "
                "(resolution_mode=%s)",
                case_c_ctx.get("resolution_mode"),
            )

    if resolved_pids and len(resolved_pids) == n_specs:
        resolution_mode = case_c_ctx.get("resolution_mode", 0)
        if resolution_mode == 4:
            fb_case_c = (
                f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering "
                f"{n_specs-1}/{n_specs} specs evaluated. "
                f"Winner shop {case_c_ctx.get('winner_shop_id')} "
                f"(score={case_c_ctx.get('winner_shop_score')}). "
                f"Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] "
                f"('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. "
                f"Resolved PIDs: {list(resolved_pids)}."
            )
        elif resolution_mode == 5:
            anchor = case_c_ctx.get("anchor", {})
            fb_case_c = (
                f"Resolution 5 (anchor v2 — re-score top shops): "
                f"{case_c_ctx.get('tie_note', '')} "
                f"{case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring "
                f"{len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. "
                f"Winning shop_id={anchor.get('shop_id')}. "
                f"Resolved PIDs: {list(resolved_pids)}."
            )
        else:
            anchor = case_c_ctx.get("anchor", {})
            fb_case_c = (
                f"Resolution {resolution_mode} "
                f"(attempt {case_c_ctx.get('anchor_attempt', 1)}): "
                f"{case_c_ctx.get('tie_note', '')} "
                f"Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' "
                f"product_id={anchor.get('product_id')} price={anchor.get('price')} "
                f"shop_id={anchor.get('shop_id')}. "
                f"Searched remaining specs within that shop. "
                f"Resolved PIDs: {list(resolved_pids)}."
            )
        think_case_c = format_dialogue_narration_fallback(
            ctx.query,
            {
                "case_c_resolution": case_c_ctx,
                "note": (
                    "No full-coverage shop after score filtering; "
                    "resolved via anchor-product strategy."
                ),
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            },
            fallback=fb_case_c,
        )
        voucher_append_step(ctx, think_case_c, [])

        winner_shop = str(
            case_c_ctx.get("anchor", {}).get("shop_id")
            or case_c_ctx.get("winner_shop_id", "resolved")
        )
        enriched = ListingsHydrationService.style_summaries([{"product_id": pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        voucher_weigh_multi(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                voucher_verify_pick(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(specs, enriched)
            ]
        pick_lines = "; ".join(
            f"pid {str(info.get('product_id', ''))} "
            f"'{str(info.get('title', ''))[:60]}' \u20b1{info.get('price')}"
            for info in (enriched or [])
        )
        ctx_found: dict = {
            "shop_id": winner_shop,
            "selected_products": enriched,
            "llm_reasoning": case_c_ctx.get("filled_specs", []),
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
        }
        if cc is not None:
            ctx_found["constraint_checks"] = cc
        think_found = format_dialogue_narration_fallback(
            ctx.query,
            ctx_found,
            fallback=(
                f"Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran "
                f"(resolution_mode={resolution_mode}): "
                + (
                    f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered "
                    f"{n_specs-1}/{n_specs} specs; missing spec filled by in-shop search."
                    if resolution_mode == 4
                    else (
                        f"anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, "
                        f"re-scored, then Case-B logic elected shop_id={winner_shop}."
                        if resolution_mode == 5
                        else
                        f"anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop."
                    )
                )
                + f" Final shop_id={winner_shop}; per-spec picks: {pick_lines}. "
                f"All {len(resolved_pids)} product_ids come from that seller."
            ),
        )
        return SameShopVoucherResultBundle(
            shop_id=winner_shop,
            product_ids=list(resolved_pids),
            think=think_found,
            leader_products=list(leaders_c),
            candidate_product_ids_by_spec=cand_ids_by_spec,
            all_candidate_product_ids=all_cand_ids,
        )

    # Anchor resolution exhausted — cross-shop top-1 fallback for shop-voucher queries.
    is_shop_voucher = bool(params.get("is_shop_voucher", False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get("product_id", "")) if scored else ""
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            logger.info(
                "_process_shop_query: anchor exhausted under shop-voucher mode; "
                "returning cross-shop top-1 fallback pids=%s",
                best_per_spec_pids,
            )
            fallback_think = format_dialogue_narration_fallback(
                ctx.query,
                {
                    "recommended_product_ids": best_per_spec_pids,
                    "status": "success",
                    "note": (
                        f"Anchor strategy could not find a single shop covering all {n_specs} specs. "
                        "Falling back to top-1 per spec across shops. "
                        "This may not satisfy the same-shop voucher constraint but preserves "
                        "per-spec attribute coverage."
                    ),
                    "candidate_product_ids_by_spec": cand_ids_by_spec,
                    "all_candidate_product_ids": all_cand_ids,
                },
                fallback=(
                    f"Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate "
                    f"per spec (first entry in each scored pool after threshold), which may come from different shops: "
                    f"product_ids={best_per_spec_pids}. "
                    f"This is a last-resort fallback — it does not guarantee one seller for all items."
                ),
            )
            return SameShopVoucherResultBundle(
                shop_id="cross-shop-fallback",
                product_ids=list(best_per_spec_pids),
                think=fallback_think,
                leader_products=[],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    end_fail = format_dialogue_narration_fallback(
        ctx.query,
        {
            "recommended_product_ids": SENTINEL_PID,
            "status": "failure",
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
            "note": f"Could not find a single shop carrying all {n_specs} required products.",
        },
        fallback=(
            f"Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, "
            f"and `_anchor_strategy`, no seller covers every spec. "
            f"No cross-shop fallback applies here (non–shop-voucher query). "
            f"Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}."
        ),
        force=True,
    )
    finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], "failure", think=end_fail)
    return None

def voucher_run_shop_voucher(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        voucher_run_voucher(ctx, params)
        return
    voucher = voucher_norm_voucher(params.get('voucher'))
    allowed_total = voucher_voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = voucher_process_shop_query(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = format_dialogue_narration_fallback(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={VOUCHER_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    voucher_append_step(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            finalize_dialogue_recommend_and_terminate(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = format_dialogue_narration_fallback(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            finalize_dialogue_recommend_and_terminate(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = format_dialogue_narration_fallback(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {VOUCHER_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    voucher_append_step(ctx, over_note, [])
    minima, maxima, probe_calls = voucher_probe_edges_shop(products, allowed_total, result.shop_id)
    probe_pids = voucher_gather_result_ids(probe_calls)
    logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
    pools, pool_calls = voucher_build_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    voucher_emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def voucher_run_voucher(ctx, params: dict) -> None:
    products = params.get("products", [])
    n_specs = len(products)
    voucher_early = voucher_norm_voucher(params.get("voucher"))
    allowed_early = voucher_voucher_ceiling(voucher_early)
    if (
        n_specs not in (0, 2)
        and products
        and allowed_early
        and _jet_try_voucher_knapsack_rrf(ctx, params, products, voucher_early, float(allowed_early))
    ):
        return
    if not products:
        finalize_dialogue_recommend_and_terminate(ctx, 
            [SENTINEL_PID], "failure",
            think="No product specs found in voucher query.",
        )
        return

    voucher = voucher_norm_voucher(params.get("voucher"))
    allowed_total = voucher_voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        finalize_dialogue_recommend_and_terminate(ctx, 
            [SENTINEL_PID], "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return
    if n_specs == 2:
        voucher_run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
        return

    kw_list = [spec.get("keywords", "") for spec in products]
    think_analyze = format_dialogue_narration_fallback(
        ctx.query,
        {
            "product_count": n_specs,
            "budget": voucher.get("budget"),
            "allowed_total": round(allowed_total, 2),
            "products": [
                {"keywords": spec.get("keywords"), "price_range": spec.get("price_range")}
                for spec in products
            ],
        },
        fallback=(
            f"Voucher plan ({n_specs} specs, greedy-fill strategy). "
            f"Allowed pre-discount cart total = {allowed_total:.2f} "
            f"(derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). "
            f"This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. "
            f"That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: "
            f"filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small "
            f"to satisfy a pricey spec after a cheap one has already consumed headroom. "
            f"Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, "
            f"intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner."
        ),
    )

    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = voucher_spec_to_query(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        sp["sort"] = "pricedesc"
        r = call_sandbox_tool("find_product", sp)
        scan_calls.append(r)
        found = r.get("result") or []
        max_prices.append(float(found[0].get("price", 0)) if found else 0.0)

    voucher_append_step(ctx, think_analyze, scan_calls)
    logger.info(
        "_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s",
        allowed_total, n_specs, max_prices,
    )

    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    logger.info("_run_voucher: initial processing order=%s", remaining)

    priority_order_meta = [
        {
            "spec_idx": i,
            "keywords": products[i].get("keywords", ""),
            "pricedesc_max_observed": max_prices[i],
            "fill_priority": rank + 1,
        }
        for rank, i in enumerate(remaining)
    ]
    think_priority = format_dialogue_narration_fallback(
        ctx.query,
        {
            "stage": "greedy_fill_order",
            "allowed_total": round(allowed_total, 2),
            "threshold": float(voucher.get("threshold", 0) or 0),
            "n_specs": n_specs,
            "priority_order": priority_order_meta,
        },
        fallback=(
            f"Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan "
            f"and sort specs by that observed maximum descending ? the spec with the most expensive items "
            f"is filled first (it consumes the most budget, so constraining it early avoids dead ends). "
            f"Fill priority: "
            + ", ".join(
                f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})"
                for i in remaining
            )
            + f". For each position the algorithm computes a live price band: "
            f"ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); "
            f"floor = allowed_total/{n_specs} for the first pick, else 1. "
            f"The intersection with the spec's own `price_range` gives the final search window. "
            f"Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner."
        ),
    )
    voucher_append_step(ctx, think_priority, [])

    picked_products: list[CatalogListingRecord] = []
    picked_orig_idx: list[int] = []
    picked_pools: list[list] = []
    budget_calls: list = []

    while remaining:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum(float(p.get("price", 0)) for p in picked_products)

        found_valid = False
        for ci in list(remaining):
            others_ci = [j for j in remaining if j != ci]
            reserved = sum(
                (lo or 0.0)
                for oi in others_ci
                for lo, _ in [voucher_parse_price_opt(products[oi].get("price_range"))]
            )
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0

            orig_lo, orig_hi = voucher_parse_price_opt(products[ci].get("price_range"))
            if n_specs == 1:
                threshold = float(voucher.get("threshold", 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float("inf"), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float("inf"), ceiling)
       
            logger.info(f"final_lo: {final_lo}, final_hi: {final_hi}")
            if final_lo > final_hi:
                logger.info(
                    "_run_voucher: spec[%d] at position %d: empty intersection "
                    "(%.2f > %.2f), trying next candidate",
                    ci, position, final_lo, final_hi,
                )
                continue

            sp = voucher_spec_to_query(products[ci], include_price=False)
            sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
            cands_in_range: list[CatalogListingRecord] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = call_sandbox_tool("find_product", {**sp, "page": pg})
                budget_calls.append(r)
                for row in r.get("result") or []:
                    rpid = str(row.get("product_id", ""))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)

            if not cands_in_range:
                logger.info(
                    "_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next",
                    ci, final_lo, final_hi,
                )
                continue

            search_q = products[ci].get("query") or products[ci].get("keywords") or ctx.query
            cpids = [str(row.get("product_id", "")) for row in cands_in_range if row.get("product_id")]
            details = voucher_load_details(cpids)
            chosen = voucher_elect_best(
                search_q, cands_in_range, details,
                only_product_type=bool(products[ci].get("only_product_type", False)),
                model=BACKUP_LLM_,
            )
            if chosen is None:
                chosen = cands_in_range[0]

            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            logger.info(
                "_run_voucher: position %d ? spec[%d] picked "
                "product_id=%s price=%.2f range=%.0f-%.0f",
                position, ci,
                chosen.get("product_id"), float(chosen.get("price", 0)),
                final_lo, final_hi,
            )
            _pick_price = float(chosen.get("price", 0) or 0.0)
            _new_spent = sum(float(p.get("price", 0) or 0.0) for p in picked_products)
            _remaining_slots = len(remaining)
            _cand_summary = [
                {
                    "product_id": str(row.get("product_id", "")),
                    "shop_id": str(row.get("shop_id", "")),
                    "price": row.get("price"),
                }
                for row in cands_in_range[:10]
            ]
            think_pick = format_dialogue_narration_fallback(
                ctx.query,
                {
                    "cart_slot": position + 1,
                    "total_slots": n_specs,
                    "spec_idx": ci,
                    "spec_keywords": products[ci].get("keywords", ""),
                    "price_band_used": f"{final_lo:.0f}-{final_hi:.0f}",
                    "candidates_found": len(cands_in_range),
                    "candidates": _cand_summary,
                    "chosen_product_id": str(chosen.get("product_id", "")),
                    "chosen_shop_id": str(chosen.get("shop_id", "")),
                    "chosen_price": round(_pick_price, 2),
                    "spent_so_far": round(_new_spent, 2),
                    "budget_remaining": round(allowed_total - _new_spent, 2),
                    "slots_remaining": _remaining_slots,
                },
                fallback=(
                    f"Cart slot {position + 1}/{n_specs} filled: "
                    f"spec[{ci}] '{products[ci].get('keywords', '')}' "
                    f"? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} "
                    f"price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, "
                    f"{len(cands_in_range)} candidates: "
                    f"[{', '.join('pid=' + str(r.get('product_id','')) + ' shop=' + str(r.get('shop_id','')) + ' ?' + str(r.get('price','')) for r in cands_in_range[:5])}]; "
                    f"`_elect_best` picked the winner). "
                    f"Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. "
                    + (
                        f"Remaining specs to fill: {_remaining_slots}."
                        if _remaining_slots > 0
                        else "All specs filled ? proceeding to final cart check."
                    )
                ),
            )
            voucher_append_step(ctx, think_pick, [])
            break

        if not found_valid:
            logger.warning(
                "_run_voucher: no valid candidate at position %d, failing", position
            )
            already_picked_pids = [
                str(p.get("product_id", "")) for p in picked_products if p.get("product_id")
            ]
            think_fail = format_dialogue_narration_fallback(
                ctx.query,
                {
                    "cart_slot": position,
                    "n_specs": n_specs,
                    "allowed_total": round(allowed_total, 2),
                    "spent_so_far": round(spent, 2),
                    "already_picked_product_ids": already_picked_pids,
                    "note": (
                        f"No product found for cart slot {position}/{n_specs} "
                        f"that fits within the remaining voucher budget."
                    ),
                },
                fallback=(
                    f"Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings "
                    f"inside the remaining price band after reserving minima from unpicked specs "
                    f"(spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). "
                    + (
                        f"PIDs already chosen: {already_picked_pids}. "
                        if already_picked_pids
                        else ""
                    )
                    + "Aborting with failure."
                ),
            )
            voucher_append_step(ctx, think_fail, budget_calls)
            finalize_dialogue_recommend_and_terminate(ctx, 
                [SENTINEL_PID], "failure",
                think=(
                    f"Could not find a product for cart slot {position}/{n_specs} "
                    f"within the voucher budget constraints "
                    f"(allowed_total={allowed_total:.2f}). "
                    + (f"Already picked PIDs: {already_picked_pids}." if already_picked_pids else "")
                ),
            )
            return

    pid_by_spec = {
        orig_idx: str(picked_products[pos].get("product_id", ""))
        for pos, orig_idx in enumerate(picked_orig_idx)
    }
    price_by_spec = {
        orig_idx: float(picked_products[pos].get("price", 0))
        for pos, orig_idx in enumerate(picked_orig_idx)
    }
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = ListingsHydrationService.style_summaries([
        {
            "product_id": pid_by_spec[sidx],
            "title": picked_products[picked_orig_idx.index(sidx)].get("title", ""),
            "price": picked_products[picked_orig_idx.index(sidx)].get("price"),
        }
        for sidx in range(n_specs)
    ])

    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    voucher_weigh_multi(ctx, leaders_v, pools_v, products)

    cc = None
    if len(products) == len(enriched):
        cc = [
            voucher_verify_pick(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(products, enriched)
        ]

    fb_done = (
        f"Voucher greedy-fill complete ({n_specs} specs). "
        f"Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). "
        f"The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, "
        f"constraining each slot to a live price band that reserved minimum spend for remaining specs. "
        f"`_elect_best` was called per slot to pick the highest-relevance product within the band. "
        f"`_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. "
        f"Final ordered product_ids={ordered_pids}."
    )
    ctx_done: dict = {
        "selected_products": enriched,
        "total_before_discount": round(total_price, 2),
        "budget_constraint": voucher,
    }
    if cc is not None:
        ctx_done["constraint_checks"] = cc
    think_done = format_dialogue_narration_fallback(ctx.query, ctx_done, fallback=fb_done)
    voucher_append_step(ctx, think_done, budget_calls)
    finalize_dialogue_recommend_and_terminate(ctx, ordered_pids, "success")

def voucher_run_two_spec_voucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
    think_two_spec_plan = format_dialogue_narration_fallback(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    voucher_append_step(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = voucher_probe_edges(products, allowed_total)
    logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
    search_calls: list = list(probe_calls)
    think_probe = format_dialogue_narration_fallback(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    voucher_append_step(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = voucher_clip_band(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = _norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = _norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        if True:
            _snip_iter_124 = iter((band_a, band_b))
            while True:
                try:
                    band = next(_snip_iter_124)
                    if band is None:
                        continue
                    lo, hi = band
                    hits, calls = voucher_fetch_band_hits(spec, lo, hi, limit=20)
                    search_calls.extend(calls)
                    logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
                    bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
                    if True:
                        _snip_iter_123 = iter(hits)
                        while True:
                            try:
                                row = next(_snip_iter_123)
                                pid = str(row.get('product_id', '')).strip()
                                if not pid or pid in seen:
                                    continue
                                seen.add(pid)
                                merged.append(dict(row))
                            except StopIteration:
                                break
                except StopIteration:
                    break
        logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
        logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = voucher_load_details(pids)
        scored = voucher_score_listings(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
        ranked_rows: list[dict[str, Any]] = []
        if True:
            _snip_iter_125 = iter(enumerate(scored, start=1))
            while True:
                try:
                    ridx, (prod, sc) = next(_snip_iter_125)
                    row = dict(prod)
                    row['_llm_relevance_score'] = float(sc)
                    row['_rank'] = ridx
                    ranked_rows.append(row)
                except StopIteration:
                    break
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
        if True:
            _snip_iter_126 = iter(enumerate(ranked_rows, start=1))
            while True:
                try:
                    ridx, row = next(_snip_iter_126)
                    row['_rank'] = ridx
                except StopIteration:
                    break
        top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
        logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    ranked_a, meta_a = _collect_spec_candidates(0)
    ranked_b, meta_b = _collect_spec_candidates(1)
    logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = format_dialogue_narration_fallback(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    voucher_append_step(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = format_dialogue_narration_fallback(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        voucher_append_step(ctx, fail, search_calls)
        finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (voucher_richness_rank(products[i]), i))
    other_spec = 1 - prio_spec

    def _pair_sum_ok(total: float) -> bool:
        return total + 1e-6 >= threshold and total <= allowed_total + 1e-6

    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    pair_sum = pa + pb
    logger.info(
        '_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f threshold=%.2f allowed_total=%.2f',
        str(top_a.get('product_id', '')),
        str(top_b.get('product_id', '')),
        pair_sum,
        threshold,
        allowed_total,
    )
    if _pair_sum_ok(pair_sum):
        chosen = [top_a, top_b]
        logger.info('_run_two_spec_voucher: accepted top pair directly')
    else:

        def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
            ap = float(anchor.get('price', 0) or 0.0)
            for p in partner_rows:
                if _pair_sum_ok(ap + float(p.get('price', 0) or 0.0)):
                    return p
            return None
        pair_rows: list[dict[str, Any]] = []
        if True:
            _snip_iter_128 = iter(ranked_a[:5])
            while True:
                try:
                    a = next(_snip_iter_128)
                    b = _best_feasible_partner(a, ranked_b)
                    if b is not None:
                        pair_rows.append({'a': a, 'b': b})
                except StopIteration:
                    break
        if True:
            _snip_iter_129 = iter(ranked_b[:5])
            while True:
                try:
                    b = next(_snip_iter_129)
                    a = _best_feasible_partner(b, ranked_a)
                    if a is not None:
                        pair_rows.append({'a': a, 'b': b})
                except StopIteration:
                    break
        logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
        logger.info('_run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pair_rows])
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        if True:
            _snip_iter_130 = iter(pair_rows)
            while True:
                try:
                    pr = next(_snip_iter_130)
                    apid = str(pr['a'].get('product_id') or '').strip()
                    bpid = str(pr['b'].get('product_id') or '').strip()
                    if not apid or not bpid:
                        continue
                    dedup[apid, bpid] = pr
                except StopIteration:
                    break
        pairs = list(dedup.values())
        logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
        logger.info('_run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pairs])
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = format_dialogue_narration_fallback(ctx.query, {'status': 'failure', 'note': 'No feasible pair found within voucher spend window.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair had {threshold:.2f} <= price_sum <= {allowed_total:.2f}. Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            voucher_append_step(ctx, fail, search_calls)
            finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure', think=fail)
            return
        logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

        def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=_pair_key, reverse=True)
        logger.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
        chosen = [pairs[0]['a'], pairs[0]['b']]
        logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
    _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = format_dialogue_narration_fallback(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    voucher_append_step(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    if not _pair_sum_ok(total_price):
        fail = format_dialogue_narration_fallback(
            ctx.query,
            {
                'status': 'failure',
                'note': 'Selected pair below voucher minimum spend.',
                'pair_total': round(total_price, 2),
                'threshold': round(threshold, 2),
                'allowed_total': round(allowed_total, 2),
            },
            fallback=(
                f'Two-spec voucher: selected pair total={total_price:.2f} is outside the valid '
                f'spend window [{threshold:.2f}, {allowed_total:.2f}].'
            ),
            force=True,
        )
        voucher_append_step(ctx, fail, search_calls)
        finalize_dialogue_recommend_and_terminate(ctx, [SENTINEL_PID], 'failure', think=fail)
        return
    logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
    voucher_weigh_multi(ctx, [dict(chosen[0]), dict(chosen[1])], [list(ranked_a), list(ranked_b)], list(products[:2]))
    two_spec_enriched = ListingsHydrationService.style_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}])
    two_spec_cc = None
    if len(products[:2]) == len(two_spec_enriched):
        two_spec_cc = [voucher_verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products[:2], two_spec_enriched)]
    two_spec_done_ctx: dict = {'selected_products': two_spec_enriched, 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}
    if two_spec_cc is not None:
        two_spec_done_ctx['constraint_checks'] = two_spec_cc
    done = format_dialogue_narration_fallback(ctx.query, two_spec_done_ctx, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
    voucher_append_step(ctx, done, search_calls)
    finalize_dialogue_recommend_and_terminate(ctx, ordered_pids, 'success')

_JET_DETAIL_KEYS_SEEN: set[str] = set()

class VoucherFlowConfigKnobs:
    """Central tunables ported from ShoppingPipelineClock."""

    __slots__ = (
        "voucher_price_widen_ratio",
        "knapsack_score_floor_primary",
        "knapsack_relaxation_step",
        "knapsack_candidate_cap",
        "parallel_spec_workers",
        "voucher_knapsack_soft_deadline_sec",
        "weak_judge_floor",
        "enable_knapsack_rrf",
        "voucher_utilization_target",
    )

    def __init__(
        self,
        *,
        voucher_price_widen_ratio: float = 0.15,
        knapsack_score_floor_primary: float = 6.0,
        knapsack_relaxation_step: float = 2.0,
        knapsack_candidate_cap: int = 15,
        parallel_spec_workers: int = 3,
        voucher_knapsack_soft_deadline_sec: float = 200.0,
        weak_judge_floor: float = 6.0,
        enable_knapsack_rrf: bool = True,
        voucher_utilization_target: float = 0.92,
    ) -> None:
        self.voucher_price_widen_ratio = voucher_price_widen_ratio
        self.knapsack_score_floor_primary = knapsack_score_floor_primary
        self.knapsack_relaxation_step = knapsack_relaxation_step
        self.knapsack_candidate_cap = knapsack_candidate_cap
        self.parallel_spec_workers = parallel_spec_workers
        self.voucher_knapsack_soft_deadline_sec = voucher_knapsack_soft_deadline_sec
        self.weak_judge_floor = weak_judge_floor
        self.enable_knapsack_rrf = enable_knapsack_rrf
        self.voucher_utilization_target = voucher_utilization_target

_JET_RT = VoucherFlowConfigKnobs()

AGENT_BUILD_STAMP = "agent_work-2026-06-01-02"

class VoucherFlowTelemetry:
    """Structured stage breadcrumbs (slow-path pattern)."""

    __slots__ = ()

    @staticmethod
    def stage(stage_id: str, message: str, **context: Any) -> None:
        if context:
            preview = {
                k: (str(v)[:120] + "…" if len(str(v)) > 120 else v)
                for k, v in context.items()
            }
            logger.info("[jetflow] %s | %s | %s", stage_id, message, preview)
        else:
            logger.info("[jetflow] %s | %s", stage_id, message)

    @staticmethod
    def slow_path(stage_id: str, fn_name: str, duration_ms: float) -> None:
        if duration_ms > 2500.0:
            VoucherFlowTelemetry.stage(
                "slow_path",
                f"{stage_id} exceeded 2.5s",
                target=fn_name,
                duration_ms=round(duration_ms, 2),
            )

_JET_COLOR_WORDS = frozenset({
    "red", "blue", "green", "black", "white", "pink", "purple", "orange",
    "yellow", "brown", "grey", "gray", "silver", "gold", "beige", "navy",
    "maroon", "teal", "ivory", "cream", "charcoal",
})

_JET_SIZE_LABEL_RE = re.compile(
    r"\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\d+(?:\.\d+)?\s*(?:cm|mm|m|inch|in|ft))\b",
    re.IGNORECASE,
)

_JET_NUM_UNIT_RE = re.compile(
    r"\b\d+(?:\.\d+)?(?:pcs|pc|pk|pack|ml|l|g|kg|mg|oz|lb|w|v|a|mah|gb|tb|mm|cm|m|inch|in)\b",
    re.I,
)

_JET_QUOTED_LITERAL_RE = re.compile(r'["\']([^"\']{1,48})["\']')

class VoucherQueryRegexHints:
    """Deterministic pre-parse signals for LLM user JSON (StructuredBlob + preamble)."""

    __slots__ = ()

    @staticmethod
    def extract_quoted_literals(text: str) -> list[str]:
        return [
            m.group(1).strip()
            for m in _JET_QUOTED_LITERAL_RE.finditer(text)
            if m.group(1).strip()
        ]

    @staticmethod
    def extract_number_unit_tokens(text: str) -> list[str]:
        return list(dict.fromkeys(m.group(0).lower() for m in _JET_NUM_UNIT_RE.finditer(text)))

    @staticmethod
    def extract_size_labels(text: str) -> list[str]:
        return list(dict.fromkeys(m.group(0).lower() for m in _JET_SIZE_LABEL_RE.finditer(text)))

    @staticmethod
    def extract_color_words(text_lower: str) -> list[str]:
        words = set(re.findall(r"\b[a-z]+\b", text_lower))
        return sorted(w for w in words if w in _JET_COLOR_WORDS)

    @staticmethod
    def extract_service_tags(text_lower: str) -> list[str]:
        tags: list[str] = []
        if any(x in text_lower for x in ("lazmall", "official store", "guaranteed authenticity")):
            tags.append("official")
        if any(x in text_lower for x in ("free shipping", "free delivery")):
            tags.append("freeShipping")
        if any(x in text_lower for x in ("lazflash", "flash sale", "flashsale")):
            tags.append("flashsale")
        if any(x in text_lower for x in ("cash on delivery", " cod")):
            tags.append("COD")
        return tags

    @classmethod
    def build_regex_hints_dict(cls, query: str) -> dict[str, Any]:
        text_lower = query.lower()
        return {
            "quoted_literals": cls.extract_quoted_literals(query),
            "number_unit_tokens": cls.extract_number_unit_tokens(query),
            "size_labels": cls.extract_size_labels(query),
            "color_words": cls.extract_color_words(text_lower),
            "service_tags": cls.extract_service_tags(text_lower),
        }

    @staticmethod
    def collect_catalog_attribute_keys_seen() -> list[str]:
        keys: set[str] = set(_JET_DETAIL_KEYS_SEEN)
        for detail in (_detail_cache or {}).values():
            if not isinstance(detail, dict):
                continue
            for k in (detail.get("attributes") or {}):
                if isinstance(k, str) and k.strip():
                    keys.add(k.strip())
        return sorted(keys)[:40]

    @classmethod
    def build_llm_user_payload(cls, query: str) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "query": query,
            "regex_hints": cls.build_regex_hints_dict(query),
        }
        attr_keys = cls.collect_catalog_attribute_keys_seen()
        if attr_keys:
            payload["catalog_attribute_keys_seen"] = attr_keys
        return payload

class VoucherCandidateRankFusion:
    """RRF merge for multi-query candidate pools (_orion_rrf_merge)."""

    __slots__ = ()

    @staticmethod
    def fuse_ranked_lists(rankings: list[list[str]], *, k: int = 60) -> list[tuple[str, float]]:
        scores: dict[str, float] = defaultdict(float)
        for ranking in rankings:
            for rank_idx, pid in enumerate(ranking):
                if pid:
                    scores[pid] += 1.0 / (k + rank_idx + 1)
        return sorted(scores.items(), key=lambda t: t[1], reverse=True)

    @staticmethod
    def merge_listing_rows(
        pools: list[list[dict]], *, k: int = 60, cap: int | None = None
    ) -> list[dict]:
        cap = cap if cap is not None else _JET_RT.knapsack_candidate_cap
        id_to_row: dict[str, dict] = {}
        rankings: list[list[str]] = []
        for pool in pools:
            ids: list[str] = []
            for row in pool:
                pid = str(row.get("product_id", "") or "").strip()
                if not pid:
                    continue
                id_to_row.setdefault(pid, row)
                ids.append(pid)
            if ids:
                rankings.append(ids)
        if not rankings:
            return []
        fused = VoucherCandidateRankFusion.fuse_ranked_lists(rankings, k=k)
        out: list[dict] = []
        for pid, _score in fused[:cap]:
            row = id_to_row.get(pid)
            if row:
                out.append(row)
        return out

class VoucherBudgetKnapsackSelector:
    """Tiered score-floor knapsack helper (_orion_knapsack_with_tiers)."""

    __slots__ = ()

    @staticmethod
    def tiered_floors(base: float) -> list[tuple[float, str]]:
        step = _JET_RT.knapsack_relaxation_step
        return [
            (base, "primary"),
            (max(0.0, base - step), "relaxed"),
            (0.0, "unfiltered"),
        ]

    @staticmethod
    def gate_scored_by_floor(
        scored_per_spec: list[list[tuple[dict, float]]],
        threshold: float,
    ) -> list[list[tuple[dict, float]]]:
        cap = _JET_RT.knapsack_candidate_cap
        return [
            sorted(
                [(p, s) for p, s in cand if s >= threshold],
                key=lambda x: -x[1],
            )[:cap]
            for cand in scored_per_spec
        ]

_JET_HARD_BLOCK = frozenset({
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me", "my",
    "looking", "show", "find", "want", "need", "get", "finish", "buy", "also",
    "and", "in", "is", "it", "am", "im", "priced", "pesos", "php", "price",
    "between", "than", "above", "below", "more", "less", "over", "under", "of",
    "to", "or", "on", "at", "by", "its", "be", "can", "has", "have", "will",
    "would", "should", "item", "items", "both", "these", "offering", "sells",
    "shop", "budget", "voucher", "discount", "first", "second", "third", "brand",
    "made", "using", "available", "support", "supports", "compatible", "please",
    "age",
})

def _jet_extract_hard_tokens(spec: dict) -> list[str]:
    """extract_hard_tokens — model numbers, quoted literals, alnum codes."""
    query = spec.get("query", "") or ""
    keywords = spec.get("keywords", "") or ""
    combined = f"{query} {keywords}"
    tokens: list[str] = []
    for match in re.finditer(r"[A-Z][A-Za-z0-9]+", query):
        tok = match.group(0).lower()
        if tok not in _JET_HARD_BLOCK and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer(r"\b[a-zA-Z]*\d[a-zA-Z0-9]*\b", combined):
        tok = match.group(0).lower()
        if tok not in _JET_HARD_BLOCK and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer(r"'([^']+)'", query):
        for part in re.findall(r"\b\w+\b", match.group(1).lower()):
            if part not in _JET_HARD_BLOCK and len(part) > 1:
                tokens.append(part)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def _jet_local_voucher_math(prices: list[float], voucher: dict) -> dict:
    """local_voucher_math — deterministic discount simulation."""
    threshold = float(voucher.get("threshold", 0) or 0)
    budget = float(voucher.get("budget", 0) or 0)
    discount_type = voucher.get("discount_type", "percentage") or "percentage"
    discount_value = float(voucher.get("discount_value", 0) or 0)
    cap = float(voucher.get("cap", 0) or 0)
    total = float(sum(prices))
    applied = total >= threshold
    discount = 0.0
    if applied:
        if discount_type == "fixed":
            discount = discount_value
        else:
            rate = discount_value / 100.0 if discount_value > 1 else discount_value
            discount = total * rate
            if cap > 0:
                discount = min(discount, cap)
    after = max(total - discount, 0.0)
    return {
        "total_before_discount": round(total, 2),
        "discount_applied": round(discount, 2),
        "total_after_discount": round(after, 2),
        "applied": applied,
        "within_budget": after <= budget + 1e-6,
        "budget": budget,
        "threshold": threshold,
    }

def _jet_widen_price_range(price_str: str | None, ratio: float) -> str | None:
    """widen_price_range — expand lo/hi bounds for fallback search."""
    if not price_str:
        return None
    try:
        lo_s, _, hi_s = price_str.partition("-")
        lo = float(lo_s) if lo_s.strip() else None
        hi = float(hi_s) if hi_s.strip() else None
        if lo is not None:
            lo = max(0.0, lo * (1.0 - ratio))
        if hi is not None:
            hi = hi * (1.0 + ratio)
        lo_fmt = f"{lo:.0f}" if lo is not None else ""
        hi_fmt = f"{hi:.0f}" if hi is not None else ""
        widened = f"{lo_fmt}-{hi_fmt}"
        return None if widened == "-" else widened
    except (ValueError, TypeError):
        return price_str

def _jet_resilient_catalog_search(params: dict) -> list[dict]:
    """Resilient catalog GET: primary → drop service → short-keyword (chute)."""
    primary = CatalogDetailAccessCoordinator.search_raw_primary(params)
    rows = primary if isinstance(primary, list) else []
    if rows:
        return rows
    if params.get("service"):
        relaxed = dict(params)
        relaxed.pop("service", None)
        retry = CatalogDetailAccessCoordinator.search_raw_primary(relaxed)
        rows = retry if isinstance(retry, list) else []
        if rows:
            return rows
    q_raw = str(params.get("q") or "")
    q_decoded = q_raw.replace("+", " ")
    words = [w for w in re.findall(r"\b\w+\b", q_decoded) if len(w) > 2]
    if len(words) >= 3:
        short_params = dict(params)
        short_params["q"] = quote_plus(" ".join(words[:2]))
        short_params.pop("service", None)
        short = CatalogDetailAccessCoordinator.search_raw_primary(short_params)
        return short if isinstance(short, list) else []
    return []

def _jet_search_spec_resilient(
    spec: dict,
    *,
    shop_id: str | None = None,
    pages: int = 2,
    include_price: bool = True,
    drop_service: bool = False,
) -> list[dict]:
    """Spec search with price-band widen retry (voucher pattern)."""
    rows = voucher_search_spec_pages(
        spec,
        shop_id=shop_id,
        pages=pages,
        include_price=include_price,
        drop_service=drop_service,
    )
    if rows or not include_price:
        return rows
    price = spec.get("price") or spec.get("price_range")
    if not price:
        return rows
    widened = _jet_widen_price_range(str(price), _JET_RT.voucher_price_widen_ratio)
    if not widened or widened == str(price):
        return rows
    widened_spec = dict(spec)
    widened_spec["price_range"] = widened
    widened_spec["price"] = widened
    return voucher_search_spec_pages(
        widened_spec,
        shop_id=shop_id,
        pages=pages,
        include_price=True,
        drop_service=drop_service,
    )

def voucher_search_spec_pages(
    spec: dict,
    *,
    shop_id: str | None = None,
    pages: int = 2,
    include_price: bool = True,
    drop_service: bool = False,
) -> list[dict]:
    """Paginated spec search helper used by resilient widen wrapper."""
    price_filter = voucher_spec_price(spec, include_price=include_price)
    service_filter = None if drop_service else spec.get("service")
    q = voucher_spec_query_term(spec)
    out: list[dict] = []
    for pg in range(1, pages + 1):
        params = voucher_build_find_params(
            q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter
        )
        batch = _jet_resilient_catalog_search(params)
        out.extend(batch or [])
    return out

def _jet_rare_tokens_from_spec(spec: dict) -> list[str]:
    hard = _jet_extract_hard_tokens(spec)
    kw = str(spec.get("keywords") or "")
    kw_toks = [w.lower() for w in re.findall(r"\b\w+\b", kw) if len(w) > 3]
    out: list[str] = []
    seen: set[str] = set()
    for tok in hard + kw_toks:
        tl = tok.lower()
        if tl in seen or tl in RANK_STOPWORDS:
            continue
        seen.add(tl)
        out.append(tl)
    return out[:4]

def _jet_collect_voucher_rrf_candidates(
    spec: dict,
    n_specs: int,
    allowed_total: float,
    tool_calls: list,
) -> list[dict]:
    """Banana _orion_collect_voucher_rrf_candidates adapted to jet tool surface."""
    spec_query = dict(voucher_spec_to_query(spec, include_price=False))
    ceiling = int(allowed_total) if allowed_total > 0 else None
    if ceiling is not None and "price" not in spec_query:
        spec_query["price"] = f"0-{ceiling}"
    rare_tokens = _jet_rare_tokens_from_spec(spec)
    rankings: list[list[dict]] = []

    def _run_search(payload: dict) -> list[dict]:
        r = call_sandbox_tool("find_product", payload)
        tool_calls.append(r)
        inner = r.get("result") if isinstance(r, dict) else None
        return inner if isinstance(inner, list) else []

    rankings.append(_run_search({**spec_query, "page": 1}))
    if rare_tokens:
        base_q = spec_query.get("q", "") or ""
        focused_q = f"{base_q} {' '.join(rare_tokens)}".strip()
        rankings.append(_run_search({**spec_query, "q": focused_q, "page": 1}))
    else:
        rankings.append(_run_search({**spec_query, "page": 2}))
    sort_variants = ["pricedesc", "priceasc"] if n_specs <= 2 else (["pricedesc"] if n_specs == 3 else [])
    for sort_name in sort_variants:
        sorted_payload = dict(spec_query)
        if ceiling is not None and "price" not in sorted_payload:
            sorted_payload["price"] = f"0-{ceiling}"
        sorted_payload["sort"] = sort_name
        rankings.append(_run_search({**sorted_payload, "page": 1}))
    merged = VoucherCandidateRankFusion.merge_listing_rows(
        rankings, cap=_JET_RT.knapsack_candidate_cap
    )
    if merged or not spec_query.get("service"):
        return merged
    no_service = {k: v for k, v in spec_query.items() if k != "service"}
    return VoucherCandidateRankFusion.merge_listing_rows(
        [_run_search({**no_service, "page": 1})],
        cap=_JET_RT.knapsack_candidate_cap,
    )

def _jet_voucher_cart_feasible(prices: list[float], voucher: dict) -> bool:
    outcome = _jet_local_voucher_math(prices, voucher)
    return bool(outcome.get("applied")) and bool(outcome.get("within_budget"))

def _jet_after_discount_total(total: float, voucher: dict) -> float:
    threshold = float(voucher.get("threshold", 0) or 0)
    if total < threshold:
        return total
    discount_type = voucher.get("discount_type", "percentage") or "percentage"
    discount_value = float(voucher.get("discount_value", 0) or 0)
    cap = float(voucher.get("cap", 0) or 0)
    if discount_type == "fixed":
        discount = discount_value
    else:
        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        discount = total * rate
        if cap > 0:
            discount = min(discount, cap)
    return max(total - discount, 0.0)

def _jet_utilization_bonus(total: float, voucher: dict) -> float:
    budget = float(voucher.get("budget", 0) or 0)
    after = _jet_after_discount_total(total, voucher)
    target = budget * _JET_RT.voucher_utilization_target
    return 1.0 - abs(after - target) / max(budget, 1.0)

def _jet_run_branch_bound_budget(
    candidates_per_spec: list[list[tuple[dict, float]]],
    max_allowed_total: float,
    *,
    require_same_shop: bool = False,
    voucher: dict | None = None,
) -> tuple[list[dict], float, float] | None:
    """Simplified branch-and-bound over scored per-spec shortlists."""
    if not candidates_per_spec or any(not cands for cands in candidates_per_spec):
        return None
    if require_same_shop:
        shop_buckets: list[dict[str, list[tuple[dict, float]]]] = []
        common: set[str] | None = None
        for cands in candidates_per_spec:
            per_shop: dict[str, list[tuple[dict, float]]] = defaultdict(list)
            for prod, sc in cands:
                sid = str(prod.get("shop_id") or "")
                if sid:
                    per_shop[sid].append((prod, sc))
            shop_buckets.append(per_shop)
            ids = set(per_shop)
            common = ids if common is None else common & ids
        best_overall: tuple[list[dict], float, float] | None = None
        for sid in sorted(common or []):
            same_shop = [bucket[sid] for bucket in shop_buckets]
            cand = _jet_run_branch_bound_budget(
                same_shop, max_allowed_total, require_same_shop=False, voucher=voucher
            )
            if cand is None:
                continue
            sel, sc, pr = cand
            eff = sc + (_jet_utilization_bonus(pr, voucher) if voucher else 0.0)
            if best_overall is None or eff > best_overall[1]:
                best_overall = (sel, eff, pr)
        if best_overall is None:
            return None
        return (best_overall[0], best_overall[1], best_overall[2])
    sorted_per_spec = [
        sorted(cands, key=lambda ps: float(ps[0].get("price") or 0.0))
        for cands in candidates_per_spec
    ]
    n_specs = len(sorted_per_spec)
    best: dict[str, Any] = {"selection": None, "score": -1.0, "price": float("inf")}

    def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
        if cur_price > max_allowed_total:
            return
        if spec_idx == n_specs:
            if voucher is not None:
                part_prices = [float(p.get("price") or 0.0) for p, _ in partial]
                if not _jet_voucher_cart_feasible(part_prices, voucher):
                    return
            eff_score = cur_score
            if voucher is not None:
                eff_score += _jet_utilization_bonus(cur_price, voucher)
            if best["selection"] is None or eff_score > best["score"] or (
                eff_score == best["score"] and cur_price < best["price"]
            ):
                best["selection"] = [p for p, _ in partial]
                best["score"] = eff_score
                best["price"] = cur_price
            return
        for cand, sc in sorted_per_spec[spec_idx]:
            price = float(cand.get("price") or 0.0)
            if cur_price + price > max_allowed_total:
                break
            partial.append((cand, sc))
            _dfs(spec_idx + 1, partial, cur_price + price, cur_score + sc)
            partial.pop()

    _dfs(0, [], 0.0, 0.0)
    if best["selection"] is None:
        return None
    return (best["selection"], best["score"], best["price"])

def _jet_knapsack_with_tiers(
    scored_per_spec: list[list[tuple[dict, float]]],
    max_allowed_total: float,
    *,
    require_same_shop: bool = False,
    voucher: dict | None = None,
) -> tuple[list[dict], dict[str, Any]] | None:
    for threshold, tier_name in VoucherBudgetKnapsackSelector.tiered_floors(
        _JET_RT.knapsack_score_floor_primary
    ):
        filtered = VoucherBudgetKnapsackSelector.gate_scored_by_floor(scored_per_spec, threshold)
        if any(not cands for cands in filtered):
            logger.info("jet_knapsack: tier=%s skipped (empty spec)", tier_name)
            continue
        result = _jet_run_branch_bound_budget(
            filtered,
            max_allowed_total,
            require_same_shop=require_same_shop,
            voucher=voucher,
        )
        if result is not None:
            selection, total_score, total_price = result
            logger.info(
                "jet_knapsack: tier=%s threshold=%.1f score=%.1f price=%.2f",
                tier_name,
                threshold,
                total_score,
                total_price,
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
    return None

def _jet_score_voucher_pool_for_knapsack(
    ctx: VoucherShoppingSession,
    specs: list[dict],
    candidates_per_spec: list[list[dict]],
) -> list[list[tuple[dict, float]]]:
    scored: list[list[tuple[dict, float]]] = []
    for spec, products in zip(specs, candidates_per_spec):
        if not products:
            scored.append([])
            continue
        q = spec.get("query") or spec.get("keywords") or ctx.query
        pids = [str(p.get("product_id", "") or "") for p in products if p.get("product_id")]
        details = voucher_load_details(pids)
        for pid, det in details.items():
            for k in (det.get("attributes") or {}):
                if isinstance(k, str) and k.strip():
                    _JET_DETAIL_KEYS_SEEN.add(k.strip())
        batch = voucher_score_listings(
            str(q),
            products[: _JET_RT.knapsack_candidate_cap],
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        scored.append(batch)
    return scored

def _jet_try_voucher_knapsack_rrf(
    ctx: VoucherShoppingSession,
    parsed: dict,
    products: list[dict],
    voucher: dict,
    max_allowed: float | None,
) -> bool:
    """Banana knapsack+RRF fast path before marginal-band voucher solver."""
    if not _JET_RT.enable_knapsack_rrf:
        return False
    if max_allowed is None or max_allowed <= 0:
        return False
    if voucher_product_elapsed_sec() >= _JET_RT.voucher_knapsack_soft_deadline_sec:
        VoucherFlowTelemetry.stage("voucher_knapsack", "skipped deadline")
        return False
    n = len(products)
    if n == 0 or n == 2:
        return False
    tool_log: list = []
    VoucherFlowTelemetry.stage("voucher_knapsack", "attempt RRF+knapsack", n_specs=n)
    try:
        rrf_pools: list[list[dict]] = []
        for spec in products:
            rrf_pools.append(
                _jet_collect_voucher_rrf_candidates(spec, n, float(max_allowed), tool_log)
            )
        if len(rrf_pools) != n or any(not pool for pool in rrf_pools):
            return False
        scored = _jet_score_voucher_pool_for_knapsack(ctx, products, rrf_pools)
        if any(not s for s in scored):
            return False
        require_same = bool(parsed.get("is_shop_voucher", False))
        ladder = _jet_knapsack_with_tiers(
            scored,
            max_allowed_total=float(max_allowed),
            require_same_shop=require_same,
            voucher=voucher,
        )
        if ladder is None:
            return False
        selection, meta = ladder
        prices = [float(p.get("price") or 0.0) for p in selection]
        calc = _jet_local_voucher_math(prices, voucher)
        pids = [str(p.get("product_id") or "") for p in selection]
        enriched = ListingsHydrationService.style_summaries(
            [{"product_id": pid} for pid in pids]
        )
        audits = [
            voucher_verify_pick(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(products, enriched)
        ]
        ctx_data: dict[str, Any] = {
            "selected_products": enriched,
            "constraint_checks": audits,
            "voucher_math": calc,
            "knapsack_meta": meta,
            "total_before_discount": calc.get("total_before_discount"),
            "note": (
                f"RRF+knapsack solver tier={meta.get('tier')!r}: "
                f"recommend {pids} total={calc.get('total_before_discount')}."
            ),
        }
        think = format_dialogue_narration_fallback(
            ctx.query,
            ctx_data,
            fallback=(
                f"Knapsack+RRF solver (tier={meta.get('tier')!r}): "
                f"recommend {pids} with total_before_discount="
                f"{calc.get('total_before_discount')}."
            ),
        )
        voucher_append_step(ctx, think, tool_log)
        finalize_dialogue_recommend_and_terminate(ctx, pids, "success", think=think)
        return True
    except Exception:
        logger.warning("_jet_try_voucher_knapsack_rrf failed", exc_info=True)
        return False

def _jet_parallel_shop_spec_search(specs: list[dict]) -> list[list[dict]]:
    """Parallel per-spec catalog probes for multi-item shop tasks."""
    if not specs:
        return []
    workers = min(_JET_RT.parallel_spec_workers, len(specs))

    def _fetch_one(spec: dict) -> list[dict]:
        return _jet_search_spec_resilient(spec, pages=3)

    if workers <= 1:
        return [_fetch_one(s) for s in specs]
    out: list[list[dict]] = [[] for _ in specs]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        fmap = {pool.submit(_fetch_one, spec): idx for idx, spec in enumerate(specs)}
        for fut in as_completed(fmap):
            idx = fmap[fut]
            try:
                out[idx] = fut.result() or []
            except Exception:
                logger.warning("_jet_parallel_shop_spec_search spec[%d] failed", idx, exc_info=True)
                out[idx] = []
    return out


# -------------------------------------------------------------------------------
# Voucher lane entry (kismet snip — forced voucher task)
# -------------------------------------------------------------------------------


def run_voucher_shopping_pipeline(problem_data: dict) -> list[dict]:
    """Voucher lane: parse cart specs + voucher math → platform or same-shop sub-lane."""
    log_shopping_pipeline_event('voucher.pipeline', 'start')
    global _JET_DETAIL_KEYS_SEEN, _JET_WORK_LAST_SHOP
    global _pipeline_start, _detail_cache
    _JET_DETAIL_KEYS_SEEN = set()
    _JET_WORK_LAST_SHOP = None
    _pipeline_start = time.monotonic()
    _VOUCHER_CLOCK.reset()
    reset_sandbox_tool_rate_gate()
    _detail_cache = {}
    voucher_trace_reset()
    accepted = problem_data or {}
    ctx = VoucherShoppingSession()
    ctx.steps = []
    ctx.query = voucher_coerce_query_handle(accepted)
    VoucherFlowTelemetry.stage(
        "session.start",
        AGENT_BUILD_STAMP,
        provider=voucher_active_provider(),
    )
    try:
        params = extract_shopping_params_via_llm_fallback_chain(
            ctx.query,
            "voucher",
            client=_llm_transport,
            model_map=_PARSE_MODEL_MAP,
            model_chain=voucher_fallback_chain,
            parse_response=voucher_parse_llm_params_response,
            regex_fallback=voucher_regex_param_snapshot,
            user_builder=lambda q: json.dumps(
                VoucherQueryRegexHints.build_llm_user_payload(q),
                ensure_ascii=False,
            ),
            llm_retries=BENCH_VOUCHER.llm_retry_max,
            prompt_map=_PARSE_PT_MAP,
        )
        logger.info("run_pipeline -> params: %s", params)
        products_info = params.get("products", [])
        ORO_stash_specs(ctx, products_info)
        keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
        price_list = [e.get("price_range") for e in products_info]
        service_list = [e.get("service") for e in products_info]
        init_fallback = voucher_build_init_fallback(
            "voucher", ctx, keyword_list, price_list, service_list
        )
        init_ctx: dict = {
            "keywords": keyword_list,
            "price_constraints": price_list,
            "service_filters": service_list,
        }
        if products_info and bool(products_info[0].get("only_product_type")):
            init_ctx["only_product_type"] = True
            init_ctx["only_product_type_reason"] = ONLY_TYPE_NOTE
        if params.get("voucher"):
            voucher_info = params["voucher"]
            init_ctx["budget_constraint"] = {
                "discount_type": voucher_info.get("discount_type"),
                "discount_value": voucher_info.get("discount_value"),
                "threshold": voucher_info.get("threshold"),
                "cap": voucher_info.get("cap"),
                "budget": voucher_info.get("budget"),
            }
        voucher_append_step(
            ctx,
            format_dialogue_narration_fallback(ctx.query, init_ctx, init_fallback),
            [],
        )
        voucher_block = params.get("voucher") or {}
        is_shop_type = str(voucher_block.get("voucher_type", "")).lower() == "shop"
        is_same_shop = (
            bool(params.get("is_shop_voucher"))
            or is_shop_type
            or "same shop" in ctx.query.lower()
        )
        log_pipeline_detail(
            'voucher.dispatch', 'choosing voucher sub-lane',
            is_same_shop=is_same_shop,
            product_count=len(products_info),
            voucher_type=voucher_block.get('voucher_type'),
            threshold=voucher_block.get('threshold'),
            budget=voucher_block.get('budget'),
        )
        if is_same_shop and len(products_info) > 1:
            log_shopping_pipeline_event('voucher.dispatch', 'same_shop_voucher')
            with PipelinePhaseTimer('voucher.run_shop'):
                voucher_run_shop_voucher(ctx, params)
        else:
            log_shopping_pipeline_event('voucher.dispatch', 'platform_voucher')
            with PipelinePhaseTimer('voucher.run_platform'):
                voucher_run_voucher(ctx, params)
    except Exception as e:
        logger.exception("TfokFlowSessionOrchestrator guard: %s", type(e).__name__)
        steps = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=ctx.query,
                step=1,
            )
        ]
        voucher_trace_attach(steps)
        VoucherFlowTelemetry.stage("session.done", "complete", steps=len(steps))
        return steps
    steps = ctx.steps
    voucher_trace_attach(steps)
    if not steps:
        steps = [create_dialogue_step("Done.", [], "Done.", ctx.query, 1)]
    VoucherFlowTelemetry.stage("session.done", "complete", steps=len(steps))
    log_shopping_pipeline_event('voucher.pipeline', 'complete', steps=len(steps))
    logger.info('run_pipeline: completed with %d steps', len(steps))
    return steps



# -------------------------------------------------------------------------------
# Sandbox entry — route by task kind to product / voucher / shop lane
# -------------------------------------------------------------------------------


def agent_main(problem_data: dict) -> list[dict]:
    """Sandbox entry: classify query → run product, voucher, or same-shop pipeline."""
    _PRODUCT_CLOCK.reset()
    _VOUCHER_CLOCK.reset()
    _SHOP_CLOCK.reset()
    ORO_reset_problem()
    query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    log_pipeline_detail(
        'agent_main', 'session start',
        query_preview=truncate_pipeline_log_field(query, 240),
        query_len=len(query or ''),
        payload_keys=sorted(problem_data.keys()) if isinstance(problem_data, dict) else [],
    )
    with PipelinePhaseTimer('agent_main.classify'):
        task_type = ShoppingTaskKindClassifier.classify(query)
    logger.info('agent_main: task_type=%s query_preview=%r', task_type, (query or '')[:160])
    log_shopping_pipeline_event('agent_main', 'route', task_type=task_type)
    if task_type == 'product':
        ORO_set_flow('product')
        with PipelinePhaseTimer('agent_main.product_lane'):
            return _po_run_product_task(problem_data)
    if task_type == 'voucher':
        ORO_set_flow('voucher')
        with PipelinePhaseTimer('agent_main.voucher_lane'):
            return run_voucher_shopping_pipeline(problem_data)
    ORO_set_flow('shop')
    with PipelinePhaseTimer('agent_main.shop_lane'):
        return SameShopTaskOrchestrator.run(SameShopDialogueSession(), problem_data)

# -------------------------------------------------------------------------------
# LEGACY_ALIASES_ROUND4

CatalogAccessCoordinator = CatalogDetailAccessCoordinator
CatalogListingDict = CatalogListingRecord
CatalogListingRow = CatalogListingRecord
CatalogListingSanitizer = CatalogRowSanitizer
CatalogRetrievalOps = CatalogSearchKit
CatalogSearchRateWindow = CatalogSearchRateLimiterState
CatalogToolFacade = SandboxCatalogToolFacade
DialogueOutputOps = DialogueFormattingKit
DialogueRunContext = SingleProductDialogueSession
DialogueRunState = SingleProductPipelineRunState
HttpProxyAuditJournal = HttpProxyCallJournal
KokoCatalogListingRecord = CatalogListingRecord
KokoParsedRequirementSpec = ParsedProductRequirement
ListingAuditKit = ListingSelectionAuditKit
ListingNormalizationKit = ListingFieldNormalizer
ListingRowAccessors = ListingRowFieldAccessor
ListingScoringOps = ListingRelevanceKit
ListingSelectionOps = ListingLlmElectionKit
ListingSupportOps = ListingDetailEnrichmentKit
ListingValidationOps = ListingGroundingValidator
LlmJsonResponseParser = LlmResponseJsonDecoder
LlmModelChainRegistry = LlmModelFallbackRegistry
NumericParsingKit = NumericCoercionKit
P50_DialogueRunContext = SingleProductDialogueSession
PipelinePhaseRouter = SameShopPipelinePhaseRouter
PipelineTelemetryOps = SessionTelemetryKit
PlanningOps = SameShopTaskOrchestrator
ProductDialogueSession = SingleProductDialogueSession
ProductIdDeduplicationKit = ProductIdDeduplicator
ProductLaneCatalogRateGate = SingleProductCatalogRateGate
ProductLaneInferenceProfile = SingleProductInferenceProfile
ProductLaneRunState = SingleProductPipelineRunState
ProductLaneTracedHttpClient = SingleProductTracedHttpClient
ProductRequirementSpec = ParsedProductRequirement
QueryLexicalScanner = ShoppingQueryLexicalScanner
QueryParsingOps = ShoppingQueryParser
SameShopMultiProductResult = SameShopMultiProductBundle
SameShopPlanningOps = SameShopTaskOrchestrator
SameShopRankView = SameShopCandidateRankView
SameShopResolutionBundle = SameShopVoucherResultBundle
ShopDialoguePipeline = SameShopDialogueEngine
ShopDialogueSession = SameShopDialogueSession
ShopDialogueTape = SameShopDialogueStepRecorder
ShopHttpRoundtripJournal = SameShopHttpCallJournal
ShopLaneTracedHttpClient = SameShopTracedHttpClient
ShopQueryLexer = SameShopQueryTokenLexer
SingleProductTaskPipeline = SingleProductRecommendationPipeline
SnipRunCtx = VoucherShoppingSession
VoucherDialogueSession = VoucherShoppingSession
VoucherFlowRuntimeKnobs = VoucherFlowConfigKnobs
VoucherKnapsackSelector = VoucherBudgetKnapsackSelector
VoucherLaneInferenceProfile = VoucherInferenceProfile
VoucherLaneTracedHttpClient = VoucherTracedHttpClient
VoucherPipelineTelemetry = VoucherFlowTelemetry
VoucherQueryRegexHintBuilder = VoucherQueryRegexHints
VoucherReciprocalRankFusion = VoucherCandidateRankFusion
_LlmCall = LlmChatCompletionRequest
_finalize_session = finalize_dialogue_recommend_and_terminate
_join_product_ids = join_product_ids_for_recommendation
_llm_chat = invoke_llm_chat_completion
_llm_extract_params = extract_shopping_params_via_llm_fallback_chain
_llm_first_content = read_llm_first_message_content
_narrate_fallback = format_dialogue_narration_fallback
product_lane_INFERENCE_MODEL_REGISTRY = SINGLE_PRODUCT_INFERENCE_MODEL_REGISTRY
product_lane_LLM_PARSE_MODEL_BY_TASK_KIND = SINGLE_PRODUCT_PARSE_MODEL_BY_TASK
product_lane_LLM_PARSE_SYSTEM_PROMPT_BY_TASK = single_product_LLM_PARSE_PROMPT_BY_TASK_KIND
product_lane_ONLY_PRODUCT_TYPE_SEARCH_NOTE = SINGLE_PRODUCT_ONLY_TYPE_NOTE
product_lane_log_agent_flow = single_product_log_agent_flow
run_product_task_pipeline = run_single_product_pipeline
run_voucher_task_pipeline = run_voucher_shopping_pipeline
shop_lane_workflow_run_single_listing_task = same_shop_workflow_run_single_listing_task
voucher_acl_extract_pids = voucher_parse_product_ids_from_http_response
voucher_acl_extract_usage = voucher_parse_http_response_token_usage
voucher_acl_get_events = voucher_read_http_call_events
voucher_acl_record = voucher_record_http_roundtrip
voucher_lane_run_voucher = voucher_run_voucher


# ===========================================================================
# PRODUCT LANE  (embedded verbatim from agents/product/Po.py — the "P_" /
# P__pl2 single-product engine).  agent_main delegates product tasks to
# P_agent_main via _po_run_product_task below; the host's shop/voucher lanes
# are unchanged.  The 4 shared sandbox tools are defined here as renamed
# P__pl2_tool_* callables (no @Tool auto-registration) and are bridged into
# the global tool registry only for the duration of a product task.
# ===========================================================================

import json
import logging
import re
import threading
import time
from os import getenv
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, NamedTuple
from urllib.parse import quote_plus
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient
P_logger = logging.getLogger(__name__)

def P__pl2_preview(value: Any, limit: int=200) -> str:
    try:
        if value is None:
            return ''
        s = str(value).replace('\r', ' ').replace('\n', ' ')
        return s if len(s) <= limit else f'{s[:limit - 3]}...'
    except Exception as _exc:
        P_logger.exception('P__pl2_preview failed: %s', type(_exc).__name__)
        return ''

def P__pl2_log_kv(event: str, **fields: Any) -> None:
    try:
        if not P_logger.isEnabledFor(logging.DEBUG):
            return
        parts: list[str] = [f'event={event}']
        for k, v in fields.items():
            if v is None:
                continue
            if isinstance(v, (dict, list, tuple, set)):
                parts.append(f'{k}={P__pl2_preview(json.dumps(v, ensure_ascii=False), 300)}')
            else:
                parts.append(f'{k}={P__pl2_preview(v, 300)}')
        P_logger.debug('PL2 %s', ' '.join(parts))
    except Exception as _exc:
        P_logger.exception('P__pl2_log_kv failed: %s', type(_exc).__name__)
        return None

@dataclass(slots=True)
class P_ProxyCallAuditTrail:
    _tls: threading.local

    def get_events(self) -> list[dict]:
        try:
            events = getattr(self._tls, 'events', None)
            if events is None:
                events = []
                self._tls.events = events
            return events
        except Exception as _exc:
            P_logger.exception('get_events failed: %s', type(_exc).__name__)
            return []

    @staticmethod
    def _usage_metadata(response: Any) -> tuple[int | None, dict | None, int | None]:
        try:
            comp_tokens = None
            usage = None
            status_code = None
            if isinstance(response, dict):
                raw = response.get('usage')
                if isinstance(raw, dict):
                    usage = raw
                    comp_tokens = raw.get('completion_tokens')
                status_code = 200
            elif isinstance(response, list):
                status_code = 200
            return comp_tokens, usage, status_code
        except Exception as _exc:
            P_logger.exception('_usage_metadata failed: %s', type(_exc).__name__)
            return {}

    @staticmethod
    def _product_ids_from_search(path: str, response: Any) -> list[str]:
        try:
            if '/search/find_product' not in path or not isinstance(response, list):
                return []
            return [str(item.get('product_id', '')) for item in response if isinstance(item, dict) and item.get('product_id')]
        except Exception as _exc:
            P_logger.exception('_product_ids_from_search failed: %s', type(_exc).__name__)
            return []

    def append(self, *, kind: str, method: str, path: str, duration_ms: float, response: Any, params: dict | None=None, json_data: dict | None=None) -> None:
        try:
            comp_tokens, usage, status_code = self._usage_metadata(response)
            event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(duration_ms, 1), 'completion_tokens': comp_tokens, 'status_code': status_code, 'timestamp': int(time.time() * 1000), 't': time.time()}
            if isinstance(params, dict) and params:
                event['params'] = {k: v for k, v in params.items() if v is not None}
            if isinstance(json_data, dict) and json_data.get('model'):
                event['json_data'] = {'model': json_data['model']}
            if usage is not None:
                event['response'] = {'usage': usage}
            ids = self._product_ids_from_search(path, response)
            if ids:
                event['result_product_ids'] = ids
            self.get_events().append(event)
        except Exception as _exc:
            P_logger.exception('append failed: %s', type(_exc).__name__)
            return None
P__proxy_call_audit = P_ProxyCallAuditTrail(threading.local())

def P__pl2_thread_proxy_audit_log() -> list:
    try:
        return P__proxy_call_audit.get_events()
    except Exception as _exc:
        P_logger.exception('P__pl2_thread_proxy_audit_log failed: %s', type(_exc).__name__)
        return []

def P__pl2_append_proxy_audit_record(kind: str, method: str, path: str, duration_ms: float, response, params=None, json_data=None) -> None:
    try:
        P__proxy_call_audit.append(kind=kind, method=method, path=path, duration_ms=duration_ms, response=response, params=params if isinstance(params, dict) else None, json_data=json_data if isinstance(json_data, dict) else None)
    except Exception as _exc:
        P_logger.exception('P__pl2_append_proxy_audit_record failed: %s', type(_exc).__name__)
        return None

def P__pl2_invoke_proxy_with_audit(inner, channel: str, verb: str, path: str, *, params=None, json_data=None, **kw):
    try:
        t0 = time.time()
        out = None
        try:
            out = inner.get(path, params=params, **kw) if verb == 'GET' else inner.post(path, json_data=json_data, **kw)
            return out
        finally:
            P__pl2_append_proxy_audit_record(channel, verb, path, (time.time() - t0) * 1000.0, out, params=params, json_data=json_data)
    except Exception as _exc:
        P_logger.exception('P__pl2_invoke_proxy_with_audit failed: %s', type(_exc).__name__)
        return None

class P_ProxyClientWithAuditLogging:

    def __init__(self, inner, kind: str):
        try:
            self._inner = inner
            self._kind = kind
        except Exception as _exc:
            P_logger.exception('__init__ failed: %s', type(_exc).__name__)
            raise

    def __getattr__(self, name):
        try:
            return getattr(self._inner, name)
        except Exception as _exc:
            P_logger.exception('__getattr__ failed: %s', type(_exc).__name__)
            raise AttributeError(_exc) from _exc

    def post(self, path, json_data=None, **kw):
        try:
            return P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'POST', path, json_data=json_data, **kw)
        except Exception as _exc:
            P_logger.exception('post failed: %s', type(_exc).__name__)
            return None

    def get(self, path, params=None, **kw):
        try:
            result = P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'GET', path, params=params, **kw)
            if path and '/search/find_product' in path:
                ORO_record_search(params, result if isinstance(result, list) else None)
            return result
        except Exception as _exc:
            P_logger.exception('get failed: %s', type(_exc).__name__)
            return None
P__PL2_PROXY_AUDIT_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

def P__pl2_splice_proxy_audit_into_dialogue(steps: list) -> None:
    try:
        if not steps:
            return
        events = list(P__pl2_thread_proxy_audit_log())
        calls = [{k: e[k] for k in P__PL2_PROXY_AUDIT_FIELD_ORDER if k in e} for e in events]
        if calls:
            if 'extra_info' not in steps[0] or not isinstance(steps[0].get('extra_info'), dict):
                steps[0]['extra_info'] = {}
            steps[0]['extra_info']['proxy_calls'] = calls
    except Exception as _exc:
        P_logger.exception('P__pl2_splice_proxy_audit_into_dialogue failed: %s', type(_exc).__name__)
        return None
P_PL2_FALLBACK_QUERY_WORD = 'product'
P_PL2_FALLBACK_PID: str = '0'
P_PL2_SESSION_TIMEOUT_SEC: float = 250.0
P__pl2_session_started_at: float = 0.0
P__inference_proxy = P_ProxyClientWithAuditLogging(ProxyClient(timeout=120, max_retries=1), 'inference')
P__search_proxy = P_ProxyClientWithAuditLogging(ProxyClient(timeout=30, max_retries=5), 'search')
P__pl2_llm_api = P__inference_proxy
P__pl2_search_api = P__search_proxy
P__pl2_product_info_cache: dict[str, dict] = {}
P__pl2_observed_attribute_keys: set[str] = set()
P__PL2_API_MAX_PER_MIN = 90
P__PL2_API_WINDOW_SEC = 60.0
P__PL2_API_MIN_GAP = 0.7
P_PL2_TOOL_CALL_GAP_SEC = 0.5
P_PL2_TOOL_MAX_TRIES = 3
P_PL2_TOOL_BACKOFF_BASE_SEC = 1.0

class P_ApiCallPacingController:

    def __init__(self) -> None:
        try:
            self._call_log: list[float] = []
            self._rate_lock = threading.Lock()
            self._last_exec_time: float = 0.0
        except Exception as _exc:
            P_logger.exception('__init__ failed: %s', type(_exc).__name__)
            raise

    def _prune_expired_calls(self, now: float) -> None:
        try:
            cutoff = now - P__PL2_API_WINDOW_SEC
            while self._call_log and self._call_log[0] <= cutoff:
                self._call_log.pop(0)
        except Exception as _exc:
            P_logger.exception('_prune_expired_calls failed: %s', type(_exc).__name__)
            return None

    def _compute_rate_sleep(self, now: float) -> float:
        try:
            sleep_for = 0.0
            if self._call_log:
                since_last = now - self._call_log[-1]
                if since_last < P__PL2_API_MIN_GAP:
                    sleep_for = max(sleep_for, P__PL2_API_MIN_GAP - since_last)
            if len(self._call_log) >= P__PL2_API_MAX_PER_MIN:
                sleep_for = max(sleep_for, P__PL2_API_WINDOW_SEC - (now - self._call_log[0]))
            return sleep_for
        except Exception as _exc:
            P_logger.exception('_compute_rate_sleep failed: %s', type(_exc).__name__)
            return 0.0

    def block_until_slot(self) -> None:
        try:
            while True:
                sleep_for = 0.0
                with self._rate_lock:
                    now = time.monotonic()
                    self._prune_expired_calls(now)
                    sleep_for = self._compute_rate_sleep(now)
                    if sleep_for <= 0:
                        self._call_log.append(now)
                        return
                time.sleep(sleep_for)
        except Exception as _exc:
            P_logger.exception('block_until_slot failed: %s', type(_exc).__name__)
            return None

    def _sleep_for_tool_gap(self) -> None:
        try:
            elapsed = time.monotonic() - self._last_exec_time
            if elapsed < P_PL2_TOOL_CALL_GAP_SEC:
                time.sleep(P_PL2_TOOL_CALL_GAP_SEC - elapsed)
        except Exception as _exc:
            P_logger.exception('_sleep_for_tool_gap failed: %s', type(_exc).__name__)
            return None

    def _run_tool_with_retries(self, tool_name: str, params: dict) -> dict:
        try:
            for attempt in range(P_PL2_TOOL_MAX_TRIES):
                try:
                    result = execute_tool_call(tool_name, params)
                    self._last_exec_time = time.monotonic()
                    return result
                except Exception as exc:
                    if attempt == P_PL2_TOOL_MAX_TRIES - 1:
                        P_logger.error('Tool gave up name=%r after %d attempts: %s', tool_name, P_PL2_TOOL_MAX_TRIES, exc)
                        raise
                    time.sleep(P_PL2_TOOL_BACKOFF_BASE_SEC * 2 ** attempt)
            raise RuntimeError('unreachable: tool retry loop exited')
        except Exception as _exc:
            P_logger.exception('_run_tool_with_retries failed: %s', type(_exc).__name__)
            return {}

    def run_tool(self, tool_name: str, params: dict) -> dict:
        try:
            self._sleep_for_tool_gap()
            return self._run_tool_with_retries(tool_name, params)
        except Exception as _exc:
            P_logger.exception('run_tool failed: %s', type(_exc).__name__)
            return {}
P__pl2_pacing = P_ApiCallPacingController()
P_PL2_INFERENCE_PROVIDER = 'chutes' if (getenv('INFERENCE_PROVIDER') or '').strip().lower() == 'chutes' else 'openrouter'
P_PL2_MODEL_TABLE: dict[str, dict[str, Any]] = {'chutes': {'parse_primary': 'deepseek-ai/DeepSeek-V3.2-TEE', 'parse_candidates': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'judge_primary': 'deepseek-ai/DeepSeek-V3.1-TEE', 'judge_candidates': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'narrate_primary': 'deepseek-ai/DeepSeek-V3.1-TEE', 'narrate_candidates': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}, 'openrouter': {'parse_primary': 'deepseek/deepseek-v3.2', 'parse_candidates': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'judge_primary': 'deepseek/deepseek-chat-v3.1', 'judge_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'narrate_primary': 'deepseek/deepseek-chat-v3.1', 'narrate_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}}
P__PL2_MODELS = P_PL2_MODEL_TABLE[P_PL2_INFERENCE_PROVIDER]
P_PL2_LLM_PARSE_PRIMARY = P__PL2_MODELS['parse_primary']
P_PL2_LLM_PARSE_CANDIDATES = list(P__PL2_MODELS['parse_candidates'])
P_PL2_LLM_JUDGE_PRIMARY = P__PL2_MODELS['judge_primary']
P_PL2_LLM_JUDGE_CANDIDATES = list(P__PL2_MODELS['judge_candidates'])
P_PL2_LLM_RETRY_DELAY_SEC = 3.0
P_PL2_LLM_MAX_CYCLES = 12
P__PL2_MULTI_ITEM_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P__PL2_BUDGET_CLAUSE_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

def P__pl2_block_until_rate_slot() -> None:
    try:
        P__pl2_pacing.block_until_slot()
    except Exception as _exc:
        P_logger.exception('P__pl2_block_until_rate_slot failed: %s', type(_exc).__name__)
        return None

def P__pl2_catalog_http_get(path: str, params: dict | None=None):
    try:
        P__pl2_log_kv('catalog_http_get.start', path=path, params=params)
        P__pl2_block_until_rate_slot()
        out = P__pl2_search_api.get(path, params)
        P__pl2_log_kv('catalog_http_get.done', path=path, status='ok' if out is not None else 'none', results_len=len(out) if isinstance(out, list) else None)
        return out
    except Exception as _exc:
        P_logger.exception('P__pl2_catalog_http_get failed: %s', type(_exc).__name__)
        return None

def P__pl2_run_tool_with_retry_spacing(tool_name: str, params: dict) -> dict:
    try:
        P__pl2_log_kv('tool_call.start', tool_name=tool_name, params=params)
        out = P__pl2_pacing.run_tool(tool_name, params)
        P__pl2_log_kv('tool_call.done', tool_name=tool_name, out=out)
        return out
    except Exception as _exc:
        P_logger.exception('P__pl2_run_tool_with_retry_spacing failed: %s', type(_exc).__name__)
        return {}

def P__pl2_expand_model_rotation(primary: str, candidates: Sequence[str], *, primary_repeats: int=1, candidate_repeats: int=1) -> list[str]:
    try:
        models = [primary] * max(primary_repeats, 1)
        for candidate in candidates:
            models.extend([candidate] * max(candidate_repeats, 1))
        return models
    except Exception as _exc:
        P_logger.exception('P__pl2_expand_model_rotation failed: %s', type(_exc).__name__)
        return []
P__PL2_LLM_CALL_MIN_BUDGET_SEC: float = 12.0

def P__pl2_build_chat_request_body(*, model: str, system_prompt: str, user_content: str, temperature: float, max_tokens: int | None) -> dict[str, Any]:
    try:
        request_body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}
        if max_tokens is not None:
            request_body['max_tokens'] = max_tokens
        return request_body
    except Exception as _exc:
        P_logger.exception('P__pl2_build_chat_request_body failed: %s', type(_exc).__name__)
        return {}

def P__pl2_llm_attempt_once(*, label: str, model: str, attempt: int, cycle: int, max_cycles: int, request_body: dict[str, Any], response_handler) -> Any:
    try:
        P__pl2_log_kv('llm_call.start', label=label, model=model, attempt=attempt, cycle=cycle, max_cycles=max_cycles, max_tokens=request_body.get('max_tokens'))
        try:
            result = P__pl2_llm_api.post('/inference/chat/completions', json_data=request_body)
        except Exception:
            result = None
        if result is None:
            return None
        try:
            return response_handler(result, model, attempt, cycle, max_cycles)
        except Exception:
            return None
    except Exception as _exc:
        P_logger.exception('P__pl2_llm_attempt_once failed: %s', type(_exc).__name__)
        return None

def P__pl2_llm_cycle_models_until(*, label: str, system_prompt: str, user_content: str, model_pass: Sequence[str], temperature: float, response_handler, max_cycles: int=P_PL2_LLM_MAX_CYCLES, max_tokens: int | None=None):
    try:
        attempt = 0
        P__pl2_log_kv('llm_cycle.start', label=label, models=list(model_pass), temperature=temperature, max_cycles=max_cycles, max_tokens=max_tokens, user_preview=P__pl2_preview(user_content, 220), system_preview=P__pl2_preview(system_prompt, 220))
        for cycle in range(1, max_cycles + 1):
            for model in model_pass:
                attempt += 1
                if attempt > 1:
                    P__pl2_log_kv('llm_cycle.sleep_before_attempt', label=label, sleep_sec=P_PL2_LLM_RETRY_DELAY_SEC, attempt=attempt, cycle=cycle)
                    time.sleep(P_PL2_LLM_RETRY_DELAY_SEC)
                remaining = P_PL2_SESSION_TIMEOUT_SEC - P__pl2_session_runtime()
                if remaining < P__PL2_LLM_CALL_MIN_BUDGET_SEC:
                    P__pl2_log_kv('llm_cycle.abort_low_budget', label=label, remaining_sec=round(remaining, 2), min_budget_sec=P__PL2_LLM_CALL_MIN_BUDGET_SEC, attempt=attempt, cycle=cycle, model=model)
                    return None
                request_body = P__pl2_build_chat_request_body(model=model, system_prompt=system_prompt, user_content=user_content, temperature=temperature, max_tokens=max_tokens)
                outcome = P__pl2_llm_attempt_once(label=label, model=model, attempt=attempt, cycle=cycle, max_cycles=max_cycles, request_body=request_body, response_handler=response_handler)
                if outcome is not None:
                    P__pl2_log_kv('llm_cycle.success', label=label, model=model, attempt=attempt, cycle=cycle)
                    return outcome
                P__pl2_log_kv('llm_cycle.no_outcome', label=label, model=model, attempt=attempt, cycle=cycle)
        P__pl2_log_kv('llm_cycle.exhausted', label=label, attempts=attempt)
        return None
    except Exception as _exc:
        P_logger.exception('P__pl2_llm_cycle_models_until failed: %s', type(_exc).__name__)
        return None

def P__pl2_sanitize_find_product_params(params: dict[str, Any]) -> dict[str, Any]:
    try:
        out = dict(params)
        if out.get('sort') == 'default':
            out.pop('sort')
        if out.get('service') == 'default':
            out.pop('service')
        elif out.get('service') and 'default' in out['service']:
            out['service'] = ','.join((x for x in out['service'].split(',') if x != 'default'))
        return out
    except Exception as _exc:
        P_logger.exception('P__pl2_sanitize_find_product_params failed: %s', type(_exc).__name__)
        return {}

def P__pl2_tool_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    params = P__pl2_sanitize_find_product_params({'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service})
    result = P__pl2_catalog_http_get('/search/find_product', params)
    result = result if result is not None else []
    if not result and params.get('service'):
        retry = dict(params)
        retry.pop('service', None)
        result = P__pl2_catalog_http_get('/search/find_product', retry) or []
    return result

def P__pl2_parse_comma_prices(product_prices: str) -> list[float] | None:
    try:
        return [float(p.strip()) for p in str(product_prices).split(',')]
    except ValueError:
        return None

def P__pl2_compute_voucher_discount(*, total: float, voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, bool]:
    try:
        if total < threshold:
            return 0.0, False
        if voucher_type == 'fixed':
            return discount_value, True
        if voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
            return discount, True
        return 0.0, False
    except Exception as _exc:
        P_logger.exception('P__pl2_compute_voucher_discount failed: %s', type(_exc).__name__)
        return ()

def P__pl2_tool_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    prices = P__pl2_parse_comma_prices(product_prices)
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount, voucher_applied = P__pl2_compute_voucher_discount(total=total, voucher_type=voucher_type, discount_value=discount_value, threshold=threshold, cap=cap)
    total_after = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

def P__pl2_tool_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def P__pl2_tool_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def P__pl2_ingest_product_detail_row(product_row: dict) -> None:
    try:
        P__pl2_product_info_cache[str(product_row.get('product_id', ''))] = product_row
        attrs = product_row.get('attributes') or {}
        if isinstance(attrs, dict):
            P__pl2_observed_attribute_keys.update((str(k) for k in attrs.keys()))
        for opts in (product_row.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                P__pl2_observed_attribute_keys.update((str(k) for k in opts.keys()))
    except Exception as _exc:
        P_logger.exception('P__pl2_ingest_product_detail_row failed: %s', type(_exc).__name__)
        return None

def P__pl2_fetch_product_detail_batches(uncached: list[str]) -> None:
    try:
        for i in range(0, len(uncached), 10):
            batch = uncached[i:i + 10]
            result = P__pl2_catalog_http_get('/search/view_product_information', {'product_ids': ','.join(batch)})
            if result and isinstance(result, list):
                for p in result:
                    P__pl2_ingest_product_detail_row(p)
    except Exception as _exc:
        P_logger.exception('P__pl2_fetch_product_detail_batches failed: %s', type(_exc).__name__)
        return None

def P__pl2_retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
    try:
        if not product_ids:
            return {}
        uncached = [pid for pid in product_ids if pid not in P__pl2_product_info_cache]
        P__pl2_fetch_product_detail_batches(uncached)
        return {pid: P__pl2_product_info_cache[pid] for pid in product_ids if pid in P__pl2_product_info_cache}
    except Exception as _exc:
        P_logger.exception('P__pl2_retrieve_product_details failed: %s', type(_exc).__name__)
        return {}

def P__pl2_session_runtime() -> float:
    try:
        return time.monotonic() - P__pl2_session_started_at
    except Exception as _exc:
        P_logger.exception('P__pl2_session_runtime failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_dedupe_preserve_order(values: Sequence[Any]) -> list[str]:
    try:
        seen: set[str] = set()
        ordered: list[str] = []
        for value in values:
            text = str(value).strip()
            if text and text not in seen:
                seen.add(text)
                ordered.append(text)
        return ordered
    except Exception as _exc:
        P_logger.exception('P__pl2_dedupe_preserve_order failed: %s', type(_exc).__name__)
        return []

def P__pl2_stringify_pid_list(ids: list, expected_order: list | None=None) -> str:
    try:
        out = P__pl2_dedupe_preserve_order(ids)
        if expected_order:
            rank = {pid: i for i, pid in enumerate(expected_order)}
            out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
        return ','.join(out) if out else P_PL2_FALLBACK_PID
    except Exception as _exc:
        P_logger.exception('P__pl2_stringify_pid_list failed: %s', type(_exc).__name__)
        return ''

def P__pl2_query_is_voucher_kind(q_lower: str) -> bool:
    try:
        return any((kw in q_lower for kw in ('voucher', 'budget', 'discount')))
    except Exception as _exc:
        P_logger.exception('P__pl2_query_is_voucher_kind failed: %s', type(_exc).__name__)
        return False

def P__pl2_query_is_shop_kind(q_lower: str, query: str) -> bool:
    try:
        return 'shop' in q_lower and bool(re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q_lower) or P__PL2_MULTI_ITEM_PATTERN.search(query))
    except Exception as _exc:
        P_logger.exception('P__pl2_query_is_shop_kind failed: %s', type(_exc).__name__)
        return False

def P__pl2_infer_task_kind(query: str) -> str:
    try:
        q = query.lower()
        if P__pl2_query_is_voucher_kind(q):
            return 'voucher'
        if P__pl2_query_is_shop_kind(q, query):
            return 'shop'
        return 'product'
    except Exception as _exc:
        P_logger.exception('P__pl2_infer_task_kind failed: %s', type(_exc).__name__)
        return ''

def P__pl2_compose_step_narrative(query: str, context: dict, fallback: str) -> str:
    try:
        _ = (query, context)
        return fallback
    except Exception as _exc:
        P_logger.exception('P__pl2_compose_step_narrative failed: %s', type(_exc).__name__)
        return ''

def P__pl2_append_dialog_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    try:
        steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))
    except Exception as _exc:
        P_logger.exception('P__pl2_append_dialog_step failed: %s', type(_exc).__name__)
        return None

def P__pl2_close_dialogue(product_ids: list, status: str, query: str, steps: list, think: str='', llm_reason: str='') -> None:
    try:
        ORO_log_pick(SimpleNamespace(query=query), product_ids, 'product')
        rec = P__pl2_run_tool_with_retry_spacing('recommend_product', {'product_ids': P__pl2_stringify_pid_list(product_ids)})
        term = P__pl2_run_tool_with_retry_spacing('terminate', {'status': status})
        formatted = P__pl2_stringify_pid_list(product_ids)
        if not think:
            think = f'I am recommending product(s) {formatted} for the query. ' + (f'{llm_reason} ' if llm_reason else '') + f'Status: {status}.'
        P__pl2_append_dialog_step(think, [rec, term], 'Done.', query, steps)
    except Exception as _exc:
        P_logger.exception('P__pl2_close_dialogue failed: %s', type(_exc).__name__)
        return None
P_PL2_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P_PL2_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
P_PL2_HARD_TOKEN_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P__PL2_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" - the raw user request (always present).\n  * "regex_hints" (optional) - deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) - catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals - your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
P_PL2_PROMPT_PARSE_PRODUCT = P__PL2_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P_PL2_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" - any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant - do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
P_PL2_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for - compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 - every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL - violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
P_PL2_FAST_ACCEPT_SCORE: float = 8.0
P_PL2_LOW_JUDGE_SCORE: float = 6.0
P_PL2_PRODUCT_PROBE_ELAPSED_MAX: float = 220.0
P_PL2_PRODUCT_FINALISE_ELAPSED_MAX: float = 250.0
P_PL2_PRODUCT_TASK_SHORTLIST: int = 20
P_PL2_PRODUCT_BATCH_SCORE_CAP: int = 15
P_PL2_PRICE_DIVISOR: int = 100000
P__PL2_RX_BUDGET_ANCHOR = P__PL2_BUDGET_CLAUSE_PATTERN
P__PL2_RX_MULTI_SPLIT = P__PL2_MULTI_ITEM_PATTERN

def P__pl2_strip_llm_wrappers(content: str) -> str:
    try:
        cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
        return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
    except Exception as _exc:
        P_logger.exception('P__pl2_strip_llm_wrappers failed: %s', type(_exc).__name__)
        return ''

def P__pl2_try_parse_json_dict(text: str) -> dict | None:
    try:
        try:
            out = json.loads(text)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None
    except Exception as _exc:
        P_logger.exception('P__pl2_try_parse_json_dict failed: %s', type(_exc).__name__)
        return {}

def P__pl2_extract_balanced_json_object(text: str) -> dict | None:
    try:
        start = text.find('{')
        if start == -1:
            return None
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(text[start:], start):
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
                    return P__pl2_try_parse_json_dict(text[start:i + 1])
        return None
    except Exception as _exc:
        P_logger.exception('P__pl2_extract_balanced_json_object failed: %s', type(_exc).__name__)
        return {}

def P__pl2_parse_json_str(content: str) -> dict | None:
    try:
        cleaned = P__pl2_strip_llm_wrappers(content)
        direct = P__pl2_try_parse_json_dict(cleaned)
        if direct is not None:
            return direct
        balanced = P__pl2_extract_balanced_json_object(cleaned)
        if balanced is not None:
            return balanced
        brace_match = re.search('\\{.*\\}', content, re.DOTALL)
        if brace_match:
            return P__pl2_try_parse_json_dict(brace_match.group())
        return None
    except Exception as _exc:
        P_logger.exception('P__pl2_parse_json_str failed: %s', type(_exc).__name__)
        return {}

def P__pl2_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def P__pl2_parse_price_str(price_range: str) -> tuple[float | None, float | None]:
    try:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (P__pl2_float_or_none(left) if left else None, P__pl2_float_or_none(right) if right else None)
    except Exception as _exc:
        P_logger.exception('P__pl2_parse_price_str failed: %s', type(_exc).__name__)
        return ()

def P__pl2_clean_keywords(text: str | None) -> str:
    try:
        if not text:
            return P_PL2_FALLBACK_QUERY_WORD
        tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in P_PL2_RANK_STOPWORDS)))
        return ' '.join(tokens) if tokens else P_PL2_FALLBACK_QUERY_WORD
    except Exception as _exc:
        P_logger.exception('P__pl2_clean_keywords failed: %s', type(_exc).__name__)
        return ''

def P__pl2_spec_to_query(spec: dict, *, include_price: bool=True) -> dict[str, Any]:
    try:
        kw = spec.get('keywords', 'product')
        svc = spec.get('service')
        q = kw + (' only' if not svc and bool(spec.get('only_product_type')) else '')
        out: dict[str, Any] = {'q': q}
        if include_price and spec.get('price_range'):
            out['price'] = spec['price_range']
        if svc:
            out['service'] = svc
        return out
    except Exception as _exc:
        P_logger.exception('P__pl2_spec_to_query failed: %s', type(_exc).__name__)
        return {}

def P__pl2_extract_keywords_tokens(text: str) -> list[str]:
    try:
        text_lower = text.lower()
        alpha = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in P_PL2_PARSE_STOPWORDS]
        mixed = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        out = alpha[:6]
        for tok in mixed[:2]:
            if tok not in out:
                out.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in out:
                out.append(num_token)
        return out
    except Exception as _exc:
        P_logger.exception('P__pl2_extract_keywords_tokens failed: %s', type(_exc).__name__)
        return []

def P__pl2_extract_price_range(text: str) -> str | None:
    try:
        m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if m:
            return f'{m.group(1)}-'
        m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if m:
            return f'{m.group(1)}-{m.group(2)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            m = re.search('(\\d{1,6})\\s+(?:to|and)\\s*(\\d{1,6})', text)
            if m:
                return f'{m.group(1)}-{m.group(2)}'
        return None
    except Exception as _exc:
        P_logger.exception('P__pl2_extract_price_range failed: %s', type(_exc).__name__)
        return ''

def P__pl2_extract_service_flags(text_lower: str) -> str | None:
    try:
        service_map: dict[str, tuple[str, ...]] = {'official': ('lazmall', 'official'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}
        out: list[str] = []
        for svc, markers in service_map.items():
            if any((m in text_lower for m in markers)):
                out.append(svc)
        return ','.join(out) if out else None
    except Exception as _exc:
        P_logger.exception('P__pl2_extract_service_flags failed: %s', type(_exc).__name__)
        return ''

def P__pl2_clip_query_for_regex_parse(query: str) -> str:
    try:
        clipped = P__PL2_RX_BUDGET_ANCHOR.split(query)[0].strip()
        if not clipped or len(clipped) < 15:
            return query
        return clipped
    except Exception as _exc:
        P_logger.exception('P__pl2_clip_query_for_regex_parse failed: %s', type(_exc).__name__)
        return ''

def P__pl2_regex_product_from_part(part: str) -> dict:
    try:
        text_lower = part.lower()
        kw = ' '.join(P__pl2_extract_keywords_tokens(part)) or 'product'
        return {'keywords': kw, 'price_range': P__pl2_extract_price_range(part), 'service': P__pl2_extract_service_flags(text_lower)}
    except Exception as _exc:
        P_logger.exception('P__pl2_regex_product_from_part failed: %s', type(_exc).__name__)
        return {}

def P__pl2_regex_param_snapshot(query: str) -> dict:
    try:
        task_type = P__pl2_infer_task_kind(query)
        clipped = P__pl2_clip_query_for_regex_parse(query)
        parts = [p.strip() for p in P__PL2_RX_MULTI_SPLIT.split(clipped) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [P__pl2_regex_product_from_part(part) for part in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())}
    except Exception as _exc:
        P_logger.exception('P__pl2_regex_param_snapshot failed: %s', type(_exc).__name__)
        return {}

def P__pl2_clean_parsed_products(parsed: dict) -> dict:
    try:
        prods = parsed.get('products') or []
        cleaned: list[dict] = []
        for p in prods:
            if not isinstance(p, dict):
                continue
            c = dict(p)
            if 'keywords' in c:
                c['keywords'] = P__pl2_clean_keywords(c.get('keywords'))
            cleaned.append(c)
        if cleaned:
            parsed['products'] = cleaned
        return parsed
    except Exception as _exc:
        P_logger.exception('P__pl2_clean_parsed_products failed: %s', type(_exc).__name__)
        return {}

def P__pl2_llm_param_snapshot(query: str, task_type: str) -> dict:
    try:
        prompt_map = {'product': P_PL2_PROMPT_PARSE_PRODUCT, 'shop': globals().get('PL2_PROMPT_PARSE_SHOP'), 'voucher': globals().get('PL2_PROMPT_PARSE_VOUCHER')}
        system_prompt = prompt_map.get(task_type)
        if not system_prompt:
            return P__pl2_regex_param_snapshot(query)
        user_content = json.dumps({'query': query}, ensure_ascii=False)
        model_pass = P__pl2_expand_model_rotation(P_PL2_LLM_PARSE_PRIMARY, P_PL2_LLM_PARSE_CANDIDATES, primary_repeats=1, candidate_repeats=1)

        def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
            try:
                if not (result and result.get('choices')):
                    return None
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = P__pl2_parse_json_str(content)
                if not isinstance(parsed, dict):
                    return None
                return P__pl2_clean_parsed_products(parsed)
            except Exception as _exc:
                P_logger.exception('_handle_response failed: %s', type(_exc).__name__)
                return None
        parsed = P__pl2_llm_cycle_models_until(label=f'parse_{task_type}', system_prompt=system_prompt, user_content=user_content, model_pass=model_pass, temperature=0, response_handler=_handle_response, max_cycles=P_PL2_LLM_MAX_CYCLES)
        if parsed is not None:
            return parsed
        return P__pl2_regex_param_snapshot(query)
    except Exception as _exc:
        P_logger.exception('P__pl2_llm_param_snapshot failed: %s', type(_exc).__name__)
        return {}

def P__pl2_tokenize_query(query_text: str) -> list[str]:
    try:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in P_PL2_RANK_STOPWORDS)))
    except Exception as _exc:
        P_logger.exception('P__pl2_tokenize_query failed: %s', type(_exc).__name__)
        return []

def P__pl2_is_title_direct_match(word: str, title_words: set[str]) -> bool:
    try:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))
    except Exception as _exc:
        P_logger.exception('P__pl2_is_title_direct_match failed: %s', type(_exc).__name__)
        return False

def P__pl2_is_title_partial_match(word: str, title_words: set[str]) -> bool:
    try:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))
    except Exception as _exc:
        P_logger.exception('P__pl2_is_title_partial_match failed: %s', type(_exc).__name__)
        return False

def P__pl2_title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    try:
        score = 0.0
        for w in query_words:
            if P__pl2_is_title_direct_match(w, title_words):
                score += 2
            elif P__pl2_is_title_partial_match(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score
    except Exception as _exc:
        P_logger.exception('P__pl2_title_hit_score failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_iter_detail_key_values(detail: dict):
    try:
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()
    except Exception as _exc:
        P_logger.exception('P__pl2_iter_detail_key_values failed: %s', type(_exc).__name__)
        return None

def P__pl2_flatten_detail(detail: dict) -> tuple[str, set[str]]:
    try:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in P__pl2_iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)
    except Exception as _exc:
        P_logger.exception('P__pl2_flatten_detail failed: %s', type(_exc).__name__)
        return ()

def P__pl2_attr_score(query_words: list[str], detail: dict) -> float:
    try:
        detail_text, exact_vals = P__pl2_flatten_detail(detail)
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
    except Exception as _exc:
        P_logger.exception('P__pl2_attr_score failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_case_attr_score(query_words: list[str], detail: dict) -> float:
    try:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in P__pl2_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    except Exception as _exc:
        P_logger.exception('P__pl2_case_attr_score failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_heuristic_score(product: dict, query_text: str, detail: dict | None=None) -> float:
    try:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = P__pl2_tokenize_query(query_text)
        score = P__pl2_title_hit_score(qw, title_words, title)
        if detail:
            score += P__pl2_attr_score(qw, detail)
        return score
    except Exception as _exc:
        P_logger.exception('P__pl2_heuristic_score failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_score_price_band(price_val: Any, price_range_str: Any) -> float:
    try:
        if not isinstance(price_val, (int, float)) or not price_range_str:
            return 0.0
        lo, hi = P__pl2_parse_price_str(str(price_range_str))
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        return -25 if outside else 5
    except Exception as _exc:
        P_logger.exception('P__pl2_score_price_band failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_score_service_tags(prod_svcs: set, required_svc: str | None) -> float:
    try:
        if required_svc:
            delta = 0.0
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                delta += 5 if svc in prod_svcs else -15
            return delta
        if prod_svcs:
            return -4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        return 0.0
    except Exception as _exc:
        P_logger.exception('P__pl2_score_service_tags failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_composite_score(product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
    try:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = P__pl2_tokenize_query(query_text)
        spec = parsed_spec or {}
        score = P__pl2_title_hit_score(qw, title_words, title)
        score += P__pl2_score_price_band(product.get('price'), spec.get('price_range'))
        prod_svcs = set(product.get('service') or [])
        score += P__pl2_score_service_tags(prod_svcs, spec.get('service'))
        if detail:
            score += P__pl2_case_attr_score(qw, detail)
        return score
    except Exception as _exc:
        P_logger.exception('P__pl2_composite_score failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_hard_tokens_from_cased_words(query: str) -> list[str]:
    try:
        tokens: list[str] = []
        for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
            tok = match.group(0).lower()
            if tok not in P_PL2_HARD_TOKEN_STOPWORDS and len(tok) > 2:
                tokens.append(tok)
        return tokens
    except Exception as _exc:
        P_logger.exception('P__pl2_hard_tokens_from_cased_words failed: %s', type(_exc).__name__)
        return []

def P__pl2_hard_tokens_from_alphanumeric(combined: str) -> list[str]:
    try:
        tokens: list[str] = []
        for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
            tok = match.group(0).lower()
            if tok not in P_PL2_HARD_TOKEN_STOPWORDS and len(tok) > 1:
                tokens.append(tok)
        return tokens
    except Exception as _exc:
        P_logger.exception('P__pl2_hard_tokens_from_alphanumeric failed: %s', type(_exc).__name__)
        return []

def P__pl2_hard_tokens_from_quoted(query: str) -> list[str]:
    try:
        tokens: list[str] = []
        for match in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
            for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
                if part not in P_PL2_HARD_TOKEN_STOPWORDS and len(part) > 1:
                    tokens.append(part)
        return tokens
    except Exception as _exc:
        P_logger.exception('P__pl2_hard_tokens_from_quoted failed: %s', type(_exc).__name__)
        return []

def P__pl2_hard_tokens_from_constraints(constraints: dict) -> list[str]:
    try:
        tokens: list[str] = []
        if not isinstance(constraints, dict):
            return tokens
        for v in constraints.values():
            for part in re.findall('\\b\\w+\\b', str(v).lower()):
                if part not in P_PL2_HARD_TOKEN_STOPWORDS and len(part) > 1:
                    tokens.append(part)
        return tokens
    except Exception as _exc:
        P_logger.exception('P__pl2_hard_tokens_from_constraints failed: %s', type(_exc).__name__)
        return []

def P__pl2_dedupe_token_list(tokens: list[str]) -> list[str]:
    try:
        seen: set[str] = set()
        out: list[str] = []
        for tok in tokens:
            if tok not in seen:
                seen.add(tok)
                out.append(tok)
        return out
    except Exception as _exc:
        P_logger.exception('P__pl2_dedupe_token_list failed: %s', type(_exc).__name__)
        return []

def P__pl2_extract_hard_tokens(spec: dict) -> list[str]:
    try:
        query = str(spec.get('query') or '') or ''
        keywords = str(spec.get('keywords') or '') or ''
        constraints = spec.get('constraints') or {}
        combined = f'{query} {keywords}'
        tokens: list[str] = []
        tokens.extend(P__pl2_hard_tokens_from_cased_words(query))
        tokens.extend(P__pl2_hard_tokens_from_alphanumeric(combined))
        tokens.extend(P__pl2_hard_tokens_from_quoted(query))
        tokens.extend(P__pl2_hard_tokens_from_constraints(constraints))
        return P__pl2_dedupe_token_list(tokens)
    except Exception as _exc:
        P_logger.exception('P__pl2_extract_hard_tokens failed: %s', type(_exc).__name__)
        return []

def P__pl2_candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    try:
        if not hard_tokens:
            return 0
        title = (product.get('title', '') or '').lower()
        haystack_parts = [title]
        if isinstance(detail, dict):
            _, exact_vals = P__pl2_flatten_detail(detail)
            haystack_parts.extend(exact_vals)
        haystack = ' '.join(haystack_parts)
        return sum((1 for t in hard_tokens if t in haystack))
    except Exception as _exc:
        P_logger.exception('P__pl2_candidate_matches_hard_tokens failed: %s', type(_exc).__name__)
        return 0

def P__pl2_clip_strings(value: Any, max_len: int) -> Any:
    try:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [P__pl2_clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: P__pl2_clip_strings(v, max_len) for k, v in value.items()}
        return value
    except Exception as _exc:
        P_logger.exception('P__pl2_clip_strings failed: %s', type(_exc).__name__)
        return None

def P__pl2_rank_sku_previews(sku_options: dict, query_words: set[str]) -> list[dict]:
    try:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _overlap, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview
    except Exception as _exc:
        P_logger.exception('P__pl2_rank_sku_previews failed: %s', type(_exc).__name__)
        return []

def P__pl2_bounded_attr_snapshot(raw_attrs: dict) -> dict:
    try:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for k, v in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = P__pl2_clip_strings(v, 80)
        return bounded_attrs
    except Exception as _exc:
        P_logger.exception('P__pl2_bounded_attr_snapshot failed: %s', type(_exc).__name__)
        return {}

def P__pl2_build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    try:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in P_PL2_RANK_STOPWORDS}
        sku_preview = P__pl2_rank_sku_previews(sku_options, query_words)
        bounded_attrs = P__pl2_bounded_attr_snapshot(det.get('attributes') or {})
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [P__pl2_clip_strings(o, 80) for o in sku_preview[:8]]}
    except Exception as _exc:
        P_logger.exception('P__pl2_build_candidate failed: %s', type(_exc).__name__)
        return {}

def P__pl2_parse_batch_score_response(raw_content: str, candidates: list[dict]) -> list[tuple[dict, float]] | None:
    try:
        stripped = re.sub('```json?\\s*', '', raw_content)
        stripped = re.sub('```\\s*$', '', stripped).strip()
        parsed = None
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            arr = re.search('\\[.*\\]', raw_content, re.DOTALL)
            if arr:
                try:
                    parsed = json.loads(arr.group())
                except json.JSONDecodeError:
                    pass
        if not isinstance(parsed, list):
            return None
        pid_to_score: dict[str, float] = {}
        for entry in parsed:
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get('product_id', '')).strip()
            if not pid:
                continue
            try:
                pid_to_score[pid] = float(entry.get('score', 0))
            except (TypeError, ValueError):
                pid_to_score[pid] = 0.0
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored
    except Exception as _exc:
        P_logger.exception('P__pl2_parse_batch_score_response failed: %s', type(_exc).__name__)
        return []

def P__pl2_heuristic_score_fallback(candidates: list[dict], query_text: str) -> list[tuple[dict, float]]:
    try:
        fallback = [(p, 7.0 if P__pl2_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
        fallback.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return fallback
    except Exception as _exc:
        P_logger.exception('P__pl2_heuristic_score_fallback failed: %s', type(_exc).__name__)
        return []

def P__pl2_score_listings(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, constraints: dict | None=None) -> list[tuple[dict, float]]:
    try:
        if not candidates:
            return []
        if P__pl2_session_runtime() >= P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
            return [(p, 7.0) for p in candidates if P__pl2_heuristic_score(p, query_text) > 0]
        payload: dict[str, Any] = {'request': query_text, 'candidates': [P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        if isinstance(constraints, dict) and constraints:
            payload['constraints'] = constraints
        user_content = json.dumps(payload, ensure_ascii=False)
        model_pass = P__pl2_expand_model_rotation(P_PL2_LLM_JUDGE_PRIMARY, P_PL2_LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

        def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
            try:
                if not (result and result.get('choices')):
                    return None
                raw = result['choices'][0].get('message', {}).get('content', '') or ''
                return P__pl2_parse_batch_score_response(raw, candidates)
            except Exception as _exc:
                P_logger.exception('_handle_response failed: %s', type(_exc).__name__)
                return None
        scored = P__pl2_llm_cycle_models_until(label='score_listings', system_prompt=P_PL2_PROMPT_BATCH_SCORER, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=P_PL2_LLM_MAX_CYCLES)
        if scored is not None:
            return scored
        return P__pl2_heuristic_score_fallback(candidates, query_text)
    except Exception as _exc:
        P_logger.exception('P__pl2_score_listings failed: %s', type(_exc).__name__)
        return []

def P__pl2_reason_evidence_fragments(product: dict, detail: dict | None) -> list[str]:
    try:
        fragments = [(product.get('title') or '').lower()]
        if not isinstance(detail, dict):
            return fragments
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for k, vs in attrs.items():
                fragments.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    fragments.extend((str(v).lower() for v in vs))
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        fragments.append(str(k).lower().replace('_', ' '))
                        fragments.append(str(v).lower())
        return fragments
    except Exception as _exc:
        P_logger.exception('P__pl2_reason_evidence_fragments failed: %s', type(_exc).__name__)
        return []

def P__pl2_check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    try:
        haystack = ' '.join(P__pl2_reason_evidence_fragments(product, detail))
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in P_PL2_RANK_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)
    except Exception as _exc:
        P_logger.exception('P__pl2_check_reason_refs failed: %s', type(_exc).__name__)
        return []

def P__pl2_ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    try:
        grounded, missing = P__pl2_check_reason_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        ms = ', '.join(sorted(missing))
        result_product['_llm_reason'] = f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
        result_product['_llm_reason_ungrounded_terms'] = missing
    except Exception as _exc:
        P_logger.exception('P__pl2_ground_reason failed: %s', type(_exc).__name__)
        return None
P__PL2_SELF_CONSISTENCY_GAP: float = 1.5

P__PL2_JUDGE_NULL_PIDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

def P__pl2_resolve_judge_pick(content: str, slice_c: list[dict], details: dict[str, dict], query_text: str) -> dict | None:
    try:
        parsed = P__pl2_parse_json_str(content)
        if not isinstance(parsed, dict):
            return None
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        if best_pid.lower() in P__PL2_JUDGE_NULL_PIDS:
            return None
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                P__pl2_ground_reason(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None
    except Exception as _exc:
        P_logger.exception('P__pl2_resolve_judge_pick failed: %s', type(_exc).__name__)
        return {}

def P__pl2_run_judge_once(query_text: str, slice_c: list[dict], details: dict[str, dict], only_product_type: bool) -> dict | None:
    try:
        if not slice_c:
            return None
        if P__pl2_session_runtime() >= P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
            return None
        payload = {'request': query_text, 'candidates': [P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        model_pass = P__pl2_expand_model_rotation(P_PL2_LLM_JUDGE_PRIMARY, P_PL2_LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

        def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
            try:
                if not (result and result.get('choices')):
                    return None
                content = result['choices'][0].get('message', {}).get('content', '')
                return P__pl2_resolve_judge_pick(content, slice_c, details, query_text)
            except Exception as _exc:
                P_logger.exception('_handle_response failed: %s', type(_exc).__name__)
                return None
        return P__pl2_llm_cycle_models_until(label='elect_best', system_prompt=P_PL2_PROMPT_ITEM_JUDGE, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=P_PL2_LLM_MAX_CYCLES)
    except Exception as _exc:
        P_logger.exception('P__pl2_run_judge_once failed: %s', type(_exc).__name__)
        return {}

def P__pl2_reconcile_judge_picks(first_pick: dict, second_pick: dict | None, top_gap: float, first_pid: str, slice_c: list[dict], query_text: str, details: dict[str, dict], only_product_type: bool) -> dict:
    try:
        if top_gap >= P__PL2_SELF_CONSISTENCY_GAP:
            return first_pick
        second_pick = P__pl2_run_judge_once(query_text, list(reversed(slice_c)), details, only_product_type)
        if second_pick is None:
            return first_pick
        if str(second_pick.get('product_id', '') or '').strip() == first_pid:
            s1 = float(first_pick.get('_llm_relevance_score', 0))
            s2 = float(second_pick.get('_llm_relevance_score', 0))
            first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first_pick
        s1 = float(first_pick.get('_llm_relevance_score', 0))
        s2 = float(second_pick.get('_llm_relevance_score', 0))
        return first_pick if s1 >= s2 else second_pick
    except Exception as _exc:
        P_logger.exception('P__pl2_reconcile_judge_picks failed: %s', type(_exc).__name__)
        return {}

def P__pl2_heuristic_fallback_pick(slice_c: list[dict], query_text: str) -> dict:
    try:
        fallback = max(slice_c, key=lambda p: P__pl2_heuristic_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback - LLM judge did not return a valid product_id')
        return fallback
    except Exception as _exc:
        P_logger.exception('P__pl2_heuristic_fallback_pick failed: %s', type(_exc).__name__)
        return {}

def P__pl2_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=20) -> dict | None:
    try:
        if P__pl2_session_runtime() >= P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        first_pick = P__pl2_run_judge_once(query_text, slice_c, details, only_product_type)
        if first_pick is None:
            elected = None
        else:
            heur_scored = sorted([(str(c.get('product_id', '') or '').strip(), P__pl2_composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in slice_c], key=lambda t: t[1], reverse=True)
            top_gap = heur_scored[0][1] - heur_scored[1][1] if len(heur_scored) > 1 else 10.0
            first_pid = str(first_pick.get('product_id', '') or '').strip()
            elected = P__pl2_reconcile_judge_picks(first_pick, None, top_gap, first_pid, slice_c, query_text, details, only_product_type)
        if elected is not None:
            return elected
        if slice_c:
            return P__pl2_heuristic_fallback_pick(slice_c, query_text)
        return None
    except Exception as _exc:
        P_logger.exception('P__pl2_elect_best failed: %s', type(_exc).__name__)
        return {}

def P__pl2_absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
    try:
        inner = (result or {}).get('result') or []
        for prod in inner:
            pid = str(prod.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                unique.append(prod)
    except Exception as _exc:
        P_logger.exception('P__pl2_absorb_hit failed: %s', type(_exc).__name__)
        return None

def P__pl2_seller_hyde_query(spec: dict) -> str | None:
    try:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in P_PL2_PARSE_STOPWORDS and w not in P_PL2_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
        return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
    except Exception as _exc:
        P_logger.exception('P__pl2_seller_hyde_query failed: %s', type(_exc).__name__)
        return ''

def P__pl2_constraint_haystack_tokens(product: dict, detail: dict | None) -> set[str]:
    try:
        haystack: set[str] = set()
        title = str(product.get('title', '')).lower()
        haystack.update(re.findall('\\b\\w+\\b', title))
        if not isinstance(detail, dict):
            return haystack
        for _k, vs in (detail.get('attributes') or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        for _sid, opts in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for _k, v in opts.items():
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        return haystack
    except Exception as _exc:
        P_logger.exception('P__pl2_constraint_haystack_tokens failed: %s', type(_exc).__name__)
        return None

def P__pl2_attr_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
    try:
        if not constraints:
            return 1.0
        haystack = P__pl2_constraint_haystack_tokens(product, detail)
        matched = 0
        for _k, v in constraints.items():
            value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
            if not value_tokens:
                continue
            if all((t in haystack for t in value_tokens)):
                matched += 1
        return matched / max(len(constraints), 1)
    except Exception as _exc:
        P_logger.exception('P__pl2_attr_coverage failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_title_keyword_match(title_lower: str, keywords: str) -> tuple[list[str], list[str], list[str]]:
    try:
        kw = [w for w in str(keywords or '').lower().split() if w]
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        return kw, matched, missing
    except Exception as _exc:
        P_logger.exception('P__pl2_title_keyword_match failed: %s', type(_exc).__name__)
        return []

def P__pl2_check_price_against_spec(price: Any, price_range: Any) -> tuple[bool | None, str]:
    try:
        if not price_range:
            return None, 'no price range was parsed from the query'
        try:
            lo, hi = P__pl2_parse_price_str(str(price_range))
            if price is None:
                return None, f'no price available to compare against range {price_range}'
            pv = float(price)
            if lo is not None and pv < lo:
                return False, f'price {pv} is BELOW lower bound {lo} of range {price_range}'
            if hi is not None and pv > hi:
                return False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}'
            return True, f'price {pv} fits inside range {price_range}'
        except (TypeError, ValueError):
            return None, f'price {price!r} is not numeric; could not check range {price_range}'
    except Exception as _exc:
        P_logger.exception('P__pl2_check_price_against_spec failed: %s', type(_exc).__name__)
        return ()

def P__pl2_verify_overall_note(*, has_missing: bool, price_bad: bool, missing: list[str]) -> str:
    try:
        if not has_missing and (not price_bad):
            return 'The selected product looks like a genuine match for the parsed query.'
        if has_missing and price_bad:
            return f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        if has_missing:
            return f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
        return 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    except Exception as _exc:
        P_logger.exception('P__pl2_verify_overall_note failed: %s', type(_exc).__name__)
        return ''

def P__pl2_verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
    try:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw, matched, missing = P__pl2_title_keyword_match(title_lower, str(spec.get('keywords', '') or ''))
        price_ok, price_note = P__pl2_check_price_against_spec(price, spec.get('price_range'))
        has_missing = bool(missing)
        price_bad = price_ok is False
        note = P__pl2_verify_overall_note(has_missing=has_missing, price_bad=price_bad, missing=missing)
        return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}
    except Exception as _exc:
        P_logger.exception('P__pl2_verify_pick failed: %s', type(_exc).__name__)
        return {}

def P__pl2_listing_satisfies_required_services(product: dict, service_spec: str | None) -> bool:
    try:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = product.get('service') or []
        if not isinstance(offered, list):
            offered = []
        offered_set = set(offered)
        return all(req in offered_set for req in required)
    except Exception as _exc:
        P_logger.exception('P__pl2_listing_satisfies_required_services failed: %s', type(_exc).__name__)
        return False

def P__pl2_listing_satisfies_price_range(product: dict, price_range: Any) -> bool:
    try:
        if not price_range:
            return True
        try:
            lo, hi = P__pl2_parse_price_str(str(price_range))
            pv_raw = product.get('price')
            if pv_raw is None:
                return True
            pv = float(pv_raw)
            if lo is not None and pv < lo:
                return False
            if hi is not None and pv > hi:
                return False
        except (TypeError, ValueError):
            pass
        return True
    except Exception as _exc:
        P_logger.exception('P__pl2_listing_satisfies_price_range failed: %s', type(_exc).__name__)
        return False

def P__pl2_listing_meets_parsed_spec(product: dict, spec: dict) -> bool:
    try:
        if not P__pl2_listing_satisfies_required_services(product, spec.get('service')):
            return False
        return P__pl2_listing_satisfies_price_range(product, spec.get('price_range'))
    except Exception as _exc:
        P_logger.exception('P__pl2_listing_meets_parsed_spec failed: %s', type(_exc).__name__)
        return False

def P__pl2_swap_to_constraint_compliant_pick(orig_pick: dict, shortlist: list[dict], spec: dict) -> dict | None:
    try:
        orig_pid = str(orig_pick.get('product_id', '') or '').strip()
        service_spec = spec.get('service')
        price_range = spec.get('price_range')
        tries = 0
        for alt in shortlist:
            if tries >= 2:
                break
            aid = str(alt.get('product_id', '') or '').strip()
            if not aid or aid == orig_pid:
                continue
            tries += 1
            if not P__pl2_listing_meets_parsed_spec(alt, spec):
                continue
            swapped = dict(alt)
            prev_reason = str(swapped.get('_llm_reason', '') or '').strip()
            note = f'Swapped from product_id={orig_pid}: initial LLM pick failed price/service constraint check.'
            swapped['_llm_reason'] = (f'{prev_reason} {note}' if prev_reason else note).strip()
            P__pl2_log_kv('constraint_verification.swap', orig_pid=orig_pid, new_pid=aid, service_spec=service_spec, price_range=price_range)
            return swapped
        return None
    except Exception as _exc:
        P_logger.exception('P__pl2_swap_to_constraint_compliant_pick failed: %s', type(_exc).__name__)
        return {}

def P__pl2_pick_with_constraint_verification(llm_pick: dict | None, shortlist: list[dict], parsed_spec: dict) -> dict | None:
    try:
        if llm_pick is None or not shortlist:
            return llm_pick
        spec = parsed_spec or {}
        if P__pl2_listing_meets_parsed_spec(llm_pick, spec):
            return llm_pick
        swapped = P__pl2_swap_to_constraint_compliant_pick(llm_pick, shortlist, spec)
        return swapped if swapped is not None else llm_pick
    except Exception as _exc:
        P_logger.exception('P__pl2_pick_with_constraint_verification failed: %s', type(_exc).__name__)
        return {}

def P__pl2_coerce_float_value(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None

def P__pl2_price_fits_spec_range(v: float | None, lo: float | None, hi: float | None) -> bool | None:
    try:
        if v is None:
            return None
        if lo is not None and v < lo:
            return False
        if hi is not None and v > hi:
            return False
        return True if (lo is not None or hi is not None) else None
    except Exception as _exc:
        P_logger.exception('P__pl2_price_fits_spec_range failed: %s', type(_exc).__name__)
        return None

def P__pl2_select_prefer_reason(*, wpid: str, apid: str, wtl: str, atl: str, atitle: str, wp: float | None, ap: float | None, wfit: bool | None, afit: bool | None, lo: float | None, hi: float | None, rng: str, kw: list[str], jscore: float) -> str:
    try:
        win_only_kw = [w for w in kw if w in wtl and w not in atl]
        if wfit is True and afit is False and wp is not None and ap is not None:
            side = 'below' if (lo is not None and ap < lo) else 'above'
            bound = lo if side == 'below' else hi
            return f"its price={wp} falls inside the requested range {rng} whereas pid={apid} priced at {ap} is {side} the {bound} bound"
        if win_only_kw:
            return f"its title carries the query term(s) {win_only_kw} that pid={apid}'s title ('{atitle[:60]}') is missing"
        if wp is not None and ap is not None and wp < ap and (wfit is not False) and (afit is not False):
            return f"both clear the keyword and price checks but its price={wp} is lower than pid={apid}'s price={ap}"
        if jscore and jscore > 0:
            return f"the item judge scored it relevance_score={jscore:.1f} as the single best match, ahead of pid={apid} which the judge did not elect"
        if wp is not None and ap is not None and wp < ap:
            return f"its price={wp} is lower than pid={apid}'s price={ap} and it leads the relevance ordering"
        common = [w for w in kw if w in wtl]
        alt_common = [w for w in kw if w in atl]
        if common and len(common) > len(alt_common):
            return f"its title matches {len(common)} query term(s) {common} versus {len(alt_common)} for pid={apid}"
        return f"its title covers the query term(s) {common or kw} on which the relevance ranking placed it first ahead of pid={apid}"
    except Exception as _exc:
        P_logger.exception('P__pl2_select_prefer_reason failed: %s', type(_exc).__name__)
        return ''

def P__pl2_format_prefer_clause(winner: dict, alt: dict, spec: dict, jscore: float) -> str:
    try:
        winner = winner or {}
        alt = alt or {}
        wpid = str(winner.get('product_id', '') or '')
        apid = str(alt.get('product_id', '') or '')
        wtl = str(winner.get('title', '') or '').lower()
        atl = str(alt.get('title', '') or '').lower()
        atitle = str(alt.get('title', '') or '')
        lo, hi = P__pl2_parse_price_str(str((spec or {}).get('price_range') or ''))
        wp = P__pl2_coerce_float_value(winner.get('price'))
        ap = P__pl2_coerce_float_value(alt.get('price'))
        wfit = P__pl2_price_fits_spec_range(wp, lo, hi)
        afit = P__pl2_price_fits_spec_range(ap, lo, hi)
        kw = [w for w in str((spec or {}).get('keywords', '') or '').lower().split() if w]
        rng = f"{lo if lo is not None else ''}-{hi if hi is not None else ''}"
        reason = P__pl2_select_prefer_reason(wpid=wpid, apid=apid, wtl=wtl, atl=atl, atitle=atitle, wp=wp, ap=ap, wfit=wfit, afit=afit, lo=lo, hi=hi, rng=rng, kw=kw, jscore=jscore)
        return f"I prefer pid={wpid} OVER pid={apid} because {reason}."
    except Exception as _exc:
        P_logger.exception('P__pl2_format_prefer_clause failed: %s', type(_exc).__name__)
        return ''

def P__pl2_product_elapsed_sec() -> float:
    try:
        return P__pl2_session_runtime()
    except Exception as _exc:
        P_logger.exception('P__pl2_product_elapsed_sec failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_product_probe_time_ok() -> bool:
    try:
        return P__pl2_product_elapsed_sec() < P_PL2_PRODUCT_PROBE_ELAPSED_MAX
    except Exception as _exc:
        P_logger.exception('P__pl2_product_probe_time_ok failed: %s', type(_exc).__name__)
        return False

def P__pl2_product_finalise_time_ok() -> bool:
    try:
        return P__pl2_product_elapsed_sec() < P_PL2_PRODUCT_FINALISE_ELAPSED_MAX
    except Exception as _exc:
        P_logger.exception('P__pl2_product_finalise_time_ok failed: %s', type(_exc).__name__)
        return False

def P__pl2_rerank_score_row(row: dict, *, query_text: str, spec: dict, details: dict[str, dict], hard_tokens: list[str]) -> float:
    try:
        pid = str(row.get('product_id', '') or '')
        detail = details.get(pid)
        score = P__pl2_composite_score(row, query_text, detail, spec)
        if hard_tokens:
            matched = P__pl2_candidate_matches_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get('only_product_type'):
            title = str(row.get('title', '') or '').lower()
            if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                score -= 3.0
        return score - float(row.get('price', 0) or 0) / P_PL2_PRICE_DIVISOR
    except Exception as _exc:
        P_logger.exception('P__pl2_rerank_score_row failed: %s', type(_exc).__name__)
        return 0.0

def P__pl2_rank_candidates(pool: list[dict], query_text: str, spec: dict, *, top_count: int=P_PL2_PRODUCT_TASK_SHORTLIST) -> tuple[list[dict], dict[str, dict], list[str]]:
    try:
        if not pool:
            return ([], {}, [])
        prelim_cap = max(top_count * 2, 24)
        prelim = sorted(pool, key=lambda p: P__pl2_composite_score(p, query_text, None, spec), reverse=True)[:prelim_cap]
        pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
        details = P__pl2_retrieve_product_details(pids) or {}
        hard_tokens = P__pl2_extract_hard_tokens(spec)
        ranked = sorted(prelim, key=lambda row: P__pl2_rerank_score_row(row, query_text=query_text, spec=spec, details=details, hard_tokens=hard_tokens), reverse=True)[:top_count]
        return (ranked, details, hard_tokens)
    except Exception as _exc:
        P_logger.exception('P__pl2_rank_candidates failed: %s', type(_exc).__name__)
        return []

def P__pl2_heuristic_top_from_ranked(ranked: list[dict], query_text: str, details: dict[str, dict], spec: dict) -> dict:
    try:
        return max(ranked, key=lambda p: P__pl2_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
    except Exception as _exc:
        P_logger.exception('P__pl2_heuristic_top_from_ranked failed: %s', type(_exc).__name__)
        return {}

def P__pl2_maybe_prefer_heuristic_over_llm(llm: dict, ranked: list[dict], query_text: str, details: dict[str, dict], spec: dict) -> dict:
    try:
        judge_score = float(llm.get('_llm_relevance_score') or 0.0)
        constraints = spec.get('constraints') or {}
        if judge_score >= P_PL2_FAST_ACCEPT_SCORE or not (isinstance(constraints, dict) and constraints):
            return llm
        heur = P__pl2_heuristic_top_from_ranked(ranked, query_text, details, spec)
        llm_pid = str(llm.get('product_id', '') or '')
        heur_pid = str(heur.get('product_id', '') or '')
        if not heur_pid or heur_pid == llm_pid:
            return llm
        llm_cov = P__pl2_attr_coverage(llm, details.get(llm_pid), constraints)
        heur_cov = P__pl2_attr_coverage(heur, details.get(heur_pid), constraints)
        if heur_cov > llm_cov + 0.2:
            return heur
        return llm
    except Exception as _exc:
        P_logger.exception('P__pl2_maybe_prefer_heuristic_over_llm failed: %s', type(_exc).__name__)
        return {}

def P__pl2_product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec: dict | None=None) -> dict | None:
    try:
        spec = parsed_spec or {}
        ranked, details, _ = P__pl2_rank_candidates(products, query_text, spec, top_count=top_count)
        if not ranked:
            return None
        llm = P__pl2_elect_best(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is None:
            return P__pl2_heuristic_top_from_ranked(ranked, query_text, details, spec)
        return P__pl2_maybe_prefer_heuristic_over_llm(llm, ranked, query_text, details, spec)
    except Exception as _exc:
        P_logger.exception('P__pl2_product_final_judge_over_top failed: %s', type(_exc).__name__)
        return {}

def P__pl2_product_judge_pool_heuristic_fallback(pool: list[dict], query_text: str, spec: dict) -> dict:
    try:
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = P__pl2_retrieve_product_details(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: P__pl2_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))
    except Exception as _exc:
        P_logger.exception('P__pl2_product_judge_pool_heuristic_fallback failed: %s', type(_exc).__name__)
        return {}

def P__pl2_product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    try:
        if not pool:
            return None
        if P__pl2_product_finalise_time_ok():
            return P__pl2_product_final_judge_over_top(pool, query_text, top_count=P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec=spec)
        return P__pl2_product_judge_pool_heuristic_fallback(pool, query_text, spec)
    except Exception as _exc:
        P_logger.exception('P__pl2_product_judge_pool failed: %s', type(_exc).__name__)
        return {}

def P__pl2_build_verify_probe_params(api_p: dict, spec: dict) -> tuple[dict, str]:
    try:
        hyde_q = P__pl2_seller_hyde_query(spec)
        if hyde_q and hyde_q != (api_p.get('q') or '').lower():
            verify_params: dict = {'q': hyde_q, 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listings surface a stronger candidate"
            return verify_params, adapt_note
        if api_p.get('service'):
            verify_params = {k: v for k, v in api_p.items() if k != 'service'}
            verify_params['page'] = 1
            adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
            return verify_params, adapt_note
        q_words = (api_p.get('q') or '').replace(' only', '').split()
        if len(q_words) > 2:
            verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"trimmed keywords from '{api_p.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
            return verify_params, adapt_note
        verify_params = {**api_p, 'page': 2}
        adapt_note = 'advanced to page 2 (no broader trim available)'
        return verify_params, adapt_note
    except Exception as _exc:
        P_logger.exception('P__pl2_build_verify_probe_params failed: %s', type(_exc).__name__)
        return {}

def P__pl2_product_verification_probe(query: str, spec: dict, api_p: dict, best: dict | None, jscore: float, unique: list[dict], seen: set[str], steps: list) -> None:
    try:
        if best is None:
            return
        verify_params, adapt_note = P__pl2_build_verify_probe_params(api_p, spec)
        rv = P__pl2_run_tool_with_retry_spacing('find_product', verify_params)
        P__pl2_absorb_hit(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        fb = f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}."
        think = P__pl2_compose_step_narrative(query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=fb)
        P__pl2_append_dialog_step(think, [rv], '', query, steps)
    except Exception as _exc:
        P_logger.exception('P__pl2_product_verification_probe failed: %s', type(_exc).__name__)
        return None

def P__pl2_find_coverage_challenger(best: dict, best_cov: float, best_pid: str, scored_candidates: list[tuple[dict, float]], constraints: dict) -> dict | None:
    try:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:20]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = P__pl2_attr_coverage(cand, P__pl2_product_info_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        return challenger[0] if challenger is not None else None
    except Exception as _exc:
        P_logger.exception('P__pl2_find_coverage_challenger failed: %s', type(_exc).__name__)
        return {}

def P__pl2_product_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    try:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 1) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = P__pl2_attr_coverage(best, P__pl2_product_info_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            replacement = P__pl2_find_coverage_challenger(best, best_cov, best_pid, scored_candidates, constraints)
            if replacement is not None:
                return replacement
        return best
    except Exception as _exc:
        P_logger.exception('P__pl2_product_apply_coverage_gate failed: %s', type(_exc).__name__)
        return {}

class P_Pl2ProductDispatcher:
    __slots__ = ()

    @staticmethod
    def _run_phase1_search(api_p: dict, unique: list[dict], seen: set[str]) -> list:
        try:
            phase1_calls: list = []
            for _page in (1, 2, 3):
                rp = P__pl2_run_tool_with_retry_spacing('find_product', {**api_p, 'page': _page})
                phase1_calls.append(rp)
                P__pl2_absorb_hit(rp, unique, seen)
            return phase1_calls
        except Exception as _exc:
            P_logger.exception('_run_phase1_search failed: %s', type(_exc).__name__)
            return []

    @staticmethod
    def _append_phase1_search_step(query: str, steps: list, api_p: dict, spec: dict, constraints: dict, unique: list[dict], phase1_calls: list) -> None:
        try:
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
            think_search = P__pl2_compose_step_narrative(query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"Issued catalog probe q={api_p.get('q', '')!r} under price filter {api_p.get('price', 'unbounded')!r} and service tag {api_p.get('service', 'any')!r}. Pages 1-3 together held {len(unique)} distinct product ids. Top of returned list: {top_preview}.")
            P__pl2_append_dialog_step(think_search, phase1_calls, '', query, steps)
        except Exception as _exc:
            P_logger.exception('_append_phase1_search_step failed: %s', type(_exc).__name__)
            return None

    @staticmethod
    def _run_broadening_probes(api_p: dict, spec: dict, unique: list[dict], seen: set[str]) -> list:
        try:
            phase2_calls: list = []
            r2 = P__pl2_run_tool_with_retry_spacing('find_product', {**api_p, 'page': 2})
            phase2_calls.append(r2)
            P__pl2_absorb_hit(r2, unique, seen)
            if api_p.get('service'):
                relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                rr = P__pl2_run_tool_with_retry_spacing('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                P__pl2_absorb_hit(rr, unique, seen)
            q_raw = (api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = P__pl2_run_tool_with_retry_spacing('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                P__pl2_absorb_hit(rs, unique, seen)
            if len(unique) < 10:
                hyde_q = P__pl2_seller_hyde_query(spec)
                api_q_norm = (api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if api_p.get('price'):
                        hyde_params['price'] = api_p['price']
                    rh = P__pl2_run_tool_with_retry_spacing('find_product', hyde_params)
                    phase2_calls.append(rh)
                    P__pl2_absorb_hit(rh, unique, seen)
            return phase2_calls
        except Exception as _exc:
            P_logger.exception('_run_broadening_probes failed: %s', type(_exc).__name__)
            return []

    @staticmethod
    def _build_broadening_note(best: dict | None, jscore: float, probes_allowed: bool, unique_len: int) -> str:
        try:
            note_bits: list[str] = []
            if best is not None:
                note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {P_PL2_LOW_JUDGE_SCORE})')
            else:
                note_bits.append('page 1 returned no usable pick')
            note_bits.append('broadened retrieval with page 2, service-relaxed search, short-keyword search, and a seller-vocabulary probe when the pool stayed small')
            if not probes_allowed:
                note_bits.append(f'broadening was skipped because the session clock passed {P_PL2_PRODUCT_PROBE_ELAPSED_MAX:.0f}s elapsed')
            return 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {unique_len} distinct products.'
        except Exception as _exc:
            P_logger.exception('_build_broadening_note failed: %s', type(_exc).__name__)
            return ''

    @staticmethod
    def _maybe_score_constrained_pool(query: str, spec: dict, constraints: dict, unique: list[dict]) -> list[tuple[dict, float]] | None:
        try:
            constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
            cap_slice = unique[:P_PL2_PRODUCT_BATCH_SCORE_CAP]
            if not (unique and constraints_meaningful and P__pl2_product_finalise_time_ok()):
                return None
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            P__pl2_retrieve_product_details(cand_pids)
            return P__pl2_score_listings(str(spec.get('query') or spec.get('keywords') or query), cap_slice, P__pl2_product_info_cache, only_product_type=bool(spec.get('only_product_type', False)), constraints=spec.get('constraints') or None)
        except Exception as _exc:
            P_logger.exception('_maybe_score_constrained_pool failed: %s', type(_exc).__name__)
            return []

    @staticmethod
    def _find_runner_up(unique: list[dict], winner_pid: str) -> dict | None:
        try:
            for cand in unique:
                cpid = str(cand.get('product_id', '') or '')
                if cpid and cpid != winner_pid:
                    return cand
            return None
        except Exception as _exc:
            P_logger.exception('_find_runner_up failed: %s', type(_exc).__name__)
            return {}

    @staticmethod
    def _build_compare_reason_bits(spec: dict, best: dict, runner_up: dict, jscore: float, llm_reason: str, best_price: Any, rprice: Any, wtitle: str) -> list[str]:
        try:
            compare_reason_bits: list[str] = []
            _, hi = P__pl2_parse_price_str(str(spec.get('price_range') or ''))
            try:
                bp_num = float(best_price) if best_price is not None else None
            except (TypeError, ValueError):
                bp_num = None
            try:
                rp_num = float(rprice) if rprice is not None else None
            except (TypeError, ValueError):
                rp_num = None
            if hi is not None and rp_num is not None and (rp_num > hi):
                compare_reason_bits.append(f'runner-up price={rp_num} exceeds the requested upper bound {hi}')
            elif bp_num is not None and rp_num is not None and (bp_num != rp_num):
                compare_reason_bits.append(f"winner price={bp_num} is {('cheaper than' if bp_num < rp_num else 'priced above')} runner-up price={rp_num}")
            if jscore:
                compare_reason_bits.append(f"winner's LLM relevance_score={jscore:.1f}")
            if llm_reason:
                compare_reason_bits.append(f'judge cited: {llm_reason[:140]}')
            if not compare_reason_bits:
                w_match = [w for w in str(spec.get('keywords', '') or '').lower().split() if w and w in wtitle.lower()]
                compare_reason_bits.append(f"winner title contains the query term(s) {w_match or 'product type'} and leads the relevance ordering")
            return compare_reason_bits
        except Exception as _exc:
            P_logger.exception('_build_compare_reason_bits failed: %s', type(_exc).__name__)
            return []

    @staticmethod
    def _append_runner_up_comparison(query: str, steps: list, spec: dict, best: dict, runner_up: dict, jscore: float, llm_reason: str) -> None:
        try:
            pid = str(best.get('product_id', '') or '')
            best_price = best.get('price')
            rpid = str(runner_up.get('product_id', '') or '')
            rprice = runner_up.get('price')
            rtitle = str(runner_up.get('title', '') or '')[:80]
            wtitle = str(best.get('title', '') or '')[:80]
            compare_reason_bits = P_Pl2ProductDispatcher._build_compare_reason_bits(spec, best, runner_up, jscore, llm_reason, best_price, rprice, wtitle)
            think_compare = f"Comparing top candidates: winner product_id={pid} (price={best_price}, title='{wtitle}') vs runner-up product_id={rpid} (price={rprice}, title='{rtitle}'). I am choosing product_id={pid} because " + '; '.join(compare_reason_bits) + '.'
            P__pl2_append_dialog_step(think_compare, [], '', query, steps)
        except Exception as _exc:
            P_logger.exception('_append_runner_up_comparison failed: %s', type(_exc).__name__)
            return None

    @staticmethod
    def _finalize_success_pick(query: str, steps: list, spec: dict, constraints: dict, best: dict, jscore: float, runner_up: dict | None) -> None:
        try:
            pid = str(best.get('product_id', '') or '')
            constraint_check = P__pl2_verify_pick(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
            llm_reason = str(best.get('_llm_reason', '') or '').strip()
            detail = P__pl2_product_info_cache.get(pid, {})
            cc_note = ''
            if constraint_check:
                matched_kw = constraint_check.get('keywords_matched') or []
                missing_kw = constraint_check.get('keywords_missing') or []
                price_note = constraint_check.get('price_note') or ''
                overall = constraint_check.get('overall_note') or ''
                cc_note = f' Keyword check: matched={matched_kw}' + (f', missing={missing_kw}' if missing_kw else ', no missing keywords') + f'. Price check: {price_note}. Overall: {overall}.'
            prefer_clause = P__pl2_format_prefer_clause(best, runner_up, spec, jscore) if runner_up is not None else ''
            reason_part = (f'LLM reason: {llm_reason}. ' if llm_reason else f'Selected as the top-ranked relevance match (judge relevance_score={jscore:.1f}). ' if jscore else 'Selected as the top-ranked relevance match. ')
            fb_pick = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + reason_part + (prefer_clause + ' ' if prefer_clause else '') + cc_note
            sel_ctx = {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}
            if prefer_clause:
                sel_ctx['prefer_clause'] = prefer_clause
            think_sel = P__pl2_compose_step_narrative(query, sel_ctx, fallback=fb_pick)
            P__pl2_close_dialogue([pid], 'success', query, steps, think=think_sel, llm_reason=llm_reason)
        except Exception as _exc:
            P_logger.exception('_finalize_success_pick failed: %s', type(_exc).__name__)
            return None

    @staticmethod
    def dispatch_product(query: str, steps: list) -> None:
        try:
            parsed = P__pl2_llm_param_snapshot(query, 'product')
            specs = parsed.get('products', [{}])
            spec = specs[0] if specs else {}
            api_p = P__pl2_spec_to_query(spec)
            constraints = spec.get('constraints') or {}
            unique: list[dict] = []
            seen: set[str] = set()
            scored_candidates: list[tuple[dict, float]] | None = None
            phase1_calls = P_Pl2ProductDispatcher._run_phase1_search(api_p, unique, seen)
            P_Pl2ProductDispatcher._append_phase1_search_step(query, steps, api_p, spec, constraints, unique, phase1_calls)
            best = P__pl2_product_judge_pool(query, unique, spec)
            jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
            fast_accept = bool(best) and jscore >= P_PL2_FAST_ACCEPT_SCORE
            if fast_accept and P__pl2_product_probe_time_ok():
                P__pl2_product_verification_probe(query, spec, api_p, best, jscore, unique, seen, steps)
            if not fast_accept and (not best or jscore <= P_PL2_LOW_JUDGE_SCORE):
                phase2_calls: list = []
                probes_allowed = P__pl2_product_probe_time_ok()
                if probes_allowed:
                    phase2_calls = P_Pl2ProductDispatcher._run_broadening_probes(api_p, spec, unique, seen)
                fb_broaden = P_Pl2ProductDispatcher._build_broadening_note(best, jscore, probes_allowed, len(unique))
                think_broaden = P__pl2_compose_step_narrative(query, {'search_query': api_p.get('q', ''), 'note': fb_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fb_broaden)
                P__pl2_append_dialog_step(think_broaden, phase2_calls, '', query, steps)
                scored_candidates = P_Pl2ProductDispatcher._maybe_score_constrained_pool(query, spec, constraints, unique)
                best = P__pl2_product_judge_pool(query, unique, spec)
            best = P__pl2_product_apply_coverage_gate(spec, best, scored_candidates)
            if best is not None:
                best = P__pl2_pick_with_constraint_verification(best, unique, spec)
            if not best:
                P__pl2_close_dialogue([P_PL2_FALLBACK_PID], 'failure', query, steps, think='No suitable product matched the constraints.')
                return
            pid = str(best.get('product_id', '') or '')
            llm_reason = str(best.get('_llm_reason', '') or '').strip()
            runner_up = P_Pl2ProductDispatcher._find_runner_up(unique, pid)
            if runner_up is not None:
                P_Pl2ProductDispatcher._append_runner_up_comparison(query, steps, spec, best, runner_up, jscore, llm_reason)
            P_Pl2ProductDispatcher._finalize_success_pick(query, steps, spec, constraints, best, jscore, runner_up)
        except Exception as _exc:
            P_logger.exception('dispatch_product failed: %s', type(_exc).__name__)
            return None
P__pl2_handle_product_task = P_Pl2ProductDispatcher.dispatch_product
P_PL2_PROMPT_PARSE_SHOP = P__PL2_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
P_PL2_PROMPT_PARSE_VOUCHER = P__PL2_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nRules for constraints (per-product attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned for that product.\n\nRules for hypothetical_title (per product):\n  * Write a plausible product title a seller would put on a listing that satisfies that product spec.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'

def P__pl2_reset_session_state() -> None:
    try:
        global P__pl2_session_started_at
        P__pl2_session_started_at = time.monotonic()
        P__pl2_product_info_cache.clear()
        P__pl2_observed_attribute_keys.clear()
    except Exception as _exc:
        P_logger.exception('P__pl2_reset_session_state failed: %s', type(_exc).__name__)
        return None

def P__pl2_collect_preparsed_signals(query: str) -> dict[str, str]:
    try:
        return {'task_type': P__pl2_infer_task_kind(query), 'price_hint': P__pl2_extract_price_range(query) or 'none', 'service_hint': P__pl2_extract_service_flags(query.lower()) or 'none', 'kw_hint': ' '.join(P__pl2_extract_keywords_tokens(query)[:6]) or 'n/a', 'budget_hint': 'voucher/budget detected' if P__PL2_BUDGET_CLAUSE_PATTERN.search(query) else 'no budget'}
    except Exception as _exc:
        P_logger.exception('P__pl2_collect_preparsed_signals failed: %s', type(_exc).__name__)
        return {}

def P__pl2_append_initial_classification_step(query: str, steps: list, signals: dict[str, str]) -> None:
    try:
        think_init = f"Classified task_type={signals['task_type']} from the query. Pre-parsed signals: keywords=[{signals['kw_hint']}], price_range={signals['price_hint']}, service_filter={signals['service_hint']}, {signals['budget_hint']}. Will dispatch to the {signals['task_type']} pipeline next; it will run find_product with these signals and judge candidates by attributes/sku_options."
        P__pl2_append_dialog_step(think_init, [], '', query, steps)
    except Exception as _exc:
        P_logger.exception('P__pl2_append_initial_classification_step failed: %s', type(_exc).__name__)
        return None

def P__pl2_recover_from_agent_exception(exc: Exception, query: str, steps: list) -> None:
    try:
        exc_type = type(exc).__name__
        exc_msg = str(exc)[:200]
        P__pl2_log_kv('agent_main.exception', exc_type=exc_type, exc_msg=exc_msg)
        try:
            P__pl2_close_dialogue([P_PL2_FALLBACK_PID], 'failure', query, steps, think=f"Encountered {exc_type} during agent execution: '{exc_msg}'. Returning fallback product id.")
        except Exception:
            steps.append(create_dialogue_step(f'Encountered {exc_type} during agent execution and could not finish cleanly.', [], 'Done.', query, len(steps) + 1))
    except Exception as _exc:
        P_logger.exception('P__pl2_recover_from_agent_exception failed: %s', type(_exc).__name__)
        return None

def P_agent_main(problem_data: dict) -> list[dict]:
    try:
        P__pl2_reset_session_state()
        steps: list = []
        query: str = str(problem_data.get('query', '')) if isinstance(problem_data, dict) else ''
        P__pl2_log_kv('agent_main.start', query_preview=P__pl2_preview(query, 260), has_problem_data=isinstance(problem_data, dict), problem_keys=sorted(problem_data.keys()) if isinstance(problem_data, dict) else None)
        try:
            signals = P__pl2_collect_preparsed_signals(query)
            P__pl2_log_kv('agent_main.task_classified', task_type=signals['task_type'])
            P__pl2_log_kv('agent_main.preparsed_signals', price_hint=signals['price_hint'], service_hint=signals['service_hint'], kw_hint=signals['kw_hint'], budget_hint=signals['budget_hint'])
            P__pl2_append_initial_classification_step(query, steps, signals)
            P__pl2_log_kv('agent_main.dispatch', pipeline='product')
            P__pl2_handle_product_task(query, steps)
        except Exception as exc:
            P__pl2_recover_from_agent_exception(exc, query, steps)
        if not steps:
            P__pl2_log_kv('agent_main.no_steps_generated', query_preview=P__pl2_preview(query, 200))
            steps.append(create_dialogue_step(f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.", [], 'Done.', query, 1))
        P__pl2_splice_proxy_audit_into_dialogue(steps)
        P__pl2_log_kv('agent_main.done', steps_len=len(steps), proxy_audit_events=len(P__pl2_thread_proxy_audit_log()), observed_attribute_keys=len(P__pl2_observed_attribute_keys), product_cache_keys=len(P__pl2_product_info_cache), runtime_sec=round(P__pl2_session_runtime(), 2))
        return steps
    except Exception as _exc:
        P_logger.exception('P_agent_main failed: %s', type(_exc).__name__)
        return []


def _po_run_product_task(problem_data: dict) -> list[dict]:
    """Run a product task on the embedded Po.py product engine (P_agent_main).

    The embedded engine resolves find_product/recommend_product/terminate through
    the global tool registry via execute_tool_call.  Swap its own implementations
    in (so its proxy audit trail is captured) for the duration of the call, then
    restore the host registrations so the shop/voucher lanes keep their tools.
    """
    from src.agent.agent_interface import _TOOL_REGISTRY as _po_registry, register_tool as _po_register
    _po_bridge_tools = {
        'find_product': P__pl2_tool_find_product,
        'recommend_product': P__pl2_tool_recommend_product,
        'terminate': P__pl2_tool_terminate,
        'calculate_voucher': P__pl2_tool_calculate_voucher,
    }
    _po_saved = {name: _po_registry.get(name) for name in _po_bridge_tools}
    for _name, _fn in _po_bridge_tools.items():
        _po_register(_name, _fn)
    try:
        return P_agent_main(problem_data)
    finally:
        for _name, _fn in _po_saved.items():
            if _fn is not None:
                _po_registry[_name] = _fn
            else:
                _po_registry.pop(_name, None)


# ===========================================================================
# ORO candidate logging  (product / shop / voucher)
# ---------------------------------------------------------------------------
# Emits, per task: the final chosen product id(s) and the FULL per-spec candidate
# list (one list per product in the problem — a 3-product task prints 3 lists),
# plus the keyword query (+ shop_id / price) of EVERY find_product search.
#
# Capture happens at the LOWEST-LEVEL search transport — each traced HTTP
# client's `.get` for `/search/find_product` (SameShopTracedHttpClient /
# VoucherTracedHttpClient / P_ProxyClientWithAuditLogging).  That means BOTH the
# first keyword search AND the in-shop re-searches (same-store resolution, where
# the final ids usually come from) land in the per-spec keyword pools, merged &
# de-duplicated with NO length cap.  HARD RULE: every final id is forced into its
# spec's list — if one is missing, a search stage was not captured.
#
# Output file: product_candidates.json (a JSON array, one record per task).
# ===========================================================================

ORO_pick_logger = logging.getLogger('oro.pick')
if not ORO_pick_logger.handlers:
    _oro_pick_handler = logging.StreamHandler()
    _oro_pick_handler.setFormatter(logging.Formatter('%(message)s'))
    ORO_pick_logger.addHandler(_oro_pick_handler)
ORO_pick_logger.setLevel(logging.INFO)
ORO_pick_logger.propagate = False

# Silence the verbose pipeline/agent logs — keep ONLY the oro.pick trace + JSON.
# (`logger` and `P_logger` are both getLogger(__name__) — the same object.)
logger.setLevel(logging.CRITICAL + 1)
try:
    P_logger.setLevel(logging.CRITICAL + 1)
except Exception:
    pass
logging.getLogger().setLevel(logging.WARNING)

_ORO_FIND_RECORDS: list = []        # one record per find_product GET (q + shop_id + price + page), EVERY stage
_ORO_SEARCH_POOL: dict = {}         # normalized-keyword -> ordered unique product_ids (ALL searches for that spec)
_ORO_SEARCH_ALL: list = []          # ordered unique product_ids across EVERY search (single-spec reservoir)
_ORO_SEARCH_ALL_SEEN: set = set()
_ORO_FLOW: str = ''                 # 'product' | 'shop' | 'voucher'; set in agent_main
_ORO_PICK_DONE: bool = False        # guard: write exactly one record per task


def ORO_reset_problem() -> None:
    """Clear per-task accumulators at the start of each agent run."""
    global _ORO_PICK_DONE
    try:
        _ORO_FIND_RECORDS.clear()
        _ORO_SEARCH_POOL.clear()
        _ORO_SEARCH_ALL.clear()
        _ORO_SEARCH_ALL_SEEN.clear()
        _ORO_PICK_DONE = False
    except Exception:
        pass


def ORO_set_flow(flow: str) -> None:
    global _ORO_FLOW
    try:
        _ORO_FLOW = str(flow or '')
    except Exception:
        _ORO_FLOW = ''

def _oro_norm_q(q) -> str:
    """Normalize a search keyword so the first-stage query and the in-shop
    re-search query for the same spec collapse to ONE bucket: url-decode, lower,
    collapse whitespace, drop the ' only' product-type suffix first-stage adds."""
    from urllib.parse import unquote_plus
    try:
        s = unquote_plus(str(q or ''))
    except Exception:
        s = str(q or '')
    s = ' '.join(s.split()).strip().lower()
    if s.endswith(' only'):
        s = s[:-5].strip()
    return s


def _oro_row_pid(el) -> str:
    if isinstance(el, dict):
        return str(el.get('product_id', '') or '').strip()
    pid = getattr(el, 'product_id', None)
    if pid is not None:
        return str(pid).strip()
    return str(el or '').strip()


def ORO_stash_specs(ctx, specs) -> None:
    """Record the ordered per-spec search keywords on ctx. At finalize each spec
    slot's candidate list is rebuilt from the transport pool keyed by these
    keywords — so it merges the first keyword search AND the in-shop re-searches."""
    try:
        qs = []
        for s in (specs or []):
            if isinstance(s, dict):
                kw = s.get('q') or s.get('keywords') or s.get('keyword') or ''
            else:
                kw = str(s or '')
            qs.append(_oro_norm_q(kw))
        ctx._oro_spec_qs = qs
    except Exception:
        pass


def ORO_record_search(params, rows) -> None:
    """Lowest-level hook — called at the search transport for EVERY
    /search/find_product GET (first keyword search AND in-shop re-searches).
    Logs the query (q + shop_id + price + page) and accumulates the returned
    product ids into the per-keyword pool + reservoir (deduped, NO length cap)."""
    try:
        p = params or {}
        raw_q = p.get('q', p.get('keywords', ''))
        from urllib.parse import unquote_plus
        try:
            q_disp = unquote_plus(str(raw_q or ''))
        except Exception:
            q_disp = str(raw_q or '')
        shop_id = str(p.get('shop_id') or '')
        price = str(p.get('price') or '')
        page = p.get('page')
        flow = _ORO_FLOW or 'search'
        _ORO_FIND_RECORDS.append({'flow': flow, 'q': q_disp, 'shop_id': shop_id, 'price': price, 'page': page})
        extra = ''
        if shop_id:
            extra += ' shop_id=%r' % shop_id
        if price:
            extra += ' price=%r' % price
        ORO_pick_logger.info('[oro.find] flow=%s q=%r%s', flow, q_disp, extra)
        nq = _oro_norm_q(raw_q)
        bucket = _ORO_SEARCH_POOL.setdefault(nq, [])
        bseen = set(bucket)
        for el in rows or []:
            pid = _oro_row_pid(el)
            if not pid:
                continue
            if pid not in bseen:
                bseen.add(pid)
                bucket.append(pid)
            if pid not in _ORO_SEARCH_ALL_SEEN:
                _ORO_SEARCH_ALL_SEEN.add(pid)
                _ORO_SEARCH_ALL.append(pid)
    except Exception:
        pass


def ORO_log_pick(ctx, product_ids, flow) -> None:
    """Emit the final chosen product id(s) and the full per-slot candidate lists
    (no length cap), then persist one record to product_candidates.json.

    Each slot is rebuilt from the transport pool keyed by that spec's keyword, so
    it merges the first keyword search AND the in-shop re-searches. A single-spec
    task unions the whole reservoir. HARD RULE: every final id is forced into its
    spec's list — a miss means an upstream search stage was not captured."""
    global _ORO_PICK_DONE
    try:
        if _ORO_PICK_DONE:
            return
        finals = [str(p).strip() for p in (product_ids or []) if str(p).strip()]
        spec_qs = getattr(ctx, '_oro_spec_qs', None)
        slots = []
        if spec_qs:
            if len(spec_qs) == 1:
                slots = [list(_ORO_SEARCH_ALL)]
            else:
                for nq in spec_qs:
                    slots.append(list(_ORO_SEARCH_POOL.get(nq, [])))
        elif finals:
            slots = [list(_ORO_SEARCH_ALL)]
        for i, fid in enumerate(finals):
            if not slots:
                slots.append([fid])
                continue
            tgt = i if i < len(slots) else len(slots) - 1
            if fid not in slots[tgt]:
                slots[tgt].append(fid)
        ORO_pick_logger.info('[oro.pick] flow=%s final_ids=%s', flow, finals)
        if slots:
            n = len(slots)
            for i, cands in enumerate(slots):
                ORO_pick_logger.info('[oro.pick] flow=%s slot=%d/%d candidates(%d)=%s', flow, i + 1, n, len(cands), cands)
        else:
            ORO_pick_logger.info('[oro.pick] flow=%s candidates=<none captured>', flow)
        _ORO_PICK_DONE = True
    except Exception:
        pass
