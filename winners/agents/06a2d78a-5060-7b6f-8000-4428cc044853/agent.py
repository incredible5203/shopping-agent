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
from typing import NamedTuple as _KokoNamedTuple
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
logging.basicConfig(level=logging.INFO)
koko_logger = logging.getLogger(__name__)

def quote_plus(value: Any) -> str:
    """Small local query encoder; avoids adding a network-adjacent stdlib import."""
    raw = str(value or '')
    out: list[str] = []
    for byte in raw.encode('utf-8'):
        ch = chr(byte)
        if ch == ' ':
            out.append('+')
        elif ('0' <= ch <= '9') or ('A' <= ch <= 'Z') or ('a' <= ch <= 'z') or ch in '._-':
            out.append(ch)
        else:
            out.append(f'%{byte:02X}')
    return ''.join(out)


# ---------------------------------------------------------------------------
# Dormant structural scaffold — not wired into the live shopping pipeline.
# ---------------------------------------------------------------------------

class BestScaffoldVault:
    """Inactive registry of placeholder workflows for structural differentiation."""

    _SEED_TAGS: tuple[str, ...] = (
        'catalog', 'voucher', 'shop', 'rank', 'probe', 'narrate',
        'hydrate', 'score', 'elect', 'anchor', 'band', 'swap',
    )

    @staticmethod
    def _fold_token(token: str) -> int:
        out = 0
        for ch in (token or '').lower():
            if 'a' <= ch <= 'z':
                out = (out * 31 + ord(ch)) % 1_000_003
        return out

    @classmethod
    def tag_fingerprint(cls, label: str) -> int:
        base = cls._fold_token(label)
        for tag in cls._SEED_TAGS:
            base ^= cls._fold_token(tag)
        return base

    @staticmethod
    def noop_merge(left: dict | None, right: dict | None) -> dict:
        merged: dict = {}
        if isinstance(left, dict):
            merged.update(left)
        if isinstance(right, dict):
            merged.update(right)
        return merged

    @staticmethod
    def rotate_slice(rows: list, offset: int) -> list:
        if not rows:
            return []
        n = len(rows)
        shift = offset % n if n else 0
        return list(rows[shift:]) + list(rows[:shift])

    @staticmethod
    def bounded_window(values: list[float], lo: float, hi: float) -> list[float]:
        return [v for v in values if lo <= v <= hi]

    @staticmethod
    def stable_key(row: dict) -> str:
        pid = str(row.get('product_id', '')).strip()
        sid = str(row.get('shop_id', '')).strip()
        return f'{sid}:{pid}' if pid else sid

    @staticmethod
    def partition_by_shop(rows: list[dict]) -> dict[str, list[dict]]:
        buckets: dict[str, list[dict]] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            sid = str(row.get('shop_id', '')).strip() or '_'
            buckets.setdefault(sid, []).append(row)
        return buckets

    @classmethod
    def scaffold_report(cls, label: str, rows: list[dict]) -> dict:
        shops = cls.partition_by_shop(rows)
        return {
            'label': label,
            'fingerprint': cls.tag_fingerprint(label),
            'row_count': len(rows),
            'shop_count': len(shops),
        }


class BestLatticeProbe:
    """Placeholder lattice utilities — never invoked by agent_main."""

    @staticmethod
    def lattice_coords(index: int, width: int = 8) -> tuple[int, int]:
        if width <= 0:
            width = 1
        return (index // width, index % width)

    @staticmethod
    def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    @classmethod
    def nearest_slot(cls, index: int, occupied: set[int], width: int = 8) -> int | None:
        origin = cls.lattice_coords(index, width)
        best: tuple[int, int] | None = None
        best_dist = 10**9
        for slot in occupied:
            coord = cls.lattice_coords(slot, width)
            dist = cls.manhattan(origin, coord)
            if dist < best_dist:
                best_dist = dist
                best = coord
        if best is None:
            return None
        return best[0] * width + best[1]

    @staticmethod
    def echo_pairs(keys: list[str]) -> list[tuple[str, str]]:
        if len(keys) < 2:
            return []
        return [(keys[i], keys[i + 1]) for i in range(len(keys) - 1)]


class BestEchoRegistry:
    """Echo buffer for dormant diagnostics — unused at runtime."""

    def __init__(self) -> None:
        self._events: list[dict] = []

    def record(self, phase: str, payload: dict | None = None) -> None:
        self._events.append({'phase': phase, 'payload': dict(payload or {})})

    def snapshot(self) -> list[dict]:
        return list(self._events)

    def clear(self) -> None:
        self._events.clear()

    @staticmethod
    def compress_ids(ids: list[str]) -> str:
        seen: set[str] = set()
        ordered: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            ordered.append(val)
        return ','.join(ordered)


class BestPhaseStencil:
    """Stencil table for hypothetical multi-phase drivers — not connected."""

    _DEFAULT_PHASES: tuple[str, ...] = (
        'ingest', 'classify', 'parse', 'narrate', 'dispatch', 'finalize',
    )

    @classmethod
    def phases(cls) -> tuple[str, ...]:
        return cls._DEFAULT_PHASES

    @classmethod
    def index_of(cls, name: str) -> int:
        try:
            return cls._DEFAULT_PHASES.index(name)
        except ValueError:
            return -1

    @classmethod
    def advance(cls, current: str) -> str | None:
        idx = cls.index_of(current)
        if idx < 0 or idx + 1 >= len(cls._DEFAULT_PHASES):
            return None
        return cls._DEFAULT_PHASES[idx + 1]

    @staticmethod
    def is_terminal(name: str) -> bool:
        return name == 'finalize'


_BEST_SCAFFOLD_VAULT = BestScaffoldVault()
_BEST_ECHO_REGISTRY = BestEchoRegistry()

KokoCatalogListingRecord = dict[str, Any]
KokoParsedRequirementSpec = dict[str, Any]
_KokoCallableT = TypeVar('_KokoCallableT', bound=Callable[..., Any])

def _koko_decorate_with_stage_timing(label: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

    def _koko_timing_wrapper_factory(fn: Callable[..., Any]) -> Callable[..., Any]:

        @wraps(fn)
        def _koko_timed_wrapped_callable(*args: Any, **kwargs: Any) -> Any:
            _t0 = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                _dt_ms = (time.perf_counter() - _t0) * 1000.0
                koko_logger.info('stage=%s duration_ms=%.1f', label, _dt_ms)
        return _koko_timed_wrapped_callable
    return _koko_timing_wrapper_factory
KOKO_OPENROUTER_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
KOKO_VENDOR_MODEL_REGISTRY: dict[str, dict] = {'openrouter': KOKO_OPENROUTER_MODEL_TABLE}

class KokoOpenRouterModelResolver:
    __slots__ = ()

    @staticmethod
    def koko_current_openrouter_vendor() -> str:
        return 'openrouter'

    @staticmethod
    def koko_resolve_registry_model_id(handle: str) -> str:
        return KOKO_OPENROUTER_MODEL_TABLE[handle]

    @staticmethod
    def koko_known_vendor_slugs() -> frozenset[str]:
        return frozenset({'openrouter'})

def _koko_resolve_openrouter_model_id(key: str) -> str:
    return KOKO_OPENROUTER_MODEL_TABLE[key]
KOKO_RE_MULTI_ITEM_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
KOKO_RE_BUDGET_CLAUSE_SPLIT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
KOKO_RANKING_STOPWORD_SET: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
KOKO_EXTRACTION_STOPWORD_SET = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

@dataclass(frozen=True)
class _koko_AgentBenchSettings:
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
KOKO_BENCH_SETTINGS = _koko_AgentBenchSettings()
KOKO_RUN_SESSION_TIMEOUT_SECONDS = KOKO_BENCH_SETTINGS.session_timeout_sec
KOKO_PLACEHOLDER_PRODUCT_ID = KOKO_BENCH_SETTINGS.sentinel_pid
KOKO_FALLBACK_SEARCH_QUERY = KOKO_BENCH_SETTINGS.default_query
KOKO_CATALOG_SEARCH_ENDPOINT_PATH = KOKO_BENCH_SETTINGS.search_api_path
KOKO_CATALOG_MAX_REQUESTS_PER_MINUTE = KOKO_BENCH_SETTINGS.max_rpm
KOKO_THROTTLE_WINDOW_SECONDS = KOKO_BENCH_SETTINGS.rate_window_secs
KOKO_THROTTLE_MIN_INTERVAL_SECONDS = KOKO_BENCH_SETTINGS.min_call_interval_secs
KOKO_CATALOG_INTER_CALL_GAP_SECONDS = KOKO_BENCH_SETTINGS.api_gap_secs
KOKO_CATALOG_API_MAX_RETRIES = KOKO_BENCH_SETTINGS.api_max_retries
KOKO_CATALOG_API_BACKOFF_SECONDS = KOKO_BENCH_SETTINGS.api_backoff_secs
KOKO_MODEL_RETRY_LIMIT = KOKO_BENCH_SETTINGS.llm_retry_max
KOKO_TAPE_RESULT_ITEM_TRIM_LIMIT = KOKO_BENCH_SETTINGS.result_trim_max
KOKO_PROBE_FAST_ACCEPT_THRESHOLD = KOKO_BENCH_SETTINGS.fast_accept_score
KOKO_JUDGE_LOW_SCORE_THRESHOLD = KOKO_BENCH_SETTINGS.low_judge_score
KOKO_LISTING_PROBE_MAX_ELAPSED_SECONDS = KOKO_BENCH_SETTINGS.product_probe_elapsed_max
KOKO_LISTING_FINALIZE_MAX_ELAPSED_SECONDS = KOKO_BENCH_SETTINGS.product_finalise_elapsed_max
KOKO_CANDIDATE_POOL_LIMIT = KOKO_BENCH_SETTINGS.pool_limit
KOKO_PRICE_SCALE_DIVISOR = KOKO_BENCH_SETTINGS.price_divisor
KOKO_STORE_LISTING_SCORE_MIN = KOKO_BENCH_SETTINGS.shop_score_min
KOKO_STORE_CANDIDATE_TOP_N = KOKO_BENCH_SETTINGS.shop_top_n
KOKO_ANCHOR_STORE_LIMIT = KOKO_BENCH_SETTINGS.anchor_shop_limit
KOKO_ANCHOR_RESOLUTION_TIMEOUT_SECONDS = KOKO_BENCH_SETTINGS.anchor_timeout_sec
KOKO_DUAL_REQ_TOP_STORE_COUNT = KOKO_BENCH_SETTINGS.two_spec_top_shops
KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP = KOKO_BENCH_SETTINGS.two_spec_bidir_pool_cap
KOKO_DUAL_REQ_COLLECT_CAP = KOKO_BENCH_SETTINGS.two_spec_collect_cap
KOKO_DUAL_REQ_SCORE_FLOOR = KOKO_BENCH_SETTINGS.two_spec_score_floor
KOKO_TRIAD_REQ_TOP_STORE_COUNT = KOKO_BENCH_SETTINGS.three_spec_top_shops
KOKO_TRIAD_REQ_POOL_CAP = KOKO_BENCH_SETTINGS.three_spec_pool_cap
KOKO_TRIAD_REQ_PER_STORE_LIMIT = KOKO_BENCH_SETTINGS.three_spec_per_shop_limit
KOKO_TRIAD_REQ_COLLECT_CAP = KOKO_BENCH_SETTINGS.three_spec_collect_cap
KOKO_KEYWORD_SANITIZE_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'please', 'of', 'to', 'or', 'on', 'at', 'by', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'me', 'you', 'we', 'they'})
KOKO_SKIP_STORE_FULL_COVERAGE_COUNTS: frozenset[int] = frozenset()
KOKO_RANK_SKIP_STORE_ID = KOKO_BENCH_SETTINGS.rank_skip_shop_id
KOKO_RANK_SKIP_NO_OTHER_REQ_HIT = KOKO_BENCH_SETTINGS.rank_skip_no_other_spec_hit
KOKO_RANK_SKIP_SEED_LISTING_PRICE = KOKO_BENCH_SETTINGS.rank_skip_anchor_price
KOKO_RANK_SKIP_COUPON_BAND = KOKO_BENCH_SETTINGS.rank_skip_voucher_band
KOKO_RANK_SKIP_COUPON_PRICE_HIT = KOKO_BENCH_SETTINGS.rank_skip_voucher_price_hit
KOKO_COUPON_SCORE_FLOOR = KOKO_BENCH_SETTINGS.voucher_score_floor
KOKO_MIN_SWAP_SCORE_DELTA = KOKO_BENCH_SETTINGS.min_swap_delta
KOKO_BUDGET_SWAP_ITERATION_LIMIT = KOKO_BENCH_SETTINGS.budget_swap_limit
KOKO_LISTING_TASK_SHORTLIST_SIZE = KOKO_BENCH_SETTINGS.product_task_shortlist
KOKO_LISTING_BATCH_SCORE_CAP = KOKO_BENCH_SETTINGS.product_batch_score_cap
KOKO_LISTING_ENABLE_SELF_CONSISTENCY = KOKO_BENCH_SETTINGS.product_enable_self_consistency
KOKO_LISTING_SELF_CONSISTENCY_GAP = KOKO_BENCH_SETTINGS.product_self_consistency_gap
KOKO_JUDGE_INVALID_PRODUCT_IDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})
KOKO_TYPE_ONLY_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
KOKO_EXTRACTION_PROMPT_HEADER = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
KOKO_EXTRACTION_RULES_SHARED = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit (e.g. measured quantities and units), **extract it into `keywords`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
KOKO_PROMPT_EXTRACT_SINGLE_LISTING = KOKO_EXTRACTION_PROMPT_HEADER + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }]\n}\n\n' + KOKO_EXTRACTION_RULES_SHARED + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
KOKO_PROMPT_BATCH_RELEVANCE_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
KOKO_PROMPT_SINGLE_LISTING_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
KOKO_SHOP_VOUCHER_PROMPT_HEADER = KOKO_EXTRACTION_PROMPT_HEADER
KOKO_PROMPT_EXTRACT_SINGLE_LISTING = KOKO_PROMPT_EXTRACT_SINGLE_LISTING
KOKO_PROMPT_BATCH_RELEVANCE_SCORER = KOKO_PROMPT_BATCH_RELEVANCE_SCORER
KOKO_PROMPT_SINGLE_LISTING_JUDGE = KOKO_PROMPT_SINGLE_LISTING_JUDGE
KOKO_PROMPT_EXTRACT_SAME_STORE_LISTINGS = KOKO_SHOP_VOUCHER_PROMPT_HEADER + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
KOKO_PROMPT_EXTRACT_COUPON_BASKET = KOKO_SHOP_VOUCHER_PROMPT_HEADER + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
KOKO_MODEL_HANDLE_PRODUCT_PARSE = _koko_resolve_openrouter_model_id('PRODUCT_PARSE_')
KOKO_MODEL_HANDLE_VOUCHER_PARSE = _koko_resolve_openrouter_model_id('VOUCHER_PARSE_')
KOKO_MODEL_HANDLE_PRODUCT_RANK = _koko_resolve_openrouter_model_id('PRODUCT_RANK_')
KOKO_MODEL_HANDLE_FINAL_FALLBACK = _koko_resolve_openrouter_model_id('FINAL_FALLBAC_')
KOKO_MODEL_HANDLE_BACKUP_CHAT = _koko_resolve_openrouter_model_id('BACKUP_LLM_')
KOKO_MODEL_HANDLE_SHOP_PARSE = _koko_resolve_openrouter_model_id('SHOP_PARSE_')
KOKO_PROXY_TRACE_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
_koko_proxy_trace_thread_local = threading.local()

class BestRateWindowKit:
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


class BestProxyAuditLedger:
    """Thread-local HTTP / inference audit log for proxy trace attachment."""

    @staticmethod
    def reset_buffer() -> None:
        setattr(_koko_proxy_trace_thread_local, 'events', [])

    @staticmethod
    def read_events() -> list[dict]:
        event_buf = getattr(_koko_proxy_trace_thread_local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(_koko_proxy_trace_thread_local, 'events', fresh)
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
        if KOKO_CATALOG_SEARCH_ENDPOINT_PATH not in path or not isinstance(response, list):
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
        completion_tokens, usage_block = BestProxyAuditLedger.extract_completion_usage(response)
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
        pids = BestProxyAuditLedger.extract_product_ids_from_search(path, response)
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
    def attach_to_steps(koko_steps: list[dict]) -> None:
        if not koko_steps:
            return
        trace = [
            row for row in (
                {k: ev[k] for k in KOKO_PROXY_TRACE_FIELD_NAMES if k in ev}
                for ev in BestProxyAuditLedger.read_events()
            )
            if row
        ]
        if not trace:
            return
        info = koko_steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            koko_steps[0]['extra_info'] = info
        info['proxy_calls'] = trace


class BestNormKit:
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
        dtype = str(src.get('discount_type', 'percentage') or 'percentage').strip().lower()
        if dtype in {'percent', 'percentage_off', '%'}:
            dtype = 'percentage'
        if dtype not in {'fixed', 'percentage'}:
            dtype = 'percentage'
        vtype = str(src.get('voucher_type', 'platform') or 'platform').strip().lower()
        if vtype not in {'platform', 'shop'}:
            vtype = 'platform'
        out: dict[str, Any] = {'voucher_type': vtype, 'discount_type': dtype}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            try:
                out[field] = float(src.get(field, 0) or 0)
            except (TypeError, ValueError):
                out[field] = 0.0
        if dtype == 'fixed':
            out['cap'] = 0.0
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
            (BestNormKit.float_or_none(left) if left else None),
            (BestNormKit.float_or_none(right) if right else None),
        )

    @staticmethod
    def parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = BestNormKit.float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        lo_part, hi_part = s[:sep_idx].strip(), s[sep_idx + 1:].strip()
        return (
            (BestNormKit.float_or_none(lo_part) if lo_part else None),
            (BestNormKit.float_or_none(hi_part) if hi_part else None),
        )

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return KOKO_FALLBACK_SEARCH_QUERY
        unique_tokens = list(dict.fromkeys(
            tok for tok in text.lower().split()
            if tok not in KOKO_RANKING_STOPWORD_SET
        ))
        return ' '.join(unique_tokens) if unique_tokens else KOKO_FALLBACK_SEARCH_QUERY


class BestProductIdentityKit:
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

    @staticmethod
    def join_ids(ids: list, expected_order: list = None) -> str:
        deduped = BestProductIdentityKit.unique_nonempty(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else KOKO_PLACEHOLDER_PRODUCT_ID


class BestModelChainRegistry:
    """Resolve inference model fallback chains from env + registry tables."""

    @staticmethod
    def fallback_chain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else [model, KOKO_MODEL_HANDLE_PRODUCT_RANK, KOKO_MODEL_HANDLE_FINAL_FALLBACK]

    @staticmethod
    def elect_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return list(KOKO_OPENROUTER_MODEL_TABLE['PICK_CHAIN'])

    @staticmethod
    def score_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return list(KOKO_OPENROUTER_MODEL_TABLE['SCORE_CHAIN'])


class BestVoucherMathEngine:
    """Local voucher arithmetic — mirrors calculate_voucher tool semantics."""

    @staticmethod
    def parse_price_csv(product_prices: str) -> list[float] | None:
        try:
            prices = [float(x.strip()) for x in str(product_prices).split(',') if x.strip()]
            return prices if prices else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def compute_totals(
        prices: list[float],
        voucher_type: str,
        discount_value: float,
        threshold: float,
        cap: float,
    ) -> tuple[float, float, float, bool]:
        total = max(0.0, sum(max(0.0, float(p)) for p in prices))
        dtype = str(voucher_type or 'percentage').strip().lower()
        if dtype in {'percent', 'percentage_off', '%'}:
            dtype = 'percentage'
        discount = 0.0
        applied = False
        if total + 1e-9 >= max(0.0, float(threshold or 0)):
            applied = True
            dval = max(0.0, float(discount_value or 0))
            if dtype == 'fixed':
                discount = dval
            elif dtype == 'percentage':
                rate = dval / 100.0 if dval > 1 else dval
                if 0.0 < rate < 1.0:
                    discount = total * rate
                    if cap and cap > 0:
                        discount = min(discount, float(cap))
            discount = min(discount, total)
        final = max(0.0, total - discount)
        return total, discount, final, applied

    @staticmethod
    def audit_coupon_post_discount(prices: list[float], voucher: dict) -> dict[str, Any]:
        norm = BestNormKit.norm_voucher(voucher)
        total, discount, final, applied = BestVoucherMathEngine.compute_totals(
            prices,
            str(norm.get('discount_type', 'percentage')),
            float(norm.get('discount_value', 0) or 0),
            float(norm.get('threshold', 0) or 0),
            float(norm.get('cap', 0) or 0),
        )
        budget = float(norm.get('budget', 0) or 0)
        return {
            'prices': [round(float(p), 2) for p in prices],
            'total_before': round(total, 2),
            'discount_amount': round(discount, 2),
            'total_after': round(final, 2),
            'within_budget': final <= budget + 1e-6,
            'voucher_applied': applied,
            'budget': round(budget, 2),
            'discount_type': norm.get('discount_type'),
            'threshold': round(float(norm.get('threshold', 0) or 0), 2),
        }


class BestListingAuditKit:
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
                lo, hi = _koko_decode_legacy_price_range_tuple(str(price_range))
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



class KokoProxyRoundtripJournal:
    __slots__ = ()

    @staticmethod
    def koko_reset_trace_journal() -> None:
        TelemetryOps._koko_clear_proxy_trace_buffer()

    @staticmethod
    def koko_read_trace_events() -> list[dict]:
        return TelemetryOps._koko_read_proxy_trace_events()

    @staticmethod
    def koko_record_http_roundtrip(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        OutputOps._koko_append_proxy_trace_event(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def koko_attach_trace_to_first_step(koko_steps: list[dict]) -> None:
        TelemetryOps._koko_attach_proxy_trace_to_first_step(koko_steps)

class _koko_RequestPacingGate:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _koko_compute_delay(self, now: float) -> float:
        return BestRateWindowKit.compute_delay(
            self._history, self._max_rpm, self._window, self._min_gap, now
        )

    def koko_acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._koko_compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)
_koko_throttle_gate_acquire = _koko_RequestPacingGate(KOKO_CATALOG_MAX_REQUESTS_PER_MINUTE, KOKO_THROTTLE_WINDOW_SECONDS, KOKO_THROTTLE_MIN_INTERVAL_SECONDS).koko_acquire

class _koko_InstrumentedProxyClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _koko_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            KokoProxyRoundtripJournal.koko_record_http_roundtrip(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._koko_roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._koko_roundtrip('GET', path, params=params, **kw)
_koko_inference_http_client = _koko_InstrumentedProxyClient(ProxyClient(timeout=120, max_retries=5), 'inference')
_koko_catalog_http_client = _koko_InstrumentedProxyClient(ProxyClient(timeout=30, max_retries=3), 'search')
_koko_pipeline_monotonic_start: float = 0.0
_koko_listing_detail_cache: dict[str, dict] = {}
_koko_last_catalog_call_timestamp: float = 0.0

def _koko_normalize_coupon_dict(raw: dict | None) -> dict:
    return BestNormKit.norm_voucher(raw)
_koko_normalize_coupon_payload = _koko_normalize_coupon_dict

def _koko_decode_legacy_price_range_tuple(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (ParsingOps._koko_parse_float_or_none(left) if left else None, ParsingOps._koko_parse_float_or_none(right) if right else None)

class KokoPriceRangeTextDecoder:
    __slots__ = ()

    @staticmethod
    def koko_decode_dual_price_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        return ParsingOps._koko_decode_optional_price_bounds(price_range)

    @staticmethod
    def koko_decode_legacy_price_partition(price_range: str) -> tuple:
        return _koko_decode_legacy_price_range_tuple(price_range)

    @staticmethod
    def koko_decode_scalar_price_token(raw: str) -> float | None:
        return ParsingOps._koko_parse_float_or_none(raw)

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = ParsingOps._koko_normalize_service_filter_token(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = TelemetryOps._koko_throttled_catalog_http_get('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = TelemetryOps._koko_throttled_catalog_http_get('/search/find_product', retry) or []
    return result

@Tool
def view_product_information(product_ids: str) -> list[dict]:
    return TelemetryOps._koko_throttled_catalog_http_get('/search/view_product_information', {'product_ids': product_ids}) or []

def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    prices = BestVoucherMathEngine.parse_price_csv(product_prices)
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    return BestVoucherMathEngine.audit_coupon_post_discount(
        prices,
        {
            'discount_type': voucher_type,
            'discount_value': discount_value,
            'threshold': threshold,
            'budget': budget,
            'cap': cap,
        },
    )

@Tool
def recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

class KokoCatalogToolStaticBridge:
    __slots__ = ()

    @staticmethod
    def koko_query_catalog_page(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        return find_product(q, page, shop_id, price, sort, service)

    @staticmethod
    def koko_preview_coupon_discount(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        return calculate_voucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

    @staticmethod
    def koko_view_listing_details(product_ids: str) -> list[dict]:
        return view_product_information(product_ids)

    @staticmethod
    def koko_publish_recommendation_markers(product_ids: str) -> str:
        return recommend_product(product_ids)

    @staticmethod
    def koko_close_bench_session(status: str='success') -> str:
        return terminate(status)

    @staticmethod
    def koko_relay_registered_tool_call(tool_name: str, params: dict[str, Any]) -> dict:
        return TelemetryOps._koko_dispatch_catalog_or_session_tool(tool_name, params)

class KokoListingDetailEnricher:
    __slots__ = ()

    @staticmethod
    def koko_enrich_listing_summaries(product_summaries: list[dict]) -> list[dict]:
        return TelemetryOps._koko_attach_details_to_listing_summaries(product_summaries)

    @staticmethod
    def koko_warm_listing_detail_cache(product_ids: list[str]) -> dict[str, dict]:
        return RetrievalOps._koko_fetch_listing_details_cached(product_ids)

def _koko_parse_model_json_payload(content: str) -> dict | None:
    cleaned = ParsingOps._koko_strip_model_output_markdown(content)
    parsed = ValidationOps._koko_try_parse_json_object_fast(cleaned)
    if parsed is not None:
        return parsed
    parsed = ParsingOps._koko_parse_first_balanced_json_object(cleaned)
    if parsed is not None:
        return parsed
    return ParsingOps._koko_parse_greedy_brace_json_object(content)
_koko_parse_model_json_payload = _koko_parse_model_json_payload

def _koko_build_ranking_candidate_blob(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    query_words = RetrievalOps._koko_ranking_query_token_set(query_text)
    sku_options = det.get('sku_options') or {}
    ranked_opts = PlanningOps._koko_order_variants_by_query_overlap(sku_options, query_words)
    sku_preview = ParsingOps._koko_dedupe_ranked_variant_dicts(ranked_opts)
    bounded_attrs = ScoringOps._koko_trim_attribute_map_for_judge(det.get('attributes') or {})
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [OutputOps._koko_truncate_nested_string_fields(o, 80) for o in sku_preview[:8]]}
_koko_build_ranking_candidate_blob = _koko_build_ranking_candidate_blob

def _koko_audit_listing_selection(*, title: str, price: Any, parsed_spec: dict) -> dict:
    return BestListingAuditKit.audit_selection(title=title, price=price, parsed_spec=parsed_spec)


_koko_audit_listing_selection = _koko_audit_listing_selection
_koko_partition_legacy_price_text = _koko_decode_legacy_price_range_tuple
KOKO_ORDER_RANK_FALLBACK_VALUE = 10000
KOKO_LISTING_PROBE_PRICE_CEILING = 99999999.0
KOKO_EMPTY_STORE_ANCHOR_CAP = 8
KOKO_EMPTY_STORE_ANCHOR_CAP_COUPON = 4

class KokoDeterministicQueryLexer:
    __slots__ = ()

    @classmethod
    def koko_extract_keyword_tokens(cls, text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in KOKO_EXTRACTION_STOPWORD_SET]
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
    def koko_extract_price_range_text(cls, text: str) -> str | None:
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
    def koko_extract_service_flag_csv(cls, text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            svc_name, markers = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None
KOKO_EXTRACTION_PROMPT_BY_TASK: dict[str, str] = {'product': KOKO_PROMPT_EXTRACT_SINGLE_LISTING, 'shop': KOKO_PROMPT_EXTRACT_SAME_STORE_LISTINGS, 'voucher': KOKO_PROMPT_EXTRACT_COUPON_BASKET}
KOKO_EXTRACTION_MODEL_BY_TASK: dict[str, str] = {'product': KOKO_MODEL_HANDLE_PRODUCT_PARSE, 'shop': KOKO_MODEL_HANDLE_SHOP_PARSE, 'voucher': KOKO_MODEL_HANDLE_VOUCHER_PARSE}

@dataclass
class KokoDedupedSearchResultBuffer:
    rows: list[dict] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)

    def koko_absorb_tool_search_payload(self, result: dict) -> None:
        payload = (result or {}).get('result') or []
        idx = 0
        n = len(payload)
        while idx < n:
            prod = payload[idx]
            idx += 1
            pid = str(prod.get('product_id', ''))
            if pid and pid not in self.seen:
                self.seen.add(pid)
                self.rows.append(prod)

    def koko_to_row_list(self) -> list[dict]:
        return self.rows

class KokoPipelineDeadlineSentinel:
    __slots__ = ()

    @staticmethod
    def koko_elapsed_since_pipeline_start() -> float:
        return PlanningOps._koko_pipeline_elapsed_seconds()

    @staticmethod
    def koko_is_probe_deadline_open() -> bool:
        return RetrievalOps._koko_probe_phase_within_deadline()

    @staticmethod
    def koko_is_finalize_deadline_open() -> bool:
        return PlanningOps._koko_finalize_phase_within_deadline()

class _koko_SameStoreResolutionBundle(_KokoNamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

@dataclass
class KokoBenchDialogueTape:
    koko_steps: list[dict] = field(default_factory=list)
    koko_query: str = ''

class _koko_ShoppingPipelineContext:

    def __init__(self) -> None:
        self._tape: KokoBenchDialogueTape = KokoBenchDialogueTape()

    @property
    def koko_steps(self) -> list[dict]:
        return self._tape.koko_steps

    @koko_steps.setter
    def koko_steps(self, value: list[dict]) -> None:
        self._tape.koko_steps = value

    @property
    def koko_query(self) -> str:
        return self._tape.koko_query

    @koko_query.setter
    def koko_query(self, value: str) -> None:
        self._tape.koko_query = value

KOKO_SPEC_ORDER_RANK_FALLBACK = 10000
KOKO_EMPTY_STORE_ANCHOR_CAP = 8
KOKO_EMPTY_STORE_ANCHOR_CAP_COUPON = 4
KOKO_INVALID_PRODUCT_ID_SENTINELS = {'', 'none', 'null', '0', 'undefined', 'n/a'}
KOKO_PROBE_PRICE_CEILING_FLOAT = 99999999.0
KOKO_ORDER_RANK_SENTINEL_INT = 10000
KOKO_ANCHOR_STRATEGY_TOP_N = 5
KOKO_ANCHOR_GROW_MAX_ITERATIONS = 48
KOKO_ANCHOR_GROW_LIST_CAP = 8
KOKO_ANCHOR_INTERLEAVE_MAX_DEPTH = 12
KOKO_COVERAGE_GATE_MIN_CONSTRAINT_COUNT = 2
KOKO_COVERAGE_GATE_MODEL_SCORE_MIN = 8.0
KOKO_COVERAGE_GATE_BEST_RATIO_MAX = 0.3
KOKO_COVERAGE_GATE_IMPROVEMENT_DELTA = 0.3
KOKO_COVERAGE_GATE_CHALLENGER_SCORE_MIN = 6.0
KOKO_COVERAGE_GATE_CHALLENGER_POOL_CAP = 10
KOKO_STORE_QUERY_MAX_PAGES = 3
KOKO_LEADER_TITLE_SNIPPET_MAX_LEN = 80
KOKO_PROBE_LEADER_PREVIEW_COUNT = 3
KOKO_DUAL_REQ_PAIR_TOP_N = 5
KOKO_MULTI_LEADER_ALT_COUNT_DEFAULT = 2
KOKO_SINGLE_LEADER_ALT_COUNT_DEFAULT = 3
KOKO_RE_TOKEN_WORD = re.compile('\\b\\w+\\b')
KOKO_RE_TOKEN_WORD_LONG = re.compile('\\b\\w{4,}\\b')
KOKO_RE_TOKEN_ALPHA_MIN2 = re.compile('\\b[a-zA-Z]{2,}\\b')
KOKO_RE_TOKEN_MIXED_ALNUM = re.compile('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b')
KOKO_RE_TOKEN_TRAILING_HASH_NUM = re.compile('(\\d+)#')
KOKO_RE_PRICE_GREATER_THAN = re.compile('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', re.I)
KOKO_RE_PRICE_RANGE_PESOS = re.compile('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', re.I)
KOKO_RE_PRICE_MONETARY_HINT = re.compile('(?:price|pesos|php|cost)', re.I)
KOKO_RE_PRICE_NUM_TO_NUM = re.compile('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})')
KOKO_RE_STRIP_THINK_BLOCK = re.compile('<think(?:ing)?>.*?</think(?:ing)?>', re.DOTALL | re.IGNORECASE)
KOKO_RE_STRIP_REASONING_BLOCK = re.compile('<reasoning>.*?</reasoning>', re.DOTALL | re.IGNORECASE)
KOKO_RE_STRIP_CODE_FENCE = re.compile('```json?\\s*|```\\s*')
KOKO_RE_STRIP_CODE_FENCE_OPEN = re.compile('```json?\\s*')
KOKO_RE_STRIP_CODE_FENCE_CLOSE = re.compile('```\\s*$')
KOKO_RE_GREEDY_JSON_OBJECT = re.compile('\\{.*\\}', re.DOTALL)
KOKO_RE_GREEDY_JSON_ARRAY = re.compile('\\[.*\\]', re.DOTALL)
KOKO_RE_ORDER_RANK_LEADING_NUM = re.compile('^(\\d+)')
KOKO_PRICE_COMPARE_TOLERANCE = 1e-09
KOKO_COUPON_PRICE_TOLERANCE = 1e-06
KOKO_SERVICE_SIGNAL_TABLE: tuple[tuple[str, tuple[str, ...]], ...] = (('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod')))
KOKO_SERVICES_NON_PENALTY: frozenset[str] = frozenset({'COD', 'official'})
KOKO_SCORE_PENALTY_PRICE_OUTSIDE = -25
KOKO_SCORE_BONUS_PRICE_INSIDE = 5
KOKO_SCORE_BONUS_SERVICE_MATCH = 5
KOKO_SCORE_PENALTY_SERVICE_MISS = -15
KOKO_SERVICE_EXTRA_PENALTY = 4
KOKO_HEURISTIC_DIRECT_HIT_BONUS = 2.0
KOKO_HEURISTIC_PARTIAL_HIT_BONUS = 1.0
KOKO_HEURISTIC_DIGIT_TITLE_BONUS = 2.0
KOKO_ATTR_EXACT_HASH_BONUS = 5.0
KOKO_ATTR_EXACT_VALUE_BONUS = 3.0
KOKO_ATTR_WORD_MATCH_BONUS = 2.0
KOKO_CASE_ATTR_EXACT_BONUS = 5.0
KOKO_CASE_ATTR_WORD_BONUS = 2.0
KOKO_EMPTY_STORE_ANCHOR_CAP = 8
KOKO_EMPTY_STORE_ANCHOR_CAP_COUPON = 4
KOKO_DEFAULT_SKU_PREVIEW_LIMIT = 3
KOKO_DEFAULT_ATTR_LIMIT = 8
KOKO_DEFAULT_SERVICE_TAG_LIMIT = 6
KOKO_SKU_VALUES_LIMIT = 5
KOKO_LISTING_DETAIL_CHUNK = 10
KOKO_TWO_SPEC_PAIR_FETCH_LIMIT = 20
KOKO_GREEDY_VOUCHER_PAGE_RANGE = (1, 2)
KOKO_SHOP_RESULT_DETAIL_PREVIEW = 5
KOKO_SHOP_RESULT_TOP_PER_SPEC = 5
KOKO_TWO_SPEC_TOP_PARTNER_N = 5
KOKO_SCORE_FILTER_MIN_SCORE_FLOOR = 0.0
KOKO_ANCHOR_V2_TOP_N_LOCAL = 5
KOKO_ANCHOR_GROW_LIMIT = 48
KOKO_ANCHOR_PER_SPEC_GROW_CAP = 8
KOKO_COVERAGE_GATE_TOP_K = 10
KOKO_PROXY_TRACE_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
_koko_proxy_trace_thread_local = threading.local()

def _koko_workflow_weigh_multi_leaders(ctx, leaders: list, pools: list, specs: list, n_alts: int=KOKO_MULTI_LEADER_ALT_COUNT_DEFAULT) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        per_spec.append(ScoringOps._koko_weigh_multi_leader_for_one_spec(ctx, leader, pool, spec, i, n_alts))
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            top = e['alternatives'][0]
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because the leader scores higher and matches the spec keywords more closely."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    OutputOps._koko_append_dialogue_step_to_context(ctx, OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, step_data, fallback=' '.join(fb_parts)), [])
_koko_session_score_multi_spec_shop = _koko_workflow_weigh_multi_leaders

def _koko_workflow_reciprocal_two_requirements(ctx, specs: list[KokoParsedRequirementSpec], spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _koko_SameStoreResolutionBundle | None:
    if len(specs) != 2:
        return None
    spec_scored = PlanningOps._koko_pad_reciprocal_spec_score_lists(spec_scored)
    spec_scored = [ParsingOps._koko_dedupe_scored_pairs_by_store(spec_scored[0]), ParsingOps._koko_dedupe_scored_pairs_by_store(spec_scored[1])]
    score_maps = [{DomainOps._koko_row_product_id(p): float(sc) for p, sc in spec_scored[i]} for i in range(2)]
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    for anchor_idx in scored_dirs:
        dir_results[anchor_idx] = SupportOps._koko_evaluate_reciprocal_direction(anchor_idx, specs, spec_scored, score_maps, ctx, voucher_budget)
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = DomainOps._koko_row_product_id(p0)
    pid1 = DomainOps._koko_row_product_id(p1)
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    koko_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    _koko_workflow_weigh_multi_leaders(ctx, leaders, pools, specs)
    cc = OutputOps._koko_build_requirement_constraint_checks(specs, enriched)
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {KOKO_DUAL_REQ_TOP_STORE_COUNT} shops, cross pool ={KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': SupportOps._koko_summarize_reciprocal_direction(dir_results[0]), 'direction_1': SupportOps._koko_summarize_reciprocal_direction(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    OutputOps._koko_append_dialogue_step_to_context(ctx, think_bidir, [])
    return _koko_SameStoreResolutionBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def _koko_workflow_resolve_three_requirements(ctx, specs: list[KokoParsedRequirementSpec], spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _koko_SameStoreResolutionBundle | None:
    if len(specs) != 3:
        return None
    spec_scored = PlanningOps._koko_pad_triad_spec_score_lists(spec_scored)
    deduped = [ParsingOps._koko_dedupe_scored_pairs_by_store(spec_scored[i]) for i in range(3)]
    score_maps = [{DomainOps._koko_row_product_id(p): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [ScoringOps._koko_rank_store_ids_by_pair_scores(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    ScoringOps._koko_seed_triad_ranked_store_lists(ranked, scored_idxs)
    if any((not r for r in ranked)):
        return None
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]
    min_targets = [min(KOKO_TRIAD_REQ_TOP_STORE_COUNT, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None
    if not TelemetryOps._koko_triad_fill_minimum_active_slots(active, ptr, ranked, min_targets, specs):
        return None
    if not TelemetryOps._koko_triad_grow_active_loop(active, ptr, ranked, specs):
        return None
    picks, rels = PlanningOps._koko_triad_pick_per_requirement(specs, score_maps, active, ctx)
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [SupportOps._koko_row_store_id(picks[i]) for i in range(3)]
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {KOKO_TRIAD_REQ_TOP_STORE_COUNT} shops/spec, pools={KOKO_TRIAD_REQ_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f'Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[DomainOps._koko_row_product_id(picks[i]) for i in range(3)]}.'
        return PlanningOps._koko_triad_finalize_store_selection(ctx, [picks[0], picks[1], picks[2]], shops_pick[0], note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), PlanningOps._koko_combined_order_rank_for_pair(specs, i, j)))
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = SupportOps._koko_triad_fill_third_requirement(ctx, specs, score_maps, bi, bj, picks[bi], picks[bj], cand_ids_by_spec, all_cand_ids, voucher_budget)
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), PlanningOps._koko_combined_order_rank_for_pair(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = SupportOps._koko_triad_fill_third_requirement(ctx, specs, score_maps, bi, bj, picks[bi], picks[bj], cand_ids_by_spec, all_cand_ids, voucher_budget)
        if res is not None:
            return res
    return None
_koko_session_resolve_bidirectional_two_spec_shop = _koko_workflow_reciprocal_two_requirements
_koko_session_resolve_three_spec_shop = _koko_workflow_resolve_three_requirements
KOKO_ORDER_SENTINEL = 10000
KOKO_PRICE_PROBE_CAP = 99999999.0

@_koko_decorate_with_stage_timing('pipe_product')
def _koko_workflow_run_single_listing_task(ctx, params: dict) -> None:
    PlanningOps._koko_run_single_listing_task(ctx, params)

class KokoBenchEpisodeController:
    __slots__ = ('_carriage',)

    def __init__(self, carriage: _koko_ShoppingPipelineContext) -> None:
        self._carriage = carriage

    def koko_reset_runtime_environment(self) -> None:
        global _koko_pipeline_monotonic_start, _koko_listing_detail_cache, _koko_last_catalog_call_timestamp
        KokoProxyRoundtripJournal.koko_reset_trace_journal()
        _koko_listing_detail_cache = {}
        _koko_last_catalog_call_timestamp = 0.0
        _koko_pipeline_monotonic_start = time.monotonic()

    def koko_clear_dialogue_tape(self) -> None:
        self._carriage.koko_steps = []

    def koko_load_problem_query(self, problem_data: dict[str, Any]) -> None:
        self._carriage.koko_query = ParsingOps._koko_extract_query_string_from_payload(problem_data)

    def koko_classify_task_and_extract_params(self) -> tuple[str, dict[str, Any]]:
        q = self._carriage.koko_query
        task_type = ParsingOps._koko_classify_bench_task_type(q)
        params = DomainOps._koko_llm_extraction_snapshot(q, task_type)
        return (task_type, params)

    def koko_emit_initial_dialogue_step(self, task_type: str, params: dict[str, Any], *, keyword_list: list[Any], price_list: list[Any], service_list: list[Any]) -> None:
        products_info = params.get('products', [])
        init_fallback = OutputOps._koko_compose_opening_narrative_fallback(task_type, self._carriage, keyword_list, price_list, service_list)
        init_ctx: dict[str, Any] = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = KOKO_TYPE_ONLY_SEARCH_NOTE
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        OutputOps._koko_append_dialogue_step_to_context(self._carriage, OutputOps._koko_compose_dialogue_thinking_text(self._carriage.koko_query, init_ctx, fallback=init_fallback), [])

    def koko_run_task_pipeline(self, task_type: str, params: dict[str, Any]) -> None:
        TelemetryOps._koko_dispatch_bench_task_runner(self._carriage, task_type, params)
_koko_task_runner_cache: dict[str, Callable[..., None]] | None = None

def agent_main(problem_data: dict) -> list[dict]:
    ctx = _koko_ShoppingPipelineContext()
    return PlanningOps.run(ctx, problem_data)


class BestRowAccessKit:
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
        return sum(BestRowAccessKit.model_score(r) for r in rows)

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


class DomainOps:

    @staticmethod
    def _koko_model_fallback_sequence(model: str) -> list[str]:
        return BestModelChainRegistry.fallback_chain(model)

    @staticmethod
    def _koko_selection_model_chain() -> list[str]:
        return BestModelChainRegistry.elect_model_seq()

    @staticmethod
    def _koko_ranking_model_chain() -> list[str]:
        return BestModelChainRegistry.score_model_seq()

    @staticmethod
    def _koko_price_constraint_fit_adjustment(price_val: Any, price_range_str: Any) -> float:
        if not (isinstance(price_val, (int, float)) and price_range_str):
            return 0.0
        lo, hi = _koko_decode_legacy_price_range_tuple(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        return -25 if outside else 5

    @staticmethod
    def _koko_index_batch_scores_by_product_id(score_list: list) -> dict[str, float]:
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
    def _koko_repair_reason_missing_product_refs(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def _koko_requirement_price_range_string(spec: KokoParsedRequirementSpec, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def _koko_listing_price_as_float(product: KokoCatalogListingRecord) -> float | None:
        return BestNumericCoercionKit.listing_price_as_float(product)

    @staticmethod
    def _koko_product_ids_from_rows(rows: list) -> list[str]:
        return BestRowAccessKit.ids_from_rows(rows)

    @staticmethod
    def _koko_llm_extraction_snapshot(koko_query: str, task_type: str) -> dict:
        sys_prompt = KOKO_EXTRACTION_PROMPT_BY_TASK.get(task_type, KOKO_PROMPT_EXTRACT_SINGLE_LISTING)
        base_model = KOKO_EXTRACTION_MODEL_BY_TASK.get(task_type, KOKO_MODEL_HANDLE_VOUCHER_PARSE)
        for model in DomainOps._koko_model_fallback_sequence(base_model):
            result = _koko_inference_http_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': koko_query}]})
            parsed = ParsingOps._koko_parse_extraction_model_response(result, task_type, koko_query)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            koko_logger.warning('LLM extraction: %s %s, trying next', model, msg)
        koko_logger.warning('LLM extraction failed on all models; falling back to regex')
        return ParsingOps._koko_regex_fallback_parse_snapshot(koko_query)

    @staticmethod
    def _koko_model_select_best_store_candidate(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=KOKO_MODEL_HANDLE_FINAL_FALLBACK, *, max_candidates: int=10) -> dict | None:
        if TelemetryOps._koko_remaining_session_seconds() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [_koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in DomainOps._koko_selection_model_chain():
            for attempt in range(1, KOKO_MODEL_RETRY_LIMIT + 1):
                result = _koko_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.3, 'stream': False, 'messages': [{'role': 'system', 'content': KOKO_PROMPT_SINGLE_LISTING_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (result and result.get('choices')):
                    koko_logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = _koko_parse_model_json_payload(content)
                if not isinstance(parsed, dict):
                    koko_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                koko_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
                if best_pid.lower() in _null_pids:
                    koko_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
                    continue
                for p in slice_c:
                    if str(p.get('product_id', '')).strip() == best_pid:
                        chosen = dict(p)
                        det = details.get(str(p.get('product_id', '')))
                        ValidationOps._koko_ground_reason_in_catalog_fields(chosen, reason, rel_score, p, det, query_text)
                        return chosen
                koko_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, KOKO_MODEL_RETRY_LIMIT)
            koko_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, KOKO_MODEL_RETRY_LIMIT)
        koko_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
        if slice_c:
            fallback = max(slice_c, key=lambda p: ScoringOps._koko_lexical_relevance_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def _koko_row_product_id(row: Any) -> str:
        return BestRowAccessKit.product_id(row)

    @staticmethod
    def _koko_row_listing_price(row: Any) -> float:
        return BestRowAccessKit.listing_price(row)

    @staticmethod
    def _koko_row_model_score(row: Any) -> float:
        return BestRowAccessKit.model_score(row)

    @staticmethod
    def _koko_sum_row_model_scores(rows: Sequence[Any]) -> float:
        return BestRowAccessKit.sum_model_scores(rows)

    @staticmethod
    def _koko_greedy_coupon_price_band(products: Sequence[dict], ci: int, remaining: Sequence[int], *, spent: float, allowed_total: float, n_specs: int, is_anchor: bool, threshold: float) -> tuple[float, float] | None:
        others_ci = [j for j in remaining if j != ci]
        reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [ParsingOps._koko_decode_optional_price_bounds(products[oi].get('price_range'))]))
        ceiling = allowed_total - spent - reserved
        floor = ScoringOps._koko_greedy_coupon_score_floor(n_specs=n_specs, is_anchor=is_anchor, allowed_total=allowed_total)
        orig_lo, orig_hi = ParsingOps._koko_decode_optional_price_bounds(products[ci].get('price_range'))
        if n_specs == 1:
            final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
        else:
            final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
        if final_lo > final_hi:
            return None
        return (final_lo, final_hi)

class OutputOps:

    @staticmethod
    def _koko_append_proxy_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        BestProxyAuditLedger.record_call(
            kind, method, path, elapsed_ms, response, params=params, json_data=json_data
        )

    @staticmethod
    def _koko_format_product_id_csv(ids: list, expected_order: list=None) -> str:
        return BestProductIdentityKit.join_ids(ids, expected_order)

    @staticmethod
    def _koko_title_has_direct_token_hit(word: str, title_words: set[str]) -> bool:
        return BestHeuristicScoringStudio.is_title_direct_match(word, title_words)

    @staticmethod
    def _koko_title_has_partial_token_hit(word: str, title_words: set[str]) -> bool:
        return BestHeuristicScoringStudio.is_title_partial_match(word, title_words)

    @staticmethod
    def _koko_walk_detail_field_strings(detail: KokoCatalogListingRecord):
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def _koko_truncate_nested_string_fields(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [OutputOps._koko_truncate_nested_string_fields(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: OutputOps._koko_truncate_nested_string_fields(v, max_len) for k, v in value.items()}
        return value

    @staticmethod
    def _koko_compose_batch_scorer_user_message(query_text: str, candidates: list[KokoCatalogListingRecord], details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [_koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    @staticmethod
    def _koko_compose_item_judge_user_message(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [_koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    @staticmethod
    def _koko_compose_dialogue_thinking_text(koko_query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (koko_query, context, force)
        return fallback

    @staticmethod
    def _koko_compact_tool_call_for_tape(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': SupportOps._koko_trim_tool_result_item_list(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': SupportOps._koko_trim_tool_result_item_list(inner)}
        return tool_call

    @staticmethod
    def _koko_build_clause_comparison_narrative(leader: dict, alt: dict, koko_query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = SupportOps._koko_optional_float_from_value(leader.get('_llm_relevance_score'))
        alt_llm = SupportOps._koko_optional_float_from_value(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = SupportOps._koko_optional_float_from_value(leader.get('heuristic_score'))
            alt_h = SupportOps._koko_optional_float_from_value(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(ScoringOps._koko_lexical_relevance_score(leader, koko_query), 1)
                    alt_h = round(ScoringOps._koko_lexical_relevance_score(alt, koko_query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or koko_query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in KOKO_RANKING_STOPWORD_SET}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            lo, hi = ParsingOps._koko_decode_optional_price_bounds(str(pr_raw))
            lp = SupportOps._koko_optional_float_from_value(leader.get('price'))
            ap = SupportOps._koko_optional_float_from_value(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = SupportOps._koko_optional_float_from_value(leader.get('price'))
            ap = SupportOps._koko_optional_float_from_value(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def _koko_format_alternate_for_narration(a: dict, koko_query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': ValidationOps._koko_safe_blended_match_score(a, koko_query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def _koko_compose_catalog_search_params(koko_query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(koko_query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = ParsingOps._koko_normalize_service_filter_token(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def _koko_clip_requirement_price_to_budget(spec: KokoParsedRequirementSpec, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = ParsingOps._koko_decode_optional_price_bounds(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _koko_format_price_bounds_for_search(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def _koko_clip_price_interval_to_budget(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = ParsingOps._koko_decode_optional_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def _koko_build_scored_replacement_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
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
    def _koko_build_coupon_margin_candidate_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], koko_query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = ScoringOps._koko_compute_marginal_affordable_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            if shop_id:
                hits, calls = RetrievalOps._koko_fetch_store_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                hits, calls = RetrievalOps._koko_fetch_listings_in_price_band(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = RetrievalOps._koko_fetch_listing_details_cached(pids)
            scored_raw = ScoringOps._koko_score_store_listings_with_model(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    @staticmethod
    def _koko_build_diverse_anchor_candidate_order(spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, KokoCatalogListingRecord]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, KokoCatalogListingRecord]] = []

        def _koko_enqueue_anchor_candidate(entry: tuple[float, int, KokoCatalogListingRecord]) -> None:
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
                    _koko_enqueue_anchor_candidate((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def _koko_hyde_title_as_search_query(spec: dict) -> str | None:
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
    def _koko_compose_single_leader_alternates(others: list, n_alts: int, koko_query: str, spec: dict | None) -> list[dict]:
        return [{'product_id': DomainOps._koko_row_product_id(a), 'title': (a.get('title') or '')[:KOKO_LEADER_TITLE_SNIPPET_MAX_LEN], 'price': a.get('price'), 'heuristic_score': ValidationOps._koko_safe_blended_match_score(a, koko_query, spec)} for a in others[:n_alts]]

    @staticmethod
    def _koko_build_requirement_constraint_checks(specs: Sequence[KokoParsedRequirementSpec], enriched: Sequence[dict]) -> list[dict] | None:
        if len(specs) != len(enriched):
            return None
        return [_koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    @staticmethod
    def _koko_workflow_emit_coupon_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        all_voucher_candidates = ScoringOps._koko_coupon_compute_candidate_unions(pools, probe_product_ids, extra_candidate_id_lists)
        if SupportOps._koko_coupon_handle_empty_requirement_pools(ctx, pools, products, n_specs, threshold, allowed_total, probe_product_ids, all_voucher_candidates, search_calls):
            return
        picks_list = SupportOps._koko_initialize_coupon_selection_picks(pools)
        if picks_list is None:
            fail_think = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            OutputOps._koko_append_dialogue_step_to_context(ctx, fail_think, search_calls)
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return
        chosen_total = SupportOps._koko_sum_row_prices(picks_list)
        chosen_total, swap_notes = PlanningOps._koko_coupon_swap_optimization_loop(products, pools, picks_list, chosen_total, allowed_total)
        chosen_prices = [DomainOps._koko_row_listing_price(p) for p in picks_list]
        chosen_total_score = DomainOps._koko_sum_row_model_scores(picks_list)
        audit = BestVoucherMathEngine.audit_coupon_post_discount(chosen_prices, voucher)
        within_window = bool(threshold <= chosen_total <= allowed_total + KOKO_COUPON_PRICE_TOLERANCE and audit.get('voucher_applied') and audit.get('within_budget'))
        used_budget_repair = swap_notes > 0
        final_pids = [DomainOps._koko_row_product_id(p) for p in picks_list]
        enriched = TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': DomainOps._koko_row_product_id(p), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': KOKO_COUPON_SCORE_FLOOR, 'swap_price_delta': KOKO_MIN_SWAP_SCORE_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'voucher_audit': audit, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {KOKO_COUPON_SCORE_FLOOR}. Seed = best survivor per spec; then up to {KOKO_BUDGET_SWAP_ITERATION_LIMIT} `_swap_cheaper` moves that shave = {KOKO_MIN_SWAP_SCORE_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
        OutputOps._koko_append_dialogue_step_to_context(ctx, done_think, [])
        if not within_window:
            end_soft = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, final_pids, 'failure', think=end_soft)
            return
        PlanningOps._koko_finalize_recommendation_and_terminate(ctx, final_pids, 'success', think=done_think)

    @staticmethod
    def _koko_greedy_emit_requirement_pick(ctx, products: list[dict], n_specs: int, ci: int, position: int, final_lo: float, final_hi: float, chosen: dict, cands_in_range: list[KokoCatalogListingRecord], picked_products: list, allowed_total: float, new_spent: float, remaining_slots: int) -> None:
        cand_summary = [{'product_id': DomainOps._koko_row_product_id(row), 'shop_id': SupportOps._koko_row_store_id(row), 'price': row.get('price')} for row in cands_in_range[:10]]
        pick_price = DomainOps._koko_row_listing_price(chosen)
        think_pick = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': cand_summary, 'chosen_product_id': DomainOps._koko_row_product_id(chosen), 'chosen_shop_id': SupportOps._koko_row_store_id(chosen), 'chosen_price': round(pick_price, 2), 'spent_so_far': round(new_spent, 2), 'budget_remaining': round(allowed_total - new_spent, 2), 'slots_remaining': remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [" + ', '.join(('pid=' + DomainOps._koko_row_product_id(r) + ' shop=' + SupportOps._koko_row_store_id(r) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5])) + f']; `_elect_best` picked the winner). Spent so far: {new_spent:.2f} / {allowed_total:.2f}. ' + (f'Remaining specs to fill: {remaining_slots}.' if remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_pick, [])

    @staticmethod
    def _koko_emit_listing_task_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [OutputOps._koko_compact_tool_call_for_tape(tc) for tc in tool_results or []]
        if not compact and (not response):
            response = 'Analyzing.'
        ctx.koko_steps.append(create_dialogue_step(think, compact, response, ctx.koko_query, len(ctx.koko_steps) + 1))

    @staticmethod
    def _koko_compose_opening_narrative_fallback(task_type: str, ctx: '_koko_ShoppingPipelineContext', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.koko_query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def _koko_append_dialogue_step_to_context(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [OutputOps._koko_compact_tool_call_for_tape(tc) for tc in tool_results or []]
        ctx.koko_steps.append(create_dialogue_step(think, compact, response, ctx.koko_query, len(ctx.koko_steps) + 1))


class BestJsonParseKit:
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
                    parsed = ValidationOps._koko_try_parse_json_object_fast(candidate)
                    if parsed is not None:
                        return parsed
                    break
        return None

    @staticmethod
    def parse_greedy_object(original: str) -> dict | None:
        brace_match = re.search('\\{.*\\}', original, re.DOTALL)
        if not brace_match:
            return None
        return ValidationOps._koko_try_parse_json_object_fast(brace_match.group())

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


class ParsingOps:

    @staticmethod
    def _koko_extract_query_string_from_payload(payload: Any) -> str:
        if not ValidationOps._koko_is_problem_envelope_dict(payload):
            koko_logger.debug('ingress_tape: non-dict envelope — empty query handle')
            return ''
        raw = payload.get('query', '')
        if not isinstance(raw, str):
            koko_logger.debug('ingress_tape: query field coerced to str')
            return str(raw)
        return raw

    @staticmethod
    def _koko_parse_completion_usage_from_response(response: Any) -> tuple[int | None, dict | None]:
        return BestProxyAuditLedger.extract_completion_usage(response)

    @staticmethod
    def _koko_extract_listing_ids_from_search_response(path: str, response: Any) -> list[str]:
        return BestProxyAuditLedger.extract_product_ids_from_search(path, response)

    @staticmethod
    def _koko_parse_float_or_none(text: str) -> float | None:
        return BestNormKit.float_or_none(text)

    @staticmethod
    def _koko_normalize_service_filter_token(service: str | None) -> str | None:
        return BestNormKit.normalise_service(service)

    @staticmethod
    def _koko_decode_optional_price_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        return BestNormKit.parse_price_opt(price_range)

    @staticmethod
    def _koko_sanitize_search_keyword_string(text: str | None) -> str:
        return BestNormKit.clean_keywords(text)

    @staticmethod
    def _koko_normalize_parsed_listing_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = ParsingOps._koko_sanitize_search_keyword_string(cleaned.get(field))
        return cleaned

    @staticmethod
    def _koko_normalize_single_listing_parse_result(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [ParsingOps._koko_normalize_parsed_listing_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def _koko_dedupe_listings_by_product_id(products: list) -> list:
        return BestProductIdentityKit.dedupe_rows(products)

    @staticmethod
    def _koko_normalize_variant_option_rows(sku_raw: Any) -> list[dict]:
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
    def _koko_tokenize_relevance_query(query_text: str) -> list[str]:
        return BestHeuristicScoringStudio.tokenize_query(query_text)

    @staticmethod
    def _koko_strip_model_output_markdown(raw: str) -> str:
        return BestJsonParseKit.strip_markdown(raw)

    @staticmethod
    def _koko_parse_first_balanced_json_object(cleaned: str) -> dict | None:
        return BestJsonParseKit.parse_balanced_object(cleaned)

    @staticmethod
    def _koko_parse_greedy_brace_json_object(original: str) -> dict | None:
        return BestJsonParseKit.parse_greedy_object(original)

    @staticmethod
    def _koko_dedupe_ranked_variant_dicts(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview

    @staticmethod
    def _koko_decode_batch_score_response(raw_content: str) -> list | None:
        return BestJsonParseKit.decode_score_array(raw_content)

    @staticmethod
    def _koko_parse_item_judge_payload(parsed: dict) -> tuple[str, str, float]:
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        return (best_pid, reason, rel_score)

    @staticmethod
    def _koko_dedupe_scored_pairs_by_store(pairs: list[tuple[KokoCatalogListingRecord, float]]) -> list[tuple[KokoCatalogListingRecord, float]]:
        best_by_shop: dict[str, tuple[KokoCatalogListingRecord, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def _koko_parse_order_rank_token(value: object) -> int | None:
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
    def _koko_attempt_partial_store_coverage(specs: list[KokoParsedRequirementSpec], spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[KokoCatalogListingRecord]]], koko_query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _koko_compute_store_cart_total(cov: dict[int, list[KokoCatalogListingRecord]]) -> float:
            total = 0.0
            for _idx, prods in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        shop_scores = {sid: _koko_compute_store_cart_total(cov) for sid, cov in partial.items()}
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
        best_missing = RetrievalOps._koko_relaxed_in_store_search(specs[missing_idx], winner, koko_query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)

    @staticmethod
    def _koko_classify_empty_store_anchor_case(spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], specs: list[KokoParsedRequirementSpec]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = PlanningOps._koko_global_top_scored_listings(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def _koko_classify_bench_task_type(koko_query: str) -> str:
        return BestTaskClassifierKit.classify(koko_query)

    @staticmethod
    def _koko_lex_extract_keyword_tokens(text: str) -> list[str]:
        return KokoDeterministicQueryLexer.koko_extract_keyword_tokens(text)

    @staticmethod
    def _koko_lex_extract_price_range(text: str) -> str | None:
        return KokoDeterministicQueryLexer.koko_extract_price_range_text(text)

    @staticmethod
    def _koko_lex_extract_service_flags(text_lower: str) -> str | None:
        return KokoDeterministicQueryLexer.koko_extract_service_flag_csv(text_lower)

    @staticmethod
    def _koko_regex_parse_single_requirement(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = ParsingOps._koko_lex_extract_keyword_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': ParsingOps._koko_lex_extract_price_range(text), 'service': ParsingOps._koko_lex_extract_service_flags(text_lower)}

    @staticmethod
    def _koko_regex_fallback_parse_snapshot(koko_query: str) -> dict:
        task_type = ParsingOps._koko_classify_bench_task_type(koko_query)
        product_text = KOKO_RE_BUDGET_CLAUSE_SPLIT.split(koko_query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = koko_query
        parts = [p.strip() for p in KOKO_RE_MULTI_ITEM_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [koko_query]
        products = [ParsingOps._koko_regex_parse_single_requirement(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in koko_query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def _koko_strip_ranking_stopwords_from_shop_parse(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in KOKO_RANKING_STOPWORD_SET))
        return parsed

    @staticmethod
    def _koko_deterministic_requirement_tokens(text: str) -> list[str]:
        raw = str(text or '').lower()
        tokens: list[str] = []
        for quoted in re.findall(r'"([^"]{2,60})"|\'([^\']{2,60})\'', raw):
            phrase = (quoted[0] or quoted[1]).strip()
            tokens.extend(re.findall(r'[a-z0-9]+', phrase))
        for number, unit in re.findall(r'\b(\d+(?:\.\d+)?)\s?(gb|tb|mah|w|ml|l|kg|g|cm|mm|inch|in|pcs|pc|pack|xl|xxl)\b', raw):
            tokens.extend(((number + unit).replace('.0', ''), number, unit))
        for phrase in re.findall(r'\b(?:brand|by|from)\s+([a-z][a-z0-9-]{1,24})\b', raw):
            tokens.append(phrase)
        for phrase in re.findall(r'\b(?:for|compatible with|fits)\s+([a-z0-9][a-z0-9 -]{1,40})\b', raw):
            tokens.extend(re.findall(r'[a-z0-9]+', phrase))
        for tok in re.findall(r'\b[a-z0-9][a-z0-9-]{1,24}\b', raw):
            if tok not in KOKO_EXTRACTION_STOPWORD_SET and len(tok) > 1:
                tokens.append(tok)
        out: list[str] = []
        seen: set[str] = set()
        for tok in tokens:
            norm = tok.strip('-')
            if norm and norm not in seen:
                seen.add(norm)
                out.append(norm)
        return out[:10]

    @staticmethod
    def _koko_merge_tokens_into_keywords(keywords: str | None, tokens: Sequence[str], *, max_extra: int=5) -> str:
        base = [tok for tok in str(keywords or '').lower().split() if tok]
        seen = set(base)
        limit = max(1, len(base) + max_extra)
        for tok in tokens:
            if tok not in seen:
                base.append(tok)
                seen.add(tok)
            if len(base) >= limit:
                break
        return ' '.join(base) if base else KOKO_FALLBACK_SEARCH_QUERY

    @staticmethod
    def _koko_enrich_product_spec_with_query_hints(spec: dict, raw_query: str) -> dict:
        if not isinstance(spec, dict):
            return spec
        out = dict(spec)
        tokens = ParsingOps._koko_deterministic_requirement_tokens(raw_query)
        out['keywords'] = ParsingOps._koko_merge_tokens_into_keywords(out.get('keywords') or out.get('q'), tokens)
        out.setdefault('q', out['keywords'])
        constraints = dict(out.get('constraints') or {})
        brand_match = re.search(r'\b(?:brand|by|from)\s+([a-z][a-z0-9-]{1,24})\b', str(raw_query or '').lower())
        if brand_match and 'brand' not in constraints:
            constraints['brand'] = brand_match.group(1)
        quoted = re.search(r'"([^"]{2,60})"|\'([^\']{2,60})\'', str(raw_query or '').lower())
        if quoted and 'literal' not in constraints:
            constraints['literal'] = (quoted.group(1) or quoted.group(2)).strip()
        if constraints:
            out['constraints'] = constraints
        return out

    @staticmethod
    def _koko_enrich_parse_with_query_hints(parsed: dict, raw_query: str, task_type: str) -> dict:
        if not isinstance(parsed, dict):
            return parsed
        out = dict(parsed)
        products = out.get('products')
        if isinstance(products, list):
            out['products'] = [
                ParsingOps._koko_enrich_product_spec_with_query_hints(p, raw_query) if isinstance(p, dict) else p
                for p in products
            ]
        elif task_type == 'product':
            out = ParsingOps._koko_enrich_product_spec_with_query_hints(out, raw_query)
        return out

    @staticmethod
    def _koko_parse_extraction_model_response(result: dict, task_type: str, raw_query: str='') -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = _koko_parse_model_json_payload(content)
        if parsed is None:
            return None
        parsed = ParsingOps._koko_enrich_parse_with_query_hints(parsed, raw_query, task_type)
        if task_type == 'product':
            return ParsingOps._koko_normalize_single_listing_parse_result(parsed)
        if task_type == 'shop':
            return ParsingOps._koko_strip_ranking_stopwords_from_shop_parse(parsed)
        return parsed

    @staticmethod
    def _koko_normalize_two_spec_price_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = OutputOps._koko_clip_price_interval_to_budget(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    @staticmethod
    def _koko_dedupe_ranked_pair_rows(pair_rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = DomainOps._koko_row_product_id(pr['a'])
            bpid = DomainOps._koko_row_product_id(pr['b'])
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        return list(dedup.values())


class BestTaskClassifierKit:
    """Deterministic bench task-type routing from raw query text."""

    @staticmethod
    def classify(koko_query: str) -> str:
        query_lower = koko_query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any(sig in query_lower for sig in voucher_signals):
            return 'voucher'
        shop_keywords = re.search(
            '\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b',
            query_lower,
        )
        if 'shop' in query_lower and (
            shop_keywords is not None or KOKO_RE_MULTI_ITEM_SPLIT.search(koko_query) is not None
        ):
            return 'shop'
        return 'product'


class BestSessionClock:
    """Monotonic session deadline helpers for pipeline phases."""

    @staticmethod
    def remaining_seconds() -> float:
        if _koko_pipeline_monotonic_start <= 0:
            return KOKO_RUN_SESSION_TIMEOUT_SECONDS
        return KOKO_RUN_SESSION_TIMEOUT_SECONDS - (time.monotonic() - _koko_pipeline_monotonic_start)


class BestNumericCoercionKit:
    """Safe float coercion for catalog row fields."""

    @staticmethod
    def optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def listing_price_as_float(product: KokoCatalogListingRecord) -> float | None:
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


class BestPipelinePhaseRouter:
    """Phase-dispatch table backing PlanningOps.run."""

    @staticmethod
    def run_bootstrap(ctrl: 'KokoBenchEpisodeController', task_type: str, params: dict) -> None:
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        ctrl.koko_emit_initial_dialogue_step(
            task_type, params,
            keyword_list=keyword_list, price_list=price_list, service_list=service_list,
        )

    @staticmethod
    def run_dispatch(ctrl: 'KokoBenchEpisodeController', task_type: str, params: dict) -> None:
        ctrl.koko_run_task_pipeline(task_type, params)

    @staticmethod
    def run_finalize(ctx: '_koko_ShoppingPipelineContext') -> None:
        if not ctx.koko_steps:
            ctx.koko_steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.koko_query, 1))
        KokoProxyRoundtripJournal.koko_attach_trace_to_first_step(ctx.koko_steps)
        koko_logger.info('run_pipeline: completed with %d steps', len(ctx.koko_steps))


class PlanningOps:

    @staticmethod
    def _koko_filter_distinct_nonempty_ids(ids: list) -> list[str]:
        return BestProductIdentityKit.unique_nonempty(ids)

    @staticmethod
    def _koko_flatten_listing_detail_text(detail: KokoCatalogListingRecord) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        SupportOps._koko_accumulate_attribute_tokens(tokens, exact_vals, detail.get('attributes') or {})
        SupportOps._koko_accumulate_variant_tokens(tokens, exact_vals, detail)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def _koko_service_tag_fit_adjustment(prod_svcs: set, required_svc: Any) -> float:
        delta = 0.0
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                delta += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        return delta

    @staticmethod
    def _koko_order_variants_by_query_overlap(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        return ranked_opts

    @staticmethod
    def _koko_sort_listings_by_batch_scores(candidates: list[KokoCatalogListingRecord], pid_to_score: dict[str, float]) -> list[tuple[KokoCatalogListingRecord, float]]:
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _koko_pick_listing_matching_judge_id(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                ValidationOps._koko_ground_reason_in_catalog_fields(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

    @staticmethod
    def _koko_select_best_listing_via_judge(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=KOKO_MODEL_HANDLE_FINAL_FALLBACK, *, max_candidates: int=10) -> dict | None:
        if TelemetryOps._koko_remaining_session_seconds() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        user_content = OutputOps._koko_compose_item_judge_user_message(query_text, slice_c, details, only_product_type)
        for m in DomainOps._koko_selection_model_chain():
            for attempt in range(1, KOKO_MODEL_RETRY_LIMIT + 1):
                result = _koko_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': KOKO_PROMPT_SINGLE_LISTING_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (result and result.get('choices')):
                    koko_logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = _koko_parse_model_json_payload(content)
                if not isinstance(parsed, dict):
                    koko_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
                    continue
                best_pid, reason, rel_score = ParsingOps._koko_parse_item_judge_payload(parsed)
                koko_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                if best_pid.lower() in KOKO_JUDGE_INVALID_PRODUCT_IDS:
                    koko_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
                    continue
                aligned = PlanningOps._koko_pick_listing_matching_judge_id(best_pid, slice_c, details, query_text, reason, rel_score)
                if aligned is not None:
                    return aligned
                koko_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, KOKO_MODEL_RETRY_LIMIT)
            koko_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, KOKO_MODEL_RETRY_LIMIT)
        koko_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
        if slice_c:
            fallback = max(slice_c, key=lambda p: ScoringOps._koko_lexical_relevance_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def _koko_flatten_listing_text_for_grounding(product: dict, detail: dict | None) -> str:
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
    def _koko_find_missing_reason_product_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = PlanningOps._koko_flatten_listing_text_for_grounding(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in KOKO_RANKING_STOPWORD_SET}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def _koko_select_best_with_consistency_check(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        if not candidates:
            return None
        cap_slice = candidates[:KOKO_LISTING_TASK_SHORTLIST_SIZE]
        first_pick = PlanningOps._koko_select_best_listing_via_judge(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=KOKO_LISTING_TASK_SHORTLIST_SIZE)
        if not first_pick or not KOKO_LISTING_ENABLE_SELF_CONSISTENCY:
            return first_pick
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        heur = sorted([(str(c.get('product_id', '') or '').strip(), ScoringOps._koko_blended_listing_match_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
        top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
        if top_gap >= KOKO_LISTING_SELF_CONSISTENCY_GAP:
            return first_pick
        second_pick = PlanningOps._koko_select_best_listing_via_judge(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=KOKO_LISTING_TASK_SHORTLIST_SIZE)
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
    def _koko_top_store_ids_by_listing_scores(spec_pairs: list[tuple[KokoCatalogListingRecord, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    @staticmethod
    def _koko_combined_order_rank_for_pair(specs: list[KokoParsedRequirementSpec], i: int, j: int) -> int:
        a = ParsingOps._koko_parse_order_rank_token(specs[i].get('order'))
        b = ParsingOps._koko_parse_order_rank_token(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def _koko_top_stores_for_two_requirements(spec_pairs: list[tuple[KokoCatalogListingRecord, float]], k: int) -> list[str]:
        return PlanningOps._koko_top_store_ids_by_listing_scores(spec_pairs, k)

    @staticmethod
    def _koko_merge_cross_requirement_pool_in_stores(spec: KokoParsedRequirementSpec, shop_ids: list[str], cap: int) -> list[KokoCatalogListingRecord]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[KokoCatalogListingRecord] = []
        for sid in shop_ids:
            batch = RetrievalOps._koko_search_requirement_within_store_page(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = RetrievalOps._koko_search_requirement_within_store_page(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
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
    def _koko_requirement_to_catalog_query_dict(product: dict, *, include_price: bool=True) -> dict[str, Any]:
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
            koko_logger.exception('_spec_to_api_params failed: %s', _pl2_guard_exc)
            raise
        finally:
            if koko_logger.isEnabledFor(logging.DEBUG):
                koko_logger.debug('pl2_fn_exit name=%s', '_spec_to_api_params')

    @staticmethod
    def _koko_merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def _koko_swap_pick_for_lower_price(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for sidx, pool in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = OutputOps._koko_build_scored_replacement_pairs(pool, floor_score)
            for alt_product, alt_score in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = ParsingOps._koko_parse_order_rank_token(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        best_score, _best_richness, best_idx, best_product = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def _koko_filter_pairs_meeting_floor(spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], floor: float) -> list[list[tuple[KokoCatalogListingRecord, float]]]:

        def _koko_filter_scored_pairs_by_floor_threshold(row: list[tuple[KokoCatalogListingRecord, float]]) -> list[tuple[KokoCatalogListingRecord, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
        return [_koko_filter_scored_pairs_by_floor_threshold(row) for row in spec_scored]

    @staticmethod
    def _koko_listing_matches_service_requirement(product: KokoCatalogListingRecord, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return required.issubset(offered)

    @staticmethod
    def _koko_select_store_via_model_judge(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[KokoCatalogListingRecord]]], specs: list[KokoParsedRequirementSpec], koko_query: str) -> tuple[str | None, dict[int, dict]]:

        def _koko_model_pick_for_store_requirement(shop_id: str, sidx: int, spec: KokoParsedRequirementSpec) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = RetrievalOps._koko_fetch_listing_details_cached(pids)
            chosen = DomainOps._koko_model_select_best_store_candidate(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=KOKO_MODEL_HANDLE_BACKUP_CHAT)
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
                picked = _koko_model_pick_for_store_requirement(shop_id, sidx, spec)
                if picked is None:
                    continue
                sc, payload = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        koko_logger.info('_choose_shop_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
        return (best_shop, best_chosen)

    @staticmethod
    def _koko_pick_listings_within_store(spec: KokoParsedRequirementSpec, shop_id: str, koko_query: str) -> KokoCatalogListingRecord | None:
        products = RetrievalOps._koko_search_catalog_for_requirement(spec, shop_id=shop_id)
        if not products:
            products = RetrievalOps._koko_search_catalog_for_requirement(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = RetrievalOps._koko_fetch_listing_details_cached(pids)
        search_q = spec.get('query') or spec.get('keywords') or koko_query
        best = DomainOps._koko_model_select_best_store_candidate(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=KOKO_MODEL_HANDLE_BACKUP_CHAT)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _koko_empty_store_scored_coverage_state(spec_scored_full: list[list[tuple[KokoCatalogListingRecord, float]]], score_floor: float) -> tuple[list[list[tuple[KokoCatalogListingRecord, float]]], dict[str, dict[int, list[KokoCatalogListingRecord]]]]:
        filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for p, _ in row] for row in filtered]
        return (filtered, SupportOps._koko_group_scored_listings_by_store(broad))

    @staticmethod
    def _koko_global_top_scored_listings(spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], global_max: float) -> dict[int, list[KokoCatalogListingRecord]]:
        top_by_spec: dict[int, list[KokoCatalogListingRecord]] = defaultdict(list)
        for sidx, scored in enumerate(spec_scored):
            for prod, sc in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def _koko_merge_search_hit_into_buffer(result: dict, unique: list[dict], seen: set[str]) -> None:
        try:
            for prod in (result or {}).get('result') or []:
                if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                    seen.add(pid)
                    unique.append(prod)
        except Exception as _pl2_guard_exc:
            koko_logger.exception('_absorb_search_hit failed: %s', _pl2_guard_exc)
            raise
        finally:
            if koko_logger.isEnabledFor(logging.DEBUG):
                koko_logger.debug('pl2_fn_exit name=%s', '_absorb_search_hit')

    @staticmethod
    def _koko_constraint_coverage_ratio(product: dict, detail: dict | None, constraints: dict) -> float:
        if not constraints:
            return 1.0
        matched = sum((1 for ck, cv in constraints.items() if SupportOps._koko_requirement_constraint_satisfied(ck, cv, product, detail)))
        return matched / max(len(constraints), 1)

    @staticmethod
    def _koko_pipeline_elapsed_seconds() -> float:
        if _koko_pipeline_monotonic_start <= 0:
            return 0.0
        return time.monotonic() - _koko_pipeline_monotonic_start

    @staticmethod
    def _koko_finalize_phase_within_deadline() -> bool:
        return PlanningOps._koko_pipeline_elapsed_seconds() < KOKO_LISTING_FINALIZE_MAX_ELAPSED_SECONDS

    @staticmethod
    def _koko_workflow_process_same_store_query(ctx, params: dict) -> _koko_SameStoreResolutionBundle | None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = _koko_normalize_coupon_payload(params.get('voucher'))
            ceiling = SupportOps._koko_coupon_discount_ceiling_amount(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = KOKO_DUAL_REQ_COLLECT_CAP
        think_analyze = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[KokoCatalogListingRecord]] = []
        search_calls: list = []
        for spec in specs:
            base_params = PlanningOps._koko_requirement_to_catalog_query_dict(spec)
            hits: list[KokoCatalogListingRecord] = []
            seen: set[str] = set()

            def _koko_absorb_search_rows_into_buffer(rows: list) -> None:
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
                response = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**base_params, 'page': pg})
                search_calls.append(response)
                _koko_absorb_search_rows_into_buffer(response.get('result') or [])
            if len(hits) < collect_cap:
                for probe in RetrievalOps._koko_extra_probe_queries_for_requirement(spec, base_params):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    probe_resp = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', probe)
                    search_calls.append(probe_resp)
                    _koko_absorb_search_rows_into_buffer(probe_resp.get('result') or [])
            if base_params.get('service') and len(hits) < 5:
                relaxed = {k: v for k, v in base_params.items() if k != 'service'}
                for pg in range(1, 2):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    rr = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**relaxed, 'page': pg})
                    search_calls.append(rr)
                    _koko_absorb_search_rows_into_buffer(rr.get('result') or [])
            all_results.append(hits)
        cand_ids_by_spec = [DomainOps._koko_product_ids_from_rows(rows) for rows in all_results]
        all_cand_ids = PlanningOps._koko_merge_unique_product_id_lists(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_shop_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {KOKO_STORE_LISTING_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_analyze, search_calls)
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_pool, [])
        think_scoring_plan = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'batch_scoring', 'score_threshold': KOKO_STORE_LISTING_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_shop_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {KOKO_STORE_LISTING_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {KOKO_STORE_CANDIDATE_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_resolve_anchor_product_strategy`.")
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]] = []
        spec_scored_full: list[list[tuple[KokoCatalogListingRecord, float]]] = []
        score_floor = KOKO_STORE_LISTING_SCORE_MIN
        for sidx, (spec, products) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.koko_query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = RetrievalOps._koko_fetch_listing_details_cached(pids)
            scored_pairs = ScoringOps._koko_score_store_listings_with_model(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
            koko_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
        filtered_results: list[list[KokoCatalogListingRecord]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = SupportOps._koko_group_scored_listings_by_store(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_shop_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {KOKO_STORE_CANDIDATE_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{KOKO_DUAL_REQ_TOP_STORE_COUNT} shops per spec, cross-spec pool ={KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_resolve_anchor_product_strategy`). `_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_route, [])
        if n_specs not in KOKO_SKIP_STORE_FULL_COVERAGE_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[KokoCatalogListingRecord] = []
            for sidx in range(n_specs):
                spec = specs[sidx]
                pool = [p for p in shop_coverage[shop_id].get(sidx) or [] if str(p.get('product_id', '')) not in used_ids]
                picked: KokoCatalogListingRecord | None = None
                if pool:
                    search_q = spec.get('query') or spec.get('keywords') or ctx.koko_query
                    pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
                    details = RetrievalOps._koko_fetch_listing_details_cached(pids)
                    llm_pick = DomainOps._koko_model_select_best_store_candidate(search_q, pool, details, only_product_type=bool(spec.get('only_product_type', False)), model=KOKO_MODEL_HANDLE_BACKUP_CHAT)
                    if llm_pick:
                        picked = llm_pick
                    else:
                        picked = max(pool, key=lambda p: ScoringOps._koko_blended_listing_match_score(p, search_q, details.get(str(p.get('product_id', ''))), spec))
                if picked:
                    pid = str(picked.get('product_id', ''))
                    if pid:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                _koko_session_score_multi_spec_shop(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [_koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_session_score_multi_spec_shop` narrates per-spec comparison; `_verify_selected_product` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return _koko_SameStoreResolutionBundle(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in KOKO_SKIP_STORE_FULL_COVERAGE_COUNTS and len(full_shops) > 1:
            preranked = ScoringOps._koko_rank_stores_by_heuristic_coverage(full_shops, shop_coverage, specs, ctx.koko_query)
            top_pool = preranked[:KOKO_STORE_CANDIDATE_TOP_N]
            shop_id, chosen = PlanningOps._koko_select_store_via_model_judge(top_pool, shop_coverage, specs, ctx.koko_query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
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
                _koko_session_score_multi_spec_shop(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [_koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), KOKO_STORE_CANDIDATE_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={KOKO_STORE_CANDIDATE_TOP_N}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_session_score_multi_spec_shop` narrates the per-spec comparison; `_verify_selected_product` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return _koko_SameStoreResolutionBundle(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = PlanningOps._koko_filter_pairs_meeting_floor(spec_scored, KOKO_DUAL_REQ_SCORE_FLOOR)
            if n_specs == 2:
                pair_res = _koko_session_resolve_bidirectional_two_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = ParsingOps._koko_classify_empty_store_anchor_case(spec_scored_case_c, specs)
                koko_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
                if c_mode == 1:
                    triple_res = _koko_session_resolve_three_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        koko_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
        resolved_pids, case_c_ctx = TelemetryOps._koko_resolve_anchor_listing_strategy(specs, spec_scored, shop_coverage, ctx.koko_query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.koko_query.lower()
            empty_cap = KOKO_EMPTY_STORE_ANCHOR_CAP_COUPON if is_sv else KOKO_EMPTY_STORE_ANCHOR_CAP
            empty_pids, empty_ctx = TelemetryOps._koko_resolve_fallback_anchor_in_empty_store(specs, spec_scored_full, ctx.koko_query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
                koko_logger.info('_process_shop_query: agent_empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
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
            think_case_c = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            OutputOps._koko_append_dialogue_step_to_context(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            _koko_session_score_multi_spec_shop(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [_koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_resolve_anchor_product_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return _koko_SameStoreResolutionBundle(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        fail_note = f'Could not find a single shop carrying all {n_specs} required products.'
        if is_shop_voucher:
            fail_note += ' Same-shop voucher constraints fail closed instead of returning mixed-shop products.'
        end_fail = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': KOKO_PLACEHOLDER_PRODUCT_ID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': fail_note}, fallback=f'Shop task failed: after retrieval, `_shop_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_resolve_anchor_product_strategy`, no seller covers every spec. Mixed-shop top picks are not recommended because they violate the same-shop requirement. Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=end_fail)
        return None

    @staticmethod
    def _koko_workflow_run_same_store_task(ctx, params: dict) -> None:
        result = PlanningOps._koko_workflow_process_same_store_query(ctx, params)
        if result:
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'success', think=result.think)

    @staticmethod
    def _koko_sort_rows_by_blended_score(rows: list, koko_query: str, spec: dict | None) -> list:
        try:
            return sorted(rows, key=lambda p: ScoringOps._koko_blended_listing_match_score(p, koko_query, parsed_spec=spec), reverse=True)
        except Exception:
            return rows

    @staticmethod
    def _koko_pad_reciprocal_spec_score_lists(spec_scored: list) -> list:
        if len(spec_scored) < 2:
            return list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        if len(spec_scored) > 2:
            return list(spec_scored[:2])
        return list(spec_scored)

    @staticmethod
    def _koko_reciprocal_fallback_pick_from_pool(pool: list, score_map: dict[str, float]) -> dict:
        return ScoringOps._koko_fallback_highest_score_from_map(pool, score_map)

    @staticmethod
    def _koko_pad_triad_spec_score_lists(spec_scored: list) -> list:
        if len(spec_scored) < 3:
            return list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        if len(spec_scored) > 3:
            return list(spec_scored[:3])
        return list(spec_scored)

    @staticmethod
    def _koko_triad_pick_per_requirement(specs: list[KokoParsedRequirementSpec], score_maps: list[dict[str, float]], active: list[list[str]], ctx) -> tuple[list[KokoCatalogListingRecord | None], list[float]]:
        picks: list[KokoCatalogListingRecord | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = SupportOps._koko_triad_filtered_union_for_target(active, t, specs)
            if not shops_t:
                return (picks, rels)
            pool = RetrievalOps._koko_collect_cross_requirement_pool_per_store(specs[t], shops_t, total_cap=KOKO_TRIAD_REQ_POOL_CAP, per_shop=KOKO_TRIAD_REQ_PER_STORE_LIMIT)
            if not pool:
                return (picks, rels)
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.koko_query
            pids = [DomainOps._koko_row_product_id(p) for p in pool if p.get('product_id')]
            details = RetrievalOps._koko_fetch_listing_details_cached(pids)
            mc = min(KOKO_TRIAD_REQ_POOL_CAP, len(pool))
            pick = PlanningOps._koko_select_best_listing_via_judge(sq, pool, details, only_product_type=ValidationOps._koko_requirement_is_type_only(specs[t]), max_candidates=mc)
            sm = score_maps[t]
            if pick is None:
                pick = ScoringOps._koko_fallback_highest_score_from_map(pool, sm)
            picks[t] = pick
            rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
        return (picks, rels)

    @staticmethod
    def _koko_triad_finalize_store_selection(ctx, p_out: list[KokoCatalogListingRecord], shop_id: str, note: str, fb: str, specs: list[KokoParsedRequirementSpec], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> _koko_SameStoreResolutionBundle | None:
        rp = [DomainOps._koko_row_product_id(p_out[i]) for i in range(3)]
        if not all(rp):
            return None
        enriched = TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        _koko_workflow_weigh_multi_leaders(ctx, leaders, pools, specs)
        cc = OutputOps._koko_build_requirement_constraint_checks(specs, enriched)
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, step_data, fallback=fb)
        OutputOps._koko_append_dialogue_step_to_context(ctx, think, [])
        return _koko_SameStoreResolutionBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def _koko_coupon_swap_optimization_loop(products: list[dict], pools: list[dict], picks_list: list[dict], chosen_total: float, allowed_total: float) -> tuple[float, int]:
        swap_notes = 0
        for _ in range(KOKO_BUDGET_SWAP_ITERATION_LIMIT):
            if chosen_total <= allowed_total + KOKO_COUPON_PRICE_TOLERANCE:
                break
            swap = PlanningOps._koko_swap_pick_for_lower_price(products, pools, picks_list, KOKO_COUPON_SCORE_FLOOR, KOKO_MIN_SWAP_SCORE_DELTA)
            if swap is None:
                break
            sidx, new_p, new_s = swap
            new_p = dict(new_p)
            new_p['_llm_relevance_score'] = float(new_s)
            old_price = DomainOps._koko_row_listing_price(picks_list[sidx])
            new_price = DomainOps._koko_row_listing_price(new_p)
            picks_list[sidx] = new_p
            chosen_total += new_price - old_price
            swap_notes += 1
        return (chosen_total, swap_notes)

    @staticmethod
    def _koko_workflow_run_same_store_coupon_task(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            PlanningOps._koko_workflow_run_coupon_task(ctx, params)
            return
        voucher = _koko_normalize_coupon_dict(params.get('voucher'))
        allowed_total = SupportOps._koko_coupon_discount_ceiling_amount(voucher)
        if not allowed_total or allowed_total <= 0:
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = PlanningOps._koko_workflow_process_same_store_query(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((DomainOps._koko_row_listing_price(x) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + KOKO_COUPON_PRICE_TOLERANCE)
        _window_status = TelemetryOps._koko_store_coupon_window_status(within_ok, cart_total, threshold)
        think_window_check = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={KOKO_COUPON_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + KOKO_COUPON_PRICE_TOLERANCE else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_window_check, [])
        if cart_total <= allowed_total + KOKO_COUPON_PRICE_TOLERANCE:
            if within_ok:
                audit = BestVoucherMathEngine.audit_coupon_post_discount([DomainOps._koko_row_listing_price(x) for x in leaders], voucher)
                if audit.get('voucher_applied') and audit.get('within_budget'):
                    PlanningOps._koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'success', think=result.think)
                else:
                    end_soft = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'voucher_audit': audit, 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': 'Same-shop cart passed the pre-discount window but failed the post-discount voucher audit.', 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher audit failed after same-shop picks: cart total {cart_total:.2f}; post-discount audit={audit}. Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                    PlanningOps._koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'failure', think=end_soft)
            else:
                below_thr = cart_total < threshold
                end_soft = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                PlanningOps._koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {KOKO_COUPON_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        OutputOps._koko_append_dialogue_step_to_context(ctx, over_note, [])
        minima, maxima, probe_calls = RetrievalOps._koko_probe_price_edges_within_store(products, allowed_total, result.shop_id)
        probe_pids = RetrievalOps._koko_collect_ids_from_search_results(probe_calls)
        koko_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
        pools, pool_calls = OutputOps._koko_build_coupon_margin_candidate_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.koko_query, KOKO_COUPON_SCORE_FLOOR, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        OutputOps._koko_workflow_emit_coupon_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

    @staticmethod
    def _koko_coupon_initial_max_cart_scan(products: list[dict], allowed_total: float) -> tuple[list[float], list]:
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = PlanningOps._koko_requirement_to_catalog_query_dict(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        return (max_prices, scan_calls)

    @staticmethod
    def _koko_coupon_greedy_finalize_selection(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, picked_products: list[KokoCatalogListingRecord], picked_orig_idx: list[int], picked_pools: list[list], budget_calls: list) -> None:
        pid_by_spec = {orig_idx: DomainOps._koko_row_product_id(picked_products[pos]) for pos, orig_idx in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: DomainOps._koko_row_listing_price(picked_products[pos]) for pos, orig_idx in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for pos, orig_idx in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        _koko_workflow_weigh_multi_leaders(ctx, leaders_v, pools_v, products)
        cc = OutputOps._koko_build_requirement_constraint_checks(products, enriched)
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_done, fallback=fb_done)
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_done, budget_calls)
        audit = BestVoucherMathEngine.audit_coupon_post_discount([price_by_spec[sidx] for sidx in range(n_specs)], voucher)
        threshold = float(voucher.get('threshold', 0) or 0)
        within_window = bool(threshold <= total_price <= allowed_total + KOKO_COUPON_PRICE_TOLERANCE and audit.get('voucher_applied') and audit.get('within_budget'))
        if not within_window:
            fail_think = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(ordered_pids), 'status': 'failure', 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'voucher_audit': audit, 'note': 'Greedy voucher cart failed the final post-discount budget audit.'}, fallback=f'Voucher greedy-fill failed final audit: pre-discount total={total_price:.2f}, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, audit={audit}. Returning failure with selected IDs={ordered_pids}.', force=True)
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, ordered_pids, 'failure', think=fail_think)
            return
        PlanningOps._koko_finalize_recommendation_and_terminate(ctx, ordered_pids, 'success')

    @staticmethod
    def _koko_workflow_run_coupon_task(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in voucher query.')
            return
        voucher = _koko_normalize_coupon_dict(params.get('voucher'))
        allowed_total = SupportOps._koko_coupon_discount_ceiling_amount(voucher)
        if not allowed_total or allowed_total <= 0:
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            PlanningOps._koko_workflow_run_two_spec_coupon_task(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        max_prices, scan_calls = PlanningOps._koko_coupon_initial_max_cart_scan(products, allowed_total)
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_analyze, scan_calls)
        koko_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        koko_logger.info('_run_voucher: initial processing order=%s', remaining)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
        think_priority = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_priority, [])
        budget_calls: list = []
        threshold = float(voucher.get('threshold', 0) or 0)
        SupportOps._koko_coupon_greedy_selection_loop(ctx, products, voucher, n_specs, allowed_total, remaining, budget_calls, threshold)

    @staticmethod
    def _koko_two_spec_price_bands_for_index(spec_idx: int, products: Sequence[dict], minima: Sequence[float], maxima: Sequence[float], threshold: float, allowed_total: float) -> tuple[tuple[float, float] | None, tuple[float, float] | None, int]:
        other = 1 - spec_idx
        spec = products[spec_idx]
        band_a = ParsingOps._koko_normalize_two_spec_price_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = ParsingOps._koko_normalize_two_spec_price_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        return (band_a, band_b, other)

    @staticmethod
    def _koko_two_spec_collect_ranked_candidates(ctx, products: list[dict], sidx: int, minima: list[float], maxima: list[float], threshold: float, allowed_total: float, search_calls: list) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        band_a, band_b, other = PlanningOps._koko_two_spec_price_bands_for_index(sidx, products, minima, maxima, threshold, allowed_total)
        spec = products[sidx]
        koko_logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = RetrievalOps._koko_fetch_listings_in_price_band(spec, lo, hi, limit=KOKO_TWO_SPEC_PAIR_FETCH_LIMIT)
            search_calls.extend(calls)
            koko_logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = DomainOps._koko_row_product_id(row)
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        koko_logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
        koko_logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [DomainOps._koko_row_product_id(x) for x in merged])
        q = spec.get('query') or spec.get('keywords') or ctx.koko_query
        pids = [DomainOps._koko_row_product_id(x) for x in merged if x.get('product_id')]
        details = RetrievalOps._koko_fetch_listing_details_cached(pids)
        scored = ScoringOps._koko_batch_score_listings_with_models(q, merged, details, only_product_type=ValidationOps._koko_requirement_is_type_only(spec))
        koko_logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
        ranked_rows = ScoringOps._koko_rank_feasible_candidate_rows(scored)
        top_pid = DomainOps._koko_row_product_id(ranked_rows[0]) if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        koko_logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
        koko_logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': DomainOps._koko_row_product_id(r), 'price': DomainOps._koko_row_listing_price(r), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', KOKO_ORDER_RANK_SENTINEL_INT))} for r in ranked_rows[:10]])
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})

    @staticmethod
    def _koko_assemble_dual_req_pair_rows(ranked_a: list, ranked_b: list, allowed_total: float) -> list[dict[str, Any]]:
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:KOKO_TWO_SPEC_TOP_PARTNER_N]:
            b = SupportOps._koko_best_partner_under_total(a, ranked_b, allowed_total)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:KOKO_TWO_SPEC_TOP_PARTNER_N]:
            a = SupportOps._koko_best_partner_under_total(b, ranked_a, allowed_total)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        return pair_rows

    @staticmethod
    def _koko_two_spec_pair_sort_key_factory(prio_spec: int, other_spec: int):

        def _koko_two_spec_pair_sort_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = DomainOps._koko_row_model_score(a) + DomainOps._koko_row_model_score(b)
            score_prio = DomainOps._koko_row_model_score(a if prio_spec == 0 else b)
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', KOKO_ORDER_RANK_SENTINEL_INT))
            score_other = DomainOps._koko_row_model_score(a if other_spec == 0 else b)
            rank_other = int((a if other_spec == 0 else b).get('_rank', KOKO_ORDER_RANK_SENTINEL_INT))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        return _koko_two_spec_pair_sort_key

    @staticmethod
    def _koko_two_spec_pair_selection_method(chosen: list, ranked_a: list, ranked_b: list) -> str:
        pair_sum_chosen = DomainOps._koko_row_listing_price(chosen[0]) + DomainOps._koko_row_listing_price(chosen[1])
        pair_sum_top = DomainOps._koko_row_listing_price(ranked_a[0]) + DomainOps._koko_row_listing_price(ranked_b[0])
        matches_top = DomainOps._koko_row_product_id(chosen[0]) == DomainOps._koko_row_product_id(ranked_a[0]) and DomainOps._koko_row_product_id(chosen[1]) == DomainOps._koko_row_product_id(ranked_b[0])
        if pair_sum_chosen <= pair_sum_top + 0.001 and matches_top:
            return 'top-pair direct'
        return 'partner-search fallback'

    @staticmethod
    def _koko_workflow_run_two_spec_coupon_task(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if len(products) != 2:
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        koko_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
        think_two_spec_plan = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_two_spec_plan, [])
        minima, maxima, probe_calls = RetrievalOps._koko_probe_price_band_boundary_hits(products, allowed_total)
        koko_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
        search_calls: list = list(probe_calls)
        think_probe = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_probe, probe_calls)
        ranked_a, meta_a = PlanningOps._koko_two_spec_collect_ranked_candidates(ctx, products, 0, minima, maxima, threshold, allowed_total, search_calls)
        ranked_b, meta_b = PlanningOps._koko_two_spec_collect_ranked_candidates(ctx, products, 1, minima, maxima, threshold, allowed_total, search_calls)
        koko_logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
        top_a_preview = [SupportOps._koko_row_preview_for_ranking(r) for r in ranked_a[:3]]
        top_b_preview = [SupportOps._koko_row_preview_for_ranking(r) for r in ranked_b[:3]]
        think_candidates = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = DomainOps._koko_row_product_id(ranked_a[0]) if ranked_a else None
            top_b_pid = DomainOps._koko_row_product_id(ranked_b[0]) if ranked_b else None
            fail = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            OutputOps._koko_append_dialogue_step_to_context(ctx, fail, search_calls)
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (ScoringOps._koko_requirement_richness_rank_value(products[i]), i))
        other_spec = 1 - prio_spec
        top_a, top_b = (ranked_a[0], ranked_b[0])
        pa = DomainOps._koko_row_listing_price(top_a)
        pb = DomainOps._koko_row_listing_price(top_b)
        koko_logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', DomainOps._koko_row_product_id(top_a), DomainOps._koko_row_product_id(top_b), pa + pb, allowed_total)
        if pa + pb <= allowed_total + KOKO_COUPON_PRICE_TOLERANCE:
            chosen = [top_a, top_b]
            koko_logger.info('_run_two_spec_voucher: accepted top pair directly')
        else:
            pair_rows = PlanningOps._koko_assemble_dual_req_pair_rows(ranked_a, ranked_b, allowed_total)
            koko_logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
            pairs = ParsingOps._koko_dedupe_ranked_pair_rows(pair_rows)
            koko_logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
            if not pairs:
                top_a_pid = DomainOps._koko_row_product_id(ranked_a[0]) if ranked_a else 'none'
                top_b_pid = DomainOps._koko_row_product_id(ranked_b[0]) if ranked_b else 'none'
                top_a_price = DomainOps._koko_row_listing_price(ranked_a[0]) if ranked_a else 0.0
                top_b_price = DomainOps._koko_row_listing_price(ranked_b[0]) if ranked_b else 0.0
                fail = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                OutputOps._koko_append_dialogue_step_to_context(ctx, fail, search_calls)
                PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=fail)
                return
            koko_logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)
            pair_key = PlanningOps._koko_two_spec_pair_sort_key_factory(prio_spec, other_spec)
            pairs.sort(key=pair_key, reverse=True)
            chosen = [pairs[0]['a'], pairs[0]['b']]
            koko_logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', DomainOps._koko_row_product_id(chosen[0]), DomainOps._koko_row_product_id(chosen[1]))
        pair_method = PlanningOps._koko_two_spec_pair_selection_method(chosen, ranked_a, ranked_b)
        pair_sum = DomainOps._koko_row_listing_price(chosen[0]) + DomainOps._koko_row_listing_price(chosen[1])
        sc_a = DomainOps._koko_row_model_score(chosen[0])
        sc_b = DomainOps._koko_row_model_score(chosen[1])
        think_pair_sel = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'pair_selection', 'method': pair_method, 'chosen_spec0': {'product_id': DomainOps._koko_row_product_id(chosen[0]), 'price': chosen[0].get('price'), 'llm_score': round(sc_a, 1)}, 'chosen_spec1': {'product_id': DomainOps._koko_row_product_id(chosen[1]), 'price': chosen[1].get('price'), 'llm_score': round(sc_b, 1)}, 'pair_price_sum': round(pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={DomainOps._koko_row_product_id(chosen[0])} @ ?{chosen[0].get('price')} (LLM score={sc_a:.1f}), spec[1] pid={DomainOps._koko_row_product_id(chosen[1])} @ ?{chosen[1].get('price')} (LLM score={sc_b:.1f}). Combined pre-discount total = {pair_sum:.2f}.")
        OutputOps._koko_append_dialogue_step_to_context(ctx, think_pair_sel, [])
        ordered_pids = [DomainOps._koko_row_product_id(chosen[0]), DomainOps._koko_row_product_id(chosen[1])]
        if not ordered_pids[0] or not ordered_pids[1]:
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure')
            return
        total_price = DomainOps._koko_row_listing_price(chosen[0]) + DomainOps._koko_row_listing_price(chosen[1])
        koko_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
        audit = BestVoucherMathEngine.audit_coupon_post_discount([DomainOps._koko_row_listing_price(chosen[0]), DomainOps._koko_row_listing_price(chosen[1])], voucher)
        within_window = bool(threshold <= total_price <= allowed_total + KOKO_COUPON_PRICE_TOLERANCE and audit.get('voucher_applied') and audit.get('within_budget'))
        done = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'selected_products': TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'voucher_audit': audit, 'within_voucher_window': within_window, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        OutputOps._koko_append_dialogue_step_to_context(ctx, done, search_calls)
        if not within_window:
            fail = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(ordered_pids), 'status': 'failure', 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'voucher_audit': audit, 'note': 'Selected pair failed final post-discount voucher audit.'}, fallback=f'Two-spec voucher failed final audit: selected pair total={total_price:.2f}, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, audit={audit}. Returning failure with pair IDs={ordered_pids}.', force=True)
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, ordered_pids, 'failure', think=fail)
            return
        PlanningOps._koko_finalize_recommendation_and_terminate(ctx, ordered_pids, 'success')

    @staticmethod
    def _koko_run_fast_accept_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        hyde_q = RetrievalOps._koko_hyde_seller_vocabulary_query(spec)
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
        rv = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', verify_params)
        PlanningOps._koko_merge_search_hit_into_buffer(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        OutputOps._koko_emit_listing_task_dialogue_step(ctx, think_v, [rv])
        koko_logger.info('_run_probe: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))

    @staticmethod
    def _koko_apply_constraint_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = PlanningOps._koko_constraint_coverage_ratio(best, _koko_listing_detail_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for cand, sc in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = PlanningOps._koko_constraint_coverage_ratio(cand, _koko_listing_detail_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                koko_logger.info('_coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
                return challenger[0]
        return best

    @staticmethod
    def _koko_run_single_listing_task(ctx, params: dict) -> None:
        try:
            specs = params.get('products', [{}])
            spec = specs[0] if specs else {}
            api_p = PlanningOps._koko_requirement_to_catalog_query_dict(spec)
            constraints = spec.get('constraints') or {}
            unique: list[dict] = []
            seen: set[str] = set()
            scored_candidates: list[tuple[dict, float]] | None = None
            koko_logger.info('_run_product: start (agent_3-style) query=%r api_p=%r constraints=%r', ctx.koko_query, api_p, constraints)
            phase1_calls: list = []
            r1 = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**api_p, 'page': 1})
            phase1_calls.append(r1)
            PlanningOps._koko_merge_search_hit_into_buffer(r1, unique, seen)
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
            think_search = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
            OutputOps._koko_emit_listing_task_dialogue_step(ctx, think_search, phase1_calls)
            best = ScoringOps._koko_judge_or_heuristic_pick_from_pool(ctx.koko_query, unique, spec)
            jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
            fast_accept = bool(best) and jscore >= KOKO_PROBE_FAST_ACCEPT_THRESHOLD
            koko_logger.debug('_run_product: initial_pick pid=%s jscore=%.2f fast_accept=%s', str(best.get('product_id', '') or '') if best else None, float(jscore), bool(fast_accept))
            if fast_accept and RetrievalOps._koko_probe_phase_within_deadline():
                PlanningOps._koko_run_fast_accept_probe(ctx, spec, api_p, best, jscore, unique, seen)
            if not fast_accept and (not best or jscore <= KOKO_JUDGE_LOW_SCORE_THRESHOLD):
                phase2_calls: list = []
                probes_allowed = RetrievalOps._koko_probe_phase_within_deadline()
                if probes_allowed:
                    r2 = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**api_p, 'page': 2})
                    phase2_calls.append(r2)
                    PlanningOps._koko_merge_search_hit_into_buffer(r2, unique, seen)
                    if api_p.get('service'):
                        relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                        rr = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**relaxed, 'page': 1})
                        phase2_calls.append(rr)
                        PlanningOps._koko_merge_search_hit_into_buffer(rr, unique, seen)
                    q_raw = (api_p.get('q') or '').replace(' only', '').strip()
                    words = q_raw.split()
                    if len(words) > 2:
                        rs = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                        phase2_calls.append(rs)
                        PlanningOps._koko_merge_search_hit_into_buffer(rs, unique, seen)
                    if len(unique) < 10:
                        hyde_q = RetrievalOps._koko_hyde_seller_vocabulary_query(spec)
                        api_q_norm = (api_p.get('q') or '').lower()
                        if hyde_q and hyde_q != api_q_norm:
                            hyde_params: dict = {'q': hyde_q, 'page': 1}
                            if api_p.get('price'):
                                hyde_params['price'] = api_p['price']
                            rh = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', hyde_params)
                            phase2_calls.append(rh)
                            PlanningOps._koko_merge_search_hit_into_buffer(rh, unique, seen)
                note_bits: list[str] = []
                if best is not None:
                    note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {KOKO_JUDGE_LOW_SCORE_THRESHOLD})')
                else:
                    note_bits.append('page 1 returned no usable pick')
                note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
                if not probes_allowed:
                    note_bits.append(f'broadening was skipped because the session clock passed {KOKO_LISTING_PROBE_MAX_ELAPSED_SECONDS:.0f}s elapsed')
                fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
                think_broaden = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
                OutputOps._koko_emit_listing_task_dialogue_step(ctx, think_broaden, phase2_calls)
                constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
                cap_slice = unique[:KOKO_LISTING_BATCH_SCORE_CAP]
                if unique and constraints_meaningful and PlanningOps._koko_finalize_phase_within_deadline():
                    cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
                    RetrievalOps._koko_fetch_listing_details_cached(cand_pids)
                    scored_candidates = ScoringOps._koko_batch_score_listings_with_models(str(spec.get('query') or spec.get('keywords') or ctx.koko_query), cap_slice, _koko_listing_detail_cache, only_product_type=bool(spec.get('only_product_type', False)))
                    koko_logger.info('_run_product: batch_scored %d candidates', len(scored_candidates or []))
                best = ScoringOps._koko_judge_or_heuristic_pick_from_pool(ctx.koko_query, unique, spec)
            best = PlanningOps._koko_apply_constraint_coverage_gate(spec, best, scored_candidates)
            if not best:
                koko_logger.info('_run_product: no_selection')
                PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='No suitable product matched the constraints.')
                return
            pid = str(best.get('product_id', '') or '')
            koko_logger.info('_run_product: selected pid=%s price=%r title_prefix=%r', pid, best.get('price'), str(best.get('title', '') or '')[:120])
            constraint_check = _koko_audit_listing_selection(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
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
                _, hi = _koko_partition_legacy_price_text(str(spec.get('price_range') or ''))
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
                OutputOps._koko_emit_listing_task_dialogue_step(ctx, think_compare, [])
            cc_note = ''
            if constraint_check:
                matched_kw = constraint_check.get('keywords_matched') or []
                missing_kw = constraint_check.get('keywords_missing') or []
                price_note = constraint_check.get('price_note') or ''
                overall = constraint_check.get('overall_note') or ''
                cc_note = f' Keyword check: matched={matched_kw}' + (f', missing={missing_kw}' if missing_kw else ', no missing keywords') + f'. Price check: {price_note}. Overall: {overall}.'
            fb_pick = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}. ' if llm_reason else 'Chosen by heuristic ranking. ') + cc_note
            detail = _koko_listing_detail_cache.get(pid, {})
            think_sel = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}, fallback=fb_pick)
            PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
        except Exception as _pl2_guard_exc:
            koko_logger.exception('_run_product failed: %s', _pl2_guard_exc)
            raise
        finally:
            if koko_logger.isEnabledFor(logging.DEBUG):
                koko_logger.debug('pl2_fn_exit name=%s', '_run_product')

    @staticmethod
    def run(ctx: '_koko_ShoppingPipelineContext', problem_data: dict) -> list[dict]:
        ctrl = KokoBenchEpisodeController(ctx)
        ctrl.koko_reset_runtime_environment()
        ctrl.koko_clear_dialogue_tape()
        ctrl.koko_load_problem_query(problem_data)
        try:
            task_type, params = ctrl.koko_classify_task_and_extract_params()
            koko_logger.info('run_pipeline -> params: %s', params)
            BestPipelinePhaseRouter.run_bootstrap(ctrl, task_type, params)
            BestPipelinePhaseRouter.run_dispatch(ctrl, task_type, params)
        except Exception:
            koko_logger.error('run_pipeline: unhandled exception', exc_info=True)
            try:
                PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure')
            except Exception:
                ctx.koko_steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.koko_query, len(ctx.koko_steps) + 1))
        BestPipelinePhaseRouter.run_finalize(ctx)
        return ctx.koko_steps


    @staticmethod
    def _koko_finalize_recommendation_and_terminate(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = OutputOps._koko_format_product_id_csv(product_ids)
        qprev = str(getattr(ctx, 'koko_query', '') or '')[:240]
        koko_logger.info('_finalize_recommendation_and_terminate: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
        rec = TelemetryOps._koko_dispatch_catalog_or_session_tool('recommend_product', {'product_ids': fmt_ids})
        term = TelemetryOps._koko_dispatch_catalog_or_session_tool('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, narrate_ctx, fallback=fb, force=True)
        OutputOps._koko_append_dialogue_step_to_context(ctx, think, [rec, term], 'Done.')

class RetrievalOps:

    @staticmethod
    def _koko_sleep_catalog_inter_call_gap() -> None:
        global _koko_last_catalog_call_timestamp
        elapsed_since_last = time.monotonic() - _koko_last_catalog_call_timestamp
        if elapsed_since_last < KOKO_CATALOG_INTER_CALL_GAP_SECONDS:
            time.sleep(KOKO_CATALOG_INTER_CALL_GAP_SECONDS - elapsed_since_last)

    @staticmethod
    def _koko_fetch_listing_details_cached(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in _koko_listing_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            detail_call = TelemetryOps._koko_dispatch_catalog_or_session_tool('view_product_information', {'product_ids': ','.join(chunk)})
            api_result = detail_call.get('result') if isinstance(detail_call, dict) else detail_call
            if isinstance(api_result, list):
                for item in api_result:
                    _koko_listing_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: _koko_listing_detail_cache[pid] for pid in product_ids if pid in _koko_listing_detail_cache}

    @staticmethod
    def _koko_ranking_query_token_set(query_text: str) -> set[str]:
        return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in KOKO_RANKING_STOPWORD_SET}

    @staticmethod
    def _koko_requirement_search_keywords(spec: KokoParsedRequirementSpec) -> str:
        return spec.get('q') or spec.get('keywords') or KOKO_FALLBACK_SEARCH_QUERY

    @staticmethod
    def _koko_search_catalog_for_requirement(spec: KokoParsedRequirementSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[KokoCatalogListingRecord]:
        price_filter = DomainOps._koko_requirement_price_range_string(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = RetrievalOps._koko_requirement_search_keywords(spec)
        return [row for pg in (1, 2) for row in TelemetryOps._koko_execute_catalog_search_query(OutputOps._koko_compose_catalog_search_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def _koko_search_requirement_within_store_page(spec: KokoParsedRequirementSpec, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[KokoCatalogListingRecord]:
        search_params = OutputOps._koko_compose_catalog_search_params(RetrievalOps._koko_requirement_search_keywords(spec), page=page, shop_id=str(shop_id), price=DomainOps._koko_requirement_price_range_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = TelemetryOps._koko_execute_catalog_search_query(search_params)
        deduped = ParsingOps._koko_dedupe_listings_by_product_id(batch or [])
        return deduped[:limit]

    @staticmethod
    def _koko_collect_cross_requirement_pool_per_store(spec: KokoParsedRequirementSpec, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[KokoCatalogListingRecord]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[KokoCatalogListingRecord] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = RetrievalOps._koko_search_requirement_within_store_page(spec, sid, page=1, limit=limit)
            if not batch:
                batch = RetrievalOps._koko_search_requirement_within_store_page(spec, sid, page=1, limit=limit, omit_service_from_api=True)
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
    def _koko_collect_ids_from_search_results(find_results: list[dict]) -> list[str]:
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
    def _koko_probe_price_band_boundary_hits(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return RetrievalOps._koko_probe_price_edges_for_requirement(products, allowed_total, shop_id=None)

    @staticmethod
    def _koko_probe_price_edges_for_requirement(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = PlanningOps._koko_requirement_to_catalog_query_dict(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                response = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def _koko_probe_price_edges_within_store(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return RetrievalOps._koko_probe_price_edges_for_requirement(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def _koko_fetch_listings_in_price_band(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return RetrievalOps._koko_fetch_price_band_hits_core(spec, floor, ceiling, limit=limit, shop_id=None)

    @staticmethod
    def _koko_fetch_store_price_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return RetrievalOps._koko_fetch_price_band_hits_core(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    @staticmethod
    def _koko_fetch_price_band_hits_core(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = PlanningOps._koko_requirement_to_catalog_query_dict(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**qp, 'page': pg})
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
    def _koko_relaxed_in_store_search(spec: KokoParsedRequirementSpec, shop_id: str, koko_query: str) -> KokoCatalogListingRecord | None:
        products = RetrievalOps._koko_search_catalog_for_requirement(spec, shop_id=shop_id)
        if not products:
            products = RetrievalOps._koko_search_catalog_for_requirement(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = RetrievalOps._koko_search_catalog_for_requirement(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = RetrievalOps._koko_fetch_listing_details_cached(pids)
        search_q = spec.get('query') or spec.get('keywords') or koko_query
        best = DomainOps._koko_model_select_best_store_candidate(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=KOKO_MODEL_HANDLE_BACKUP_CHAT)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _koko_hyde_seller_vocabulary_query(spec: dict) -> str | None:
        try:
            title = str(spec.get('hypothetical_title') or '').strip()
            if not title:
                return None
            uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in KOKO_EXTRACTION_STOPWORD_SET and w not in KOKO_RANKING_STOPWORD_SET and (len(w) > 1) and (not w.isdigit()))))
            return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
        except Exception as _pl2_guard_exc:
            koko_logger.exception('_build_hyde_query failed: %s', _pl2_guard_exc)
            raise
        finally:
            if koko_logger.isEnabledFor(logging.DEBUG):
                koko_logger.debug('pl2_fn_exit name=%s', '_build_hyde_query')

    @staticmethod
    def _koko_probe_phase_within_deadline() -> bool:
        return PlanningOps._koko_pipeline_elapsed_seconds() < KOKO_LISTING_PROBE_MAX_ELAPSED_SECONDS

    @staticmethod
    def _koko_extra_probe_queries_for_requirement(spec: dict, api_p: dict) -> list[dict[str, Any]]:
        probes: list[dict[str, Any]] = []
        base: dict[str, Any] = {}
        if api_p.get('price'):
            base['price'] = api_p['price']
        if api_p.get('service'):
            base['service'] = api_p['service']
        hyde = RetrievalOps._koko_hyde_seller_vocabulary_query(spec)
        api_q_norm = (api_p.get('q') or '').lower()
        if hyde and hyde != api_q_norm:
            probes.append({'q': hyde, 'page': 1, **base})
        ht_q = OutputOps._koko_hyde_title_as_search_query(spec)
        if ht_q and ht_q.lower() not in {api_q_norm, (hyde or '').lower()}:
            probes.append({'q': ht_q, 'page': 1, **base})
        rare = SupportOps._koko_distinctive_tokens_from_requirement(spec)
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
    def _koko_collect_product_ids_from_rows(rows: Sequence[Any]) -> list[str]:
        return [pid for pid in (DomainOps._koko_row_product_id(r) for r in rows) if pid]

    @staticmethod
    def _koko_reciprocal_search_store_pool(anchor_spec: KokoParsedRequirementSpec, shop_win: str, voucher_budget: tuple[float, float] | None, pick_other: dict) -> list[KokoCatalogListingRecord]:
        if voucher_budget is not None:
            _, v_allow = voucher_budget
            ap_first = DomainOps._koko_listing_price_as_float(pick_other)
            if ap_first is None:
                return []
            cap_hi = v_allow - ap_first
            iw = OutputOps._koko_clip_requirement_price_to_budget(anchor_spec, cap_hi)
            if iw is None:
                return []
            lo, hi = iw
            price_str = OutputOps._koko_format_price_bounds_for_search(lo, hi)
            pool_anchor = RetrievalOps._koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, price_override=price_str)
            if not pool_anchor:
                pool_anchor = RetrievalOps._koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            return pool_anchor
        pool_anchor = RetrievalOps._koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP)
        if not pool_anchor:
            pool_anchor = RetrievalOps._koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, omit_service_from_api=True)
        return pool_anchor

    @staticmethod
    def _koko_paginate_collect_for_requirement(spec: KokoParsedRequirementSpec, *, max_pages: int=KOKO_STORE_QUERY_MAX_PAGES, collect_cap: int | None=None) -> tuple[list[KokoCatalogListingRecord], list]:
        base_params = PlanningOps._koko_requirement_to_catalog_query_dict(spec)
        hits: list[KokoCatalogListingRecord] = []
        seen: set[str] = set()
        calls: list = []
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**base_params, 'page': pg})
            calls.append(response)
            rows = response.get('result') or []
            for row in rows:
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                pid = DomainOps._koko_row_product_id(row)
                if not pid or pid in seen:
                    continue
                hits.append(row)
                seen.add(pid)
        return (hits, calls)

    @staticmethod
    def _koko_hydrate_pool_listing_details(pool: Sequence[Any]) -> dict[str, dict]:
        return RetrievalOps._koko_fetch_listing_details_cached(RetrievalOps._koko_collect_product_ids_from_rows(pool))

    @staticmethod
    def _koko_paginate_fetch_in_price_band(spec_to_query_params: dict[str, Any], *, lo: float, hi: float, pages: tuple[int, ...]=KOKO_GREEDY_VOUCHER_PAGE_RANGE) -> tuple[list[KokoCatalogListingRecord], list]:
        sp = dict(spec_to_query_params)
        sp['price'] = f'{lo:.0f}-{hi:.0f}'
        cands_in_range: list[KokoCatalogListingRecord] = []
        seen_pids: set[str] = set()
        calls: list = []
        for pg in pages:
            r = TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**sp, 'page': pg})
            calls.append(r)
            for row in r.get('result') or []:
                rpid = DomainOps._koko_row_product_id(row)
                if rpid and rpid not in seen_pids:
                    cands_in_range.append(row)
                    seen_pids.add(rpid)
        return (cands_in_range, calls)


class BestHeuristicScoringStudio:
    """Title/attribute overlap heuristic scoring for listing rows."""

    @staticmethod
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys(
            tok for tok in re.findall(r'\b\w+\b', query_text.lower())
            if len(tok) > 1 and tok not in KOKO_RANKING_STOPWORD_SET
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
            if BestHeuristicScoringStudio.is_title_direct_match(w, title_words):
                score += 2
            elif BestHeuristicScoringStudio.is_title_partial_match(w, title_words):
                score += 1
            if any(ch.isdigit() for ch in w) and w in title:
                score += 2
        return score

    @staticmethod
    def iter_detail_key_values(detail: KokoCatalogListingRecord):
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flatten_detail(detail: KokoCatalogListingRecord) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in (values if isinstance(values, list) else [values]):
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in BestHeuristicScoringStudio.iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return ' '.join(tokens).lower(), exact_vals

    @staticmethod
    def attr_score(query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = BestHeuristicScoringStudio.flatten_detail(detail)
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
        for key, value in BestHeuristicScoringStudio.iter_detail_key_values(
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
        product: KokoCatalogListingRecord,
        query_text: str,
        detail: KokoCatalogListingRecord | None = None,
    ) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall(r'\b\w+\b', title))
        qw = BestHeuristicScoringStudio.tokenize_query(query_text)
        score = BestHeuristicScoringStudio.title_hit_score(qw, title_words, title)
        if detail:
            score += BestHeuristicScoringStudio.attr_score(qw, detail)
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
        qw = BestHeuristicScoringStudio.tokenize_query(query_text)
        spec = parsed_spec or {}
        score = BestHeuristicScoringStudio.title_hit_score(qw, title_words, title)
        score += DomainOps._koko_price_constraint_fit_adjustment(product.get('price'), spec.get('price_range'))
        score += PlanningOps._koko_service_tag_fit_adjustment(set(product.get('service') or []), spec.get('service'))
        if detail:
            score += BestHeuristicScoringStudio.case_attr_score(qw, detail)
        return score


class ScoringOps:

    @staticmethod
    def _koko_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
        return BestHeuristicScoringStudio.title_hit_score(query_words, title_words, title)

    @staticmethod
    def _koko_score_attribute_token_overlap(query_words: list[str], detail: dict) -> float:
        return BestHeuristicScoringStudio.attr_score(query_words, detail)

    @staticmethod
    def _koko_score_product_case_attribute_overlap(query_words: list[str], detail: dict) -> float:
        return BestHeuristicScoringStudio.case_attr_score(query_words, detail)

    @staticmethod
    def _koko_lexical_relevance_score(product: KokoCatalogListingRecord, query_text: str, detail: KokoCatalogListingRecord | None=None) -> float:
        return BestHeuristicScoringStudio.heuristic_score(product, query_text, detail)

    @staticmethod
    def _koko_blended_listing_match_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        return BestHeuristicScoringStudio.composite_score(product, query_text, detail, parsed_spec)

    @staticmethod
    def _koko_trim_attribute_map_for_judge(raw_attrs: Any) -> dict:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for k, v in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = OutputOps._koko_truncate_nested_string_fields(v, 80)
        return bounded_attrs

    @staticmethod
    def _koko_batch_score_listings_with_models(query_text: str, candidates: list[KokoCatalogListingRecord], details: dict[str, dict], only_product_type: bool=False, model: str=KOKO_MODEL_HANDLE_BACKUP_CHAT) -> list[tuple[KokoCatalogListingRecord, float]]:
        if not candidates:
            return []
        if TelemetryOps._koko_remaining_session_seconds() < 35.0:
            return TelemetryOps._koko_deadline_short_circuit_batch_scores(query_text, candidates)
        user_content = OutputOps._koko_compose_batch_scorer_user_message(query_text, candidates, details, only_product_type)
        for m in DomainOps._koko_ranking_model_chain():
            attempt = 0
            while attempt < KOKO_MODEL_RETRY_LIMIT:
                attempt += 1
                llm_resp = _koko_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': KOKO_PROMPT_BATCH_RELEVANCE_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    koko_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                score_list = ParsingOps._koko_decode_batch_score_response(raw_content)
                if not isinstance(score_list, list):
                    koko_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
                    continue
                pid_to_score = DomainOps._koko_index_batch_scores_by_product_id(score_list)
                scored = PlanningOps._koko_sort_listings_by_batch_scores(candidates, pid_to_score)
                koko_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
                return scored
        koko_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
        return SupportOps._koko_fallback_lexical_batch_scores(query_text, candidates)

    @staticmethod
    def _koko_rank_store_ids_by_pair_scores(spec_pairs: list[tuple[KokoCatalogListingRecord, float]], max_shops: int) -> list[str]:
        return PlanningOps._koko_top_store_ids_by_listing_scores(spec_pairs, max_shops)

    @staticmethod
    def _koko_requirement_richness_rank_value(spec: KokoParsedRequirementSpec) -> int:
        rank = ParsingOps._koko_parse_order_rank_token(spec.get('order'))
        return KOKO_SPEC_ORDER_RANK_FALLBACK if rank is None else rank

    @staticmethod
    def _koko_compute_marginal_affordable_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return OutputOps._koko_clip_price_interval_to_budget(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def _koko_rank_stores_by_heuristic_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[KokoCatalogListingRecord]]], specs: list[KokoParsedRequirementSpec], koko_query: str) -> list[str]:

        def _koko_best_lexical_score_for_requirement(candidates: list[KokoCatalogListingRecord], spec: KokoParsedRequirementSpec) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            return max((ScoringOps._koko_lexical_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

        def _koko_heuristic_store_coverage_score(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_koko_best_lexical_score_for_requirement(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
        ranked = [(store_id, _koko_heuristic_store_coverage_score(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]

    @staticmethod
    def _koko_extract_hard_constraint_tokens(spec: dict) -> list[str]:
        """Extract highly discriminative tokens from spec: model numbers, capitalized proper
        nouns (brands), quoted literals, and explicit constraint values. Candidates missing
        these tokens are penalized heavily during pre-judge reranking."""
        query = str(spec.get('query') or '') or ''
        keywords = str(spec.get('keywords') or '') or ''
        constraints = spec.get('constraints') or {}
        combined = f'{query} {keywords}'
        tokens: list[str] = []
        for match in re.finditer(r'[A-Z][A-Za-z0-9]+', query):
            tok = match.group(0).lower()
            if tok not in KOKO_RANKING_STOPWORD_SET and len(tok) > 2:
                tokens.append(tok)
        for match in re.finditer(r'\b[a-zA-Z]*\d[a-zA-Z0-9]*\b', combined):
            tok = match.group(0).lower()
            if tok not in KOKO_RANKING_STOPWORD_SET and len(tok) > 1:
                tokens.append(tok)
        for match in re.finditer(r"['\"]([^'\"]+)['\"]", query):
            for part in re.findall(r'\b\w+\b', match.group(1).lower()):
                if part not in KOKO_RANKING_STOPWORD_SET and len(part) > 1:
                    tokens.append(part)
        if isinstance(constraints, dict):
            for v in constraints.values():
                for part in re.findall(r'\b\w+\b', str(v).lower()):
                    if part not in KOKO_RANKING_STOPWORD_SET and len(part) > 1:
                        tokens.append(part)
        seen: set[str] = set()
        out: list[str] = []
        for tok in tokens:
            if tok not in seen:
                seen.add(tok)
                out.append(tok)
        return out

    @staticmethod
    def _koko_count_hard_token_matches(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
        """Count how many hard tokens appear in candidate title + attribute/SKU values."""
        if not hard_tokens:
            return 0
        title = (product.get('title', '') or '').lower()
        haystack_parts = [title]
        if isinstance(detail, dict):
            _, exact_vals = PlanningOps._koko_flatten_listing_detail_text(detail)
            haystack_parts.extend(str(v).lower() for v in exact_vals)
        haystack = ' '.join(haystack_parts)
        return sum(1 for t in hard_tokens if t in haystack)

    @staticmethod
    def _koko_final_judge_over_heuristic_top(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
        if not products:
            return None
        spec = parsed_spec or {}
        # Preliminary sort: 2× top_count candidates by blended score (no detail needed yet)
        prelim_cap = max(top_count * 2, 24)
        prelim = sorted(
            products,
            key=lambda p: ScoringOps._koko_blended_listing_match_score(p, query_text, None, spec),
            reverse=True,
        )[:prelim_cap]
        if not prelim:
            return None
        pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
        details = RetrievalOps._koko_fetch_listing_details_cached(pids)
        # Hard-token reranking: boost candidates that contain key discriminative tokens
        # (model numbers, brands, constraint values). Penalize those that miss them entirely.
        hard_tokens = ScoringOps._koko_extract_hard_constraint_tokens(spec)
        if hard_tokens:
            def _hard_rerank(row: dict) -> float:
                pid = str(row.get('product_id', '') or '')
                det = details.get(pid)
                sc = ScoringOps._koko_blended_listing_match_score(row, query_text, det, spec)
                matched = ScoringOps._koko_count_hard_token_matches(row, det, hard_tokens)
                sc += 7.0 * matched
                if matched == 0:
                    sc -= 24.0
                elif matched < len(hard_tokens):
                    sc -= 5.0 * (len(hard_tokens) - matched)
                if spec.get('only_product_type'):
                    title_l = str(row.get('title', '') or '').lower()
                    if any(x in title_l for x in ('case', 'cover', 'holder', 'accessory', 'replacement')):
                        sc -= 3.0
                return sc - float(row.get('price', 0) or 0) / KOKO_PRICE_SCALE_DIVISOR
            top = sorted(prelim, key=_hard_rerank, reverse=True)[:top_count]
        else:
            top = sorted(
                prelim,
                key=lambda p: ScoringOps._koko_blended_listing_match_score(
                    p, query_text, details.get(str(p.get('product_id', '') or '')), spec
                ),
                reverse=True,
            )[:top_count]
        llm = PlanningOps._koko_select_best_listing_via_judge(
            query_text, top, details, only_product_type=bool(spec.get('only_product_type', False))
        )
        if llm is None:
            return max(
                top,
                key=lambda p: ScoringOps._koko_blended_listing_match_score(
                    p, query_text, details.get(str(p.get('product_id', '') or '')), spec
                ),
            )
        # Coverage tiebreak: when judge is uncertain and structured constraints exist,
        # compare LLM pick vs heuristic top's attribute coverage. Swap if heuristic
        # satisfies significantly more constraints.
        judge_score = float(llm.get('_llm_relevance_score') or 0.0)
        constraints = spec.get('constraints') or {}
        if judge_score < KOKO_PROBE_FAST_ACCEPT_THRESHOLD and isinstance(constraints, dict) and constraints:
            heur_top = max(
                top,
                key=lambda p: ScoringOps._koko_blended_listing_match_score(
                    p, query_text, details.get(str(p.get('product_id', '') or '')), spec
                ),
            )
            llm_pid = str(llm.get('product_id', '') or '')
            heur_pid = str(heur_top.get('product_id', '') or '')
            if heur_pid and heur_pid != llm_pid:
                llm_cov = PlanningOps._koko_constraint_coverage_ratio(
                    llm, details.get(llm_pid), constraints
                )
                heur_cov = PlanningOps._koko_constraint_coverage_ratio(
                    heur_top, details.get(heur_pid), constraints
                )
                if heur_cov > llm_cov + 0.2:
                    koko_logger.info(
                        '_final_judge: coverage_swap llm_pid=%s (cov=%.2f jscore=%.1f) -> heur_pid=%s (cov=%.2f)',
                        llm_pid, llm_cov, judge_score, heur_pid, heur_cov,
                    )
                    return heur_top
        return llm

    @staticmethod
    def _koko_judge_or_heuristic_pick_from_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        if PlanningOps._koko_finalize_phase_within_deadline():
            return ScoringOps._koko_final_judge_over_heuristic_top(pool, query_text, top_count=10, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = RetrievalOps._koko_fetch_listing_details_cached(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: ScoringOps._koko_blended_listing_match_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def _koko_score_store_listings_with_model(query_text: str, candidates: list[KokoCatalogListingRecord], details: dict[str, dict], only_product_type: bool=False, model: str=KOKO_MODEL_HANDLE_BACKUP_CHAT) -> list[tuple[KokoCatalogListingRecord, float]]:
        if not candidates:
            return []
        if TelemetryOps._koko_remaining_session_seconds() < 35.0:
            return [(p, 7.0) for p in candidates if ScoringOps._koko_lexical_relevance_score(p, query_text) > 0]
        payload = {'request': query_text, 'candidates': [_koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in DomainOps._koko_ranking_model_chain():
            attempt = 0
            while attempt < KOKO_MODEL_RETRY_LIMIT:
                attempt += 1
                llm_resp = _koko_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.3, 'stream': False, 'messages': [{'role': 'system', 'content': KOKO_PROMPT_BATCH_RELEVANCE_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    koko_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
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
                    koko_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, KOKO_MODEL_RETRY_LIMIT)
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
                koko_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
                return scored
        koko_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
        scored = [(p, 7.0 if ScoringOps._koko_lexical_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _koko_weigh_multi_leader_for_one_spec(ctx, leader: dict, pool: list, spec: dict, i: int, n_alts: int) -> dict:
        lead_pid = DomainOps._koko_row_product_id(leader)
        lead_heur = ValidationOps._koko_safe_blended_match_score(leader, ctx.koko_query, spec)
        others = [p for p in pool or [] if DomainOps._koko_row_product_id(p) != lead_pid]
        others = PlanningOps._koko_sort_rows_by_blended_score(others, ctx.koko_query, spec)
        alt_entries = [{'product_id': DomainOps._koko_row_product_id(a), 'price': a.get('price'), 'heuristic_score': ValidationOps._koko_safe_blended_match_score(a, ctx.koko_query, spec)} for a in others[:n_alts]]
        return {'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries}

    @staticmethod
    def _koko_fallback_highest_score_from_map(pool: Sequence[KokoCatalogListingRecord], score_map: dict[str, float]) -> dict:
        chosen = dict(max(pool, key=lambda pr: score_map.get(DomainOps._koko_row_product_id(pr), 0.0)))
        pid = DomainOps._koko_row_product_id(chosen)
        chosen['_llm_relevance_score'] = float(score_map.get(pid, 0.0))
        return chosen

    @staticmethod
    def _koko_seed_triad_ranked_store_lists(ranked: list[list[str]], scored_idxs: list[int]) -> None:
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
    def _koko_coupon_compute_candidate_unions(pools: list[dict | None], probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None) -> list[str]:
        voucher_pid_lists: list[list[str]] = [DomainOps._koko_product_ids_from_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = PlanningOps._koko_merge_unique_product_id_lists(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        return PlanningOps._koko_merge_unique_product_id_lists(union_inputs)

    @staticmethod
    def _koko_score_pool_for_requirement(pool: Sequence[KokoCatalogListingRecord], spec: KokoParsedRequirementSpec, query_text: str) -> list[tuple[KokoCatalogListingRecord, float]]:
        if not pool:
            return []
        details = RetrievalOps._koko_hydrate_pool_listing_details(pool)
        return ScoringOps._koko_batch_score_listings_with_models(SupportOps._koko_requirement_keyword_or_default(spec, query_text), list(pool), details, only_product_type=ValidationOps._koko_requirement_is_type_only(spec))

    @staticmethod
    def _koko_greedy_coupon_score_floor(*, n_specs: int, is_anchor: bool, allowed_total: float) -> float:
        if n_specs <= 1:
            return 1.0
        return allowed_total / n_specs if is_anchor else 1.0

    @staticmethod
    def _koko_rank_feasible_candidate_rows(scored: Sequence[tuple[dict, float]]) -> list[dict[str, Any]]:
        ranked_rows: list[dict[str, Any]] = []
        for ridx, (prod, sc) in enumerate(scored, start=1):
            row = dict(prod)
            row['_llm_relevance_score'] = float(sc)
            row['_rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', KOKO_ORDER_RANK_SENTINEL_INT))))
        for ridx, row in enumerate(ranked_rows, start=1):
            row['_rank'] = ridx
        return ranked_rows

class SupportOps:

    @staticmethod
    def _koko_accumulate_attribute_tokens(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
        for key, values in (attributes or {}).items():
            acc_tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                acc_tokens.append(text)
                acc_exact.add(text)

    @staticmethod
    def _koko_accumulate_variant_tokens(acc_tokens: list[str], acc_exact: set[str], detail: KokoCatalogListingRecord) -> None:
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in OutputOps._koko_walk_detail_field_strings(sku_probe):
            text = str(value).strip().lower()
            acc_tokens.extend((key.replace('_', ' '), text))
            acc_exact.add(text)

    @staticmethod
    def _koko_fallback_lexical_batch_scores(query_text: str, candidates: list[KokoCatalogListingRecord]) -> list[tuple[KokoCatalogListingRecord, float]]:
        scored = [(p, 7.0 if ScoringOps._koko_lexical_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _koko_trim_tool_result_item_list(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:KOKO_TAPE_RESULT_ITEM_TRIM_LIMIT] if isinstance(item, dict)]

    @staticmethod
    def _koko_optional_float_from_value(v: Any) -> float | None:
        return BestNumericCoercionKit.optional_float(v)

    @staticmethod
    def _koko_coupon_discount_ceiling_amount(voucher: dict) -> float | None:
        norm = BestNormKit.norm_voucher(voucher)
        dtype = str(norm.get('discount_type', 'percentage'))
        dval = float(norm.get('discount_value', 0) or 0)
        min_req = max(0.0, float(norm.get('threshold', 0) or 0))
        dcap = max(0.0, float(norm.get('cap', 0) or 0))
        budget = max(0.0, float(norm.get('budget', 0) or 0))
        if dtype == 'fixed':
            ceiling = budget + max(0.0, dval)
            return ceiling if ceiling + 1e-6 >= min_req else None
        rate = dval / 100.0 if dval > 1 else dval
        if rate <= 0 or rate >= 1:
            return None
        if dcap > 0 and budget / (1 - rate) > budget + dcap:
            ceiling = budget + dcap
        else:
            ceiling = budget / (1 - rate)
        return ceiling if ceiling + 1e-6 >= min_req else None

    @staticmethod
    def _koko_initialize_coupon_selection_picks(pools: list[dict | None]) -> list[dict] | None:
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
    def _koko_group_scored_listings_by_store(broad_results: Sequence[Sequence[KokoCatalogListingRecord]]) -> dict[str, dict[int, list[KokoCatalogListingRecord]]]:
        index: dict[str, dict[int, list[KokoCatalogListingRecord]]] = defaultdict(lambda: defaultdict(list))
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def _koko_index_of_most_specific_requirement(spec_indices: list[int], specs: list[KokoParsedRequirementSpec]) -> int:

        def _koko_requirement_richness_tuple(spec: KokoParsedRequirementSpec) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                lo, hi = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        raw = {idx: _koko_requirement_richness_tuple(specs[idx]) for idx in spec_indices}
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
        return min(winners, key=lambda i: (ScoringOps._koko_requirement_richness_rank_value(specs[i]), i))

    @staticmethod
    def _koko_distinctive_tokens_from_requirement(spec: dict) -> list[str]:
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
                    if tok in KOKO_EXTRACTION_STOPWORD_SET or tok in KOKO_KEYWORD_SANITIZE_STOPWORDS:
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
    def _koko_requirement_constraint_satisfied(key: str, value: str, product: dict, detail: dict | None) -> bool:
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
            hay = PlanningOps._koko_flatten_listing_text_for_grounding(product, det)
            if qty_digits and all((d in hay for d in qty_digits)):
                return True
            return False
        if key_l in {'model', 'compatibility', 'compatibility_by_model', 'motorcycle_model'}:
            hay = PlanningOps._koko_flatten_listing_text_for_grounding(product, det)
            return val in hay or bool(re.search(f'\\b{re.escape(val)}\\b', hay))
        haystack = PlanningOps._koko_flatten_listing_text_for_grounding(product, det)
        tokens = re.findall('\\b[\\w:]+\\b', val)
        return bool(tokens) and all((t in haystack or re.search(f'\\b{re.escape(t)}\\b', haystack) for t in tokens))

    @staticmethod
    def _koko_row_store_id(row: Any) -> str:
        if not isinstance(row, dict):
            return ''
        return str(row.get('shop_id', '') or '').strip()

    @staticmethod
    def _koko_sum_row_prices(rows: Sequence[Any]) -> float:
        return sum((DomainOps._koko_row_listing_price(r) for r in rows))

    @staticmethod
    def _koko_requirement_keyword_or_default(spec: Any, default_query: str) -> str:
        if not isinstance(spec, dict):
            return default_query
        return spec.get('query') or spec.get('keywords') or default_query

    @staticmethod
    def _koko_reciprocal_store_attempt_pairs(pairs_a: list, voucher_budget: tuple[float, float] | None) -> list[list[str]]:
        ranked_upto6 = ScoringOps._koko_rank_store_ids_by_pair_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:KOKO_DUAL_REQ_TOP_STORE_COUNT]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
            return shop_attempts
        sid_list = PlanningOps._koko_top_stores_for_two_requirements(pairs_a, KOKO_DUAL_REQ_TOP_STORE_COUNT)
        if not sid_list:
            return []
        return [sid_list]

    @staticmethod
    def _koko_evaluate_reciprocal_direction(anchor_idx: int, specs: list[KokoParsedRequirementSpec], spec_scored: list, score_maps: list[dict[str, float]], ctx, voucher_budget: tuple[float, float] | None) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        shop_attempts = SupportOps._koko_reciprocal_store_attempt_pairs(pairs_a, voucher_budget)
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = PlanningOps._koko_merge_cross_requirement_pool_in_stores(other_spec, shop_ids, KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.koko_query
            opids = [DomainOps._koko_row_product_id(p) for p in pool_other if p.get('product_id')]
            details_o = RetrievalOps._koko_fetch_listing_details_cached(opids)
            mc_o = min(KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, len(pool_other))
            pick_other = PlanningOps._koko_select_best_listing_via_judge(oq, pool_other, details_o, only_product_type=ValidationOps._koko_requirement_is_type_only(other_spec), max_candidates=mc_o)
            sm_other = score_maps[other_idx]
            if pick_other is None:
                pick_other = PlanningOps._koko_reciprocal_fallback_pick_from_pool(pool_other, sm_other)
            shop_win = SupportOps._koko_row_store_id(pick_other)
            if not shop_win:
                continue
            pool_anchor = RetrievalOps._koko_reciprocal_search_store_pool(anchor_spec, shop_win, voucher_budget, pick_other)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.koko_query
            apids = [DomainOps._koko_row_product_id(p) for p in pool_anchor if p.get('product_id')]
            details_a = RetrievalOps._koko_fetch_listing_details_cached(apids)
            mc_a = min(KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, len(pool_anchor))
            pick_anchor = PlanningOps._koko_select_best_listing_via_judge(aq, pool_anchor, details_a, only_product_type=ValidationOps._koko_requirement_is_type_only(anchor_spec), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = PlanningOps._koko_reciprocal_fallback_pick_from_pool(pool_anchor, sm_anchor)
            if anchor_idx == 0:
                p0, p1 = (pick_anchor, pick_other)
            else:
                p0, p1 = (pick_other, pick_anchor)
            if not TelemetryOps._koko_reciprocal_coupon_window_check(p0, p1, voucher_budget):
                continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None

    @staticmethod
    def _koko_summarize_reciprocal_direction(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [DomainOps._koko_row_product_id(p0a), DomainOps._koko_row_product_id(p1a)], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}

    @staticmethod
    def _koko_triad_union_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    @staticmethod
    def _koko_triad_filtered_union_for_target(act: list[list[str]], t: int, specs: list[KokoParsedRequirementSpec]) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = SupportOps._koko_triad_union_ids_for_target(act, t)
        return [sid for sid in raw if ValidationOps._koko_requirement_has_listing_in_store(specs[o1], sid) and ValidationOps._koko_requirement_has_listing_in_store(specs[o2], sid)]

    @staticmethod
    def _koko_triad_fill_third_requirement(ctx, specs: list[KokoParsedRequirementSpec], score_maps: list[dict[str, float]], pair_a: int, pair_b: int, pa: KokoCatalogListingRecord, pb: KokoCatalogListingRecord, cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> _koko_SameStoreResolutionBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = DomainOps._koko_listing_price_as_float(pa)
            pr_b = DomainOps._koko_listing_price_as_float(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = OutputOps._koko_clip_requirement_price_to_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = OutputOps._koko_format_price_bounds_for_search(lo, hi)
            pool_k = RetrievalOps._koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=KOKO_TRIAD_REQ_PER_STORE_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = RetrievalOps._koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=KOKO_TRIAD_REQ_PER_STORE_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = RetrievalOps._koko_collect_cross_requirement_pool_per_store(specs[k], [sid_win], total_cap=KOKO_TRIAD_REQ_PER_STORE_LIMIT, per_shop=KOKO_TRIAD_REQ_PER_STORE_LIMIT)
            if not pool_k:
                raw_o = RetrievalOps._koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=KOKO_TRIAD_REQ_PER_STORE_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.koko_query
        pk_ids = [DomainOps._koko_row_product_id(p) for p in pool_k if p.get('product_id')]
        detk = RetrievalOps._koko_fetch_listing_details_cached(pk_ids)
        pk = PlanningOps._koko_select_best_listing_via_judge(sqk, pool_k, detk, only_product_type=ValidationOps._koko_requirement_is_type_only(specs[k]), max_candidates=min(KOKO_TRIAD_REQ_PER_STORE_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = ScoringOps._koko_fallback_highest_score_from_map(pool_k, smk)
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = DomainOps._koko_listing_price_as_float(pa)
            pr_b = DomainOps._koko_listing_price_as_float(pb)
            pr_k = DomainOps._koko_listing_price_as_float(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not v_thr - KOKO_COUPON_PRICE_TOLERANCE <= tot <= v_allow + KOKO_COUPON_PRICE_TOLERANCE:
                return None
        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f'Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[DomainOps._koko_row_product_id(out[x]) for x in range(3)]}.'
        return PlanningOps._koko_triad_finalize_store_selection(ctx, [out[0], out[1], out[2]], sid_win, note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)

    @staticmethod
    def _koko_coupon_handle_empty_requirement_pools(ctx, pools: list[dict | None], products: list[dict], n_specs: int, threshold: float, allowed_total: float, probe_product_ids: list[str], all_voucher_candidates: list[str], search_calls: list) -> bool:
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if not empty_specs:
            return False
        fail_think = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        OutputOps._koko_append_dialogue_step_to_context(ctx, fail_think, search_calls)
        end_fail = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': KOKO_PLACEHOLDER_PRODUCT_ID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=end_fail)
        return True

    @staticmethod
    def _koko_leader_row_from_pool(pool: Sequence[KokoCatalogListingRecord], lead_pid: str) -> KokoCatalogListingRecord | None:
        return next((p for p in pool if DomainOps._koko_row_product_id(p) == lead_pid), pool[0] if pool else None)

    @staticmethod
    def _koko_case_anchor_fallback_mode_four(case_c_ctx: dict, resolved_pids: list[str], n_specs: int) -> str:
        return f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def _koko_case_anchor_fallback_mode_five(case_c_ctx: dict, resolved_pids: list[str]) -> str:
        anchor = case_c_ctx.get('anchor', {})
        return f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def _koko_case_anchor_fallback_mode_default(case_c_ctx: dict, resolved_pids: list[str], resolution_mode: int) -> str:
        anchor = case_c_ctx.get('anchor', {})
        return f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def _koko_coupon_greedy_selection_loop(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, remaining: list[int], budget_calls: list, threshold: float) -> bool:
        picked_products: list[KokoCatalogListingRecord] = []
        picked_orig_idx: list[int] = []
        picked_pools: list[list] = []
        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum((DomainOps._koko_row_listing_price(p) for p in picked_products))
            found_valid = False
            for ci in list(remaining):
                result = ValidationOps._koko_greedy_try_one_requirement(products, ci, remaining, spent, is_anchor, allowed_total, n_specs, threshold, ctx, budget_calls, position)
                if result is None:
                    continue
                chosen, cands_in_range, final_lo, final_hi = result
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining[:] = [j for j in remaining if j != ci]
                found_valid = True
                koko_logger.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), DomainOps._koko_row_listing_price(chosen), final_lo, final_hi)
                new_spent = sum((DomainOps._koko_row_listing_price(p) for p in picked_products))
                OutputOps._koko_greedy_emit_requirement_pick(ctx, products, n_specs, ci, position, final_lo, final_hi, chosen, cands_in_range, picked_products, allowed_total, new_spent, len(remaining))
                break
            if not found_valid:
                koko_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
                already_picked_pids = [DomainOps._koko_row_product_id(p) for p in picked_products if p.get('product_id')]
                think_fail = OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                OutputOps._koko_append_dialogue_step_to_context(ctx, think_fail, budget_calls)
                PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return False
        PlanningOps._koko_coupon_greedy_finalize_selection(ctx, products, voucher, n_specs, allowed_total, picked_products, picked_orig_idx, picked_pools, budget_calls)
        return True

    @staticmethod
    def _koko_row_preview_for_ranking(row: dict) -> dict:
        return {'product_id': DomainOps._koko_row_product_id(row), 'price': row.get('price'), 'score': row.get('_llm_relevance_score')}

    @staticmethod
    def _koko_best_partner_under_total(anchor: dict, partner_rows: Sequence[dict], allowed_total: float) -> dict | None:
        ap = DomainOps._koko_row_listing_price(anchor)
        for p in partner_rows:
            if ap + DomainOps._koko_row_listing_price(p) <= allowed_total + KOKO_COUPON_PRICE_TOLERANCE:
                return p
        return None

    @staticmethod
    def _koko_lazy_task_runner_table() -> dict[str, Callable[..., None]]:
        global _koko_task_runner_cache
        if _koko_task_runner_cache is None:
            _koko_task_runner_cache = {'shop': PlanningOps._koko_workflow_run_same_store_task, 'product': _koko_workflow_run_single_listing_task, 'voucher': TelemetryOps._koko_dispatch_coupon_task_lane}
        return _koko_task_runner_cache

class TelemetryOps:

    @staticmethod
    def _koko_clear_proxy_trace_buffer() -> None:
        BestProxyAuditLedger.reset_buffer()

    @staticmethod
    def _koko_read_proxy_trace_events() -> list[dict]:
        return BestProxyAuditLedger.read_events()

    @staticmethod
    def _koko_attach_proxy_trace_to_first_step(koko_steps: list[dict]) -> None:
        BestProxyAuditLedger.attach_to_steps(koko_steps)

    @staticmethod
    def _koko_throttled_catalog_http_get(path: str, params: dict | None=None):
        _koko_throttle_gate_acquire()
        return _koko_catalog_http_client.get(path, params)

    @staticmethod
    def _koko_remaining_session_seconds() -> float:
        return BestSessionClock.remaining_seconds()

    @staticmethod
    def _koko_invoke_tool_with_backoff_retries(tool_name: str, params: dict) -> dict:
        global _koko_last_catalog_call_timestamp
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                _koko_last_catalog_call_timestamp = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= KOKO_CATALOG_API_MAX_RETRIES:
                    raise
                wait_secs = KOKO_CATALOG_API_BACKOFF_SECONDS * 2 ** (attempt_idx - 1)
                koko_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, KOKO_CATALOG_API_MAX_RETRIES, wait_secs)
                time.sleep(wait_secs)

    @staticmethod
    def _koko_dispatch_catalog_or_session_tool(tool_name: str, params: dict) -> dict:
        RetrievalOps._koko_sleep_catalog_inter_call_gap()
        return TelemetryOps._koko_invoke_tool_with_backoff_retries(tool_name, params)

    @staticmethod
    def _koko_attach_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
        try:
            RetrievalOps._koko_fetch_listing_details_cached([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            koko_logger.warning('_enrich_listings: detail fetch failed', exc_info=True)
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = _koko_listing_detail_cache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = ParsingOps._koko_normalize_variant_option_rows(detail.get('sku_options') or [])
                    if norm_skus:
                        entry['sku_options'] = norm_skus[:3]
                    attrs = detail.get('attributes') or {}
                    if isinstance(attrs, dict) and attrs:
                        entry['attributes'] = dict(list(attrs.items())[:8])
                    svcs = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(svcs, list) and svcs:
                        entry['service_tags'] = svcs[:6]
            except Exception:
                koko_logger.warning('_enrich_listings: failed for product_id=%s', pid, exc_info=True)
                entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
            enriched.append(entry)
        return enriched

    @staticmethod
    def _koko_deadline_short_circuit_batch_scores(query_text: str, candidates: list[KokoCatalogListingRecord]) -> list[tuple[KokoCatalogListingRecord, float]]:
        return [(p, 7.0) for p in candidates if ScoringOps._koko_lexical_relevance_score(p, query_text) > 0]

    @staticmethod
    def _koko_execute_catalog_search_query(params: dict[str, Any]) -> list[KokoCatalogListingRecord]:
        return TelemetryOps._koko_throttled_catalog_http_get('/search/find_product', params) or []

    @staticmethod
    def _koko_resolve_fallback_anchor_in_empty_store(specs: list[KokoParsedRequirementSpec], spec_scored_full: list[list[tuple[KokoCatalogListingRecord, float]]], koko_query: str, n_specs: int, *, max_anchor_shops: int=KOKO_EMPTY_STORE_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
        spec_scored, shop_cov_empty = PlanningOps._koko_empty_store_scored_coverage_state(spec_scored_full, float(KOKO_STORE_LISTING_SCORE_MIN))
        if n_specs >= 3:
            pids, ctx = ParsingOps._koko_attempt_partial_store_coverage(specs, spec_scored, shop_cov_empty, koko_query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = PlanningOps._koko_global_top_scored_listings(spec_scored, global_max)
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
            winning_idx = SupportOps._koko_index_of_most_specific_requirement(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = OutputOps._koko_build_diverse_anchor_candidate_order(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if TelemetryOps._koko_remaining_session_seconds() < KOKO_ANCHOR_RESOLUTION_TIMEOUT_SECONDS:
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
                best = RetrievalOps._koko_relaxed_in_store_search(specs[i], anchor_shop_id, koko_query)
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
    def _koko_resolve_partial_requirement_coverage(specs: list[KokoParsedRequirementSpec], spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[KokoCatalogListingRecord]]], koko_query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _koko_compute_store_cart_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: _koko_compute_store_cart_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _koko_best_covered_product_id_for_spec(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = _koko_best_covered_product_id_for_spec(sidx)
        best_missing = PlanningOps._koko_pick_listings_within_store(specs[missing_idx], winner, koko_query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def _koko_resolve_anchor_listing_strategy(specs: list[KokoParsedRequirementSpec], spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[KokoCatalogListingRecord]]], koko_query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = KOKO_ANCHOR_STORE_LIMIT
        if n_specs >= 3:
            resolved, partial_ctx = TelemetryOps._koko_resolve_partial_requirement_coverage(specs, spec_scored, shop_coverage, koko_query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            koko_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = PlanningOps._koko_global_top_scored_listings(spec_scored, global_max)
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
                winning_idx = SupportOps._koko_index_of_most_specific_requirement(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = OutputOps._koko_build_diverse_anchor_candidate_order(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
                if TelemetryOps._koko_remaining_session_seconds() < KOKO_ANCHOR_RESOLUTION_TIMEOUT_SECONDS:
                    koko_logger.info('_resolve_anchor_product_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, TelemetryOps._koko_remaining_session_seconds())
                    break
                anchor_shop = str(anchor.get('shop_id', ''))
                if not anchor_shop:
                    continue
                koko_logger.info('_resolve_anchor_product_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = PlanningOps._koko_pick_listings_within_store(specs[sidx], anchor_shop, koko_query)
                    if not best:
                        koko_logger.info('_resolve_anchor_product_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get('product_id', ''))
                    filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                    return (resolved_loop, ctx)
            return (None, {})
        koko_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
        _ANCHOR_V2_TOP_N = 5
        score_floor = KOKO_DUAL_REQ_SCORE_FLOOR if is_shop_voucher else KOKO_STORE_LISTING_SCORE_MIN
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
        koko_logger.info('_resolve_anchor_product_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            _, allowed_total = voucher_budget
        anchor_search_results: list[list[KokoCatalogListingRecord]] = []
        for sidx, spec in enumerate(specs):
            spec_cands: list[KokoCatalogListingRecord] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = OutputOps._koko_clip_requirement_price_to_budget(spec, allowed_total)
                if iw is not None:
                    price_override = OutputOps._koko_format_price_bounds_for_search(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = RetrievalOps._koko_search_requirement_within_store_page(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
            koko_logger.info('_resolve_anchor_product_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
        anchor_spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]] = []
        for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = RetrievalOps._koko_fetch_listing_details_cached(pids)
            scored_pairs = ScoringOps._koko_score_store_listings_with_model(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
            koko_logger.info('_resolve_anchor_product_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
        anchor_filtered: list[list[KokoCatalogListingRecord]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = SupportOps._koko_group_scored_listings_by_store(anchor_filtered)
        anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
        koko_logger.info('_resolve_anchor_product_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
        if not anchor_full_shops:
            return (None, {})
        preranked = ScoringOps._koko_rank_stores_by_heuristic_coverage(anchor_full_shops, anchor_shop_cov, specs, koko_query)
        top_pool = preranked[:KOKO_STORE_CANDIDATE_TOP_N]
        shop_id, chosen = PlanningOps._koko_select_store_via_model_judge(top_pool, anchor_shop_cov, specs, koko_query)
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
                    pr = DomainOps._koko_listing_price_as_float(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                koko_logger.info('_resolve_anchor_product_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def _koko_reciprocal_coupon_window_check(p0: dict, p1: dict, voucher_budget: tuple[float, float] | None) -> bool:
        if voucher_budget is None:
            return True
        v_thr, v_allow = voucher_budget
        pr0 = DomainOps._koko_listing_price_as_float(p0)
        pr1 = DomainOps._koko_listing_price_as_float(p1)
        if pr0 is None or pr1 is None:
            return False
        return v_thr - KOKO_COUPON_PRICE_TOLERANCE <= pr0 + pr1 <= v_allow + KOKO_COUPON_PRICE_TOLERANCE

    @staticmethod
    def _koko_workflow_resolve_two_requirements(ctx, specs: list[KokoParsedRequirementSpec], spec_scored: list[list[tuple[KokoCatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _koko_SameStoreResolutionBundle | None:
        return _koko_workflow_reciprocal_two_requirements(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def _koko_triad_fill_minimum_active_slots(active: list[list[str]], ptr: list[int], ranked: list[list[str]], min_targets: list[int], specs: list[KokoParsedRequirementSpec]) -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if ValidationOps._koko_requirement_has_listing_in_store(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))

    @staticmethod
    def _koko_triad_grow_active_slot_lists(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[KokoParsedRequirementSpec]) -> bool:
        grew = False
        for ox in range(3):
            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < KOKO_ANCHOR_PER_SPEC_GROW_CAP:
                sid = ranked[ox][ptr[ox]]
                ptr[ox] += 1
                if sid in active[ox]:
                    continue
                if ValidationOps._koko_requirement_has_listing_in_store(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        return grew

    @staticmethod
    def _koko_triad_grow_active_loop(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[KokoParsedRequirementSpec]) -> bool:
        for _grow in range(KOKO_ANCHOR_GROW_LIMIT):
            all_ok = all((SupportOps._koko_triad_filtered_union_for_target(active, t, specs) for t in range(3)))
            if all_ok:
                return True
            if not TelemetryOps._koko_triad_grow_active_slot_lists(active, ptr, ranked, specs):
                return False
        return False

    @staticmethod
    def _koko_store_coupon_window_status(within_ok: bool, cart_total: float, threshold: float) -> str:
        rules: list[tuple[Any, str]] = [(lambda: within_ok, 'within_window'), (lambda: cart_total < threshold, 'below_threshold')]
        return next((label for predicate, label in rules if predicate()), 'above_allowed_total')

    @staticmethod
    def _koko_dispatch_coupon_task_lane(ctx: _koko_ShoppingPipelineContext, params: dict) -> None:
        products_info = params.get('products', [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.koko_query.lower()
        if is_same_shop and len(products_info) > 1:
            PlanningOps._koko_workflow_run_same_store_coupon_task(ctx, params)
        else:
            PlanningOps._koko_workflow_run_coupon_task(ctx, params)

    @staticmethod
    def _koko_dispatch_bench_task_runner(ctx: _koko_ShoppingPipelineContext, task_type: str, params: dict) -> None:
        runners = SupportOps._koko_lazy_task_runner_table()
        fn = runners.get(task_type)
        if fn is not None:
            fn(ctx, params)
        else:
            _koko_workflow_run_single_listing_task(ctx, params)

class ValidationOps:

    @staticmethod
    def _koko_is_problem_envelope_dict(blob: Any) -> TypeGuard[dict[str, Any]]:
        return isinstance(blob, dict)

    @staticmethod
    def _koko_try_parse_json_object_fast(text: str) -> dict | None:
        try:
            out = json.loads(text)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    @staticmethod
    def _koko_ground_reason_in_catalog_fields(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        grounded, missing = PlanningOps._koko_find_missing_reason_product_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = DomainOps._koko_repair_reason_missing_product_refs(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def _koko_safe_blended_match_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(ScoringOps._koko_blended_listing_match_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def _koko_requirement_has_listing_in_store(spec: KokoParsedRequirementSpec, shop_id: str) -> bool:
        return any((RetrievalOps._koko_search_requirement_within_store_page(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def _koko_requirement_is_type_only(spec: Any) -> bool:
        if not isinstance(spec, dict):
            return False
        return bool(spec.get('only_product_type', False))

    @staticmethod
    def _koko_greedy_try_one_requirement(products: list[dict], ci: int, remaining: list[int], spent: float, is_anchor: bool, allowed_total: float, n_specs: int, threshold: float, ctx, budget_calls: list, position: int) -> tuple[KokoCatalogListingRecord, list[KokoCatalogListingRecord], float, float] | None:
        band = DomainOps._koko_greedy_coupon_price_band(products, ci, remaining, spent=spent, allowed_total=allowed_total, n_specs=n_specs, is_anchor=is_anchor, threshold=threshold)
        if band is None:
            koko_logger.info('_run_voucher: spec[%d] at position %d: empty intersection, trying next candidate', ci, position)
            return None
        final_lo, final_hi = band
        koko_logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
        sp = PlanningOps._koko_requirement_to_catalog_query_dict(products[ci], include_price=False)
        cands_in_range, calls = RetrievalOps._koko_paginate_fetch_in_price_band(sp, lo=final_lo, hi=final_hi)
        budget_calls.extend(calls)
        if not cands_in_range:
            koko_logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
            return None
        search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.koko_query
        cpids = [DomainOps._koko_row_product_id(row) for row in cands_in_range if row.get('product_id')]
        details = RetrievalOps._koko_fetch_listing_details_cached(cpids)
        chosen = PlanningOps._koko_select_best_listing_via_judge(search_q, cands_in_range, details, only_product_type=ValidationOps._koko_requirement_is_type_only(products[ci]), model=KOKO_MODEL_HANDLE_BACKUP_CHAT)
        if chosen is None:
            chosen = cands_in_range[0]
        return (chosen, cands_in_range, final_lo, final_hi)
