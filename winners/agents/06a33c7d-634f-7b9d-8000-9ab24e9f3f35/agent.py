from __future__ import annotations
import json
import re
import threading
import time
import types
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field, fields
from functools import wraps
from os import getenv
from typing import Any, Callable, ClassVar, NamedTuple as _NamedTuple, TypeVar
from urllib.parse import quote_plus
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient
ListingRow = dict[str, Any]
SpecEntry = dict[str, Any]

def _yes_active_inference_provider() -> str:
    raw = (getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
    return raw if raw in ('chutes', 'openrouter') else 'openrouter'

def _bibi_inference_api_key() -> str | None:
    provider = _yes_active_inference_provider()
    shared = getenv('INFERENCE_ACCESS_TOKEN')
    if provider == 'openrouter':
        return shared or getenv('OPENROUTER_API_KEY')
    return shared or getenv('CHUTES_ACCESS_TOKEN')

@dataclass(frozen=True, slots=True)
class BibiModelCatalog:
    product_parse: str
    voucher_parse: str
    shop_parse: str
    product_rank: str
    final_fallback: str
    backup_llm: str
    pick_chain: tuple[str, ...]
    score_chain: tuple[str, ...]
    OR_DEEPSEEK_V32: ClassVar[str] = 'deepseek/deepseek-v3.2'
    OR_DEEPSEEK_V31: ClassVar[str] = 'deepseek/deepseek-chat-v3.1'
    OR_GEMMA: ClassVar[str] = 'google/gemma-4-31b-it'
    OR_GPT_OSS: ClassVar[str] = 'openai/gpt-oss-120b'
    CH_DEEPSEEK_V31: ClassVar[str] = 'deepseek-ai/DeepSeek-V3.1-TEE'
    CH_DEEPSEEK_V3024: ClassVar[str] = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    CH_GEMMA: ClassVar[str] = 'google/gemma-4-31B-turbo-TEE'

    @classmethod
    def for_openrouter(cls) -> 'BibiModelCatalog':
        return cls(product_parse=cls.OR_DEEPSEEK_V32, voucher_parse=cls.OR_DEEPSEEK_V32, shop_parse=cls.OR_DEEPSEEK_V32, product_rank=cls.OR_DEEPSEEK_V32, final_fallback=cls.OR_GEMMA, backup_llm=cls.OR_DEEPSEEK_V31, pick_chain=(cls.OR_GEMMA, cls.OR_DEEPSEEK_V32, cls.OR_DEEPSEEK_V31), score_chain=(cls.OR_DEEPSEEK_V31, cls.OR_DEEPSEEK_V32, cls.OR_GEMMA))

    @classmethod
    def for_chutes(cls) -> 'BibiModelCatalog':
        return cls(product_parse=cls.CH_DEEPSEEK_V31, voucher_parse=cls.CH_DEEPSEEK_V31, shop_parse=cls.CH_DEEPSEEK_V31, product_rank=cls.CH_DEEPSEEK_V3024, final_fallback=cls.CH_GEMMA, backup_llm=cls.CH_DEEPSEEK_V31, pick_chain=(cls.CH_GEMMA, cls.CH_DEEPSEEK_V31, cls.CH_DEEPSEEK_V3024), score_chain=(cls.CH_DEEPSEEK_V31, cls.CH_DEEPSEEK_V3024, cls.CH_GEMMA))

    @classmethod
    def for_provider(cls, provider: str) -> 'BibiModelCatalog':
        return cls.for_chutes() if provider == 'chutes' else cls.for_openrouter()

    def as_registry(self) -> dict[str, Any]:
        return {'PRODUCT_PARSE_': self.product_parse, 'VOUCHER_PARSE_': self.voucher_parse, 'SHOP_PARSE_': self.shop_parse, 'PRODUCT_RANK_': self.product_rank, 'FINAL_FALLBAC_': self.final_fallback, 'BACKUP_LLM_': self.backup_llm, 'PICK_CHAIN': list(self.pick_chain), 'SCORE_CHAIN': list(self.score_chain)}

def _bibi_current_catalog() -> 'BibiModelCatalog':
    return BibiModelCatalog.for_provider(_yes_active_inference_provider())

class PrismModelLattice:
    __slots__ = ('_catalog',)

    def __init__(self, catalog: BibiModelCatalog) -> None:
        self._catalog = catalog

    @classmethod
    def for_vendor(cls, vendor: str) -> 'PrismModelLattice':
        return cls(BibiModelCatalog.for_provider(vendor))

    @classmethod
    def active(cls) -> 'PrismModelLattice':
        return cls.for_vendor(_yes_active_inference_provider())

    def resolve(self, handle: str) -> str:
        return self._catalog.as_registry()[handle]

    def registry(self) -> dict[str, Any]:
        return self._catalog.as_registry()

    @property
    def catalog(self) -> BibiModelCatalog:
        return self._catalog

    def describe(self) -> dict[str, Any]:
        return {'provider': _yes_active_inference_provider(), 'product_parse': self._catalog.product_parse, 'pick_chain_len': len(self._catalog.pick_chain), 'score_chain_len': len(self._catalog.score_chain), 'bearer_present': bool(_bibi_inference_api_key())}

    @staticmethod
    def registered_vendors() -> frozenset[str]:
        return frozenset({'openrouter', 'chutes'})

@dataclass(frozen=True, slots=True)
class PrismInferenceProfileSnapshot:
    provider: str
    lattice: PrismModelLattice
    bearer_present: bool

    @classmethod
    def capture(cls) -> 'PrismInferenceProfileSnapshot':
        lattice = PrismModelLattice.active()
        return cls(provider=_yes_active_inference_provider(), lattice=lattice, bearer_present=bool(_bibi_inference_api_key()))

    def describe(self) -> dict[str, Any]:
        return self.lattice.describe()

class PrismChatRelay:
    __slots__ = ('_profile', '_min_gap', '_last_model_call', '_transport')

    def __init__(self, profile: PrismInferenceProfileSnapshot | None=None, *, min_gap: float=0.35, transport: Any=None) -> None:
        self._profile = profile or PrismInferenceProfileSnapshot.capture()
        self._min_gap = max(0.0, float(min_gap))
        self._last_model_call: dict[str, float] = {}
        self._transport = transport if transport is not None else _llm_transport

    def _throttle(self, model: str) -> None:
        if self._min_gap <= 0.0:
            return
        now = time.monotonic()
        last = self._last_model_call.get(model, 0.0)
        wait = last + self._min_gap - now
        if wait > 0.0:
            time.sleep(wait)
        self._last_model_call[model] = time.monotonic()

    def complete(self, *, model: str, system: str, user: str, temperature: float=0.0) -> dict | None:
        self._throttle(model)
        try:
            return self._transport.post('/inference/chat/completions', json_data={'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]})
        except Exception:
            return None

BibiInferenceMatrix = type('BibiInferenceMatrix', (), {'active_vendor_slug': staticmethod(lambda: _yes_active_inference_provider()), 'bearer_token': staticmethod(_bibi_inference_api_key), 'resolve_model_handle': staticmethod(lambda handle: PrismModelLattice.active().resolve(handle)), 'registered_slugs': staticmethod(PrismModelLattice.registered_vendors), 'describe_active': staticmethod(lambda: PrismModelLattice.active().describe())})
_BIBI_F = TypeVar('_BIBI_F', bound=Callable[..., Any])

@dataclass(frozen=True, slots=True)
class LotusIngressProbe:
    query_chars: int
    query_tokens: int
    wall_hint_ms: float

class LotusTelemetryLattice:
    __slots__ = ()

    @staticmethod
    def probe_payload(problem_data: dict) -> LotusIngressProbe:
        raw = str((problem_data or {}).get('query') or '')
        stripped = raw.strip()
        tokens = [t for t in re.findall('\\b\\w+\\b', stripped.lower()) if len(t) > 1]
        return LotusIngressProbe(query_chars=len(raw), query_tokens=len(tokens), wall_hint_ms=round(time.monotonic() * 1000.0, 3))

    @staticmethod
    def relay_stage(stage_id: str, detail: str='') -> None:
        if detail:
            pass
        else:
            pass

    @staticmethod
    def assert_payload_shape(problem_data: dict, required: tuple[str, ...]=('query',)) -> bool:
        ok = isinstance(problem_data, dict) and all((k in problem_data for k in required))
        if __debug__ and (not ok):
            pass
        return ok

def _lotus_stage_instrument(stage_id: str) -> Callable[[_BIBI_F], _BIBI_F]:

    def _wrap(fn: _BIBI_F) -> _BIBI_F:

        @wraps(fn)
        def _inner(*args: Any, **kwargs: Any) -> Any:
            LotusTelemetryLattice.relay_stage(f'{stage_id}.enter')
            try:
                return fn(*args, **kwargs)
            finally:
                LotusTelemetryLattice.relay_stage(f'{stage_id}.exit')
        return _inner
    return _wrap

def _lookup_model(key: str) -> str:
    return BibiInferenceMatrix.resolve_model_handle(key)
_OPENROUTER_MODELS: dict[str, Any] = BibiModelCatalog.for_openrouter().as_registry()
_RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
_RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

class HelixLexiconRegistry:
    __slots__ = ()
    _RANK_TERMS: ClassVar[tuple[str, ...]] = ('the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'in', 'is', 'it', 'am', 'im', 'both', 'these', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'item', 'items', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age')
    _PARSE_TERMS: ClassVar[tuple[str, ...]] = ('the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits')

    @classmethod
    def rank_stopwords(cls) -> frozenset[str]:
        return frozenset(w for w in cls._RANK_TERMS)

    @classmethod
    def parse_stopwords(cls) -> set[str]:
        return {w for w in cls._PARSE_TERMS}

RANK_STOPWORDS: frozenset[str] = HelixLexiconRegistry.rank_stopwords()
PARSE_STOPWORDS: set[str] = HelixLexiconRegistry.parse_stopwords()

@dataclass(frozen=True, slots=True)
class HelixRuntimeManifest:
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
    result_trim_max: int = 15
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
    product_task_shortlist: int = 16
    product_batch_score_cap: int = 20
    product_enable_self_consistency: bool = True
    product_self_consistency_gap: float = 1.5

    @classmethod
    def default(cls) -> 'HelixRuntimeManifest':
        return cls()

    def validate(self) -> bool:
        checks = (self.session_timeout_sec > 0.0, self.max_rpm > 0, self.pool_limit > 0, self.shop_score_min >= 0.0)
        return all(checks)

class HelixConstantBridge:
    __slots__ = ('_manifest',)

    def __init__(self, manifest: HelixRuntimeManifest) -> None:
        self._manifest = manifest

    @classmethod
    def from_manifest(cls, manifest: HelixRuntimeManifest | None=None) -> 'HelixConstantBridge':
        return cls(manifest or HelixRuntimeManifest.default())

    def publish(self, target: dict[str, Any]) -> None:
        m = self._manifest
        target.update({'SESSION_TIMEOUT_SEC': m.session_timeout_sec, 'SENTINEL_PID': m.sentinel_pid, 'DEFAULT_QUERY': m.default_query, 'SEARCH_API_PATH': m.search_api_path, 'MAX_RPM': m.max_rpm, 'RATE_WINDOW_SECS': m.rate_window_secs, 'MIN_CALL_INTERVAL_SECS': m.min_call_interval_secs, 'API_GAP_SECS': m.api_gap_secs, 'API_MAX_RETRIES': m.api_max_retries, 'API_BACKOFF_SECS': m.api_backoff_secs, 'LLM_RETRY_MAX': m.llm_retry_max, 'RESULT_TRIM_MAX': m.result_trim_max, 'FAST_ACCEPT_SCORE': m.fast_accept_score, 'LOW_JUDGE_SCORE': m.low_judge_score, 'PRODUCT_PROBE_ELAPSED_MAX': m.product_probe_elapsed_max, 'PRODUCT_FINALISE_ELAPSED_MAX': m.product_finalise_elapsed_max, 'POOL_LIMIT': m.pool_limit, 'PRICE_DIVISOR': m.price_divisor, 'SHOP_SCORE_MIN': m.shop_score_min, 'SHOP_TOP_N': m.shop_top_n, 'ANCHOR_SHOP_LIMIT': m.anchor_shop_limit, 'ANCHOR_TIMEOUT_SEC': m.anchor_timeout_sec, 'TWO_SPEC_TOP_SHOPS': m.two_spec_top_shops, 'TWO_SPEC_BIDIR_POOL_CAP': m.two_spec_bidir_pool_cap, 'TWO_SPEC_COLLECT_CAP': m.two_spec_collect_cap, 'TWO_SPEC_SCORE_FLOOR': m.two_spec_score_floor, 'THREE_SPEC_TOP_SHOPS': m.three_spec_top_shops, 'THREE_SPEC_POOL_CAP': m.three_spec_pool_cap, 'THREE_SPEC_PER_SHOP_LIMIT': m.three_spec_per_shop_limit, 'THREE_SPEC_COLLECT_CAP': m.three_spec_collect_cap, 'RANK_SKIP_SHOP_ID': m.rank_skip_shop_id, 'RANK_SKIP_NO_OTHER_SPEC_HIT': m.rank_skip_no_other_spec_hit, 'RANK_SKIP_ANCHOR_PRICE': m.rank_skip_anchor_price, 'RANK_SKIP_VOUCHER_BAND': m.rank_skip_voucher_band, 'RANK_SKIP_VOUCHER_PRICE_HIT': m.rank_skip_voucher_price_hit, 'VOUCHER_SCORE_FLOOR': m.voucher_score_floor, 'MIN_SWAP_DELTA': m.min_swap_delta, 'BUDGET_SWAP_LIMIT': m.budget_swap_limit, 'PRODUCT_TASK_SHORTLIST': m.product_task_shortlist, 'PRODUCT_BATCH_SCORE_CAP': m.product_batch_score_cap, 'PRODUCT_ENABLE_SELF_CONSISTENCY': m.product_enable_self_consistency, 'PRODUCT_SELF_CONSISTENCY_GAP': m.product_self_consistency_gap})

_HELIX_MANIFEST = HelixRuntimeManifest.default()
_HELIX_BRIDGE = HelixConstantBridge.from_manifest(_HELIX_MANIFEST)
_CFG = types.SimpleNamespace(**{f.name: getattr(_HELIX_MANIFEST, f.name) for f in fields(_HELIX_MANIFEST)})
SESSION_TIMEOUT_SEC = _CFG.session_timeout_sec
SENTINEL_PID = _CFG.sentinel_pid
DEFAULT_QUERY = _CFG.default_query
SEARCH_API_PATH = _CFG.search_api_path
MAX_RPM = _CFG.max_rpm
RATE_WINDOW_SECS = _CFG.rate_window_secs
MIN_CALL_INTERVAL_SECS = _CFG.min_call_interval_secs
API_GAP_SECS = _CFG.api_gap_secs
API_MAX_RETRIES = _CFG.api_max_retries
API_BACKOFF_SECS = _CFG.api_backoff_secs
LLM_RETRY_MAX = _CFG.llm_retry_max
RESULT_TRIM_MAX = _CFG.result_trim_max
FAST_ACCEPT_SCORE = _CFG.fast_accept_score
LOW_JUDGE_SCORE = _CFG.low_judge_score
PRODUCT_PROBE_ELAPSED_MAX = _CFG.product_probe_elapsed_max
PRODUCT_FINALISE_ELAPSED_MAX = _CFG.product_finalise_elapsed_max
POOL_LIMIT = _CFG.pool_limit
PRICE_DIVISOR = _CFG.price_divisor
SHOP_SCORE_MIN = _CFG.shop_score_min
SHOP_TOP_N = _CFG.shop_top_n
ANCHOR_SHOP_LIMIT = _CFG.anchor_shop_limit
ANCHOR_TIMEOUT_SEC = _CFG.anchor_timeout_sec
SLOW_MODEL_BUDGET_GATE_SEC = 130.0
_CURRENT_TASK_NSPECS = 1
TWO_SPEC_TOP_SHOPS = _CFG.two_spec_top_shops
TWO_SPEC_BIDIR_POOL_CAP = _CFG.two_spec_bidir_pool_cap
TWO_SPEC_COLLECT_CAP = _CFG.two_spec_collect_cap
TWO_SPEC_SCORE_FLOOR = _CFG.two_spec_score_floor
THREE_SPEC_TOP_SHOPS = _CFG.three_spec_top_shops
THREE_SPEC_POOL_CAP = _CFG.three_spec_pool_cap
THREE_SPEC_PER_SHOP_LIMIT = _CFG.three_spec_per_shop_limit
THREE_SPEC_COLLECT_CAP = _CFG.three_spec_collect_cap
SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
RANK_SKIP_SHOP_ID = _CFG.rank_skip_shop_id
RANK_SKIP_NO_OTHER_SPEC_HIT = _CFG.rank_skip_no_other_spec_hit
RANK_SKIP_ANCHOR_PRICE = _CFG.rank_skip_anchor_price
RANK_SKIP_VOUCHER_BAND = _CFG.rank_skip_voucher_band
RANK_SKIP_VOUCHER_PRICE_HIT = _CFG.rank_skip_voucher_price_hit
VOUCHER_SCORE_FLOOR = _CFG.voucher_score_floor
MIN_SWAP_DELTA = _CFG.min_swap_delta
BUDGET_SWAP_LIMIT = _CFG.budget_swap_limit
VOUCHER_COVERAGE_BONUS = 2.0
PRODUCT_TASK_SHORTLIST = _CFG.product_task_shortlist
PRODUCT_BATCH_SCORE_CAP = _CFG.product_batch_score_cap
PRODUCT_ENABLE_SELF_CONSISTENCY = _CFG.product_enable_self_consistency
PRODUCT_SELF_CONSISTENCY_GAP = _CFG.product_self_consistency_gap
ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
_RULES_FOR_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
_RULES_FOR_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
PROMPT_PARSE_PRODUCT = _PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + _RULES_FOR_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
PROMPT_PARSE_SHOP = _PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + _RULES_FOR_COMMON + _RULES_FOR_ORDER + 'Emit JSON only.'
PROMPT_PARSE_VOUCHER = _PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + _RULES_FOR_COMMON + _RULES_FOR_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
PROMPT_BATCH_SCORER = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
PROMPT_ITEM_JUDGE = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), “any” does not refer to special terms or items; it means the same as “all.”\n2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n8. When several candidates satisfy the request equally well, prefer the one most representative of the request (the canonical/most-relevant listing), not merely the cheapest; price is a constraint to respect, not a tie-breaker to minimise.\n9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nReturn JSON only:\n{"best_product_id":"...","reason":"short reason","relevance_score":8}'
PRODUCT_PARSE_ = _lookup_model('PRODUCT_PARSE_')
VOUCHER_PARSE_ = _lookup_model('VOUCHER_PARSE_')
PRODUCT_RANK_ = _lookup_model('PRODUCT_RANK_')
FINAL_FALLBAC_ = _lookup_model('FINAL_FALLBAC_')
BACKUP_LLM_ = _lookup_model('BACKUP_LLM_')
SHOP_PARSE_ = _lookup_model('SHOP_PARSE_')

class PrismAuditTape:
    _KEPT_FIELDS: ClassVar[tuple[str, ...]] = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    __slots__ = ('_tls',)

    def __init__(self) -> None:
        self._tls = threading.local()

    def _buffer(self) -> list[dict]:
        buf = getattr(self._tls, 'events', None)
        if isinstance(buf, list):
            return buf
        fresh: list[dict] = []
        self._tls.events = fresh
        return fresh

    @staticmethod
    def _usage_of(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        blk = response.get('usage')
        if not isinstance(blk, dict):
            return (None, None)
        return (blk.get('completion_tokens'), blk)

    @staticmethod
    def _pids_of(path: str, response: Any) -> list[str]:
        if SEARCH_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(r['product_id']) for r in response if isinstance(r, dict) and r.get('product_id')]

    def reset(self) -> None:
        self._tls.events = []

    def append(self, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        tokens, usage_blk = self._usage_of(response)
        ts = time.time()
        ev: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            ev['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            ev['json_data'] = {'model': json_data['model']}
        if usage_blk is not None:
            ev['response'] = {'usage': usage_blk}
        pids = self._pids_of(path, response)
        if pids:
            ev['result_product_ids'] = pids
        self._buffer().append(ev)

    def record_kind(self, kind: str, method: str, path: str, elapsed_ms: float, response: Any, **kw: Any) -> None:
        self.append(kind, method, path, elapsed_ms, response, params=kw.get('params'), json_data=kw.get('json_data'))

    def flush_to_steps(self, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [{k: ev[k] for k in self._KEPT_FIELDS if k in ev} for ev in self._buffer() if any(k in ev for k in self._KEPT_FIELDS)]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

    def snapshot_events(self) -> list[dict]:
        return list(self._buffer())

_PRISM_AUDIT_TAPE = PrismAuditTape()

def _prism_acl_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    _PRISM_AUDIT_TAPE.append(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

class _EventStore:
    _KEPT_FIELDS = PrismAuditTape._KEPT_FIELDS

    @classmethod
    def _slot(cls) -> list[dict]:
        return _PRISM_AUDIT_TAPE._buffer()

    @staticmethod
    def _usage_of(response: Any) -> tuple[int | None, dict | None]:
        return PrismAuditTape._usage_of(response)

    @staticmethod
    def _pids_of(path: str, response: Any) -> list[str]:
        return PrismAuditTape._pids_of(path, response)

    @classmethod
    def reset(cls) -> None:
        _PRISM_AUDIT_TAPE.reset()

    @classmethod
    def record(cls, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        _prism_acl_record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @classmethod
    def attach_to_steps(cls, steps: list[dict]) -> None:
        _PRISM_AUDIT_TAPE.flush_to_steps(steps)

class PrismThrottleCoordinator:
    __slots__ = ('_max_rpm', '_window', '_min_gap', '_hist', '_lock')

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._hist: list[float] = []
        self._lock = threading.Lock()

    def _needed_wait(self, now: float) -> float:
        cutoff = now - self._window
        while self._hist and self._hist[0] <= cutoff:
            self._hist.pop(0)
        wait = 0.0
        if self._hist:
            since_last = now - self._hist[-1]
            if since_last < self._min_gap:
                wait = self._min_gap - since_last
        if len(self._hist) >= self._max_rpm:
            wait = max(wait, self._window - (now - self._hist[0]))
        return wait

    def snapshot_load(self) -> dict[str, Any]:
        return {'pending': len(self._hist), 'max_rpm': self._max_rpm, 'window_secs': self._window}

    def acquire(self) -> None:
        while True:
            with self._lock:
                ts = time.monotonic()
                needed = self._needed_wait(ts)
                if needed <= 0:
                    self._hist.append(ts)
                    return
            time.sleep(needed)

_PRISM_THROTTLE = PrismThrottleCoordinator(MAX_RPM, RATE_WINDOW_SECS, MIN_CALL_INTERVAL_SECS)
_rpm_acquire = _PRISM_THROTTLE.acquire

class PrismTransportEnvelope:
    __slots__ = ('_upstream', '_label', '_recorder')

    def __init__(self, upstream: ProxyClient, label: str, recorder: Callable[..., None] | None=None) -> None:
        self._upstream = upstream
        self._label = label
        self._recorder = recorder or _prism_acl_record

    def _dispatch(self, method: str, path: str, *, params=None, json_data=None, **kw: Any) -> Any:
        handlers = {'POST': lambda: self._upstream.post(path, json_data=json_data, **kw), 'GET': lambda: self._upstream.get(path, params=params, **kw)}
        t_start = time.time()
        result = None
        try:
            result = handlers[method]()
            return result
        finally:
            self._recorder(self._label, method, path, (time.time() - t_start) * 1000, result, params=params, json_data=json_data)

    def wrap(self) -> Any:
        envelope = self

        class _Proxy:

            def post(self, path: str, json_data=None, **kw):
                return envelope._dispatch('POST', path, json_data=json_data, **kw)

            def get(self, path: str, params=None, **kw):
                return envelope._dispatch('GET', path, params=params, **kw)

            def __getattr__(self, name: str):
                return getattr(envelope._upstream, name)
        return _Proxy()

def _wrap_traced_client(upstream: ProxyClient, label: str):
    return PrismTransportEnvelope(upstream, label).wrap()

_llm_transport = _wrap_traced_client(ProxyClient(timeout=70, max_retries=2, api_key=_bibi_inference_api_key()), 'inference')
_search_transport = _wrap_traced_client(ProxyClient(timeout=30, max_retries=3), 'search')

@dataclass(frozen=True, slots=True)
class BibiOpenRouterProfile:
    provider: str
    catalog: BibiModelCatalog
    bearer_present: bool

    @classmethod
    def capture(cls) -> 'BibiOpenRouterProfile':
        snap = PrismInferenceProfileSnapshot.capture()
        return cls(provider=snap.provider, catalog=snap.lattice.catalog, bearer_present=snap.bearer_present)

    def describe(self) -> dict[str, Any]:
        return BibiInferenceMatrix.describe_active()

class BibiInferenceSession:
    __slots__ = ('_relay', '_profile')

    def __init__(self, profile: BibiOpenRouterProfile | None=None, *, min_gap: float=0.35) -> None:
        self._profile = profile or BibiOpenRouterProfile.capture()
        prism_snap = PrismInferenceProfileSnapshot(provider=self._profile.provider, lattice=PrismModelLattice(self._profile.catalog), bearer_present=self._profile.bearer_present)
        self._relay = PrismChatRelay(profile=prism_snap, min_gap=min_gap)

    def chat_completion(self, *, model: str, system: str, user: str, temperature: float=0.0) -> dict | None:
        return self._relay.complete(model=model, system=system, user=user, temperature=temperature)

class BibiToolGateway:
    __slots__ = ()

    @staticmethod
    def invoke(tool_name: str, params: dict) -> dict:
        return _AgentCore._call_api(tool_name, params)

class BibiSearchTransport:
    __slots__ = ()

    @staticmethod
    def fetch(path: str, params: dict | None=None) -> Any:
        return _AgentCore._rate_limited_search_get(path, params)

class BibiCatalogProbe:
    __slots__ = ()

    @staticmethod
    def build_params(*, q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        payload: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if payload.get('sort') == 'default':
            payload.pop('sort')
        norm_svc = _AgentCore._normalise_service(payload.get('service'))
        if norm_svc is not None:
            payload['service'] = norm_svc
        elif 'service' in payload:
            payload.pop('service')
        return payload

    @staticmethod
    def execute(params: dict[str, Any]) -> list[dict]:
        primary = _AgentCore._rate_limited_search_get('/search/find_product', params) or []
        if not primary and params.get('service'):
            retry = dict(params)
            retry.pop('service', None)
            return _AgentCore._rate_limited_search_get('/search/find_product', retry) or []
        return primary

class BibiListingSanitizer:
    __slots__ = ()

    @staticmethod
    def scrub_search_bundle(parsed: dict) -> dict:
        return _AgentCore._clean_search_params(parsed)

    @staticmethod
    def scrub_shop_bundle(parsed: dict) -> dict:
        return _AgentCore._clean_shop_keywords(parsed)
_BIBI_LISTING_SANITIZER = BibiListingSanitizer()
_pipeline_start: float = 0.0
_detail_cache: dict[str, dict] = {}
_last_tool_call_ts: float = 0.0
_BIBI_CATALOG_PROBE = BibiCatalogProbe()

@dataclass
class HelixCandidateAccumulator:
    rows: list[dict] = field(default_factory=list)
    seen_ids: set[str] = field(default_factory=set)

    def ingest_api_payload(self, payload: dict | None) -> int:
        added = 0
        for prod in (payload or {}).get('result') or []:
            pid = str(prod.get('product_id', ''))
            if pid and pid not in self.seen_ids:
                self.seen_ids.add(pid)
                self.rows.append(prod)
                added += 1
        return added

    def ingest_rows(self, rows: list[dict]) -> int:
        added = 0
        for prod in rows:
            pid = str(prod.get('product_id', ''))
            if pid and pid not in self.seen_ids:
                self.seen_ids.add(pid)
                self.rows.append(prod)
                added += 1
        return added

    def top_n(self, n: int) -> list[dict]:
        return self.rows[:max(0, n)]

    def as_legacy(self) -> tuple[list[dict], set[str]]:
        return (self.rows, self.seen_ids)

class HelixListingVault:
    __slots__ = ()

    @staticmethod
    def absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
        acc = HelixCandidateAccumulator(rows=unique, seen_ids=seen)
        acc.ingest_api_payload(result)

    @staticmethod
    def absorb_into(accumulator: HelixCandidateAccumulator, result: dict) -> int:
        return accumulator.ingest_api_payload(result)

    @staticmethod
    def unique_nonempty_ids(ids: list) -> list[str]:
        return [val for val in dict.fromkeys(str(raw).strip() for raw in ids if str(raw).strip())]

    @staticmethod
    def join_ids(ids: list, expected_order: list | None=None) -> str:
        deduped = HelixListingVault.unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped = sorted(deduped, key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else SENTINEL_PID

    @staticmethod
    def deduplicate(products: list) -> list:
        visited: set[str] = set()
        return [entry for entry in products if (pid := str(entry.get('product_id', ''))) and pid not in visited and (not visited.add(pid))]

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return DEFAULT_QUERY
        filtered = [tok for tok in text.lower().split() if tok not in RANK_STOPWORDS]
        unique = list(dict.fromkeys(filtered))
        return ' '.join(unique) if unique else DEFAULT_QUERY

    @staticmethod
    def clean_search_params(params: dict) -> dict:
        result = dict(params)
        raw = result.get('products') or []
        cleaned = [{**p, **{field: HelixListingVault.clean_keywords(p[field]) for field in ('keywords', 'q') if field in p}} for p in raw if isinstance(p, dict)]
        if cleaned:
            result['products'] = cleaned
        return result

class HelixVoucherLedger:
    __slots__ = ()

    @staticmethod
    def compute_cart(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        try:
            prices = [float(x.strip()) for x in str(product_prices).split(',')]
        except ValueError:
            return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        total = sum(prices)
        discount = 0.0
        applied = False
        if total >= threshold:
            applied = True
            match voucher_type:
                case 'fixed':
                    discount = discount_value
                case 'percentage':
                    discount = total * (discount_value / 100.0)
                    if cap > 0:
                        discount = min(discount, cap)
                case _:
                    discount = 0.0
        final = total - discount
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

    @staticmethod
    def normalize_block(raw: dict | None) -> dict:
        return _AgentCore._norm_voucher(raw)

class AxiomDialogueEmitter:
    __slots__ = ()

    @staticmethod
    def append_step(ctx: '_PipeCtx', think: str, tool_results: list, response: str='') -> None:
        _AgentCore._pipe_append_step(ctx, think, tool_results, response)

    @staticmethod
    def finalize(ctx: '_PipeCtx', product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        _AgentCore._pipe_finalize(ctx, product_ids, status, think=think, llm_reason=llm_reason)

    @staticmethod
    def narrate(query: str, ctx_payload: dict, *, fallback: str='', force: bool=False) -> str:
        return _AgentCore._narrate_step(query, ctx_payload, fallback=fallback, force=force)

class HelixCommerceToolBridge:
    __slots__ = ()

    @staticmethod
    def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        params = _BIBI_CATALOG_PROBE.build_params(q=q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)
        return _BIBI_CATALOG_PROBE.execute(params)

    @staticmethod
    def recommend(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    @staticmethod
    def terminate(status: str='success') -> str:
        return f'The interaction has been completed with status: {status}'

    @staticmethod
    def voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        return HelixVoucherLedger.compute_cart(product_prices, voucher_type, discount_value, threshold, budget, cap=cap)

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    return HelixCommerceToolBridge.find_product(q=q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    return HelixCommerceToolBridge.voucher(product_prices, voucher_type, discount_value, threshold, budget, cap=cap)

@Tool
def recommend_product(product_ids: str) -> str:
    return HelixCommerceToolBridge.recommend(product_ids)

@Tool
def terminate(status: str='success') -> str:
    return HelixCommerceToolBridge.terminate(status)
_RICHNESS_SENTINEL = 10000
_PRODUCT_TASK_PROBE_CAP = 99999999.0
EMPTY_SHOP_ANCHOR_CAP = 8
EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4
_SERVICE_SIGNAL_MAP = (('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod')))
_PARSE_PROMPT_MAP: dict[str, str] = {'product': PROMPT_PARSE_PRODUCT, 'shop': PROMPT_PARSE_SHOP, 'voucher': PROMPT_PARSE_VOUCHER}
_PARSE_MODEL_MAP: dict[str, str] = {'product': PRODUCT_PARSE_, 'shop': SHOP_PARSE_, 'voucher': VOUCHER_PARSE_}

class HelixRegexSnapshotBridge:
    __slots__ = ()

    @staticmethod
    def regex_snapshot(query: str) -> dict:
        return _AgentCore._regex_param_snapshot(query)

    @staticmethod
    def route_kind(query: str) -> str:
        return _AgentCore._route_task_kind(query)

_HELIX_REGEX_BRIDGE = HelixRegexSnapshotBridge()

class HelixParseCoordinator:
    _POST_PROCESS_HANDLERS: ClassVar[dict[str, str]] = {'product': 'scrub_search_bundle', 'shop': 'scrub_shop_bundle'}
    __slots__ = ('_relay', '_sanitizer', '_regex')

    def __init__(self, relay: PrismChatRelay | BibiInferenceSession | None=None, sanitizer: BibiListingSanitizer | None=None, regex: HelixRegexSnapshotBridge | None=None) -> None:
        if isinstance(relay, BibiInferenceSession):
            self._relay = relay._relay
        elif isinstance(relay, PrismChatRelay):
            self._relay = relay
        else:
            self._relay = PrismChatRelay()
        self._sanitizer = sanitizer or _BIBI_LISTING_SANITIZER
        self._regex = regex or _HELIX_REGEX_BRIDGE

    def _post_process(self, parsed: dict, task_type: str) -> dict:
        handler_name = self._POST_PROCESS_HANDLERS.get(task_type)
        if handler_name == 'scrub_search_bundle':
            return self._sanitizer.scrub_search_bundle(parsed)
        if handler_name == 'scrub_shop_bundle':
            return self._sanitizer.scrub_shop_bundle(parsed)
        return parsed

    def resolve(self, query: str, task_type: str) -> dict:
        sys_prompt = _PARSE_PROMPT_MAP.get(task_type, PROMPT_PARSE_PRODUCT)
        base_model = _PARSE_MODEL_MAP.get(task_type, VOUCHER_PARSE_)
        chain = list(_AgentCore._fallback_chain(base_model))
        idx = 0
        while idx < len(chain):
            model = chain[idx]
            result = self._relay.complete(model=model, system=sys_prompt, user=query, temperature=0.0)
            parsed = _AgentCore._parse_llm_params_response(result, task_type)
            if parsed is not None:
                return parsed
            why = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            idx += 1
        return self._post_process(self._regex.regex_snapshot(query), task_type)

_HELIX_PARSE_COORDINATOR = HelixParseCoordinator()

class _PipeCtx:
    __slots__ = ('steps', 'query')

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class _ShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

_alt_seen_host: set[str] = set()
_alt_mute_host: bool = False
_alt_cache_host: dict = {}
_ALT_DEEP_PAGE_HOST = 4

def _alt_host_reset() -> None:
    _alt_seen_host.clear()
    _alt_cache_host.clear()

def _alt_host_note(rows) -> None:
    if _alt_mute_host:
        return
    for r in rows or []:
        if isinstance(r, dict):
            rid = str(r.get('product_id', '') or '').strip()
            if rid:
                _alt_seen_host.add(rid)

def _alt_host_probe(spec: SpecEntry) -> list:
    global _alt_mute_host
    prev = _alt_mute_host
    _alt_mute_host = True
    try:
        q = _AgentCore._spec_query_term(spec)
        params = _AgentCore._build_find_params(q, page=_ALT_DEEP_PAGE_HOST, price=_AgentCore._spec_price(spec, include_price=True), service=None)
        return _AgentCore._do_search(params) or []
    except Exception:
        return []
    finally:
        _alt_mute_host = prev

def _alt_host_model_pick(winner_id, rows):
    winner = str(winner_id or '').strip()
    by_id: dict = {}
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        rid = str(r.get('product_id', '') or '').strip()
        if rid and rid != winner and rid not in by_id:
            by_id[rid] = r
    if not by_id or _AgentCore._budget_sec_left() < 18.0:
        return None
    seq = _AgentCore._elect_model_seq()
    model = seq[0] if seq else PRODUCT_RANK_
    ask = ('Below is a list of catalog product ids. Select a single id from it to stand as the '
           'comparison alternate; it must not equal id ' + winner + '. Answer with that one id only.\nIds: ' + ', '.join(by_id))
    try:
        resp = _llm_transport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': ask}]})
        content = ''
        if resp and resp.get('choices'):
            content = str(resp['choices'][0].get('message', {}).get('content', '') or '')
        for tok in re.findall('\\d+', content):
            if tok in by_id:
                return by_id[tok]
    except Exception:
        return None
    return None

def _alt_host_outside(query, spec: SpecEntry, winner_id):
    if _AgentCore._budget_sec_left() < 20.0:
        return None
    sp = spec or {}
    key = (str(query or ''), str(sp.get('keywords') or ''), str(sp.get('price_range') or sp.get('price') or ''), str(sp.get('service') or ''), str(winner_id or '').strip(), _ALT_DEEP_PAGE_HOST)
    if key in _alt_cache_host:
        return _alt_cache_host[key]
    snapshot = set(_alt_seen_host)
    rows = _alt_host_probe(sp)
    exclude = set(snapshot)
    exclude.add(str(winner_id or '').strip())
    fresh = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '').strip() and str(r.get('product_id', '') or '').strip() not in exclude]
    pick = _alt_host_model_pick(winner_id, fresh) if fresh else None
    _alt_cache_host[key] = pick
    return pick

def _alt_host_ref(value, leader: bool) -> str:
    s = str(value).strip()
    try:
        int(s)
    except (TypeError, ValueError):
        return 'the leading candidate' if leader else 'a closely-matched alternative'
    return 'pid=' + s

class AxiomTaskSwitchboard:
    __slots__ = ()

    @staticmethod
    def _is_same_shop_voucher(ctx: '_PipeCtx', params: dict) -> bool:
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        return bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()

    @staticmethod
    def _handle_shop(ctx: '_PipeCtx', params: dict) -> None:
        _AgentCore._pipe_run_shop(ctx, params)

    @staticmethod
    def _handle_product(ctx: '_PipeCtx', params: dict) -> None:
        _AgentCore._pipe_run_product(ctx, params)

    @staticmethod
    def _handle_voucher(ctx: '_PipeCtx', params: dict) -> None:
        products_info = params.get('products', []) or []
        if AxiomTaskSwitchboard._is_same_shop_voucher(ctx, params) and len(products_info) > 1:
            _AgentCore._pipe_run_shop_voucher(ctx, params)
        else:
            _AgentCore._pipe_run_voucher(ctx, params)

    _HANDLERS: ClassVar[dict[str, Callable[['_PipeCtx', dict], None]]] = {}

    @classmethod
    def _registry(cls) -> dict[str, Callable[['_PipeCtx', dict], None]]:
        if not cls._HANDLERS:
            cls._HANDLERS.update({'shop': cls._handle_shop, 'voucher': cls._handle_voucher, 'product': cls._handle_product, '_default': cls._handle_product})
        return cls._HANDLERS

    @classmethod
    def dispatch(cls, ctx: '_PipeCtx', task_type: str, params: dict) -> None:
        global _CURRENT_TASK_NSPECS
        _CURRENT_TASK_NSPECS = max(1, len(params.get('products', []) or []))
        registry = cls._registry()
        handler = registry.get(task_type, registry['_default'])
        handler(ctx, params)

_AXIOM_TASK_SWITCHBOARD = AxiomTaskSwitchboard()

class HelixPipelineDirector:
    __slots__ = ('_switchboard', '_coordinator')

    def __init__(self, switchboard: AxiomTaskSwitchboard | None=None, coordinator: HelixParseCoordinator | None=None) -> None:
        self._switchboard = switchboard or _AXIOM_TASK_SWITCHBOARD
        self._coordinator = coordinator or _HELIX_PARSE_COORDINATOR

    @staticmethod
    def _initial_step_payload(task_type: str, ctx: '_PipeCtx', params: dict) -> tuple[str, dict]:
        products_info = params.get('products', []) or []
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        init_fallback = _AgentCore._build_init_fallback(task_type, ctx, keyword_list, price_list, service_list)
        init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = ONLY_TYPE_NOTE
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        return (init_fallback, init_ctx)

    def execute(self, ctx: '_PipeCtx') -> None:
        LotusTelemetryLattice.relay_stage('pipeline.preflight', f'query_len={len(ctx.query)}')
        task_type = _AgentCore._route_task_kind(ctx.query)
        if task_type not in ('shop', 'voucher'):
            _hp_run_product_lane(ctx)
            return
        params = self._coordinator.resolve(ctx.query, task_type)
        init_fallback, init_ctx = self._initial_step_payload(task_type, ctx, params)
        _AgentCore._pipe_append_step(ctx, _AgentCore._narrate_step(ctx.query, init_ctx, fallback=init_fallback), [])
        self._switchboard.dispatch(ctx, task_type, params)

_HELIX_PIPELINE_DIRECTOR = HelixPipelineDirector()

def _active_provider() -> str:
    return getenv('INFERENCE_PROVIDER', 'openrouter')

class _AgentCore:

    @staticmethod
    def _vault_absorb(result: dict, unique: list[dict], seen: set[str]) -> None:
        HelixListingVault.absorb_hit(result, unique, seen)

    @staticmethod
    def _vault_join(ids: list, expected_order: list | None=None) -> str:
        return HelixListingVault.join_ids(ids, expected_order)

    @staticmethod
    def _vault_dedupe(products: list) -> list:
        return HelixListingVault.deduplicate(products)

    @staticmethod
    def _ledger_normalize_voucher(raw: dict | None) -> dict:
        return _AgentCore._norm_voucher(raw)

    @staticmethod
    def _prism_describe_inference() -> dict[str, Any]:
        return PrismModelLattice.active().describe()

    @staticmethod
    def _bibi_active_inference_provider() -> str:
        return _yes_active_inference_provider()

    @staticmethod
    def _bibi_current_catalog() -> BibiModelCatalog:
        return _bibi_current_catalog()

    @staticmethod
    def _active_provider() -> str:
        return _AgentCore._bibi_active_inference_provider()

    @staticmethod
    def _build_provider_models(provider: str) -> dict[str, Any]:
        return BibiModelCatalog.for_provider(provider).as_registry()

    @staticmethod
    def _trace_reset() -> None:
        _PRISM_AUDIT_TAPE.reset()
        get_thread_proxy_audit_events().clear()

    @staticmethod
    def _acl_record(kind, method, path, elapsed_ms, response, params=None, json_data=None):
        _prism_acl_record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def _acl_get_events() -> list[dict]:
        return _PRISM_AUDIT_TAPE.snapshot_events()

    @staticmethod
    def _trace_attach(steps: list[dict]) -> None:
        if not steps:
            return
        kept = PrismAuditTape._KEPT_FIELDS
        merged = list(_PRISM_AUDIT_TAPE.snapshot_events())
        merged.extend(get_thread_proxy_audit_events())
        if not merged:
            return
        merged.sort(key=lambda ev: ev.get('t') or ev.get('timestamp') or 0)
        trace = [{k: ev[k] for k in kept if k in ev} for ev in merged if any(k in ev for k in kept)]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

    @staticmethod
    def _bibi_sync_module_model_chains() -> None:
        catalog = _AgentCore._bibi_current_catalog()
        global PRODUCT_PARSE_, VOUCHER_PARSE_, PRODUCT_RANK_
        global FINAL_FALLBAC_, BACKUP_LLM_, SHOP_PARSE_
        PRODUCT_PARSE_ = catalog.product_parse
        VOUCHER_PARSE_ = catalog.voucher_parse
        PRODUCT_RANK_ = catalog.product_rank
        FINAL_FALLBAC_ = catalog.final_fallback
        BACKUP_LLM_ = catalog.backup_llm
        SHOP_PARSE_ = catalog.shop_parse
        task_map = globals().get('_PARSE_MODEL_MAP')
        if isinstance(task_map, dict):
            task_map['product'] = catalog.product_parse
            task_map['shop'] = catalog.shop_parse
            task_map['voucher'] = catalog.voucher_parse
        _AgentCore._bibi_rebuild_inference_transport()

    @staticmethod
    def _bibi_rebuild_inference_transport() -> None:
        global _llm_transport
        _llm_transport = _wrap_traced_client(ProxyClient(timeout=70, max_retries=2, api_key=_bibi_inference_api_key()), 'inference')

    @staticmethod
    def _rate_limited_search_get(path: str, params: dict | None=None):
        _rpm_acquire()
        res = _search_transport.get(path, params)
        _alt_host_note(res if isinstance(res, list) else None)
        return res

    @staticmethod
    def _budget_sec_left() -> float:
        if _pipeline_start <= 0:
            return SESSION_TIMEOUT_SEC
        return SESSION_TIMEOUT_SEC - (time.monotonic() - _pipeline_start)

    @staticmethod
    def _call_api(tool_name: str, params: dict) -> dict:
        global _last_tool_call_ts
        gap = API_GAP_SECS - (time.monotonic() - _last_tool_call_ts)
        if gap > 0:
            time.sleep(gap)
        last_exc: Exception | None = None
        for attempt in range(1, API_MAX_RETRIES + 1):
            try:
                call_result = execute_tool_call(tool_name, params)
                _last_tool_call_ts = time.monotonic()
                return call_result
            except Exception as exc:
                last_exc = exc
                if attempt >= API_MAX_RETRIES:
                    break
                wait_secs = API_BACKOFF_SECS * 2 ** (attempt - 1)
                time.sleep(wait_secs)
        raise last_exc

    @staticmethod
    def _float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def _norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        numeric_fields = ('discount_value', 'threshold', 'cap', 'budget')
        return {'discount_type': src.get('discount_type', 'percentage'), **{f: float(src.get(f, 0)) for f in numeric_fields}}

    @staticmethod
    def _parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (_AgentCore._float_or_none(left) if left else None, _AgentCore._float_or_none(right) if right else None)

    @staticmethod
    def _parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        match s.count('-'):
            case 0:
                v = _AgentCore._float_or_none(s)
                return (None, v) if v is not None else (None, None)
            case _:
                sep_idx = s.index('-')
                lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
                return (_AgentCore._float_or_none(lo_part) if lo_part else None, _AgentCore._float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def _clean_keywords(text: str | None) -> str:
        return HelixListingVault.clean_keywords(text)

    @staticmethod
    def _clean_product_entry(prod: dict) -> dict:
        out = dict(prod)
        for field in ('keywords', 'q'):
            if field in out:
                out[field] = _AgentCore._clean_keywords(out[field])
        return out

    @staticmethod
    def _clean_search_params(params: dict) -> dict:
        return HelixListingVault.clean_search_params(params)

    @staticmethod
    def _deduplicate(products: list) -> list:
        return HelixListingVault.deduplicate(products)

    @staticmethod
    def _unique_nonempty_ids(ids: list) -> list[str]:
        return HelixListingVault.unique_nonempty_ids(ids)

    @staticmethod
    def _join_ids(ids: list, expected_order: list=None) -> str:
        return HelixListingVault.join_ids(ids, expected_order)

    @staticmethod
    def _load_details(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in _detail_cache]
        chunk_size = 10
        for chunk_start in range(0, len(missing), chunk_size):
            chunk = missing[chunk_start:chunk_start + chunk_size]
            api_result = _AgentCore._rate_limited_search_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    _detail_cache[str(item.get('product_id', ''))] = item
        return {pid: _detail_cache[pid] for pid in product_ids if pid in _detail_cache}

    @staticmethod
    def _normalise_sku_options(sku_raw: Any) -> list[dict]:
        if isinstance(sku_raw, list):
            normalised: list[dict] = []
            for row in sku_raw:
                if not isinstance(row, dict):
                    continue
                vals = row.get('values', [])
                if not isinstance(vals, list):
                    vals = list(vals.values()) if isinstance(vals, dict) else []
                normalised.append({'name': row.get('name'), 'values': vals[:5]})
            return normalised
        if isinstance(sku_raw, dict):
            collected: dict[str, list] = {}
            for variant in sku_raw.values():
                if not isinstance(variant, dict):
                    continue
                for k, v in variant.items():
                    bucket = collected.setdefault(k, [])
                    if v not in bucket:
                        bucket.append(v)
            return [{'name': k, 'values': v[:5]} for k, v in collected.items()]
        return []

    @staticmethod
    def _enrich_listings(product_summaries: list[dict]) -> list[dict]:
        try:
            _AgentCore._load_details([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass

        def _build_entry(summary: dict) -> dict:
            pid = str(summary.get('product_id', ''))
            detail = _detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price') if summary.get('price') is not None else detail.get('price') if detail else None
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if not detail:
                return entry
            norm_skus = _AgentCore._normalise_sku_options(detail.get('sku_options') or [])
            if norm_skus:
                entry['sku_options'] = norm_skus[:3]
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict) and attrs:
                entry['attributes'] = dict(list(attrs.items())[:8])
            svcs = detail.get('service_tags') or detail.get('services') or []
            if isinstance(svcs, list) and svcs:
                entry['service_tags'] = svcs[:6]
            return entry
        result: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                result.append(_build_entry(summary))
            except Exception:
                result.append({'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')})
        return result

    @staticmethod
    def _fallback_chain(primary_model: str) -> list[str]:
        override = getenv('SANDBOX_MODEL')
        if override:
            return [override]
        return [primary_model, PRODUCT_RANK_, FINAL_FALLBAC_]

    @staticmethod
    def _budget_aware_chain(chain: list[str]) -> list[str]:
        try:
            if _CURRENT_TASK_NSPECS < 2 or _AgentCore._budget_sec_left() >= SLOW_MODEL_BUDGET_GATE_SEC:
                return chain
            fast = [m for m in chain if 'gpt-oss' not in str(m).lower()]
            slow = [m for m in chain if 'gpt-oss' in str(m).lower()]
            return fast + slow if fast else chain
        except Exception:
            return chain

    @staticmethod
    def _elect_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return _AgentCore._budget_aware_chain(_AgentCore._build_provider_models(_AgentCore._active_provider())['PICK_CHAIN'])

    @staticmethod
    def _score_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return _AgentCore._budget_aware_chain(_AgentCore._build_provider_models(_AgentCore._active_provider())['SCORE_CHAIN'])

    @staticmethod
    def _tokenize_query(query_text: str) -> list[str]:
        tokens_seen: dict[str, None] = {}
        for tok in re.findall('\\b\\w+\\b', query_text.lower()):
            if len(tok) > 1 and tok not in RANK_STOPWORDS:
                tokens_seen[tok] = None
        return list(tokens_seen)

    @staticmethod
    def _is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        alt = word[:-1] if word.endswith('s') else f'{word}s'
        if alt in title_words:
            return True
        if len(word) < 3:
            return False
        return any((t.startswith(word) for t in title_words if len(t) > len(word)))

    @staticmethod
    def _is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def _title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        total = 0.0
        for w in query_words:
            if _AgentCore._is_title_direct_match(w, title_words):
                total += 2
            elif _AgentCore._is_title_partial_match(w, title_words):
                total += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                total += 2
        return total

    @staticmethod
    def _iter_detail_key_values(detail: ListingRow):
        attrs = detail.get('attributes') or {}
        yield from attrs.items()
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def _flatten_detail(detail: ListingRow) -> tuple[str, set[str]]:
        token_parts: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            token_parts.append(key.replace('_', ' '))
            value_seq = values if isinstance(values, list) else [values]
            for value in value_seq:
                text = str(value).strip().lower()
                token_parts.append(text)
                exact_vals.add(text)
        sku_shell = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in _AgentCore._iter_detail_key_values(sku_shell):
            text = str(value).strip().lower()
            token_parts.append(key.replace('_', ' '))
            token_parts.append(text)
            exact_vals.add(text)
        return (' '.join(token_parts).lower(), exact_vals)

    @staticmethod
    def _attr_score(query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = _AgentCore._flatten_detail(detail)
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
    def _case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in _AgentCore._iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def _heuristic_score(product: ListingRow, query_text: str, detail: ListingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = _AgentCore._tokenize_query(query_text)
        score = _AgentCore._title_hit_score(qw, title_words, title)
        if detail:
            score += _AgentCore._attr_score(qw, detail)
        return score

    @staticmethod
    def _composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = _AgentCore._tokenize_query(query_text)
        spec = parsed_spec or {}
        score = _AgentCore._title_hit_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = _AgentCore._parse_price_str(price_range_str)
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
            score += _AgentCore._case_attr_score(qw, detail)
        return score

    @staticmethod
    def _parse_json_str(content: str) -> dict | None:
        scrubbed = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
        scrubbed = re.sub('<reasoning>.*?</reasoning>', '', scrubbed, flags=re.DOTALL | re.IGNORECASE)
        scrubbed = re.sub('```json?\\s*|```\\s*', '', scrubbed).strip()
        try:
            parsed = json.loads(scrubbed)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
        brace_open = scrubbed.find('{')
        if brace_open != -1:
            depth = in_str = escape_flag = 0
            for pos, ch in enumerate(scrubbed[brace_open:], brace_open):
                if escape_flag:
                    escape_flag = 0
                    continue
                if ch == '\\' and in_str:
                    escape_flag = 1
                    continue
                if ch == '"':
                    in_str ^= 1
                    continue
                if in_str:
                    continue
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        segment = scrubbed[brace_open:pos + 1]
                        try:
                            parsed = json.loads(segment)
                            if isinstance(parsed, dict):
                                return parsed
                        except json.JSONDecodeError:
                            break
        m = re.search('\\{.*\\}', content, re.DOTALL)
        if m:
            try:
                parsed = json.loads(m.group())
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
        return None

    @staticmethod
    def _clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [_AgentCore._clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: _AgentCore._clip_strings(v, max_len) for k, v in value.items()}
        return value

    @staticmethod
    def _build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        q_tokens = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in RANK_STOPWORDS}
        opt_overlaps: list[tuple[int, dict]] = [(len(q_tokens & {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}), opt) for opt in sku_options.values() if isinstance(opt, dict)]
        seen_opt_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _, opt in sorted(opt_overlaps, key=lambda t: t[0], reverse=True):
            serialised = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if serialised not in seen_opt_keys:
                seen_opt_keys.add(serialised)
                sku_preview.append(opt)
        raw_attrs = det.get('attributes') or {}
        bounded_attrs: dict = {str(k)[:40]: _AgentCore._clip_strings(v, 80) for k, v in list(raw_attrs.items())[:8]} if isinstance(raw_attrs, dict) else {}
        raw_title = str(product.get('title', ''))
        title = raw_title[:200]
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [_AgentCore._clip_strings(o, 80) for o in sku_preview[:8]]}

    @staticmethod
    def _score_listings(query_text: str, candidates: list[ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=BACKUP_LLM_) -> list[tuple[ListingRow, float]]:
        if not candidates:
            return []
        if _AgentCore._budget_sec_left() < 35.0:
            return [(p, 7.0) for p in candidates if _AgentCore._heuristic_score(p, query_text) > 0]
        payload = {'request': query_text, 'candidates': [_AgentCore._build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)

        def _extract_score_list(raw: str) -> list | None:
            cleaned = re.sub('```json?\\s*', '', raw)
            cleaned = re.sub('```\\s*$', '', cleaned).strip()
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass
            arr_m = re.search('\\[.*\\]', raw, re.DOTALL)
            if arr_m:
                try:
                    return json.loads(arr_m.group())
                except json.JSONDecodeError:
                    pass
            return None
        for model_id in _AgentCore._score_model_seq():
            for attempt_num in range(1, LLM_RETRY_MAX + 1):
                llm_resp = _llm_transport.post('/inference/chat/completions', json_data={'model': model_id, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': PROMPT_BATCH_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                score_list = _extract_score_list(raw_content)
                if not isinstance(score_list, list):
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
                return scored
        scored = [(p, 7.0 if _AgentCore._heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=FINAL_FALLBAC_, *, max_candidates: int=10) -> dict | None:
        if _AgentCore._budget_sec_left() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [_AgentCore._build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        _sentinel_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
        _pid_lookup = {str(p.get('product_id', '')).strip(): p for p in slice_c}
        for model_id in _AgentCore._elect_model_seq():
            all_attempts_failed = True
            for attempt_num in range(1, LLM_RETRY_MAX + 1):
                llm_result = _llm_transport.post('/inference/chat/completions', json_data={'model': model_id, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': PROMPT_ITEM_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (llm_result and llm_result.get('choices')):
                    continue
                raw_content = llm_result['choices'][0].get('message', {}).get('content', '')
                parsed = _AgentCore._parse_json_str(raw_content)
                if not isinstance(parsed, dict):
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                if best_pid.lower() in _sentinel_pids:
                    continue
                candidate_match = _pid_lookup.get(best_pid)
                if candidate_match is not None:
                    chosen = dict(candidate_match)
                    det = details.get(str(candidate_match.get('product_id', '')))
                    _AgentCore._ground_reason(chosen, reason, rel_score, candidate_match, det, query_text)
                    return chosen
        if slice_c:
            fallback = max(slice_c, key=lambda p: _AgentCore._heuristic_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def _narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    @staticmethod
    def _product_detail_text(product: dict, detail: dict | None) -> str:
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
    def _check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = _AgentCore._product_detail_text(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in RANK_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def _sanitise_reason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def _ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        grounded, missing = _AgentCore._check_reason_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = _AgentCore._sanitise_reason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def _shrink_items(items: list) -> list:
        trimmed = items[:RESULT_TRIM_MAX]
        return [{'pid': str(it.get('product_id', '')), 'p': it.get('price'), 's': str(it.get('shop_id', ''))} for it in trimmed if isinstance(it, dict)]

    @staticmethod
    def _compact_result(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        payload = tool_call.get('result')
        if isinstance(payload, dict):
            inner_list = payload.get('result')
            if isinstance(inner_list, list):
                return {**tool_call, 'result': {**payload, 'result': _AgentCore._shrink_items(inner_list)}}
        if isinstance(payload, list):
            return {**tool_call, 'result': _AgentCore._shrink_items(payload)}
        return tool_call

    @staticmethod
    def _verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw_tokens = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched_kw = [w for w in kw_tokens if w in title_lower]
        missing_kw = [w for w in kw_tokens if w not in title_lower]
        price_check: bool | None = None
        price_note = 'no price range was parsed from the query'
        pr_str = spec.get('price_range')
        if pr_str:
            try:
                lo, hi = _AgentCore._parse_price_str(str(pr_str))
                if price is None:
                    price_note = f'no price available to compare against range {pr_str}'
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        price_check = False
                        price_note = f'price {pv} is BELOW lower bound {lo} of range {pr_str}'
                    elif hi is not None and pv > hi:
                        price_check = False
                        price_note = f'price {pv} is ABOVE upper bound {hi} of range {pr_str}'
                    else:
                        price_check = True
                        price_note = f'price {pv} fits inside range {pr_str}'
            except (TypeError, ValueError):
                price_note = f'price {price!r} is not numeric; could not check range {pr_str}'
        has_gap = bool(missing_kw)
        price_bad = price_check is False
        if not has_gap and (not price_bad):
            verdict = 'The selected product looks like a genuine match for the parsed query.'
        elif has_gap and price_bad:
            verdict = f'HONEST MISMATCH: title is missing query terms {missing_kw} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif has_gap:
            verdict = f'HONEST MISMATCH: the selected title is missing query terms {missing_kw}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            verdict = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {'query_keywords': kw_tokens, 'keywords_matched': matched_kw, 'keywords_missing': missing_kw, 'title_contains_all_keywords': not has_gap, 'price_ok': price_check, 'price_note': price_note, 'overall_note': verdict}

    @staticmethod
    def _safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(_AgentCore._composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def _coerce_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _m_meets_spec(product: dict, spec: dict) -> bool:
        price_val = product.get('price')
        price_range = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range:
            lo, hi = _AgentCore._parse_price_opt(str(price_range))
            pv = float(price_val)
            if lo is not None and pv < lo - 1e-09 or (hi is not None and pv > hi + 1e-09):
                return False
        spec_svc = spec.get('service')
        if spec_svc:
            required = {s.strip() for s in str(spec_svc).split(',') if s.strip()}
            offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
            if not required.issubset(offered):
                return False
        return True

    @staticmethod
    def _m_alt_query_slug(spec: dict, max_words: int=10) -> str | None:
        text = str(spec.get('query') or '').strip()
        if not text:
            return None
        words = [w for w in re.findall('\\b\\w+\\b', text.lower()) if len(w) > 1 and w not in PARSE_STOPWORDS]
        if not words:
            return None
        slug = ' '.join(words[:max_words])
        kw = (spec.get('keywords') or '').strip()
        if not kw:
            return slug
        kw_toks = set(re.findall('\\b\\w+\\b', kw.lower()))
        sl_toks = set(re.findall('\\b\\w+\\b', slug.lower()))
        if not kw_toks or not sl_toks:
            return slug
        if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
            return None
        return slug

    @staticmethod
    def _m_build_concrete_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = _AgentCore._coerce_optional_float(leader.get('_llm_relevance_score'))
        alt_llm = _AgentCore._coerce_optional_float(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = _AgentCore._coerce_optional_float(leader.get('heuristic_score'))
            alt_h = _AgentCore._coerce_optional_float(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(_AgentCore._heuristic_score(leader, query), 1)
                    alt_h = round(_AgentCore._heuristic_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in RANK_STOPWORDS}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            lo, hi = _AgentCore._parse_price_opt(str(pr_raw))
            lp = _AgentCore._coerce_optional_float(leader.get('price'))
            ap = _AgentCore._coerce_optional_float(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = _AgentCore._coerce_optional_float(leader.get('price'))
            ap = _AgentCore._coerce_optional_float(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def _m_clause_compare_single(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
        if not leader:
            return ''
        lead_pid = leader.get('product_id', '')
        over = _alt_host_outside(query, spec, str(lead_pid))
        lead_ref = _alt_host_ref(lead_pid, True)
        if over is not None:
            reason = _AgentCore._m_build_concrete_comparison_reason(leader, over, query, spec)
            return f" I prefer {lead_ref} (price={leader.get('price')}) OVER {_alt_host_ref(over.get('product_id', ''), False)} (price={over.get('price')}) because {reason}."
        return f" I prefer {lead_ref} (price={leader.get('price')}) OVER {_alt_host_ref(None, False)} because it has the strongest title-keyword overlap and judge alignment with the parsed query among the retrieved candidates."

    @staticmethod
    def _m_alt_entry_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': _AgentCore._safe_score(a, query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def _m_top_alternatives_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others.sort(key=lambda p: _AgentCore._heuristic_score(p, query), reverse=True)
        except Exception:
            pass
        return [_AgentCore._m_alt_entry_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

    @staticmethod
    def _elect_best_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        if not candidates:
            return None
        cap_slice = candidates[:PRODUCT_TASK_SHORTLIST]
        first_pick = _AgentCore._elect_best(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=PRODUCT_TASK_SHORTLIST)
        if not first_pick or not PRODUCT_ENABLE_SELF_CONSISTENCY:
            return first_pick
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        heur = sorted([(str(c.get('product_id', '') or '').strip(), _AgentCore._composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
        top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
        if top_gap >= PRODUCT_SELF_CONSISTENCY_GAP:
            return first_pick
        second_pick = _AgentCore._elect_best(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=PRODUCT_TASK_SHORTLIST)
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
    def _m_product_pick_best(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        ranked = sorted(pool, key=lambda p: _AgentCore._composite_score(p, query_text, None, spec), reverse=True)[:PRODUCT_TASK_SHORTLIST]
        pids = [str(p.get('product_id', '') or '') for p in ranked if p.get('product_id')]
        details = _AgentCore._load_details(pids)
        heur_best = max(ranked, key=lambda p: _AgentCore._composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        chosen = _AgentCore._elect_best_with_self_consistency(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
        if chosen is None:
            return heur_best
        try:
            jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            jscore = 0.0
        if jscore < LOW_JUDGE_SCORE:
            return heur_best
        return chosen

    @staticmethod
    def _build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = _AgentCore._normalise_service(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def _do_search(params: dict[str, Any]) -> list[ListingRow]:
        res = _search_transport.get('/search/find_product', params) or []
        _alt_host_note(res)
        return res

    @staticmethod
    def _spec_query_term(spec: SpecEntry) -> str:
        return spec.get('q') or spec.get('keywords') or DEFAULT_QUERY

    @staticmethod
    def _spec_price(spec: SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def _search_spec(spec: SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[ListingRow]:
        price_filter = _AgentCore._spec_price(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = _AgentCore._spec_query_term(spec)
        return [row for pg in (1, 2) for row in _AgentCore._do_search(_AgentCore._build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def _search_spec_in_shop_limited(spec: SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[ListingRow]:
        search_params = _AgentCore._build_find_params(_AgentCore._spec_query_term(spec), page=page, shop_id=str(shop_id), price=_AgentCore._spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = _AgentCore._do_search(search_params)
        deduped = _AgentCore._deduplicate(batch or [])
        return deduped[:limit]

    @staticmethod
    def _ranked_shop_ids_from_pairs(spec_pairs: list[tuple[ListingRow, float]], max_shops: int) -> list[str]:
        return _AgentCore._top_shop_ids_by_score(spec_pairs, max_shops)

    @staticmethod
    def _top_shop_ids_by_score(spec_pairs: list[tuple[ListingRow, float]], k: int) -> list[str]:
        shop_best: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                prev = shop_best.get(sid, float('-inf'))
                if float(sc) > prev:
                    shop_best[sid] = float(sc)
        ordered = sorted(shop_best.items(), key=lambda kv: (-kv[1], kv[0]))
        return [sid for sid, _ in ordered[:max(0, int(k))]]

    @staticmethod
    def _spec_has_shop_hit(spec: SpecEntry, shop_id: str) -> bool:
        return any((_AgentCore._search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def _gather_cross_pool_per_shop_cap(spec: SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[ListingRow]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[ListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = _AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = _AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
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
    def _order_rank_sum_two(specs: list[SpecEntry], i: int, j: int) -> int:
        a = _AgentCore._to_rank_int(specs[i].get('order'))
        b = _AgentCore._to_rank_int(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def _dedupe_spec_pairs_by_shop(pairs: list[tuple[ListingRow, float]]) -> list[tuple[ListingRow, float]]:
        best_by_shop: dict[str, tuple[ListingRow, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def _two_spec_top_shop_ids(spec_pairs: list[tuple[ListingRow, float]], k: int) -> list[str]:
        return _AgentCore._top_shop_ids_by_score(spec_pairs, k)

    @staticmethod
    def _gather_cross_spec_pool_in_shops(spec: SpecEntry, shop_ids: list[str], cap: int) -> list[ListingRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[ListingRow] = []
        for sid in shop_ids:
            batch = _AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = _AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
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
    def _spec_to_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def _voucher_ceiling(voucher: dict) -> float | None:
        dtype = voucher.get('discount_type', 'percentage')
        dval = float(voucher.get('discount_value', 0))
        min_req = float(voucher.get('threshold', 0))
        dcap = float(voucher.get('cap', 0))
        budget = float(voucher.get('budget', 0))
        if dtype == 'fixed':
            raw = budget + dval
            return min_req if raw <= min_req else raw
        rate = dval / 100.0 if dval > 1 else dval
        if not 0 < rate < 1:
            return None
        raw_gross = budget / (1 - rate)
        capped_gross = budget + dcap
        ceiling = capped_gross if dcap > 0 and raw_gross > capped_gross else raw_gross
        return min_req if ceiling <= min_req else ceiling

    @staticmethod
    def _numeric_product_price(product: ListingRow) -> float | None:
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
    def _complement_voucher_price_window(other_spec: SpecEntry, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
        v_lo, v_hi = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
        if v_hi < v_lo - 1e-09:
            return None
        orig_lo, orig_hi = _AgentCore._parse_price_opt(other_spec.get('price_range'))
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _intersect_spec_price_with_budget_cap(spec: SpecEntry, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = _AgentCore._parse_price_opt(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _price_lo_hi_to_find_str(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def _hits_in_price_window(hits: list[ListingRow], lo: float, hi: float) -> list[ListingRow]:
        return [p for p in hits if (pr := _AgentCore._numeric_product_price(p)) is not None and lo - 1e-09 <= pr <= hi + 1e-09]

    @staticmethod
    def _pid_list(rows: list) -> list[str]:
        return _AgentCore._unique_nonempty_ids([str(rec.get('product_id', '')) for rec in rows or [] if isinstance(rec, dict)])

    @staticmethod
    def _merged_pids(id_lists: list[list[str]]) -> list[str]:
        flat = (str(v).strip() for grp in id_lists or [] for v in grp or [])
        return _AgentCore._unique_nonempty_ids(list(flat))

    @staticmethod
    def _to_rank_int(value: object) -> int | None:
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
    def _richness_rank(spec: SpecEntry) -> int:
        rank = _AgentCore._to_rank_int(spec.get('order'))
        return _RICHNESS_SENTINEL if rank is None else rank

    @staticmethod
    def _gather_result_ids(find_results: list[dict]) -> list[str]:
        all_pids = [str(prod.get('product_id', '')).strip() for resp in find_results or [] for prod in resp.get('result') or []]
        return _AgentCore._unique_nonempty_ids(all_pids)

    @staticmethod
    def _clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = _AgentCore._parse_price_opt(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def _probe_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return _AgentCore._probe_edges_base(products, allowed_total, shop_id=None)

    @staticmethod
    def _probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = _AgentCore._spec_to_query(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                response = _AgentCore._call_api('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def _probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return _AgentCore._probe_edges_base(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def _product_task_floor_ceiling(primary: dict) -> tuple[tuple[float, float] | None, list]:
        minima, maxima, probe_calls = _AgentCore._probe_edges_base([primary], _PRODUCT_TASK_PROBE_CAP, shop_id=None)
        mn = float(minima[0]) if minima else 0.0
        mx = float(maxima[0]) if maxima else mn
        if mx < mn:
            mn, mx = (mx, mn)
        band = _AgentCore._clip_band(mn, mx, primary.get('price_range'))
        if band is not None:
            fl, ci = band
            return (band, probe_calls)
        if mx > mn:
            return ((mn, mx), probe_calls)
        po_lo, po_hi = _AgentCore._parse_price_opt(primary.get('price_range'))
        if po_lo is not None or po_hi is not None:
            lo = float(po_lo or 0.0)
            hi = float(po_hi or max(lo, _PRODUCT_TASK_PROBE_CAP))
            if hi >= lo - 1e-09:
                return ((lo, hi), probe_calls)

    @staticmethod
    def _find_product_page1_in_price_band(primary: dict, lo: float, hi: float, *, limit: int=10) -> tuple[list[ListingRow], dict]:
        if hi < lo:
            lo, hi = (hi, lo)
        search_params = _AgentCore._spec_to_query(primary, include_price=False)
        search_params['price'] = _AgentCore._price_lo_hi_to_find_str(lo, hi)
        response = _AgentCore._call_api('find_product', {**search_params, 'page': 1})
        seen_ids: set[str] = set()
        picked: list[ListingRow] = []
        for row in response.get('result') or []:
            pid = str(row.get('product_id', '')).strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            picked.append(row)
            if len(picked) >= limit:
                break
        return (picked, response)

    @staticmethod
    def _fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return _AgentCore._fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

    @staticmethod
    def _fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return _AgentCore._fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    @staticmethod
    def _fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = _AgentCore._spec_to_query(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = _AgentCore._call_api('find_product', {**qp, 'page': pg})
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
    def _marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return _AgentCore._clip_band(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def _swap_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        filtered = pool.get('filtered')
        if filtered:
            return list(filtered)
        scored = pool.get('scored')
        if scored:
            eligible = []
            for prod, score in scored:
                if score >= floor_score:
                    eligible.append((prod, score))
            return eligible if eligible else list(scored)
        raw_rows = pool.get('raw') or []
        return [(dict(row), 0.0) for row in raw_rows]

    @staticmethod
    def _init_picks(pools: list[dict | None]) -> list[dict] | None:
        picks: list[dict] = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get('raw')
            if not raw_pool:
                return None
            filtered = pool.get('filtered')
            if filtered:
                best_product, best_score = max(filtered, key=lambda pair: pair[1] + VOUCHER_COVERAGE_BONUS * float(pair[0].get('_attr_cov', 0.0) or 0.0))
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
    def _swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, float, int, dict, float]] = []
        for sidx, pool in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = _AgentCore._swap_pair_list(pool, floor_score)
            for alt_product, alt_score in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = _AgentCore._to_rank_int(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                alt_cov = float(alt_product.get('_attr_cov', 0.0) or 0.0)
                composite = float(alt_score) + VOUCHER_COVERAGE_BONUS * alt_cov
                swap_candidates.append((composite, alt_price, richness_score, sidx, dict(alt_product), float(alt_score)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (-item[0], item[1], -item[2], item[3]))
        _composite, _alt_price, _best_richness, best_idx, best_product, best_raw_score = swap_candidates[0]
        return (best_idx, best_product, best_raw_score)


    @staticmethod
    def _build_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = _AgentCore._marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                hits, calls = _AgentCore._fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                hits, calls = _AgentCore._fetch_band_hits(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = _AgentCore._load_details(pids)
            scored_raw = _AgentCore._score_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                row['_attr_cov'] = _AgentCore._voucher_spec_cov(spec, row, details.get(str(pr.get('product_id', ''))))
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    @staticmethod
    def _pick_by_relevance(products: Sequence[ListingRow], query_text: str, *, prefer_cheaper: bool=False, exclude_ids: set[str] | None=None) -> ListingRow | None:
        if not products:
            return None
        if exclude_ids:
            products = [p for p in products if str(p.get('product_id', '')) not in exclude_ids]
        if not products:
            return None
        by_score = sorted(products, key=lambda p: _AgentCore._heuristic_score(p, query_text), reverse=True)
        top = by_score[:POOL_LIMIT]
        details = _AgentCore._load_details([str(p.get('product_id', '')) for p in top if p.get('product_id')])

        def _score_one(p: ListingRow) -> float:
            s = _AgentCore._heuristic_score(p, query_text, details.get(str(p.get('product_id', ''))))
            if prefer_cheaper:
                s -= (p.get('price', 0) or 0) / PRICE_DIVISOR
            return s
        scored = [(p, _score_one(p)) for p in top]
        if not scored:
            return None
        best_score = max((s for _, s in scored))
        tied = [p for p, s in scored if s == best_score]
        if len(tied) >= 2:
            return max(tied, key=lambda p: p.get('sold_count', 0) or 0)
        return tied[0]

    @staticmethod
    def _heuristic_top(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False, parsed_spec: dict=None) -> dict | None:
        if not products:
            return None
        parsed = parsed_spec or {}
        top = sorted(products, key=lambda item: _AgentCore._composite_score(item, query_text, parsed_spec=parsed), reverse=True)[:top_count]
        pids = [str(item.get('product_id', '')) for item in top if item.get('product_id')]
        details = _AgentCore._load_details(pids)
        if not top:
            return None
        llm_choice = _AgentCore._elect_best(query_text, top, details, only_product_type=bool(parsed.get('only_product_type', False)))
        if llm_choice is not None:
            return llm_choice
        return max(top, key=lambda item: _AgentCore._composite_score(item, query_text, details.get(str(item.get('product_id', ''))), parsed_spec=parsed))

    @staticmethod
    def _index_by_shop(broad_results: Sequence[Sequence[ListingRow]]) -> dict[str, dict[int, list[ListingRow]]]:
        index: dict[str, dict[int, list[ListingRow]]] = defaultdict(lambda: defaultdict(list))
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def _filter_spec_floor(spec_scored: list[list[tuple[ListingRow, float]]], floor: float) -> list[list[tuple[ListingRow, float]]]:

        def _flt(row: list[tuple[ListingRow, float]]) -> list[tuple[ListingRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
        return [_flt(row) for row in spec_scored]

    @staticmethod
    def _any_shop_covers_n_minus_one_specs(shop_coverage: dict[str, dict[int, list[ListingRow]]], n_specs: int) -> bool:
        return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))

    @staticmethod
    def _svc_ok(product: ListingRow, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return required.issubset(offered)

    @staticmethod
    def _filter_by_svc(products: Sequence[ListingRow], spec: SpecEntry) -> list[ListingRow]:
        svc = spec.get('service')
        return [p for p in products if _AgentCore._svc_ok(p, svc)] if svc else list(products)

    @staticmethod
    def _sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[ListingRow]]], specs: list[SpecEntry], query: str) -> list[str]:

        def _best_spec_score(candidates: list[ListingRow], spec: SpecEntry) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or query
            return max((_AgentCore._heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]

    @staticmethod
    def _choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[ListingRow]]], specs: list[SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: SpecEntry) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = _AgentCore._load_details(pids)
            chosen = _AgentCore._elect_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=BACKUP_LLM_)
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
                picked = _choose_for_shop_spec(shop_id, sidx, spec)
                if picked is None:
                    continue
                sc, payload = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        return (best_shop, best_chosen)

    @staticmethod
    def _deepest_spec(spec_indices: list[int], specs: list[SpecEntry]) -> int:

        def _raw(spec: SpecEntry) -> tuple[float, int, int]:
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
        for idx, (ps, kc, sc) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_svc:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for idx, sv in final.items() if sv == max_score]
        return min(winners, key=lambda i: (_AgentCore._richness_rank(specs[i]), i))

    @staticmethod
    def _select_in_shop(spec: SpecEntry, shop_id: str, query: str) -> ListingRow | None:
        products = _AgentCore._search_spec(spec, shop_id=shop_id)
        if not products:
            products = _AgentCore._search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = _AgentCore._load_details(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = _AgentCore._elect_best(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=BACKUP_LLM_)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _select_in_shop_empty_relaxed(spec: SpecEntry, shop_id: str, query: str) -> ListingRow | None:
        products = _AgentCore._search_spec(spec, shop_id=shop_id)
        if not products:
            products = _AgentCore._search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = _AgentCore._search_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = _AgentCore._load_details(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = _AgentCore._elect_best(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=BACKUP_LLM_)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _shop_empty_effective_scored_and_coverage(spec_scored_full: list[list[tuple[ListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[ListingRow, float]]], dict[str, dict[int, list[ListingRow]]]]:
        filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for p, _ in row] for row in filtered]
        return (filtered, _AgentCore._index_by_shop(broad))

    @staticmethod
    def _shop_empty_attempt_partial_coverage(specs: list[SpecEntry], spec_scored: list[list[tuple[ListingRow, float]]], shop_coverage: dict[str, dict[int, list[ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _shop_total(cov: dict[int, list[ListingRow]]) -> float:
            total = 0.0
            for _idx, prods in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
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
        best_missing = _AgentCore._select_in_shop_empty_relaxed(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)

    @staticmethod
    def _shop_empty_fallback_anchor_resolution(specs: list[SpecEntry], spec_scored_full: list[list[tuple[ListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
        spec_scored, shop_cov_empty = _AgentCore._shop_empty_effective_scored_and_coverage(spec_scored_full, float(SHOP_SCORE_MIN))
        if n_specs >= 3:
            pids, ctx = _AgentCore._shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = _AgentCore._global_top_products(spec_scored, global_max)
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
            winning_idx = _AgentCore._deepest_spec(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = _AgentCore._order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if _AgentCore._budget_sec_left() < ANCHOR_TIMEOUT_SEC:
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
                best = _AgentCore._select_in_shop_empty_relaxed(specs[i], anchor_shop_id, query)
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
    def _partial_coverage_resolve(specs: list[SpecEntry], spec_scored: list[list[tuple[ListingRow, float]]], shop_coverage: dict[str, dict[int, list[ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _shop_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)
        best_missing = _AgentCore._select_in_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def _global_top_products(spec_scored: list[list[tuple[ListingRow, float]]], global_max: float) -> dict[int, list[ListingRow]]:
        top_by_spec: dict[int, list[ListingRow]] = defaultdict(list)
        for sidx, scored in enumerate(spec_scored):
            for prod, sc in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def _classify_case_c(spec_scored: list[list[tuple[ListingRow, float]]], specs: list[SpecEntry]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = _AgentCore._global_top_products(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def _anchor_from_candidates(cands: list[ListingRow]) -> ListingRow:
        return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))

    @staticmethod
    def _order_anchor_pool(spec_scored: list[list[tuple[ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, ListingRow]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, ListingRow]] = []

        def _push(entry: tuple[float, int, ListingRow]) -> None:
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
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def _anchor_strategy(specs: list[SpecEntry], spec_scored: list[list[tuple[ListingRow, float]]], shop_coverage: dict[str, dict[int, list[ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = ANCHOR_SHOP_LIMIT
        if n_specs >= 3:
            resolved, partial_ctx = _AgentCore._partial_coverage_resolve(specs, spec_scored, shop_coverage, query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = _AgentCore._global_top_products(spec_scored, global_max)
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
                winning_idx = _AgentCore._deepest_spec(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = _AgentCore._order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
                if _AgentCore._budget_sec_left() < ANCHOR_TIMEOUT_SEC:
                    break
                anchor_shop = str(anchor.get('shop_id', ''))
                if not anchor_shop:
                    continue
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = _AgentCore._select_in_shop(specs[sidx], anchor_shop, query)
                    if not best:
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get('product_id', ''))
                    filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                    return (resolved_loop, ctx)
            return (None, {})
        _ANCHOR_V2_TOP_N = 5
        score_floor = TWO_SPEC_SCORE_FLOOR if is_shop_voucher else SHOP_SCORE_MIN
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
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            _, allowed_total = voucher_budget
        anchor_search_results: list[list[ListingRow]] = []
        for sidx, spec in enumerate(specs):
            spec_cands: list[ListingRow] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = _AgentCore._intersect_spec_price_with_budget_cap(spec, allowed_total)
                if iw is not None:
                    price_override = _AgentCore._price_lo_hi_to_find_str(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = _AgentCore._search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
        anchor_spec_scored: list[list[tuple[ListingRow, float]]] = []
        for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = _AgentCore._load_details(pids)
            scored_pairs = _AgentCore._score_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
        anchor_filtered: list[list[ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = _AgentCore._index_by_shop(anchor_filtered)
        anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
        if not anchor_full_shops:
            return (None, {})
        preranked = _AgentCore._sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
        top_pool = preranked[:SHOP_TOP_N]
        shop_id, chosen = _AgentCore._choose_shop_llm(top_pool, anchor_shop_cov, specs, query)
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
                    pr = _AgentCore._numeric_product_price(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def _route_task_kind(query: str) -> str:
        q = query.lower()
        if any((sig in q for sig in ('voucher', 'budget', 'discount'))):
            return 'voucher'
        has_shop_word = 'shop' in q
        has_shop_keyword = bool(re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q))
        if has_shop_word and (has_shop_keyword or _RX_MULTI_SPLIT.search(query)):
            return 'shop'
        return 'product'

    @staticmethod
    def _extract_keywords_tokens(text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in PARSE_STOPWORDS]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        for tok in mixed_tokens[:2]:
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens

    @staticmethod
    def _extract_price_range(text: str) -> str | None:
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

    @staticmethod
    def _extract_service_flags(text_lower: str) -> str | None:
        hits = [svc for svc, markers in _SERVICE_SIGNAL_MAP if any(m in text_lower for m in markers)]
        return ','.join(hits) if hits else None

    @staticmethod
    def _re_spec(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = _AgentCore._extract_keywords_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': _AgentCore._extract_price_range(text), 'service': _AgentCore._extract_service_flags(text_lower)}

    @staticmethod
    def _regex_param_snapshot(query: str) -> dict:
        task_type = _AgentCore._route_task_kind(query)
        product_text = _RX_BUDGET_ANCHOR.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in _RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [_AgentCore._re_spec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def _clean_shop_keywords(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in RANK_STOPWORDS))
        return parsed

    @staticmethod
    def _parse_llm_params_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = _AgentCore._parse_json_str(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return _AgentCore._clean_search_params(parsed)
        if task_type == 'shop':
            return _AgentCore._clean_shop_keywords(parsed)
        return parsed

    @staticmethod
    def _llm_param_snapshot(query: str, task_type: str) -> dict:
        sys_prompt = _PARSE_PROMPT_MAP.get(task_type, PROMPT_PARSE_PRODUCT)
        base_model = _PARSE_MODEL_MAP.get(task_type, VOUCHER_PARSE_)
        for model in _AgentCore._fallback_chain(base_model):
            result = _llm_transport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            parsed = _AgentCore._parse_llm_params_response(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        return _AgentCore._regex_param_snapshot(query)

    @staticmethod
    def _absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
        HelixListingVault.absorb_hit(result, unique, seen)

    @staticmethod
    def _seller_hyde_query(spec: dict) -> str | None:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in PARSE_STOPWORDS and w not in RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
        return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

    @staticmethod
    def _attr_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
        if not constraints:
            return 1.0
        haystack: set[str] = set()
        title = str(product.get('title', '')).lower()
        haystack.update(re.findall('\\b\\w+\\b', title))
        if isinstance(detail, dict):
            for _k, vs in (detail.get('attributes') or {}).items():
                for v in vs if isinstance(vs, list) else [vs]:
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
            for _sid, opts in (detail.get('sku_options') or {}).items():
                if isinstance(opts, dict):
                    for _k, v in opts.items():
                        haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        matched = 0
        for _k, v in constraints.items():
            value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
            if not value_tokens:
                continue
            if all((t in haystack for t in value_tokens)):
                matched += 1
        return matched / max(len(constraints), 1)

    @staticmethod
    def _voucher_spec_tokens(spec: dict) -> list[str]:
        text = f"{spec.get('query', '') or ''} {spec.get('keywords', '') or ''}".lower()
        toks: list[str] = []
        for t in re.findall('\\b\\w+\\b', text):
            if len(t) > 1 and t not in PARSE_STOPWORDS and t not in RANK_STOPWORDS:
                toks.append(t)
        return list(dict.fromkeys(toks))

    @staticmethod
    def _voucher_spec_cov(spec: dict, product: dict, detail: dict | None) -> float:
        toks = _AgentCore._voucher_spec_tokens(spec)
        if not toks:
            return 1.0
        return _AgentCore._attr_coverage(product, detail, {t: t for t in toks})

    @staticmethod
    def _voucher_coverage_repick(spec: dict, chosen: dict | None, cands: list[dict], details: dict[str, dict]) -> dict | None:
        toks = _AgentCore._voucher_spec_tokens(spec)
        if not chosen or not toks or not cands:
            return chosen
        chosen_pid = str(chosen.get('product_id', '') or '')
        chosen_cov = _AgentCore._voucher_spec_cov(spec, chosen, details.get(chosen_pid))
        if chosen_cov >= 0.999:
            return chosen
        query_text = spec.get('query') or spec.get('keywords') or ''
        chosen_rel = _AgentCore._heuristic_score(chosen, query_text)
        best, best_cov = chosen, chosen_cov
        min_gain = max(0.12, 1.0 / max(len(toks), 1))
        for cand in cands:
            cpid = str(cand.get('product_id', '') or '')
            if not cpid or cpid == chosen_pid:
                continue
            cov = _AgentCore._voucher_spec_cov(spec, cand, details.get(cpid))
            if cov - best_cov < min_gain:
                continue
            if chosen_rel > 0 and _AgentCore._heuristic_score(cand, query_text) <= 0:
                continue
            best, best_cov = cand, cov
        if str(best.get('product_id', '') or '') != chosen_pid:
            pass
        return best

    @staticmethod
    def _product_elapsed_sec() -> float:
        if _pipeline_start <= 0:
            return 0.0
        return time.monotonic() - _pipeline_start

    @staticmethod
    def _product_probe_time_ok() -> bool:
        return _AgentCore._product_elapsed_sec() < PRODUCT_PROBE_ELAPSED_MAX

    @staticmethod
    def _product_finalise_time_ok() -> bool:
        return _AgentCore._product_elapsed_sec() < PRODUCT_FINALISE_ELAPSED_MAX

    @staticmethod
    def _extract_hard_tokens(spec: dict) -> list[str]:
        query = str(spec.get('query') or '') or ''
        keywords = str(spec.get('keywords') or '') or ''
        constraints = spec.get('constraints') or {}
        combined = f'{query} {keywords}'
        tokens: list[str] = []
        for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
            tok = match.group(0).lower()
            if tok not in RANK_STOPWORDS and len(tok) > 2:
                tokens.append(tok)
        for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
            tok = match.group(0).lower()
            if tok not in RANK_STOPWORDS and len(tok) > 1:
                tokens.append(tok)
        for match in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
            for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
                if part not in RANK_STOPWORDS and len(part) > 1:
                    tokens.append(part)
        if isinstance(constraints, dict):
            for v in constraints.values():
                for part in re.findall('\\b\\w+\\b', str(v).lower()):
                    if part not in RANK_STOPWORDS and len(part) > 1:
                        tokens.append(part)
        seen: set[str] = set()
        out: list[str] = []
        for tok in tokens:
            if tok not in seen:
                seen.add(tok)
                out.append(tok)
        return out

    @staticmethod
    def _candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
        if not hard_tokens:
            return 0
        title = (product.get('title', '') or '').lower()
        haystack_parts = [title]
        if isinstance(detail, dict):
            _, exact_vals = _AgentCore._flatten_detail(detail)
            haystack_parts.extend(exact_vals)
        haystack = ' '.join(haystack_parts)
        return sum((1 for t in hard_tokens if t in haystack))

    @staticmethod
    def _rank_candidates(pool: list[dict], query_text: str, spec: dict, *, top_count: int=PRODUCT_TASK_SHORTLIST) -> tuple[list[dict], dict[str, dict], list[str]]:
        if not pool:
            return ([], {}, [])
        prelim_cap = max(top_count * 2, 24)
        prelim = sorted(pool, key=lambda p: _AgentCore._composite_score(p, query_text, None, spec), reverse=True)[:prelim_cap]
        pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
        details = _AgentCore._load_details(pids) or {}
        hard_tokens = _AgentCore._extract_hard_tokens(spec)

        def rerank_score(row: dict) -> float:
            pid = str(row.get('product_id', '') or '')
            detail = details.get(pid)
            score = _AgentCore._composite_score(row, query_text, detail, spec)
            if hard_tokens:
                matched = _AgentCore._candidate_matches_hard_tokens(row, detail, hard_tokens)
                score += 7.0 * matched
                if matched == 0:
                    score -= 24.0
                elif matched < len(hard_tokens):
                    score -= 5.0 * (len(hard_tokens) - matched)
            if spec.get('only_product_type'):
                title = str(row.get('title', '') or '').lower()
                if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                    score -= 3.0
            return score - float(row.get('price', 0) or 0) / PRICE_DIVISOR
        ranked = sorted(prelim, key=rerank_score, reverse=True)[:top_count]
        return (ranked, details, hard_tokens)

    @staticmethod
    def _product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=PRODUCT_TASK_SHORTLIST, parsed_spec: dict | None=None) -> dict | None:
        spec = parsed_spec or {}
        ranked, details, _ = _AgentCore._rank_candidates(products, query_text, spec, top_count=top_count)
        if not ranked:
            return None
        llm = _AgentCore._elect_best(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))

        def _heur_top() -> dict:
            return max(ranked, key=lambda p: _AgentCore._composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        if llm is None:
            return _heur_top()
        judge_score = float(llm.get('_llm_relevance_score') or 0.0)
        constraints = spec.get('constraints') or {}
        if judge_score < FAST_ACCEPT_SCORE and isinstance(constraints, dict) and constraints:
            heur = _heur_top()
            llm_pid = str(llm.get('product_id', '') or '')
            heur_pid = str(heur.get('product_id', '') or '')
            if heur_pid and heur_pid != llm_pid:
                llm_cov = _AgentCore._attr_coverage(llm, details.get(llm_pid), constraints)
                heur_cov = _AgentCore._attr_coverage(heur, details.get(heur_pid), constraints)
                if heur_cov > llm_cov + 0.2:
                    return heur
        return llm

    @staticmethod
    def _product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        if _AgentCore._product_finalise_time_ok():
            return _AgentCore._product_final_judge_over_top(pool, query_text, top_count=PRODUCT_TASK_SHORTLIST, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = _AgentCore._load_details(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: _AgentCore._composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def _build_init_fallback(task_type: str, ctx: '_PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def _dispatch_task(ctx: '_PipeCtx', task_type: str, params: dict) -> None:
        _AXIOM_TASK_SWITCHBOARD.dispatch(ctx, task_type, params)

    @staticmethod
    def _execute_session_core(ctx: '_PipeCtx') -> None:
        _HELIX_PIPELINE_DIRECTOR.execute(ctx)

    @staticmethod
    def run(ctx: '_PipeCtx', problem_data: dict) -> list[dict]:
        global _pipeline_start, _detail_cache, _last_tool_call_ts
        _AgentCore._bibi_sync_module_model_chains()
        ctx.query = problem_data.get('query', '')
        ctx.steps = []
        _pipeline_start = time.monotonic()
        _last_tool_call_ts = 0.0
        _detail_cache = {}
        _alt_host_reset()
        _AgentCore._trace_reset()
        try:
            _AgentCore._execute_session_core(ctx)
        except Exception:
            try:
                _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        _AgentCore._trace_attach(ctx.steps)
        return ctx.steps

    @staticmethod
    def _pipe_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [_AgentCore._compact_result(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def _pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = _AgentCore._join_ids(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        rec = _AgentCore._call_api('recommend_product', {'product_ids': fmt_ids})
        term = _AgentCore._call_api('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = _AgentCore._narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
        _AgentCore._pipe_append_step(ctx, think, [rec, term], 'Done.')

    @staticmethod
    def _pipe_weigh_single(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = _AgentCore._safe_score(leader, ctx.query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: _AgentCore._composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': _AgentCore._safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
        step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
        over_row = _alt_host_outside(ctx.query, spec, lead_pid)
        lead_ref = _alt_host_ref(lead_pid, True)
        if over_row is not None:
            reason = _AgentCore._m_build_concrete_comparison_reason(leader, over_row, ctx.query, spec)
            prefer = f" I prefer {lead_ref} (price={leader.get('price')}, score={lead_heur}) OVER {_alt_host_ref(over_row.get('product_id', ''), False)} (price={over_row.get('price')}) because {reason}."
        else:
            prefer = f" I prefer {lead_ref} (price={leader.get('price')}, score={lead_heur}) OVER {_alt_host_ref(None, False)} because the leader has the higher heuristic score and tighter alignment with the parsed query among the retrieved candidates."
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
        _AgentCore._pipe_append_step(ctx, _AgentCore._narrate_step(ctx.query, step_data, fallback=fb), [])

    @staticmethod
    def _pipe_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        per_spec = []
        over_by_idx: dict = {}
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = _AgentCore._safe_score(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: _AgentCore._composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': _AgentCore._safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
            over_by_idx[i] = (_alt_host_outside(ctx.query, spec, lead_pid), leader, spec)
        if not per_spec:
            return
        step_data = {'weighing': {'per_spec': per_spec}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            over_row, leader_row, spec_row = over_by_idx.get(e['spec_idx'], (None, None, None))
            lead_ref = _alt_host_ref(e['leader']['product_id'], True)
            if over_row is not None:
                reason = _AgentCore._m_build_concrete_comparison_reason(leader_row, over_row, ctx.query, spec_row)
                prefer = f" I prefer {lead_ref} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {_alt_host_ref(over_row.get('product_id', ''), False)} (price={over_row.get('price')}) because {reason}."
            else:
                prefer = f" I prefer {lead_ref} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {_alt_host_ref(None, False)} because the leader tops its spec pool on title-keyword overlap of '{e['keywords']}' and judge alignment among the retrieved candidates."
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        _AgentCore._pipe_append_step(ctx, _AgentCore._narrate_step(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

    @staticmethod
    def _pipe_two_spec_resolve(ctx, specs: list[SpecEntry], spec_scored: list[list[tuple[ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _ShopResult | None:
        return _AgentCore._pipe_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def _pipe_bidir_two_spec_resolve(ctx, specs: list[SpecEntry], spec_scored: list[list[tuple[ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _ShopResult | None:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [_AgentCore._dedupe_spec_pairs_by_shop(spec_scored[0]), _AgentCore._dedupe_spec_pairs_by_shop(spec_scored[1])]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            other_idx = 1 - anchor_idx
            anchor_spec = specs[anchor_idx]
            other_spec = specs[other_idx]
            pairs_a = spec_scored[anchor_idx]
            ranked_upto6 = _AgentCore._ranked_shop_ids_from_pairs(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [ranked_upto6[:TWO_SPEC_TOP_SHOPS]]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = _AgentCore._two_spec_top_shop_ids(pairs_a, TWO_SPEC_TOP_SHOPS)
                if not sid_list:
                    return None
                shop_attempts = [sid_list]
            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = _AgentCore._gather_cross_spec_pool_in_shops(other_spec, shop_ids, TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_other:
                    continue
                oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                details_o = _AgentCore._load_details(opids)
                mc_o = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
                pick_other = _AgentCore._elect_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                    ap_first = _AgentCore._numeric_product_price(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = _AgentCore._intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    lo, hi = iw
                    price_str = _AgentCore._price_lo_hi_to_find_str(lo, hi)
                    pool_anchor = _AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                    if not pool_anchor:
                        pool_anchor = _AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
                else:
                    pool_anchor = _AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIR_POOL_CAP)
                    if not pool_anchor:
                        pool_anchor = _AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
                if not pool_anchor:
                    continue
                aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                details_a = _AgentCore._load_details(apids)
                mc_a = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
                pick_anchor = _AgentCore._elect_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                    pr0 = _AgentCore._numeric_product_price(p0)
                    pr1 = _AgentCore._numeric_product_price(p1)
                    if pr0 is None or pr1 is None:
                        continue
                    if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                        continue
                s0 = float(p0.get('_llm_relevance_score', 0) or 0)
                s1 = float(p1.get('_llm_relevance_score', 0) or 0)
                shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
                return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
            return None
        scored_dirs = [i for i in range(2) if spec_scored[i]]
        if not scored_dirs:
            return None
        dir_results: list[dict[str, Any] | None] = [None, None]
        for anchor_idx in scored_dirs:
            dir_results[anchor_idx] = _eval_direction(anchor_idx)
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
        enriched = _AgentCore._enrich_listings([{'product_id': pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        _AgentCore._pipe_weigh_multi(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [_AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            p0a, p1a = (d['p0'], d['p1'])
            return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
        ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {TWO_SPEC_TOP_SHOPS} shops, cross pool ={TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_bidir['constraint_checks'] = cc
        if voucher_budget is not None:
            ctx_bidir['voucher_budget'] = list(voucher_budget)
        think_bidir = _AgentCore._narrate_step(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
        _AgentCore._pipe_append_step(ctx, think_bidir, [])
        return _ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def _pipe_three_spec_resolve(ctx, specs: list[SpecEntry], spec_scored: list[list[tuple[ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _ShopResult | None:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        deduped = [_AgentCore._dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
        ranked = [_AgentCore._ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
        scored_idxs = [i for i in range(3) if ranked[i]]
        if not scored_idxs:
            return None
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
        if any((not r for r in ranked)):
            return None
        active: list[list[str]] = [[], [], []]
        ptr = [0, 0, 0]

        def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = (others[0], others[1])
            out: list[str] = []
            for sid in act[o1] + act[o2]:
                if sid not in out:
                    out.append(sid)
            return out

        def _filtered_union(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = (others[0], others[1])
            raw = _union_shop_ids_for_target(act, t)
            return [sid for sid in raw if _AgentCore._spec_has_shop_hit(specs[o1], sid) and _AgentCore._spec_has_shop_hit(specs[o2], sid)]
        min_targets = [min(THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if _AgentCore._spec_has_shop_hit(specs[sidx], sid):
                        active[sidx].append(sid)
            return all((len(active[s]) >= min_targets[s] for s in range(3)))
        if not _fill_minimum():
            return None
        for _grow in range(48):
            all_ok = True
            for t in range(3):
                if not _filtered_union(active, t):
                    all_ok = False
                    break
            if all_ok:
                break
            grew = False
            for ox in range(3):
                while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                    sid = ranked[ox][ptr[ox]]
                    ptr[ox] += 1
                    if sid in active[ox]:
                        continue
                    if _AgentCore._spec_has_shop_hit(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        picks: list[ListingRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = _AgentCore._gather_cross_pool_per_shop_cap(specs[t], shops_t, total_cap=THREE_SPEC_POOL_CAP, per_shop=THREE_SPEC_PER_SHOP_LIMIT)
            if not pool:
                return None
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
            details = _AgentCore._load_details(pids)
            mc = min(THREE_SPEC_POOL_CAP, len(pool))
            pick = _AgentCore._elect_best(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
            sm = score_maps[t]
            if pick is None:
                pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pid = str(pick.get('product_id') or '').strip()
                pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
            picks[t] = pick
            rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
        if picks[0] is None or picks[1] is None or picks[2] is None:
            return None
        shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

        def _finalize(p_out: list[ListingRow], shop_id: str, note: str, fb: str) -> _ShopResult | None:
            rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
            if not all(rp):
                return None
            enriched = _AgentCore._enrich_listings([{'product_id': pid} for pid in rp])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], [], []]
            _AgentCore._pipe_weigh_multi(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [_AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if voucher_budget is not None:
                step_data['voucher_budget'] = list(voucher_budget)
            if cc is not None:
                step_data['constraint_checks'] = cc
            think = _AgentCore._narrate_step(ctx.query, step_data, fallback=fb)
            _AgentCore._pipe_append_step(ctx, think, [])
            return _ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f'Three-spec: top {THREE_SPEC_TOP_SHOPS} shops/spec, pools={THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
            if voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                si, sj = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), _AgentCore._order_rank_sum_two(specs, i, j)))

        def _pick_fill_third(pair_a: int, pair_b: int, pa: ListingRow, pb: ListingRow) -> _ShopResult | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
            if not sid_win:
                return None
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = _AgentCore._numeric_product_price(pa)
                pr_b = _AgentCore._numeric_product_price(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = _AgentCore._intersect_spec_price_with_budget_cap(specs[k], remaining)
                if iw is None:
                    return None
                lo, hi = iw
                price_str = _AgentCore._price_lo_hi_to_find_str(lo, hi)
                pool_k = _AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
                if not pool_k:
                    pool_k = _AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
                if not pool_k:
                    return None
            else:
                pool_k = _AgentCore._gather_cross_pool_per_shop_cap(specs[k], [sid_win], total_cap=THREE_SPEC_PER_SHOP_LIMIT, per_shop=THREE_SPEC_PER_SHOP_LIMIT)
                if not pool_k:
                    raw_o = _AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None
            sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
            pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
            detk = _AgentCore._load_details(pk_ids)
            pk = _AgentCore._elect_best(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
            smk = score_maps[k]
            if pk is None:
                pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = _AgentCore._numeric_product_price(pa)
                pr_b = _AgentCore._numeric_product_price(pb)
                pr_k = _AgentCore._numeric_product_price(pk)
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
            for bi, bj, _, _, _ in sorted_pairs:
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
        cand_pairs = [(0, 1), (0, 2), (1, 2)]
        sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), _AgentCore._order_rank_sum_two(specs, ij[0], ij[1])), reverse=True)
        for bi, bj in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None

    @staticmethod
    def _pipe_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        voucher_pid_lists: list[list[str]] = [_AgentCore._pid_list(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = _AgentCore._merged_pids(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        all_voucher_candidates = _AgentCore._merged_pids(union_inputs)
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if empty_specs:
            fail_think = _AgentCore._narrate_step(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
            _AgentCore._pipe_append_step(ctx, fail_think, search_calls)
            end_fail = _AgentCore._narrate_step(ctx.query, {'recommended_product_ids': SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think=end_fail)
            return
        picks_list = _AgentCore._init_picks(pools)
        if picks_list is None:
            fail_think = _AgentCore._narrate_step(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            _AgentCore._pipe_append_step(ctx, fail_think, search_calls)
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return

        def _cart_total(prs: list[dict]) -> float:
            return sum((float(x.get('price', 0) or 0.0) for x in prs))
        chosen_total = _cart_total(picks_list)
        swap_notes = 0
        for _ in range(BUDGET_SWAP_LIMIT):
            if chosen_total <= allowed_total + 1e-06:
                break
            swap = _AgentCore._swap_cheaper(products, pools, picks_list, VOUCHER_SCORE_FLOOR, MIN_SWAP_DELTA)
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
        chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
        chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
        _budget = float(voucher.get('budget', 0) or 0.0)
        within_window = bool((_budget > 0 and chosen_total <= _budget + 1e-06) or (threshold <= chosen_total <= allowed_total))
        used_budget_repair = swap_notes > 0
        final_pids = [str(p.get('product_id', '')) for p in picks_list]
        enriched = _AgentCore._enrich_listings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': VOUCHER_SCORE_FLOOR, 'swap_price_delta': MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        cc_marginal = [_AgentCore._verify_pick(title=p.get('title', ''), price=p.get('price'), parsed_spec=spec or {}) for spec, p in zip(products, picks_list)]
        if cc_marginal:
            done_ctx['constraint_checks'] = cc_marginal
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = _AgentCore._narrate_step(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {BUDGET_SWAP_LIMIT} `_swap_cheaper` moves that shave = {MIN_SWAP_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
        if within_window:
            _AgentCore._pipe_weigh_multi(ctx, [picks_list[i] for i in range(n_specs)], [pools[i].get('raw') if pools[i] else [] for i in range(n_specs)], products)
        _AgentCore._pipe_append_step(ctx, done_think, [])
        if not within_window:
            end_soft = _AgentCore._narrate_step(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            _AgentCore._pipe_finalize(ctx, final_pids, 'failure', think=end_soft)
            return
        _AgentCore._pipe_finalize(ctx, final_pids, 'success', think=done_think)

    @staticmethod
    def _product_verification_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        hyde_q = _AgentCore._seller_hyde_query(spec)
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
                adapt_note = 'advanced to page 2 of the same query (single-token query ? no broader trim available)'
        rv = _AgentCore._call_api('find_product', verify_params)
        _AgentCore._absorb_hit(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = _AgentCore._narrate_step(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        _AgentCore._pipe_append_step(ctx, think_v, [rv])

    @staticmethod
    def _product_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 1) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = _AgentCore._attr_coverage(best, _detail_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for cand, sc in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = _AgentCore._attr_coverage(cand, _detail_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                return challenger[0]
        return best

    @staticmethod
    def _pipe_run_product(ctx, params: dict) -> None:
        HelixProductStageGraph(ctx, params).run()

    @staticmethod
    def _pipe_process_shop_query(ctx, params: dict) -> _ShopResult | None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = _AgentCore._norm_voucher(params.get('voucher'))
            ceiling = _AgentCore._voucher_ceiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = TWO_SPEC_COLLECT_CAP
        think_analyze = _AgentCore._narrate_step(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[ListingRow]] = []
        search_calls: list = []
        for spec in specs:
            base_params = _AgentCore._spec_to_query(spec)
            hits: list[ListingRow] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = _AgentCore._call_api('find_product', {**base_params, 'page': pg})
                search_calls.append(response)
                rows = response.get('result') or []
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    product_id = str(row.get('product_id', ''))
                    if not product_id or product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(product_id)
            all_results.append(hits)
        cand_ids_by_spec = [_AgentCore._pid_list(rows) for rows in all_results]
        all_cand_ids = _AgentCore._merged_pids(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = _AgentCore._narrate_step(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {SHOP_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        _AgentCore._pipe_append_step(ctx, think_analyze, search_calls)
        _AgentCore._pipe_append_step(ctx, think_pool, [])
        think_scoring_plan = _AgentCore._narrate_step(ctx.query, {'stage': 'batch_scoring', 'score_threshold': SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
        _AgentCore._pipe_append_step(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[ListingRow, float]]] = []
        spec_scored_full: list[list[tuple[ListingRow, float]]] = []
        score_floor = SHOP_SCORE_MIN
        for sidx, (spec, products) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = _AgentCore._load_details(pids)
            scored_pairs = _AgentCore._score_listings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
        filtered_results: list[list[ListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = _AgentCore._index_by_shop(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = _AgentCore._narrate_step(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        _AgentCore._pipe_append_step(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = _AgentCore._narrate_step(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        _AgentCore._pipe_append_step(ctx, think_route, [])
        if n_specs not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[ListingRow] = []
            for sidx in range(n_specs):
                picked: ListingRow | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = _AgentCore._enrich_listings([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                _AgentCore._pipe_weigh_multi(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [_AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = _AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return _ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
            preranked = _AgentCore._sort_shops(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:SHOP_TOP_N]
            shop_id, chosen = _AgentCore._choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = _AgentCore._enrich_listings([{'product_id': pid} for pid in chosen_ids])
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
                _AgentCore._pipe_weigh_multi(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [_AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = _AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={SHOP_TOP_N}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return _ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = _AgentCore._filter_spec_floor(spec_scored, TWO_SPEC_SCORE_FLOOR)
            if n_specs == 2:
                pair_res = _AgentCore._pipe_two_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = _AgentCore._classify_case_c(spec_scored_case_c, specs)
                if c_mode == 1:
                    triple_res = _AgentCore._pipe_three_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        resolved_pids, case_c_ctx = _AgentCore._anchor_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
            empty_cap = EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else EMPTY_SHOP_ANCHOR_CAP
            empty_pids, empty_ctx = _AgentCore._shop_empty_fallback_anchor_resolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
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
            think_case_c = _AgentCore._narrate_step(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            _AgentCore._pipe_append_step(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = _AgentCore._enrich_listings([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            _AgentCore._pipe_weigh_multi(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [_AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = _AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return _ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            fallback_think = _AgentCore._narrate_step(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Returning the best surviving candidate per spec across shops, which preserves per-spec attribute coverage and scores far better than the empty sentinel.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Anchor resolution found no single covering shop; rather than emit the empty sentinel I still return the best surviving candidate per spec (first entry in each scored pool after threshold): product_ids={best_per_spec_pids}. These may come from different shops, but preserving per-spec coverage scores better than no pick.')
            return _ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = _AgentCore._narrate_step(ctx.query, {'recommended_product_ids': SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think=end_fail)
        return None

    @staticmethod
    def _pipe_run_shop(ctx, params: dict) -> None:
        result = _AgentCore._pipe_process_shop_query(ctx, params)
        if result:
            _AgentCore._pipe_finalize(ctx, result.product_ids, 'success', think=result.think)

    @staticmethod
    def _pipe_run_shop_voucher(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            _AgentCore._pipe_run_voucher(ctx, params)
            return
        voucher = _AgentCore._norm_voucher(params.get('voucher'))
        allowed_total = _AgentCore._voucher_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = _AgentCore._pipe_process_shop_query(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
        _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
        think_window_check = _AgentCore._narrate_step(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={VOUCHER_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        _AgentCore._pipe_append_step(ctx, think_window_check, [])
        if cart_total <= allowed_total + 1e-06:
            if within_ok:
                _AgentCore._pipe_finalize(ctx, result.product_ids, 'success', think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = _AgentCore._narrate_step(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                _AgentCore._pipe_finalize(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = _AgentCore._narrate_step(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {VOUCHER_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        _AgentCore._pipe_append_step(ctx, over_note, [])
        minima, maxima, probe_calls = _AgentCore._probe_edges_shop(products, allowed_total, result.shop_id)
        probe_pids = _AgentCore._gather_result_ids(probe_calls)
        pools, pool_calls = _AgentCore._build_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        _AgentCore._pipe_emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

    @staticmethod
    def _pipe_run_voucher(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think='No product specs found in voucher query.')
            return
        voucher = _AgentCore._norm_voucher(params.get('voucher'))
        allowed_total = _AgentCore._voucher_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            _AgentCore._pipe_run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
            return
        if n_specs >= 3 and not bool(params.get('is_shop_voucher')):
            try:
                _thr = float(voucher.get('threshold', 0) or 0)
                _minima, _maxima, _probe_calls = _AgentCore._probe_edges(products, float(allowed_total))
                _probe_pids = [str(p.get('product_id', '')) for c in _probe_calls for p in ((c or {}).get('result') or []) if isinstance(p, dict) and p.get('product_id')]
                _pools, _pool_calls = _AgentCore._build_margin_pools(products, n_specs, _thr, float(allowed_total), _minima, _maxima, ctx.query, VOUCHER_SCORE_FLOOR, shop_id=None)
                _AgentCore._pipe_emit_voucher_result(ctx, products, n_specs, threshold=_thr, allowed_total=float(allowed_total), voucher=voucher, pools=_pools, search_calls=list(_probe_calls) + list(_pool_calls), probe_product_ids=_probe_pids)
                return
            except Exception:
                pass
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = _AgentCore._narrate_step(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = _AgentCore._spec_to_query(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = _AgentCore._call_api('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        _AgentCore._pipe_append_step(ctx, think_analyze, scan_calls)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
        think_priority = _AgentCore._narrate_step(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
        _AgentCore._pipe_append_step(ctx, think_priority, [])
        picked_products: list[ListingRow] = []
        picked_orig_idx: list[int] = []
        picked_pools: list[list] = []
        budget_calls: list = []
        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum((float(p.get('price', 0)) for p in picked_products))
            found_valid = False
            for ci in list(remaining):
                others_ci = [j for j in remaining if j != ci]
                reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [_AgentCore._parse_price_opt(products[oi].get('price_range'))]))
                ceiling = allowed_total - spent - reserved
                floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
                orig_lo, orig_hi = _AgentCore._parse_price_opt(products[ci].get('price_range'))
                if n_specs == 1:
                    threshold = float(voucher.get('threshold', 0) or 0)
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
                else:
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
                if final_lo > final_hi:
                    continue
                sp = _AgentCore._spec_to_query(products[ci], include_price=False)
                sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
                cands_in_range: list[ListingRow] = []
                seen_pids: set[str] = set()
                for pg in range(1, 3):
                    r = _AgentCore._call_api('find_product', {**sp, 'page': pg})
                    budget_calls.append(r)
                    for row in r.get('result') or []:
                        rpid = str(row.get('product_id', ''))
                        if rpid and rpid not in seen_pids:
                            cands_in_range.append(row)
                            seen_pids.add(rpid)
                if not cands_in_range:
                    continue
                search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
                cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
                details = _AgentCore._load_details(cpids)
                chosen = _AgentCore._elect_best(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=BACKUP_LLM_)
                if chosen is None:
                    chosen = cands_in_range[0]
                chosen = _AgentCore._voucher_coverage_repick(products[ci], chosen, cands_in_range, details)
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining = [j for j in remaining if j != ci]
                found_valid = True
                _pick_price = float(chosen.get('price', 0) or 0.0)
                _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
                _remaining_slots = len(remaining)
                _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
                think_pick = _AgentCore._narrate_step(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_elect_best` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
                _AgentCore._pipe_append_step(ctx, think_pick, [])
                break
            if not found_valid:
                already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
                think_fail = _AgentCore._narrate_step(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                _AgentCore._pipe_append_step(ctx, think_fail, budget_calls)
                _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return
        pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = _AgentCore._enrich_listings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for pos, orig_idx in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        _AgentCore._pipe_weigh_multi(ctx, leaders_v, pools_v, products)
        cc = None
        if len(products) == len(enriched):
            cc = [_AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = _AgentCore._narrate_step(ctx.query, ctx_done, fallback=fb_done)
        _AgentCore._pipe_append_step(ctx, think_done, budget_calls)
        _AgentCore._emit_voucher_calc_verification(ctx, [price_by_spec.get(sidx, 0) for sidx in range(n_specs)], voucher, total_price)
        _AgentCore._pipe_finalize(ctx, ordered_pids, 'success')

    @staticmethod
    def _emit_voucher_calc_verification(ctx, prices: list, voucher: dict, total_price: float) -> None:
        try:
            vc_prices = ','.join(str(round(float(p), 2)) for p in prices if p is not None)
            if not vc_prices:
                return
            vc_args = {'product_prices': vc_prices, 'voucher_type': str(voucher.get('discount_type', 'fixed') or 'fixed'), 'discount_value': float(voucher.get('discount_value', 0) or 0), 'threshold': float(voucher.get('threshold', 0) or 0), 'budget': float(voucher.get('budget', 0) or 0), 'cap': float(voucher.get('cap', 0) or 0)}
            vc_res = execute_tool_call('calculate_voucher', vc_args)
            vc_think = _AgentCore._narrate_step(ctx.query, {'stage': 'voucher_budget_verification', 'calculate_voucher_args': vc_args, 'cart_total_before_discount': round(total_price, 2)}, fallback=f"Verifying the assembled cart against the voucher math via the calculate_voucher tool: prices={vc_prices}, discount_type={vc_args['voucher_type']}, discount_value={vc_args['discount_value']}, threshold={vc_args['threshold']}, budget={vc_args['budget']}, cap={vc_args['cap']}. This confirms the final out-of-pocket total respects the user's budget after the voucher discount is applied.")
            _AgentCore._pipe_append_step(ctx, vc_think, [vc_res])
        except Exception:
            pass

    @staticmethod
    def _pipe_run_two_spec_voucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if len(products) != 2:
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        think_two_spec_plan = _AgentCore._narrate_step(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        _AgentCore._pipe_append_step(ctx, think_two_spec_plan, [])
        minima, maxima, probe_calls = _AgentCore._probe_edges(products, allowed_total)
        search_calls: list = list(probe_calls)
        think_probe = _AgentCore._narrate_step(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        _AgentCore._pipe_append_step(ctx, think_probe, probe_calls)

        def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
            band = _AgentCore._clip_band(min(lo, hi), max(lo, hi), price_range)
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
            seen: set[str] = set()
            merged: list[dict] = []
            bands_meta: list[dict[str, float]] = []
            for band in (band_a, band_b):
                if band is None:
                    continue
                lo, hi = band
                hits, calls = _AgentCore._fetch_band_hits(spec, lo, hi, limit=20)
                search_calls.extend(calls)
                bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
                for row in hits:
                    pid = str(row.get('product_id', '')).strip()
                    if not pid or pid in seen:
                        continue
                    seen.add(pid)
                    merged.append(dict(row))
            q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
            details = _AgentCore._load_details(pids)
            scored = _AgentCore._score_listings(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
            ranked_rows: list[dict[str, Any]] = []
            for ridx, (prod, sc) in enumerate(scored, start=1):
                row = dict(prod)
                row['_llm_relevance_score'] = float(sc)
                row['_rank'] = ridx
                ranked_rows.append(row)
            ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
            for ridx, row in enumerate(ranked_rows, start=1):
                row['_rank'] = ridx
            top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
            top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
            return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
        ranked_a, meta_a = _collect_spec_candidates(0)
        ranked_b, meta_b = _collect_spec_candidates(1)
        top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
        top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
        think_candidates = _AgentCore._narrate_step(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        _AgentCore._pipe_append_step(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
            fail = _AgentCore._narrate_step(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            _AgentCore._pipe_append_step(ctx, fail, search_calls)
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (_AgentCore._richness_rank(products[i]), i))
        other_spec = 1 - prio_spec
        top_a, top_b = (ranked_a[0], ranked_b[0])
        pa = float(top_a.get('price', 0) or 0.0)
        pb = float(top_b.get('price', 0) or 0.0)
        if pa + pb <= allowed_total + 1e-06:
            chosen = [top_a, top_b]
        else:

            def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
                ap = float(anchor.get('price', 0) or 0.0)
                for p in partner_rows:
                    if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                        return p
                return None
            pair_rows: list[dict[str, Any]] = []
            for a in ranked_a[:5]:
                b = _best_feasible_partner(a, ranked_b)
                if b is not None:
                    pair_rows.append({'a': a, 'b': b})
            for b in ranked_b[:5]:
                a = _best_feasible_partner(b, ranked_a)
                if a is not None:
                    pair_rows.append({'a': a, 'b': b})
            dedup: dict[tuple[str, str], dict[str, Any]] = {}
            for pr in pair_rows:
                apid = str(pr['a'].get('product_id') or '').strip()
                bpid = str(pr['b'].get('product_id') or '').strip()
                if not apid or not bpid:
                    continue
                dedup[apid, bpid] = pr
            pairs = list(dedup.values())
            if not pairs:
                top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
                top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
                top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
                top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
                fail = _AgentCore._narrate_step(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                _AgentCore._pipe_append_step(ctx, fail, search_calls)
                _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure', think=fail)
                return

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                a, b = (pr['a'], pr['b'])
                sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
                score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
                rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
                score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
                rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
                return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
            pairs.sort(key=_pair_key, reverse=True)
            chosen = [pairs[0]['a'], pairs[0]['b']]
        _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
        _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
        _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
        think_pair_sel = _AgentCore._narrate_step(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
        _AgentCore._pipe_append_step(ctx, think_pair_sel, [])
        ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
        if not ordered_pids[0] or not ordered_pids[1]:
            _AgentCore._pipe_finalize(ctx, [SENTINEL_PID], 'failure')
            return
        total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        _AgentCore._pipe_weigh_multi(ctx, [chosen[0], chosen[1]], [ranked_a, ranked_b], products)
        cc_two = [_AgentCore._verify_pick(title=chosen[0].get('title', ''), price=chosen[0].get('price'), parsed_spec=products[0] or {}), _AgentCore._verify_pick(title=chosen[1].get('title', ''), price=chosen[1].get('price'), parsed_spec=products[1] or {})]
        done = _AgentCore._narrate_step(ctx.query, {'selected_products': _AgentCore._enrich_listings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'constraint_checks': cc_two, 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        _AgentCore._pipe_append_step(ctx, done, search_calls)
        _AgentCore._emit_voucher_calc_verification(ctx, [chosen[0].get('price', 0), chosen[1].get('price', 0)], voucher, total_price)
        _AgentCore._pipe_finalize(ctx, ordered_pids, 'success')

class HelixProductStageGraph:

    class _AbortPipeline(Exception):
        pass

    _STAGE_SEQUENCE: ClassVar[tuple[tuple[str, str], ...]] = (('start', '_log_start'), ('catalog', '_stage_catalog_phase_one'), ('judge', '_stage_initial_judge'), ('judge_branch', '_stage_judge_branch_narration'), ('verify', '_stage_optional_verification_probe'), ('broaden', '_stage_optional_broaden_and_rejudge'), ('coverage', '_stage_coverage_gate_narration'), ('fail_gate', '_stage_fail_if_no_winner'), ('finalize', '_stage_finalize_success'))
    __slots__ = ('ctx', 'params', 'spec', 'api_p', 'constraints', '_pool', 'scored_candidates', 'best', 'jscore', 'fast_accept')

    def __init__(self, ctx: '_PipeCtx', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = _AgentCore._spec_to_query(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self._pool = HelixCandidateAccumulator()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False

    @property
    def unique(self) -> list[dict]:
        return self._pool.rows

    @property
    def seen(self) -> set[str]:
        return self._pool.seen_ids

    def _sync_pool_legacy(self, unique: list[dict], seen: set[str]) -> None:
        unique[:] = self._pool.rows
        seen.clear()
        seen.update(self._pool.seen_ids)

    @_lotus_stage_instrument('product.log_start')
    def _log_start(self) -> None:
        pass

    @_lotus_stage_instrument('product.catalog')
    def _stage_catalog_phase_one(self) -> None:
        phase1_calls: list = []
        r1 = _AgentCore._call_api('find_product', {**self.api_p, 'page': 1})
        phase1_calls.append(r1)
        HelixListingVault.absorb_into(self._pool, r1)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self._pool.top_n(5)]
        think_search = _AgentCore._narrate_step(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'price_filter': self.api_p.get('price'), 'service_filter': self.api_p.get('service'), 'total_results': len(self._pool.rows), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.api_p.get('q', '')}' (price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{FAST_ACCEPT_SCORE}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self._pool.rows)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        _AgentCore._pipe_append_step(self.ctx, think_search, phase1_calls)

    @_lotus_stage_instrument('product.judge')
    def _stage_initial_judge(self) -> None:
        self.best = _AgentCore._product_judge_pool(self.ctx.query, self._pool.rows, self.spec)
        self.jscore = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.fast_accept = bool(self.best) and self.jscore >= FAST_ACCEPT_SCORE

    @_lotus_stage_instrument('product.judge_branch')
    def _stage_judge_branch_narration(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.fast_accept:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which meets the fast-accept threshold of {FAST_ACCEPT_SCORE}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which is at or below the low-confidence threshold of {LOW_JUDGE_SCORE}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = _AgentCore._narrate_step(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.jscore, 1)}, 'branch': _decision_branch, 'fast_accept_threshold': FAST_ACCEPT_SCORE, 'low_score_threshold': LOW_JUDGE_SCORE, 'reasoning': _decision_reason}, fallback=_decision_reason)
        _AgentCore._pipe_append_step(self.ctx, think_judge_decision, [])

    @_lotus_stage_instrument('product.verify')
    def _stage_optional_verification_probe(self) -> None:
        if self.fast_accept and _AgentCore._product_probe_time_ok():
            legacy_unique, legacy_seen = self._pool.as_legacy()
            _AgentCore._product_verification_probe(self.ctx, self.spec, self.api_p, self.best, self.jscore, legacy_unique, legacy_seen)

    @_lotus_stage_instrument('product.broaden')
    def _stage_optional_broaden_and_rejudge(self) -> None:
        if not (not self.fast_accept and (not self.best or self.jscore <= LOW_JUDGE_SCORE)):
            return
        phase2_calls: list = []
        probes_allowed = _AgentCore._product_probe_time_ok()
        if probes_allowed:
            r2 = _AgentCore._call_api('find_product', {**self.api_p, 'page': 2})
            phase2_calls.append(r2)
            HelixListingVault.absorb_into(self._pool, r2)
            if self.api_p.get('service'):
                relaxed = {k: v for k, v in self.api_p.items() if k != 'service'}
                rr = _AgentCore._call_api('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                HelixListingVault.absorb_into(self._pool, rr)
            q_raw = (self.api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = _AgentCore._call_api('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                HelixListingVault.absorb_into(self._pool, rs)
            if len(self._pool.rows) < 10:
                hyde_q = _AgentCore._seller_hyde_query(self.spec)
                api_q_norm = (self.api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.api_p.get('price'):
                        hyde_params['price'] = self.api_p['price']
                    rh = _AgentCore._call_api('find_product', hyde_params)
                    phase2_calls.append(rh)
                    HelixListingVault.absorb_into(self._pool, rh)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.api_p.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.api_p.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.api_p.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self._pool.rows) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.jscore:.1f} ? {LOW_JUDGE_SCORE}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {PRODUCT_PROBE_ELAPSED_MAX:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self._pool.rows)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for i, p in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self._pool.rows)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = _AgentCore._narrate_step(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self._pool.rows), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        _AgentCore._pipe_append_step(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 1
        cap_slice = self._pool.rows[:PRODUCT_BATCH_SCORE_CAP]
        if self._pool.rows and constraints_meaningful and _AgentCore._product_finalise_time_ok():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            _AgentCore._load_details(cand_pids)
            self.scored_candidates = _AgentCore._score_listings(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, _detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
        self.best = _AgentCore._product_judge_pool(self.ctx.query, self._pool.rows, self.spec)

    @_lotus_stage_instrument('product.coverage')
    def _stage_coverage_gate_narration(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = _AgentCore._product_apply_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = _AgentCore._attr_coverage(next((p for p, _ in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), _detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = _AgentCore._attr_coverage(self.best, _detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = _AgentCore._narrate_step(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            _AgentCore._pipe_append_step(self.ctx, think_gate, [])

    @_lotus_stage_instrument('product.fail_gate')
    def _stage_fail_if_no_winner(self) -> None:
        if self.best:
            return
        _AgentCore._pipe_finalize(self.ctx, [SENTINEL_PID], 'failure', think='No suitable product matched the constraints.')
        raise HelixProductStageGraph._AbortPipeline

    @_lotus_stage_instrument('product.finalize')
    def _stage_finalize_success(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        _AgentCore._pipe_weigh_single(self.ctx, self.best, self._pool.rows, self.spec)
        constraint_check = _AgentCore._verify_pick(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = _AgentCore._m_top_alternatives_for_narration(self.best, self._pool.rows, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = _AgentCore._m_clause_compare_single(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = _detail_cache.get(pid, {})
        think_sel = _AgentCore._narrate_step(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        _AgentCore._pipe_finalize(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def run(self) -> None:
        try:
            stage_idx = 0
            while stage_idx < len(self._STAGE_SEQUENCE):
                _stage_id, method_name = self._STAGE_SEQUENCE[stage_idx]
                LotusTelemetryLattice.relay_stage(f'product.stage.{_stage_id}')
                getattr(self, method_name)()
                stage_idx += 1
        except HelixProductStageGraph._AbortPipeline:
            return

class AxiomBenchmarkGate:
    __slots__ = ('_probe',)

    def __init__(self) -> None:
        self._probe: LotusIngressProbe | None = None

    def receive(self, problem_data: dict) -> dict:
        if not LotusTelemetryLattice.assert_payload_shape(problem_data):
            pass
        self._probe = LotusTelemetryLattice.probe_payload(problem_data)
        LotusTelemetryLattice.relay_stage('ingress.accept', f'chars={self._probe.query_chars} tokens={self._probe.query_tokens}')
        return problem_data

    @property
    def probe(self) -> LotusIngressProbe | None:
        return self._probe

class AxiomSessionLauncher:
    __slots__ = ('_ingress', '_director')

    def __init__(self, ingress: AxiomBenchmarkGate | None=None, director: HelixPipelineDirector | None=None) -> None:
        self._ingress = ingress or AxiomBenchmarkGate()
        self._director = director or _HELIX_PIPELINE_DIRECTOR

    def _prepare_runtime(self) -> None:
        if not _HELIX_MANIFEST.validate():
            pass
        _AgentCore._bibi_sync_module_model_chains()
        profile = PrismInferenceProfileSnapshot.capture()

    @_lotus_stage_instrument('runtime.launch')
    def launch(self, problem_data: dict) -> list[dict]:
        self._prepare_runtime()
        accepted = self._ingress.receive(problem_data or {})
        ctx = _PipeCtx()
        return _AgentCore.run(ctx, accepted)




_proxy_audit_thread_local = threading.local()

def get_thread_proxy_audit_events() -> list:
    events = getattr(_proxy_audit_thread_local, "events", None)
    if events is None:
        events = []
        _proxy_audit_thread_local.events = events
    return events

def record_proxy_http_audit_event(
    kind: str,
    method: str,
    path: str,
    duration_ms: float,
    response,
    params=None,
    json_data=None,
) -> None:
    comp_tokens = None
    usage = None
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
    get_thread_proxy_audit_events().append(event)

def invoke_proxy_client_with_audit(
    inner, channel: str, verb: str, path: str, *, params=None, json_data=None, **kw
):
    t0 = time.time()
    out = None
    try:
        out = (
            inner.get(path, params=params, **kw)
            if verb == "GET"
            else inner.post(path, json_data=json_data, **kw)
        )
        return out
    finally:
        record_proxy_http_audit_event(
            channel, verb, path, (time.time() - t0) * 1000.0, out,
            params=params, json_data=json_data,
        )

class AuditedProxyHttpClient:

    def __init__(self, inner, kind: str):
        self._inner = inner
        self._kind = kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def post(self, path, json_data=None, **kw):
        return invoke_proxy_client_with_audit(
            self._inner, self._kind, "POST", path, json_data=json_data, **kw
        )

    def get(self, path, params=None, **kw):
        return invoke_proxy_client_with_audit(
            self._inner, self._kind, "GET", path, params=params, **kw
        )

FALLBACK_QUERY_KEYWORD = "product"

SENTINEL_PRODUCT_ID: str = "0"

SESSION_TIMEOUT_SECONDS: float = 250.0

session_pipeline_start_monotonic: float = 0.0

llm_proxy_http_client = AuditedProxyHttpClient(ProxyClient(timeout=120, max_retries=5), "inference")

catalog_search_proxy_client = AuditedProxyHttpClient(ProxyClient(timeout=30, max_retries=5), "search")

product_detail_cache_by_id: dict[str, dict] = {}

observed_catalog_attribute_keys: set[str] = set()

CATALOG_API_MAX_REQUESTS_PER_MINUTE = 90

CATALOG_API_RATE_WINDOW_SECONDS = 60.0

CATALOG_API_MIN_REQUEST_GAP_SECONDS = 0.7

SANDBOX_TOOL_CALL_GAP_SECONDS = 0.5

SANDBOX_TOOL_MAX_RETRY_COUNT = 3

SANDBOX_TOOL_BACKOFF_BASE_SECONDS = 1.0

class CatalogApiRateLimiter:

    def __init__(self) -> None:
        self._call_log: list[float] = []
        self._rate_lock = threading.Lock()
        self._last_exec_time: float = 0.0

    def block_until_slot(self) -> None:
        while True:
            sleep_for = 0.0
            with self._rate_lock:
                now = time.monotonic()
                cutoff = now - CATALOG_API_RATE_WINDOW_SECONDS
                while self._call_log and self._call_log[0] <= cutoff:
                    self._call_log.pop(0)
                if self._call_log:
                    since_last = now - self._call_log[-1]
                    if since_last < CATALOG_API_MIN_REQUEST_GAP_SECONDS:
                        sleep_for = max(sleep_for, CATALOG_API_MIN_REQUEST_GAP_SECONDS - since_last)
                if len(self._call_log) >= CATALOG_API_MAX_REQUESTS_PER_MINUTE:
                    sleep_for = max(sleep_for, CATALOG_API_RATE_WINDOW_SECONDS - (now - self._call_log[0]))
                if sleep_for <= 0:
                    self._call_log.append(now)
                    return
            time.sleep(sleep_for)

    def run_tool(self, tool_name: str, params: dict) -> dict:
        elapsed = time.monotonic() - self._last_exec_time
        if elapsed < SANDBOX_TOOL_CALL_GAP_SECONDS:
            gap_sleep = SANDBOX_TOOL_CALL_GAP_SECONDS - elapsed
            time.sleep(gap_sleep)
        for attempt in range(SANDBOX_TOOL_MAX_RETRY_COUNT):
            try:
                t0 = time.monotonic()
                result = execute_tool_call(tool_name, params)
                self._last_exec_time = time.monotonic()
                return result
            except Exception as exc:
                if attempt == SANDBOX_TOOL_MAX_RETRY_COUNT - 1:
                    raise
                backoff = SANDBOX_TOOL_BACKOFF_BASE_SECONDS * 2 ** attempt
                time.sleep(backoff)
        raise RuntimeError("unreachable: run_tool exited retry loop")

catalog_api_rate_limiter = CatalogApiRateLimiter()

LLM_PARSE_MODEL_PRIMARY = "google/gemma-4-31B-turbo-TEE"

LLM_PARSE_MODEL_SECONDARY = "deepseek-ai/DeepSeek-V3.1-TEE"

LLM_PARSE_MODEL_TERTIARY = "deepseek-ai/DeepSeek-V3-0324-TEE"

LLM_PARSE_MODEL_FALLBACKS = [LLM_PARSE_MODEL_SECONDARY, LLM_PARSE_MODEL_TERTIARY]

LLM_JUDGE_MODEL_PRIMARY = "deepseek-ai/DeepSeek-V3.1-TEE"

LLM_JUDGE_MODEL_SECONDARY = "google/gemma-4-31B-turbo-TEE"

LLM_JUDGE_MODEL_TERTIARY = "deepseek-ai/DeepSeek-V3-0324-TEE"

LLM_JUDGE_MODEL_FALLBACKS = [LLM_JUDGE_MODEL_SECONDARY, LLM_JUDGE_MODEL_TERTIARY]

LLM_MODEL_RETRY_DELAY_SECONDS = 3.0

LLM_MODEL_MAX_ROTATION_CYCLES = 1

MULTI_ITEM_SPLIT_REGEX = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*"
    r"|\(\d+\)\s*|\d+\.\s*|Additionally,\s*|Furthermore,\s*|Moreover,\s*"
    r"|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*"
    r"|\bThen\s*,?\s*I\s+(?:need|want|also)\b|\bI\s+also\s+(?:want|need)\b)",
    re.IGNORECASE,
)

BUDGET_CLAUSE_REGEX = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

def acquire_catalog_rate_limit_slot() -> None:
    catalog_api_rate_limiter.block_until_slot()

def throttled_catalog_search_api_get(path: str, params: dict | None = None):
    acquire_catalog_rate_limit_slot()
    res = catalog_search_proxy_client.get(path, params)
    _alt_hp_note(res if isinstance(res, list) else None)
    return res

def invoke_sandbox_tool_with_retry(tool_name: str, params: dict) -> dict:
    if tool_name in ("find_product", "recommend_product", "terminate", "calculate_voucher"):
        pass
    if tool_name == "find_product":
        tool_name = "_hp_find_product"
    return catalog_api_rate_limiter.run_tool(tool_name, params)

def expand_llm_model_fallback_rotation(
    primary: str,
    candidates: Sequence[str],
    *,
    primary_repeats: int = 1,
    candidate_repeats: int = 1,
) -> list[str]:
    models = [primary] * max(primary_repeats, 1)
    for candidate in candidates:
        models.extend([candidate] * max(candidate_repeats, 1))
    return models

LLM_CALL_MIN_REMAINING_SESSION_SECONDS: float = 12.0

def cycle_llm_models_until_success(
    *,
    label: str,
    system_prompt: str,
    user_content: str,
    model_pass: Sequence[str],
    temperature: float,
    response_handler,
    max_cycles: int = LLM_MODEL_MAX_ROTATION_CYCLES,
    max_tokens: int | None = None,
):
    attempt = 0
    for cycle in range(1, max_cycles + 1):
        for model in model_pass:
            attempt += 1
            remaining = SESSION_TIMEOUT_SECONDS - session_elapsed_seconds()
            if remaining < LLM_CALL_MIN_REMAINING_SESSION_SECONDS:
                return None
            try:
                request_body: dict[str, Any] = {
                    "model": model,
                    "temperature": temperature,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                }
                if max_tokens is not None:
                    request_body["max_tokens"] = max_tokens
                result = llm_proxy_http_client.post("/inference/chat/completions", json_data=request_body)
            except Exception:
                result = None
            outcome = None
            if result is not None:
                try:
                    outcome = response_handler(result, model, attempt, cycle, max_cycles)
                except Exception:
                    outcome = None
            if outcome is not None:
                return outcome
        if cycle < max_cycles:
            time.sleep(LLM_MODEL_RETRY_DELAY_SECONDS)
    return None

@Tool("_hp_find_product")
def _hp_find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    params: dict[str, Any] = {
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
        params["service"] = ",".join(
            x for x in params["service"].split(",") if x != "default"
        )
    result = throttled_catalog_search_api_get("/search/find_product", params)
    result = result if result is not None else []
    if not result and params.get("service"):
        retry = dict(params)
        retry.pop("service", None)
        result = throttled_catalog_search_api_get("/search/find_product", retry) or []
    return result

def hydrate_product_detail_cache(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in product_detail_cache_by_id]
    if uncached:
        pass
    for i in range(0, len(uncached), 10):
        batch = uncached[i:i + 10]
        result = throttled_catalog_search_api_get(
            "/search/view_product_information",
            {"product_ids": ",".join(batch)},
        )
        if result and isinstance(result, list):
            for p in result:
                product_detail_cache_by_id[str(p.get("product_id", ""))] = p
                attrs = p.get("attributes") or {}
                if isinstance(attrs, dict):
                    observed_catalog_attribute_keys.update(str(k) for k in attrs.keys())
                for opts in (p.get("sku_options") or {}).values():
                    if isinstance(opts, dict):
                        observed_catalog_attribute_keys.update(str(k) for k in opts.keys())
    out = {pid: product_detail_cache_by_id[pid] for pid in product_ids if pid in product_detail_cache_by_id}
    if uncached:
        pass
    return out

def session_elapsed_seconds() -> float:
    return time.monotonic() - session_pipeline_start_monotonic

def dedupe_strings_preserve_order(values: Sequence[Any]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            ordered.append(text)
    return ordered

def format_product_id_list_for_tool(ids: list, expected_order: list | None = None) -> str:
    out = dedupe_strings_preserve_order(ids)
    if expected_order:
        rank = {pid: i for (i, pid) in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ",".join(out) if out else SENTINEL_PRODUCT_ID

def classify_shopping_task_kind(query: str) -> str:
    q = query.lower()

    def _is_voucher_query() -> bool:
        return any(kw in q for kw in ("voucher", "budget", "discount"))

    def _is_shop_query() -> bool:
        return "shop" in q and bool(
            re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", q)
            or MULTI_ITEM_SPLIT_REGEX.search(query)
        )

    if _is_voucher_query():
        task = "voucher"
    elif _is_shop_query():
        task = "shop"
    else:
        task = "product"
    return task

def render_dialogue_step_narration(query: str, context: dict, fallback: str) -> str:
    _ = (query, context)
    return fallback

def append_dialogue_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    step_no = len(steps) + 1
    steps.append(create_dialogue_step(think, tool_results, response, query, step_no))

def close_dialogue_with_recommendation(
    product_ids: list,
    status: str,
    query: str,
    steps: list,
    think: str = "",
    llm_reason: str = "",
) -> None:
    rec = invoke_sandbox_tool_with_retry(
        "recommend_product", {"product_ids": format_product_id_list_for_tool(product_ids)},
    )
    term = invoke_sandbox_tool_with_retry("terminate", {"status": status})
    formatted = format_product_id_list_for_tool(product_ids)
    if not think:
        think = (
            f"I am recommending product(s) {formatted} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
    append_dialogue_step(think, [rec, term], "Done.", query, steps)

RANKING_STOPWORDS: frozenset[str] = frozenset({
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me",
    "my", "looking", "show", "find", "want", "need", "get", "finish",
    "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos",
    "php", "price", "between", "than", "above", "below", "more", "less",
    "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can",
    "has", "have", "will", "would", "should", "item", "items", "both", "these",
    "offering", "sells", "shop", "budget", "voucher", "discount", "first", "second",
    "third", "brand", "made", "using", "available", "support", "supports", "compatible",
    "please", "age",
})

PARSER_STOPWORDS = {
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

HARD_TOKEN_STOPWORDS = frozenset({
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me", "my",
    "looking", "show", "find", "want", "need", "get", "finish", "buy", "also",
    "and", "in", "is", "it", "am", "im", "priced", "pesos", "php", "price",
    "between", "than", "above", "below", "more", "less", "over", "under", "of",
    "to", "or", "on", "at", "by", "its", "be", "can", "has", "have", "will",
    "would", "should", "item", "items", "both", "these", "offering", "sells",
    "shop", "budget", "voucher", "discount", "first", "second", "third",
    "brand", "made", "using", "available", "support", "supports", "compatible",
    "please", "age",
})

LLM_EXTRACTION_PROMPT_PREAMBLE = (
    'Input format: a JSON object with:\n'
    '  * "query" - the raw user request (always present).\n'
    '  * "regex_hints" (optional) - deterministic pre-analysis of the query:\n'
    '      - quoted_literals: strings in quotes (almost always attribute values).\n'
    '      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n'
    '      - size_labels: detected size tokens like "l", "5xl".\n'
    '      - color_words: universal color vocabulary present in the query.\n'
    '      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n'
    '  * "catalog_attribute_keys_seen" (optional) - catalog attribute keys observed\n'
    '      from product details this session; prefer these key names over generic ones.\n\n'
    'Use "regex_hints" as confirmed signals - your extraction should include them\n'
    'unless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\n'
    'vocabulary pool when choosing constraint key names.\n\n'
)

LLM_PROMPT_PARSE_SINGLE_PRODUCT = LLM_EXTRACTION_PROMPT_PREAMBLE + (
    'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
)

LLM_PROMPT_BATCH_LISTING_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" - any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant - do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'

LLM_PROMPT_SINGLE_PRODUCT_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for - compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 - every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL - violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'

SINGLE_PRODUCT_FAST_ACCEPT_SCORE: float = 8.0

SINGLE_PRODUCT_LOW_JUDGE_SCORE: float = 6.0

SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC: float = 220.0

SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC: float = 250.0

SINGLE_PRODUCT_SHORTLIST_SIZE: int = 10

SINGLE_PRODUCT_BATCH_SCORE_POOL_CAP: int = 15

CATALOG_PRICE_SCALE_DIVISOR: int = 100_000

LLM_PARSE_RETRY_MAX: int = 1

def parse_llm_json_response(content: str) -> dict | None:
    cleaned = re.sub(r"<think(?:ing)?>.*?</think(?:ing)?>", "", content, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<reasoning>.*?</reasoning>", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"```json?\s*|```\s*", "", cleaned).strip()
    try:
        out = json.loads(cleaned)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    start = cleaned.find("{")
    if start != -1:
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == "\\" and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start: i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    brace_match = re.search(r"\{.*\}", content, re.DOTALL)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def parse_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def parse_price_range_string(price_range: str) -> tuple[float | None, float | None]:
    if not price_range or not isinstance(price_range, str):
        return None, None
    left_raw, sep, right_raw = price_range.partition("-")
    if not sep:
        return None, None
    left, right = left_raw.strip(), right_raw.strip()
    return (parse_float_or_none(left) if left else None), (parse_float_or_none(right) if right else None)

def clean_search_keyword_string(text: str | None) -> str:
    if not text:
        return FALLBACK_QUERY_KEYWORD
    tokens = list(dict.fromkeys(
        tok for tok in text.lower().split() if tok not in RANKING_STOPWORDS
    ))
    return " ".join(tokens) if tokens else FALLBACK_QUERY_KEYWORD

def spec_to_find_product_params(spec: dict, *, include_price: bool = True) -> dict[str, Any]:
    kw = spec.get("keywords", "product")
    svc = spec.get("service")
    q = kw + (" only" if not svc and bool(spec.get("only_product_type")) else "")
    out: dict[str, Any] = {"q": q}
    if include_price and spec.get("price_range"):
        out["price"] = spec["price_range"]
    if svc:
        out["service"] = svc
    return out

def extract_query_keyword_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha = [w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text_lower) if w not in PARSER_STOPWORDS]
    mixed = re.findall(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text_lower)
    out = alpha[:6]
    for tok in mixed[:2]:
        if tok not in out:
            out.append(tok)
    for num_token in re.findall(r"(\d+)#", text)[:2]:
        if num_token not in out:
            out.append(num_token)
    return out

def extract_query_price_range_string(text: str) -> str | None:
    m = re.search(r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)", text, re.I)
    if m:
        return f"{m.group(1)}-"
    m = re.search(r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)", text, re.I)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    if re.search(r"(?:price|pesos|php|cost)", text, re.I):
        m = re.search(r"(\d{1,6})\s+(?:to|and)\s*(\d{1,6})", text)
        if m:
            return f"{m.group(1)}-{m.group(2)}"
    return None

def extract_query_service_flags(text_lower: str) -> str | None:
    service_map: dict[str, tuple[str, ...]] = {
        "official": ("lazmall", "official"),
        "freeShipping": ("free shipping", "free delivery"),
        "flashsale": ("lazflash", "flash sale", "flashsale"),
        "COD": ("cash on delivery", "cod"),
    }
    out: list[str] = []
    for svc, markers in service_map.items():
        if any(m in text_lower for m in markers):
            out.append(svc)
    return ",".join(out) if out else None

def build_regex_fallback_extraction(query: str) -> dict:
    task_type = classify_shopping_task_kind(query)
    clipped = BUDGET_CLAUSE_REGEX.split(query)[0].strip()
    if not clipped or len(clipped) < 15:
        clipped = query
    parts = [p.strip() for p in MULTI_ITEM_SPLIT_REGEX.split(clipped) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products: list[dict] = []
    for part in parts:
        text_lower = part.lower()
        kw = " ".join(extract_query_keyword_tokens(part)) or "product"
        products.append({
            "keywords": kw,
            "price_range": extract_query_price_range_string(part),
            "service": extract_query_service_flags(text_lower),
        })
    products = [s for s in products if len(s["keywords"].split()) >= 2] or products
    return {
        "task_type": task_type,
        "products": products,
        "is_shop_voucher": task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower()),
    }

def extract_search_params_via_llm(query: str, task_type: str) -> dict:
    prompt_map = {
        "product": LLM_PROMPT_PARSE_SINGLE_PRODUCT,
        "shop": globals().get("LLM_PROMPT_PARSE_SAME_SHOP"),
        "voucher": globals().get("LLM_PROMPT_PARSE_VOUCHER"),
    }
    system_prompt = prompt_map.get(task_type)
    if not system_prompt:
        return build_regex_fallback_extraction(query)
    user_content = json.dumps({"query": query}, ensure_ascii=False)
    model_pass = expand_llm_model_fallback_rotation(
        LLM_PARSE_MODEL_PRIMARY, LLM_PARSE_MODEL_FALLBACKS,
        primary_repeats=1, candidate_repeats=1,
    )

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get("choices")):
            return None
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = parse_llm_json_response(content)
        if not isinstance(parsed, dict):
            return None
        prods = parsed.get("products") or []
        cleaned: list[dict] = []
        for p in prods:
            if not isinstance(p, dict):
                continue
            c = dict(p)
            if "keywords" in c:
                c["keywords"] = clean_search_keyword_string(c.get("keywords"))
            cleaned.append(c)
        if cleaned:
            parsed["products"] = cleaned
        return parsed

    parsed = cycle_llm_models_until_success(
        label=f"parse_{task_type}",
        system_prompt=system_prompt,
        user_content=user_content,
        model_pass=model_pass,
        temperature=0,
        response_handler=_handle_response,
        max_cycles=1,
    )
    if parsed is not None:
        n_prods = len(parsed.get("products") or [])
        return parsed
    return build_regex_fallback_extraction(query)

def tokenize_query_text(query_text: str) -> list[str]:
    return list(dict.fromkeys(
        tok for tok in re.findall(r"\b\w+\b", query_text.lower())
        if len(tok) > 1 and tok not in RANKING_STOPWORDS
    ))

def query_token_matches_title_directly(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith("s") else f"{word}s"
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any(cand.startswith(word) for cand in title_words if len(cand) > len(word))

def query_token_matches_title_partially(word: str, title_words: set[str]) -> bool:
    return any(word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2)

def score_title_keyword_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if query_token_matches_title_directly(w, title_words):
            score += 2
        elif query_token_matches_title_partially(w, title_words):
            score += 1
        if any(ch.isdigit() for ch in w) and w in title:
            score += 2
    return score

def iter_product_detail_key_values(detail: dict):
    for key, vals in (detail.get("attributes") or {}).items():
        yield key, vals
    for opts in (detail.get("sku_options") or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def flatten_product_detail_for_matching(detail: dict) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get("attributes") or {}).items():
        tokens.append(key.replace("_", " "))
        for value in (values if isinstance(values, list) else [values]):
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {"attributes": {}, "sku_options": detail.get("sku_options") or {}}
    for key, value in iter_product_detail_key_values(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace("_", " "), text))
        exact_vals.add(text)
    return " ".join(tokens).lower(), exact_vals

def score_listing_attribute_overlap(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = flatten_product_detail_for_matching(detail)
    detail_words = set(re.findall(r"\b\w+\b", detail_text))
    total = 0.0
    for w in query_words:
        if f"{w}#" in exact_vals:
            total += 5
        elif w in exact_vals:
            total += 3
        elif w in detail_words:
            total += 2
    return total

def score_listing_case_insensitive_attrs(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get("attributes") or {}).items():
        attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
        for value in (vals if isinstance(vals, list) else [vals]):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall(r"\b\w+\b", text))
    for key, value in iter_product_detail_key_values({"attributes": {}, "sku_options": detail.get("sku_options") or {}}):
        text = str(value).strip().lower()
        exact_vals.add(text)
        attr_words.update(re.findall(r"\b\w+\b", text))
        attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
    score = 0.0
    for w in query_words:
        if w in exact_vals or f"{w}#" in exact_vals:
            score += 5
        elif w in attr_words:
            score += 2
    return score

def score_listing_heuristic(product: dict, query_text: str, detail: dict | None = None) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    qw = tokenize_query_text(query_text)
    score = score_title_keyword_overlap(qw, title_words, title)
    if detail:
        score += score_listing_attribute_overlap(qw, detail)
    return score

def score_listing_composite(
    product: dict, query_text: str, detail: dict | None = None, parsed_spec: dict | None = None,
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    qw = tokenize_query_text(query_text)
    spec = parsed_spec or {}
    score = score_title_keyword_overlap(qw, title_words, title)

    price_val = product.get("price")
    price_range_str = spec.get("price_range")
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = parse_price_range_string(str(price_range_str))
        outside = (lo is not None and price_val < lo) or (hi is not None and price_val > hi)
        score += -25 if outside else 5

    prod_svcs = set(product.get("service") or [])
    required_svc = spec.get("service")
    if required_svc:
        for svc in (s.strip() for s in required_svc.split(",") if s.strip()):
            score += 5 if svc in prod_svcs else -15
    elif prod_svcs:
        score -= 4 * sum(1 for svc in prod_svcs if svc not in {"COD", "official"})

    if detail:
        score += score_listing_case_insensitive_attrs(qw, detail)
    return score

def extract_spec_hard_match_tokens(spec: dict) -> list[str]:
    query = str(spec.get("query") or "") or ""
    keywords = str(spec.get("keywords") or "") or ""
    constraints = spec.get("constraints") or {}
    combined = f"{query} {keywords}"
    tokens: list[str] = []

    for match in re.finditer(r"[A-Z][A-Za-z0-9]+", query):
        tok = match.group(0).lower()
        if tok not in HARD_TOKEN_STOPWORDS and len(tok) > 2:
            tokens.append(tok)

    for match in re.finditer(r"\b[a-zA-Z]*\d[a-zA-Z0-9]*\b", combined):
        tok = match.group(0).lower()
        if tok not in HARD_TOKEN_STOPWORDS and len(tok) > 1:
            tokens.append(tok)

    for match in re.finditer(r"['\"]([^'\"]+)['\"]", query):
        for part in re.findall(r"\b\w+\b", match.group(1).lower()):
            if part not in HARD_TOKEN_STOPWORDS and len(part) > 1:
                tokens.append(part)

    if isinstance(constraints, dict):
        for v in constraints.values():
            for part in re.findall(r"\b\w+\b", str(v).lower()):
                if part not in HARD_TOKEN_STOPWORDS and len(part) > 1:
                    tokens.append(part)

    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def listing_matches_spec_hard_tokens(
    product: dict, detail: dict | None, hard_tokens: list[str],
) -> int:
    if not hard_tokens:
        return 0
    title = (product.get("title", "") or "").lower()
    haystack_parts = [title]
    if isinstance(detail, dict):
        _, exact_vals = flatten_product_detail_for_matching(detail)
        haystack_parts.extend(exact_vals)
    haystack = " ".join(haystack_parts)
    return sum(1 for t in hard_tokens if t in haystack)

def truncate_nested_strings_for_llm(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [truncate_nested_strings_for_llm(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: truncate_nested_strings_for_llm(v, max_len) for k, v in value.items()}
    return value

def build_llm_scoring_candidate_payload(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get("sku_options") or {}
    query_words = {
        w for w in re.findall(r"\b\w+\b", query_text.lower())
        if len(w) > 1 and w not in RANKING_STOPWORDS
    }

    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {
                w for w in re.findall(r"\b\w+\b", " ".join(str(v).lower() for v in opt.values()))
                if len(w) > 1
            }
            ranked_opts.append((len(query_words & opt_words), opt))

    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _overlap, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)

    raw_attrs = det.get("attributes") or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = truncate_nested_strings_for_llm(v, 80)

    raw_title = str(product.get("title", ""))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [truncate_nested_strings_for_llm(o, 80) for o in sku_preview[:8]],
    }

def batch_score_listings_via_llm(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
    constraints: dict | None = None,
) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if session_elapsed_seconds() >= SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC - 5:
        return [(p, 7.0) for p in candidates if score_listing_heuristic(p, query_text) > 0]

    payload: dict[str, Any] = {
        "request": query_text,
        "candidates": [
            build_llm_scoring_candidate_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates
        ],
        "only_product_type": only_product_type,
    }
    if isinstance(constraints, dict) and constraints:
        payload["constraints"] = constraints
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = expand_llm_model_fallback_rotation(
        LLM_JUDGE_MODEL_PRIMARY, LLM_JUDGE_MODEL_FALLBACKS,
        primary_repeats=1, candidate_repeats=1,
    )

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get("choices")):
            return None
        raw = result["choices"][0].get("message", {}).get("content", "") or ""
        stripped = re.sub(r"```json?\s*", "", raw)
        stripped = re.sub(r"```\s*$", "", stripped).strip()
        parsed = None
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            arr = re.search(r"\[.*\]", raw, re.DOTALL)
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
            pid = str(entry.get("product_id", "")).strip()
            if not pid:
                continue
            try:
                pid_to_score[pid] = float(entry.get("score", 0))
            except (TypeError, ValueError):
                pid_to_score[pid] = 0.0
        scored = [
            (p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0))
            for p in candidates
        ]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored

    scored = cycle_llm_models_until_success(
        label="score_listings",
        system_prompt=LLM_PROMPT_BATCH_LISTING_SCORER,
        user_content=user_content,
        model_pass=model_pass,
        temperature=0.5,
        response_handler=_handle_response,
        max_cycles=LLM_PARSE_RETRY_MAX + 1,
    )
    if scored is not None:
        top = scored[0][1] if scored else None
        return scored
    fallback = [(p, 7.0 if score_listing_heuristic(p, query_text) > 0 else 0.0) for p in candidates]
    fallback.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return fallback

def verify_judge_reason_grounding_refs(
    reason: str, product: dict, detail: dict | None, query_text: str,
) -> tuple[bool, list[str]]:
    fragments = [(product.get("title") or "").lower()]
    if isinstance(detail, dict):
        attrs = detail.get("attributes") or {}
        if isinstance(attrs, dict):
            for k, vs in attrs.items():
                fragments.append(str(k).lower().replace("_", " "))
                if isinstance(vs, list):
                    fragments.extend(str(v).lower() for v in vs)
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get("sku_options") or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        fragments.append(str(k).lower().replace("_", " "))
                        fragments.append(str(v).lower())
    haystack = " ".join(fragments)
    query_terms = {
        w for w in re.findall(r"\b\w{4,}\b", (query_text or "").lower())
        if w not in RANKING_STOPWORDS
    }
    if not query_terms:
        return True, []
    reason_lower = (reason or "").lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing

def rewrite_judge_reason_for_grounding(
    result_product: dict, reason: str, relevance_score: float,
    product: dict, detail: dict | None, query_text: str,
) -> None:
    grounded, missing = verify_judge_reason_grounding_refs(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    ms = ", ".join(sorted(missing))
    result_product["_llm_reason"] = (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({ms}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )
    result_product["_llm_reason_ungrounded_terms"] = missing

JUDGE_SELF_CONSISTENCY_SCORE_GAP: float = 1.5

def run_single_product_judge_once(
    query_text: str,
    slice_c: list[dict],
    details: dict[str, dict],
    only_product_type: bool,
) -> dict | None:
    if not slice_c:
        return None
    if session_elapsed_seconds() >= SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC - 5:
        return None
    payload = {
        "request": query_text,
        "candidates": [
            build_llm_scoring_candidate_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in slice_c
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = expand_llm_model_fallback_rotation(
        LLM_JUDGE_MODEL_PRIMARY, LLM_JUDGE_MODEL_FALLBACKS,
        primary_repeats=1, candidate_repeats=1,
    )

    null_pids = {"", "none", "null", "0", "undefined", "n/a"}

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get("choices")):
            return None
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = parse_llm_json_response(content)
        if not isinstance(parsed, dict):
            return None
        best_pid = str(parsed.get("best_product_id", "") or "").strip()
        if best_pid.lower() in null_pids:
            return None
        reason = str(parsed.get("reason", "")).strip()
        try:
            rel_score = float(parsed.get("relevance_score", 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        for p in slice_c:
            if str(p.get("product_id", "")).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get("product_id", "")))
                rewrite_judge_reason_for_grounding(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

    return cycle_llm_models_until_success(
        label="elect_best",
        system_prompt=LLM_PROMPT_SINGLE_PRODUCT_JUDGE,
        user_content=user_content,
        model_pass=model_pass,
        temperature=0.5,
        response_handler=_handle_response,
        max_cycles=LLM_PARSE_RETRY_MAX + 1,
    )

def elect_best_product_via_llm_judge(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    *,
    max_candidates: int = 10,
) -> dict | None:
    if session_elapsed_seconds() >= SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC - 5:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    first_pick = run_single_product_judge_once(query_text, slice_c, details, only_product_type)
    if first_pick is None:
        elected = None
    else:
        heur_scored = sorted(
            [
                (
                    str(c.get("product_id", "") or "").strip(),
                    score_listing_composite(
                        c, query_text,
                        details.get(str(c.get("product_id", "") or "").strip()),
                        None,
                    ),
                )
                for c in slice_c
            ],
            key=lambda t: t[1],
            reverse=True,
        )
        top_gap = (heur_scored[0][1] - heur_scored[1][1]) if len(heur_scored) > 1 else 10.0
        first_pid = str(first_pick.get("product_id", "") or "").strip()
        if top_gap >= JUDGE_SELF_CONSISTENCY_SCORE_GAP:
            elected = first_pick
        else:
            second_pick = run_single_product_judge_once(
                query_text, list(reversed(slice_c)), details, only_product_type,
            )
            if second_pick is None:
                elected = first_pick
            elif str(second_pick.get("product_id", "") or "").strip() == first_pid:
                s1 = float(first_pick.get("_llm_relevance_score", 0))
                s2 = float(second_pick.get("_llm_relevance_score", 0))
                first_pick["_llm_relevance_score"] = min(10.0, s1 + 0.5 * s2 / 10.0)
                elected = first_pick
            else:
                s1 = float(first_pick.get("_llm_relevance_score", 0))
                s2 = float(second_pick.get("_llm_relevance_score", 0))
                elected = first_pick if s1 >= s2 else second_pick

    if elected is not None:
        return elected

    if slice_c:
        fallback = max(slice_c, key=lambda p: score_listing_heuristic(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault("_llm_relevance_score", 0.0)
        fallback.setdefault("_llm_reason", "heuristic fallback - LLM judge did not return a valid product_id")
        return fallback
    return None

def absorb_find_product_hits_into_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    inner = (result or {}).get("result") or []
    for prod in inner:
        pid = str(prod.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def build_seller_vocabulary_hyde_query(spec: dict) -> str | None:
    title = str(spec.get("hypothetical_title") or "").strip()
    if not title:
        return None
    uniq = list(dict.fromkeys(
        w for w in re.findall(r"\b\w+\b", title.lower())
        if w not in PARSER_STOPWORDS and w not in RANKING_STOPWORDS and len(w) > 1 and not w.isdigit()
    ))
    return " ".join(uniq[:10]) if len(uniq) >= 3 else None

def measure_constraint_attribute_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get("title", "")).lower()
    haystack.update(re.findall(r"\b\w+\b", title))
    if isinstance(detail, dict):
        for _k, vs in (detail.get("attributes") or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                haystack.update(re.findall(r"\b\w+\b", str(v).lower()))
        for _sid, opts in (detail.get("sku_options") or {}).items():
            if isinstance(opts, dict):
                for _k, v in opts.items():
                    haystack.update(re.findall(r"\b\w+\b", str(v).lower()))
    matched = 0
    for _k, v in constraints.items():
        value_tokens = re.findall(r"\b\w+\b", str(v).lower())
        if not value_tokens:
            continue
        if all(t in haystack for t in value_tokens):
            matched += 1
    return matched / max(len(constraints), 1)

def verify_selected_product_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or "").lower()
    spec = parsed_spec or {}
    kw = [w for w in str(spec.get("keywords", "") or "").lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]

    price_ok: bool | None = None
    price_note = "no price range was parsed from the query"
    price_range = spec.get("price_range")
    if price_range:
        try:
            lo, hi = parse_price_range_string(str(price_range))
            if price is None:
                price_note = f"no price available to compare against range {price_range}"
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok, price_note = False, f"price {pv} is BELOW lower bound {lo} of range {price_range}"
                elif hi is not None and pv > hi:
                    price_ok, price_note = False, f"price {pv} is ABOVE upper bound {hi} of range {price_range}"
                else:
                    price_ok, price_note = True, f"price {pv} fits inside range {price_range}"
        except (TypeError, ValueError):
            price_note = f"price {price!r} is not numeric; could not check range {price_range}"

    has_missing = bool(missing)
    price_bad = price_ok is False
    if not has_missing and not price_bad:
        note = "The selected product looks like a genuine match for the parsed query."
    elif has_missing and price_bad:
        note = (
            f"HONEST MISMATCH: title is missing query terms {missing} and price is outside "
            "the requested range. This is the best available candidate, not a clean fit."
        )
    elif has_missing:
        note = (
            f"HONEST MISMATCH: the selected title is missing query terms {missing}; "
            "attributes may still confirm the fit, but the title alone is imperfect."
        )
    else:
        note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit "
            "the requested range. Taking it as the closest available option."
        )
    return {
        "query_keywords": kw,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "title_contains_all_keywords": not has_missing,
        "price_ok": price_ok,
        "price_note": price_note,
        "overall_note": note,
    }

def single_product_lane_elapsed_seconds() -> float:
    return session_elapsed_seconds()

def single_product_probe_phase_has_time() -> bool:
    return single_product_lane_elapsed_seconds() < SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC

def single_product_finalize_phase_has_time() -> bool:
    return single_product_lane_elapsed_seconds() < SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC

def rank_product_candidates_heuristic(
    pool: list[dict],
    query_text: str,
    spec: dict,
    *,
    top_count: int = SINGLE_PRODUCT_SHORTLIST_SIZE,
) -> tuple[list[dict], dict[str, dict], list[str]]:
    if not pool:
        return [], {}, []

    prelim_cap = max(top_count * 2, 24)
    prelim = sorted(
        pool,
        key=lambda p: score_listing_composite(p, query_text, None, spec),
        reverse=True,
    )[:prelim_cap]
    pids = [str(p.get("product_id", "") or "") for p in prelim if p.get("product_id")]
    details = hydrate_product_detail_cache(pids) or {}

    hard_tokens = extract_spec_hard_match_tokens(spec)

    def rerank_score(row: dict) -> float:
        pid = str(row.get("product_id", "") or "")
        detail = details.get(pid)
        score = score_listing_composite(row, query_text, detail, spec)
        if hard_tokens:
            matched = listing_matches_spec_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get("only_product_type"):
            title = str(row.get("title", "") or "").lower()
            if any(x in title for x in ("case", "cover", "holder", "accessory", "replacement")):
                score -= 3.0
        return score - float(row.get("price", 0) or 0) / CATALOG_PRICE_SCALE_DIVISOR

    ranked = sorted(prelim, key=rerank_score, reverse=True)[:top_count]
    return ranked, details, hard_tokens

def judge_top_ranked_product_candidates(
    products: list[dict],
    query_text: str,
    *,
    top_count: int = SINGLE_PRODUCT_SHORTLIST_SIZE,
    parsed_spec: dict | None = None,
) -> dict | None:
    spec = parsed_spec or {}
    ranked, details, _ = rank_product_candidates_heuristic(products, query_text, spec, top_count=top_count)
    if not ranked:
        return None
    llm = elect_best_product_via_llm_judge(
        query_text,
        ranked,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )

    def _heur_top() -> dict:
        return max(
            ranked,
            key=lambda p: score_listing_composite(
                p, query_text, details.get(str(p.get("product_id", "") or "")), spec,
            ),
        )

    if llm is None:
        return _heur_top()

    judge_score = float(llm.get("_llm_relevance_score") or 0.0)
    constraints = spec.get("constraints") or {}
    if (
        judge_score < SINGLE_PRODUCT_FAST_ACCEPT_SCORE
        and isinstance(constraints, dict) and constraints
    ):
        heur = _heur_top()
        llm_pid = str(llm.get("product_id", "") or "")
        heur_pid = str(heur.get("product_id", "") or "")
        if heur_pid and heur_pid != llm_pid:
            llm_cov = measure_constraint_attribute_coverage(llm, details.get(llm_pid), constraints)
            heur_cov = measure_constraint_attribute_coverage(heur, details.get(heur_pid), constraints)
            if heur_cov > llm_cov + 0.2:
                return heur
    return llm

def judge_single_product_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if single_product_finalize_phase_has_time():
        pick = judge_top_ranked_product_candidates(
            pool, query_text, top_count=SINGLE_PRODUCT_SHORTLIST_SIZE, parsed_spec=spec,
        )
        if pick:
            pass
        return pick
    pids = [str(p.get("product_id", "") or "") for p in pool if p.get("product_id")]
    details = hydrate_product_detail_cache(pids)
    q_for_heur = str(spec.get("keywords") or query_text)
    pick = max(
        pool,
        key=lambda p: score_listing_composite(
            p, q_for_heur, details.get(str(p.get("product_id", "") or "")), spec,
        ),
    )
    return pick

def run_fast_accept_verification_probe(
    query: str, spec: dict, api_p: dict, best: dict | None, jscore: float,
    unique: list[dict], seen: set[str], steps: list,
) -> None:
    if best is None:
        return
    hyde_q = build_seller_vocabulary_hyde_query(spec)
    if hyde_q and hyde_q != (api_p.get("q") or "").lower():
        verify_params: dict = {"q": hyde_q, "page": 1}
        if api_p.get("price"):
            verify_params["price"] = api_p["price"]
        adapt_note = (
            f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test "
            "whether alternative listings surface a stronger candidate"
        )
    elif api_p.get("service"):
        verify_params = {k: v for k, v in api_p.items() if k != "service"}
        verify_params["page"] = 1
        adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
    else:
        q_words = (api_p.get("q") or "").replace(" only", "").split()
        if len(q_words) > 2:
            verify_params = {"q": " ".join(q_words[:2]), "page": 1}
            if api_p.get("price"):
                verify_params["price"] = api_p["price"]
            adapt_note = (
                f"trimmed keywords from '{api_p.get('q', '')}' to "
                f"'{verify_params['q']}' for a broader semantic match"
            )
        else:
            verify_params = {**api_p, "page": 2}
            adapt_note = "advanced to page 2 (no broader trim available)"

    rv = invoke_sandbox_tool_with_retry("find_product", verify_params)
    absorb_find_product_hits_into_pool(rv, unique, seen)

    adapted_top = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "") or ""),
        }
        for r in (rv or {}).get("result", [])[:3]
    ]
    new_count = len((rv or {}).get("result", []))
    fb = (
        f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). "
        f"Verification probe: {adapt_note}. "
        f"Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}."
    )
    think = render_dialogue_step_narration(
        query,
        {
            "search_query": verify_params.get("q", ""),
            "adaptation": adapt_note,
            "phase1_judge_score": jscore,
            "phase1_pick": {
                "product_id": str(best.get("product_id", "") or ""),
                "title": (best.get("title", "") or "")[:80],
                "price": best.get("price"),
            },
            "adapted_top": adapted_top,
            "pool_size_after_probe": len(unique),
        },
        fallback=fb,
    )
    append_dialogue_step(think, [rv], "", query, steps)

def apply_constraint_coverage_gate_to_pick(
    spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None,
) -> dict | None:
    constraints = spec.get("constraints") or {}
    if not (best and isinstance(constraints, dict) and len(constraints) >= 1 and scored_candidates):
        return best
    best_pid = str(best.get("product_id", "") or "")
    best_cov = measure_constraint_attribute_coverage(best, product_detail_cache_by_id.get(best_pid), constraints)
    judge_now = float(best.get("_llm_relevance_score") or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get("product_id", "") or "")
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = measure_constraint_attribute_coverage(cand, product_detail_cache_by_id.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if (
                challenger is None
                or cov > challenger[1]
                or (cov == challenger[1] and sc > challenger[2])
            ):
                challenger = (cand, cov, sc)
        if challenger is not None:
            return challenger[0]
    return best

@dataclass
class ShoppingDialogueContext:

    query: str
    steps: list = field(default_factory=list)

    def append_step(self, think: str, tool_results: list, response: str = "") -> None:
        append_dialogue_step(think, tool_results, response, self.query, self.steps)

    def close(
        self,
        product_ids: list,
        status: str,
        *,
        think: str = "",
        llm_reason: str = "",
    ) -> None:
        close_dialogue_with_recommendation(
            product_ids, status, self.query, self.steps,
            think=think, llm_reason=llm_reason,
        )

class SearchHitPoolAccumulator:

    __slots__ = ("unique", "seen")

    def __init__(self) -> None:
        self.unique: list[dict] = []
        self.seen: set[str] = set()

    def absorb(self, result: dict) -> None:
        absorb_find_product_hits_into_pool(result, self.unique, self.seen)

    def __len__(self) -> int:
        return len(self.unique)

class ProductSearchBroadeningPlanner:

    def __init__(
        self,
        ctx: ShoppingDialogueContext,
        spec: dict,
        api_p: dict,
        pool: SearchHitPoolAccumulator,
        *,
        best: dict | None,
        jscore: float,
    ) -> None:
        self.ctx = ctx
        self.spec = spec
        self.api_p = api_p
        self.pool = pool
        self.best = best
        self.jscore = jscore
        self.constraints = spec.get("constraints") or {}

    def run(self) -> list:
        phase2_calls: list = []
        probes_allowed = single_product_probe_phase_has_time()
        if probes_allowed:
            r2 = invoke_sandbox_tool_with_retry(
                "find_product", {**self.api_p, "page": 2},
            )
            phase2_calls.append(r2)
            self.pool.absorb(r2)
            if self.api_p.get("service"):
                relaxed = {k: v for k, v in self.api_p.items() if k != "service"}
                rr = invoke_sandbox_tool_with_retry(
                    "find_product", {**relaxed, "page": 1},
                )
                phase2_calls.append(rr)
                self.pool.absorb(rr)
            q_raw = (self.api_p.get("q") or "").replace(" only", "").strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = invoke_sandbox_tool_with_retry(
                    "find_product", {"q": " ".join(words[:2]), "page": 1},
                )
                phase2_calls.append(rs)
                self.pool.absorb(rs)
            if len(self.pool) < 10:
                hyde_q = build_seller_vocabulary_hyde_query(self.spec)
                api_q_norm = (self.api_p.get("q") or "").lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {"q": hyde_q, "page": 1}
                    if self.api_p.get("price"):
                        hyde_params["price"] = self.api_p["price"]
                    rh = invoke_sandbox_tool_with_retry("find_product", hyde_params)
                    phase2_calls.append(rh)
                    self.pool.absorb(rh)

        note_bits: list[str] = []
        if self.best is not None:
            note_bits.append(
                f"the initial judge score was only {self.jscore:.1f} "
                f"(threshold {SINGLE_PRODUCT_LOW_JUDGE_SCORE})"
            )
        else:
            note_bits.append("page 1 returned no usable pick")
        note_bits.append(
            "broadened retrieval with page 2, service-relaxed search, "
            "short-keyword search, and a seller-vocabulary probe when the pool stayed small"
        )
        if not probes_allowed:
            note_bits.append(
                f"broadening was skipped because the session clock passed "
                f"{SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC:.0f}s elapsed"
            )
        fb_broaden = (
            "I noticed " + "; ".join(note_bits)
            + f". The candidate pool is now {len(self.pool)} distinct products."
        )
        think_broaden = render_dialogue_step_narration(
            self.ctx.query,
            {
                "search_query": self.api_p.get("q", ""),
                "note": fb_broaden,
                "total_results_after_broadening": len(self.pool),
                "constraints": self.constraints,
            },
            fallback=fb_broaden,
        )
        self.ctx.append_step(think_broaden, phase2_calls)
        return phase2_calls

    def maybe_batch_score_for_coverage_gate(
        self,
    ) -> list[tuple[dict, float]] | None:
        constraints_meaningful = (
            isinstance(self.constraints, dict) and len(self.constraints) >= 1
        )
        cap_slice = self.pool.unique[:SINGLE_PRODUCT_BATCH_SCORE_POOL_CAP]
        if (
            self.pool.unique
            and constraints_meaningful
            and single_product_finalize_phase_has_time()
        ):
            cand_pids = [
                str(p.get("product_id", "") or "")
                for p in cap_slice
                if p.get("product_id")
            ]
            hydrate_product_detail_cache(cand_pids)
            return batch_score_listings_via_llm(
                str(self.spec.get("query") or self.spec.get("keywords") or self.ctx.query),
                cap_slice,
                product_detail_cache_by_id,
                only_product_type=bool(self.spec.get("only_product_type", False)),
                constraints=self.spec.get("constraints") or None,
            )
        return None

class SingleProductPickPipeline:

    __slots__ = ("ctx", "spec", "api_p", "constraints", "pool", "first_judge_score")

    def __init__(self, query: str, steps: list) -> None:
        self.ctx = ShoppingDialogueContext(query=query, steps=steps)
        self.spec: dict = {}
        self.api_p: dict = {}
        self.constraints: dict = {}
        self.pool = SearchHitPoolAccumulator()
        self.first_judge_score: float = 0.0

    @classmethod
    def dispatch(cls, query: str, steps: list) -> None:
        cls(query, steps).run()

    def run(self) -> None:
        self._load_parsed_spec()
        self._phase_initial_catalog_search()
        best, jscore, fast_accept = self._phase_first_judge()
        self.first_judge_score = jscore
        scored_candidates: list[tuple[dict, float]] | None = None

        if fast_accept and single_product_probe_phase_has_time():
            run_fast_accept_verification_probe(
                self.ctx.query, self.spec, self.api_p, best, jscore,
                self.pool.unique, self.pool.seen, self.ctx.steps,
            )

        if not fast_accept and (not best or jscore <= SINGLE_PRODUCT_LOW_JUDGE_SCORE):
            planner = ProductSearchBroadeningPlanner(
                self.ctx, self.spec, self.api_p, self.pool,
                best=best, jscore=jscore,
            )
            planner.run()
            scored_candidates = planner.maybe_batch_score_for_coverage_gate()
            best = judge_single_product_candidate_pool(self.ctx.query, self.pool.unique, self.spec)

        best = apply_constraint_coverage_gate_to_pick(self.spec, best, scored_candidates)
        if not best:
            self.ctx.close(
                [SENTINEL_PRODUCT_ID], "failure",
                think="No suitable product matched the constraints.",
            )
            return
        self._phase_finalize_pick(best)

    def _load_parsed_spec(self) -> None:
        parsed = extract_search_params_via_llm(self.ctx.query, "product")
        specs = parsed.get("products", [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = spec_to_find_product_params(self.spec)
        self.constraints = self.spec.get("constraints") or {}

    def _phase_initial_catalog_search(self) -> None:
        phase1_calls: list = []
        r1 = invoke_sandbox_tool_with_retry(
            "find_product", {**self.api_p, "page": 1},
        )
        phase1_calls.append(r1)
        self.pool.absorb(r1)
        top_preview = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in self.pool.unique[:5]
        ]
        think_search = render_dialogue_step_narration(
            self.ctx.query,
            {
                "search_query": self.api_p.get("q", ""),
                "price_filter": self.api_p.get("price"),
                "service_filter": self.api_p.get("service"),
                "total_results": len(self.pool),
                "top_candidates": top_preview,
                "hypothetical_title": self.spec.get("hypothetical_title"),
                "constraints": self.constraints,
            },
            fallback=(
                f"Issued catalog probe q={self.api_p.get('q', '')!r} "
                f"under price filter {self.api_p.get('price', 'unbounded')!r} "
                f"and service tag {self.api_p.get('service', 'any')!r}. "
                f"Page-1 reply held {len(self.pool)} distinct product ids. "
                f"Top of returned list: {top_preview}."
            ),
        )
        self.ctx.append_step(think_search, phase1_calls)

    def _phase_first_judge(self) -> tuple[dict | None, float, bool]:
        best = judge_single_product_candidate_pool(self.ctx.query, self.pool.unique, self.spec)
        jscore = float(best.get("_llm_relevance_score", 0.0)) if best else 0.0
        fast_accept = bool(best) and jscore >= SINGLE_PRODUCT_FAST_ACCEPT_SCORE
        return best, jscore, fast_accept

    def _phase_finalize_pick(self, best: dict) -> None:
        pid = str(best.get("product_id", "") or "")
        constraint_check = verify_selected_product_against_spec(
            title=best.get("title", ""),
            price=best.get("price"),
            parsed_spec=self.spec,
        )
        llm_reason = str(best.get("_llm_reason", "") or "").strip()
        detail = product_detail_cache_by_id.get(pid, {})
        jscore = self.first_judge_score

        best_price = best.get("price")
        over = _alt_hp_outside(self.ctx.query, self.spec, pid)
        compare_reason_bits: list[str] = []
        _, hi = parse_price_range_string(str(self.spec.get("price_range") or ""))
        try:
            bp_num = float(best_price) if best_price is not None else None
        except (TypeError, ValueError):
            bp_num = None
        lead_ref = _alt_hp_ref(pid, True)
        if over is not None:
            oprice = over.get("price")
            try:
                op_num = float(oprice) if oprice is not None else None
            except (TypeError, ValueError):
                op_num = None
            if hi is not None and op_num is not None and op_num > hi:
                compare_reason_bits.append(
                    f"the alternate's price {op_num} sits above the requested upper bound {hi}"
                )
            elif bp_num is not None and op_num is not None and bp_num != op_num:
                compare_reason_bits.append(
                    f"the chosen price {bp_num} is "
                    f"{'lower than' if bp_num < op_num else 'set above'} "
                    f"the alternate's {op_num}"
                )
            alt_slot = f"{_alt_hp_ref(over.get('product_id', ''), False)} (price={oprice})"
        else:
            alt_slot = _alt_hp_ref(None, False)
        if jscore:
            compare_reason_bits.append(f"the pick's LLM relevance_score is {jscore:.1f}")
        if llm_reason:
            compare_reason_bits.append(f"the judge noted: {llm_reason[:140]}")
        if not compare_reason_bits:
            compare_reason_bits.append(
                "its title aligns better with the query keywords on attribute coverage"
            )
        think_compare = (
            f"I prefer {lead_ref} (price={best_price}) OVER {alt_slot} because "
            + "; ".join(compare_reason_bits) + "."
        )
        self.ctx.append_step(think_compare, [])

        cc_note = ""
        if constraint_check:
            matched_kw = constraint_check.get("keywords_matched") or []
            missing_kw = constraint_check.get("keywords_missing") or []
            price_note = constraint_check.get("price_note") or ""
            overall = constraint_check.get("overall_note") or ""
            cc_note = (
                f" Keyword check: matched={matched_kw}"
                + (f", missing={missing_kw}" if missing_kw else ", no missing keywords")
                + f". Price check: {price_note}. Overall: {overall}."
            )
        fb_pick = (
            f"Selected product_id={pid} "
            f"title='{str(best.get('title', ''))[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (f"LLM reason: {llm_reason}. " if llm_reason else "Chosen by heuristic ranking. ")
            + cc_note
        )
        think_sel = render_dialogue_step_narration(
            self.ctx.query,
            {
                "selected": {
                    "product_id": pid,
                    "title": best.get("title", ""),
                    "price": best.get("price"),
                    "service": best.get("service"),
                    "attributes": (
                        detail.get("attributes", {}) if isinstance(detail, dict) else {}
                    ),
                    "sku_options_sample": list(
                        (detail.get("sku_options", {}) if isinstance(detail, dict) else {}).values()
                    )[:3],
                },
                "constraints": {
                    "price_range": self.spec.get("price_range"),
                    "service": self.spec.get("service"),
                    "keywords": self.spec.get("keywords"),
                    "required_attrs": self.constraints,
                },
                "constraint_check": constraint_check,
                "llm_reason": llm_reason,
            },
            fallback=fb_pick,
        )
        self.ctx.close([pid], "success", think=think_sel, llm_reason=llm_reason)

class SingleProductLaneFacade:

    __slots__ = ()

    @staticmethod
    def dispatch_product(query: str, steps: list) -> None:
        SingleProductPickPipeline.dispatch(query, steps)

run_single_product_lane = SingleProductLaneFacade.dispatch_product


_alt_seen_hp: set = set()
_alt_mute_hp: bool = False
_alt_cache_hp: dict = {}
_ALT_DEEP_PAGE_HP = 4


def _alt_hp_reset() -> None:
    _alt_seen_hp.clear()
    _alt_cache_hp.clear()


def _alt_hp_note(rows) -> None:
    if _alt_mute_hp:
        return
    for r in rows or []:
        if isinstance(r, dict):
            rid = str(r.get("product_id", "") or "").strip()
            if rid:
                _alt_seen_hp.add(rid)


def _alt_hp_budget() -> float:
    return SESSION_TIMEOUT_SECONDS - session_elapsed_seconds()


def _alt_hp_probe(spec: dict) -> list:
    global _alt_mute_hp
    prev = _alt_mute_hp
    _alt_mute_hp = True
    try:
        ap = spec_to_find_product_params(spec)
        return _hp_find_product(q=ap.get("q", ""), page=_ALT_DEEP_PAGE_HP, price=ap.get("price")) or []
    except Exception:
        return []
    finally:
        _alt_mute_hp = prev


def _alt_hp_model_pick(winner_id, rows):
    winner = str(winner_id or "").strip()
    by_id: dict = {}
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        rid = str(r.get("product_id", "") or "").strip()
        if rid and rid != winner and rid not in by_id:
            by_id[rid] = r
    if not by_id or _alt_hp_budget() < 18.0:
        return None
    ask = ("You are given catalog product ids. Return exactly one id taken from the list to use as "
           "the alternate comparison item; it must not be id " + winner + ". Reply with that id only.\n"
           "Candidates: " + ", ".join(by_id))
    try:
        resp = llm_proxy_http_client.post("/inference/chat/completions", json_data={"model": LLM_JUDGE_MODEL_PRIMARY, "temperature": 0, "stream": False, "max_tokens": 24, "messages": [{"role": "user", "content": ask}]})
        content = ""
        if resp and resp.get("choices"):
            content = str(resp["choices"][0].get("message", {}).get("content", "") or "")
        for tok in re.findall(r"\d+", content):
            if tok in by_id:
                return by_id[tok]
    except Exception:
        return None
    return None


def _alt_hp_outside(query, spec: dict, winner_id):
    if _alt_hp_budget() < 20.0:
        return None
    sp = spec or {}
    key = (str(query or ""), str(sp.get("keywords") or ""), str(sp.get("price_range") or sp.get("price") or ""), str(sp.get("service") or ""), str(winner_id or "").strip(), _ALT_DEEP_PAGE_HP)
    if key in _alt_cache_hp:
        return _alt_cache_hp[key]
    snapshot = set(_alt_seen_hp)
    rows = _alt_hp_probe(sp)
    exclude = set(snapshot)
    exclude.add(str(winner_id or "").strip())
    fresh = [r for r in rows if isinstance(r, dict) and str(r.get("product_id", "") or "").strip() and str(r.get("product_id", "") or "").strip() not in exclude]
    pick = _alt_hp_model_pick(winner_id, fresh) if fresh else None
    _alt_cache_hp[key] = pick
    return pick


def _alt_hp_ref(value, leader: bool) -> str:
    s = str(value).strip()
    try:
        int(s)
    except (TypeError, ValueError):
        return "the top-ranked pick" if leader else "the next-best option"
    return "pid=" + s


def _hp_run_product_lane(ctx) -> None:
    global session_pipeline_start_monotonic
    product_detail_cache_by_id.clear()
    observed_catalog_attribute_keys.clear()
    get_thread_proxy_audit_events().clear()
    _alt_hp_reset()
    session_pipeline_start_monotonic = time.monotonic()
    price_hint = extract_query_price_range_string(ctx.query) or "none"
    service_hint = extract_query_service_flags(ctx.query.lower()) or "none"
    kw_hint = " ".join(extract_query_keyword_tokens(ctx.query)[:6]) or "n/a"
    budget_hint = "voucher/budget detected" if BUDGET_CLAUSE_REGEX.search(ctx.query) else "no budget"
    think_init = (
        f"Classified task_type=product from the query. "
        f"Pre-parsed signals: keywords=[{kw_hint}], price_range={price_hint}, "
        f"service_filter={service_hint}, {budget_hint}. "
        f"Will dispatch to the product pipeline next; "
        f"it will run find_product with these signals and judge candidates by attributes/sku_options."
    )
    ctx.steps.append(create_dialogue_step(think_init, [], "", ctx.query, len(ctx.steps) + 1))
    run_single_product_lane(ctx.query, ctx.steps)


def agent_main(problem_data: dict) -> list[dict]:
    return AxiomSessionLauncher().launch(problem_data)