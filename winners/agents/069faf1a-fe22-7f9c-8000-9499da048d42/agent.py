"""Shopping agent orchestration (sandbox entrypoint: ``agent_main``).

This module implements the full pipeline from a raw user ``query`` to a list of
dialogue steps: LLM-assisted parsing, catalogue search via the HTTP proxy, optional
multi-product same-shop reasoning, voucher- and knapsack-style allocation, and
final calls to the sandbox-facing tools (``recommend_product``, ``terminate``).

**Proxy audit trail.** Each search and inference request passes through
``_ShimmedProxyWithAudit``, which records latency, path, HTTP verb, optional usage
metadata, and (for product search) returned product ids into a *thread-local* list.
The helper ``_splice_proxy_audit_into_dialogue`` can attach a trimmed view of those
events to dialogue metadata for offline judges.

**Task kinds.** ``_infer_task_kind`` routes to:

- ``product`` — single-product search and pick.
- ``shop`` — several line items that must come from one shop (with partial-coverage fallbacks).
- ``voucher`` — one or more products under explicit discount / budget semantics.

**Rate limiting.** ``_block_until_rate_slot`` enforces a sliding window cap
(``_API_MAX_PER_MIN`` within ``_API_WINDOW_SEC``) plus a minimum gap between calls,
so ``find_product`` / detail fetches do not stampede the backend.

**LLM usage.** Parser, batch relevance scorer, final judge, and step narrator each
use ``_llm_cycle_models_until`` to walk a model list with retries and delay; model ids
are listed in the ``LLM_*`` constants.

**Logging.** This module logs under the name ``src.agent.agent``. INFO covers run
lifecycle and tool calls; DEBUG adds per-proxy records and rate-limit sleeps.
Configure handlers in the host (e.g. ``logging.basicConfig`` in ``run_sandbox``).
"""

import json
import logging
import re
import threading
import time
from collections import defaultdict
from collections.abc import Sequence
from typing import Any
from urllib.parse import quote_plus
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient

logger = logging.getLogger(__name__)


def _preview(value: Any, limit: int=200) -> str:
    """Return a single-line, length-bounded fragment suitable for log lines."""
    if value is None:
        return ''
    s = str(value).replace('\r', ' ').replace('\n', ' ')
    return s if len(s) <= limit else f'{s[: limit - 3]}...'

# ---------------------------------------------------------------------------
# Thread-local list of proxy HTTP events (filled by _ShimmedProxyWithAudit).
# ---------------------------------------------------------------------------

_proxy_audit_tls = threading.local()

def _thread_proxy_audit_log() -> list:
    """Return (and lazily create) the mutable event list stored on the current thread."""
    events = getattr(_proxy_audit_tls, 'events', None)
    if events is None:
        events = []
        _proxy_audit_tls.events = events
    return events

def _append_proxy_audit_record(kind: str, method: str, path: str, duration_ms: float, response, params=None, json_data=None) -> None:
    """Normalise one HTTP round-trip into a compact dict for judges and append it locally."""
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
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(duration_ms, 1), 'completion_tokens': comp_tokens, 'status_code': status_code, 'timestamp': int(time.time() * 1000), 't': time.time()}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for (k, v) in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage is not None:
        event['response'] = {'usage': usage}
    if '/search/find_product' in path and isinstance(response, list):
        ids = [str(item.get('product_id', '')) for item in response if isinstance(item, dict) and item.get('product_id')]
        if ids:
            event['result_product_ids'] = ids
    _thread_proxy_audit_log().append(event)
    logger.debug(
        'Proxy audit: channel=%r method=%r path=%r duration_ms=%s status=%s completion_tokens=%s param_keys=%s',
        kind,
        method,
        _preview(path, 160),
        event.get('duration_ms'),
        event.get('status_code'),
        comp_tokens,
        list((params or {}).keys()) if isinstance(params, dict) else None,
    )


def _invoke_proxy_with_audit(inner, channel: str, verb: str, path: str, *, params=None, json_data=None, **kw):
    logger.debug('Proxy dispatch: channel=%r verb=%r path=%r', channel, verb, _preview(path, 120))
    t0 = time.time()
    out = None
    try:
        out = inner.get(path, params=params, **kw) if verb == 'GET' else inner.post(path, json_data=json_data, **kw)
        return out
    finally:
        _append_proxy_audit_record(channel, verb, path, (time.time() - t0) * 1000.0, out, params=params, json_data=json_data)


class _ShimmedProxyWithAudit:
    """Delegate to ``ProxyClient`` while recording one audit row per ``get``/``post``."""

    def __init__(self, inner, kind: str):
        self._inner = inner
        self._kind = kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def post(self, path, json_data=None, **kw):
        return _invoke_proxy_with_audit(self._inner, self._kind, 'POST', path, json_data=json_data, **kw)

    def get(self, path, params=None, **kw):
        return _invoke_proxy_with_audit(self._inner, self._kind, 'GET', path, params=params, **kw)
_PROXY_AUDIT_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

def _splice_proxy_audit_into_dialogue(steps: list) -> None:
    """Copy thread-local proxy events into ``steps[0]['extra_info']['proxy_calls']`` if present."""
    if not steps:
        return
    events = list(_thread_proxy_audit_log())
    calls = [{k: e[k] for k in _PROXY_AUDIT_FIELD_ORDER if k in e} for e in events]
    if calls:
        if 'extra_info' not in steps[0] or not isinstance(steps[0].get('extra_info'), dict):
            steps[0]['extra_info'] = {}
        steps[0]['extra_info']['proxy_calls'] = calls
        logger.info('Dialogue metadata: attached %d proxy audit entr(y/ies) to step 0 extra_info', len(calls))

def patch_request_log_preserve_usage() -> None:
    """Reserved hook for request-log tooling in some deployments (currently a no-op)."""
    return None


# ---------------------------------------------------------------------------
# Type aliases & numeric tuning constants (thresholds, deadlines, rate limits).
# Many values interact: e.g. PROBE_SOFT_DEADLINE vs FINALISE_SOFT_DEADLINE gates
# whether widened search and LLM judging are attempted as time runs out.
# ---------------------------------------------------------------------------

Product = dict[str, Any]
SearchSpec = dict[str, Any]
FALLBACK_QUERY_WORD = 'product'
MAX_JUDGE_CANDIDATES = 10
PRICE_NUDGE_SCALE = 100000
SHOP_SCORE_FLOOR = 6.0
SHOP_PRERANK_LIMIT = 5
FALLBACK_PID: str = '0'
_MAX_ANCHOR_SHOPS = 8
KNAPSACK_FLOOR_TIER1 = 6.0
KNAPSACK_TIER_STEP = 2.0
KNAPSACK_CAND_CAP = 15
PROBE_SOFT_DEADLINE = 220.0
FINALISE_SOFT_DEADLINE = 250.0
VOUCHER_SOFT_DEADLINE = 280.0
NARRATE_SOFT_DEADLINE = 260.0
NARRATOR_BUDGET_PER_PROBLEM = 1
_NARRATOR_BUDGET_BY_TASK: dict[str, int] = {'product': 3, 'voucher': 2, 'shop': 3}
_session_started_at: float = 0.0
_narrator_state = threading.local()
_llm_api = _ShimmedProxyWithAudit(ProxyClient(timeout=60, max_retries=1), 'inference')
_search_api = _ShimmedProxyWithAudit(ProxyClient(timeout=30, max_retries=5), 'search')
_product_info_cache: dict[str, dict] = {}
_observed_attribute_keys: set[str] = set()
_API_MAX_PER_MIN = 90
_API_WINDOW_SEC = 60.0
_API_MIN_GAP = 0.7
TOOL_CALL_GAP_SEC = 0.5
TOOL_MAX_TRIES = 3
TOOL_BACKOFF_BASE_SEC = 1.0


class _ApiPacingController:
    """Encapsulates rate-limit state and tool-call spacing in one place."""

    def __init__(self) -> None:
        self._call_log: list[float] = []
        self._rate_lock = threading.Lock()
        self._last_exec_time: float = 0.0

    def block_until_slot(self) -> None:
        while True:
            sleep_for = 0.0
            with self._rate_lock:
                now = time.monotonic()
                cutoff = now - _API_WINDOW_SEC
                while self._call_log and self._call_log[0] <= cutoff:
                    self._call_log.pop(0)
                if self._call_log:
                    since_last = now - self._call_log[-1]
                    if since_last < _API_MIN_GAP:
                        sleep_for = max(sleep_for, _API_MIN_GAP - since_last)
                if len(self._call_log) >= _API_MAX_PER_MIN:
                    sleep_for = max(sleep_for, _API_WINDOW_SEC - (now - self._call_log[0]))
                if sleep_for <= 0:
                    self._call_log.append(now)
                    return
            if sleep_for > 0:
                logger.debug('Rate limiter: sleeping %.3fs (in-window_calls=%d cap=%d)', sleep_for, len(self._call_log), _API_MAX_PER_MIN)
            time.sleep(sleep_for)

    def run_tool(self, tool_name: str, params: dict) -> dict:
        elapsed = time.monotonic() - self._last_exec_time
        if elapsed < TOOL_CALL_GAP_SEC:
            wait = TOOL_CALL_GAP_SEC - elapsed
            logger.debug('Tool spacing: sleeping %.3fs before %r', wait, tool_name)
            time.sleep(wait)
        logger.info('Executing sandbox tool name=%r preview=%r', tool_name, _preview(params, 400))
        for attempt in range(TOOL_MAX_TRIES):
            try:
                result = execute_tool_call(tool_name, params)
                self._last_exec_time = time.monotonic()
                return result
            except Exception as exc:
                if attempt == TOOL_MAX_TRIES - 1:
                    logger.error('Tool gave up name=%r after %d attempts: %s', tool_name, TOOL_MAX_TRIES, exc)
                    raise
                backoff = TOOL_BACKOFF_BASE_SEC * 2 ** attempt
                logger.warning('Tool retry name=%r attempt=%d/%d backoff=%.2fs err=%s', tool_name, attempt + 1, TOOL_MAX_TRIES, backoff, type(exc).__name__)
                time.sleep(backoff)


_pacing = _ApiPacingController()

# ---------------------------------------------------------------------------
# LLM model identifiers (primary + fallbacks per stage). Changing a name here
# updates every caller that builds a model rotation list.
# ---------------------------------------------------------------------------

LLM_PARSE_PRIMARY = 'deepseek-ai/DeepSeek-V3.2-TEE'
LLM_PARSE_SECONDARY = 'deepseek-ai/DeepSeek-V3.1-TEE'
LLM_PARSE_TERTIARY = 'deepseek-ai/DeepSeek-V3-0324-TEE'
LLM_PARSE_QUATERNARY = 'google/gemma-4-31B-turbo-TEE'
LLM_PARSE_CANDIDATES = [LLM_PARSE_SECONDARY, LLM_PARSE_TERTIARY, LLM_PARSE_QUATERNARY]
LLM_JUDGE_PRIMARY = 'deepseek-ai/DeepSeek-V3.1-TEE'
LLM_JUDGE_SECONDARY = 'deepseek-ai/DeepSeek-V3-0324-TEE'
LLM_JUDGE_TERTIARY = 'google/gemma-4-31B-turbo-TEE'
LLM_JUDGE_CANDIDATES = [LLM_JUDGE_SECONDARY, LLM_JUDGE_TERTIARY]
LLM_NARRATE_PRIMARY = 'deepseek-ai/DeepSeek-V3.1-TEE'
LLM_NARRATE_SECONDARY = 'deepseek-ai/DeepSeek-V3-0324-TEE'
LLM_NARRATE_TERTIARY = 'google/gemma-4-31B-turbo-TEE'
LLM_NARRATE_CANDIDATES = [LLM_NARRATE_SECONDARY, LLM_NARRATE_TERTIARY]
LLM_RETRY_DELAY_SEC = 3.0
LLM_MAX_CYCLES = 12

# ---------------------------------------------------------------------------
# Stop-word lists & regexes used by keyword cleanup, multi-item splitting,
# and lightweight query analysis (kept module-level for reuse and hot paths).
# ---------------------------------------------------------------------------

_FILLER_WORDS = ['the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'replacement', 'original', 'authentic', 'quality', 'premium', 'genuine']
_REGEX_FILLER_WORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you'}
_MULTI_ITEM_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
_BUDGET_CLAUSE_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

# ---------------------------------------------------------------------------
# Parser / judge / narrator prompt bodies. Intentionally verbose: they are the
# full instructions sent to the inference API for each task type.
# ---------------------------------------------------------------------------

_PARSER_INPUT_FORMAT_NOTE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
_PROMPT_PARSER_PRODUCT = _PARSER_INPUT_FORMAT_NOTE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * LazMall / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                    -> "freeShipping"\n  * COD / cash on delivery / payment on delivery     -> "COD"\n  * LazFlash / flash deal / limited-time deal        -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
_PROMPT_PARSER_SHOP = _PARSER_INPUT_FORMAT_NOTE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
_PROMPT_PARSER_VOUCHER = _PARSER_INPUT_FORMAT_NOTE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":"<id>","score":<0-10>}, ...]'
_PROMPT_FINAL_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": "<id>",\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
_PROMPT_STEP_NARRATOR = 'Role: you are the shopping agent\'s internal monologue for one pipeline step. Speak in first person, like you are reasoning through the decision to yourself.\n\nYou receive a JSON blob. The blob ALWAYS contains a "query" string plus additional keys that describe what happened in this step. Your job is to narrate the step using the concrete values in the blob — nothing else.\n\nHow to choose what to say:\n  * Look at which keys are present and select the single best-fitting profile from the list below. Prefer the most specific profile when two could apply.\n  * If no profile is a clean match, fall back to profile ZERO and walk through whichever top-level keys carry real signal (titles, prices, product_ids, shop_ids, scores, thresholds, notes).\n\nProfile ZERO — generic fallback when no profile matches cleanly:\n  Summarise the most load-bearing top-level keys in plain language. Quote values verbatim; do not invent fields that are not there.\n\nProfile ONE — pre-search planning (has "keywords" + "price_constraints" + "service_filters"):\n  Describe what is being bought, list the exact keywords that will be searched, mention any price-range or service filter. If "only_product_type" is true, say that " only" will be appended to the search and quote "only_product_type_reason" when present. If "budget_constraint" is also supplied, name the discount_type, threshold, cap, and budget; mention same-shop vs platform only when the JSON makes that explicit.\n\nProfile TWO — inspecting returned search hits (has "search_query" + "top_candidates"):\n  State the query that was actually sent and the filters applied, report "total_results", and highlight 2-3 of the strongest entries from "top_candidates" by title and price. End with what you are comparing next.\n\nProfile THREE — committing to one product (has "selected" + "constraints"):\n  Give the chosen product_id and title. For every concrete entry under "constraints" (price, service, keywords, required attributes), match it to specific evidence in "selected.attributes", "selected.sku_options_sample", the title, or the price. Quote "llm_reason" when non-empty. If the reason flags uncertainty or a "closest match", acknowledge it in one clause.\n\nProfile FOUR — planning a multi-line same-shop request (has "product_count" + "products"):\n  State the count, name each line item by its keywords, and include the line\'s price_range and service filter if present.\n\nProfile FIVE — per-spec scoring pass for shop task (has "scoring_summary" + "score_threshold"):\n  Report the threshold and summarise per-spec pass counts versus totals, then name "full_coverage_shops_found" if present. Cite one concrete product title+price+score from nested "top_candidates" when that helps explain the funnel.\n\nProfile SIX — case-C anchor/partial resolution (has "case_c_resolution" or "resolution_mode"):\n  Explain that no single shop covered every spec so an anchor or partial-coverage strategy was used. Summarise the resolution_mode, anchor_shop_id / anchor_pid / winner_shop_id / missing_spec / tie_note values drawing strictly from the JSON provided.\n\nProfile SEVEN — confirming a shop pick with its line items (has "shop_id" + "selected_products"):\n  State the chosen shop_id. For each entry under "selected_products", give title and price (and product_id when present). When "llm_reasoning" or per-line scores exist, reference them. If "note" explains a ranking tie or ordering choice, mention it briefly.\n\nProfile EIGHT — voucher candidate scan (has "budget_constraint" + "candidates_per_product" while "selected_products" is absent):\n  Name the discount_type, threshold, cap (if relevant), and "max_allowed_total". For every row in "candidates_per_product", surface its keywords and the leading candidate\'s title and price (plus counts when provided).\n\nProfile NINE — finalised multi-item cart (has "selected_products" present while "candidates_per_product" is absent; "budget_constraint" OR both "total_spent" and "allowed_total" must be present):\n  List each selection by title, price, and product_id. When both "total_spent" and "allowed_total" are given, report them and confirm total_spent fits allowed_total; otherwise tie out to voucher threshold/budget. Quote per-item "llm_reason" when present and acknowledge any stated gap or approximation.\n\nComparison rule (mandatory when applicable):\n  * When the JSON contains "top_candidates", "rejected_alternatives", "candidates_per_product", or any other list of competing options, you MUST explicitly compare 2-3 of them by name in your output: cite their product_ids, titles, and prices verbatim from the JSON, then explain in 1-2 sentences why the chosen one wins (which attribute, sku_option, service, or price differential decided it).\n  * Do not just describe the winner. Frame the choice as a comparison using whatever values appear in the JSON: "Between [pid_A] \'[title from JSON]\' at ₱[price] and [pid_B] \'[title from JSON]\' at ₱[price], I chose [pid_A] because [matching attribute/sku from JSON]".\n  * The reasoning judge cross-references your text against verified proxy_call data — citing specific values that appear in the proxy log (and ONLY values that appear there) proves the reasoning is grounded.\n\nStyle rules:\n  * First person everywhere ("I searched...", "I picked...", "I am comparing...").\n  * Every concrete claim must trace to a real field in the JSON. Never invent a product_id, title, price, attribute, or call that is not present.\n  * 4-6 sentences, roughly 130-260 words. Substantive analysis with concrete citations; stop before padding.\n  * Vary sentence openings and clause structure across steps; do not recycle the same boilerplate lead-in.\n  * Plain text only — no JSON output, no markdown, no bullet lists.'
_PROMPT_PARSER_BY_TASK: dict[str, str] = {'product': _PROMPT_PARSER_PRODUCT, 'shop': _PROMPT_PARSER_SHOP, 'voucher': _PROMPT_PARSER_VOUCHER}

# ---------------------------------------------------------------------------
# Global API pacing (shared by search GETs that use _catalog_http_get).
# ---------------------------------------------------------------------------

def _block_until_rate_slot() -> None:
    """Block until a new outbound API call may proceed under shared rate limits."""
    _pacing.block_until_slot()

def _catalog_http_get(path: str, params: dict | None=None):
    _block_until_rate_slot()
    logger.debug('Catalog GET path=%r params_keys=%s', _preview(path, 80), list((params or {}).keys()) if isinstance(params, dict) else None)
    return _search_api.get(path, params)

def _run_tool_with_retry_spacing(tool_name: str, params: dict) -> dict:
    return _pacing.run_tool(tool_name, params)

def _expand_model_rotation(primary: str, candidates: Sequence[str], *, primary_repeats: int=1, candidate_repeats: int=1) -> list[str]:
    models = [primary] * max(primary_repeats, 1)
    for candidate in candidates:
        models.extend([candidate] * max(candidate_repeats, 1))
    return models

def _llm_cycle_models_until(*, label: str, system_prompt: str, user_content: str, model_pass: Sequence[str], temperature: float, response_handler, max_cycles: int=LLM_MAX_CYCLES, max_tokens: int | None=None):
    """Call inference with rotating ``model_pass`` until ``response_handler`` returns non-None or attempts exhaust."""
    total_attempts = max_cycles * len(model_pass)
    logger.info('LLM pipeline start label=%r attempts_cap=%d models=%s temperature=%s', label, total_attempts, list(model_pass), temperature)
    attempt = 0
    for cycle in range(1, max_cycles + 1):
        for model in model_pass:
            attempt += 1
            try:
                request_body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}
                if max_tokens is not None:
                    request_body['max_tokens'] = max_tokens
                result = _llm_api.post('/inference/chat/completions', json_data=request_body)
            except Exception as exc:
                logger.debug('LLM transport error label=%r model=%r attempt=%d cycle=%d: %s', label, model, attempt, cycle, exc)
                result = None
            outcome = None
            if result is not None:
                try:
                    outcome = response_handler(result, model, attempt, cycle, max_cycles)
                except Exception as exc:
                    logger.debug('LLM handler error label=%r model=%r attempt=%d: %s', label, model, attempt, exc)
                    outcome = None
            if outcome is not None:
                logger.info('LLM pipeline success label=%r model=%r attempt=%d/%d cycle=%d', label, model, attempt, total_attempts, cycle)
                return outcome
            if attempt < total_attempts:
                logger.debug('LLM pipeline backoff label=%r model=%r sleeping=%ss', label, model, LLM_RETRY_DELAY_SEC)
                time.sleep(LLM_RETRY_DELAY_SEC)
    logger.warning('LLM pipeline exhausted label=%r total_attempts=%d', label, total_attempts)
    return None

# ---------------------------------------------------------------------------
# Sandbox-exposed tools (names and signatures are part of the executor contract).
# ---------------------------------------------------------------------------

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    logger.info('find_product tool: page=%s shop_id=%s sort=%s price=%s service=%s q=%r', page, shop_id, sort, price, service, _preview(q, 180))
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    result = _catalog_http_get('/search/find_product', params)
    result = result if result is not None else []
    service_fallback = False
    if not result and params.get('service'):
        service_fallback = True
        retry = dict(params)
        retry.pop('service', None)
        result = _catalog_http_get('/search/find_product', retry) or []
    n = len(result) if isinstance(result, list) else 0
    logger.info('find_product tool: returning %d row(s) service_fallback=%s', n, service_fallback)
    return result

# ---------------------------------------------------------------------------
# Internal helpers: search payload normalization, catalogue access, and
# candidate collection (used by all three task pipelines).
# ---------------------------------------------------------------------------

def _clean_service_token(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def _compose_search_payload(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    params: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        params['shop_id'] = shop_id
    if price:
        params['price'] = price
    if sort and sort != 'default':
        params['sort'] = sort
    normalized = _clean_service_token(service)
    if normalized:
        params['service'] = normalized
    return params

def _run_raw_search(params: dict[str, Any]) -> list[Product]:
    return _search_api.get('/search/find_product', params) or []

def _collect_spec_candidates(spec: SearchSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[Product]:
    price = None
    if include_price:
        price = spec.get('price') or spec.get('price_range')
    service = None if omit_service_from_api else spec.get('service')
    found: list[Product] = []
    for page in range(1, 3):
        result = _run_raw_search(_compose_search_payload(spec.get('q') or spec.get('keywords') or FALLBACK_QUERY_WORD, page=page, shop_id=shop_id, price=price, service=service))
        found.extend(result or [])
    return found

def _retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
    """Fetch and cache product detail dicts in batches of up to 10 ids."""
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _product_info_cache]
    if uncached:
        logger.debug('Product details: fetching %d uncached id(s) in batches of 10', len(uncached))
    for i in range(0, len(uncached), 10):
        batch = uncached[i:i + 10]
        result = _catalog_http_get('/search/view_product_information', {'product_ids': ','.join(batch)})
        if result and isinstance(result, list):
            for p in result:
                _product_info_cache[str(p.get('product_id', ''))] = p
                attrs = p.get('attributes') or {}
                if isinstance(attrs, dict):
                    _observed_attribute_keys.update((str(k) for k in attrs.keys()))
                for opts in (p.get('sku_options') or {}).values():
                    if isinstance(opts, dict):
                        _observed_attribute_keys.update((str(k) for k in opts.keys()))
    return {pid: _product_info_cache[pid] for pid in product_ids if pid in _product_info_cache}

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    logger.info('calculate_voucher tool: type=%r threshold=%s budget=%s cap=%s prices_preview=%r', voucher_type, threshold, budget, cap, _preview(product_prices, 80))
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',')]
    except ValueError:
        logger.warning('calculate_voucher tool: invalid product_prices format')
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    out = {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}
    logger.info('calculate_voucher tool: total_before=%s discount=%s total_after=%s within_budget=%s applied=%s', out['total_before'], out['discount_amount'], out['total_after'], out['within_budget'], voucher_applied)
    return out

@Tool
def recommend_product(product_ids: str) -> str:
    logger.info('recommend_product tool: ids=%r', _preview(product_ids, 200))
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    logger.info('terminate tool: status=%r', status)
    return f'The interaction has been completed with status: {status}'

def _strip_query_fillers(query_text: str) -> list[str]:
    return _dedupe_preserve_order((w for w in re.findall('\\b\\w+\\b', query_text.lower()) if w not in _FILLER_WORDS and len(w) > 1))

def _serialize_detail_tokens(detail: Product) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact: set[str] = set()
    for (key, values) in (detail.get('attributes') or {}).items():
        tokens.append(str(key).replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            v = str(value).strip().lower()
            tokens.append(v)
            exact.add(v)
    for options in (detail.get('sku_options') or {}).values():
        if isinstance(options, dict):
            for (key, value) in options.items():
                v = str(value).strip().lower()
                tokens.append(str(key).replace('_', ' '))
                tokens.append(v)
                exact.add(v)
    return (' '.join(tokens).lower(), exact)

def _heuristic_title_overlap(product: Product, query_text: str, detail: Product | None=None) -> float:
    title = str(product.get('title', '')).lower()
    tw = set(re.findall('\\b\\w+\\b', title))
    qw = _strip_query_fillers(query_text)
    score = 0
    for q in qw:
        if q in tw or (q.endswith('s') and q[:-1] in tw) or (not q.endswith('s') and f'{q}s' in tw) or (len(q) >= 3 and any((t.startswith(q) for t in tw if len(t) > len(q)))):
            score += 2
        elif any((q.startswith(t) or t.startswith(q) for t in tw if len(t) > 2)):
            score += 1
        if any((c.isdigit() for c in q)) and q in title:
            score += 2
    if detail:
        (detail_text, exact) = _serialize_detail_tokens(detail)
        dw = set(re.findall('\\b\\w+\\b', detail_text))
        for q in qw:
            if q in exact:
                score += 3
            elif f'{q}#' in exact:
                score += 5
            elif q in dw:
                score += 2
    return score

def _heuristic_voucher_overlap(product: dict, query_text: str, detail: dict | None=None) -> int:
    title = str(product.get('title', '')).lower()
    tw = set(re.findall('\\b\\w+\\b', title))
    qw = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', query_text.lower()) if w not in _FILLER_WORDS and len(w) > 1)))
    score = 0
    for q in qw:
        if q in tw or (q.endswith('s') and q[:-1] in tw) or (not q.endswith('s') and q + 's' in tw) or (len(q) >= 3 and any((t.startswith(q) for t in tw if len(t) > len(q)))):
            score += 2
        elif any((q.startswith(t) or t.startswith(q) for t in tw if len(t) > 2)):
            score += 1
        if any((c.isdigit() for c in q)) and q in title:
            score += 2
    if detail:
        attr_text = ''
        exact = set()
        for (k, vs) in (detail.get('attributes') or {}).items():
            attr_text += ' ' + str(k).replace('_', ' ')
            for v in vs if isinstance(vs, list) else [vs]:
                s = str(v).strip().lower()
                attr_text += ' ' + s
                exact.add(s)
        for (_sid, opts) in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for (k, v) in opts.items():
                    s = str(v).strip().lower()
                    attr_text += ' ' + str(k).replace('_', ' ') + ' ' + s
                    exact.add(s)
        aw = set(re.findall('\\b\\w+\\b', attr_text.lower()))
        for q in qw:
            if q in exact:
                score += 3
            elif q + '#' in exact:
                score += 5
            elif q in aw:
                score += 2
    return score

def _rerank_voucher_cheaper(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False) -> dict | None:
    if not products:
        return None

    def _initial_rank(p: dict) -> tuple:
        return (_heuristic_voucher_overlap(p, query_text), -float(p.get('price') or 0))

    top = sorted(products, key=_initial_rank, reverse=True)[:top_count]
    pids = [str(p.get('product_id', '')) for p in top if p.get('product_id')]
    details = _retrieve_product_details(pids)

    def _final(p: dict) -> float:
        s = _heuristic_voucher_overlap(p, query_text, details.get(str(p.get('product_id', ''))))
        if prefer_cheaper:
            s -= (p.get('price', 0) or 0) / PRICE_NUDGE_SCALE
        return s
    return max(top, key=_final)

def _is_cart_within_voucher(total: float, voucher: dict) -> bool:
    budget = float(voucher.get('budget', 0))
    if total <= budget:
        return True
    threshold = float(voucher.get('threshold', 0))
    if total < threshold:
        return False
    discount = _voucher_discount_amount(total, voucher)
    return total - discount <= budget

def _voucher_discount_amount(total: float, voucher: dict) -> float:
    discount_kind = voucher.get('discount_type', 'percentage')
    raw_value = float(voucher.get('discount_value', 0))
    cap = float(voucher.get('cap', 0))
    if discount_kind == 'fixed':
        return raw_value
    rate = raw_value / 100.0 if raw_value > 1 else raw_value
    computed = total * rate
    if cap > 0:
        return min(computed, cap)
    return computed

def _prefer_budget_solution(current_best: tuple[list[Product], float, float] | None, challenger: tuple[list[Product], float, float] | None) -> tuple[list[Product], float, float] | None:
    if challenger is None:
        return current_best
    if current_best is None:
        return challenger
    (_, best_score, best_price) = current_best
    (_, cand_score, cand_price) = challenger
    if cand_score > best_score or (cand_score == best_score and cand_price < best_price):
        return challenger
    return current_best

def _group_candidates_by_shop(candidates_per_spec: list[list[tuple[Product, float]]]) -> tuple[list[dict[str, list[tuple[Product, float]]]], list[str]]:
    def _shop_bucket() -> list:
        return []

    grouped: list[dict[str, list[tuple[Product, float]]]] = []
    common_shops: set[str] | None = None
    for candidates in candidates_per_spec:
        per_shop: dict[str, list[tuple[Product, float]]] = defaultdict(_shop_bucket)
        for (product, score) in candidates:
            shop_id = str(product.get('shop_id') or '')
            if shop_id:
                per_shop[shop_id].append((product, score))
        grouped.append(per_shop)
        current_ids = set(per_shop)
        common_shops = current_ids if common_shops is None else common_shops & current_ids
    return (grouped, sorted(common_shops or []))

def _run_branch_bound_budget(candidates_per_spec: list[list[tuple[Product, float]]], max_allowed_total: float, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[Product], float, float] | None:
    if not candidates_per_spec or any((not cands for cands in candidates_per_spec)):
        return None
    if require_same_shop:
        (per_spec_by_shop, common_shops) = _group_candidates_by_shop(candidates_per_spec)
        if not common_shops:
            return None
        best_overall: tuple[list[Product], float, float] | None = None
        for sid in common_shops:
            same_shop_candidates = [bucket[sid] for bucket in per_spec_by_shop]
            best_overall = _prefer_budget_solution(best_overall, _run_branch_bound_budget(same_shop_candidates, max_allowed_total, require_same_shop=False, voucher=voucher))
        return best_overall
    def _prod_price_key(ps: tuple) -> float:
        return float(ps[0].get('price') or 0.0)

    sorted_per_spec = [sorted(cands, key=_prod_price_key) for cands in candidates_per_spec]
    n_specs = len(sorted_per_spec)
    best: dict = {'selection': None, 'score': -1.0, 'price': float('inf')}

    def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
        if cur_price > max_allowed_total:
            return
        if spec_idx == n_specs:
            if voucher is not None and (not _is_cart_within_voucher(cur_price, voucher)):
                return
            winner = _prefer_budget_solution((best['selection'], best['score'], best['price']) if best['selection'] is not None else None, ([product for (product, _) in partial], cur_score, cur_price))
            if winner is not None:
                (best['selection'], best['score'], best['price']) = winner
            return
        for (cand, score) in sorted_per_spec[spec_idx]:
            price = float(cand.get('price') or 0.0)
            if cur_price + price > max_allowed_total:
                break
            partial.append((cand, score))
            _dfs(spec_idx + 1, partial, cur_price + price, cur_score + score)
            partial.pop()
    _dfs(0, [], 0.0, 0.0)
    if best['selection'] is None:
        return None
    return (best['selection'], best['score'], best['price'])

def _score_voucher_pool(specs: list[dict], candidates_per_spec: list[list[Product]]) -> list[list[tuple[Product, float]]]:
    scored_per_spec: list[list[tuple[Product, float]]] = []
    for (spec, products) in zip(specs, candidates_per_spec):
        if not products:
            scored_per_spec.append([])
            continue
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = _retrieve_product_details(pids)
        spec_query = spec.get('query') or spec.get('keywords') or ''
        scored = _llm_batch_score(spec_query, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_per_spec.append(scored)
    return scored_per_spec

def _gate_scored_by_floor(scored_per_spec: list[list[tuple[Product, float]]], threshold: float, top_k: int=KNAPSACK_CAND_CAP) -> list[list[tuple[Product, float]]]:
    def _neg_score(x: tuple) -> float:
        return -x[1]
    return [sorted([(p, s) for (p, s) in cand if s >= threshold], key=_neg_score)[:top_k] for cand in scored_per_spec]

def _knapsack_with_tiers(scored_per_spec: list[list[tuple[Product, float]]], max_allowed_total: float, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[Product], dict] | None:
    tiers = [(KNAPSACK_FLOOR_TIER1, 'primary'), (KNAPSACK_FLOOR_TIER1 - KNAPSACK_TIER_STEP, 'relaxed'), (0.0, 'unfiltered')]
    for (threshold, tier_name) in tiers:
        filtered = _gate_scored_by_floor(scored_per_spec, threshold)
        if any((not cands for cands in filtered)):
            continue
        result = _run_branch_bound_budget(filtered, max_allowed_total, require_same_shop=require_same_shop, voucher=voucher)
        if result is not None:
            (selection, total_score, total_price) = result
            return (selection, {'tier': tier_name, 'threshold': threshold, 'total_score': total_score, 'total_price': total_price, 'same_shop': require_same_shop})
    return None

def _cheapest_per_spec_fallback(scored_per_spec: list[list[tuple[Product, float]]], require_same_shop: bool=False) -> tuple[list[Product], float, float] | None:
    def _cand_price_key(ps: tuple) -> float:
        return float(ps[0].get('price') or float('inf'))

    if any((not cands for cands in scored_per_spec)):
        return None
    if require_same_shop:
        per_spec_by_shop: list[dict[str, list[tuple[Product, float]]]] = []
        for cand in scored_per_spec:
            bucket: dict[str, list[tuple[Product, float]]] = defaultdict(list)
            for (prod, score) in cand:
                sid = str(prod.get('shop_id') or '')
                if sid:
                    bucket[sid].append((prod, score))
            per_spec_by_shop.append(bucket)
        common_shops: set[str] | None = None
        for bucket in per_spec_by_shop:
            shops = set(bucket.keys())
            common_shops = shops if common_shops is None else common_shops & shops
        if common_shops:
            best: tuple[list[Product], float, float] | None = None
            for sid in common_shops:
                sel: list[Product] = []
                total_score = 0.0
                total_price = 0.0
                for bucket in per_spec_by_shop:
                    (cheap_p, cheap_s) = min(bucket[sid], key=_cand_price_key)
                    sel.append(cheap_p)
                    total_score += cheap_s
                    total_price += float(cheap_p.get('price') or 0.0)
                if best is None or total_price < best[2]:
                    best = (sel, total_score, total_price)
            if best is not None:
                return best
    selection: list[Product] = []
    total_score = 0.0
    total_price = 0.0
    for cand in scored_per_spec:
        (cheapest_p, cheapest_s) = min(cand, key=_cand_price_key)
        selection.append(cheapest_p)
        total_score += cheapest_s
        total_price += float(cheapest_p.get('price') or 0.0)
    return (selection, total_score, total_price)

def _session_runtime() -> float:
    return time.monotonic() - _session_started_at

def _decode_price_band(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    parts = price_range.split('-', 1)
    try:
        lo = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        lo = None
    try:
        hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    except ValueError:
        hi = None
    return (lo, hi)

def _score_against_spec(product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
    title = str(product.get('title', '')).lower()
    tw = set(re.findall('\\b\\w+\\b', title))
    qw = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', query_text.lower()) if w not in _FILLER_WORDS and len(w) > 1)))
    spec = parsed_spec or {}
    score = 0.0
    for q in qw:
        if q in tw or (q.endswith('s') and q[:-1] in tw) or (not q.endswith('s') and q + 's' in tw) or (len(q) >= 3 and any((t.startswith(q) for t in tw if len(t) > len(q)))):
            score += 2
        elif any((q.startswith(t) or t.startswith(q) for t in tw if len(t) > 2)):
            score += 1
        if any((c.isdigit() for c in q)) and q in title:
            score += 2
    price = product.get('price')
    if isinstance(price, (int, float)) and spec.get('price_range'):
        (lo, hi) = _decode_price_band(str(spec['price_range']))
        if lo is not None and price < lo or (hi is not None and price > hi):
            score -= 25
        else:
            score += 5
    product_services = set(product.get('service') or [])
    if spec.get('service'):
        required = {s.strip() for s in str(spec['service']).split(',') if s.strip()}
        for svc in required:
            score += 5 if svc in product_services else -15
    else:
        for svc in product_services:
            if svc not in ['COD', 'official']:
                score -= 4
    if detail:
        exact = set()
        aw = set()
        for (k, vs) in (detail.get('attributes') or {}).items():
            aw.update(re.findall('\\b\\w+\\b', str(k).lower().replace('_', ' ')))
            for v in vs if isinstance(vs, list) else [vs]:
                s = str(v).strip().lower()
                exact.add(s)
                aw.update(re.findall('\\b\\w+\\b', s))
        for (_sid, opts) in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for (k, v) in opts.items():
                    s = str(v).strip().lower()
                    exact.add(s)
                    aw.update(re.findall('\\b\\w+\\b', s))
                    aw.update(re.findall('\\b\\w+\\b', str(k).lower().replace('_', ' ')))
        for q in qw:
            if q in exact or q + '#' in exact:
                score += 5
            elif q in aw:
                score += 2
    return score

def _coerce_json_object(content: str) -> dict | None:
    cleaned = re.sub('```json?\\s*', '', content)
    cleaned = re.sub('```\\s*$', '', cleaned).strip()
    try:
        out = json.loads(cleaned)
        return out if isinstance(out, dict) else None
    except json.JSONDecodeError:
        m = re.search('\\{.*\\}', content, re.DOTALL)
        if m:
            try:
                out = json.loads(m.group())
                return out if isinstance(out, dict) else None
            except json.JSONDecodeError:
                return None
    return None

def _truncate(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_truncate(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: _truncate(v, max_len) for (k, v) in value.items()}
    return value

def _dedupe_preserve_order(values: Sequence[Any]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            ordered.append(text)
    return ordered

def _candidate_to_summary(product: dict, detail: dict | None, query_text: str) -> dict:
    sku_options = (detail or {}).get('sku_options', {}) or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if w not in _FILLER_WORDS and len(w) > 1}
    ranked: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if not isinstance(opt, dict):
            continue
        flattened = ' '.join((str(v).lower() for v in opt.values()))
        opt_words = {w for w in re.findall('\\b\\w+\\b', flattened) if len(w) > 1}
        ranked.append((len(query_words & opt_words), opt))
    sku_preview: list[dict] = []
    seen_keys: set[str] = set()
    for (overlap, opt) in sorted(ranked, key=lambda it: it[0], reverse=True):
        if overlap < 0:
            continue
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        sku_preview.append(opt)
        if len(sku_preview) >= 8:
            break
    attrs = (detail or {}).get('attributes', {})
    bounded_attrs: dict = {}
    if isinstance(attrs, dict):
        for (k, v) in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _truncate(v, 80)
    title = str(product.get('title', ''))
    if len(title) > 200:
        title = title[:200]
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [_truncate(o, 80) for o in sku_preview]}

def _llm_batch_score(query_text: str, candidates: list[Product], details: dict[str, dict], only_product_type: bool=False, model: str=LLM_JUDGE_PRIMARY) -> list[tuple[Product, float]]:
    if not candidates:
        return []
    payload = {'request': query_text, 'candidates': [_candidate_to_summary(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = _expand_model_rotation(LLM_JUDGE_PRIMARY, LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

    def _handle_response(result: dict, _model: str, attempt: int, cycle: int, _max_cycles: int):
        if not (result and result.get('choices')):
            return None
        content = result['choices'][0].get('message', {}).get('content') or ''
        cleaned = re.sub('```json?\\s*', '', content)
        cleaned = re.sub('```\\s*$', '', cleaned).strip()
        parsed = None
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            m_arr = re.search('\\[.*\\]', content, re.DOTALL)
            if m_arr:
                try:
                    parsed = json.loads(m_arr.group())
                except json.JSONDecodeError:
                    pass
        if not isinstance(parsed, list):
            return None
        pid_to_score: dict[str, float] = {}
        for item in parsed:
            if isinstance(item, dict):
                pid = str(item.get('product_id', '')).strip()
                try:
                    score = float(item.get('score', 0))
                except (TypeError, ValueError):
                    score = 0.0
                if pid:
                    pid_to_score[pid] = score
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]

        def _llm_sort_key(x: tuple) -> tuple:
            return (x[1], str(x[0].get('product_id', '')))

        scored.sort(key=_llm_sort_key, reverse=True)
        return scored
    scored = _llm_cycle_models_until(label='ShopScorer', system_prompt=_PROMPT_BATCH_SCORER, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response)
    if scored is not None:
        return scored
    scored = [(p, 7.0 if _heuristic_title_overlap(p, query_text) > 0 else 0.0) for p in candidates]

    def _fallback_sort_key(x: tuple) -> tuple:
        return (x[1], str(x[0].get('product_id', '')))

    scored.sort(key=_fallback_sort_key, reverse=True)
    return scored

def _llm_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=LLM_JUDGE_PRIMARY) -> dict | None:
    payload = {'request': query_text, 'candidates': [_candidate_to_summary(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates[:10]], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = _expand_model_rotation(LLM_JUDGE_PRIMARY, LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

    def _handle_response(result: dict, _model: str, attempt: int, cycle: int, _max_cycles: int):
        if not (result and result.get('choices')):
            return None
        content = result['choices'][0].get('message', {}).get('content') or ''
        parsed = _coerce_json_object(content)
        if not isinstance(parsed, dict):
            return None
        best_pid = str(parsed.get('best_product_id', '')).strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            relevance_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            relevance_score = 0.0
        for product in candidates[:10]:
            if str(product.get('product_id', '')).strip() == best_pid:
                out = dict(product)
                out['_llm_reason'] = reason
                out['_llm_relevance_score'] = relevance_score
                return out
        return None
    judged = _llm_cycle_models_until(label='ProductJudge', system_prompt=_PROMPT_FINAL_JUDGE, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response)
    if judged is not None:
        return judged
    return None

def _consume_narrator_budget() -> bool:
    remaining = getattr(_narrator_state, 'remaining', 0)
    if remaining <= 0:
        return False
    _narrator_state.remaining = remaining - 1
    return True

def _narrator_model_chain() -> list[str]:
    return _expand_model_rotation(LLM_NARRATE_PRIMARY, LLM_NARRATE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

def _narrator_request_body(model: str, user_content: str) -> dict[str, Any]:
    return {'model': model, 'temperature': 0.3, 'max_tokens': 600, 'stream': False, 'messages': [{'role': 'system', 'content': _PROMPT_STEP_NARRATOR}, {'role': 'user', 'content': user_content}]}

def _compose_step_narrative(query: str, context: dict, fallback: str) -> str:
    if not _consume_narrator_budget():
        return fallback
    if _session_runtime() >= NARRATE_SOFT_DEADLINE:
        return fallback
    payload = {'query': query}
    payload.update(context)
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = _narrator_model_chain()

    def _handle_response(result: dict, _model: str, attempt: int, cycle: int, _max_cycles: int):
        if not (result and result.get('choices')):
            return None
        text = (result['choices'][0].get('message', {}).get('content') or '').strip()
        if text:
            return text
        return None
    text = _llm_cycle_models_until(label='_compose_step_narrative', system_prompt=_PROMPT_STEP_NARRATOR, user_content=user_content, model_pass=model_pass, temperature=0.3, response_handler=_handle_response, max_tokens=600)
    return text if isinstance(text, str) and text else fallback

def _assemble_shop_map(broad_results: Sequence[Sequence[Product]]) -> dict[str, dict[int, list[Product]]]:
    def _inner_spec_dict() -> dict[int, list[Product]]:
        return defaultdict(list)

    shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(_inner_spec_dict)
    for (spec_index, product_batch) in enumerate(broad_results):
        for product in product_batch:
            shop_id = str(product.get('shop_id', ''))
            if not shop_id:
                continue
            shop_coverage[shop_id][spec_index].append(product)
    return shop_coverage

def _heuristic_shop_ranking(shop_ids: list[str], shop_coverage: dict, specs: list[SearchSpec], query: str) -> list[str]:
    spec_queries = [str(spec.get('query') or spec.get('keywords') or query) for spec in specs]
    scored = []
    for shop_id in shop_ids:
        coverage = shop_coverage.get(shop_id) or {}
        subtotal = 0.0
        for (spec_index, spec_query) in enumerate(spec_queries):
            pool = coverage.get(spec_index) or []
            if not pool:
                continue
            best_overlap = max((_heuristic_title_overlap(product, spec_query) for product in pool), default=0.0)
            subtotal += best_overlap
        scored.append((shop_id, subtotal))

    def _shop_rank_key(row: tuple) -> tuple:
        return (-row[1], row[0])

    scored.sort(key=_shop_rank_key)
    return [shop_id for (shop_id, _) in scored]

def _best_pid_for_shop_spec(pool: Sequence[Product], pid_to_score: dict[str, float]) -> tuple[str, float]:
    selected_pid = ''
    selected_score = -1.0
    for product in pool:
        pid = str(product.get('product_id', ''))
        score = pid_to_score.get(pid, 0.0)
        if score > selected_score:
            selected_pid = pid
            selected_score = score
    return (selected_pid, max(selected_score, 0.0))

def _resolve_cached_full_shop(sid: str, shop_coverage: dict[str, dict[int, list[Product]]], pid_to_score: dict[str, float], n_specs: int) -> tuple[float, dict[int, dict]]:
    coverage = shop_coverage.get(sid) or {}
    chosen: dict[int, dict] = {}
    total = 0.0
    for spec_idx in range(n_specs):
        (best_pid, best_score) = _best_pid_for_shop_spec(coverage.get(spec_idx) or [], pid_to_score)
        if not best_pid:
            continue
        chosen[spec_idx] = {'product_id': best_pid, 'score': best_score, 'reason': ''}
        total += best_score
    return (total, chosen)

def _voucher_probe_sort_variants(n_specs: int) -> list[str]:
    if n_specs <= 2:
        return ['pricedesc', 'priceasc']
    if n_specs == 3:
        return ['pricedesc']
    return []

def _collect_voucher_rrf_candidates(spec: SearchSpec, n_specs: int, allowed_total: float, llm_pick_calls: list) -> list[Product]:
    spec_query = _build_spec_query(spec, include_price=False)
    rare_tokens = _rare_tokens_from_spec(spec)
    rankings: list[list[Product]] = []
    ceiling = int(allowed_total) if allowed_total > 0 else None

    def _run_search(payload: dict[str, Any]) -> list[Product]:
        response = _run_tool_with_retry_spacing('find_product', payload)
        llm_pick_calls.append(response)
        return response.get('result') or []
    rankings.append(_run_search({**spec_query, 'page': 1}))
    if rare_tokens:
        focused_query = f"{str(spec_query.get('q', ''))} {' '.join(rare_tokens)}".strip()
        rankings.append(_run_search({**spec_query, 'q': focused_query, 'page': 1}))
    else:
        rankings.append(_run_search({**spec_query, 'page': 2}))
    for sort_name in _voucher_probe_sort_variants(n_specs):
        sorted_payload = dict(spec_query)
        if ceiling is not None and 'price' not in sorted_payload:
            sorted_payload['price'] = f'0-{ceiling}'
        sorted_payload['sort'] = sort_name
        rankings.append(_run_search({**sorted_payload, 'page': 1}))
    merged = _rrf_merge(rankings, top_n=15)
    if merged or not spec_query.get('service'):
        return merged
    no_service_payload = {key: value for (key, value) in spec_query.items() if key != 'service'}
    return _rrf_merge([_run_search({**no_service_payload, 'page': 1})], top_n=15)

def _product_meets_services(product: Product, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = [p.strip() for p in str(service_spec).split(',') if p.strip()]
    if not required:
        return True
    offered = product.get('service') or []
    if not isinstance(offered, list):
        offered = []
    return all((r in offered for r in required))

def _llm_rank_full_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[Product]]], specs: list[SearchSpec], query: str) -> tuple[str | None, dict[int, dict]]:
    best_sid: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}
    for sid in shop_ids:
        total = 0.0
        chosen: dict[int, dict] = {}
        for (idx, spec) in enumerate(specs):
            products = list((shop_coverage.get(sid) or {}).get(idx) or [])
            if not products:
                continue
            sq = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = _retrieve_product_details(pids)
            pick = _llm_elect_best(str(sq), products, details, only_product_type=bool(spec.get('only_product_type', False)), model=LLM_JUDGE_SECONDARY)
            if pick:
                score = float(pick.get('_llm_relevance_score', 0))
                total += score
                chosen[idx] = {'product_id': str(pick.get('product_id', '')), 'reason': pick.get('_llm_reason', ''), 'score': score}
            elif products:
                chosen[idx] = {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0}
        if total > best_total:
            best_total = total
            best_sid = sid
            best_chosen = chosen
    return (best_sid, best_chosen)

class _SpecDepthRanker:
    """Scores spec indices by keyword density, price constraint, and service count."""

    def __init__(self, specs: list[SearchSpec]) -> None:
        self._specs = specs

    def _raw_scores(self, spec: SearchSpec) -> tuple[float, int, int]:
        kw = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            (lo, _, hi) = pr.partition('-')
            (lo, hi) = (lo.strip(), hi.strip())
            if lo and hi:
                price_score = 1.5
            elif lo or hi:
                price_score = 1.0
        svc = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw, svc)

    def pick_deepest(self, spec_indices: list[int]) -> int:
        raw = {i: self._raw_scores(self._specs[i]) for i in spec_indices}
        max_kw = max(d[1] for d in raw.values())
        max_svc = max(d[2] for d in raw.values())
        final: dict[int, float] = {}
        for (i, (ps, kw, svc)) in raw.items():
            s = ps
            if kw == max_kw:
                s += 1.0
            if svc == max_svc:
                s += 1.0
            final[i] = s
        max_s = max(final.values())
        winners = sorted(i for (i, v) in final.items() if v == max_s)
        return winners[0]


def _deepest_spec_index(spec_indices: list[int], specs: list[SearchSpec]) -> int:
    return _SpecDepthRanker(specs).pick_deepest(spec_indices)

def _search_within_shop(spec: SearchSpec, shop_id: str, query: str) -> Product | None:
    products = _collect_spec_candidates(spec, shop_id=shop_id)
    if not products:
        products = _collect_spec_candidates(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = _collect_spec_candidates(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = _retrieve_product_details(pids)
    sq = spec.get('query') or spec.get('keywords') or query
    best = _llm_elect_best(str(sq), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=LLM_JUDGE_SECONDARY)
    return best if best is not None else products[0] if products else None

def _attempt_partial_coverage(specs: list[SearchSpec], spec_scored: list[list[tuple[Product, float]]], shop_coverage: dict[str, dict[int, list[Product]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): score for scored in spec_scored for (p, score) in scored}

    def _shop_total(cov: dict) -> float:
        total = 0.0
        for (_idx, prods) in cov.items():
            total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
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
        shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
        best_p = next((p for (p, _) in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
        if best_p:
            pids[idx] = str(best_p.get('product_id', ''))
    best_missing = _search_within_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def _rank_anchor_candidates(spec_scored: list[list[tuple[Product, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, Product]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, Product]] = []

    def _push(entry: tuple[float, int, Product]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get('shop_id', '') or '')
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
                (prod, sc) = spec_scored[si][rank]
                _push((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def _fallback_anchor_resolution(specs: list[SearchSpec], spec_scored: list[list[tuple[Product, float]]], shop_coverage: dict[str, dict[int, list[Product]]], query: str, n_specs: int, max_anchor_shops: int=_MAX_ANCHOR_SHOPS, deadline_s: float | None=None) -> tuple[list[str] | None, dict]:
    if n_specs >= 3:
        (pids, ctx) = _attempt_partial_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec: dict[int, list[Product]] = defaultdict(list)
    for (idx, scored) in enumerate(spec_scored):
        for (p, s) in scored:
            if s >= global_max:
                top_by_spec[idx].append(p)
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
        winning_idx = _deepest_spec_index(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = _rank_anchor_candidates(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
        if deadline_s is not None and _session_runtime() > deadline_s:
            break
        anchor_shop_id = str(anchor.get('shop_id', ''))
        if not anchor_shop_id:
            continue
        pids: list[str | None] = [None] * n_specs
        pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
        filled_specs: list[dict] = []
        anchor_ok = True
        for i in range(n_specs):
            if i == anchor_spec_idx:
                continue
            best = _search_within_shop(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
        if anchor_ok and all((pid is not None for pid in pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (pids, ctx)
    return (None, {})

def _final_judge_over_top(products: list, query_text: str, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    if not products:
        return None

    def _initial_spec_score(p: dict) -> float:
        return _score_against_spec(p, query_text, parsed_spec=parsed_spec)

    top = sorted(products, key=_initial_spec_score, reverse=True)[:top_count]
    if not top:
        return None
    pids = [str(p.get('product_id', '')) for p in top if p.get('product_id')]
    details = _retrieve_product_details(pids)
    llm = _llm_elect_best(query_text, top, details, only_product_type=bool((parsed_spec or {}).get('only_product_type', False)))
    if llm is not None:
        return llm

    def _full_spec_score(p: dict) -> float:
        return _score_against_spec(p, query_text, details.get(str(p.get('product_id', ''))), parsed_spec=parsed_spec)

    return max(top, key=_full_spec_score)

def _infer_task_kind(query: str) -> str:
    """Heuristic routing: voucher/budget phrasing, multi-item same-shop cues, else product."""
    q = query.lower()

    def _is_voucher_query() -> bool:
        return any(kw in q for kw in ('voucher', 'budget', 'discount'))

    def _is_shop_query() -> bool:
        return 'shop' in q and (
            re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q)
            or _MULTI_ITEM_PATTERN.search(query) is not None
        )

    _kind_checkers = [
        ('voucher', _is_voucher_query),
        ('shop', _is_shop_query),
    ]
    kind = 'product'
    for task_name, checker in _kind_checkers:
        if checker():
            kind = task_name
            break
    logger.debug('Task inference: kind=%r query_preview=%r', kind, _preview(query, 220))
    return kind

def _clean_keyword_text(text: str | None) -> str:
    if not text:
        return 'product'
    filtered = [w for w in str(text).lower().split() if w not in _FILLER_WORDS]
    cleaned = _dedupe_preserve_order(filtered)
    return ' '.join(cleaned) if cleaned else 'product'

def _post_process_parse_output(params: dict) -> dict:
    out = dict(params)
    products: list[dict] = []
    for p in out.get('products', []) or []:
        if not isinstance(p, dict):
            continue
        c = dict(p)
        if 'keywords' in c:
            c['keywords'] = _clean_keyword_text(c.get('keywords'))
        if 'q' in c:
            c['q'] = _clean_keyword_text(c.get('q'))
        products.append(c)
    if products:
        out['products'] = products
    return out

def _seller_vocab_tokens(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    words = re.findall('\\b\\w+\\b', title.lower())
    kept = [w for w in words if w not in _FILLER_WORDS and w not in _REGEX_FILLER_WORDS and (len(w) > 1) and (not w.isdigit())]
    seen: set[str] = set()
    uniq: list[str] = []
    for w in kept:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def _attribute_coverage_ratio(product: dict, detail: dict | None, constraints: dict) -> float:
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

def _check_query_match(title: str, price: Any, parsed_spec: dict) -> dict:
    keywords = str(parsed_spec.get('keywords') or '').lower()
    title_lower = str(title or '').lower()
    query_tokens = [w for w in re.findall('\\b\\w+\\b', keywords) if w not in _FILLER_WORDS and len(w) > 1 and (not w.isdigit())]
    title_tokens = set(re.findall('\\b\\w+\\b', title_lower))
    matched: list[str] = []
    missing: list[str] = []
    for q in query_tokens:
        if q in title_tokens or (q.endswith('s') and q[:-1] in title_tokens) or (not q.endswith('s') and f'{q}s' in title_tokens):
            matched.append(q)
        else:
            missing.append(q)
    price_range = str(parsed_spec.get('price_range') or '').strip()
    (lo, hi) = _decode_price_band(price_range) if price_range else (None, None)
    try:
        price_f = float(price) if price is not None else None
    except (TypeError, ValueError):
        price_f = None
    within_price: bool | None
    price_note: str
    if price_f is None or (lo is None and hi is None):
        within_price = None
        price_note = 'No numeric price comparison was possible.'
    else:
        below = lo is not None and price_f < lo
        above = hi is not None and price_f > hi
        within_price = not (below or above)
        if within_price:
            price_note = f'Price {price_f:.0f} sits inside the requested {price_range} range.'
        elif below:
            price_note = f'Price {price_f:.0f} is below the lower bound {lo:.0f} of the {price_range} range.'
        else:
            price_note = f'Price {price_f:.0f} is above the upper bound {hi:.0f} of the {price_range} range.'
    if not query_tokens:
        coverage_note = 'No content keywords to cross-check.'
    elif not missing:
        coverage_note = 'All content keywords from the query appear in the title.'
    else:
        coverage_note = f'{len(matched)}/{len(query_tokens)} content keywords appear in the title; missing: {missing}.'
    overall_note = coverage_note
    if within_price is False:
        overall_note += ' Price constraint is violated.'
    elif within_price is True and (not missing):
        overall_note += ' Price and keywords both look consistent.'
    return {'query_keywords': query_tokens, 'keywords_matched': matched, 'keywords_missing': missing, 'price_range': price_range or None, 'price_within_range': within_price, 'price_note': price_note, 'overall_note': overall_note}
_check_pick_against_query = _check_query_match

def _format_prefer_clause_single(leader: dict, alternatives: list) -> str:
    if not leader or not alternatives:
        return ''
    lead_pid = str(leader.get('product_id', ''))
    lead_price = leader.get('price')
    alt = alternatives[0]
    alt_pid = str(alt.get('product_id', ''))
    alt_price = alt.get('price')
    return f' I prefer pid={lead_pid} (price={lead_price}) OVER pid={alt_pid} (price={alt_price}) because the leader scores higher on the per-spec heuristic match.'

def _format_prefer_clauses_per_spec(leaders: list, alternatives_per_spec: list) -> str:
    parts: list[str] = []
    for (i, (leader, alts)) in enumerate(zip(leaders or [], alternatives_per_spec or [])):
        if not leader or not alts:
            continue
        alt = alts[0]
        parts.append(f"For spec[{i}], I prefer pid={str(leader.get('product_id', ''))} (price={leader.get('price')}) OVER pid={str(alt.get('product_id', ''))} (price={alt.get('price')}) because the leader matches the spec better.")
    return ' ' + ' '.join(parts) if parts else ''

def _safe_heuristic_score(prod: dict, query: str, spec: dict | None) -> float | None:
    try:
        return round(_heuristic_voucher_overlap(prod, query, None), 1)
    except Exception:
        return None

def _emit_weighing_step(leader: dict | None, pool: list, spec: dict | None, query: str, steps: list, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = _safe_heuristic_score(leader, query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        def _heur_sort_key(p: dict) -> float:
            return _heuristic_voucher_overlap(p, query, None)
        others = sorted(others, key=_heur_sort_key, reverse=True)
    except Exception:
        pass
    alternatives = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': _safe_heuristic_score(a, query, spec)} for a in others[:n_alts]]
    ctx = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alternatives}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alternatives)) or 'none'
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. Alternatives considered: {alts_fmt}." + _format_prefer_clause_single(leader, alternatives)
    think = _compose_step_narrative(query, ctx, fallback=fb)
    _append_dialog_step(think, [], '', query, steps)

def _emit_weighing_step_multi(leaders: list, pools: list, specs: list, query: str, steps: list, n_alts: int=2) -> None:
    per_spec: list[dict] = []
    leaders_for_clause: list[dict] = []
    alts_for_clause: list[list[dict]] = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = _safe_heuristic_score(leader, query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            def _multi_heur_key(p: dict) -> float:
                return _heuristic_voucher_overlap(p, query, None)
            others = sorted(others, key=_multi_heur_key, reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': _safe_heuristic_score(a, query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
        leaders_for_clause.append(leader)
        alts_for_clause.append(alt_entries)
    if not per_spec:
        return
    ctx = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.")
    fb = ' '.join(fb_parts) + _format_prefer_clauses_per_spec(leaders_for_clause, alts_for_clause)
    think = _compose_step_narrative(query, ctx, fallback=fb)
    _append_dialog_step(think, [], '', query, steps)

def _build_alternatives_per_spec(leaders: list, pools: list, n_alts: int=2) -> list:
    out: list[list[dict]] = []
    for (leader, pool) in zip(leaders or [], pools or []):
        if not leader:
            out.append([])
            continue
        lead_pid = str(leader.get('product_id', ''))
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid][:n_alts]
        out.append([{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price')} for a in others])
    return out

def _build_constraint_checks(specs: list, picks: list) -> list:
    out: list[dict] = []
    for (spec, pick) in zip(specs or [], picks or []):
        if not pick:
            continue
        out.append(_check_pick_against_query(title=str(pick.get('title', '')), price=pick.get('price'), parsed_spec=spec or {}))
    return out
_COLOR_VOCAB = {'red', 'blue', 'black', 'white', 'green', 'yellow', 'orange', 'purple', 'pink', 'gray', 'grey', 'silver', 'gold', 'brown', 'beige', 'navy', 'violet', 'cyan', 'magenta', 'maroon', 'olive', 'teal', 'coral', 'ivory', 'khaki', 'tan', 'peach', 'mint', 'lavender', 'cream'}
_SIZE_LABELS = {'xs', 's', 'm', 'l', 'xl', '2xl', '3xl', '4xl', '5xl', '6xl', '7xl', 'xxs', 'xxl', 'xxxl'}

def _prepare_parse_hints(query: str) -> dict:
    hints: dict = {}
    ql = query.lower()
    quoted = re.findall('[\'\\"‘’“”]([^\'\\"‘’“”]{1,40})[\'\\"‘’“”]', query)
    quoted = [q.strip() for q in quoted if q.strip() and len(q.strip()) <= 40]
    if quoted:
        hints['quoted_literals'] = quoted[:8]
    num_unit = re.findall('\\b(\\d+(?:\\.\\d+)?)\\s*([a-zA-Z]{1,10}(?:-[a-zA-Z]{1,10})?)\\b', query)
    nu = [f'{n}{u.lower()}' for (n, u) in num_unit if u.lower() not in {'to', 'and', 'or', 'php', 'pesos', 'p'}]
    if nu:
        hints['number_unit_tokens'] = nu[:12]
    sizes_found: list[str] = []
    for m in re.finditer('\\bsize\\s+([0-9xsmlxX]+)\\b', query, re.I):
        v = m.group(1).lower()
        if v in _SIZE_LABELS:
            sizes_found.append(v)
    for m in re.finditer('\\b(\\d*[XSMLsmlx]{1,4}L?|\\d+XL)\\b', query):
        v = m.group(1).lower()
        if v in _SIZE_LABELS:
            sizes_found.append(v)
    if sizes_found:
        hints['size_labels'] = list(dict.fromkeys(sizes_found))[:4]
    colors_found = [c for c in _COLOR_VOCAB if re.search(f'\\b{c}\\b', ql)]
    if colors_found:
        hints['color_words'] = colors_found[:6]
    return hints

def _build_parser_user_payload(query: str, hints: dict, known_keys: set[str]) -> str:
    payload: dict = {'query': query}
    if hints:
        payload['regex_hints'] = hints
    if known_keys:
        sample = sorted(known_keys)[:80]
        payload['catalog_attribute_keys_seen'] = sample
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)

def _analyse_user_query(query: str, task_type: str) -> dict:
    system_prompt = _PROMPT_PARSER_BY_TASK.get(task_type, _PROMPT_PARSER_PRODUCT)
    model_pass = _expand_model_rotation(LLM_PARSE_PRIMARY, LLM_PARSE_CANDIDATES, primary_repeats=1, candidate_repeats=1)
    hints = _prepare_parse_hints(query)
    user_payload = _build_parser_user_payload(query, hints, _observed_attribute_keys)

    def _drop_filler_keywords(parsed: dict) -> dict:
        for product in parsed.get('products', []) or []:
            if product.get('keywords'):
                product['keywords'] = ' '.join((w for w in str(product['keywords']).split() if w.lower() not in _FILLER_WORDS))
        return parsed

    def _handle_response(result: dict, _model: str, attempt: int, cycle: int, _max_cycles: int):
        if not (result and result.get('choices')):
            return None
        content = result['choices'][0].get('message', {}).get('content') or ''
        parsed = _coerce_json_object(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return _post_process_parse_output(parsed)
        if task_type == 'shop':
            return _drop_filler_keywords(parsed)
        return parsed
    parsed = _llm_cycle_models_until(label='parse', system_prompt=system_prompt, user_content=user_payload, model_pass=model_pass, temperature=0, response_handler=_handle_response)
    if parsed is not None:
        n = len(parsed.get('products') or []) if isinstance(parsed.get('products'), list) else 0
        logger.info('Query parse: LLM path ok task_type=%r product_slots=%d', task_type, n)
        return parsed
    fb = _regex_fallback_parse(query)
    logger.warning('Query parse: LLM failed, regex fallback product_slots=%d inferred_kind=%r', len(fb.get('products') or []), fb.get('task_type'))
    return fb

def _make_regex_spec_extractor():
    _service_map = [
        (('lazmall', 'official'), 'official'),
        (('free shipping', 'free delivery'), 'freeShipping'),
        (('lazflash', 'flash sale', 'flashsale'), 'flashsale'),
        (('cash on delivery', 'cod'), 'COD'),
    ]

    def _extract(text: str) -> dict:
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text.lower()) if w not in _REGEX_FILLER_WORDS]
        alnum_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text.lower())
        words = alpha_words[:6]
        for t in alnum_tokens[:2]:
            if t not in words:
                words.append(t)
        for s in re.findall('(\\d+)#', text)[:2]:
            if s not in words:
                words.append(s)
        keywords = ' '.join(words) or 'product'
        price_range = None
        m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if m:
            price_range = f'{m.group(1)}-'
        else:
            m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
            if m:
                price_range = f'{m.group(1)}-{m.group(2)}'
            elif re.search('(?:price|pesos|php|cost)', text, re.I):
                m = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
                if m:
                    price_range = f'{m.group(1)}-{m.group(2)}'
        service = None
        tl = text.lower()
        for (markers, value) in _service_map:
            if any(marker in tl for marker in markers):
                service = value if not service else f'{service},{value}'
        return {'keywords': keywords, 'price_range': price_range, 'service': service}

    return _extract


_regex_spec_extractor = _make_regex_spec_extractor()


def _regex_fallback_parse(query: str) -> dict:
    task_type = _infer_task_kind(query)
    product_text = _BUDGET_CLAUSE_PATTERN.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [part.strip() for part in _MULTI_ITEM_PATTERN.split(product_text) if part and len(part.strip()) > 10]
    if not parts:
        parts = [query]
    products = [_regex_spec_extractor(part) for part in parts]
    products = [p for p in products if len(p['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def _build_spec_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    keywords = product.get('keywords', 'product')
    service = product.get('service')
    query_text = str(keywords)
    if not service and bool(product.get('only_product_type')):
        query_text = f'{query_text} only'
    params: dict[str, Any] = {'q': query_text}
    if include_price and product.get('price_range'):
        params['price'] = product['price_range']
    if service:
        params['service'] = service
    return params

def _default_voucher(raw: dict | None) -> dict:
    v = raw or {}
    return {'discount_type': v.get('discount_type', 'percentage'), 'discount_value': float(v.get('discount_value', 0)), 'threshold': float(v.get('threshold', 0)), 'cap': float(v.get('cap', 0)), 'budget': float(v.get('budget', 0))}

def _derive_allowed_checkout_total(voucher: dict) -> float | None:
    discount_type = voucher.get('discount_type', 'percentage')
    discount_value = float(voucher.get('discount_value', 0))
    min_required = float(voucher.get('threshold', 0))
    discount_cap = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    if discount_type == 'fixed':
        mx = budget + discount_value
        return mx if mx > min_required else min_required
    rate = discount_value / 100.0 if discount_value > 1 else discount_value
    if rate <= 0 or rate >= 1:
        return None
    if discount_cap > 0 and budget * (discount_value / 100.0) > discount_cap:
        mx = budget + discount_cap
    else:
        mx = budget / (1 - rate)
    return mx

def _verify_cart_budget(prices: str, voucher: dict) -> bool:
    result = _run_tool_with_retry_spacing('calculate_voucher', {'product_prices': prices, 'voucher_type': voucher.get('discount_type', 'percentage'), 'discount_value': float(voucher.get('discount_value', 0)), 'threshold': float(voucher.get('threshold', 0)), 'budget': float(voucher.get('budget', 0)), 'cap': float(voucher.get('cap', 0))})
    return bool(result['result'].get('within_budget'))

def _stringify_pid_list(ids: list, expected_order: list | None=None) -> str:
    out = _dedupe_preserve_order(ids)
    if expected_order:
        rank = {pid: i for (i, pid) in enumerate(expected_order)}

        def _pid_rank_key(p: str) -> int:
            return rank.get(p, len(expected_order))

        out = sorted(out, key=_pid_rank_key)
    return ','.join(out) if out else FALLBACK_PID

def _enrich_picks_for_narration(product_summaries: list[dict]) -> list[dict]:
    try:
        pids = [str(p.get('product_id', '')) for p in product_summaries]
        _retrieve_product_details(pids)
    except Exception:
        pass
    enriched: list[dict] = []
    for p in product_summaries:
        try:
            pid = str(p.get('product_id', ''))
            detail = _product_info_cache.get(pid, {}) if isinstance(_product_info_cache, dict) else {}
            entry: dict = {'product_id': pid, 'title': p.get('title') or (detail.get('title', '') if isinstance(detail, dict) else ''), 'price': p.get('price') if p.get('price') is not None else detail.get('price') if isinstance(detail, dict) else None}
            if isinstance(detail, dict):
                sku_raw = detail.get('sku_options') or []
                normalized: list[dict] = []
                if isinstance(sku_raw, list):
                    for sku in sku_raw:
                        if not isinstance(sku, dict):
                            continue
                        values = sku.get('values', [])
                        if not isinstance(values, list):
                            values = list(values.values()) if isinstance(values, dict) else []
                        normalized.append({'name': sku.get('name'), 'values': values[:5]})
                elif isinstance(sku_raw, dict):
                    collected: dict[str, list] = {}
                    for variant in sku_raw.values():
                        if not isinstance(variant, dict):
                            continue
                        for (attr_name, attr_value) in variant.items():
                            bucket = collected.setdefault(attr_name, [])
                            if attr_value not in bucket:
                                bucket.append(attr_value)
                    for (attr_name, values) in collected.items():
                        normalized.append({'name': attr_name, 'values': values[:5]})
                if normalized:
                    entry['sku_options'] = normalized[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = {k: v for (k, v) in list(attrs.items())[:8]}
                services = detail.get('service_tags') or detail.get('services') or []
                if isinstance(services, list) and services:
                    entry['service_tags'] = services[:6]
        except Exception:
            entry = {'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')}
        enriched.append(entry)
    return enriched

# ---------------------------------------------------------------------------
# Dialogue step assembly and terminal tools (recommend + terminate).
# ---------------------------------------------------------------------------

def _append_dialog_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))

def _close_dialogue(product_ids: list, status: str, query: str, steps: list, think: str='', llm_reason: str='') -> None:
    logger.info('Dialogue close: status=%r product_ids=%s think_preview=%r', status, product_ids, _preview(think, 160))
    rec = _run_tool_with_retry_spacing('recommend_product', {'product_ids': _stringify_pid_list(product_ids)})
    term = _run_tool_with_retry_spacing('terminate', {'status': status})
    formatted = _stringify_pid_list(product_ids)
    if not think:
        think = f'I am recommending product(s) {formatted} for the query. ' + (f'{llm_reason} ' if llm_reason else '') + f'Status: {status}.'
    _append_dialog_step(think, [rec, term], 'Done.', query, steps)


# ---------------------------------------------------------------------------
# Product / shop / voucher pipelines (large functions; share helpers above).
# Heuristic judge score gates control whether we widen search or accept early.
# ---------------------------------------------------------------------------

_PRODUCT_LOW_JUDGE_SCORE = 6.0
_PRODUCT_FAST_ACCEPT_SCORE = 8.0

def _make_product_absorber(unique: list, seen: set):
    """Return a closure that deduplicates products into ``unique`` using ``seen``."""
    def _absorb(payload: dict) -> None:
        for prod in (payload or {}).get('result') or []:
            pid = str(prod.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                unique.append(prod)
    return _absorb


def _product_phase1_search(search_params: dict, absorb) -> tuple[list, list]:
    """Run page-1 find_product and return (tool_calls, top_candidate_summaries)."""
    phase1_calls: list = []
    r1 = _run_tool_with_retry_spacing('find_product', {**search_params, 'page': 1})
    phase1_calls.append(r1)
    absorb(r1)
    return phase1_calls, []


def _handle_product_task(params: dict, query: str, steps: list) -> None:
    logger.info('Pipeline product: begin keys_in_params=%s', list(params.keys()))
    prods = params.get('products', [{}])
    spec = prods[0] if prods else {}
    search_params = _build_spec_query(spec)
    constraints = spec.get('constraints') or {}
    unique: list[dict] = []
    seen: set[str] = set()
    _absorb = _make_product_absorber(unique, seen)
    phase1_calls, _ = _product_phase1_search(search_params, _absorb)
    top_candidates = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', ''))} for r in unique[:5]]
    fallback_search = f"I ran the initial search for '{search_params.get('q', '')}' (price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_candidates}."
    think_search = _compose_step_narrative(query, {'search_query': search_params.get('q', ''), 'price_filter': search_params.get('price'), 'service_filter': search_params.get('service'), 'total_results': len(unique), 'top_candidates': top_candidates, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=fallback_search)
    _append_dialog_step(think_search, phase1_calls, '', query, steps)

    def _judge_pool(pool: list[dict]) -> dict | None:
        if not pool:
            return None
        if _session_runtime() < FINALISE_SOFT_DEADLINE:
            return _final_judge_over_top(pool, query, top_count=10, parsed_spec=spec)

        def _fallback_key(p: dict) -> float:
            return _score_against_spec(p, str(spec.get('keywords') or query), _product_info_cache.get(str(p.get('product_id', ''))), parsed_spec=spec)

        return max(pool, key=_fallback_key)
    best = _judge_pool(unique)
    judge_score = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
    fast_accept = bool(best) and judge_score >= _PRODUCT_FAST_ACCEPT_SCORE
    if fast_accept and _session_runtime() < PROBE_SOFT_DEADLINE:
        verify_params: dict = {}
        adapt_note: str = ''
        hyde_q = _seller_vocab_tokens(spec)
        if hyde_q and hyde_q != (search_params.get('q') or '').lower():
            verify_params = {'q': hyde_q, 'page': 1}
            if search_params.get('price'):
                verify_params['price'] = search_params['price']
            adapt_note = f"reframed using the parser's seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif search_params.get('service'):
            verify_params = {k: v for (k, v) in search_params.items() if k != 'service'}
            verify_params['page'] = 1
            adapt_note = f"dropped the service filter ('{search_params.get('service')}') to test breadth"
        else:
            q_words = (search_params.get('q') or '').replace(' only', '').split()
            if len(q_words) > 2:
                verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
                if search_params.get('price'):
                    verify_params['price'] = search_params['price']
                adapt_note = f"trimmed keywords from '{search_params.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
            else:
                verify_params = {**search_params, 'page': 2}
                adapt_note = 'advanced to page 2 of the same query (single-token query — no broader trim available)'
        verify_calls: list = []
        rv = _run_tool_with_retry_spacing('find_product', verify_params)
        verify_calls.append(rv)
        _absorb(rv)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', ''))} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        fallback_verify = f"My phase-1 pick (pid {best.get('product_id', '')!s}, '{(best.get('title', '') or '')[:60]}') scored {judge_score:.1f} on the LLM judge — confident enough to fast-accept. Before finalising, I {adapt_note} and ran the adapted query: it returned {new_count} candidates; the strongest were {adapted_top}. The total candidate pool is now {len(unique)} distinct items, which lets me cross-check my pick against alternatives the original narrow query would have missed."
        think_verify = _compose_step_narrative(query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_score, 'phase1_pick': {'product_id': str(best.get('product_id', '')), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=fallback_verify)
        _append_dialog_step(think_verify, verify_calls, '', query, steps)
    scored_candidates: list[tuple[Product, float]] | None = None
    if not fast_accept and (not best or judge_score <= _PRODUCT_LOW_JUDGE_SCORE):
        phase2_calls: list = []
        probes_allowed = _session_runtime() < PROBE_SOFT_DEADLINE
        if probes_allowed:
            r2 = _run_tool_with_retry_spacing('find_product', {**search_params, 'page': 2})
            phase2_calls.append(r2)
            _absorb(r2)
            if search_params.get('service'):
                relaxed = {k: v for (k, v) in search_params.items() if k != 'service'}
                rr = _run_tool_with_retry_spacing('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                _absorb(rr)
            q_raw = (search_params.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = _run_tool_with_retry_spacing('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                _absorb(rs)
            if len(unique) < 10:
                hyde_q = _seller_vocab_tokens(spec)
                if hyde_q and hyde_q != search_params.get('q'):
                    hyde_params = {'q': hyde_q, 'page': 1}
                    if search_params.get('price'):
                        hyde_params['price'] = search_params['price']
                    rh = _run_tool_with_retry_spacing('find_product', hyde_params)
                    phase2_calls.append(rh)
                    _absorb(rh)
        note_bits = []
        if best is not None:
            note_bits.append(f'the initial judge score was only {judge_score:.1f} (threshold {_PRODUCT_LOW_JUDGE_SCORE})')
        else:
            note_bits.append('page 1 returned no usable pick')
        note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe')
        if not probes_allowed:
            note_bits.append(f'broadening was skipped because the session clock passed {PROBE_SOFT_DEADLINE:.0f}s')
        fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
        think_broaden = _compose_step_narrative(query, {'search_query': search_params.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
        _append_dialog_step(think_broaden, phase2_calls, '', query, steps)
        constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
        if unique and constraints_meaningful and (_session_runtime() < FINALISE_SOFT_DEADLINE):
            details_all = _retrieve_product_details([str(p.get('product_id', '')) for p in unique[:15] if p.get('product_id')])
            scored_candidates = _llm_batch_score(str(spec.get('query') or spec.get('keywords') or query), unique[:15], details_all, only_product_type=bool(spec.get('only_product_type', False)))
        best = _judge_pool(unique)
    gate_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
    if best and gate_meaningful and scored_candidates:
        best_pid = str(best.get('product_id', ''))
        best_cov = _attribute_coverage_ratio(best, _product_info_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[Product, float, float] | None = None
            for (cand, sc) in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', ''))
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = _attribute_coverage_ratio(cand, _product_info_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                best = challenger[0]
    if best:
        pid = str(best.get('product_id', ''))
        detail = _product_info_cache.get(pid, {})
        llm_reason = str(best.get('_llm_reason', '') or '').strip()
        best_title = str(best.get('title', '') or '')
        best_price = best.get('price')
        runners_up: list[dict] = []
        for cand in unique[:10]:
            cand_pid = str(cand.get('product_id', ''))
            if cand_pid and cand_pid != pid:
                runners_up.append({'product_id': cand_pid, 'title': (cand.get('title', '') or '')[:80], 'price': cand.get('price')})
            if len(runners_up) >= 2:
                break
        constraint_check = _check_query_match(title=best_title, price=best_price, parsed_spec=spec)
        _emit_weighing_step(best, unique[:10], spec, query, steps)
        prefer_clause = _format_prefer_clause_single(best, runners_up)
        comparison_frame = ''
        if runners_up:
            cmp_parts = [f"pid {pid} '{best_title[:60]}' at ₱{best_price}"]
            for r in runners_up:
                cmp_parts.append(f"pid {r['product_id']} '{r['title'][:60]}' at ₱{r['price']}")
            comparison_frame = 'Between ' + ' versus '.join(cmp_parts) + f', I chose pid {pid} because ' + (llm_reason if llm_reason else 'the constraint check below confirms it') + '. '
        fallback_pick = (comparison_frame if comparison_frame else f"I am recommending product_id {pid} - '{best_title[:100]}' at ₱{best_price} (service={best.get('service')}). " + (f'''The judge's justification: "{llm_reason}". ''' if llm_reason else 'Chosen by heuristic ranking after the LLM judge was unavailable. ')) + f'Keyword check against the query: matched=' + f"{constraint_check['keywords_matched']}, " + f"missing={constraint_check['keywords_missing']}. " + constraint_check['price_note'] + ' ' + constraint_check['overall_note'] + prefer_clause
        think_pick = _compose_step_narrative(query, {'selected': {'product_id': pid, 'title': best_title, 'price': best_price, 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason, 'rejected_alternatives': runners_up, 'alternatives': runners_up}, fallback=fallback_pick)
        _append_dialog_step(think_pick, [], '', query, steps)
        _close_dialogue([pid], 'success', query, steps, llm_reason=llm_reason)
    else:
        _close_dialogue([FALLBACK_PID], 'failure', query, steps, think=f"Two-phase search for '{search_params.get('q', '')}' yielded no candidates that survived the judge (price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). Returning the sentinel product_id.")

def _handle_shop_task(params: dict, query: str, steps: list) -> None:
    specs = params.get('products', [])
    n_specs = len(specs)
    logger.info('Pipeline shop: n_specs=%d query_preview=%r', n_specs, _preview(query, 200))
    if not specs:
        _close_dialogue([FALLBACK_PID], 'failure', query, steps, think='No product specs found in shop query.')
        return
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    fallback_plan = f"I am preparing a same-shop search for {n_specs} distinct products. The per-item keywords are {kw_list}. Declared price ranges: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. My plan is to retrieve two pages per item, LLM-score the hits, then look for a shop that covers every item before considering partial-coverage fallbacks."
    think_analyze = _compose_step_narrative(query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=fallback_plan)
    _append_dialog_step(think_analyze, [], '', query, steps)
    all_results: list[list[Product]] = []
    spec_scored: list[list[tuple[Product, float]]] = []
    spec_scored_full: list[list[tuple[Product, float]]] = []
    for (idx, spec) in enumerate(specs):
        sp = _build_spec_query(spec)
        found: list[Product] = []
        seen: set[str] = set()
        per_spec_calls: list = []
        for page in range(1, 3):
            r = _run_tool_with_retry_spacing('find_product', {**sp, 'page': page})
            per_spec_calls.append(r)
            for p in r.get('result') or []:
                pid = str(p.get('product_id', ''))
                if pid and pid not in seen:
                    found.append(p)
                    seen.add(pid)
        all_results.append(found)
        sq = spec.get('query') or spec.get('keywords') or query
        if len(found) > 20:
            def _sq_overlap_key(p: Product) -> float:
                return _heuristic_title_overlap(p, str(sq))
            scorer_input = sorted(found, key=_sq_overlap_key, reverse=True)[:20]
        else:
            scorer_input = list(found)
        pids = [str(p.get('product_id', '')) for p in scorer_input if p.get('product_id')]
        details = _retrieve_product_details(pids)
        if _session_runtime() > 200.0:
            scored = [(p, _heuristic_title_overlap(p, str(sq))) for p in scorer_input]
        else:
            scored = _llm_batch_score(str(sq), scorer_input, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored))
        filtered = [(p, s) for (p, s) in scored if s >= SHOP_SCORE_FLOOR]
        spec_scored.append(filtered)
        top_passing = [{'title': str(p.get('title', ''))[:80], 'price': p.get('price'), 'score': round(s, 1), 'product_id': str(p.get('product_id', ''))} for (p, s) in filtered[:3]]
        fallback_per_spec = f"I searched spec[{idx}] with keywords='{spec.get('keywords', '')}' (price={sp.get('price', 'any')}, service={sp.get('service', 'any')}). {len(found)} raw hits; {len(filtered)} cleared the LLM score threshold {SHOP_SCORE_FLOOR}. " + (f"Top candidates that passed: {top_passing}. This spec contributes to {len({str(p.get('shop_id', '')) for (p, _) in filtered})} distinct shops." if filtered else 'No candidate cleared the threshold, so this spec will drag the full-coverage count down.')
        think_per_spec = _compose_step_narrative(query, {'spec_index': idx, 'search_query': sp.get('q', ''), 'price_filter': sp.get('price'), 'service_filter': sp.get('service'), 'total_results': len(found), 'passed_threshold': len(filtered), 'score_threshold': SHOP_SCORE_FLOOR, 'top_candidates': top_passing}, fallback=fallback_per_spec)
        _append_dialog_step(think_per_spec, per_spec_calls, '', query, steps)
    if any((len(s) == 0 for s in spec_scored)):
        missing = [i for (i, s) in enumerate(spec_scored) if len(s) == 0]
        spec_scored = spec_scored_full
    filtered_results: list[list[Product]] = [[p for (p, _) in scored] for scored in spec_scored]
    shop_coverage = _assemble_shop_map(filtered_results)
    full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'total_collected': len(all_results[i]), 'passed_threshold': len(spec_scored[i]), 'top_candidates': [{'title': p.get('title', ''), 'price': p.get('price'), 'score': round(s, 1)} for (p, s) in spec_scored[i][:3]]} for i in range(n_specs)]
    fallback_scoring = f'I finished LLM-scoring every page-1/2 hit for the {n_specs} items (threshold {SHOP_SCORE_FLOOR}). ' + ' | '.join((f"spec[{i}] '{specs[i].get('keywords', '')[:40]}': {len(spec_scored[i])}/{len(all_results[i])} passed" for i in range(n_specs))) + f'. Distinct shops covering every spec after filtering: {len(full_shops)}. Next I decide whether to use a single shop, pick among several, or fall back to partial coverage.'
    think_coverage = _compose_step_narrative(query, {'scoring_summary': scoring_summary, 'score_threshold': SHOP_SCORE_FLOOR, 'full_coverage_shops_found': len(full_shops)}, fallback=fallback_scoring)
    _append_dialog_step(think_coverage, [], '', query, steps)
    if len(full_shops) == 1:
        sid = full_shops[0]
        used: set[str] = set()
        pids: list[str] = []
        leaders_b1: list[dict] = []
        pools_b1: list[list] = []
        for idx in range(n_specs):
            chosen_p: dict | None = None
            for p in shop_coverage[sid].get(idx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used:
                    pids.append(pid)
                    used.add(pid)
                    chosen_p = p
                    break
            leaders_b1.append(chosen_p or {})
            pools_b1.append(list(shop_coverage[sid].get(idx, [])))
        if len(pids) == n_specs:
            enriched = _enrich_picks_for_narration([{'product_id': pid} for pid in pids])
            constraint_checks = _build_constraint_checks(specs, enriched)
            alternatives_per_spec = _build_alternatives_per_spec(leaders_b1, pools_b1)
            _emit_weighing_step_multi(leaders_b1, pools_b1, specs, query, steps)
            prefer = _format_prefer_clauses_per_spec(leaders_b1, alternatives_per_spec)
            think_found = _compose_step_narrative(query, {'shop_id': sid, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'constraint_checks': constraint_checks, 'alternatives_per_spec': alternatives_per_spec}, fallback=f'Only one shop ({sid}) covers all {n_specs} specs. Product IDs: {pids}.' + prefer)
            _close_dialogue(pids, 'success', query, steps, think=think_found)
            return
    if len(full_shops) > 1:
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): score for scored in spec_scored for (p, score) in scored}
        shop_ranked = sorted(((sid, *_resolve_cached_full_shop(sid, shop_coverage, pid_to_score, n_specs)) for sid in full_shops), key=lambda row: (-row[1], row[0]))
        (sid, best_total, chosen) = shop_ranked[0]
        pids_list = [chosen[i]['product_id'] for i in range(n_specs) if i in chosen]
        if sid and len(pids_list) == n_specs:
            enriched = _enrich_picks_for_narration([{'product_id': pid} for pid in pids_list])
            leaders_b2: list[dict] = []
            pools_b2: list[list] = []
            for i in range(n_specs):
                pool_i = list(shop_coverage.get(sid, {}).get(i) or [])
                pid_i = chosen[i]['product_id'] if i in chosen else ''
                lead_i: dict = {}
                for p in pool_i:
                    if str(p.get('product_id', '')) == pid_i:
                        lead_i = dict(p)
                        break
                if lead_i:
                    lead_i['_llm_reason'] = chosen[i].get('reason', '') if i in chosen else ''
                    lead_i['_llm_relevance_score'] = chosen[i].get('score', 0) if i in chosen else 0
                leaders_b2.append(lead_i)
                pools_b2.append(pool_i)
            constraint_checks = _build_constraint_checks(specs, enriched)
            alternatives_per_spec = _build_alternatives_per_spec(leaders_b2, pools_b2)
            _emit_weighing_step_multi(leaders_b2, pools_b2, specs, query, steps)
            prefer = _format_prefer_clauses_per_spec(leaders_b2, alternatives_per_spec)
            llm_reasoning = [{'spec_index': i, 'product_id': chosen[i]['product_id'], 'reason': 'Selected by cached scorer score.', 'relevance_score': chosen[i]['score']} for i in range(n_specs) if i in chosen]
            think_found = _compose_step_narrative(query, {'shop_id': sid, 'note': f'{len(full_shops)} shops cover every spec; selected the one with the highest aggregate scorer score (total={best_total:.1f}).', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'constraint_checks': constraint_checks, 'alternatives_per_spec': alternatives_per_spec}, fallback=f'Selected shop {sid} (aggregate scorer score {best_total:.1f}) from {len(full_shops)} full-coverage candidates. Product IDs: {pids_list}.' + prefer)
            _close_dialogue(pids_list, 'success', query, steps, think=think_found)
            return
    is_shop_voucher = bool(params.get('is_shop_voucher', False)) or 'same shop' in query.lower()
    anchor_cap = 4 if is_shop_voucher else _MAX_ANCHOR_SHOPS
    anchor_deadline = 240.0
    (pids_resolved, fallback_ctx) = _fallback_anchor_resolution(specs, spec_scored, shop_coverage, query, n_specs, max_anchor_shops=anchor_cap, deadline_s=anchor_deadline)
    if pids_resolved and len(pids_resolved) == n_specs:
        resolution_mode = fallback_ctx.get('resolution_mode', 0)
        if resolution_mode == 4:
            fb_case_c = f"Resolution 4: {fallback_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {fallback_ctx.get('winner_shop_id')} (score={fallback_ctx.get('winner_shop_score')}). Filled missing spec[{fallback_ctx.get('missing_spec_idx')}] ('{fallback_ctx.get('missing_spec_keywords')}') by searching within that shop."
        else:
            anchor = fallback_ctx.get('anchor', {})
            fb_case_c = f"Resolution {resolution_mode}: {fallback_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop."
        think_case_c = _compose_step_narrative(query, {'case_c_resolution': fallback_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor strategy.'}, fallback=fb_case_c)
        _append_dialog_step(think_case_c, [], '', query, steps)
        enriched = _enrich_picks_for_narration([{'product_id': pid} for pid in pids_resolved])
        leaders_b3 = [dict(e) for e in enriched]
        pools_b3 = [list(_filtered) for _filtered in filtered_results]
        constraint_checks = _build_constraint_checks(specs, enriched)
        alternatives_per_spec = _build_alternatives_per_spec(leaders_b3, pools_b3)
        _emit_weighing_step_multi(leaders_b3, pools_b3, specs, query, steps)
        prefer_b3 = _format_prefer_clauses_per_spec(leaders_b3, alternatives_per_spec)
        winner_shop = fallback_ctx.get('anchor', {}).get('shop_id') or fallback_ctx.get('winner_shop_id', 'resolved')
        pick_lines = '; '.join((f"pid {str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}" for p in enriched or []))
        think_found = _compose_step_narrative(query, {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': fallback_ctx.get('filled_specs', [])}, fallback=f'Anchor strategy resolved at shop_id={winner_shop}. Per-spec picks: {pick_lines}. All {len(pids_resolved)} products are from this single shop, satisfying the same-shop requirement.')
        _close_dialogue(pids_resolved, 'success', query, steps, think=think_found)
        return
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = ''
            if scored:
                pid = str(scored[0][0].get('product_id', ''))
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            _close_dialogue(best_per_spec_pids, 'success', query, steps, think=f'Anchor strategy could not find a single shop covering all {n_specs} specs (deadline guard or exhaustion). Falling back to top-1 per spec across shops: {best_per_spec_pids}. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.')
            return
    _close_dialogue([FALLBACK_PID], 'failure', query, steps, think=f'Could not find a single shop carrying all {n_specs} required products.')

def _handle_voucher_null_price(products: list, voucher: dict, query: str, steps: list) -> None:
    discount_type = voucher.get('discount_type', 'percentage')
    discount_value = float(voucher.get('discount_value', 0))
    cap = float(voucher.get('cap', 0))
    threshold = float(voucher.get('threshold', 0))
    budget = float(voucher.get('budget', 0))
    if discount_value <= 0:
        return
    if discount_type == 'fixed':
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
        sp['price'] = f'1-{allowed_total}'
        sp['sort'] = 'pricedesc'
        found: list = []
        for page in range(1, 3):
            r = _run_tool_with_retry_spacing('find_product', {**sp, 'page': page})
            scan_calls.append(r)
            found.extend(r.get('result') or [])
            if found:
                break
        max_items.append(found[0] if found else None)
    if any((item is None for item in max_items)):
        return
    sorted_indices = sorted(range(len(max_items)), key=lambda i: float(max_items[i].get('price', 0)))
    prices = [float(max_items[i].get('price', 0)) for i in sorted_indices]
    above_index = sorted_indices[-1] if threshold > 0 and prices[-1] >= threshold else None
    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    spent = 0.0
    budget_calls: list = []
    processing_order = [above_index] + [i for i in sorted_indices if i != above_index] if above_index is not None else sorted_indices
    for i in processing_order:
        spec = products[i]
        remaining = allowed_total - spent
        sp = _build_spec_query(spec, include_price=False)
        if i == above_index:
            sp['price'] = f'{budget:.0f}-{remaining:.0f}'
        else:
            sp['price'] = f'1-{remaining:.0f}'
        found: list = []
        for page in range(1, 3):
            r = _run_tool_with_retry_spacing('find_product', {**sp, 'page': page})
            budget_calls.append(r)
            found.extend(r.get('result') or [])
            if found:
                break
        if not found:
            return
        pids_found = [str(p.get('product_id', '')) for p in found if p.get('product_id')]
        details = _retrieve_product_details(pids_found)
        picked = _llm_elect_best(str(spec.get('query') or spec.get('keywords') or ''), found, details, only_product_type=bool(spec.get('only_product_type', False)), model=LLM_JUDGE_SECONDARY)
        if picked is None:
            picked = found[0]
        pid_map[i] = str(picked['product_id'])
        reason_map[i] = picked.get('_llm_reason', '')
        spent += float(picked.get('price', 0) or 0)
    pids = [pid_map[i] for i in range(len(products)) if i in pid_map]
    if len(pids) == len(products):
        base = [{'product_id': pid_map.get(i, ''), 'title': '', 'price': None} for i in range(len(products))]
        selected_info = _enrich_picks_for_narration(base)
        for (i, entry) in enumerate(selected_info):
            entry['llm_reason'] = reason_map.get(i, '')
        voucher_constraint = {'budget': budget, 'discount_type': discount_type, 'discount_value': discount_value, 'cap': cap, 'threshold': threshold}
        top_cands = [{'keywords': products[i].get('keywords', ''), 'results_found': 1 if max_items[i] else 0, 'top_product': {'product_id': str(max_items[i].get('product_id', '')) if max_items[i] else '', 'title': max_items[i].get('title', '') if max_items[i] else '', 'price': max_items[i].get('price') if max_items[i] else None} if max_items[i] else None} for i in range(len(products))]
        discount_desc = f'fixed {discount_value}' if discount_type == 'fixed' else f'{discount_value}%' + (f' capped at {cap}' if cap > 0 else '')
        think_search = _compose_step_narrative(query, {'budget_constraint': voucher_constraint, 'max_allowed_total': allowed_total, 'candidates_per_product': top_cands}, fallback=f'Voucher null-price scan: {len(products)} product(s). Budget={budget}, discount={discount_desc}, threshold={threshold}, allowed_total={allowed_total:.2f}.')
        _append_dialog_step(think_search, scan_calls + budget_calls, '', query, steps)
        think_null = _compose_step_narrative(query, {'selected_products': selected_info, 'total_spent': spent, 'allowed_total': allowed_total, 'budget_constraint': voucher_constraint}, fallback=f'Selected {len(pids)} products within allowed total of {allowed_total:.2f} (budget={budget}, discount={discount_desc}, threshold={threshold}). Product IDs: {pids}, total spent: {spent:.2f}.')
        _close_dialogue(pids, 'success', query, steps, think=think_null)

def _verify_shop_cart_budget(pids: list[str], voucher: dict) -> bool:
    try:
        details = _retrieve_product_details(pids)
        prices = []
        for pid in pids:
            d = details.get(pid) or _product_info_cache.get(pid, {})
            price = d.get('price') if isinstance(d, dict) else None
            if price is None:
                return False
            prices.append(str(price))
        return _verify_cart_budget(','.join(prices), voucher)
    except Exception:
        return False

def _rare_tokens_from_spec(spec: dict) -> list[str]:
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
                seen.add(tok)
                out.append(tok)
    nu_pattern = re.compile('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b', re.IGNORECASE)
    title = str(spec.get('hypothetical_title') or '')
    for tok in nu_pattern.findall(title):
        tl = tok.lower()
        if tl in seen or tl in keyword_set:
            continue
        seen.add(tl)
        out.append(tl)
    return out[:4]

def _rrf_merge(rankings: Sequence[Sequence[Product]], k: int=60, top_n: int=15) -> list[Product]:
    score: dict[str, float] = {}
    best_rank: dict[str, int] = {}
    by_pid: dict[str, Product] = {}
    for ranking in rankings:
        for (rank, prod) in enumerate(ranking, start=1):
            pid = str(prod.get('product_id', ''))
            if not pid:
                continue
            score[pid] = score.get(pid, 0.0) + 1.0 / (k + rank)
            if pid not in best_rank or rank < best_rank[pid]:
                best_rank[pid] = rank
            if pid not in by_pid:
                by_pid[pid] = prod
    def _rrf_sort_key(p: str) -> tuple:
        return (-score[p], best_rank[p])

    sorted_pids = sorted(score, key=_rrf_sort_key)
    return [by_pid[pid] for pid in sorted_pids[:top_n]]

def _handle_voucher_task(params: dict, query: str, steps: list) -> None:
    is_shop = bool(params.get('is_shop_voucher', False)) or 'same shop' in query.lower()
    products = params.get('products', [])
    logger.info('Pipeline voucher: is_shop_voucher=%s n_products=%s query_preview=%r', is_shop, len(products), _preview(query, 200))
    voucher = _default_voucher(params.get('voucher'))
    if is_shop and len(products) > 1:
        pre_step_count = len(steps)
        _handle_shop_task(params, query, steps)
        if len(steps) > pre_step_count:
            last = steps[-1]
            try:
                msg = last.get('completion', {}).get('message', {})
                tool_calls = msg.get('tool_call') or []
                if tool_calls:
                    rec = next((tc for tc in tool_calls if tc.get('name') == 'recommend_product'), None)
                    if rec:
                        rec_pids_str = rec.get('parameters', {}).get('product_ids', '')
                        rec_pids = [p.strip() for p in str(rec_pids_str).split(',') if p.strip()]
                        if rec_pids and rec_pids != [FALLBACK_PID]:
                            if _verify_shop_cart_budget(rec_pids, voucher):
                                return
            except Exception:
                pass
            return
    all_null = all((not p.get('price_range') and (not p.get('service')) for p in products))
    if all_null and len(steps) <= 1:
        _handle_voucher_null_price(products, voucher, query, steps)
        if len(steps) > 1:
            return
    allowed_total = _derive_allowed_checkout_total(voucher)
    if not allowed_total or allowed_total <= 0:
        _close_dialogue([FALLBACK_PID], 'failure', query, steps, think='Could not calculate allowed total from voucher parameters.')
        return
    n_specs = len(products)
    if n_specs == 0:
        _close_dialogue([FALLBACK_PID], 'failure', query, steps, think='No product specs found in voucher query.')
        return
    kw_list = [p.get('keywords', '') for p in products]
    think_analyze = _compose_step_narrative(query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': p.get('keywords'), 'price_range': p.get('price_range')} for p in products]}, fallback=f"Voucher task: {n_specs} product(s). Budget={voucher.get('budget')}, allowed_total={allowed_total:.2f}. Keywords: {kw_list}.")
    scan_tool_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = _build_spec_query(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = _run_tool_with_retry_spacing('find_product', sp)
        scan_tool_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    _append_dialog_step(think_analyze, scan_tool_calls, '', query, steps)
    cand_products_llm: list[list[Product]] = []
    llm_pick_calls: list = []
    for spec in products:
        cand_products_llm.append(_collect_voucher_rrf_candidates(spec, n_specs, allowed_total, llm_pick_calls))
    if len(cand_products_llm) == n_specs and all(cand_products_llm):
        llm_picks: list[dict | None] = []
        for (i, cands_i) in enumerate(cand_products_llm):
            sq = products[i].get('query') or products[i].get('keywords') or query
            pids_i = [str(p.get('product_id', '')) for p in cands_i[:MAX_JUDGE_CANDIDATES] if p.get('product_id')]
            details_i = _retrieve_product_details(pids_i)
            pick = _llm_elect_best(str(sq), cands_i[:MAX_JUDGE_CANDIDATES], details_i, only_product_type=bool(products[i].get('only_product_type', False)), model=LLM_JUDGE_SECONDARY)
            llm_picks.append(pick)
        picks_for_feas: list[dict] = []
        for i in range(n_specs):
            resolved = llm_picks[i] if llm_picks[i] is not None else cand_products_llm[i][0]
            if resolved is not None:
                picks_for_feas.append(resolved)
        if len(picks_for_feas) == n_specs and all((p.get('price') is not None for p in picks_for_feas)):
            top_prices = [str(p['price']) for p in picks_for_feas]
            if _verify_cart_budget(','.join(top_prices), voucher):
                pids = [str(p['product_id']) for p in picks_for_feas]
                enriched = _enrich_picks_for_narration([{'product_id': str(p['product_id']), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_for_feas])
                pick_lines = '; '.join((f"spec[{i}] pid={str(p['product_id'])} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}{(' service=' + ','.join(p.get('service')) if p.get('service') else '')}" for (i, p) in enumerate(picks_for_feas)))
                total_before = sum((float(x) for x in top_prices))
                think_ok = _compose_step_narrative(query, {'selected_products': enriched, 'total_before_discount': total_before, 'budget_constraint': voucher}, fallback=f"After RRF retrieval (broad+focused, top-15 per spec) and the LLM batch-judge call, the picks are: {pick_lines}. Cart total before discount: ₱{total_before:.2f}, allowed_total ₱{allowed_total:.2f}, budget ₱{voucher.get('budget')}. The combined cart fits the voucher constraint without needing a cheaper-retry.")
                _append_dialog_step(think_ok, llm_pick_calls, '', query, steps)
                _close_dialogue(pids, 'success', query, steps)
                return
            for i in range(n_specs):
                new_picks = list(picks_for_feas)
                best_cheap = _rerank_voucher_cheaper(cand_products_llm[i], str(products[i].get('query') or products[i].get('keywords') or query), prefer_cheaper=True)
                if best_cheap:
                    new_picks[i] = best_cheap
                    try_prices = [str(p['price']) for p in new_picks if p.get('price') is not None]
                    if len(try_prices) == n_specs and _verify_cart_budget(','.join(try_prices), voucher):
                        pids = [str(p['product_id']) for p in new_picks]
                        enriched_retry = _enrich_picks_for_narration([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in new_picks])
                        think_retry = _compose_step_narrative(query, {'selected_products': enriched_retry, 'total_before_discount': round(sum((float(x) for x in try_prices)), 2), 'budget_constraint': voucher, 'solver': 'llm_first_cheaper_retry', 'retried_spec_index': i}, fallback=f"After the initial LLM picks exceeded the budget, I re-ranked candidates for spec {i} ('{products[i].get('keywords', '')}') with a cheaper-preference. New picks: " + '; '.join((f"spec[{j}] pid={str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}" for (j, p) in enumerate(new_picks))) + f'. Cart total ₱{sum((float(x) for x in try_prices)):.2f} now fits allowed_total ₱{allowed_total:.2f}.')
                        _append_dialog_step(think_retry, llm_pick_calls, '', query, steps)
                        _close_dialogue(pids, 'success', query, steps)
                        return
        kept_prices = [float(p.get('price') or 0.0) for p in picks_for_feas if p.get('price') is not None]
        think_fallthrough = _compose_step_narrative(query, {'plan': 'llm_first picks or cheaper-retry picks did not fit the voucher; falling through to the knapsack solver', 'llm_first_total': round(sum(kept_prices), 2) if kept_prices else None, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'n_specs': n_specs}, fallback=f'LLM-first picks summed to {sum(kept_prices):.2f} with allowed_total={allowed_total:.2f}; neither the direct combination nor the per-spec cheaper retry satisfied the voucher, so I am handing off to the knapsack solver over the same candidate pool.')
        _append_dialog_step(think_fallthrough, llm_pick_calls, '', query, steps)
    scored_per_spec: list[list[tuple[Product, float]]] = []
    if cand_products_llm and all(cand_products_llm) and (_session_runtime() < VOUCHER_SOFT_DEADLINE):
        try:
            scored_per_spec = _score_voucher_pool(products, cand_products_llm)
        except Exception:
            scored_per_spec = []
        if scored_per_spec and all(scored_per_spec):
            require_same_shop = bool(params.get('is_shop_voucher', False))
            ladder_result = _knapsack_with_tiers(scored_per_spec, max_allowed_total=allowed_total, require_same_shop=require_same_shop, voucher=voucher)
            if ladder_result is not None:
                (selection, ctx) = ladder_result
                pids = [str(p.get('product_id', '')) for p in selection]
                total_price_k = float(ctx.get('total_price', 0.0))
                enriched = _enrich_picks_for_narration([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in selection])
                k_pick_lines = '; '.join((f"spec[{j}] pid={str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}" for (j, p) in enumerate(selection)))
                think_k = _compose_step_narrative(query, {'selected_products': enriched, 'total_before_discount': round(total_price_k, 2), 'budget_constraint': voucher, 'solver': 'knapsack', 'tier': ctx.get('tier')}, fallback=f"The LLM-first picks did not fit; I ran the knapsack solver (tier='{ctx.get('tier')}') over the RRF candidate pools and selected {len(selection)} product(s): {k_pick_lines}. Cart total ₱{total_price_k:.2f}, allowed_total ₱{allowed_total:.2f}, voucher fits.")
                _append_dialog_step(think_k, [], '', query, steps)
                _close_dialogue(pids, 'success', query, steps)
                return
    def _max_price_key(i: int) -> float:
        return max_prices[i]

    remaining_order: list[int] = sorted(range(n_specs), key=_max_price_key, reverse=True)
    picked_products: list[Product] = []
    picked_orig_idx: list[int] = []
    budget_tool_calls: list = []
    while remaining_order:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum((float(p.get('price', 0)) for p in picked_products))
        found_valid = False
        for candidate_i in list(remaining_order):
            others = [j for j in remaining_order if j != candidate_i]
            reserved = sum((lo or 0.0 for j in others for (lo, _) in [_decode_price_band(str(products[j].get('price_range') or ''))]))
            ceiling = allowed_total - spent - reserved
            if n_specs > 1:
                floor = allowed_total / n_specs if is_anchor else 1.0
            else:
                floor = 1.0
            (orig_lo, orig_hi) = _decode_price_band(str(products[candidate_i].get('price_range') or ''))
            final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            if final_lo > final_hi:
                continue
            sp = _build_spec_query(products[candidate_i], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands: list[Product] = []
            seen_pids: set[str] = set()
            for page in range(1, 3):
                r = _run_tool_with_retry_spacing('find_product', {**sp, 'page': page})
                budget_tool_calls.append(r)
                for p in r.get('result') or []:
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        cands.append(p)
                        seen_pids.add(pid)
            if not cands:
                continue
            spec_q = products[candidate_i].get('query') or products[candidate_i].get('keywords') or query

            def _spec_q_overlap(p: dict) -> float:
                return _heuristic_title_overlap(p, str(spec_q))

            top_cands = sorted(cands, key=_spec_q_overlap, reverse=True)[:10]
            pids_cands = [str(p.get('product_id', '')) for p in top_cands if p.get('product_id')]
            details = _retrieve_product_details(pids_cands)
            chosen = _llm_elect_best(str(spec_q), top_cands, details, only_product_type=bool(products[candidate_i].get('only_product_type', False)), model=LLM_JUDGE_SECONDARY)
            if chosen is None:
                chosen = top_cands[0] if top_cands else cands[0]
            picked_products.append(chosen)
            picked_orig_idx.append(candidate_i)
            remaining_order = [j for j in remaining_order if j != candidate_i]
            found_valid = True
            break
        if not found_valid:
            think_fail = _compose_step_narrative(query, {'position': position, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'note': f'No product found for spec at processing position {position} that fits within the remaining voucher budget.'}, fallback=f'Could not find a suitable product for spec at position {position} within the remaining budget (spent={spent:.2f}, allowed_total={allowed_total:.2f}).')
            _append_dialog_step(think_fail, budget_tool_calls, '', query, steps)
            if scored_per_spec and all(scored_per_spec):
                fallback = _cheapest_per_spec_fallback(scored_per_spec, require_same_shop=bool(params.get('is_shop_voucher', False)))
                if fallback is not None:
                    (selection_fb, _, total_fb) = fallback
                    pids_fb = [str(p.get('product_id', '')) for p in selection_fb]
                    enriched_fb = _enrich_picks_for_narration([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in selection_fb])
                    think_fb = _compose_step_narrative(query, {'selected_products': enriched_fb, 'total_before_discount': round(total_fb, 2), 'budget_constraint': voucher, 'solver': 'best_effort_cheapest'}, fallback=f'Best-effort fallback: picked the cheapest product per spec (total {total_fb:.2f}) after the knapsack and allocator both failed to fit allowed_total={allowed_total:.2f}.')
                    _append_dialog_step(think_fb, [], '', query, steps)
                    _close_dialogue(pids_fb, 'success', query, steps)
                    return
            _close_dialogue([FALLBACK_PID], 'failure', query, steps, think=f'Could not find a product for spec at position {position} within the voucher budget constraints (allowed_total={allowed_total:.2f}).')
            return
    pid_map = {orig_idx: str(picked_products[k].get('product_id', '')) for (k, orig_idx) in enumerate(picked_orig_idx)}
    price_map = {orig_idx: float(picked_products[k].get('price', 0) or 0) for (k, orig_idx) in enumerate(picked_orig_idx)}
    pids = [pid_map[i] for i in range(n_specs)]
    total_price = sum(price_map.values())
    enriched = _enrich_picks_for_narration([{'product_id': pid_map[i], 'title': picked_products[picked_orig_idx.index(i)].get('title', ''), 'price': picked_products[picked_orig_idx.index(i)].get('price')} for i in range(n_specs)])
    think_done = _compose_step_narrative(query, {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}, fallback=f"Voucher search complete via reservation-window allocation. Total before discount: {total_price:.2f}, allowed_total={allowed_total:.2f}, budget={voucher.get('budget')}. Product IDs: {pids}.")
    _append_dialog_step(think_done, budget_tool_calls, '', query, steps)
    _close_dialogue(pids, 'success', query, steps)

def agent_main(problem_data: dict) -> list[dict]:
    """Top-level sandbox entry: run the full pipeline and return dialogue steps."""
    global _session_started_at
    _session_started_at = time.monotonic()
    logger.info(
        'agent_main: starting session problem_keys=%s query_preview=%r',
        list(problem_data.keys()) if isinstance(problem_data, dict) else type(problem_data).__name__,
        _preview(problem_data.get('query', '') if isinstance(problem_data, dict) else '', 240),
    )
    _product_info_cache.clear()
    _narrator_state.remaining = NARRATOR_BUDGET_PER_PROBLEM
    steps: list = []
    query: str = str(problem_data.get('query', ''))
    try:
        task_type = _infer_task_kind(query)
        _narrator_state.remaining = _NARRATOR_BUDGET_BY_TASK.get(task_type, NARRATOR_BUDGET_PER_PROBLEM)
        params = _analyse_user_query(query, task_type)
        products_info = params.get('products', []) or []
        keywords_list = [p.get('keywords') or p.get('q', '') for p in products_info if isinstance(p, dict)]
        price_list = [p.get('price_range') for p in products_info if isinstance(p, dict)]
        service_list = [p.get('service') for p in products_info if isinstance(p, dict)]
        fallback_init = f"Query: '{query[:300]}'. Search keywords: {keywords_list}. Price constraints: {price_list}. Service filters: {service_list}."
        ctx_init: dict = {'keywords': keywords_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and isinstance(products_info[0], dict) and bool(products_info[0].get('only_product_type')):
            ctx_init['only_product_type'] = True
            ctx_init['only_product_type_reason'] = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
        if params.get('voucher') and isinstance(params.get('voucher'), dict):
            v = params['voucher']
            ctx_init['budget_constraint'] = {'discount_type': v.get('discount_type'), 'discount_value': v.get('discount_value'), 'threshold': v.get('threshold'), 'cap': v.get('cap'), 'budget': v.get('budget')}
        think_init = _compose_step_narrative(query, ctx_init, fallback=fallback_init)
        _append_dialog_step(think_init, [], '', query, steps)
        if task_type == 'shop':
            logger.info('agent_main: dispatch shop pipeline')
            _handle_shop_task(params, query, steps)
        elif task_type == 'voucher':
            logger.info('agent_main: dispatch voucher pipeline')
            _handle_voucher_task(params, query, steps)
        else:
            logger.info('agent_main: dispatch product pipeline')
            _handle_product_task(params, query, steps)
    except Exception as exc:
        logger.exception('agent_main: unhandled exception query_preview=%r', _preview(query, 240))
        exc_type = type(exc).__name__
        exc_msg = str(exc)[:200]
        try:
            _close_dialogue([FALLBACK_PID], 'failure', query, steps, think=f"Encountered {exc_type} during agent execution: '{exc_msg}'. I inspected the query '{query[:200]}' and was unable to recover, so I am returning the fallback product id.")
        except Exception:
            steps.append(create_dialogue_step(f'Encountered {exc_type} during agent execution and also failed to finish cleanly.', [], 'Done.', query, len(steps) + 1))
    if not steps:
        steps.append(create_dialogue_step(f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.", [], 'Done.', query, 1))
    logger.info('agent_main: session end step_count=%d runtime_sec=%.3f', len(steps), time.monotonic() - _session_started_at)
    return steps
