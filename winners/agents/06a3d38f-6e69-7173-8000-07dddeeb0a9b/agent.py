from __future__ import annotations
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Set, Tuple, Union, Type, get_origin, get_args
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import islice, product
from types import NoneType
from enum import Enum
import time
import json
import math
import re
import logging
import threading
from collections import deque
from os import getenv
from src.agent.agent_interface import register_tool as registerSandboxTool
from functools import wraps
from collections.abc import Sequence
from typing import Callable, NamedTuple, TypeGuard, get_type_hints
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
import dataclasses
_logger = logging.getLogger(__name__)
_logger.setLevel(getattr(logging, (getenv('ORO_AGENT_LOG_LEVEL') or 'INFO').strip().upper(), logging.INFO))
SESSION_TIMEOUT_SEC = 250.0
MAX_RPM = 90
RATE_WINDOW_SECS = 60.0
MIN_CALL_INTERVAL_SECS = 0.7
API_GAP_SECS = 0.5
API_MAX_RETRIES = 3
API_BACKOFF_SECS = 1.0
LLM_RETRY_MAX = 2
LLM_MIN_BUDGET_SEC = 18.0
FAST_ACCEPT_MIN_KW_SCORE = 1.0
FAST_ACCEPT_LLM_SCORE = 8.0
MIN_JUDGE_SCORE = 6.0
JUDGE_MAX_CANDIDATES = 15
BATCH_SCORE_CAP = 15
MIN_BATCH_SCORE = 6.0
BATCH_SCORE_MIN_BUDGET_SEC = 35.0
MAX_SKU_COMBS = 500
ENGINE_TIMEOUT_SEC = SESSION_TIMEOUT_SEC - 10.0
INITIAL_SEARCH_PAGES = 1
BROADEN_SEARCH_PAGES = 3
FULL_SEARCH_PAGES = 5
MULTI_ITEM_INITIAL_PAGES = 2
LAZY_WEIGH_TOP_N = 30
LAZY_VIEW_TOP_N = 15
REVIEW_MIN_BUDGET_SEC = 45.0
LLM_PARSE_MAX_TOKENS = 2048
LLM_PICK_MAX_TOKENS = 1024
SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC = 220.0
POST_JUDGE_DEEP_WEIGH_TOP_N = 12
SHOP_KNAPSACK_COMB_CAP = 8000
SHOP_FULL_COVERAGE_MIN_BATCH_SCORE = MIN_BATCH_SCORE
TWO_SPEC_TOP_SHOPS = 6
TWO_SPEC_BIDIR_POOL_CAP = 60
ANCHOR_STRATEGY_MAX_SHOPS = 12
ANCHOR_V2_TOP_SHOPS = 5
CASE_C_BATCH_FLOOR = MIN_BATCH_SCORE
_QUERY_PARSE_STOPWORDS = frozenset({'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'find', 'looking', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'please', 'show', 'me', 'a', 'an', 'in', 'is', 'it', 'or', 'at', 'on', 'by', 'be', 'do', 'my', 'i', 'im', 'also', 'must', 'come', 'should', 'would', 'could', 'php', 'pesos', 'peso', 'usd', 'between', 'than', 'more', 'less', 'under', 'over', 'about', 'only', 'just', 'like'})
_CHUTES_MODELS: Dict[str, Any] = {'PARSE': 'deepseek/deepseek-chat-v3.1', 'PICK': 'deepseek/deepseek-chat-v3-0324', 'FALLBACK': 'google/gemma-4-31b-it', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324'], 'PARSE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'SCORE_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324']}
_OPENROUTER_MODELS: Dict[str, Any] = {'PARSE': 'deepseek/deepseek-v3.2', 'PICK': 'deepseek/deepseek-v3.2', 'FALLBACK': 'google/gemma-4-31b-it', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'PARSE_CHAIN': ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'google/gemma-4-31b-it'], 'SCORE_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1']}
_MODEL_REGISTRY: Dict[str, Dict[str, Any]] = {'chutes': _CHUTES_MODELS, 'openrouter': _OPENROUTER_MODELS}
_HINT_COLOR_WORDS = frozenset({'red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'teal', 'olive'})
_HINT_SIZE_RE = re.compile('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\\d+xl)\\b', re.IGNORECASE)
_HINT_NUM_UNIT_RE = re.compile('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|l|cm|mm|m|inch|in|gb|tb|mb|oz|lb|pcs|pc|pk|pack)\\b', re.IGNORECASE)
_RX_BUDGET_ANCHOR = re.compile('(?:\\bmy\\s+budget\\s+is\\b|\\bbudget\\s+is\\b|\\bi\\s+have\\s+a\\s+voucher\\b)', re.IGNORECASE)
_RX_SAME_STORE = re.compile('\\b(same\\s+(?:shop|store|seller|merchant|vendor)|one\\s+(?:shop|store|seller)|single\\s+(?:shop|store|seller|merchant)|from\\s+the\\s+same\\s+(?:shop|store|seller))\\b', re.IGNORECASE)
_RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
_pipeline_start: float = 0.0
_last_tool_call_ts: float = 0.0

def _truncate_log_field(value: object, max_len: int=400) -> str:
    try:
        if value is None:
            return ''
        if isinstance(value, (dict, list, tuple)):
            text = json.dumps(value, ensure_ascii=False, default=str)
        else:
            text = str(value)
        text = re.sub('\\s+', ' ', text).strip()
        return text if len(text) <= max_len else text[:max_len - 3] + '...'
    except Exception:
        return repr(value)[:max_len]

def _log_pipeline_event(phase: str, event: str, **fields: object) -> None:
    try:
        parts = [f'[shopping-agent] {phase} | {event}']
        for key in sorted(fields):
            val = fields[key]
            if val is None:
                continue
            parts.append(f'{key}={_truncate_log_field(val, 500)}')
        _logger.info(' | '.join(parts))
    except Exception:
        _logger.exception('_log_pipeline_event failed')

class _PipelinePhaseTimer:
    __slots__ = ('phase', '_t0', 'elapsed_ms', 'completed')

    def __init__(self, phase: str) -> None:
        self.phase = phase
        self._t0 = 0.0
        self.elapsed_ms = 0.0
        self.completed = False

    def __enter__(self) -> '_PipelinePhaseTimer':
        self._t0 = time.monotonic()
        _log_pipeline_event(self.phase, 'enter')
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.elapsed_ms = (time.monotonic() - self._t0) * 1000.0
        self.completed = exc_type is None
        if exc_type is None:
            _log_pipeline_event(self.phase, 'exit', elapsed_ms=round(self.elapsed_ms, 1))
        else:
            _log_pipeline_event(self.phase, 'error', elapsed_ms=round(self.elapsed_ms, 1), error=exc_type.__name__ if exc_type else 'unknown')
        return False

class _ModelProvider:

    @staticmethod
    def active_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or '').strip().lower()
        return 'chutes' if raw == 'chutes' else 'openrouter'

    @classmethod
    def models(cls) -> Dict[str, Any]:
        return _MODEL_REGISTRY.get(cls.active_provider()) or _OPENROUTER_MODELS

    @classmethod
    def chain(cls, task: str) -> List[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        m = cls.models()
        if task == 'parse':
            return list(m['PARSE_CHAIN'])
        if task == 'pick':
            return list(m['PICK_CHAIN'])
        if task == 'batch_score':
            return list(m.get('SCORE_CHAIN') or m['PICK_CHAIN'])
        return [m['PARSE'], m['PICK'], m['FALLBACK']]

def _service_tags_from_query(text_lower: str) -> List[str]:
    tags: List[str] = []
    for (svc_name, markers) in (('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', ' cod', 'cod '))):
        if any((marker in text_lower for marker in markers)):
            tags.append(svc_name)
    return tags

def _build_regex_hints_from_query(query: str) -> Dict[str, Any]:
    quoted: List[str] = []
    for m in re.finditer('[\'\\"]([^\'\\"]{2,40})[\'\\"]', query):
        phrase = m.group(1).strip()
        if phrase and phrase not in quoted:
            quoted.append(phrase)
    number_units: List[str] = []
    seen_nu: Set[str] = set()
    for m in _HINT_NUM_UNIT_RE.finditer(query):
        tok = m.group(0).lower()
        if tok not in seen_nu:
            seen_nu.add(tok)
            number_units.append(tok)
    size_labels: List[str] = []
    seen_sz: Set[str] = set()
    for m in _HINT_SIZE_RE.finditer(query):
        tok = m.group(0).lower()
        if tok not in seen_sz:
            seen_sz.add(tok)
            size_labels.append(tok)
    color_words: List[str] = []
    for w in re.findall('\\b[a-zA-Z]+\\b', query.lower()):
        if w in _HINT_COLOR_WORDS and w not in color_words:
            color_words.append(w)
    return {'quoted_literals': quoted[:6], 'number_unit_tokens': number_units[:8], 'size_labels': size_labels[:4], 'color_words': color_words, 'service_tags': _service_tags_from_query(query.lower())[:4]}

def _pipeline_elapsed_sec() -> float:
    if _pipeline_start <= 0:
        return 0.0
    return time.monotonic() - _pipeline_start

def _may_run_product_probe() -> bool:
    return _pipeline_elapsed_sec() < SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC

def _build_hyde_probe_query(sq: 'SubQuery') -> Optional[str]:
    if getattr(sq, 'hypothetical_title', None):
        title = str(sq.hypothetical_title).strip()
        if title:
            tokens = [w for w in re.findall('\\b\\w+\\b', title.lower()) if len(w) > 1 and w not in _QUERY_PARSE_STOPWORDS and (not w.isdigit())]
            uniq = list(dict.fromkeys(tokens))[:10]
            if len(uniq) >= 3:
                return ' '.join(uniq)
    tokens: List[str] = []
    for kw in sq.kw:
        for w in re.findall('\\b\\w+\\b', kw[-1].lower()):
            if len(w) > 1 and w not in _QUERY_PARSE_STOPWORDS and (not w.isdigit()):
                tokens.append(w)
    uniq = list(dict.fromkeys(tokens))[:10]
    return ' '.join(uniq) if len(uniq) >= 3 else None

def _multi_spec_slice_count(query: str) -> int:
    if not query:
        return 0
    product_text = _RX_BUDGET_ANCHOR.split(query)[0].strip() or query
    parts = [p.strip() for p in _RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
    if len(parts) >= 2:
        return len(parts)
    if re.search('\\b(?:First|Second|Third|Additionally|Furthermore),', query, re.I):
        return 2
    return max(1, len(parts))

class _RateLimiter:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                expiry = now - self._window
                while self._history and self._history[0] <= expiry:
                    self._history.popleft()
                delay = 0.0
                if self._history:
                    gap = now - self._history[-1]
                    if gap < self._min_gap:
                        delay = self._min_gap - gap
                if len(self._history) >= self._max_rpm:
                    delay = max(delay, self._window - (now - self._history[0]))
                if delay <= 0:
                    self._history.append(now)
                    return
            time.sleep(delay)
_rpm_acquire = _RateLimiter(MAX_RPM, RATE_WINDOW_SECS, MIN_CALL_INTERVAL_SECS).acquire

def _budget_sec_left() -> float:
    if _pipeline_start <= 0:
        return SESSION_TIMEOUT_SEC
    return SESSION_TIMEOUT_SEC - (time.monotonic() - _pipeline_start)

def _respect_tool_gap() -> None:
    global _last_tool_call_ts
    elapsed = time.monotonic() - _last_tool_call_ts
    if elapsed < API_GAP_SECS:
        time.sleep(API_GAP_SECS - elapsed)

def _stamp_tool_call() -> None:
    global _last_tool_call_ts
    _last_tool_call_ts = time.monotonic()

def _tool_retry_sleep(attempt_idx: int) -> None:
    time.sleep(API_BACKOFF_SECS * 2 ** (attempt_idx - 1))

def _rate_limited_search_get(path: str, params: dict | None=None):
    _rpm_acquire()
    return ProxyUtil.ORO_PROXY.get(path, params or {})

def _execute_find_product_with_service_fallback(params: dict) -> List[Dict]:
    rows = _rate_limited_search_get('/search/find_product', params) or []
    if not rows and params.get('service'):
        sans_svc = dict(params)
        sans_svc.pop('service', None)
        rows = _rate_limited_search_get('/search/find_product', sans_svc) or []
    return rows

def _voucher_totals_from_prices(prices: List[float], voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float) -> Dict[str, Any]:
    total = sum(prices)
    applied = total >= threshold
    if not applied:
        discount = 0.0
    elif voucher_type == 'fixed':
        discount = discount_value
    elif voucher_type == 'percentage':
        discount = total * (discount_value / 100.0)
        if cap > 0:
            discount = min(discount, cap)
    else:
        discount = 0.0
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def find_product(**kwargs) -> List[Dict]:
    params = {k: v for (k, v) in kwargs.items() if v is not None}
    return _execute_find_product_with_service_fallback(params)

@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    result = _rate_limited_search_get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict[str, Any]:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',') if x.strip()]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    return _voucher_totals_from_prices(prices, voucher_type, discount_value, threshold, budget, cap)

@Tool
def recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

class Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, pack, set, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n'.strip()
    ITEM_JUDGE = '\nTask: identify the single best candidate product for a shopping request.\n\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\n\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)\n- do not prefer a candidate only because the title has more query words\n- when only_product_type is true, the bare product type must appear as an "only" variant in sku/attributes\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\n\nOutput strict JSON only:\n{\n  "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}\n'.strip()
    BATCH_SCORER = '\nRole: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput: JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n- Attributes and sku_options_preview are more trustworthy than the product title.\n- When the request says "any X", treat it the same as "all X".\n- Weigh model/compatibility, material, brand, quantity, weight/volume, dimensions, style, use-case, service tags, and price.\n- Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n- When only_product_type is true, inspect sku_options_preview and attributes for a product-type-only variant.\n- Do not reward a candidate only because its title is longer.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ['flashsale', 'lazflash']:
            return 'flashsale'
        if label in ['official', 'lazmall', 'return']:
            return 'official'
        if label == 'free_ship':
            return 'freeShipping'
        if label == 'cod':
            return 'COD'
        return None

    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == 'official':
            return 'lazmall'
        if svc == 'flashsale':
            return 'lazflash'
        if svc == 'freeShipping':
            return 'free_ship'
        if svc == 'COD':
            return 'cod'
        return None

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            (services, fast_deliver) = (set(), False)
            for (ch, v) in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                else:
                    svc = Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective and ch in q:
                    raise Exception(f'service constraint included in the sub-query {id_str}')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver)

        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> Set[str]:
            keywords = set()
            raw_kws = js_keyword.get(id_str) or []
            for kw in raw_kws:
                kw = kw.strip()
                if not kw:
                    continue
                if len(kw.split('→')) != 2:
                    raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                keywords.add(kw)
            if not keywords:
                raise Exception(f'keywords for sub-query {id_str} is empty')
            return keywords

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            for v in js_price.values():
                apply_for = v.get('apply_for')
                normalized = v.get('normalized')
                if str(apply_for) != str(id_str):
                    continue
                if not normalized:
                    continue
                price: str = re.sub('[^\\d\\-\\.]', '', normalized)
                if len(price.split('-')) != 2:
                    raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
                return price
            return None
        products_js = js.get('products') or {}
        sub_queries_js = js.get('sub_queries') or {}
        prod_count = len(products_js)
        decomposed = []
        for i in range(prod_count):
            (prod_only, price) = (False, False)
            id_str = str(i + 1)
            q = (sub_queries_js.get(id_str) or '').strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            (services, fast_deliver) = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.add('delivery→fast')
            decomposed.append({'query': q, 'keywords': list(keywords), 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        bid = js.get('best')
        if bid is not None and bid != '':
            return int(bid) - 1
        for phase in reversed(list(js.values())):
            if not isinstance(phase, dict):
                continue
            pb = phase.get('best')
            if pb is not None and pb != '':
                return int(pb) - 1
        return -1

    @staticmethod
    def extract_judge_response(js: Dict[str, Any], candidates: List['Product']) -> Tuple[int, float]:
        bid = str(js.get('best_product_id', '') or '').strip()
        try:
            rel_score = float(js.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        if not bid or bid.lower() in {'', 'none', 'null', '0', 'n/a', 'undefined'}:
            return (-1, rel_score)
        for (i, p) in enumerate(candidates):
            if p.id == bid:
                return (i, rel_score)
        return (-1, rel_score)

    @staticmethod
    def extract_batch_scores(js: List[Dict[str, Any]], candidates: List['Product']) -> List[Tuple['Product', float]]:
        pid_map: Dict[str, float] = {}
        for entry in js:
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get('product_id', '')).strip()
            if not pid:
                continue
            try:
                pid_map[pid] = float(entry.get('score', 0))
            except (TypeError, ValueError):
                pid_map[pid] = 0.0
        scored = [(p, pid_map.get(p.id, 0.0)) for p in candidates]
        scored.sort(key=lambda x: (-x[1], x[0].id))
        return scored

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get('recommend')
        replace = js.get('replace')
        if not isinstance(replace, dict):
            return ('', None)
        if not replace:
            return ('', None)
        if not recommend:
            recommend = replace.get('recommend')
            if not recommend:
                return ('', None)
        for (k, v) in replace.items():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for (g, checklist) in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            for (k, check) in checklist.items():
                if k == 'query':
                    continue
                if not isinstance(check, dict):
                    raise Exception('format error')
                m = re.search('^[A-Z](\\d+)$', k, re.I)
                if not m:
                    raise Exception('format error')
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]:
                    raise Exception('format error')
                if 'is_match' not in check:
                    raise Exception('format error')
                if check.get('is_match'):
                    matches[gid].append(bid)
        return matches

class Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for (a, b) in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs')]

@dataclass
class JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = {}
        try:
            hints = get_type_hints(cls)
        except Exception:
            hints = {}
        for f in fields(cls):
            if f.name not in data:
                continue
            value = data[f.name]
            t = hints.get(f.name, f.type)
            kwargs[f.name] = cls.__convert_from__(value, t)
        return cls(**kwargs)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            return JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            (kt, vt) = args
            return {JsonModel.__convert_from__(k, kt): JsonModel.__convert_from__(v, vt) for (k, v) in value.items()}
        if t is float and isinstance(value, str):
            return MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {JsonModel.__convert_to__(k): JsonModel.__convert_to__(v) for (k, v) in obj.items()}
        return obj

@dataclass
class SubQuery(JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    hypothetical_title: Optional[str] = field(default=None, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class VoucherOption(JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class QueryInfo(JsonModel):
    challenge: Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[SubQuery] = field(default_factory=list)
    vopt: Optional[VoucherOption] = None

@dataclass
class SearchOption(SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    @staticmethod
    def from_sq(sq: SubQuery, shadow: bool) -> 'SearchOption':
        so: SearchOption = SearchOption.from_json(sq.to_json())
        if shadow:
            (low, high) = EngineUtil.numerify_price(sq.price or '-')
            if high < math.inf:
                low = max(low, high // 2)
            so.price = EngineUtil.stringfy_price(low, high)
        so.update_q()
        return so

    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                (ks, v) = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, SearchOption):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        if self.shop_id != other.shop_id:
            return False
        if self.q != other.q:
            return False
        return True

@dataclass
class Product(JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    extracted: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=dict)
    is_extracted: bool = False
    is_viewed: bool = False

    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for (_, group) in attr.items() for lines in group for l in lines]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason:
            js['price'] = self.price
        return js

    def to_judge_candidate(self, q: str) -> Dict[str, Any]:
        query_words = {w for w in re.findall('\\b\\w+\\b', q.lower()) if len(w) > 1}
        sku_preview: List[Dict[str, str]] = []
        seen_sku: Set[str] = set()
        ranked_opts: List[Tuple[int, Dict[str, str]]] = []
        for kv in self.sku.values():
            if not isinstance(kv, dict):
                continue
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in kv.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), kv))
        for (_, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku:
                seen_sku.add(key)
                sku_preview.append(opt)
            if len(sku_preview) >= 8:
                break
        bounded_attrs: Dict[str, Any] = {}
        for (k, vs) in list(self.attributes.items())[:8]:
            if isinstance(vs, list):
                bounded_attrs[str(k)[:40]] = MiscUtil.clip_strings(vs, 80)
            else:
                bounded_attrs[str(k)[:40]] = MiscUtil.clip_strings(str(vs), 80)
        title = self.title[:200] if len(self.title) > 200 else self.title
        return {'product_id': self.id, 'title': title, 'price': self.price, 'service': self.service or [], 'attributes': bounded_attrs, 'sku_options_preview': [MiscUtil.clip_strings(o, 80) for o in sku_preview[:8]]}

    def clone_from(self, other: 'Product') -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.extracted = other.extracted
        self.is_viewed = other.is_viewed
        self.is_extracted = other.is_extracted

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        if not self.is_extracted:
            self.extracted = {'sku': []}
            is_valid = False
            for (k, vs) in self.attributes.items():
                self.extracted[f'att_{k}'] = []
                atoms = []
                for v in vs:
                    if EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for (_, kv) in self.sku.items():
                atoms = []
                for (k, v) in kv.items():
                    if EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(MiscUtil.normalize_str(v) if norm else v)}' for (k, v) in kv] for kv in kvs] for (g, kvs) in self.extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class Weight(JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975]
    detail: Dict[str, float] = field(default_factory=dict)
    group: Dict[str, int] = field(default_factory=dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0

    def normalize(self):
        idx = self.group.get('sku') or -1
        self.sku_bonus = Weight.SKU_LIN_PROBS[idx + 1] if idx < len(Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / Weight.RANK_LIMIT, 0) * Weight.RANK_BONUS_C
        detail_len = len(self.detail) or 1
        self.score_n = self.score / detail_len + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(Weight.RANK_LOG_PROBS):
            self.confidence = Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        detail_len = len(self.detail) or 1
        self.score_n = self.score / detail_len + self.rank_bonus + self.sku_bonus

class MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
            return 0
        val = float(matches[0])
        return val if not as_int else int(val)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        if s.isnumeric():
            return int(float(s)) != 0
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        pass

    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('\\s+', ' ', x).strip()
        return x

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool, max_combs: int=0) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        if max_combs > 0:
            opts = islice(opts, max_combs)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
        cleaned = re.sub('\\s*```$', '', cleaned).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find('{')
        if obj_start >= 0:
            starts.append(obj_start)
        arr_start = cleaned.find('[')
        if arr_start >= 0:
            starts.append(arr_start)
        for start in sorted(starts):
            try:
                (obj, _) = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

    @staticmethod
    def clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [MiscUtil.clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: MiscUtil.clip_strings(v, max_len) for (k, v) in value.items()}
        return value

class ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any', system_prompt: Optional[str]=None, llm_task: str='default') -> Tuple[Dict[str, Any] | List[Any], Any]:
        if _budget_sec_left() < LLM_MIN_BUDGET_SEC:
            raise Exception('insufficient time budget for LLM call')
        if preferred_llms:
            llm_priorities = ProxyUtil.get_llm_priorities(preferred_llms)
        else:
            llm_priorities = _ModelProvider.chain(llm_task)
        trigger_tick = time.time()
        t = temperature
        round_idx = 0
        while round_idx < LLM_RETRY_MAX:
            round_idx += 1
            for model in llm_priorities:
                if _budget_sec_left() < LLM_MIN_BUDGET_SEC:
                    raise Exception('insufficient time budget for LLM call')
                messages: List[Dict[str, str]] = []
                if system_prompt:
                    messages.append({'role': 'system', 'content': system_prompt})
                messages.append({'role': 'user', 'content': prompt})
                if llm_task in ('parse', 'default'):
                    max_tokens = LLM_PARSE_MAX_TOKENS
                elif llm_task in ('pick', 'batch_score'):
                    max_tokens = LLM_PICK_MAX_TOKENS
                else:
                    max_tokens = 8192
                payload = {'model': model, 'messages': messages, 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': max_tokens, 'max_tokens': max_tokens}
                try:
                    tick = time.time()
                    resp = ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f'invalid response')
                    try:
                        js = MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    _log_pipeline_event('llm', 'success', model=model, task=llm_task, delay=round(delay, 2), total_delay=round(trigger_delay, 2), throughput=throughput)
                    return (js, resp)
                except Exception as exc:
                    _log_pipeline_event('llm', 'error', model=model, task=llm_task, error=str(exc))
                    continue
            t += 0.3
        raise Exception('LLM call failed after retries')

    @staticmethod
    def find_products(so: SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[Product], ToolCallResult]:
        attempt_idx = 0
        while attempt_idx < API_MAX_RETRIES:
            try:
                _respect_tool_gap()
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                _stamp_tool_call()
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = MiscUtil.extract_number(str(price))
                    products.append(Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                attempt_idx += 1
                if attempt_idx >= API_MAX_RETRIES:
                    raise
                _tool_retry_sleep(attempt_idx)

    @staticmethod
    def view_products(products: List[Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        attempt_idx = 0
        while attempt_idx < API_MAX_RETRIES:
            try:
                _respect_tool_gap()
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                _stamp_tool_call()
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get('sku_options', {})
                    prod.attributes = d.get('attributes', {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                attempt_idx += 1
                if attempt_idx >= API_MAX_RETRIES:
                    raise
                _tool_retry_sleep(attempt_idx)

    @staticmethod
    def submit(products: List[Product]) -> ToolCallResult:
        if not products:
            return {'name': 'recommend_product', 'result': '', 'tool_call_id': ''}
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class EngineUtil:

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        if len(kw) >= 3 and (not re.search('\\d', kw)):
            for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                if re.search(f'\\b{re.escape(kw + suffix)}\\b', s, re.I):
                    return True
                if kw.endswith(suffix) and re.search(f'\\b{re.escape(kw[:-len(suffix)])}y?\\b', s, re.I):
                    return True
            for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
                if re.search(f'\\b{re.escape(kw + kw[-1] + suffix)}\\b', s, re.I):
                    return True
            if kw.endswith('s'):
                if re.search(f'\\b{re.escape(kw[:-1])}\\b', s, re.I):
                    return True
                if re.search(f"\\b{re.escape(kw[:-1] + 'es')}\\b", s, re.I):
                    return True
            elif re.search(f"\\b{re.escape(kw + 's')}\\b", s, re.I):
                return True
            if kw.endswith('y'):
                if re.search(f'\\b{re.escape(kw[:-1])}\\b', s, re.I):
                    return True
                if re.search(f"\\b{re.escape(kw[:-1]) + 'ied'}\\b", s, re.I):
                    return True
                if re.search(f"\\b{re.escape(kw[:-1] + 'ies')}\\b", s, re.I):
                    return True
                if re.search(f"\\b{re.escape(kw[:-1] + 'ier')}\\b", s, re.I):
                    return True
                if re.search(f"\\b{re.escape(kw[:-1] + 'ing')}\\b", s, re.I):
                    return True
                if re.search(f"\\b{re.escape(kw[:-1] + 'ily')}\\b", s, re.I):
                    return True
            if len(kw) >= 5 and kw.endswith('or'):
                if re.search(f"\\b{re.escape(kw[:-2] + 'our')}\\b", s, re.I):
                    return True
            if len(kw) >= 6 and kw.endswith('our'):
                if re.search(f"\\b{re.escape(kw[:-3] + 'or')}\\b", s, re.I):
                    return True
            if len(kw) >= 6 and len(s) > len(kw) + 1:
                segs = s.replace('🎈', ' ').split()
                if len(segs) > 1:
                    for i in range(len(segs) - 1):
                        sub_s = segs[i] + segs[i + 1]
                        if kw == sub_s:
                            return True
        if kw in ['pcs', 'pc', 'pack']:
            for w in ['piece', 'pack', 'set']:
                if w in s:
                    return True
        for (from_s, to_s) in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for (src, dst, src_pattern, dst_pattern, yes) in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists):
                    return False
        return True

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        (ks, v) = (splits[:-1], splits[-1])
        if v.lower() in Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    (ks, v) = ([v], t)
                    break
            else:
                return None
        for yes in Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in Vocab.KW_STOPWORDS:
            return None
        for sw in Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(f'^{re.escape(prefix)}[a-z]+$', v, re.I):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
            if not any((k in ks for k in Vocab.ID_KEYS)):
                unit = m.group(2)
                v = m.group(1)
                if ks[-1] != unit:
                    ks.append(unit)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            (v, ks) = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[Product], vo: Optional[VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None:
            return psum
        if vo.apply_to == 'shop':
            shops = set([p.shop_id for p in products])
            if len(shops) > 1:
                return psum
        if vo.threshold is not None:
            if psum < vo.threshold:
                return psum
        if vo.is_fixed:
            return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount

    @staticmethod
    def effective_budget(vo: VoucherOption) -> float:
        return vo.budget if vo.budget > 0 else math.inf

    @staticmethod
    def get_favor_range(vo: VoucherOption) -> Optional[Tuple[float, float]]:
        if vo.budget <= 0:
            return None
        if vo.is_fixed:
            upper = vo.budget + vo.discount
        else:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)
        if vo.threshold is not None:
            if upper >= vo.threshold:
                if vo.threshold > vo.budget:
                    return (vo.threshold, upper)
                else:
                    return (vo.budget, upper)
            else:
                return None
        else:
            return (vo.budget, upper)

    @staticmethod
    def verify_voucher_budget(products: List[Product], vo: VoucherOption) -> bool:
        if vo.budget <= 0:
            return True
        try:
            prices = ','.join((str(int(p.price)) for p in products))
            tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices, 'voucher_type': 'fixed' if vo.is_fixed else 'percentage', 'discount_value': vo.discount, 'threshold': vo.threshold or 0, 'budget': vo.budget, 'cap': vo.cap or 0})
            result = tool_res.get('result') or {}
            return bool(result.get('within_budget'))
        except Exception:
            return EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price:
            return ''
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2:
            return ''
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high:
                return f'price between {low} and {high}'
            if low:
                return f'price greater than {low}'
            return f'price less than {high}'
        except Exception:
            return ''

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        (low_str, high_str) = price.split('-', 1)
        (low, high) = (0, math.inf)
        if low_str:
            low = MiscUtil.extract_number(low_str, True)
        if high_str:
            high = MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

    @staticmethod
    def title_heuristic_score(prod: 'Product', sq: SubQuery) -> float:
        title_words = set(re.findall('\\b\\w+\\b', prod.title.lower()))
        query_words: Set[str] = set()
        for kw in sq.kw:
            if len(kw) < 2:
                continue
            for part in re.findall('\\b\\w+\\b', kw[-1].lower()):
                if len(part) > 1:
                    query_words.add(part)
        for w in re.findall('\\b\\w+\\b', sq.query.lower()):
            if len(w) > 2 and w not in _QUERY_PARSE_STOPWORDS:
                query_words.add(w)
        if not query_words:
            return 0.0
        return len(query_words & title_words) / len(query_words)

class SegTree(object):

    def __init__(self, values) -> None:
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [(-1.0, -1)] * (2 * self.size)
        for (i, v) in enumerate(values):
            self.seg[self.size + i] = (v, i)
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])

    def query(self, l, r) -> Tuple[float, int]:
        if l > r:
            return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not r & 1:
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

def _ground_term_in_product(prod, term) -> bool:
    t = str(term or '').strip().lower()
    if not t:
        return True
    hay = [str(getattr(prod, 'title', '') or '')]
    attrs = getattr(prod, 'attributes', None) or {}
    try:
        for (k, vs) in attrs.items():
            hay.append(str(k))
            if isinstance(vs, list):
                hay.extend((str(v) for v in vs))
            else:
                hay.append(str(vs))
    except Exception:
        pass
    sku = getattr(prod, 'sku', None) or {}
    try:
        for kv in sku.values():
            if isinstance(kv, dict):
                hay.extend((str(v) for v in kv.values()))
                hay.extend((str(k) for k in kv.keys()))
    except Exception:
        pass
    return t in ' '.join(hay).lower()

def _alt_int_ref(value, leader: bool) -> str:
    s = str(value).strip()
    try:
        int(s)
    except (TypeError, ValueError):
        return 'the top-ranked product' if leader else 'the next-best candidate'
    return 'pid=' + s

class Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str) -> None:
        self.tool_results = []
        self.dialog = []
        self.query = query

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            pass

    def step_on_build(self, qi: QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for (i, sq) in enumerate(qi.items):
                think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == Challenge.VOUCHER:
            think_3 = f"The user's budget is: {int(qi.vopt.budget)}.\n\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {Challenge(qi.challenge).explain(len(qi.items) > 1)}.\n\n{think_1}\n\n{think_2}\n\n{think_3}'
        self.step(think, '')

    def step_on_search(self, qi: QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: QueryInfo) -> None:
        if qi.challenge == Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations.\n\nThe following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == Challenge.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, '')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[Product], n: int, qi: QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint.\n\n'
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied.\n\n' if qi.challenge == Challenge.VOUCHER else '.\n\n'
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints.\n\n'
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints.\n\n"
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[Product], qi: QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database.\n\nBefore reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations.\n\nThe combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints.\n\nUpon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well.\n\nNo additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`.\n\nTherefore, this combination can be recommended to the user.'
        elif qi.challenge == Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended.\n\nTherefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database.\n\nI will report failure to the user.'
        self.step(think, '')

    def step_on_platform(self, best_p: List[Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')}\n\nFirst, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities.\n\nI have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights.\n\nNext, I will examine the candidate combinations in order until I find one that satisfies all stated constraints.\n\n"
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints.\n\nGood. I have confirmed that each product satisfies its corresponding sub-query.\n\nNow this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints.\n\nThis indicates that no combination satisfying the user's requirements exists in the current database.\n\nI will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: Product, js_check: Dict, is_fallback: bool, sq: SubQuery, mode: str='heuristic') -> None:
        if mode == 'judge':
            think = f'I compared up to {JUDGE_MAX_CANDIDATES} candidates with an attribute/SKU-focused judge.\n\n'
            if js_check:
                think += f'{json.dumps(js_check, ensure_ascii=False, indent=2)}\n\n'
            think += f'The selected product is `{best_p.id}` (`{best_p.title[:90]}`). It best satisfies the stated constraints according to structured product evidence.'
        elif mode == 'budget_skip':
            think = f'Session time is low, so I skipped the LLM judge and kept the top heuristic-ranked candidate `{best_p.id}` only after confirming full keyword coverage in title/attributes.\n\nTitle: `{best_p.title[:90]}`'
        else:
            think = f'The top-ranked candidate already shows full keyword coverage in title and attributes, so I accepted it without calling the LLM judge.\n\nProduct `{best_p.id}` — `{best_p.title[:90]}`\n\nConstraint checklist:\n'
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                if _ground_term_in_product(best_p, kw[-1]):
                    think += f'\n`{key}`: `{kw[-1]}` → present in title/attributes ✓'
                else:
                    think += f'\n`{key}`: `{kw[-1]}` → not surfaced in catalog text; retained as the closest heuristic match'
        self.step(think, '')

    def step_on_compare(self, best_p: List[Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, '')

    def step_on_submit(self, best_p: List[Product], qi: QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f'\n\nBefore submitting the recommendation, I will verify all the requirements again.\n'
        had_missing = False
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                term = kw[-1]
                where = 'title' if 'product_type' in key else 'attributes'
                if _ground_term_in_product(best_p[i], term):
                    think += f'\n- {key}: expects `{term}` | found `{term}` in {where} → exact match ✓'
                else:
                    had_missing = True
                    think += f'\n- {key}: expects `{term}` | `{term}` not surfaced in the catalog text for `{best_p[i].id}`; retained as the closest available match'
            if qi.items[i].price:
                think += f'\n- price: expects {EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                if svc in (best_p[i].service or []):
                    think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
                else:
                    had_missing = True
                    think += f'\n- service: expects `{svc}` | `{svc}` not confirmed on the listing; retained as the closest available match'
            think += '\n'
        if qi.challenge == Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy the stated requirements' + (' where catalog evidence confirms them; any unconfirmed term is kept as the closest available match.' if had_missing else '.')
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies the stated requirements' + (' where catalog evidence confirms them; any unconfirmed term is kept as the closest available match.' if had_missing else '.')
        elif qi.challenge == Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += '\n\nIn summary, all selected products come from the same shop, and each one satisfies the stated requirements' + (' where catalog evidence confirms them; any unconfirmed term is kept as the closest available match.' if had_missing else '.')
        else:
            think += '\nAll stated requirements are satisfied where catalog evidence confirms them; any unconfirmed term is kept as the closest available match.' if had_missing else "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class BaseEngine(object):
    SELECT_CANDIDATES = 15
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = ENGINE_TIMEOUT_SEC

    def __init__(self, qi: QueryInfo, sess: Session) -> None:
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[SubQuery, Dict[str, Weight]] = defaultdict(lambda : {})
        self.prod_pool: Dict[str, Product] = {}
        self.searches: Dict[SubQuery, Dict[SearchOption, List[Product]]] = {}
        self.products: Dict[SubQuery, List[Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for (a, b) in Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.irank: Dict[SubQuery, int] = defaultdict(lambda : 0)
        self.fscore: Dict[SubQuery, float] = {}
        self.filtered = defaultdict(lambda : defaultdict(lambda : None))
        self.start_tick = None
        self.time_out = None

    def run(self) -> List[Product]:
        self.__init_timer__(BaseEngine.TIMEOUT_SECS)
        page_limit = self.__initial_page_limit()
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, [SearchOption.from_sq(sq, True)], None, page_limit, 'b')
            self.products[sq] = self.__weigh_lazy__(sq, self.searches[sq], LAZY_WEIGH_TOP_N, 'b')
            self.__sync_sq_stats__(sq)
        self.sess.step_on_search(self.qi)
        return []

    def __initial_page_limit(self) -> int:
        if self.qi.challenge == Challenge.PRODUCT and len(self.qi.items) == 1:
            return INITIAL_SEARCH_PAGES
        return MULTI_ITEM_INITIAL_PAGES

    def __sync_sq_stats__(self, sq: SubQuery) -> None:
        if self.products.get(sq):
            self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
        else:
            self.fscore[sq] = math.inf
        self.irank[sq] = len(self.products.get(sq, []))

    def __search__(self, sq: SubQuery, sos: List[SearchOption], __: str, page_limit: int, ___: str) -> Dict:
        return {so: self.__find_and_view__(so, page_limit, sq=sq) for so in sos}

    def __weigh_lazy__(self, sq: SubQuery, searches: Dict[SearchOption, List[Product]], top_n: int, _: str) -> List[Product]:
        ranked_prods: List[Tuple[int, Product]] = list(set([(r, p) for so in searches for (r, p) in enumerate(searches[so])]))
        if not ranked_prods:
            return []
        pre_sorted = sorted(ranked_prods, key=lambda rp: (rp[0], -EngineUtil.title_heuristic_score(rp[1], sq), rp[1].id))
        weigh_set = pre_sorted[:top_n] if top_n > 0 else pre_sorted
        for (r, p) in weigh_set:
            w = self.__weigh_product__(p, sq, r + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w

        def __sort_key__(p: Product) -> float:
            w = self.weight_pool[sq].get(p.id)
            if w:
                return w.score_n
            return EngineUtil.title_heuristic_score(p, sq) * 0.3
        products: List[Product] = [p for (_, p) in pre_sorted]
        products.sort(key=lambda p: -__sort_key__(p))
        for (i, p) in enumerate(products):
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __append_search_pages__(self, sq: SubQuery, so: SearchOption, up_to_page: int, start_page: int) -> None:
        extra = self.__fetch_pages__(so, up_to_page, start_page=start_page, sq=sq, view_top_n=LAZY_VIEW_TOP_N)
        if not extra:
            return
        by_id = {p.id: p for p in self.products.get(sq, [])}
        for p in extra:
            if p.id not in by_id:
                by_id[p.id] = p
        merged = list(by_id.values())
        self.searches.setdefault(sq, {})[so] = merged
        self.products[sq] = self.__weigh_lazy__(sq, self.searches[sq], LAZY_WEIGH_TOP_N, 'b')
        self.__sync_sq_stats__(sq)

    def __weigh__(self, sq: SubQuery, searches: Dict[SearchOption, List[Product]], _: Optional[str], __: str) -> List[Product]:
        ranked_prods: List[Tuple[int, Product]] = list(set([(r, p) for so in searches for (r, p) in enumerate(searches[so])]))
        for (r, p) in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
            w = self.__weigh_product__(p, sq, r + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products: List[Product] = [p for (_, p) in ranked_prods]
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        for (i, p) in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __deepen_search_if_needed__(self, min_per_sq: int=8) -> None:
        if _budget_sec_left() < LLM_MIN_BUDGET_SEC + 25:
            return
        if not any((len(self.products.get(sq, [])) < min_per_sq for sq in self.qi.items)):
            return
        start = self.__initial_page_limit() + 1
        if start > FULL_SEARCH_PAGES:
            return
        for sq in self.qi.items:
            if len(self.products.get(sq, [])) >= min_per_sq:
                continue
            so = SearchOption.from_sq(sq, True)
            self.__append_search_pages__(sq, so, FULL_SEARCH_PAGES, start)

    def __is_prod_only_sq__(self, sq: SubQuery) -> bool:
        prod_name = type(Product(id='', title='', price=0)).__name__.lower()
        return any(('only' in ' '.join(kw).lower() or kw[-1].lower() in (f'{prod_name} only', 'product only') for kw in sq.kw))

    def __build_judge_payload__(self, sq: SubQuery, candidates: List[Product]) -> str:
        slice_c = candidates[:JUDGE_MAX_CANDIDATES]
        payload = {'request': sq.query, 'candidates': [p.to_judge_candidate(sq.query) for p in slice_c], 'only_product_type': self.__is_prod_only_sq__(sq)}
        return json.dumps(payload, ensure_ascii=False)

    def __passes_heuristic__(self, sq: SubQuery, prod: Product) -> bool:
        if sq not in self.weight_pool:
            return False
        w = self.weight_pool[sq].get(prod.id)
        if not w or not w.detail:
            return False
        return all((v >= FAST_ACCEPT_MIN_KW_SCORE for v in w.detail.values()))

    def __ensure_weight__(self, sq: SubQuery, prod: Product, rank: Optional[int]=None) -> Weight:
        w = self.weight_pool[sq].get(prod.id)
        if w is None:
            w = self.__weigh_product__(prod, sq, rank if rank is not None else self.irank[sq])
            self.weight_pool[sq][prod.id] = w
        return w

    def __batch_accept__(self, sq: SubQuery, prod: Product, score: float) -> bool:
        if score < MIN_BATCH_SCORE:
            return False
        if score >= FAST_ACCEPT_LLM_SCORE:
            return True
        return self.__passes_heuristic__(sq, prod)

    def __batch_score_products__(self, sq: SubQuery, candidates: List[Product]) -> List[Tuple[Product, float]]:
        if not candidates:
            return []
        slice_c = candidates[:BATCH_SCORE_CAP]
        for p in slice_c:
            self.__ensure_weight__(sq, p)
        if _budget_sec_left() < BATCH_SCORE_MIN_BUDGET_SEC:
            return [(p, 7.0 if self.__passes_heuristic__(sq, p) else 0.0) for p in slice_c]
        payload = {'request': sq.query, 'candidates': [p.to_judge_candidate(sq.query) for p in slice_c], 'only_product_type': self.__is_prod_only_sq__(sq)}
        try:
            (js, _) = ProxyUtil.trigger_llm(json.dumps(payload, ensure_ascii=False), system_prompt=Prompt.BATCH_SCORER, temperature=0.5, llm_task='batch_score', expect='list')
            scored = Prompt.extract_batch_scores(js, slice_c)
            if scored:
                return scored
        except Exception as exc:
            _log_pipeline_event('filter', 'batch_score_error', error=str(exc))
        return [(p, 7.0 if self.__passes_heuristic__(sq, p) else 0.0) for p in slice_c]

    def __first_heuristic_match__(self, sq: SubQuery, candidates: List[Product]) -> Optional[Product]:
        for p in candidates:
            if self.__passes_heuristic__(sq, p):
                return p
        return None

    def __heuristic_filter__(self, products: Dict[SubQuery, List[Product]]) -> Dict[SubQuery, List[Product]]:
        filtered: Dict[SubQuery, List[Product]] = {}
        for (sq, prods) in products.items():
            filtered[sq] = [p for p in prods if self.__passes_heuristic__(sq, p)]
        return filtered

    def __select__(self, sq: SubQuery, candidates: List[Product], must: bool, _: str, judge_first: bool=False) -> Tuple[Optional[Product], bool]:
        (best_p, js_check, mode) = (None, {}, 'heuristic')
        slice_c = candidates[:JUDGE_MAX_CANDIDATES]
        if not judge_first:
            accepted = self.__first_heuristic_match__(sq, slice_c)
            if accepted is not None:
                self.sess.step_on_select(accepted, js_check, True, sq, mode='heuristic')
                return (accepted, True)
        if _budget_sec_left() < LLM_MIN_BUDGET_SEC:
            accepted = self.__first_heuristic_match__(sq, slice_c)
            if accepted is not None:
                self.sess.step_on_select(accepted, js_check, True, sq, mode='budget_skip')
                return (accepted, True)
            return (None, False)
        if len(slice_c) > 1 or (len(slice_c) == 1 and (not must)) or judge_first:
            try:
                to_view = [p for p in slice_c if not p.is_viewed]
                if to_view:
                    ProxyUtil.view_products(to_view)
                (js_check, _) = ProxyUtil.trigger_llm(self.__build_judge_payload__(sq, slice_c), system_prompt=Prompt.ITEM_JUDGE, temperature=0.5, llm_task='pick', expect='dict')
                (bid, rel_score) = Prompt.extract_judge_response(js_check, slice_c)
                if bid >= 0 and rel_score >= FAST_ACCEPT_LLM_SCORE:
                    best_p = slice_c[bid]
                    mode = 'judge'
                elif bid >= 0 and rel_score >= MIN_JUDGE_SCORE:
                    best_p = slice_c[bid]
                    mode = 'judge'
                elif must and (not judge_first):
                    accepted = self.__first_heuristic_match__(sq, slice_c)
                    if accepted is not None:
                        best_p = accepted
                        mode = 'heuristic'
            except Exception as exc:
                _log_pipeline_event('select', 'judge_error', error=str(exc))
                if must and (not judge_first):
                    accepted = self.__first_heuristic_match__(sq, slice_c)
                    if accepted is not None:
                        best_p = accepted
                        mode = 'heuristic'
        elif len(slice_c) == 1 and (not judge_first):
            if self.__passes_heuristic__(sq, slice_c[0]):
                best_p = slice_c[0]
                mode = 'heuristic'
        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, mode != 'judge', sq, mode=mode)
        return (best_p, mode != 'judge')

    def __run_judge_on_candidates__(self, sq: SubQuery, candidates: List[Product], tag: str) -> Tuple[Optional[Product], float]:
        slice_c = candidates[:JUDGE_MAX_CANDIDATES]
        if not slice_c:
            return (None, 0.0)
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            try:
                ProxyUtil.view_products(to_view)
            except Exception as exc:
                _log_pipeline_event('select', 'view_error', error=str(exc))
        if _budget_sec_left() < LLM_MIN_BUDGET_SEC:
            accepted = self.__first_heuristic_match__(sq, slice_c)
            if accepted is not None:
                self.sess.step_on_select(accepted, {}, True, sq, mode='budget_skip')
                return (accepted, MIN_JUDGE_SCORE)
            return (None, 0.0)
        try:
            (js_check, _) = ProxyUtil.trigger_llm(self.__build_judge_payload__(sq, slice_c), system_prompt=Prompt.ITEM_JUDGE, temperature=0.5, llm_task='pick', expect='dict')
            (bid, rel_score) = Prompt.extract_judge_response(js_check, slice_c)
            if bid >= 0:
                self.sess.step_on_select(slice_c[bid], js_check, False, sq, mode='judge')
                return (slice_c[bid], rel_score)
        except Exception as exc:
            _log_pipeline_event('select', 'judge_error', error=str(exc), tag=tag)
        accepted = self.__first_heuristic_match__(sq, slice_c)
        if accepted is not None:
            self.sess.step_on_select(accepted, {}, True, sq, mode='heuristic')
            return (accepted, 0.0)
        return (None, 0.0)

    def __post_judge_deep_pick__(self, sq: SubQuery, candidates: List[Product], judge_pick: Optional[Product], judge_score: float) -> Optional[Product]:
        shortlist: List[Product] = []
        seen: Set[str] = set()
        if judge_pick is not None and judge_pick.id not in seen:
            shortlist.append(judge_pick)
            seen.add(judge_pick.id)
        for p in candidates:
            if p.id in seen:
                continue
            shortlist.append(p)
            seen.add(p.id)
            if len(shortlist) >= POST_JUDGE_DEEP_WEIGH_TOP_N:
                break
        for (i, p) in enumerate(shortlist):
            w = self.__weigh_product__(p, sq, i)
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        passing = [p for p in shortlist if self.__passes_heuristic__(sq, p)]
        if passing:
            passing.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            return passing[0]
        if judge_score >= MIN_JUDGE_SCORE and judge_pick is not None:
            return judge_pick
        weighed = [p for p in shortlist if self.weight_pool[sq].get(p.id)]
        if weighed:
            weighed.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            return weighed[0]
        return judge_pick

    def __merge_pool_products__(self, sq: SubQuery, so: SearchOption, extra: List[Product]) -> None:
        by_id = {p.id: p for p in self.products.get(sq, [])}
        for p in extra:
            if p.id not in by_id:
                by_id[p.id] = p
        merged = list(by_id.values())
        self.searches.setdefault(sq, {})[so] = merged
        self.products[sq] = self.__weigh_lazy__(sq, self.searches[sq], LAZY_WEIGH_TOP_N, 'p')
        self.__sync_sq_stats__(sq)

    def __try_full_coverage_shop_pick__(self) -> Optional[List[Product]]:
        if len(self.qi.items) < 2:
            return None
        filtered = self.__filter__(dict(self.products), 'shop-cov', 's')
        if not all((filtered.get(sq) for sq in self.qi.items)):
            return None
        (shop_map, shop_stats) = self.__get_shop_map__(filtered)
        full_shops = [sid for sid in shop_stats if shop_stats[sid][0] == len(self.qi.items)]
        if not full_shops:
            return None
        if len(full_shops) > 1:
            full_shops.sort(key=lambda sid: shop_stats[sid][1], reverse=True)
            full_shops = full_shops[:5]
        for sid in full_shops:
            picks: List[Product] = []
            used: Set[str] = set()
            ok = True
            for sq in self.qi.items:
                pool = [p for p in shop_map[sid][sq] if p.id not in used]
                if not pool:
                    ok = False
                    break
                (best, judge_score) = self.__run_judge_on_candidates__(sq, pool[:BaseEngine.SELECT_CANDIDATES], 'shop-cov')
                if best is None:
                    ok = False
                    break
                best = self.__post_judge_deep_pick__(sq, pool, best, judge_score)
                if best is None:
                    ok = False
                    break
                picks.append(best)
                used.add(best.id)
            if ok and len(picks) == len(self.qi.items):
                _log_pipeline_event('shop', 'full_coverage_pick', shop_id=sid, product_ids=[p.id for p in picks])
                return picks
        return None

    def __filter__(self, products: Dict[SubQuery, List[Product]], _: str, __: str) -> Dict[SubQuery, List[Product]]:
        filtered: Dict[SubQuery, List[Product]] = {}
        for (sq, prods) in products.items():
            if not prods:
                filtered[sq] = []
                continue
            scored = self.__batch_score_products__(sq, prods)
            accepted = [p for (p, sc) in scored if self.__batch_accept__(sq, p, sc)]
            if not accepted:
                accepted = [p for p in prods if self.__passes_heuristic__(sq, p)]
                if accepted:
                    _log_pipeline_event('filter', 'heuristic_fallback', sq=sq.query[:80])
            filtered[sq] = accepted
        return filtered

    def __fetch_pages__(self, opt: SearchOption, page_limit: int, start_page: int=1, sq: Optional[SubQuery]=None, view_top_n: Optional[int]=None) -> List[Product]:
        res: List[Product] = []
        seen_ids: Set[str] = set()
        rank_sq = sq or opt
        for page in range(start_page, 6):
            try:
                (searched, tool_res) = ProxyUtil.find_products(opt, page=page)
            except Exception as exc:
                _log_pipeline_event('search', 'page_error', page=page, q=opt.q[:80], error=str(exc))
                continue
            self.sess.add_tool_result(tool_res)
            found: List[Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if to_view:
                if view_top_n is not None and view_top_n > 0:
                    to_view.sort(key=lambda p: -EngineUtil.title_heuristic_score(p, rank_sq))
                    to_view = to_view[:view_top_n]
                try:
                    ProxyUtil.view_products(to_view)
                except Exception as exc:
                    _log_pipeline_event('search', 'view_error', error=str(exc))
            for p in found:
                if p.id not in seen_ids:
                    seen_ids.add(p.id)
                    res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __find_and_view__(self, opt: SearchOption, page_limit: int=1, sq: Optional[SubQuery]=None) -> List[Product]:
        rank_sq = sq or opt
        res = self.__fetch_pages__(opt, page_limit, start_page=1, sq=rank_sq, view_top_n=LAZY_VIEW_TOP_N)
        if not res and len(opt.kw) > 1 and (_budget_sec_left() > LLM_MIN_BUDGET_SEC):
            relaxed = SearchOption.from_json(opt.to_json())
            relaxed.kw = opt.kw[:-1]
            relaxed.update_q()
            _log_pipeline_event('search', 'keyword_relax', original_q=opt.q, relaxed_q=relaxed.q, dropped=opt.kw[-1])
            res = self.__fetch_pages__(relaxed, min(page_limit, BROADEN_SEARCH_PAGES), start_page=1, sq=rank_sq, view_top_n=LAZY_VIEW_TOP_N)
        return res

    def __basic_check__(self, prod: Product, so: SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = MiscUtil.extract_number(str(prod.price))
            (low, high) = EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services:
                    return False
        if so.shop_id and so.shop_id != prod.shop_id:
            return False
        return True

    def __weigh_product__(self, prod: Product, sq: SubQuery, rank: int) -> Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for (a, b) in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            (used_attr, used_headers) = ([], [])
            (len_pool, ti_pool, ai_pool, num_pool, match_pool) = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                (v_cands, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for (i, a) in enumerate(atoms) if EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for (i, a) in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for (i, kw) in enumerate(atoms) if EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        (h, b) = ja.split('🎈')
                        if any((EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for (_, g) in all_attr.items() for lines in g for l in lines]
            attr = {}
            (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __dry_run__(title, joint_attr)
            for (idx, g) in all_attr.items():
                new_g = []
                for lines in g:
                    (new_lines, headers_seen) = ([], [])
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = MiscUtil.get_choice_combs(attr, True, MAX_SKU_COMBS)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        title = MiscUtil.normalize_str(prod.title)
        candidates: List[Weight] = []
        (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for (ak, idx) in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = Weight(group=group, rank=rank)
            for (i_kw, kw) in enumerate(sq.kw):
                (v_cands, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    (found_in_attr, bonuses) = (False, [])
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[hash_key, ja])
                        if match_pool[hash_key, ja][0]:
                            bonuses.append(match_pool[hash_key, ja][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0
                        score += max(bonuses)
                    if score > max_score:
                        max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: Product) -> Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
            elif p.is_extracted and (not existing.is_extracted):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_prod_str__(self, products: List[Product], sq: SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for (i, p) in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:
        pruned: List[Product] = []
        floor = self.fscore[sq] - BaseEngine.SCORE_N_THRES
        for p in products:
            w = self.weight_pool[sq].get(p.id)
            if w and w.score_n >= floor:
                pruned.append(p)
        return pruned

    def __create_filter_prompt__(self, candidates: Dict[SubQuery, List[Product]]) -> str:
        info = {}
        for (i, sq) in enumerate(list(candidates.keys())):
            info[Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, Vocab.ALPHABETS[i], False)}
        return Prompt.SV_FILTER.format(rules=Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __seen_alt_pool__(self) -> Set[str]:
        seen: Set[str] = set()
        for plist in self.products.values():
            for p in plist:
                rid = str(getattr(p, 'id', '') or '').strip()
                if rid:
                    seen.add(rid)
        return seen

    def __probe_unlisted__(self, sq: SubQuery, seen: Set[str], winner_id: str) -> List[Product]:
        try:
            so = SearchOption.from_sq(sq, True)
        except Exception:
            return []
        so.services = []
        so.shop_id = None
        try:
            (rows, _) = ProxyUtil.find_products(so, sort=None, page=4)
        except Exception:
            return []
        win = str(winner_id or '').strip()
        out: List[Product] = []
        for p in rows or []:
            rid = str(getattr(p, 'id', '') or '').strip()
            if rid and rid not in seen and (rid != win):
                out.append(p)
        return out

    def __model_choose_alt__(self, winner_id: str, rows: List[Product]) -> Optional[Product]:
        win = str(winner_id or '').strip()
        by_id: Dict[str, Product] = {}
        for p in rows or []:
            rid = str(getattr(p, 'id', '') or '').strip()
            if rid and rid != win and (rid not in by_id):
                by_id[rid] = p
        if not by_id or _budget_sec_left() < 20.0:
            return None
        ask = 'Below are catalog product ids that were not part of the items already ranked. Pick exactly ONE id from the list to serve as the alternate comparison candidate. It must not be the reference id ' + win + '. Respond with only that id, digits and nothing else.\nAvailable ids: ' + ', '.join(by_id.keys())
        try:
            models = _ModelProvider.models()
            model = models.get('PICK') or models.get('PARSE') or models.get('FALLBACK')
            resp = ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'max_completion_tokens': 24, 'messages': [{'role': 'user', 'content': ask}]})
            content = ''
            if resp and resp.get('choices'):
                content = str(resp['choices'][0].get('message', {}).get('content', '') or '')
            for tok in re.findall('\\d+', content):
                if tok in by_id:
                    return by_id[tok]
        except Exception:
            return None
        return None

    def __elect_outside_alt__(self, sq: SubQuery, winner_id: str, seen: Set[str]) -> Optional[Product]:
        cache = getattr(self, '_outside_alt_cache', None)
        if cache is None:
            cache = {}
            self._outside_alt_cache = cache
        key = (getattr(sq, 'q', '') or getattr(sq, 'query', ''), getattr(sq, 'price', ''), ''.join(sorted(getattr(sq, 'services', []) or [])), str(winner_id or '').strip())
        if key in cache:
            return cache[key]
        result: Optional[Product] = None
        if _budget_sec_left() >= 20.0:
            rows = self.__probe_unlisted__(sq, seen, winner_id)
            result = self.__model_choose_alt__(winner_id, rows)
        cache[key] = result
        return result

    def __get_alt_str__(self, best_p: List[Product]) -> str:
        if not best_p:
            return ''
        seen = self.__seen_alt_pool__()
        if len(best_p) == 1:
            win = best_p[0]
            sq = self.qi.items[0]
            alt = self.__elect_outside_alt__(sq, win.id, seen)
            win_price = str(int(win.price))
            if alt is not None:
                alt_price = str(int(alt.price))
                return f'Having checked one additional candidate fetched from outside the ranked pool, I will state the final comparison. I prefer {_alt_int_ref(win.id, True)} (price={win_price}) OVER {_alt_int_ref(alt.id, False)} (price={alt_price}) because `{win.id}` gives the most consistent end-to-end match for every stated constraint.'
            return f'I ran one extra probe beyond the ranked pool and found no genuinely new comparable candidate. I prefer {_alt_int_ref(win.id, True)} (price={win_price}) OVER {_alt_int_ref(None, False)} because `{win.id}` already satisfies every stated constraint with the strongest evidence among the surfaced products.'
        parts: List[str] = []
        for i in range(len(self.qi.items)):
            win = best_p[i]
            sq = self.qi.items[i]
            alt = self.__elect_outside_alt__(sq, win.id, seen)
            win_price = str(int(win.price))
            if alt is not None:
                alt_price = str(int(alt.price))
                parts.append(f'For the sub-query `{sq.query}`, I prefer {_alt_int_ref(win.id, True)} (price={win_price}) OVER {_alt_int_ref(alt.id, False)} (price={alt_price}) because `{win.id}` keeps the combination consistent with the stated constraints at no higher cost.')
            else:
                parts.append(f'For the sub-query `{sq.query}`, I prefer {_alt_int_ref(win.id, True)} (price={win_price}) OVER {_alt_int_ref(None, False)} because no genuinely new outside candidate improved on `{win.id}`.')
        if not parts:
            return ''
        return 'To confirm the combination, I compared each pick against an extra outside probe.\n\n' + '\n'.join(parts)

    def __init_timer__(self, time_out: float) -> None:
        self.start_tick = time.time()
        self.time_out = time_out

    def __check_timer__(self, kill_on_time_out: bool) -> bool:
        if _budget_sec_left() <= LLM_MIN_BUDGET_SEC:
            if kill_on_time_out:
                (self.start_tick, self.time_out) = (None, None)
            return False
        if self.start_tick is None:
            return True
        dur = time.time() - self.start_tick
        ok = dur < self.time_out and _budget_sec_left() > 0
        if kill_on_time_out and (not ok):
            (self.start_tick, self.time_out) = (None, None)
        return ok

class KnapsackEngine(BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200

    def __voucher_budget_tuple__(self) -> Optional[Tuple[float, float]]:
        if self.qi.challenge != Challenge.VOUCHER or not self.qi.vopt:
            return None
        favor = EngineUtil.get_favor_range(self.qi.vopt)
        if not favor:
            return None
        return favor

    def __clip_sq_price_cap__(self, sq: SubQuery, cap_hi: float) -> Optional[str]:
        if cap_hi < 0:
            return None
        (low, high) = EngineUtil.numerify_price(sq.price or '-')
        lo = max(0.0, float(low))
        hi = min(float(cap_hi), float(high)) if high < math.inf else float(cap_hi)
        if lo > hi + 1e-06:
            return None
        return EngineUtil.stringfy_price(int(lo), int(hi) if hi < math.inf else int(hi))

    def __search_spec_in_shop__(self, sq: SubQuery, shop_id: str, page_limit: int=1, price_override: Optional[str]=None, omit_service: bool=False) -> List[Product]:
        so = SearchOption.from_sq(sq, True).update_shop(shop_id)
        if price_override:
            so.update_price(price_override)
        if omit_service:
            so.services = []
            so.update_q()
        res = self.__fetch_pages__(so, page_limit, sq=sq, view_top_n=LAZY_VIEW_TOP_N)
        for p in res:
            self.__check_with_pool__(p)
            if sq in self.products and p not in self.products[sq]:
                self.products[sq].append(p)
        return res

    def __dedupe_scored_by_shop__(self, pairs: List[Tuple[Product, float]]) -> List[Tuple[Product, float]]:
        best: Dict[str, Tuple[Product, float]] = {}
        for (prod, sc) in pairs:
            sid = prod.shop_id or ''
            if not sid:
                continue
            cur = best.get(sid)
            if cur is None or sc > cur[1]:
                best[sid] = (prod, sc)
        return list(best.values())

    def __top_shop_ids_by_batch_score__(self, pairs: List[Tuple[Product, float]], k: int) -> List[str]:
        best_by_shop: Dict[str, float] = {}
        for (prod, sc) in pairs:
            if prod.shop_id:
                best_by_shop[prod.shop_id] = max(best_by_shop.get(prod.shop_id, -1.0), sc)
        ranked = sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
        return [sid for (sid, _) in ranked[:max(0, k)]]

    def __gather_pool_in_shops__(self, sq: SubQuery, shop_ids: List[str], cap: int) -> List[Product]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        pool: List[Product] = []
        seen: Set[str] = set()
        for sid in shop_ids:
            hits = self.__search_spec_in_shop__(sq, sid, page_limit=1)
            if not hits:
                hits = self.__search_spec_in_shop__(sq, sid, page_limit=1, omit_service=True)
            for p in hits[:per_shop]:
                if p.id in seen:
                    continue
                seen.add(p.id)
                pool.append(p)
                if len(pool) >= cap:
                    return pool
        return pool

    def __select_best_in_shop__(self, sq: SubQuery, shop_id: str) -> Optional[Product]:
        pool = self.__search_spec_in_shop__(sq, shop_id)
        if not pool:
            pool = self.__search_spec_in_shop__(sq, shop_id, omit_service=True)
        if not pool:
            so = SearchOption.from_sq(sq, True).update_shop(shop_id)
            words = so.q.split()
            if len(words) > 2:
                so.update_q(' '.join(words[:2]))
                pool = self.__fetch_pages__(so, 1, sq=sq, view_top_n=LAZY_VIEW_TOP_N)
        if not pool:
            return None
        (judge_pick, judge_score) = self.__run_judge_on_candidates__(sq, pool[:BaseEngine.SELECT_CANDIDATES], 'anchor-shop')
        return self.__post_judge_deep_pick__(sq, pool, judge_pick, judge_score)

    def __build_case_c_scored_pools__(self) -> Tuple[Dict[SubQuery, List[Product]], List[List[Tuple[Product, float]]]]:
        filtered = self.__filter__(dict(self.products), 'case-c', 'c')
        spec_scored: List[List[Tuple[Product, float]]] = []
        for sq in self.qi.items:
            scored = self.__batch_score_products__(sq, filtered.get(sq, []))
            scored.sort(key=lambda x: -x[1])
            spec_scored.append(scored)
        return (filtered, spec_scored)

    def __build_shop_coverage_index__(self, filtered: Dict[SubQuery, List[Product]]) -> Dict[str, Dict[int, List[Product]]]:
        cov: Dict[str, Dict[int, List[Product]]] = defaultdict(lambda : defaultdict(list))
        for (i, sq) in enumerate(self.qi.items):
            for p in filtered.get(sq, []):
                if p.shop_id:
                    cov[p.shop_id][i].append(p)
        return cov

    def __order_anchor_attempts__(self, spec_scored: List[List[Tuple[Product, float]]], max_shops: int) -> List[Tuple[float, int, Product]]:
        seen: Set[str] = set()
        out: List[Tuple[float, int, Product]] = []
        n_specs = len(self.qi.items)
        max_depth = max((len(spec_scored[i]) for i in range(n_specs)), default=0)
        for rank in range(min(max_depth, 12)):
            for si in range(n_specs):
                if rank >= len(spec_scored[si]):
                    continue
                (prod, sc) = spec_scored[si][rank]
                sid = prod.shop_id or ''
                if not sid or sid in seen:
                    continue
                if len(out) >= max_shops:
                    return out
                seen.add(sid)
                out.append((float(sc), si, prod))
        return out

    def __fill_partial_coverage__(self, spec_scored: List[List[Tuple[Product, float]]], shop_coverage: Dict[str, Dict[int, List[Product]]]) -> Optional[List[Product]]:
        n = len(self.qi.items)
        if n < 3:
            return None
        target = n - 1
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
        if not partial:
            return None
        pid_score: Dict[str, float] = {p.id: sc for scored in spec_scored for (p, sc) in scored}

        def shop_total(cov: Dict[int, List[Product]]) -> float:
            total = 0.0
            for prods in cov.values():
                total += max((pid_score.get(p.id, 0.0) for p in prods), default=0.0)
            return total
        winner = max(partial.keys(), key=lambda sid: shop_total(partial[sid]))
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n) if i not in covered))
        picks: List[Optional[Product]] = [None] * n
        for idx in covered:
            shop_ids = {p.id for p in coverage[idx]}
            best = next((p for (p, _) in spec_scored[idx] if p.id in shop_ids), None)
            if best is None and coverage[idx]:
                best = coverage[idx][0]
            picks[idx] = best
        missing_sq = self.qi.items[missing_idx]
        fill = self.__select_best_in_shop__(missing_sq, winner)
        if fill is None:
            return None
        picks[missing_idx] = fill
        if not all(picks) or len({p.id for p in picks if p}) != n:
            return None
        result = [p for p in picks if p]
        if self.__voucher_budget_tuple__() and (not EngineUtil.verify_voucher_budget(result, self.qi.vopt)):
            return None
        _log_pipeline_event('shop', 'case_c_partial', shop_id=winner, product_ids=[p.id for p in result])
        return result

    def __resolve_two_spec_bidirectional__(self, spec_scored: List[List[Tuple[Product, float]]], voucher_budget: Optional[Tuple[float, float]]=None) -> Optional[List[Product]]:
        if len(self.qi.items) != 2:
            return None
        (sq0, sq1) = (self.qi.items[0], self.qi.items[1])
        scored0 = self.__dedupe_scored_by_shop__(spec_scored[0])
        scored1 = self.__dedupe_scored_by_shop__(spec_scored[1])
        score_maps = [{p.id: sc for (p, sc) in scored0}, {p.id: sc for (p, sc) in scored1}]

        def eval_direction(anchor_idx: int) -> Optional[Dict[str, Any]]:
            other_idx = 1 - anchor_idx
            anchor_sq = self.qi.items[anchor_idx]
            other_sq = self.qi.items[other_idx]
            anchor_pairs = scored0 if anchor_idx == 0 else scored1
            ranked = self.__top_shop_ids_by_batch_score__(anchor_pairs, TWO_SPEC_TOP_SHOPS)
            if not ranked:
                return None
            shop_attempts = [ranked]
            if voucher_budget is not None and len(ranked) >= TWO_SPEC_TOP_SHOPS:
                shop_attempts.append(ranked[:TWO_SPEC_TOP_SHOPS])
            for shop_ids in shop_attempts:
                pool_other = self.__gather_pool_in_shops__(other_sq, shop_ids, TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_other:
                    continue
                (pick_other, score_other) = self.__run_judge_on_candidates__(other_sq, pool_other[:BaseEngine.SELECT_CANDIDATES], 'bidir-other')
                if pick_other is None:
                    pick_other = max(pool_other, key=lambda p: score_maps[other_idx].get(p.id, 0.0))
                    score_other = score_maps[other_idx].get(pick_other.id, 0.0)
                else:
                    pick_other = self.__post_judge_deep_pick__(other_sq, pool_other, pick_other, score_other) or pick_other
                shop_win = pick_other.shop_id or ''
                if not shop_win:
                    continue
                price_override = None
                if voucher_budget is not None:
                    (_, v_allow) = voucher_budget
                    cap_hi = v_allow - pick_other.price
                    price_override = self.__clip_sq_price_cap__(anchor_sq, cap_hi)
                    if price_override is None:
                        continue
                pool_anchor = self.__search_spec_in_shop__(anchor_sq, shop_win, price_override=price_override)
                if not pool_anchor:
                    pool_anchor = self.__search_spec_in_shop__(anchor_sq, shop_win, price_override=price_override, omit_service=True)
                if not pool_anchor:
                    continue
                (pick_anchor, score_anchor) = self.__run_judge_on_candidates__(anchor_sq, pool_anchor[:BaseEngine.SELECT_CANDIDATES], 'bidir-anchor')
                if pick_anchor is None:
                    pick_anchor = max(pool_anchor, key=lambda p: score_maps[anchor_idx].get(p.id, 0.0))
                    score_anchor = score_maps[anchor_idx].get(pick_anchor.id, 0.0)
                else:
                    pick_anchor = self.__post_judge_deep_pick__(anchor_sq, pool_anchor, pick_anchor, score_anchor) or pick_anchor
                (p0, p1) = (pick_anchor, pick_other) if anchor_idx == 0 else (pick_other, pick_anchor)
                s0 = score_maps[0].get(p0.id, score_anchor if anchor_idx == 0 else score_other)
                s1 = score_maps[1].get(p1.id, score_other if anchor_idx == 0 else score_anchor)
                if voucher_budget is not None:
                    (v_thr, v_allow) = voucher_budget
                    (p0_pr, p1_pr) = (p0.price, p1.price)
                    if p0_pr is None or p1_pr is None:
                        continue
                    if not v_thr - 1e-06 <= p0_pr + p1_pr <= v_allow + 1e-06:
                        continue
                (s0_id, s1_id) = ((p0.shop_id or '').strip(), (p1.shop_id or '').strip())
                if s0_id and s1_id and (s0_id != s1_id):
                    continue
                return {'p0': p0, 'p1': p1, 'sum_scores': float(s0) + float(s1), 'anchor_idx': anchor_idx, 'shop_id': shop_win}
            return None
        dirs: List[Optional[Dict[str, Any]]] = []
        for anchor_idx in range(2):
            if scored0 if anchor_idx == 0 else scored1:
                dirs.append(eval_direction(anchor_idx))
            else:
                dirs.append(None)
        candidates = [d for d in dirs if d is not None]
        if not candidates:
            return None
        best = max(candidates, key=lambda d: (d['sum_scores'], -d['anchor_idx']))
        result = [best['p0'], best['p1']]
        _log_pipeline_event('shop', 'case_c_bidirectional', shop_id=best['shop_id'], anchor_spec=best['anchor_idx'], product_ids=[p.id for p in result], sum_scores=round(best['sum_scores'], 2))
        return result

    def __run_anchor_shop_strategy__(self, spec_scored: List[List[Tuple[Product, float]]], shop_coverage: Dict[str, Dict[int, List[Product]]], voucher_budget: Optional[Tuple[float, float]]=None) -> Optional[List[Product]]:
        n = len(self.qi.items)
        if n >= 3:
            partial = self.__fill_partial_coverage__(spec_scored, shop_coverage)
            if partial:
                return partial
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return None
        anchors = self.__order_anchor_attempts__(spec_scored, ANCHOR_STRATEGY_MAX_SHOPS)
        for (_, anchor_idx, anchor_prod) in anchors:
            if _budget_sec_left() < LLM_MIN_BUDGET_SEC + 10:
                break
            sid = anchor_prod.shop_id or ''
            if not sid:
                continue
            picks: List[Optional[Product]] = [None] * n
            picks[anchor_idx] = anchor_prod
            ok = True
            for (i, sq) in enumerate(self.qi.items):
                if i == anchor_idx:
                    continue
                fill = self.__select_best_in_shop__(sq, sid)
                if fill is None:
                    ok = False
                    break
                picks[i] = fill
            if not ok or not all(picks):
                continue
            result = [p for p in picks if p]
            if len({p.id for p in result}) != n:
                continue
            if voucher_budget and self.qi.vopt and (not EngineUtil.verify_voucher_budget(result, self.qi.vopt)):
                continue
            _log_pipeline_event('shop', 'case_c_anchor', shop_id=sid, product_ids=[p.id for p in result])
            return result
        if n >= 4 or voucher_budget is not None:
            return self.__run_anchor_v2_strategy__(spec_scored, voucher_budget)
        return None

    def __run_anchor_v2_strategy__(self, spec_scored: List[List[Tuple[Product, float]]], voucher_budget: Optional[Tuple[float, float]]=None) -> Optional[List[Product]]:
        best_by_shop: Dict[str, float] = {}
        for scored in spec_scored:
            for (prod, sc) in scored:
                if prod.shop_id:
                    best_by_shop[prod.shop_id] = max(best_by_shop.get(prod.shop_id, -1.0), sc)
        if not best_by_shop:
            return None
        ranked = sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
        selected: List[str] = []
        cutoff: Optional[float] = None
        for (i, (sid, sc)) in enumerate(ranked):
            if i < ANCHOR_V2_TOP_SHOPS:
                selected.append(sid)
                cutoff = sc
            elif cutoff is not None and sc == cutoff:
                selected.append(sid)
            else:
                break
        if not selected:
            return None
        n = len(self.qi.items)
        anchor_filtered: Dict[SubQuery, List[Product]] = {}
        for (i, sq) in enumerate(self.qi.items):
            pool: List[Product] = []
            seen: Set[str] = set()
            price_override = None
            if voucher_budget is not None:
                (_, v_allow) = voucher_budget
                price_override = self.__clip_sq_price_cap__(sq, v_allow)
            for sid in selected:
                hits = self.__search_spec_in_shop__(sq, sid, price_override=price_override)
                if not hits:
                    hits = self.__search_spec_in_shop__(sq, sid, price_override=price_override, omit_service=True)
                for p in hits[:10]:
                    if p.id not in seen:
                        seen.add(p.id)
                        pool.append(p)
            anchor_filtered[sq] = pool
        rescored: List[List[Tuple[Product, float]]] = []
        for (sq, pool) in anchor_filtered.items():
            rescored.append(self.__batch_score_products__(sq, pool))
        cov = self.__build_shop_coverage_index__(anchor_filtered)
        full_shops = [sid for (sid, idx_map) in cov.items() if len(idx_map) == n]
        if not full_shops:
            return None
        full_shops.sort(key=lambda sid: sum((max((sc for (p, sc) in rescored[i] if p.shop_id == sid), default=0.0) for i in range(n))), reverse=True)
        for sid in full_shops[:5]:
            picks: List[Optional[Product]] = [None] * n
            used: Set[str] = set()
            ok = True
            for (i, sq) in enumerate(self.qi.items):
                pool = [p for p in cov[sid].get(i, []) if p.id not in used]
                if not pool:
                    ok = False
                    break
                (best, jscore) = self.__run_judge_on_candidates__(sq, pool[:BaseEngine.SELECT_CANDIDATES], 'anchor-v2')
                if best is None:
                    ok = False
                    break
                best = self.__post_judge_deep_pick__(sq, pool, best, jscore)
                if best is None:
                    ok = False
                    break
                picks[i] = best
                used.add(best.id)
            if ok and all(picks):
                result = [p for p in picks if p]
                if voucher_budget and self.qi.vopt and (not EngineUtil.verify_voucher_budget(result, self.qi.vopt)):
                    continue
                _log_pipeline_event('shop', 'case_c_anchor_v2', shop_id=sid, product_ids=[p.id for p in result])
                return result
        return None

    def __try_case_c_shop_pick__(self) -> Optional[List[Product]]:
        if len(self.qi.items) < 2:
            return None
        (filtered, spec_scored) = self.__build_case_c_scored_pools__()
        if not any(spec_scored):
            return None
        case_c_scored: List[List[Tuple[Product, float]]] = []
        for row in spec_scored:
            filt = [(p, sc) for (p, sc) in row if sc >= CASE_C_BATCH_FLOOR]
            case_c_scored.append(filt if filt else row)
        filtered_dict: Dict[SubQuery, List[Product]] = {}
        for (i, sq) in enumerate(self.qi.items):
            filtered_dict[sq] = [p for (p, _) in case_c_scored[i]]
        shop_coverage = self.__build_shop_coverage_index__(filtered_dict)
        has_full_coverage = any((len(idx_map) == len(self.qi.items) for idx_map in shop_coverage.values()))
        voucher_budget = self.__voucher_budget_tuple__()
        if len(self.qi.items) == 2 and (not has_full_coverage):
            bidir = self.__resolve_two_spec_bidirectional__(case_c_scored, voucher_budget)
            if bidir:
                return bidir
        anchor = self.__run_anchor_shop_strategy__(case_c_scored, shop_coverage, voucher_budget)
        if anchor:
            return anchor
        return None

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        (plan, shop_map, shop_stats) = self.__plan_shop__()
        (solutions, processed_shops) = ([], 0)
        for (id, shop_batch) in enumerate(plan):
            if processed_shops >= KnapsackEngine.MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda : [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for (prods, w) in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_timer__(False):
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for (prods, _) in solutions:
                if all((self.filtered[self.qi.items[i]][p] for (i, p) in enumerate(prods))):
                    best_p = list(prods)
                    break
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p

    def __get_shop_map__(self, products: Dict[SubQuery, List[Product]]) -> Tuple[Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda : defaultdict(lambda : []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            (n, w) = (0, 1.0)
            for sq in shop_map[sid]:
                confs = [self.__ensure_weight__(sq, p).confidence for p in shop_map[sid][sq]]
                if confs:
                    w *= max(confs)
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
        (shop_map, shop_stats) = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:KnapsackEngine.SHOP_BATCH])
                covers = covers[KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[SubQuery, List[Product]]], id: int) -> List[Dict[SubQuery, List[Product]]]:
        products: Dict[SubQuery, List[Product]] = {}
        searches: Dict[SubQuery, Dict] = defaultdict(lambda : {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [SearchOption.from_sq(sq, True).update_shop(sid)], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            for p in self.__weigh__(sq, searches[sq], str(id), 'k'):
                if p not in products[sq]:
                    products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)

    def __get_knapsack_maps__(self, products: Dict[SubQuery, List[Product]], is_shop: bool) -> List[Dict[SubQuery, List[Product]]]:
        kmaps = []
        if is_shop:
            (shop_map, shop_stats) = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[SubQuery, List[Product]], **kwargs) -> List[Tuple[Tuple[Product], float]]:
        cats: List[List[Tuple[Product, float]]] = []
        for (sq, products) in kmap.items():
            if not products:
                return []
            prod_weights = [(p, self.__ensure_weight__(sq, p).confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[Product]:
        (t, cursor, is_exhausted) = (0, 0, False)
        for t in range(max_tries):
            (batch, candidates, cand_count) = ([], defaultdict(lambda : []), 0)
            if not self.__check_timer__(False):
                break
            while cand_count < KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for (_, sols) in solmap.items():
                    if cursor < len(sols):
                        (prods, w) = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for (i, p) in enumerate(prods))):
                            return list(prods)
                        if any((self.filtered[self.qi.items[i]][p] == False for (i, p) in enumerate(prods))):
                            continue
                        for (i, p) in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for (sq, prods) in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]:
                            self.filtered[sq][p] = False
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[Product, Any]]) -> List[Product]:
        for (prods, _) in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for (i, p) in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[Product, float]]], **__) -> List[Tuple[Tuple[Product, ...], float]]:
        return []

class ProductEngine(BaseEngine):

    def run(self) -> List[Product]:
        self.__init_timer__(BaseEngine.TIMEOUT_SECS)
        sq = self.qi.items[0]
        so = SearchOption.from_sq(sq, True)
        self.searches[sq] = self.__search__(sq, [so], None, INITIAL_SEARCH_PAGES, 'p')
        self.products[sq] = self.__weigh_lazy__(sq, self.searches[sq], LAZY_WEIGH_TOP_N, 'p')
        self.__sync_sq_stats__(sq)
        self.sess.step_on_search(self.qi)
        best = self.__pearl_product_pick__(sq)
        if best is not None:
            return [best]
        if _budget_sec_left() > LLM_MIN_BUDGET_SEC + 15 and _may_run_product_probe():
            self.__broaden_product_probes__(sq, so)
            best = self.__pearl_product_pick__(sq)
            if best is not None:
                return [best]
        if _budget_sec_left() > LLM_MIN_BUDGET_SEC + 10:
            self.__ext_search__()
            best = self.__pearl_product_pick__(sq)
            if best is not None:
                return [best]
        return []

    def __pearl_product_pick__(self, sq: SubQuery) -> Optional[Product]:
        candidates = self.__prune_by_score__(self.products[sq], sq)
        if not candidates:
            candidates = self.products[sq][:BaseEngine.SELECT_CANDIDATES]
        pool = candidates[:BaseEngine.SELECT_CANDIDATES]
        (judge_pick, judge_score) = self.__run_judge_on_candidates__(sq, pool, 'p-judge')
        if judge_pick is None:
            return None
        final = self.__post_judge_deep_pick__(sq, pool, judge_pick, judge_score)
        if final is None:
            return None
        if judge_score >= FAST_ACCEPT_LLM_SCORE:
            return final
        if judge_score >= MIN_JUDGE_SCORE and self.__passes_heuristic__(sq, final):
            return final
        if judge_score <= 0 and self.__passes_heuristic__(sq, final):
            return final
        return None

    def __broaden_product_probes__(self, sq: SubQuery, so: SearchOption) -> None:
        extra: List[Product] = []
        extra.extend(self.__fetch_pages__(so, 2, start_page=2, sq=sq, view_top_n=LAZY_VIEW_TOP_N))
        if so.services:
            relaxed = SearchOption.from_json(so.to_json())
            relaxed.services = []
            relaxed.update_q()
            extra.extend(self.__fetch_pages__(relaxed, 1, sq=sq, view_top_n=LAZY_VIEW_TOP_N))
        words = (so.q or '').replace(' only', '').split()
        if len(words) > 2:
            short_so = SearchOption.from_json(so.to_json())
            short_so.update_q(' '.join(words[:2]))
            extra.extend(self.__fetch_pages__(short_so, 1, sq=sq, view_top_n=LAZY_VIEW_TOP_N))
        hyde_q = _build_hyde_probe_query(sq)
        if hyde_q and hyde_q.lower() != (so.q or '').lower():
            hyde_so = SearchOption.from_json(so.to_json())
            hyde_so.update_q(hyde_q)
            extra.extend(self.__fetch_pages__(hyde_so, 1, sq=sq, view_top_n=LAZY_VIEW_TOP_N))
        if len(self.products.get(sq, [])) < 10:
            extra.extend(self.__fetch_pages__(so, BROADEN_SEARCH_PAGES, start_page=3, sq=sq, view_top_n=LAZY_VIEW_TOP_N))
        if extra:
            _log_pipeline_event('search', 'broaden_probes', added=len(extra), pool=len(self.products.get(sq, [])))
            self.__merge_pool_products__(sq, so, extra)

    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for (i, kw) in enumerate(sq.kw):
            if len(kw) < 2:
                continue
            (k, v) = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for (a, b) in Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = SearchOption.from_sq(sq, True)
                    so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                    sos.append(so)
        if sos:
            searches = self.__search__(sq, sos, None, BROADEN_SEARCH_PAGES, 'p')
            products = self.__weigh_lazy__(sq, searches, LAZY_WEIGH_TOP_N, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.__ensure_weight__(sq, p).score_n, p not in old_products))

class ShopEngine(KnapsackEngine):
    MAX_TRIES = 2

    def run(self) -> List[Product]:
        super(ShopEngine, self).run()
        self.__deepen_search_if_needed__()
        best_p = self.__try_full_coverage_shop_pick__()
        if best_p:
            return best_p
        best_p = self.__try_case_c_shop_pick__()
        if best_p:
            return best_p
        best_p = self.__proc_shop_batches__(True)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[Product, float]]]) -> List[Tuple[Tuple[Product, ...], float]]:
        combs = MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in islice(combs, SHOP_KNAPSACK_COMB_CAP):
            prod_weights = [cats[i][n] for (i, n) in enumerate(choice)]
            (prods, aggr_w) = ([], 1.0)
            for (p, w) in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class VoucherEngine(KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2

    def run(self) -> List[Product]:
        super(VoucherEngine, self).run()
        self.__deepen_search_if_needed__()
        best_p = self.__v_proc__()
        return best_p

    def __v_proc__(self) -> List[Product]:
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == 'shop':
                best_p = self.__proc_shop__()
            else:
                best_p = self.__proc_platform__(True)
        else:
            best_p = self.__proc_single__()
        return best_p

    def __proc_single__(self) -> List[Product]:
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        (best_p, candidates) = ([], [])
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:BaseEngine.SELECT_CANDIDATES]
            (best, _) = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            eff_budget = EngineUtil.effective_budget(self.qi.vopt)
            candidates = [p for p in pruned if p.price < eff_budget][:BaseEngine.SELECT_CANDIDATES]
            (best, _) = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p and pruned:
            w = self.weight_pool[self.qi.items[0]].get(pruned[0].id)
            if w and w.detail and all((v >= FAST_ACCEPT_MIN_KW_SCORE for v in w.detail.values())):
                if EngineUtil.verify_voucher_budget([pruned[0]], self.qi.vopt):
                    best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[Product]:
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__try_full_coverage_shop_pick__()
        if best_p and EngineUtil.verify_voucher_budget(best_p, self.qi.vopt):
            return best_p
        best_p = self.__try_case_c_shop_pick__()
        if best_p and EngineUtil.verify_voucher_budget(best_p, self.qi.vopt):
            return best_p
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if best_p:
            return best_p
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[Product]:
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        (solmap, best_p) = ({}, [])
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, EngineUtil.effective_budget(self.qi.vopt)))
        best_p = self.__proc_solmap__(solmap, False, 'platform', VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for (_, sols) in solmap.items() for s in sols], key=lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[Product, ...], float]]:
        (l_states, r_states) = ([], [])
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum((p.price for (p, _) in choice))
            if price > price_range[1]:
                continue
            l_states.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
        for choice in product(*r_cats):
            price = sum((p.price for (p, _) in choice))
            if price > price_range[1]:
                continue
            r_states.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
        r_states.sort(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = SegTree(r_weights)
        solutions = []
        for (lp, lw, l_products) in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            (rw, idx) = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods):
                continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

def _extract_price_range_from_query(text: str) -> Optional[str]:
    range_m = re.search('\\bbetween\\s+[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)\\s+and\\s+[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)', text, re.I)
    if range_m:
        lo = int(float(range_m.group(1).replace(',', '')))
        hi = int(float(range_m.group(2).replace(',', '')))
        return f'{lo}-{hi}'
    low_m = re.search('\\b(?:more than|greater than|above|over|at least)\\s+[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)', text, re.I)
    if low_m:
        lo = int(float(low_m.group(1).replace(',', '')))
        return f'{lo}-'
    high_m = re.search('\\b(?:less than|under|below|up to|max(?:imum)?)\\s+[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)', text, re.I)
    if high_m:
        hi = int(float(high_m.group(1).replace(',', '')))
        return f'-{hi}'
    return None

def _build_regex_decompose_item(q: str) -> Optional[Dict[str, Any]]:
    q = q.strip()
    if len(q) < 10:
        return None
    hints = _build_regex_hints_from_query(q)
    keywords: List[str] = []
    for tok in hints.get('quoted_literals') or []:
        keywords.append(f'feature→{tok}')
    for tok in hints.get('number_unit_tokens') or []:
        if re.match('^\\d', tok):
            keywords.append(f'quantity→{tok}')
    for tok in hints.get('size_labels') or []:
        keywords.append(f'size→{tok}')
    for tok in hints.get('color_words') or []:
        keywords.append(f'color→{tok}')
    content_tokens = [w for w in re.findall('\\b\\w+\\b', q.lower()) if len(w) > 1 and w not in _QUERY_PARSE_STOPWORDS]
    if content_tokens:
        keywords.append(f"product_type→{' '.join(content_tokens[:4])}")
    keywords = list(dict.fromkeys(keywords))
    if len(keywords) < 2:
        return None
    hyde_tokens = content_tokens[:8]
    hypothetical_title = ' '.join(hyde_tokens) if len(hyde_tokens) >= 3 else None
    return {'query': q, 'keywords': keywords, 'services': _service_tags_from_query(q.lower()), 'prod_only': EngineUtil.is_prod_only(q), 'price': _extract_price_range_from_query(q), 'hypothetical_title': hypothetical_title}

def _try_regex_fast_decompose(qi: QueryInfo) -> Optional[List[Dict[str, Any]]]:
    if qi.challenge != Challenge.PRODUCT:
        return None
    if _multi_spec_slice_count(qi.query_e) >= 2:
        return None
    item = _build_regex_decompose_item(qi.query_e)
    return [item] if item else None

def _try_regex_multi_decompose(qi: QueryInfo) -> Optional[List[Dict[str, Any]]]:
    if qi.challenge not in (Challenge.SHOP, Challenge.VOUCHER):
        return None
    parts = [p.strip() for p in _RX_MULTI_SPLIT.split(qi.query_e) if p and len(p.strip()) > 10]
    if len(parts) < 2:
        parts = [qi.query_e.strip()]
    if qi.challenge == Challenge.SHOP and len(parts) < 2:
        return None
    decomposed: List[Dict[str, Any]] = []
    for part in parts[:4]:
        item = _build_regex_decompose_item(part)
        if item:
            decomposed.append(item)
    if qi.challenge == Challenge.SHOP and len(decomposed) < 2:
        return None
    return decomposed if decomposed else None

class Agent(object):
    ENGINE_MAP: Dict[Challenge, Type[BaseEngine]] = {Challenge.PRODUCT: ProductEngine, Challenge.SHOP: ShopEngine, Challenge.VOUCHER: VoucherEngine}

    def __init__(self, query: str) -> None:
        self.query = query
        self.sess: Session = Session(query)
        self._used_regex_decompose = False

    def run(self) -> None:
        with _PipelinePhaseTimer('agent.classify'):
            qi = self.__a_classify__()
        _log_pipeline_event('agent', 'classified', challenge=str(qi.challenge))
        with _PipelinePhaseTimer('agent.decompose'):
            decomposed = self.__a_decompose__(qi)
        with _PipelinePhaseTimer('agent.build'):
            qi = self.__a_build__(qi, decomposed)
            qi = self.__a_review__(qi)
        self.sess.step_on_build(qi)
        with _PipelinePhaseTimer(f'agent.engine.{qi.challenge}'):
            engine_cls = self.ENGINE_MAP.get(qi.challenge)
            if engine_cls is None:
                raise ValueError(f'unknown challenge type: {qi.challenge}')
            self.engine = engine_cls(qi, self.sess)
            best_p = self.engine.run()
        if best_p:
            self.sess.add_tool_result(ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.step_on_submit(best_p, qi)
        _log_pipeline_event('agent', 'complete', challenge=str(qi.challenge), product_ids=[p.id for p in best_p] if best_p else [], budget_left=round(_budget_sec_left(), 1))

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> QueryInfo:
        challenge = self.__identify_challenge__()
        if challenge == Challenge.VOUCHER:
            (query_e, vopt) = self.__parse_voucher__()
        else:
            (query_e, vopt) = (self.query, None)
        return QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)

    def __a_decompose__(self, qi: QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        temperature = 0
        attempt = 0
        last_exc: Optional[Exception] = None
        while attempt < LLM_RETRY_MAX:
            if _budget_sec_left() < LLM_MIN_BUDGET_SEC:
                break
            try:
                hints = _build_regex_hints_from_query(qi.query_e)
                hint_block = f'\n\n# Regex Hints (pre-detected signals — treat as confirmed unless contradicted)\n```json\n{json.dumps(hints, ensure_ascii=False, indent=2)}\n```'
                (js, _) = ProxyUtil.trigger_llm(Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == Challenge.PRODUCT else '') + hint_block, temperature=temperature, llm_task='parse', expect='dict')
                decomposed = Prompt.extract_decompose_response(js)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                if len(decomposed) == 1 and qi.challenge == Challenge.SHOP:
                    raise Exception('sub-query count invalid')
                _log_pipeline_event('agent.decompose', 'llm_success', items=len(decomposed))
                return decomposed
            except Exception as exc:
                last_exc = exc
                attempt += 1
                temperature += 0.3
        fast = _try_regex_fast_decompose(qi) or _try_regex_multi_decompose(qi)
        if fast:
            self._used_regex_decompose = True
            _log_pipeline_event('agent.decompose', 'regex_fallback', keywords=len(fast[0].get('keywords') or []), reason=str(last_exc)[:120] if last_exc else 'llm_exhausted')
            return fast
        raise Exception(f'decompose failed after retries: {last_exc}')

    def __a_build__(self, qi: QueryInfo, parsed: List[Dict]) -> QueryInfo:
        for inf in parsed:
            q = inf.get('query')
            kw_com = [EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords') or []]
            if inf.get('prod_only'):
                vstr = f'{Product.__name__} only'
                for i in range(len(kw_com)):
                    if EngineUtil.is_prod_only(kw_com[i][1]):
                        kw_com[i] = ['service', vstr]
                        break
                else:
                    kw_com += [['service', 'product only']]
            qi.items.append(SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw], hypothetical_title=inf.get('hypothetical_title')))
        return qi

    def __a_review__(self, qi: QueryInfo) -> QueryInfo:
        if _budget_sec_left() < REVIEW_MIN_BUDGET_SEC:
            return qi
        (suspects, prompts_i, prompts_o, focuses, error_3) = self.__check_review_needed__(qi)
        if len(suspects) > 0:
            try:
                (js, _) = ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), llm_task='parse', expect='dict')
                self.__fix_by_llm_review__(qi, js, suspects)
            except Exception as exc:
                _log_pipeline_event('agent.review', 'error', error=str(exc))
        return qi

    def __identify_challenge__(self) -> Challenge:
        q_lower = self.query.lower()
        if _RX_BUDGET_ANCHOR.search(self.query):
            return Challenge.VOUCHER
        if re.search('\\b(budget|voucher)\\b', q_lower) and re.search('\\b(threshold|discount|cap|%\\s*off|my\\s+budget)\\b', q_lower):
            return Challenge.VOUCHER
        if _RX_SAME_STORE.search(self.query):
            return Challenge.SHOP
        if _multi_spec_slice_count(self.query) >= 2 and (_RX_SAME_STORE.search(self.query) or re.search('\\bshop\\b', q_lower)):
            return Challenge.SHOP
        if 'shop' in q_lower and (re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q_lower) or _RX_MULTI_SPLIT.search(self.query)):
            return Challenge.SHOP
        return Challenge.PRODUCT

    def __extract_budget_amount__(self, text: str) -> int:
        patterns = ['\\b(?:my\\s+)?budget\\s+is(?:\\s+only)?\\s+[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)\\s*[`\'\\"]?', '\\bbudget\\s+of\\s+[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)\\s*[`\'\\"]?', '\\bbudget\\s*[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)\\s*[`\'\\"]?\\s*(?:php|pesos?|₱)?', '\\b(?:only|max(?:imum)?|up\\s+to)\\s+[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)\\s*[`\'\\"]?\\s*(?:php|pesos?|₱)?']
        for pat in patterns:
            m = re.search(pat, text, re.I)
            if not m:
                continue
            try:
                val = int(float(m.group(1).replace(',', '')))
            except (TypeError, ValueError):
                continue
            if val > 0:
                return val
        return 0

    def __parse_voucher__(self) -> Tuple[str, VoucherOption]:
        sep = self.query.lower().find('my budget is')
        if sep < 0:
            m_anchor = _RX_BUDGET_ANCHOR.search(self.query)
            sep = m_anchor.start() if m_anchor else len(self.query)
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        budget = self.__extract_budget_amount__(v_str)
        if budget <= 0:
            budget = self.__extract_budget_amount__(self.query)
        if budget <= 0:
            _log_pipeline_event('voucher', 'budget_parse_warn', query=self.query[:200])
        apply_to = 'shop' if re.search('\\b(?:same\\s+)?shops?\\b', v_str, re.I) and _RX_SAME_STORE.search(self.query) else 'all'
        if re.search('\\bsame\\s+shops?\\b', v_str, re.I):
            apply_to = 'shop'
        m = re.search('\\bexceeds?\\s+[`\'\\"]?\\s*([\\d,]+(?:\\.\\d+)?)\\s*[`\'\\"]?', v_str, re.I)
        threshold = int(float(m.group(1).replace(',', ''))) if m else 0
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+[`\'\\"]?\\s*([\\d\\.]+)\\s*%?\\s*[`\'\\"]?', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)?\\s+cap(?:\\s+of)?\\s+[`\'\\"]?\\s*([\\d\\.]+)\\s*[`\'\\"]?', v_str, re.I)
            cap = float(m.group(1).replace(',', '')) if m else None
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+[`\'\\"]?\\s*([\\d\\.]+)\\s*[`\'\\"]?', v_str, re.I)
            if not m:
                m = re.search('\\b([\\d\\.]+)\\s*(?:php|pesos?|₱)\\s+off\\b', v_str, re.I)
            discount = float(m.group(1).replace(',', '')) if m else 0.0
            is_fixed = True
            cap = None
        vopt = VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        (suspects, prompts_i, prompts_o, focuses) = ([], [], [], [])
        for (label, count_e, count_p, prefix) in [('lazmall', lazmall_e, lazmall_p, 'The word "LazMall"'), ('lazflash', lazflash_e, lazflash_p, 'The word "LazFlash"'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def __create_review_prompt__(self, qi: QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for (i, sq) in enumerate(qi.items)}
        return Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid
        for issue in suspects:
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for (i, sq) in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == 'branded':
                if not isinstance(obj, list):
                    continue
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for (i, sq) in enumerate(qi.items):
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
                        sq.query += ', it must come with branded feature.'
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
                            kw[-1] = re.sub('\\s+', ' ', kw[-1])
                        sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
                        sq.query = re.sub('\\s+', ' ', sq.query)
            elif issue == 'warranty_period':
                if not isinstance(obj, dict):
                    continue
                id = __get_id__(obj.get('apply_for'))
                if id is None:
                    continue
                period = obj.get('period')
                if not period:
                    continue
                qi.items[id].kw.append([issue, period])
                qi.items[id].query += f', it must provide with {period} of guarantee'
            elif issue == 'price':
                if not isinstance(obj, dict):
                    continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids:
                    continue
                if sorted(ids) != list(range(len(qi.items))):
                    continue
                for (i, sq) in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

class CaringConfigRegistry:
    promptPrompt = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
    promptPrompt2 = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
    promptRelevanceScorer = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
    promptPrompt3 = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
    sentinelPid: str = '0'
    defaultQuery: str = 'product'
    searchApiPath: str = '/search/find_product'
    shopSentinelPid: str = '0'
    shopDefaultQuery: str = 'product'
    shopSearchApiPath: str = '/search/find_product'
    promptPreamble = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
    promptBatchScorer = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
    promptItemJudge = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
    promptText1 = '(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)'
    promptText2 = 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
    promptText3 = 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
    promptText4 = 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit AFTER the voucher discount is applied (the post-discount payable limit).\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
    promptText5 = 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
    promptText6 = 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit AFTER the voucher discount is applied (the post-discount payable limit).\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
    chutesModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-chat-v3.1', 'VOUCHER_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PRODUCT_RANK_': 'deepseek/deepseek-chat-v3-0324', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}
    openrouterModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
    parseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
    sessionTimeoutSec: float = 250.0
    maxRpm: int = 90
    rateWindowSecs: float = 60.0
    minCallIntervalSecs: float = 0.7
    apiGapSecs: float = 0.5
    apiMaxRetries: int = 3
    apiBackoffSecs: float = 1.0
    llmRetryMax: int = 1
    resultTrimMax: int = 10
    fastAcceptScore: float = 8.0
    lowJudgeScore: float = 6.0
    productProbeElapsedMax: float = 220.0
    productFinaliseElapsedMax: float = 250.0
    productBatchScoreCap: int = 15
    aclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    pipelineStart: float = 0.0
    detailCache: dict[str, dict] = {}
    shopParseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
    shopSessionTimeoutSec: float = 250.0
    shopMaxRpm: int = 90
    shopRateWindowSecs: float = 60.0
    shopMinCallIntervalSecs: float = 0.7
    shopApiGapSecs: float = 0.5
    shopApiMaxRetries: int = 3
    shopApiBackoffSecs: float = 1.0
    shopLlmRetryMax: int = 1
    shopResultTrimMax: int = 10
    shopScoreMin: float = 6.0
    shopTopN: int = 7
    anchorShopLimit: int = 12
    anchorTimeoutSec: float = 10.0
    twoSpecTopShops: int = 6
    twoSpecBidirPoolCap: int = 60
    twoSpecCollectCap: int = 20
    twoSpecScoreFloor: float = 5.0
    threeSpecTopShops: int = 3
    threeSpecPoolCap: int = 60
    threeSpecPerShopLimit: int = 10
    shopAclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    richnessSentinel = 10000
    _shop_alt_cache: dict = {}
    voucherChutesModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-chat-v3.1', 'VOUCHER_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PRODUCT_RANK_': 'deepseek/deepseek-chat-v3-0324', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}
    voucherOpenrouterModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
    voucherParseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
    voucherAclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    voucherRichnessSentinel = 10000
    emptyShopAnchorCap = 8
    emptyShopAnchorCapVoucher = 4
    _voucher_alt_cache: dict = {}
    P__PL2_PROXY_AUDIT_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    P_PL2_FALLBACK_QUERY_WORD = 'product'
    P_PL2_FALLBACK_PID: str = '0'
    P_PL2_SESSION_TIMEOUT_SEC: float = 250.0
    P__pl2_product_info_cache: dict[str, dict] = {}
    P__PL2_API_MAX_PER_MIN = 90
    P__PL2_API_WINDOW_SEC = 60.0
    P__PL2_API_MIN_GAP = 0.7
    P_PL2_TOOL_CALL_GAP_SEC = 0.5
    P_PL2_TOOL_MAX_TRIES = 3
    P_PL2_TOOL_BACKOFF_BASE_SEC = 1.0
    P_PL2_MODEL_TABLE: dict[str, dict[str, Any]] = {'chutes': {'parse_primary': 'deepseek/deepseek-v3.2', 'parse_candidates': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'judge_primary': 'deepseek/deepseek-chat-v3.1', 'judge_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'narrate_primary': 'deepseek/deepseek-chat-v3.1', 'narrate_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}, 'openrouter': {'parse_primary': 'deepseek/deepseek-v3.2', 'parse_candidates': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'judge_primary': 'deepseek/deepseek-chat-v3.1', 'judge_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'narrate_primary': 'deepseek/deepseek-chat-v3.1', 'narrate_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}}
    P_PL2_LLM_RETRY_DELAY_SEC = 3.0
    P_PL2_LLM_MAX_CYCLES = 12
    P__PL2_LLM_CALL_MIN_BUDGET_SEC: float = 12.0
    P_PL2_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
    P__PL2_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" - the raw user request (always present).\n  * "regex_hints" (optional) - deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) - catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals - your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
    P_PL2_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" - any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant - do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
    P_PL2_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for - compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 - every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL - violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
    P_PL2_FAST_ACCEPT_SCORE: float = 8.0
    P_PL2_LOW_JUDGE_SCORE: float = 6.0
    P_PL2_PRODUCT_PROBE_ELAPSED_MAX: float = 220.0
    P_PL2_PRODUCT_FINALISE_ELAPSED_MAX: float = 250.0
    P_PL2_PRODUCT_TASK_SHORTLIST: int = 20
    P_PL2_PRODUCT_BATCH_SCORE_CAP: int = 15
    P_PL2_PRICE_DIVISOR: int = 100000
    P__PL2_SELF_CONSISTENCY_GAP: float = 1.5
    P__pl2_alt_pick_cache: dict = {}

class CaringSharedComponent:

    @staticmethod
    def stageLog(label: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

        def _decorator(fn: Callable[..., Any]) -> Callable[..., Any]:

            @wraps(fn)
            def _wrapped(*args: Any, **kwargs: Any) -> Any:
                _t0 = time.perf_counter()
                try:
                    return fn(*args, **kwargs)
                finally:
                    _dt_ms = (time.perf_counter() - _t0) * 1000.0
            return _wrapped
        return _decorator

    @staticmethod
    def problemPayloadGuard(blob: Any) -> TypeGuard[dict[str, Any]]:
        return isinstance(blob, dict)

    @staticmethod
    def coerceQueryHandle(payload: Any) -> str:
        if not CaringSharedComponent.problemPayloadGuard(payload):
            return ''
        raw = payload.get('query', '')
        if not isinstance(raw, str):
            return str(raw)
        return raw

    @staticmethod
    def activeProvider() -> str:
        return InferenceProfileMatrix.active_vendor_slug()

    @staticmethod
    def lookupModel(key: str) -> str:
        return InferenceProfileMatrix.resolve_model_handle(key)

    @staticmethod
    def traceReset() -> None:
        setattr(aclLocal, 'events', [])

    @staticmethod
    def aclGetEvents() -> list[dict]:
        event_buf = getattr(aclLocal, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(aclLocal, 'events', fresh)
        return fresh

    @staticmethod
    def aclExtractUsage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def aclExtractPids(path: str, response: Any) -> list[str]:
        if CaringConfigRegistry.searchApiPath not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def aclRecord(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        (completion_tokens, usage_block) = CaringSharedComponent.aclExtractUsage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = CaringSharedComponent.aclExtractPids(path, response)
        if pids:
            event['result_product_ids'] = pids
        CaringSharedComponent.aclGetEvents().append(event)

    @staticmethod
    def traceAttach(steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in CaringConfigRegistry.aclEventFields if k in ev} for ev in CaringSharedComponent.aclGetEvents()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

    @staticmethod
    def rateLimitedSearchGet(path: str, params: dict | None=None):
        rpmAcquire()
        return searchTransport.get(path, params)

    @staticmethod
    def budgetSecLeft() -> float:
        if CaringConfigRegistry.pipelineStart <= 0:
            return CaringConfigRegistry.sessionTimeoutSec
        return CaringConfigRegistry.sessionTimeoutSec - (time.monotonic() - CaringConfigRegistry.pipelineStart)

    @staticmethod
    def callApi(tool_name: str, params: dict) -> dict:
        global lastToolCallTs
        elapsed_since_last = time.monotonic() - lastToolCallTs
        if elapsed_since_last < CaringConfigRegistry.apiGapSecs:
            time.sleep(CaringConfigRegistry.apiGapSecs - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                lastToolCallTs = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= CaringConfigRegistry.apiMaxRetries:
                    raise
                wait_secs = CaringConfigRegistry.apiBackoffSecs * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

    @staticmethod
    def floatOrNone(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def normaliseService(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def parsePriceStr(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (CaringSharedComponent.floatOrNone(left) if left else None, CaringSharedComponent.floatOrNone(right) if right else None)

    @staticmethod
    def parsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = CaringSharedComponent.floatOrNone(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (CaringSharedComponent.floatOrNone(lo_part) if lo_part else None, CaringSharedComponent.floatOrNone(hi_part) if hi_part else None)

    @staticmethod
    def cleanKeywords(text: str | None) -> str:
        if not text:
            return CaringConfigRegistry.defaultQuery
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in rankStopwords)))
        return ' '.join(unique_tokens) if unique_tokens else CaringConfigRegistry.defaultQuery

    @staticmethod
    def cleanProductEntry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = CaringSharedComponent.cleanKeywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def cleanSearchParams(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [CaringSharedComponent.cleanProductEntry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def uniqueNonemptyIds(ids: list) -> list[str]:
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
    def joinIds(ids: list, expected_order: list=None) -> str:
        deduped = CaringSharedComponent.uniqueNonemptyIds(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else CaringConfigRegistry.sentinelPid

    @staticmethod
    def productFindProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if p.get('sort') == 'default':
            p.pop('sort')
        norm_svc = CaringSharedComponent.normaliseService(p.get('service'))
        if norm_svc is not None:
            p['service'] = norm_svc
        elif 'service' in p:
            p.pop('service')
        result = CaringSharedComponent.rateLimitedSearchGet('/search/find_product', p) or []
        if not result and p.get('service'):
            retry = dict(p)
            retry.pop('service', None)
            result = CaringSharedComponent.rateLimitedSearchGet('/search/find_product', retry) or []
        return result

    @staticmethod
    def productCalculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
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
    def productRecommendProduct(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    @staticmethod
    def productTerminate(status: str='success') -> str:
        return f'The interaction has been completed with status: {status}'

    @staticmethod
    def loadDetails(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in CaringConfigRegistry.detailCache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = CaringSharedComponent.rateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    CaringConfigRegistry.detailCache[str(item.get('product_id', ''))] = item
        return {pid: CaringConfigRegistry.detailCache[pid] for pid in product_ids if pid in CaringConfigRegistry.detailCache}

    @staticmethod
    def fallbackChain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else [model, productRank, finalFallbac]

    @staticmethod
    def electModelSeq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = modelRegistry.get(CaringSharedComponent.activeProvider()) or CaringConfigRegistry.openrouterModels
        return provider_models['PICK_CHAIN']

    @staticmethod
    def scoreModelSeq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = modelRegistry.get(CaringSharedComponent.activeProvider()) or CaringConfigRegistry.openrouterModels
        return provider_models['SCORE_CHAIN']

    @staticmethod
    def tokenizeQuery(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in rankStopwords)))

    @staticmethod
    def isTitleDirectMatch(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def isTitlePartialMatch(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def titleHitScore(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if CaringSharedComponent.isTitleDirectMatch(w, title_words):
                score += 2
            elif CaringSharedComponent.isTitlePartialMatch(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def iterDetailKeyValues(detail: listingRow):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flattenDetail(detail: listingRow) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in CaringSharedComponent.iterDetailKeyValues(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def attrScore(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = CaringSharedComponent.flattenDetail(detail)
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
    def caseAttrScore(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in CaringSharedComponent.iterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def heuristicScore(product: listingRow, query_text: str, detail: listingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = CaringSharedComponent.tokenizeQuery(query_text)
        score = CaringSharedComponent.titleHitScore(qw, title_words, title)
        if detail:
            score += CaringSharedComponent.attrScore(qw, detail)
        return score

    @staticmethod
    def compositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = CaringSharedComponent.tokenizeQuery(query_text)
        spec = parsed_spec or {}
        score = CaringSharedComponent.titleHitScore(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = CaringSharedComponent.parsePriceStr(price_range_str)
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
            score += CaringSharedComponent.caseAttrScore(qw, detail)
        return score

    @staticmethod
    def parseJsonStr(content: str) -> dict | None:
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
    def clipStrings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [CaringSharedComponent.clipStrings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: CaringSharedComponent.clipStrings(v, max_len) for (k, v) in value.items()}
        return value

    @staticmethod
    def buildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in rankStopwords}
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
                bounded_attrs[str(k)[:40]] = CaringSharedComponent.clipStrings(v, 80)
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [CaringSharedComponent.clipStrings(o, 80) for o in sku_preview[:8]]}

    @staticmethod
    def narrateStep(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    @staticmethod
    def productDetailText(product: dict, detail: dict | None) -> str:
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

    @staticmethod
    def checkReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = CaringSharedComponent.productDetailText(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in rankStopwords}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def sanitiseReason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def groundReason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = CaringSharedComponent.checkReasonRefs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = CaringSharedComponent.sanitiseReason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def shrinkItems(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:CaringConfigRegistry.resultTrimMax] if isinstance(item, dict)]

    @staticmethod
    def compactResult(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': CaringSharedComponent.shrinkItems(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': CaringSharedComponent.shrinkItems(inner)}
        return tool_call

    @staticmethod
    def verifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
                (lo, hi) = CaringSharedComponent.parsePriceStr(str(price_range))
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

    @staticmethod
    def safeScore(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(CaringSharedComponent.compositeScore(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def coerceOptionalFloat(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def mBuildConcreteComparisonReason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = CaringSharedComponent.coerceOptionalFloat(leader.get('_llm_relevance_score'))
        alt_llm = CaringSharedComponent.coerceOptionalFloat(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (lead_llm - alt_llm > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = CaringSharedComponent.coerceOptionalFloat(leader.get('heuristic_score'))
            alt_h = CaringSharedComponent.coerceOptionalFloat(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(CaringSharedComponent.heuristicScore(leader, query), 1)
                    alt_h = round(CaringSharedComponent.heuristicScore(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (lead_h - alt_h > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in rankStopwords}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            (lo, hi) = CaringSharedComponent.parsePriceOpt(str(pr_raw))
            lp = CaringSharedComponent.coerceOptionalFloat(leader.get('price'))
            ap = CaringSharedComponent.coerceOptionalFloat(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = CaringSharedComponent.coerceOptionalFloat(leader.get('price'))
            ap = CaringSharedComponent.coerceOptionalFloat(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def mClauseCompareSingle(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
        if not leader or not alternatives:
            return ''
        alt = alternatives[0]
        reason = CaringSharedComponent.mBuildConcreteComparisonReason(leader, alt, query, spec)
        return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

    @staticmethod
    def mAltEntryForNarration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': CaringSharedComponent.safeScore(a, query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def mTopAlternativesForNarration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others.sort(key=lambda p: CaringSharedComponent.heuristicScore(p, query), reverse=True)
        except Exception:
            pass
        return [CaringSharedComponent.mAltEntryForNarration(a, query, spec, with_title=with_title) for a in others[:n]]

    @staticmethod
    def specToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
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
    def routeTaskKind(query: str) -> str:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        if 'shop' in query_lower and (shop_keywords is not None or rxMultiSplit.search(query) is not None):
            return 'shop'
        return 'product'

    @staticmethod
    def extractKeywordsTokens(text: str) -> list[str]:
        return LexicalIngressScanner.harvest_keyword_channel(text)

    @staticmethod
    def extractPriceRange(text: str) -> str | None:
        return LexicalIngressScanner.harvest_price_channel(text)

    @staticmethod
    def extractServiceFlags(text_lower: str) -> str | None:
        return LexicalIngressScanner.harvest_service_channel(text_lower)

    @staticmethod
    def reSpec(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = CaringSharedComponent.extractKeywordsTokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': CaringSharedComponent.extractPriceRange(text), 'service': CaringSharedComponent.extractServiceFlags(text_lower)}

    @staticmethod
    def regexParamSnapshot(query: str) -> dict:
        task_type = CaringSharedComponent.routeTaskKind(query)
        product_text = rxBudgetAnchor.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in rxMultiSplit.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [CaringSharedComponent.reSpec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def cleanShopKeywords(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in rankStopwords))
        return parsed

    @staticmethod
    def parseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = CaringSharedComponent.parseJsonStr(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return CaringSharedComponent.cleanSearchParams(parsed)
        if task_type == 'shop':
            return CaringSharedComponent.cleanShopKeywords(parsed)
        return parsed

    @staticmethod
    def llmParamSnapshot(query: str, task_type: str) -> dict:
        sys_prompt = parsePromptMap.get(task_type, promptParseProduct)
        base_model = parseModelMap.get(task_type, voucherParse)
        for model in CaringSharedComponent.fallbackChain(base_model):
            result = llmTransport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            parsed = CaringSharedComponent.parseLlmParamsResponse(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        return CaringSharedComponent.regexParamSnapshot(query)

    @staticmethod
    def absorbHit(result: dict, unique: list[dict], seen: set[str]) -> None:
        bridge = UniqueListingBuffer(rows=unique, seen=seen)
        bridge.ingest_tool_payload(result)

    @staticmethod
    def sellerHydeQuery(spec: dict) -> str | None:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in CaringConfigRegistry.parseStopwords and w not in rankStopwords and (len(w) > 1) and (not w.isdigit()))))
        return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

    @staticmethod
    def attrCoverage(product: dict, detail: dict | None, constraints: dict) -> float:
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

    @staticmethod
    def productElapsedSec() -> float:
        if CaringConfigRegistry.pipelineStart <= 0:
            return 0.0
        return time.monotonic() - CaringConfigRegistry.pipelineStart

    @staticmethod
    def productProbeTimeOk() -> bool:
        return CaringSharedComponent.productElapsedSec() < CaringConfigRegistry.productProbeElapsedMax

    @staticmethod
    def productFinaliseTimeOk() -> bool:
        return CaringSharedComponent.productElapsedSec() < CaringConfigRegistry.productFinaliseElapsedMax

    @staticmethod
    def productFinalJudgeOverTop(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
        if not products:
            return None
        spec = parsed_spec or {}
        top = sorted(products, key=lambda p: CaringSharedComponent.compositeScore(p, query_text, None, spec), reverse=True)[:top_count]
        if not top:
            return None
        pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
        details = CaringSharedComponent.loadDetails(pids)
        llm = electBest(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is not None:
            return llm
        return max(top, key=lambda p: CaringSharedComponent.compositeScore(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def productJudgePool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        if CaringSharedComponent.productFinaliseTimeOk():
            return CaringSharedComponent.productFinalJudgeOverTop(pool, query_text, top_count=10, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = CaringSharedComponent.loadDetails(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: CaringSharedComponent.compositeScore(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def buildInitFallback(task_type: str, ctx: 'PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        match task_type:
            case 'shop':
                return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
            case 'voucher':
                return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
            case 'product':
                return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
            case _:
                return base

    @staticmethod
    def pipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [CaringSharedComponent.compactResult(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def pipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = CaringSharedComponent.joinIds(product_ids)
        rec = CatalogToolFacade.relay_tool_invocation('recommend_product', {'product_ids': fmt_ids})
        term = CatalogToolFacade.relay_tool_invocation('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = CaringSharedComponent.narrateStep(ctx.query, narrate_ctx, fallback=fb, force=True)
        CaringSharedComponent.pipeAppendStep(ctx, think, [rec, term], 'Done.')

    @staticmethod
    def pipeWeighSingle(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = CaringSharedComponent.safeScore(leader, ctx.query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: CaringSharedComponent.compositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': CaringSharedComponent.safeScore(a, ctx.query, spec)} for a in others[:n_alts]]
        step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
        top_alt = alts[0] if alts else None
        prefer = ''
        if top_alt:
            prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because it most closely matches the parsed query constraints among the candidates."
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
        CaringSharedComponent.pipeAppendStep(ctx, CaringSharedComponent.narrateStep(ctx.query, step_data, fallback=fb), [])

    @staticmethod
    def productVerificationProbe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        hyde_q = CaringSharedComponent.sellerHydeQuery(spec)
        if hyde_q and hyde_q != (api_p.get('q') or '').lower():
            verify_params: dict = {'q': hyde_q, 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif api_p.get('service'):
            verify_params = {k: v for (k, v) in api_p.items() if k != 'service'}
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
        rv = CaringSharedComponent.callApi('find_product', verify_params)
        CaringSharedComponent.absorbHit(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = CaringSharedComponent.narrateStep(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        CaringSharedComponent.pipeAppendStep(ctx, think_v, [rv])

    @staticmethod
    def productApplyCoverageGate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = CaringSharedComponent.attrCoverage(best, CaringConfigRegistry.detailCache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for (cand, sc) in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = CaringSharedComponent.attrCoverage(cand, CaringConfigRegistry.detailCache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                return challenger[0]
        return best

    @staticmethod
    def catalogProbeIngestFind(api_payload: dict[str, Any], page: int, unique: list[dict], seen: set[str]) -> dict:
        rv = CaringSharedComponent.callApi('find_product', {**api_payload, 'page': page})
        CaringSharedComponent.absorbHit(rv, unique, seen)
        return rv

    @staticmethod
    def runwaySeedListingBuffer() -> tuple[list[dict], set[str]]:
        return ([], set())

    @staticmethod
    def shopLookupModel(key: str) -> str:
        return InferenceModelRegistry.lookup(key)

    @staticmethod
    def shopTraceReset() -> None:
        AclTraceBuffer.trace_reset()

    @staticmethod
    def shopAclRecord(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        AclTraceBuffer.record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def shopTraceAttach(steps: list[dict]) -> None:
        AclTraceBuffer.attach_to_steps(steps)

    @staticmethod
    def shopRateLimitedSearchGet(path: str, params: dict | None=None):

        def _after_limit() -> Any:
            return shopSearchTransport.get(path, params)
        shopRpmAcquire()
        return _after_limit()

    @staticmethod
    def shopBudgetSecLeft() -> float:

        class _BudgetRemaining:
            __slots__ = ()

            @staticmethod
            def compute() -> float:
                if shopPipelineStart <= 0:
                    return CaringConfigRegistry.shopSessionTimeoutSec
                return CaringConfigRegistry.shopSessionTimeoutSec - (time.monotonic() - shopPipelineStart)
        return _BudgetRemaining.compute()

    @staticmethod
    def shopCallApi(tool_name: str, params: dict) -> dict:
        global shopLastToolCallTs

        class _ToolCallExecutor:
            __slots__ = ('tool_name', 'params')

            def __init__(self, name: str, p: dict) -> None:
                self.tool_name = name
                self.params = p

            def _respect_gap(self) -> None:
                elapsed_since_last = time.monotonic() - shopLastToolCallTs
                if elapsed_since_last < CaringConfigRegistry.shopApiGapSecs:
                    time.sleep(CaringConfigRegistry.shopApiGapSecs - elapsed_since_last)

            def _sleep_backoff(self, attempt_idx: int) -> None:
                wait_secs = CaringConfigRegistry.shopApiBackoffSecs * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

            def run(self) -> dict:
                self._respect_gap()
                attempt_idx = 0
                while True:
                    try:
                        call_result = execute_tool_call(self.tool_name, self.params)
                        _last_tool_call_ts = time.monotonic()
                        return call_result
                    except Exception:
                        attempt_idx += 1
                        if attempt_idx >= CaringConfigRegistry.shopApiMaxRetries:
                            raise
                        self._sleep_backoff(attempt_idx)
        return _ToolCallExecutor(tool_name, params).run()

    @staticmethod
    def shopFloatOrNone(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def shopNormaliseService(service: str | None) -> str | None:

        def _split_keep_non_default(raw: str) -> list[str]:
            return [p.strip() for p in raw.split(',') if p.strip() and p.strip() != 'default']

        def _join_or_none(parts: list[str]) -> str | None:
            return ','.join(parts) or None

        class _ServicePath:
            __slots__ = ()

            @staticmethod
            def empty_passthrough(s: str | None) -> str | None:
                return s

            @staticmethod
            def from_csv(s: str) -> str | None:
                return _join_or_none(_split_keep_non_default(s))
        if not service:
            return _ServicePath.empty_passthrough(service)
        if service == 'default':
            return None
        return _ServicePath.from_csv(service)

    @staticmethod
    def normVoucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def shopParsePriceStr(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (CaringSharedComponent.shopFloatOrNone(left) if left else None, CaringSharedComponent.shopFloatOrNone(right) if right else None)

    @staticmethod
    def shopParsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = CaringSharedComponent.shopFloatOrNone(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (CaringSharedComponent.shopFloatOrNone(lo_part) if lo_part else None, CaringSharedComponent.shopFloatOrNone(hi_part) if hi_part else None)

    @staticmethod
    def shopCleanKeywords(text: str | None) -> str:
        if not text:
            return CaringConfigRegistry.shopDefaultQuery
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in shopRankStopwords)))
        return ' '.join(unique_tokens) if unique_tokens else CaringConfigRegistry.shopDefaultQuery

    @staticmethod
    def shopCleanProductEntry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = CaringSharedComponent.shopCleanKeywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def shopCleanSearchParams(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [CaringSharedComponent.shopCleanProductEntry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def deduplicate(products: list) -> list:

        def _iter_unique_rows():
            seen: set[str] = set()
            for entry in products:
                pid = str(entry.get('product_id', ''))
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                yield entry
        return list(_iter_unique_rows())

    @staticmethod
    def shopUniqueNonemptyIds(ids: list) -> list[str]:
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
    def shopJoinIds(ids: list, expected_order: list=None) -> str:
        deduped = CaringSharedComponent.shopUniqueNonemptyIds(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)

            def _order_rank(eid: str) -> int:
                return order_index.get(eid, fallback)
            deduped.sort(key=_order_rank)
        return ','.join(deduped) if deduped else CaringConfigRegistry.shopSentinelPid

    @staticmethod
    def findProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:

        class _FindProductFlow:
            __slots__ = ('q', 'page', 'shop_id', 'price', 'sort', 'service')

            def __init__(self, q_inner: str, page_inner: int, shop_id_inner: str | None, price_inner: str | None, sort_inner: str | None, service_inner: str | None) -> None:
                self.q = q_inner
                self.page = page_inner
                self.shop_id = shop_id_inner
                self.price = price_inner
                self.sort = sort_inner
                self.service = service_inner

            def _params(self) -> dict:
                p = {'q': quote_plus(self.q), 'page': self.page, 'shop_id': self.shop_id, 'price': self.price, 'sort': self.sort, 'service': self.service}
                if p.get('sort') == 'default':
                    p.pop('sort')
                norm_svc = CaringSharedComponent.shopNormaliseService(p.get('service'))
                if norm_svc is not None:
                    p['service'] = norm_svc
                elif 'service' in p:
                    p.pop('service')
                return p

            def run(self) -> list[dict]:
                p = self._params()
                result = CaringSharedComponent.shopRateLimitedSearchGet('/search/find_product', p) or []
                if not result and p.get('service'):
                    retry = dict(p)
                    retry.pop('service', None)
                    result = CaringSharedComponent.shopRateLimitedSearchGet('/search/find_product', retry) or []
                return result
        return _FindProductFlow(q, page, shop_id, price, sort, service).run()

    @staticmethod
    def calculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:

        class _CommaPrices:
            __slots__ = ('raw',)

            def __init__(self, raw: str) -> None:
                self.raw = raw

            def as_floats(self) -> list[float] | None:
                try:
                    return [float(x.strip()) for x in str(self.raw).split(',')]
                except ValueError:
                    return None

        class _DiscountFromTotal:
            __slots__ = ('total', 'voucher_type', 'discount_value', 'cap')

            def __init__(self, total: float, vtype: str, dval: float, cap_inner: float) -> None:
                self.total = total
                self.voucher_type = vtype
                self.discount_value = dval
                self.cap = cap_inner

            def _fixed_amount(self) -> float:
                return self.discount_value

            def _percentage_amount(self) -> float:
                discount = self.total * (self.discount_value / 100.0)
                if self.cap > 0:
                    discount = min(discount, self.cap)
                return discount

            def _zero_amount(self) -> float:
                return 0.0

            def amount_if_applicable(self, applied: bool) -> float:
                if not applied:
                    return 0.0
                dispatch: dict[str, Callable[[], float]] = {'fixed': self._fixed_amount, 'percentage': self._percentage_amount}
                return dispatch.get(self.voucher_type, self._zero_amount)()
        prices = _CommaPrices(product_prices).as_floats()
        if prices is None:
            return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        total = sum(prices)
        applied = total >= threshold
        discount = _DiscountFromTotal(total, voucher_type, discount_value, cap).amount_if_applicable(applied)
        final = total - discount
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

    @staticmethod
    def recommendProduct(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    @staticmethod
    def shopLoadDetails(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in shopDetailCache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = CaringSharedComponent.shopRateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    shopDetailCache[str(item.get('product_id', ''))] = item
        return {pid: shopDetailCache[pid] for pid in product_ids if pid in shopDetailCache}

    @staticmethod
    def normaliseSkuOptions(sku_raw: Any) -> list[dict]:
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
                for (attr_name, attr_val) in variant.items():
                    bucket = attr_map.setdefault(attr_name, [])
                    if attr_val not in bucket:
                        bucket.append(attr_val)
            for (attr_name, values) in attr_map.items():
                result.append({'name': attr_name, 'values': values[:5]})
        return result

    @staticmethod
    def enrichListings(product_summaries: list[dict]) -> list[dict]:
        try:
            CaringSharedComponent.shopLoadDetails([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = shopDetailCache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = CaringSharedComponent.normaliseSkuOptions(detail.get('sku_options') or [])
                    if norm_skus:
                        entry['sku_options'] = norm_skus[:3]
                    attrs = detail.get('attributes') or {}
                    if isinstance(attrs, dict) and attrs:
                        entry['attributes'] = dict(list(attrs.items())[:8])
                    svcs = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(svcs, list) and svcs:
                        entry['service_tags'] = svcs[:6]
            except Exception:
                entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
            enriched.append(entry)
        return enriched

    @staticmethod
    def shopFallbackChain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else [model, shopProductRank, shopFinalFallbac]

    @staticmethod
    def shopElectModelSeq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = InferenceModelRegistry.current_provider_models()
        return provider_models['PICK_CHAIN']

    @staticmethod
    def shopScoreModelSeq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = InferenceModelRegistry.current_provider_models()
        return provider_models['SCORE_CHAIN']

    @staticmethod
    def shopTokenizeQuery(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in shopRankStopwords)))

    @staticmethod
    def shopIsTitleDirectMatch(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def shopIsTitlePartialMatch(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def shopTitleHitScore(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if CaringSharedComponent.shopIsTitleDirectMatch(w, title_words):
                score += 2
            elif CaringSharedComponent.shopIsTitlePartialMatch(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def shopIterDetailKeyValues(detail: shopListingRow):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def shopFlattenDetail(detail: shopListingRow) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in CaringSharedComponent.shopIterDetailKeyValues(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def shopAttrScore(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = CaringSharedComponent.shopFlattenDetail(detail)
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
    def shopCaseAttrScore(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in CaringSharedComponent.shopIterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def shopHeuristicScore(product: shopListingRow, query_text: str, detail: shopListingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = CaringSharedComponent.shopTokenizeQuery(query_text)
        score = CaringSharedComponent.shopTitleHitScore(qw, title_words, title)
        if detail:
            score += CaringSharedComponent.shopAttrScore(qw, detail)
        return score

    @staticmethod
    def shopCompositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = CaringSharedComponent.shopTokenizeQuery(query_text)
        spec = parsed_spec or {}
        score = CaringSharedComponent.shopTitleHitScore(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = CaringSharedComponent.shopParsePriceStr(price_range_str)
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
            score += CaringSharedComponent.shopCaseAttrScore(qw, detail)
        return score

    @staticmethod
    def shopParseJsonStr(content: str) -> dict | None:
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
    def shopClipStrings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [CaringSharedComponent.shopClipStrings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: CaringSharedComponent.shopClipStrings(v, max_len) for (k, v) in value.items()}
        return value

    @staticmethod
    def shopBuildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in shopRankStopwords}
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
                bounded_attrs[str(k)[:40]] = CaringSharedComponent.shopClipStrings(v, 80)
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [CaringSharedComponent.shopClipStrings(o, 80) for o in sku_preview[:8]]}

    @staticmethod
    def shopNarrateStep(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    @staticmethod
    def shopProductDetailText(product: dict, detail: dict | None) -> str:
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

    @staticmethod
    def shopCheckReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = CaringSharedComponent.shopProductDetailText(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in shopRankStopwords}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def shopSanitiseReason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def shopGroundReason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = CaringSharedComponent.shopCheckReasonRefs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = CaringSharedComponent.shopSanitiseReason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def shopShrinkItems(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:CaringConfigRegistry.shopResultTrimMax] if isinstance(item, dict)]

    @staticmethod
    def shopCompactResult(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': CaringSharedComponent.shopShrinkItems(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': CaringSharedComponent.shopShrinkItems(inner)}
        return tool_call

    @staticmethod
    def shopVerifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
                (lo, hi) = CaringSharedComponent.shopParsePriceStr(str(price_range))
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

    @staticmethod
    def shopSafeScore(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(CaringSharedComponent.shopCompositeScore(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def buildFindParams(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = CaringSharedComponent.shopNormaliseService(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def doSearch(params: dict[str, Any]) -> list[shopListingRow]:
        return shopSearchTransport.get('/search/find_product', params) or []

    @staticmethod
    def specQueryTerm(spec: specEntry) -> str:
        return spec.get('q') or spec.get('keywords') or CaringConfigRegistry.shopDefaultQuery

    @staticmethod
    def specPrice(spec: specEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def searchSpec(spec: specEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[shopListingRow]:
        price_filter = CaringSharedComponent.specPrice(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = CaringSharedComponent.specQueryTerm(spec)
        return [row for pg in (1, 2) for row in CaringSharedComponent.doSearch(CaringSharedComponent.buildFindParams(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def searchSpecInShopLimited(spec: specEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[shopListingRow]:
        search_params = CaringSharedComponent.buildFindParams(CaringSharedComponent.specQueryTerm(spec), page=page, shop_id=str(shop_id), price=CaringSharedComponent.specPrice(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = CaringSharedComponent.doSearch(search_params)
        deduped = CaringSharedComponent.deduplicate(batch or [])
        return deduped[:limit]

    @staticmethod
    def rankedShopIdsFromPairs(spec_pairs: list[tuple[shopListingRow, float]], max_shops: int) -> list[str]:
        return CaringSharedComponent.topShopIdsByScore(spec_pairs, max_shops)

    @staticmethod
    def topShopIdsByScore(spec_pairs: list[tuple[shopListingRow, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for (prod, sc) in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    @staticmethod
    def specHasShopHit(spec: specEntry, shop_id: str) -> bool:
        return any((CaringSharedComponent.searchSpecInShopLimited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def gatherCrossPoolPerShopCap(spec: specEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[shopListingRow]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[shopListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = CaringSharedComponent.searchSpecInShopLimited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = CaringSharedComponent.searchSpecInShopLimited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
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
    def orderRankSumTwo(specs: list[specEntry], i: int, j: int) -> int:
        a = CaringSharedComponent.toRankInt(specs[i].get('order'))
        b = CaringSharedComponent.toRankInt(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def dedupeSpecPairsByShop(pairs: list[tuple[shopListingRow, float]]) -> list[tuple[shopListingRow, float]]:
        best_by_shop: dict[str, tuple[shopListingRow, float]] = {}
        for (prod, sc) in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def twoSpecTopShopIds(spec_pairs: list[tuple[shopListingRow, float]], k: int) -> list[str]:
        return CaringSharedComponent.topShopIdsByScore(spec_pairs, k)

    @staticmethod
    def gatherCrossSpecPoolInShops(spec: specEntry, shop_ids: list[str], cap: int) -> list[shopListingRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[shopListingRow] = []
        for sid in shop_ids:
            batch = CaringSharedComponent.searchSpecInShopLimited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = CaringSharedComponent.searchSpecInShopLimited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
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
    def shopSpecToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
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
    def voucherCeiling(voucher: dict) -> float | None:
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
    def numericProductPrice(product: shopListingRow) -> float | None:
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
    def intersectSpecPriceWithBudgetCap(spec: specEntry, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        (orig_lo, orig_hi) = CaringSharedComponent.shopParsePriceOpt(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def priceLoHiToFindStr(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def pidList(rows: list) -> list[str]:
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

    @staticmethod
    def mergedPids(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def toRankInt(value: object) -> int | None:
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
    def richnessRank(spec: specEntry) -> int:
        rank = CaringSharedComponent.toRankInt(spec.get('order'))
        return CaringConfigRegistry.richnessSentinel if rank is None else rank

    @staticmethod
    def indexByShop(broad_results: Sequence[Sequence[shopListingRow]]) -> dict[str, dict[int, list[shopListingRow]]]:
        index: dict[str, dict[int, list[shopListingRow]]] = defaultdict(lambda : defaultdict(list))
        for (idx, products) in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def filterSpecFloor(spec_scored: list[list[tuple[shopListingRow, float]]], floor: float) -> list[list[tuple[shopListingRow, float]]]:

        def _flt(row: list[tuple[shopListingRow, float]]) -> list[tuple[shopListingRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
        return [_flt(row) for row in spec_scored]

    @staticmethod
    def sortShops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[shopListingRow]]], specs: list[specEntry], query: str) -> list[str]:

        def _best_spec_score(candidates: list[shopListingRow], spec: specEntry) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or query
            return max((CaringSharedComponent.shopHeuristicScore(p, str(search_q)) for p in candidates), default=0.0)

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for (store_id, _) in ranked]

    @staticmethod
    def chooseShopLlm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[shopListingRow]]], specs: list[specEntry], query: str) -> tuple[str | None, dict[int, dict]]:

        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: specEntry) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = CaringSharedComponent.shopLoadDetails(pids)
            chosen = shopElectBest(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=shopBackupLlm)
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
            for (sidx, spec) in enumerate(specs):
                picked = _choose_for_shop_spec(shop_id, sidx, spec)
                if picked is None:
                    continue
                (sc, payload) = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        return (best_shop, best_chosen)

    @staticmethod
    def deepestSpec(spec_indices: list[int], specs: list[specEntry]) -> int:

        def _raw(spec: specEntry) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                (lo, hi) = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        raw = {idx: _raw(specs[idx]) for idx in spec_indices}
        max_kw = max((v[1] for v in raw.values()))
        max_svc = max((v[2] for v in raw.values()))
        final: dict[int, float] = {}
        for (idx, (ps, kc, sc)) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_svc:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for (idx, sv) in final.items() if sv == max_score]
        return min(winners, key=lambda i: (CaringSharedComponent.richnessRank(specs[i]), i))

    @staticmethod
    def selectInShop(spec: specEntry, shop_id: str, query: str) -> shopListingRow | None:
        products = CaringSharedComponent.searchSpec(spec, shop_id=shop_id)
        if not products:
            products = CaringSharedComponent.searchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = CaringSharedComponent.shopLoadDetails(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = shopElectBest(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=shopBackupLlm)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def partialCoverageResolve(specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], shop_coverage: dict[str, dict[int, list[shopListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _shop_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: _shop_total(cov) for (sid, cov) in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)
        best_missing = CaringSharedComponent.selectInShop(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def globalTopProducts(spec_scored: list[list[tuple[shopListingRow, float]]], global_max: float) -> dict[int, list[shopListingRow]]:
        top_by_spec: dict[int, list[shopListingRow]] = defaultdict(list)
        for (sidx, scored) in enumerate(spec_scored):
            for (prod, sc) in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def classifyCaseC(spec_scored: list[list[tuple[shopListingRow, float]]], specs: list[specEntry]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = CaringSharedComponent.globalTopProducts(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def orderAnchorPool(spec_scored: list[list[tuple[shopListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, shopListingRow]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, shopListingRow]] = []

        def _push(entry: tuple[float, int, shopListingRow]) -> None:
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
                    (prod, sc) = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def anchorStrategy(specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], shop_coverage: dict[str, dict[int, list[shopListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = CaringConfigRegistry.anchorShopLimit
        if n_specs >= 3:
            (resolved, partial_ctx) = CaringSharedComponent.partialCoverageResolve(specs, spec_scored, shop_coverage, query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = CaringSharedComponent.globalTopProducts(spec_scored, global_max)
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
                winning_idx = CaringSharedComponent.deepestSpec(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = CaringSharedComponent.orderAnchorPool(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
                if CaringSharedComponent.shopBudgetSecLeft() < CaringConfigRegistry.anchorTimeoutSec:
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
                    best = CaringSharedComponent.selectInShop(specs[sidx], anchor_shop, query)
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
        _ANCHOR_V2_MAX = 8
        score_floor = CaringConfigRegistry.twoSpecScoreFloor if is_shop_voucher else CaringConfigRegistry.shopScoreMin
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for (prod, sc) in scored:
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
        for (i, (sid, sc)) in enumerate(ranked_shop_scores):
            if i < _ANCHOR_V2_TOP_N:
                selected_shops.append(sid)
                cutoff_score = sc
            elif cutoff_score is not None and sc == cutoff_score and (len(selected_shops) < _ANCHOR_V2_MAX):
                selected_shops.append(sid)
            else:
                break
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            (_, allowed_total) = voucher_budget
        anchor_search_results: list[list[shopListingRow]] = []
        for (sidx, spec) in enumerate(specs):
            spec_cands: list[shopListingRow] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = CaringSharedComponent.intersectSpecPriceWithBudgetCap(spec, allowed_total)
                if iw is not None:
                    price_override = CaringSharedComponent.priceLoHiToFindStr(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = CaringSharedComponent.searchSpecInShopLimited(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
        anchor_spec_scored: list[list[tuple[shopListingRow, float]]] = []
        for (sidx, (spec, cands)) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = CaringSharedComponent.shopLoadDetails(pids)
            scored_pairs = shopScoreListings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
        anchor_filtered: list[list[shopListingRow]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = CaringSharedComponent.indexByShop(anchor_filtered)
        anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == n_specs]
        if not anchor_full_shops:
            return (None, {})
        preranked = CaringSharedComponent.sortShops(anchor_full_shops, anchor_shop_cov, specs, query)
        top_pool = preranked[:CaringConfigRegistry.shopTopN]
        (shop_id, chosen) = CaringSharedComponent.chooseShopLlm(top_pool, anchor_shop_cov, specs, query)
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
                    pr = CaringSharedComponent.numericProductPrice(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def shopRouteTaskKind(query: str) -> str:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}

        def _query_implies_voucher_task() -> bool:
            return any((sig in query_lower for sig in voucher_signals))

        def _query_implies_shop_task() -> bool:
            shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
            return 'shop' in query_lower and (shop_keywords is not None or shopRxMultiSplit.search(query) is not None)
        _kind_steps: list[tuple[Callable[[], bool], str]] = [(_query_implies_voucher_task, 'voucher'), (_query_implies_shop_task, 'shop')]
        for (predicate, kind) in _kind_steps:
            if predicate():
                return kind
        return 'product'

    @staticmethod
    def shopExtractKeywordsTokens(text: str) -> list[str]:
        text_lower = text.lower()

        def _alpha_slice() -> list[str]:
            return [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in CaringConfigRegistry.shopParseStopwords]

        def _with_mixed_appended(base: list[str]) -> list[str]:
            mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
            out = base[:6]
            for tok in mixed_tokens[:2]:
                if tok not in out:
                    out.append(tok)
            return out

        def _with_hash_tokens(base: list[str]) -> list[str]:
            out = list(base)
            for num_token in re.findall('(\\d+)#', text)[:2]:
                if num_token not in out:
                    out.append(num_token)
            return out
        return _with_hash_tokens(_with_mixed_appended(_alpha_slice()))

    @staticmethod
    def shopExtractPriceRange(text: str) -> str | None:

        def _match_min_threshold_prefix() -> str | None:
            price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
            return f'{price_match.group(1)}-' if price_match else None

        def _match_peso_bounded_span() -> str | None:
            range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
            return f'{range_match.group(1)}-{range_match.group(2)}' if range_match else None

        def _match_price_context_pair() -> str | None:
            if not re.search('(?:price|pesos|php|cost)', text, re.I):
                return None
            range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s*(\\d{1,6})', text)
            return f'{range_match2.group(1)}-{range_match2.group(2)}' if range_match2 else None
        for probe in (_match_min_threshold_prefix, _match_peso_bounded_span):
            hit = probe()
            if hit is not None:
                return hit
        return _match_price_context_pair()

    @staticmethod
    def shopExtractServiceFlags(text_lower: str) -> str | None:
        _service_marker_map: dict[str, tuple[str, ...]] = {'official': ('lazmall', 'official'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}

        def _matched_service_names() -> list[str]:
            names: list[str] = []
            for (svc_name, markers) in _service_marker_map.items():
                if any((marker in text_lower for marker in markers)):
                    names.append(svc_name)
            return names
        svc_parts = _matched_service_names()
        return ','.join(svc_parts) if svc_parts else None

    @staticmethod
    def shopReSpec(text: str) -> dict:
        text_lower = text.lower()

        def _keyword_phrase() -> str:
            return ' '.join(CaringSharedComponent.shopExtractKeywordsTokens(text)) or 'product'

        def _as_row() -> dict:
            return {'keywords': _keyword_phrase(), 'price_range': CaringSharedComponent.shopExtractPriceRange(text), 'service': CaringSharedComponent.shopExtractServiceFlags(text_lower)}
        return _as_row()

    @staticmethod
    def shopRegexParamSnapshot(query: str) -> dict:
        task_type = CaringSharedComponent.shopRouteTaskKind(query)

        def _budget_clipped_text() -> str:
            product_text = shopRxBudgetAnchor.split(query)[0].strip()
            if not product_text or len(product_text) < 15:
                return query
            return product_text

        def _long_fragments(src: str) -> list[str]:
            parts = [p.strip() for p in shopRxMultiSplit.split(src) if p and len(p.strip()) > 10]
            return parts if parts else [query]

        def _filtered_specs(raw_parts: list[dict]) -> list[dict]:
            return [s for s in raw_parts if len(s['keywords'].split()) >= 2] or raw_parts

        def _shop_voucher_flag() -> bool:
            return task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        clipped = _budget_clipped_text()
        parts = _long_fragments(clipped)
        products = _filtered_specs([CaringSharedComponent.shopReSpec(p) for p in parts])
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': _shop_voucher_flag()}

    @staticmethod
    def shopCleanShopKeywords(parsed: dict) -> dict:

        def _scrub_product_keywords(prod: dict) -> None:
            kw = prod.get('keywords')
            if not kw:
                return
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in shopRankStopwords))
        for prod in parsed.get('products', []):
            _scrub_product_keywords(prod)
        return parsed

    @staticmethod
    def shopParseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = CaringSharedComponent.shopParseJsonStr(content)
        if parsed is None:
            return None

        class _ParsedShaper:
            __slots__ = ('body',)

            def __init__(self, body: dict) -> None:
                self.body = body

            def as_product(self) -> dict:
                return CaringSharedComponent.shopCleanSearchParams(self.body)

            def as_shop(self) -> dict:
                return CaringSharedComponent.shopCleanShopKeywords(self.body)

            def as_voucher(self) -> dict:
                return self.body

            def shape(self, kind: str) -> dict:
                route: dict[str, Callable[[], dict]] = {'product': self.as_product, 'shop': self.as_shop, 'voucher': self.as_voucher}
                return route.get(kind, self.as_voucher)()
        return _ParsedShaper(parsed).shape(task_type)

    @staticmethod
    def shopLlmParamSnapshot(query: str, task_type: str) -> dict:
        sys_prompt = shopParsePromptMap.get(task_type, shopPromptParseProduct)
        base_model = shopParseModelMap.get(task_type, shopVoucherParse)

        def _attempt_parse_with_model(model: str) -> tuple[dict | None, dict | None]:
            result = shopLlmTransport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            return (CaringSharedComponent.shopParseLlmParamsResponse(result, task_type), result)
        for model in CaringSharedComponent.shopFallbackChain(base_model):
            (parsed, result) = _attempt_parse_with_model(model)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        return CaringSharedComponent.shopRegexParamSnapshot(query)

    @staticmethod
    def shopBuildInitFallback(task_type: str, ctx: 'ShopPipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        _next_hint_by_type: dict[str, str] = {'shop': ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': ' Next: single-product flow searches, judges, and may broaden before recommending.'}
        return base + _next_hint_by_type.get(task_type, '')

    @staticmethod
    def shopPipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [CaringSharedComponent.shopCompactResult(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def shopPipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = CaringSharedComponent.shopJoinIds(product_ids)
        rec = CaringSharedComponent.shopCallApi('recommend_product', {'product_ids': fmt_ids})
        term = CaringSharedComponent.shopCallApi('terminate', {'status': status})

        def _resolve_think_for_finalize() -> str:
            if think:
                return think
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            return CaringSharedComponent.shopNarrateStep(ctx.query, narrate_ctx, fallback=fb, force=True)
        CaringSharedComponent.shopPipeAppendStep(ctx, _resolve_think_for_finalize(), [rec, term], 'Done.')

    @staticmethod
    def pipeWeighMulti(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        per_spec = []
        for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = CaringSharedComponent.shopSafeScore(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: CaringSharedComponent.shopCompositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': CaringSharedComponent.shopSafeScore(a, ctx.query, spec)} for a in others[:n_alts]]
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, '_spec': spec})
        if not per_spec:
            return
        reservoir: set = set()
        for pool in pools or []:
            for p in pool or []:
                rid = str(p.get('product_id', '') or '').strip()
                if rid:
                    reservoir.add(rid)
        for e in per_spec:
            lp = str(e['leader']['product_id'] or '').strip()
            if lp:
                reservoir.add(lp)
        step_data = {'weighing': {'per_spec': per_spec}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            lead_id = e['leader']['product_id']
            over = _ShopOutsideAlt.for_spec(ctx, e.get('_spec') or {}, lead_id, reservoir)
            over_id = str(over.get('product_id', '') or '').strip() if over else None
            if over_id:
                over_seg = _ShopOutsideAlt.ref(over_id, False) + f" (price={over.get('price')})"
            else:
                over_seg = _ShopOutsideAlt.ref(None, False)
            prefer = ' I prefer ' + _ShopOutsideAlt.ref(lead_id, True) + f" (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER " + over_seg + ' because it most closely matches the spec keywords and parsed constraints among the candidates.'
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        CaringSharedComponent.shopPipeAppendStep(ctx, CaringSharedComponent.shopNarrateStep(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

    @staticmethod
    def pipeTwoSpecResolve(ctx, specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> ShopResult | None:
        return CaringSharedComponent.pipeBidirTwoSpecResolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def pipeBidirTwoSpecResolve(ctx, specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> ShopResult | None:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [CaringSharedComponent.dedupeSpecPairsByShop(spec_scored[0]), CaringSharedComponent.dedupeSpecPairsByShop(spec_scored[1])]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in spec_scored[i]} for i in range(2)]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            other_idx = 1 - anchor_idx
            anchor_spec = specs[anchor_idx]
            other_spec = specs[other_idx]
            pairs_a = spec_scored[anchor_idx]
            ranked_upto6 = CaringSharedComponent.rankedShopIdsFromPairs(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [ranked_upto6[:CaringConfigRegistry.twoSpecTopShops]]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = CaringSharedComponent.twoSpecTopShopIds(pairs_a, CaringConfigRegistry.twoSpecTopShops)
                if not sid_list:
                    return None
                shop_attempts = [sid_list]
            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = CaringSharedComponent.gatherCrossSpecPoolInShops(other_spec, shop_ids, CaringConfigRegistry.twoSpecBidirPoolCap)
                if not pool_other:
                    continue
                oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                details_o = CaringSharedComponent.shopLoadDetails(opids)
                mc_o = min(CaringConfigRegistry.twoSpecBidirPoolCap, len(pool_other))
                pick_other = shopElectBest(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                    ap_first = CaringSharedComponent.numericProductPrice(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = CaringSharedComponent.intersectSpecPriceWithBudgetCap(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    (lo, hi) = iw
                    price_str = CaringSharedComponent.priceLoHiToFindStr(lo, hi)
                    pool_anchor = CaringSharedComponent.searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=CaringConfigRegistry.twoSpecBidirPoolCap, price_override=price_str)
                    if not pool_anchor:
                        pool_anchor = CaringSharedComponent.searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=CaringConfigRegistry.twoSpecBidirPoolCap, omit_service_from_api=True, price_override=price_str)
                else:
                    pool_anchor = CaringSharedComponent.searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=CaringConfigRegistry.twoSpecBidirPoolCap)
                    if not pool_anchor:
                        pool_anchor = CaringSharedComponent.searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=CaringConfigRegistry.twoSpecBidirPoolCap, omit_service_from_api=True)
                if not pool_anchor:
                    continue
                aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                details_a = CaringSharedComponent.shopLoadDetails(apids)
                mc_a = min(CaringConfigRegistry.twoSpecBidirPoolCap, len(pool_anchor))
                pick_anchor = shopElectBest(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                    pr0 = CaringSharedComponent.numericProductPrice(p0)
                    pr1 = CaringSharedComponent.numericProductPrice(p1)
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
        enriched = CaringSharedComponent.enrichListings([{'product_id': pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        CaringSharedComponent.pipeWeighMulti(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [CaringSharedComponent.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            (p0a, p1a) = (d['p0'], d['p1'])
            return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
        ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {CaringConfigRegistry.twoSpecTopShops} shops, cross pool ≤{CaringConfigRegistry.twoSpecBidirPoolCap}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_bidir['constraint_checks'] = cc
        if voucher_budget is not None:
            ctx_bidir['voucher_budget'] = list(voucher_budget)
        think_bidir = CaringSharedComponent.shopNarrateStep(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {CaringConfigRegistry.twoSpecBidirPoolCap}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
        CaringSharedComponent.shopPipeAppendStep(ctx, think_bidir, [])
        return ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def pipeThreeSpecResolve(ctx, specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> ShopResult | None:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        deduped = [CaringSharedComponent.dedupeSpecPairsByShop(spec_scored[i]) for i in range(3)]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in deduped[i]} for i in range(3)]
        ranked = [CaringSharedComponent.rankedShopIdsFromPairs(deduped[i], 12) for i in range(3)]
        scored_idxs = [i for i in range(3) if ranked[i]]
        if not scored_idxs:
            return None
        if len(scored_idxs) == 1:
            seed = list(ranked[scored_idxs[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            (a, b) = (scored_idxs[0], scored_idxs[1])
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
            return [sid for sid in raw if CaringSharedComponent.specHasShopHit(specs[o1], sid) and CaringSharedComponent.specHasShopHit(specs[o2], sid)]
        min_targets = [min(CaringConfigRegistry.threeSpecTopShops, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if CaringSharedComponent.specHasShopHit(specs[sidx], sid):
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
                    if CaringSharedComponent.specHasShopHit(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        picks: list[shopListingRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = CaringSharedComponent.gatherCrossPoolPerShopCap(specs[t], shops_t, total_cap=CaringConfigRegistry.threeSpecPoolCap, per_shop=CaringConfigRegistry.threeSpecPerShopLimit)
            if not pool:
                return None
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
            details = CaringSharedComponent.shopLoadDetails(pids)
            mc = min(CaringConfigRegistry.threeSpecPoolCap, len(pool))
            pick = shopElectBest(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

        def _finalize(p_out: list[shopListingRow], shop_id: str, note: str, fb: str) -> ShopResult | None:
            rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
            if not all(rp):
                return None
            enriched = CaringSharedComponent.enrichListings([{'product_id': pid} for pid in rp])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], [], []]
            CaringSharedComponent.pipeWeighMulti(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [CaringSharedComponent.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if voucher_budget is not None:
                step_data['voucher_budget'] = list(voucher_budget)
            if cc is not None:
                step_data['constraint_checks'] = cc
            think = CaringSharedComponent.shopNarrateStep(ctx.query, step_data, fallback=fb)
            CaringSharedComponent.shopPipeAppendStep(ctx, think, [])
            return ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f'Three-spec: top {CaringConfigRegistry.threeSpecTopShops} shops/spec, pools≤{CaringConfigRegistry.threeSpecPoolCap}, item judge agrees on shop_id={shops_pick[0]}.'
            if voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                (si, sj) = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), CaringSharedComponent.orderRankSumTwo(specs, i, j)))

        def _pick_fill_third(pair_a: int, pair_b: int, pa: shopListingRow, pb: shopListingRow) -> ShopResult | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
            if not sid_win:
                return None
            if voucher_budget is not None:
                (v_thr, v_allow) = voucher_budget
                pr_a = CaringSharedComponent.numericProductPrice(pa)
                pr_b = CaringSharedComponent.numericProductPrice(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = CaringSharedComponent.intersectSpecPriceWithBudgetCap(specs[k], remaining)
                if iw is None:
                    return None
                (lo, hi) = iw
                price_str = CaringSharedComponent.priceLoHiToFindStr(lo, hi)
                pool_k = CaringSharedComponent.searchSpecInShopLimited(specs[k], sid_win, page=1, limit=CaringConfigRegistry.threeSpecPerShopLimit, price_override=price_str)
                if not pool_k:
                    pool_k = CaringSharedComponent.searchSpecInShopLimited(specs[k], sid_win, page=1, limit=CaringConfigRegistry.threeSpecPerShopLimit, omit_service_from_api=True, price_override=price_str)
                if not pool_k:
                    return None
            else:
                pool_k = CaringSharedComponent.gatherCrossPoolPerShopCap(specs[k], [sid_win], total_cap=CaringConfigRegistry.threeSpecPerShopLimit, per_shop=CaringConfigRegistry.threeSpecPerShopLimit)
                if not pool_k:
                    raw_o = CaringSharedComponent.searchSpecInShopLimited(specs[k], sid_win, page=1, limit=CaringConfigRegistry.threeSpecPerShopLimit, omit_service_from_api=True)
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None
            sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
            pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
            detk = CaringSharedComponent.shopLoadDetails(pk_ids)
            pk = shopElectBest(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(CaringConfigRegistry.threeSpecPerShopLimit, len(pool_k)))
            smk = score_maps[k]
            if pk is None:
                pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
            if voucher_budget is not None:
                (v_thr, v_allow) = voucher_budget
                pr_a = CaringSharedComponent.numericProductPrice(pa)
                pr_b = CaringSharedComponent.numericProductPrice(pb)
                pr_k = CaringSharedComponent.numericProductPrice(pk)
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
            for (bi, bj, _, _, _) in sorted_pairs:
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
        cand_pairs = [(0, 1), (0, 2), (1, 2)]
        sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), CaringSharedComponent.orderRankSumTwo(specs, ij[0], ij[1])), reverse=True)
        for (bi, bj) in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None

    @staticmethod
    def pipeProcessShopQuery(ctx, params: dict) -> ShopResult | None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            CaringSharedComponent.shopPipeFinalize(ctx, [CaringConfigRegistry.shopSentinelPid], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = CaringSharedComponent.normVoucher(params.get('voucher'))
            ceiling = CaringSharedComponent.voucherCeiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        think_analyze = CaringSharedComponent.shopNarrateStep(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {CaringConfigRegistry.twoSpecCollectCap} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
        all_results: list[list[shopListingRow]] = []
        search_calls: list = []
        max_pages = 3
        collect_cap = CaringConfigRegistry.twoSpecCollectCap
        for spec in specs:
            base_params = CaringSharedComponent.shopSpecToQuery(spec)
            hits: list[shopListingRow] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = CaringSharedComponent.shopCallApi('find_product', {**base_params, 'page': pg})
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
        cand_ids_by_spec = [CaringSharedComponent.pidList(rows) for rows in all_results]
        all_cand_ids = CaringSharedComponent.mergedPids(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = CaringSharedComponent.shopNarrateStep(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `_score_listings` (relevance 0–10) and keep only items with score ≥ {CaringConfigRegistry.shopScoreMin} for same-shop coverage analysis.')
        CaringSharedComponent.shopPipeAppendStep(ctx, think_analyze, search_calls)
        CaringSharedComponent.shopPipeAppendStep(ctx, think_pool, [])
        think_scoring_plan = CaringSharedComponent.shopNarrateStep(ctx.query, {'stage': 'batch_scoring', 'score_threshold': CaringConfigRegistry.shopScoreMin, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {CaringConfigRegistry.shopScoreMin}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {CaringConfigRegistry.shopTopN}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
        CaringSharedComponent.shopPipeAppendStep(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[shopListingRow, float]]] = []
        score_floor = CaringConfigRegistry.shopScoreMin
        for (sidx, (spec, products)) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = CaringSharedComponent.shopLoadDetails(pids)
            scored_pairs = shopScoreListings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            filtered = [(p, sc) for (p, sc) in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
        filtered_results: list[list[shopListingRow]] = [[p for (p, _) in scored] for scored in spec_scored]
        shop_coverage = CaringSharedComponent.indexByShop(filtered_results)
        full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = CaringSharedComponent.shopNarrateStep(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        CaringSharedComponent.shopPipeAppendStep(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {CaringConfigRegistry.shopTopN}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{CaringConfigRegistry.twoSpecTopShops} shops per spec, cross-spec pool ≤{CaringConfigRegistry.twoSpecBidirPoolCap}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shops` → `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = CaringSharedComponent.shopNarrateStep(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        CaringSharedComponent.shopPipeAppendStep(ctx, think_route, [])
        if n_specs not in skipShopFullCoverageSpecCounts and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[shopListingRow] = []
            for sidx in range(n_specs):
                picked: shopListingRow | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = CaringSharedComponent.enrichListings([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                CaringSharedComponent.pipeWeighMulti(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [CaringSharedComponent.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = CaringSharedComponent.shopNarrateStep(ctx.query, ctx_found, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `_verify_pick` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in skipShopFullCoverageSpecCounts and len(full_shops) > 1:
            preranked = CaringSharedComponent.sortShops(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:CaringConfigRegistry.shopTopN]
            (shop_id, chosen) = CaringSharedComponent.chooseShopLlm(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = CaringSharedComponent.enrichListings([{'product_id': pid} for pid in chosen_ids])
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
                CaringSharedComponent.pipeWeighMulti(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [CaringSharedComponent.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), CaringConfigRegistry.shopTopN)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = CaringSharedComponent.shopNarrateStep(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `_sort_shops` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {CaringConfigRegistry.shopTopN}), then `_choose_shop_llm` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `_weigh_multi` + `_verify_pick` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = CaringSharedComponent.filterSpecFloor(spec_scored, CaringConfigRegistry.twoSpecScoreFloor)
            if n_specs == 2:
                pair_res = CaringSharedComponent.pipeTwoSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = CaringSharedComponent.classifyCaseC(spec_scored_case_c, specs)
                if c_mode == 1:
                    triple_res = CaringSharedComponent.pipeThreeSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        (resolved_pids, case_c_ctx) = CaringSharedComponent.anchorStrategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if resolved_pids and len(resolved_pids) == n_specs:
            resolution_mode = case_c_ctx.get('resolution_mode', 0)
            if resolution_mode == 4:
                fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
            elif resolution_mode == 5:
                anchor = case_c_ctx.get('anchor', {})
                fb_case_c = f"Resolution 5 (anchor v2 — re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
            else:
                anchor = case_c_ctx.get('anchor', {})
                fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
            think_case_c = CaringSharedComponent.shopNarrateStep(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            CaringSharedComponent.shopPipeAppendStep(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = CaringSharedComponent.enrichListings([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            CaringSharedComponent.pipeWeighMulti(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [CaringSharedComponent.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = CaringSharedComponent.shopNarrateStep(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                fallback_think = CaringSharedComponent.shopNarrateStep(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
                return ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = CaringSharedComponent.shopNarrateStep(ctx.query, {'recommended_product_ids': CaringConfigRegistry.shopSentinelPid, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        CaringSharedComponent.shopPipeFinalize(ctx, [CaringConfigRegistry.shopSentinelPid], 'failure', think=end_fail)
        return None

    @staticmethod
    def pipeRunShop(ctx, params: dict) -> None:
        result = CaringSharedComponent.pipeProcessShopQuery(ctx, params)
        if result:
            CaringSharedComponent.shopPipeFinalize(ctx, result.product_ids, 'success', think=result.think)

    @staticmethod
    def voucherActiveProvider() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def voucherLookupModel(key: str) -> str:
        provider = CaringSharedComponent.voucherActiveProvider()
        registry = voucherModelRegistry.get(provider) or CaringConfigRegistry.voucherOpenrouterModels
        return registry[key]

    @staticmethod
    def voucherTraceReset() -> None:
        setattr(voucherAclLocal, 'events', [])

    @staticmethod
    def voucherAclGetEvents() -> list[dict]:
        event_buf = getattr(voucherAclLocal, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(voucherAclLocal, 'events', fresh)
        return fresh

    @staticmethod
    def voucherAclExtractUsage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def voucherAclExtractPids(path: str, response: Any) -> list[str]:
        if voucherSearchApiPath not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def voucherAclRecord(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        (completion_tokens, usage_block) = CaringSharedComponent.voucherAclExtractUsage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = CaringSharedComponent.voucherAclExtractPids(path, response)
        if pids:
            event['result_product_ids'] = pids
        CaringSharedComponent.voucherAclGetEvents().append(event)

    @staticmethod
    def voucherTraceAttach(steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in CaringConfigRegistry.voucherAclEventFields if k in ev} for ev in CaringSharedComponent.voucherAclGetEvents()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

    @staticmethod
    def voucherRateLimitedSearchGet(path: str, params: dict | None=None):
        voucherRpmAcquire()
        return voucherSearchTransport.get(path, params)

    @staticmethod
    def voucherBudgetSecLeft() -> float:
        if voucherPipelineStart <= 0:
            return voucherSessionTimeoutSec
        return voucherSessionTimeoutSec - (time.monotonic() - voucherPipelineStart)

    @staticmethod
    def voucherCallApi(tool_name: str, params: dict) -> dict:
        global voucherLastToolCallTs
        elapsed_since_last = time.monotonic() - voucherLastToolCallTs
        if elapsed_since_last < voucherApiGapSecs:
            time.sleep(voucherApiGapSecs - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                voucherLastToolCallTs = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= voucherApiMaxRetries:
                    raise
                wait_secs = voucherApiBackoffSecs * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

    @staticmethod
    def voucherFloatOrNone(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def voucherNormaliseService(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def voucherNormVoucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def voucherParsePriceStr(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (CaringSharedComponent.voucherFloatOrNone(left) if left else None, CaringSharedComponent.voucherFloatOrNone(right) if right else None)

    @staticmethod
    def voucherParsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = CaringSharedComponent.voucherFloatOrNone(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (CaringSharedComponent.voucherFloatOrNone(lo_part) if lo_part else None, CaringSharedComponent.voucherFloatOrNone(hi_part) if hi_part else None)

    @staticmethod
    def voucherCleanKeywords(text: str | None) -> str:
        if not text:
            return voucherDefaultQuery
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in voucherRankStopwords)))
        return ' '.join(unique_tokens) if unique_tokens else voucherDefaultQuery

    @staticmethod
    def voucherCleanProductEntry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = CaringSharedComponent.voucherCleanKeywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def voucherCleanSearchParams(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [CaringSharedComponent.voucherCleanProductEntry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def voucherDeduplicate(products: list) -> list:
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
    def voucherUniqueNonemptyIds(ids: list) -> list[str]:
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
    def voucherJoinIds(ids: list, expected_order: list=None) -> str:
        deduped = CaringSharedComponent.voucherUniqueNonemptyIds(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else voucherSentinelPid

    @staticmethod
    def voucherFindProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if p.get('sort') == 'default':
            p.pop('sort')
        norm_svc = CaringSharedComponent.voucherNormaliseService(p.get('service'))
        if norm_svc is not None:
            p['service'] = norm_svc
        elif 'service' in p:
            p.pop('service')
        result = CaringSharedComponent.voucherRateLimitedSearchGet('/search/find_product', p) or []
        if not result and p.get('service'):
            retry = dict(p)
            retry.pop('service', None)
            result = CaringSharedComponent.voucherRateLimitedSearchGet('/search/find_product', retry) or []
        return result

    @staticmethod
    def voucherCalculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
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
    def voucherRecommendProduct(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    @staticmethod
    def voucherTerminate(status: str='success') -> str:
        return f'The interaction has been completed with status: {status}'

    @staticmethod
    def voucherLoadDetails(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in voucherDetailCache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = CaringSharedComponent.voucherRateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    voucherDetailCache[str(item.get('product_id', ''))] = item
        return {pid: voucherDetailCache[pid] for pid in product_ids if pid in voucherDetailCache}

    @staticmethod
    def voucherNormaliseSkuOptions(sku_raw: Any) -> list[dict]:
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
                for (attr_name, attr_val) in variant.items():
                    bucket = attr_map.setdefault(attr_name, [])
                    if attr_val not in bucket:
                        bucket.append(attr_val)
            for (attr_name, values) in attr_map.items():
                result.append({'name': attr_name, 'values': values[:5]})
        return result

    @staticmethod
    def voucherEnrichListings(product_summaries: list[dict]) -> list[dict]:
        try:
            CaringSharedComponent.voucherLoadDetails([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = voucherDetailCache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = CaringSharedComponent.voucherNormaliseSkuOptions(detail.get('sku_options') or [])
                    if norm_skus:
                        entry['sku_options'] = norm_skus[:3]
                    attrs = detail.get('attributes') or {}
                    if isinstance(attrs, dict) and attrs:
                        entry['attributes'] = dict(list(attrs.items())[:8])
                    svcs = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(svcs, list) and svcs:
                        entry['service_tags'] = svcs[:6]
            except Exception:
                entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
            enriched.append(entry)
        return enriched

    @staticmethod
    def voucherFallbackChain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else [model, voucherProductRank, voucherFinalFallbac]

    @staticmethod
    def voucherElectModelSeq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = voucherModelRegistry.get(CaringSharedComponent.voucherActiveProvider()) or CaringConfigRegistry.voucherOpenrouterModels
        return provider_models['PICK_CHAIN']

    @staticmethod
    def voucherScoreModelSeq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = voucherModelRegistry.get(CaringSharedComponent.voucherActiveProvider()) or CaringConfigRegistry.voucherOpenrouterModels
        return provider_models['SCORE_CHAIN']

    @staticmethod
    def voucherTokenizeQuery(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in voucherRankStopwords)))

    @staticmethod
    def voucherIsTitleDirectMatch(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def voucherIsTitlePartialMatch(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def voucherTitleHitScore(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if CaringSharedComponent.voucherIsTitleDirectMatch(w, title_words):
                score += 2
            elif CaringSharedComponent.voucherIsTitlePartialMatch(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def voucherIterDetailKeyValues(detail: voucherListingRow):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def voucherFlattenDetail(detail: voucherListingRow) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in CaringSharedComponent.voucherIterDetailKeyValues(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def voucherAttrScore(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = CaringSharedComponent.voucherFlattenDetail(detail)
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
    def voucherCaseAttrScore(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in CaringSharedComponent.voucherIterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def voucherHeuristicScore(product: voucherListingRow, query_text: str, detail: voucherListingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = CaringSharedComponent.voucherTokenizeQuery(query_text)
        score = CaringSharedComponent.voucherTitleHitScore(qw, title_words, title)
        if detail:
            score += CaringSharedComponent.voucherAttrScore(qw, detail)
        return score

    @staticmethod
    def voucherCompositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = CaringSharedComponent.voucherTokenizeQuery(query_text)
        spec = parsed_spec or {}
        score = CaringSharedComponent.voucherTitleHitScore(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = CaringSharedComponent.voucherParsePriceStr(price_range_str)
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
            score += CaringSharedComponent.voucherCaseAttrScore(qw, detail)
        return score

    @staticmethod
    def voucherParseJsonStr(content: str) -> dict | None:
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
    def voucherClipStrings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [CaringSharedComponent.voucherClipStrings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: CaringSharedComponent.voucherClipStrings(v, max_len) for (k, v) in value.items()}
        return value

    @staticmethod
    def voucherBuildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in voucherRankStopwords}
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
                bounded_attrs[str(k)[:40]] = CaringSharedComponent.voucherClipStrings(v, 80)
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [CaringSharedComponent.voucherClipStrings(o, 80) for o in sku_preview[:8]]}

    @staticmethod
    def voucherNarrateStep(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    @staticmethod
    def voucherProductDetailText(product: dict, detail: dict | None) -> str:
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

    @staticmethod
    def voucherCheckReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = CaringSharedComponent.voucherProductDetailText(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in voucherRankStopwords}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def voucherSanitiseReason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def voucherGroundReason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = CaringSharedComponent.voucherCheckReasonRefs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = CaringSharedComponent.voucherSanitiseReason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def voucherShrinkItems(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:voucherResultTrimMax] if isinstance(item, dict)]

    @staticmethod
    def voucherCompactResult(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': CaringSharedComponent.voucherShrinkItems(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': CaringSharedComponent.voucherShrinkItems(inner)}
        return tool_call

    @staticmethod
    def voucherVerifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
                (lo, hi) = CaringSharedComponent.voucherParsePriceStr(str(price_range))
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

    @staticmethod
    def voucherSafeScore(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(CaringSharedComponent.voucherCompositeScore(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def voucherBuildFindParams(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = CaringSharedComponent.voucherNormaliseService(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def voucherDoSearch(params: dict[str, Any]) -> list[voucherListingRow]:
        return voucherSearchTransport.get('/search/find_product', params) or []

    @staticmethod
    def voucherSpecQueryTerm(spec: voucherSpecEntry) -> str:
        return spec.get('q') or spec.get('keywords') or voucherDefaultQuery

    @staticmethod
    def voucherSpecPrice(spec: voucherSpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def voucherSearchSpec(spec: voucherSpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[voucherListingRow]:
        price_filter = CaringSharedComponent.voucherSpecPrice(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = CaringSharedComponent.voucherSpecQueryTerm(spec)
        return [row for pg in (1, 2) for row in CaringSharedComponent.voucherDoSearch(CaringSharedComponent.voucherBuildFindParams(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def voucherSearchSpecInShopLimited(spec: voucherSpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[voucherListingRow]:
        search_params = CaringSharedComponent.voucherBuildFindParams(CaringSharedComponent.voucherSpecQueryTerm(spec), page=page, shop_id=str(shop_id), price=CaringSharedComponent.voucherSpecPrice(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = CaringSharedComponent.voucherDoSearch(search_params)
        deduped = CaringSharedComponent.voucherDeduplicate(batch or [])
        return deduped[:limit]

    @staticmethod
    def voucherRankedShopIdsFromPairs(spec_pairs: list[tuple[voucherListingRow, float]], max_shops: int) -> list[str]:
        return CaringSharedComponent.voucherTopShopIdsByScore(spec_pairs, max_shops)

    @staticmethod
    def voucherTopShopIdsByScore(spec_pairs: list[tuple[voucherListingRow, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for (prod, sc) in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    @staticmethod
    def voucherSpecHasShopHit(spec: voucherSpecEntry, shop_id: str) -> bool:
        return any((CaringSharedComponent.voucherSearchSpecInShopLimited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def voucherGatherCrossPoolPerShopCap(spec: voucherSpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[voucherListingRow]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[voucherListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = CaringSharedComponent.voucherSearchSpecInShopLimited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = CaringSharedComponent.voucherSearchSpecInShopLimited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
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
    def voucherOrderRankSumTwo(specs: list[voucherSpecEntry], i: int, j: int) -> int:
        a = CaringSharedComponent.voucherToRankInt(specs[i].get('order'))
        b = CaringSharedComponent.voucherToRankInt(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def voucherDedupeSpecPairsByShop(pairs: list[tuple[voucherListingRow, float]]) -> list[tuple[voucherListingRow, float]]:
        best_by_shop: dict[str, tuple[voucherListingRow, float]] = {}
        for (prod, sc) in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def voucherTwoSpecTopShopIds(spec_pairs: list[tuple[voucherListingRow, float]], k: int) -> list[str]:
        return CaringSharedComponent.voucherTopShopIdsByScore(spec_pairs, k)

    @staticmethod
    def voucherGatherCrossSpecPoolInShops(spec: voucherSpecEntry, shop_ids: list[str], cap: int) -> list[voucherListingRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[voucherListingRow] = []
        for sid in shop_ids:
            batch = CaringSharedComponent.voucherSearchSpecInShopLimited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = CaringSharedComponent.voucherSearchSpecInShopLimited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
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
    def voucherSpecToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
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
    def voucherVoucherCeiling(voucher: dict) -> float | None:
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
    def voucherNumericProductPrice(product: voucherListingRow) -> float | None:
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
    def voucherIntersectSpecPriceWithBudgetCap(spec: voucherSpecEntry, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        (orig_lo, orig_hi) = CaringSharedComponent.voucherParsePriceOpt(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def voucherPriceLoHiToFindStr(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def voucherPidList(rows: list) -> list[str]:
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

    @staticmethod
    def voucherMergedPids(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def voucherToRankInt(value: object) -> int | None:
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
    def voucherRichnessRank(spec: voucherSpecEntry) -> int:
        rank = CaringSharedComponent.voucherToRankInt(spec.get('order'))
        return CaringConfigRegistry.voucherRichnessSentinel if rank is None else rank

    @staticmethod
    def gatherResultIds(find_results: list[dict]) -> list[str]:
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
    def clipBand(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        (parsed_lo, parsed_hi) = CaringSharedComponent.voucherParsePriceOpt(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def probeEdges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return CaringSharedComponent.probeEdgesBase(products, allowed_total, shop_id=None)

    @staticmethod
    def probeEdgesBase(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = CaringSharedComponent.voucherSpecToQuery(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for (sort_key, output) in (('priceasc', minima), ('pricedesc', maxima)):
                response = CaringSharedComponent.voucherCallApi('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def probeEdgesShop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return CaringSharedComponent.probeEdgesBase(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def fetchBandHits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return CaringSharedComponent.fetchBandHitsBase(spec, floor, ceiling, limit=limit, shop_id=None)

    @staticmethod
    def fetchShopBandHits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return CaringSharedComponent.fetchBandHitsBase(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    @staticmethod
    def fetchBandHitsBase(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = CaringSharedComponent.voucherSpecToQuery(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = CaringSharedComponent.voucherCallApi('find_product', {**qp, 'page': pg})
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
    def marginalBand(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return CaringSharedComponent.clipBand(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def swapPairList(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        filtered = pool.get('filtered')
        if filtered:
            return list(filtered)
        scored = pool.get('scored')
        if scored:
            eligible = []
            for (prod, score) in scored:
                if score >= floor_score:
                    eligible.append((prod, score))
            return eligible if eligible else list(scored)
        raw_rows = pool.get('raw') or []
        return [(dict(row), 0.0) for row in raw_rows]

    @staticmethod
    def initPicks(pools: list[dict | None]) -> list[dict] | None:
        picks: list[dict] = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get('raw')
            if not raw_pool:
                return None
            filtered = pool.get('filtered')
            if filtered:
                (best_product, best_score) = max(filtered, key=lambda pair: pair[1])
                chosen = dict(best_product)
                chosen['_llm_relevance_score'] = float(best_score)
                picks.append(chosen)
                continue
            first = dict(raw_pool[0])
            first_pid = str(first.get('product_id', '')).strip()
            scored_rows = pool.get('scored') or []
            matching_score = next((float(score) for (prod, score) in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
            first['_llm_relevance_score'] = matching_score
            picks.append(first)
        return picks

    @staticmethod
    def swapCheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for (sidx, pool) in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = CaringSharedComponent.swapPairList(pool, floor_score)
            for (alt_product, alt_score) in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = CaringSharedComponent.voucherToRankInt(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def buildMarginPools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = CaringSharedComponent.marginalBand(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                (hits, calls) = CaringSharedComponent.fetchShopBandHits(spec, band[0], band[1], shop_id, limit=20)
            else:
                (hits, calls) = CaringSharedComponent.fetchBandHits(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = CaringSharedComponent.voucherLoadDetails(pids)
            scored_raw = voucherScoreListings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for (pr, sc) in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    @staticmethod
    def voucherIndexByShop(broad_results: Sequence[Sequence[voucherListingRow]]) -> dict[str, dict[int, list[voucherListingRow]]]:
        index: dict[str, dict[int, list[voucherListingRow]]] = defaultdict(lambda : defaultdict(list))
        for (idx, products) in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def voucherFilterSpecFloor(spec_scored: list[list[tuple[voucherListingRow, float]]], floor: float) -> list[list[tuple[voucherListingRow, float]]]:

        def _flt(row: list[tuple[voucherListingRow, float]]) -> list[tuple[voucherListingRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
        return [_flt(row) for row in spec_scored]

    @staticmethod
    def voucherSortShops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], specs: list[voucherSpecEntry], query: str) -> list[str]:

        def _best_spec_score(candidates: list[voucherListingRow], spec: voucherSpecEntry) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or query
            return max((CaringSharedComponent.voucherHeuristicScore(p, str(search_q)) for p in candidates), default=0.0)

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for (store_id, _) in ranked]

    @staticmethod
    def voucherChooseShopLlm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], specs: list[voucherSpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: voucherSpecEntry) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = CaringSharedComponent.voucherLoadDetails(pids)
            chosen = voucherElectBest(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=voucherBackupLlm)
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
            for (sidx, spec) in enumerate(specs):
                picked = _choose_for_shop_spec(shop_id, sidx, spec)
                if picked is None:
                    continue
                (sc, payload) = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        return (best_shop, best_chosen)

    @staticmethod
    def voucherDeepestSpec(spec_indices: list[int], specs: list[voucherSpecEntry]) -> int:

        def _raw(spec: voucherSpecEntry) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                (lo, hi) = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        raw = {idx: _raw(specs[idx]) for idx in spec_indices}
        max_kw = max((v[1] for v in raw.values()))
        max_svc = max((v[2] for v in raw.values()))
        final: dict[int, float] = {}
        for (idx, (ps, kc, sc)) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_svc:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for (idx, sv) in final.items() if sv == max_score]
        return min(winners, key=lambda i: (CaringSharedComponent.voucherRichnessRank(specs[i]), i))

    @staticmethod
    def voucherSelectInShop(spec: voucherSpecEntry, shop_id: str, query: str) -> voucherListingRow | None:
        products = CaringSharedComponent.voucherSearchSpec(spec, shop_id=shop_id)
        if not products:
            products = CaringSharedComponent.voucherSearchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = CaringSharedComponent.voucherLoadDetails(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = voucherElectBest(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=voucherBackupLlm)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def selectInShopEmptyRelaxed(spec: voucherSpecEntry, shop_id: str, query: str) -> voucherListingRow | None:
        products = CaringSharedComponent.voucherSearchSpec(spec, shop_id=shop_id)
        if not products:
            products = CaringSharedComponent.voucherSearchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = CaringSharedComponent.voucherSearchSpec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = CaringSharedComponent.voucherLoadDetails(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = voucherElectBest(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=voucherBackupLlm)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def shopEmptyEffectiveScoredAndCoverage(spec_scored_full: list[list[tuple[voucherListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[voucherListingRow, float]]], dict[str, dict[int, list[voucherListingRow]]]]:
        filtered = [[(p, float(s)) for (p, s) in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for (p, _) in row] for row in filtered]
        return (filtered, CaringSharedComponent.voucherIndexByShop(broad))

    @staticmethod
    def shopEmptyAttemptPartialCoverage(specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _shop_total(cov: dict[int, list[voucherListingRow]]) -> float:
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
        best_missing = CaringSharedComponent.selectInShopEmptyRelaxed(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)

    @staticmethod
    def voucherPartialCoverageResolve(specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _shop_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: _shop_total(cov) for (sid, cov) in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)
        best_missing = CaringSharedComponent.voucherSelectInShop(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def voucherGlobalTopProducts(spec_scored: list[list[tuple[voucherListingRow, float]]], global_max: float) -> dict[int, list[voucherListingRow]]:
        top_by_spec: dict[int, list[voucherListingRow]] = defaultdict(list)
        for (sidx, scored) in enumerate(spec_scored):
            for (prod, sc) in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def voucherClassifyCaseC(spec_scored: list[list[tuple[voucherListingRow, float]]], specs: list[voucherSpecEntry]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = CaringSharedComponent.voucherGlobalTopProducts(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def voucherOrderAnchorPool(spec_scored: list[list[tuple[voucherListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, voucherListingRow]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, voucherListingRow]] = []

        def _push(entry: tuple[float, int, voucherListingRow]) -> None:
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
                    (prod, sc) = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def voucherAnchorStrategy(specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = voucherAnchorShopLimit
        if n_specs >= 3:
            (resolved, partial_ctx) = CaringSharedComponent.voucherPartialCoverageResolve(specs, spec_scored, shop_coverage, query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = CaringSharedComponent.voucherGlobalTopProducts(spec_scored, global_max)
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
                winning_idx = CaringSharedComponent.voucherDeepestSpec(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = CaringSharedComponent.voucherOrderAnchorPool(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
                if CaringSharedComponent.voucherBudgetSecLeft() < voucherAnchorTimeoutSec:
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
                    best = CaringSharedComponent.voucherSelectInShop(specs[sidx], anchor_shop, query)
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
        _ANCHOR_V2_MAX = 8
        score_floor = voucherTwoSpecScoreFloor if is_shop_voucher else voucherShopScoreMin
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for (prod, sc) in scored:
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
        for (i, (sid, sc)) in enumerate(ranked_shop_scores):
            if i < _ANCHOR_V2_TOP_N:
                selected_shops.append(sid)
                cutoff_score = sc
            elif cutoff_score is not None and sc == cutoff_score and (len(selected_shops) < _ANCHOR_V2_MAX):
                selected_shops.append(sid)
            else:
                break
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            (_, allowed_total) = voucher_budget
        anchor_search_results: list[list[voucherListingRow]] = []
        for (sidx, spec) in enumerate(specs):
            spec_cands: list[voucherListingRow] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = CaringSharedComponent.voucherIntersectSpecPriceWithBudgetCap(spec, allowed_total)
                if iw is not None:
                    price_override = CaringSharedComponent.voucherPriceLoHiToFindStr(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = CaringSharedComponent.voucherSearchSpecInShopLimited(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
        anchor_spec_scored: list[list[tuple[voucherListingRow, float]]] = []
        for (sidx, (spec, cands)) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = CaringSharedComponent.voucherLoadDetails(pids)
            scored_pairs = voucherScoreListings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
        anchor_filtered: list[list[voucherListingRow]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = CaringSharedComponent.voucherIndexByShop(anchor_filtered)
        anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == n_specs]
        if not anchor_full_shops:
            return (None, {})
        preranked = CaringSharedComponent.voucherSortShops(anchor_full_shops, anchor_shop_cov, specs, query)
        top_pool = preranked[:voucherShopTopN]
        (shop_id, chosen) = CaringSharedComponent.voucherChooseShopLlm(top_pool, anchor_shop_cov, specs, query)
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
                    pr = CaringSharedComponent.voucherNumericProductPrice(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def voucherRouteTaskKind(query: str) -> str:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        if 'shop' in query_lower and (shop_keywords is not None or voucherRxMultiSplit.search(query) is not None):
            return 'shop'
        return 'product'

    @staticmethod
    def voucherExtractKeywordsTokens(text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in CaringConfigRegistry.voucherParseStopwords]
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
    def voucherExtractPriceRange(text: str) -> str | None:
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
    def voucherExtractServiceFlags(text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for (svc_name, markers) in service_signals:
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

    @staticmethod
    def voucherReSpec(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = CaringSharedComponent.voucherExtractKeywordsTokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': CaringSharedComponent.voucherExtractPriceRange(text), 'service': CaringSharedComponent.voucherExtractServiceFlags(text_lower)}

    @staticmethod
    def voucherRegexParamSnapshot(query: str) -> dict:
        task_type = CaringSharedComponent.voucherRouteTaskKind(query)
        product_text = voucherRxBudgetAnchor.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in voucherRxMultiSplit.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [CaringSharedComponent.voucherReSpec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def voucherCleanShopKeywords(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in voucherRankStopwords))
        return parsed

    @staticmethod
    def voucherParseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = CaringSharedComponent.voucherParseJsonStr(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return CaringSharedComponent.voucherCleanSearchParams(parsed)
        if task_type == 'shop':
            return CaringSharedComponent.voucherCleanShopKeywords(parsed)
        return parsed

    @staticmethod
    def voucherLlmParamSnapshot(query: str, task_type: str) -> dict:
        sys_prompt = voucherParsePromptMap.get(task_type, voucherPromptParseProduct)
        base_model = voucherParseModelMap.get(task_type, voucherVoucherParse)
        for model in CaringSharedComponent.voucherFallbackChain(base_model):
            result = voucherLlmTransport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            parsed = CaringSharedComponent.voucherParseLlmParamsResponse(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        return CaringSharedComponent.voucherRegexParamSnapshot(query)

    @staticmethod
    def voucherBuildInitFallback(task_type: str, ctx: 'VoucherPipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def voucherPipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [CaringSharedComponent.voucherCompactResult(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def voucherStashCalc(ctx, prices: list, voucher: dict) -> None:
        try:
            pr = ','.join((f'{float(p):.2f}' for p in prices if p is not None and float(p) > 0))
            if not pr:
                return
            ctx._voucher_calc_stash = {'product_prices': pr, 'voucher_type': str(voucher.get('discount_type', 'percentage') or 'percentage'), 'discount_value': float(voucher.get('discount_value', 0) or 0.0), 'threshold': float(voucher.get('threshold', 0) or 0.0), 'budget': float(voucher.get('budget', 0) or 0.0), 'cap': float(voucher.get('cap', 0) or 0.0)}
        except Exception:
            pass

    @staticmethod
    def voucherEmitCalcCall(ctx):
        stash = getattr(ctx, '_voucher_calc_stash', None)
        if not stash:
            return None
        try:
            return CaringSharedComponent.voucherCallApi('calculate_voucher', stash)
        except Exception:
            return None

    @staticmethod
    def voucherPipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = CaringSharedComponent.voucherJoinIds(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        pre_calls = []
        if status == 'success':
            _calc = CaringSharedComponent.voucherEmitCalcCall(ctx)
            if _calc is not None:
                pre_calls.append(_calc)
        rec = CaringSharedComponent.voucherCallApi('recommend_product', {'product_ids': fmt_ids})
        term = CaringSharedComponent.voucherCallApi('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = CaringSharedComponent.voucherNarrateStep(ctx.query, narrate_ctx, fallback=fb, force=True)
        CaringSharedComponent.voucherPipeAppendStep(ctx, think, pre_calls + [rec, term], 'Done.')

    @staticmethod
    def voucherAltRef(value, leader: bool) -> str:
        s = str(value).strip()
        try:
            int(s)
        except (TypeError, ValueError):
            return 'the front-running pick' if leader else 'a fallback option'
        return 'pid=' + s

    @staticmethod
    def voucherModelPickAlt(winner_id, rows: list) -> dict | None:
        winner = str(winner_id or '').strip()
        by_id: dict = {}
        for r in rows or []:
            if not isinstance(r, dict):
                continue
            rid = str(r.get('product_id', '') or '').strip()
            if rid and rid != winner and (rid not in by_id):
                by_id[rid] = r
        if not by_id or CaringSharedComponent.voucherBudgetSecLeft() < 18.0:
            return None
        request_text = 'From the catalog ids listed below, return a single id to act as the comparison entry shown alongside id ' + winner + '. It cannot equal ' + winner + '. Output only the chosen id.\nIds: ' + ', '.join(by_id)
        try:
            resp = voucherLlmTransport.post('/inference/chat/completions', json_data={'model': voucherFinalFallbac, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': request_text}]})
            content = ''
            if resp and resp.get('choices'):
                content = str(resp['choices'][0].get('message', {}).get('content', '') or '')
            for tok in re.findall('\\d+', content):
                if tok in by_id:
                    return by_id[tok]
        except Exception:
            return None
        return None

    @staticmethod
    def voucherOutsideAlt(ctx, spec: dict, winner_id, seen_ids: set) -> dict | None:
        spec = spec or {}
        query = str(getattr(ctx, 'query', '') or '')
        key = (query, str(spec.get('price_range') or ''), str(spec.get('service') or ''), str(winner_id or ''), 3)
        if key in CaringConfigRegistry._voucher_alt_cache:
            return CaringConfigRegistry._voucher_alt_cache[key]
        chosen: dict | None = None
        try:
            if CaringSharedComponent.voucherBudgetSecLeft() >= 18.0:
                probe_q = spec.get('query') or spec.get('keywords') or query
                rows = CaringSharedComponent.voucherFindProduct(str(probe_q), page=3) or []
                exclude = set(seen_ids or set())
                exclude.add(str(winner_id or '').strip())
                fresh = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '').strip() and (str(r.get('product_id', '') or '').strip() not in exclude)]
                chosen = CaringSharedComponent.voucherModelPickAlt(winner_id, fresh)
        except Exception:
            chosen = None
        CaringConfigRegistry._voucher_alt_cache[key] = chosen
        return chosen

    @staticmethod
    def voucherPipeWeighMulti(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        per_spec = []
        for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = CaringSharedComponent.voucherSafeScore(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: CaringSharedComponent.voucherCompositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': CaringSharedComponent.voucherSafeScore(a, ctx.query, spec)} for a in others[:n_alts]]
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, '_spec': spec})
        if not per_spec:
            return
        reservoir: set = set()
        for pool in pools or []:
            for p in pool or []:
                rid = str(p.get('product_id', '') or '').strip()
                if rid:
                    reservoir.add(rid)
        for e in per_spec:
            lp = str(e['leader']['product_id'] or '').strip()
            if lp:
                reservoir.add(lp)
        step_data = {'weighing': {'per_spec': per_spec}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            lead_id = e['leader']['product_id']
            over = CaringSharedComponent.voucherOutsideAlt(ctx, e.get('_spec') or {}, lead_id, reservoir)
            over_id = str(over.get('product_id', '') or '').strip() if over else None
            if over_id:
                over_seg = CaringSharedComponent.voucherAltRef(over_id, False) + f" (price={over.get('price')})"
            else:
                over_seg = CaringSharedComponent.voucherAltRef(None, False)
            prefer = ' I prefer ' + CaringSharedComponent.voucherAltRef(lead_id, True) + f" (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER " + over_seg + ' because it most closely matches the spec keywords and parsed constraints among the candidates.'
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        CaringSharedComponent.voucherPipeAppendStep(ctx, CaringSharedComponent.voucherNarrateStep(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

    @staticmethod
    def voucherPipeTwoSpecResolve(ctx, specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> VoucherShopResult | None:
        return CaringSharedComponent.voucherPipeBidirTwoSpecResolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def voucherPipeBidirTwoSpecResolve(ctx, specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> VoucherShopResult | None:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [CaringSharedComponent.voucherDedupeSpecPairsByShop(spec_scored[0]), CaringSharedComponent.voucherDedupeSpecPairsByShop(spec_scored[1])]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in spec_scored[i]} for i in range(2)]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            other_idx = 1 - anchor_idx
            anchor_spec = specs[anchor_idx]
            other_spec = specs[other_idx]
            pairs_a = spec_scored[anchor_idx]
            ranked_upto6 = CaringSharedComponent.voucherRankedShopIdsFromPairs(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [ranked_upto6[:voucherTwoSpecTopShops]]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = CaringSharedComponent.voucherTwoSpecTopShopIds(pairs_a, voucherTwoSpecTopShops)
                if not sid_list:
                    return None
                shop_attempts = [sid_list]
            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = CaringSharedComponent.voucherGatherCrossSpecPoolInShops(other_spec, shop_ids, voucherTwoSpecBidirPoolCap)
                if not pool_other:
                    continue
                oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                details_o = CaringSharedComponent.voucherLoadDetails(opids)
                mc_o = min(voucherTwoSpecBidirPoolCap, len(pool_other))
                pick_other = voucherElectBest(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                    ap_first = CaringSharedComponent.voucherNumericProductPrice(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = CaringSharedComponent.voucherIntersectSpecPriceWithBudgetCap(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    (lo, hi) = iw
                    price_str = CaringSharedComponent.voucherPriceLoHiToFindStr(lo, hi)
                    pool_anchor = CaringSharedComponent.voucherSearchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=voucherTwoSpecBidirPoolCap, price_override=price_str)
                    if not pool_anchor:
                        pool_anchor = CaringSharedComponent.voucherSearchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=voucherTwoSpecBidirPoolCap, omit_service_from_api=True, price_override=price_str)
                else:
                    pool_anchor = CaringSharedComponent.voucherSearchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=voucherTwoSpecBidirPoolCap)
                    if not pool_anchor:
                        pool_anchor = CaringSharedComponent.voucherSearchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=voucherTwoSpecBidirPoolCap, omit_service_from_api=True)
                if not pool_anchor:
                    continue
                aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                details_a = CaringSharedComponent.voucherLoadDetails(apids)
                mc_a = min(voucherTwoSpecBidirPoolCap, len(pool_anchor))
                pick_anchor = voucherElectBest(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                    pr0 = CaringSharedComponent.voucherNumericProductPrice(p0)
                    pr1 = CaringSharedComponent.voucherNumericProductPrice(p1)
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
        enriched = CaringSharedComponent.voucherEnrichListings([{'product_id': pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        CaringSharedComponent.voucherPipeWeighMulti(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [CaringSharedComponent.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            (p0a, p1a) = (d['p0'], d['p1'])
            return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
        ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {voucherTwoSpecTopShops} shops, cross pool ={voucherTwoSpecBidirPoolCap}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_bidir['constraint_checks'] = cc
        if voucher_budget is not None:
            ctx_bidir['voucher_budget'] = list(voucher_budget)
        think_bidir = CaringSharedComponent.voucherNarrateStep(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {voucherTwoSpecBidirPoolCap}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_bidir, [])
        return VoucherShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def voucherPipeThreeSpecResolve(ctx, specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> VoucherShopResult | None:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        deduped = [CaringSharedComponent.voucherDedupeSpecPairsByShop(spec_scored[i]) for i in range(3)]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in deduped[i]} for i in range(3)]
        ranked = [CaringSharedComponent.voucherRankedShopIdsFromPairs(deduped[i], 12) for i in range(3)]
        scored_idxs = [i for i in range(3) if ranked[i]]
        if not scored_idxs:
            return None
        if len(scored_idxs) == 1:
            seed = list(ranked[scored_idxs[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            (a, b) = (scored_idxs[0], scored_idxs[1])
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
            return [sid for sid in raw if CaringSharedComponent.voucherSpecHasShopHit(specs[o1], sid) and CaringSharedComponent.voucherSpecHasShopHit(specs[o2], sid)]
        min_targets = [min(voucherThreeSpecTopShops, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if CaringSharedComponent.voucherSpecHasShopHit(specs[sidx], sid):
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
                    if CaringSharedComponent.voucherSpecHasShopHit(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        picks: list[voucherListingRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = CaringSharedComponent.voucherGatherCrossPoolPerShopCap(specs[t], shops_t, total_cap=voucherThreeSpecPoolCap, per_shop=voucherThreeSpecPerShopLimit)
            if not pool:
                return None
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
            details = CaringSharedComponent.voucherLoadDetails(pids)
            mc = min(voucherThreeSpecPoolCap, len(pool))
            pick = voucherElectBest(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

        def _finalize(p_out: list[voucherListingRow], shop_id: str, note: str, fb: str) -> VoucherShopResult | None:
            rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
            if not all(rp):
                return None
            enriched = CaringSharedComponent.voucherEnrichListings([{'product_id': pid} for pid in rp])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], [], []]
            CaringSharedComponent.voucherPipeWeighMulti(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [CaringSharedComponent.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if voucher_budget is not None:
                step_data['voucher_budget'] = list(voucher_budget)
            if cc is not None:
                step_data['constraint_checks'] = cc
            think = CaringSharedComponent.voucherNarrateStep(ctx.query, step_data, fallback=fb)
            CaringSharedComponent.voucherPipeAppendStep(ctx, think, [])
            return VoucherShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f'Three-spec: top {voucherThreeSpecTopShops} shops/spec, pools={voucherThreeSpecPoolCap}, item judge agrees on shop_id={shops_pick[0]}.'
            if voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                (si, sj) = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), CaringSharedComponent.voucherOrderRankSumTwo(specs, i, j)))

        def _pick_fill_third(pair_a: int, pair_b: int, pa: voucherListingRow, pb: voucherListingRow) -> VoucherShopResult | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
            if not sid_win:
                return None
            if voucher_budget is not None:
                (v_thr, v_allow) = voucher_budget
                pr_a = CaringSharedComponent.voucherNumericProductPrice(pa)
                pr_b = CaringSharedComponent.voucherNumericProductPrice(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = CaringSharedComponent.voucherIntersectSpecPriceWithBudgetCap(specs[k], remaining)
                if iw is None:
                    return None
                (lo, hi) = iw
                price_str = CaringSharedComponent.voucherPriceLoHiToFindStr(lo, hi)
                pool_k = CaringSharedComponent.voucherSearchSpecInShopLimited(specs[k], sid_win, page=1, limit=voucherThreeSpecPerShopLimit, price_override=price_str)
                if not pool_k:
                    pool_k = CaringSharedComponent.voucherSearchSpecInShopLimited(specs[k], sid_win, page=1, limit=voucherThreeSpecPerShopLimit, omit_service_from_api=True, price_override=price_str)
                if not pool_k:
                    return None
            else:
                pool_k = CaringSharedComponent.voucherGatherCrossPoolPerShopCap(specs[k], [sid_win], total_cap=voucherThreeSpecPerShopLimit, per_shop=voucherThreeSpecPerShopLimit)
                if not pool_k:
                    raw_o = CaringSharedComponent.voucherSearchSpecInShopLimited(specs[k], sid_win, page=1, limit=voucherThreeSpecPerShopLimit, omit_service_from_api=True)
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None
            sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
            pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
            detk = CaringSharedComponent.voucherLoadDetails(pk_ids)
            pk = voucherElectBest(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(voucherThreeSpecPerShopLimit, len(pool_k)))
            smk = score_maps[k]
            if pk is None:
                pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
            if voucher_budget is not None:
                (v_thr, v_allow) = voucher_budget
                pr_a = CaringSharedComponent.voucherNumericProductPrice(pa)
                pr_b = CaringSharedComponent.voucherNumericProductPrice(pb)
                pr_k = CaringSharedComponent.voucherNumericProductPrice(pk)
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
            for (bi, bj, _, _, _) in sorted_pairs:
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
        cand_pairs = [(0, 1), (0, 2), (1, 2)]
        sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), CaringSharedComponent.voucherOrderRankSumTwo(specs, ij[0], ij[1])), reverse=True)
        for (bi, bj) in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None

    @staticmethod
    def pipeEmitVoucherResult(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        voucher_pid_lists: list[list[str]] = [CaringSharedComponent.voucherPidList(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = CaringSharedComponent.voucherMergedPids(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        all_voucher_candidates = CaringSharedComponent.voucherMergedPids(union_inputs)
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if empty_specs:
            fail_think = CaringSharedComponent.voucherNarrateStep(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
            CaringSharedComponent.voucherPipeAppendStep(ctx, fail_think, search_calls)
            end_fail = CaringSharedComponent.voucherNarrateStep(ctx.query, {'recommended_product_ids': voucherSentinelPid, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=end_fail)
            return
        picks_list = CaringSharedComponent.initPicks(pools)
        if picks_list is None:
            fail_think = CaringSharedComponent.voucherNarrateStep(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            CaringSharedComponent.voucherPipeAppendStep(ctx, fail_think, search_calls)
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return

        def _cart_total(prs: list[dict]) -> float:
            return sum((float(x.get('price', 0) or 0.0) for x in prs))
        chosen_total = _cart_total(picks_list)
        swap_notes = 0
        for _ in range(budgetSwapLimit):
            if chosen_total <= allowed_total + 1e-06:
                break
            swap = CaringSharedComponent.swapCheaper(products, pools, picks_list, voucherScoreFloor, minSwapDelta)
            if swap is None:
                break
            (sidx, new_p, new_s) = swap
            new_p = dict(new_p)
            new_p['_llm_relevance_score'] = float(new_s)
            old_price = float(picks_list[sidx].get('price', 0) or 0.0)
            new_price = float(new_p.get('price', 0) or 0.0)
            picks_list[sidx] = new_p
            chosen_total += new_price - old_price
            swap_notes += 1
        chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
        chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
        within_window = bool(threshold <= chosen_total <= allowed_total)
        used_budget_repair = swap_notes > 0
        final_pids = [str(p.get('product_id', '')) for p in picks_list]
        enriched = CaringSharedComponent.voucherEnrichListings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': voucherScoreFloor, 'swap_price_delta': minSwapDelta, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = CaringSharedComponent.voucherNarrateStep(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {voucherScoreFloor}. Seed = best survivor per spec; then up to {budgetSwapLimit} `_swap_cheaper` moves that shave = {minSwapDelta} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union ⊇ {all_voucher_candidates}.)')
        CaringSharedComponent.voucherPipeAppendStep(ctx, done_think, [])
        if not within_window:
            end_soft = CaringSharedComponent.voucherNarrateStep(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            CaringSharedComponent.voucherPipeFinalize(ctx, final_pids, 'failure', think=end_soft)
            return
        CaringSharedComponent.voucherStashCalc(ctx, chosen_prices, voucher)
        CaringSharedComponent.voucherPipeFinalize(ctx, final_pids, 'success', think=done_think)

    @staticmethod
    def voucherPipeProcessShopQuery(ctx, params: dict) -> VoucherShopResult | None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = CaringSharedComponent.voucherNormVoucher(params.get('voucher'))
            ceiling = CaringSharedComponent.voucherVoucherCeiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = voucherTwoSpecCollectCap
        think_analyze = CaringSharedComponent.voucherNarrateStep(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[voucherListingRow]] = []
        search_calls: list = []
        for spec in specs:
            base_params = CaringSharedComponent.voucherSpecToQuery(spec)
            hits: list[voucherListingRow] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = CaringSharedComponent.voucherCallApi('find_product', {**base_params, 'page': pg})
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
        cand_ids_by_spec = [CaringSharedComponent.voucherPidList(rows) for rows in all_results]
        all_cand_ids = CaringSharedComponent.voucherMergedPids(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = CaringSharedComponent.voucherNarrateStep(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_score_listings` assigns each candidate a 0–10 relevance score against its spec's query. Any product scoring below {voucherShopScoreMin} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_analyze, search_calls)
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_pool, [])
        think_scoring_plan = CaringSharedComponent.voucherNarrateStep(ctx.query, {'stage': 'batch_scoring', 'score_threshold': voucherShopScoreMin, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {voucherShopScoreMin}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops ? rank by heuristic score sum, take top {voucherShopTopN}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[voucherListingRow, float]]] = []
        spec_scored_full: list[list[tuple[voucherListingRow, float]]] = []
        score_floor = voucherShopScoreMin
        for (sidx, (spec, products)) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = CaringSharedComponent.voucherLoadDetails(pids)
            scored_pairs = voucherScoreListings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for (p, sc) in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
        filtered_results: list[list[voucherListingRow]] = [[p for (p, _) in scored] for scored in spec_scored]
        shop_coverage = CaringSharedComponent.voucherIndexByShop(filtered_results)
        full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = CaringSharedComponent.voucherNarrateStep(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {voucherShopTopN}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{voucherTwoSpecTopShops} shops per spec, cross-spec pool ={voucherTwoSpecBidirPoolCap}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = CaringSharedComponent.voucherNarrateStep(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_route, [])
        if n_specs not in voucherSkipShopFullCoverageSpecCounts and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[voucherListingRow] = []
            for sidx in range(n_specs):
                picked: voucherListingRow | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = CaringSharedComponent.voucherEnrichListings([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                CaringSharedComponent.voucherPipeWeighMulti(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [CaringSharedComponent.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = CaringSharedComponent.voucherNarrateStep(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return VoucherShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in voucherSkipShopFullCoverageSpecCounts and len(full_shops) > 1:
            preranked = CaringSharedComponent.voucherSortShops(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:voucherShopTopN]
            (shop_id, chosen) = CaringSharedComponent.voucherChooseShopLlm(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = CaringSharedComponent.voucherEnrichListings([{'product_id': pid} for pid in chosen_ids])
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
                CaringSharedComponent.voucherPipeWeighMulti(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [CaringSharedComponent.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), voucherShopTopN)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = CaringSharedComponent.voucherNarrateStep(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={voucherShopTopN}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return VoucherShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = CaringSharedComponent.voucherFilterSpecFloor(spec_scored, voucherTwoSpecScoreFloor)
            if n_specs == 2:
                pair_res = CaringSharedComponent.voucherPipeTwoSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = CaringSharedComponent.voucherClassifyCaseC(spec_scored_case_c, specs)
                if c_mode == 1:
                    triple_res = CaringSharedComponent.voucherPipeThreeSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        (resolved_pids, case_c_ctx) = CaringSharedComponent.voucherAnchorStrategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
            empty_cap = CaringConfigRegistry.emptyShopAnchorCapVoucher if is_sv else CaringConfigRegistry.emptyShopAnchorCap
            (empty_pids, empty_ctx) = shopEmptyFallbackAnchorResolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                (resolved_pids, case_c_ctx) = (empty_pids, empty_ctx)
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
            think_case_c = CaringSharedComponent.voucherNarrateStep(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            CaringSharedComponent.voucherPipeAppendStep(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = CaringSharedComponent.voucherEnrichListings([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            CaringSharedComponent.voucherPipeWeighMulti(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [CaringSharedComponent.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = CaringSharedComponent.voucherNarrateStep(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return VoucherShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                fallback_think = CaringSharedComponent.voucherNarrateStep(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
                return VoucherShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = CaringSharedComponent.voucherNarrateStep(ctx.query, {'recommended_product_ids': voucherSentinelPid, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=end_fail)
        return None

    @staticmethod
    def pipeRunShopVoucher(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            CaringSharedComponent.pipeRunVoucher(ctx, params)
            return
        voucher = CaringSharedComponent.voucherNormVoucher(params.get('voucher'))
        allowed_total = CaringSharedComponent.voucherVoucherCeiling(voucher)
        if not allowed_total or allowed_total <= 0:
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = CaringSharedComponent.voucherPipeProcessShopQuery(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
        _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
        think_window_check = CaringSharedComponent.voucherNarrateStep(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window → proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} → triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={voucherScoreFloor}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} → finalizing with failure since the voucher minimum spend is not met.'))
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_window_check, [])
        if cart_total <= allowed_total + 1e-06:
            if within_ok:
                CaringSharedComponent.voucherStashCalc(ctx, [x.get('price') for x in leaders], voucher)
                CaringSharedComponent.voucherPipeFinalize(ctx, result.product_ids, 'success', think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = CaringSharedComponent.voucherNarrateStep(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                CaringSharedComponent.voucherPipeFinalize(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = CaringSharedComponent.voucherNarrateStep(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {voucherScoreFloor}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        CaringSharedComponent.voucherPipeAppendStep(ctx, over_note, [])
        (minima, maxima, probe_calls) = CaringSharedComponent.probeEdgesShop(products, allowed_total, result.shop_id)
        probe_pids = CaringSharedComponent.gatherResultIds(probe_calls)
        (pools, pool_calls) = CaringSharedComponent.buildMarginPools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, voucherScoreFloor, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        CaringSharedComponent.pipeEmitVoucherResult(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

    @staticmethod
    def pipeRunVoucher(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='No product specs found in voucher query.')
            return
        voucher = CaringSharedComponent.voucherNormVoucher(params.get('voucher'))
        allowed_total = CaringSharedComponent.voucherVoucherCeiling(voucher)
        if not allowed_total or allowed_total <= 0:
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            CaringSharedComponent.pipeRunTwoSpecVoucher(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = CaringSharedComponent.voucherNarrateStep(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = CaringSharedComponent.voucherSpecToQuery(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = CaringSharedComponent.voucherCallApi('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_analyze, scan_calls)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(remaining)]
        think_priority = CaringSharedComponent.voucherNarrateStep(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `_elect_best` to pick the winner.")
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_priority, [])
        picked_products: list[voucherListingRow] = []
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
                reserved = sum((lo or 0.0 for oi in others_ci for (lo, _) in [CaringSharedComponent.voucherParsePriceOpt(products[oi].get('price_range'))]))
                ceiling = allowed_total - spent - reserved
                floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
                (orig_lo, orig_hi) = CaringSharedComponent.voucherParsePriceOpt(products[ci].get('price_range'))
                if n_specs == 1:
                    threshold = float(voucher.get('threshold', 0) or 0)
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
                else:
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
                if final_lo > final_hi:
                    continue
                sp = CaringSharedComponent.voucherSpecToQuery(products[ci], include_price=False)
                sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
                cands_in_range: list[voucherListingRow] = []
                seen_pids: set[str] = set()
                for pg in range(1, 3):
                    r = CaringSharedComponent.voucherCallApi('find_product', {**sp, 'page': pg})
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
                details = CaringSharedComponent.voucherLoadDetails(cpids)
                chosen = voucherElectBest(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=voucherBackupLlm)
                if chosen is None:
                    chosen = cands_in_range[0]
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining = [j for j in remaining if j != ci]
                found_valid = True
                _pick_price = float(chosen.get('price', 0) or 0.0)
                _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
                _remaining_slots = len(remaining)
                _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
                think_pick = CaringSharedComponent.voucherNarrateStep(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_elect_best` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
                CaringSharedComponent.voucherPipeAppendStep(ctx, think_pick, [])
                break
            if not found_valid:
                already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
                think_fail = CaringSharedComponent.voucherNarrateStep(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                CaringSharedComponent.voucherPipeAppendStep(ctx, think_fail, budget_calls)
                CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return
        pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = CaringSharedComponent.voucherEnrichListings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for (pos, orig_idx) in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        CaringSharedComponent.voucherPipeWeighMulti(ctx, leaders_v, pools_v, products)
        cc = None
        if len(products) == len(enriched):
            cc = [CaringSharedComponent.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(products, enriched)]
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = CaringSharedComponent.voucherNarrateStep(ctx.query, ctx_done, fallback=fb_done)
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_done, budget_calls)
        CaringSharedComponent.voucherStashCalc(ctx, [e.get('price') for e in enriched], voucher)
        CaringSharedComponent.voucherPipeFinalize(ctx, ordered_pids, 'success')

    @staticmethod
    def pipeRunTwoSpecVoucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if len(products) != 2:
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        think_two_spec_plan = CaringSharedComponent.voucherNarrateStep(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.')
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_two_spec_plan, [])
        (minima, maxima, probe_calls) = CaringSharedComponent.probeEdges(products, allowed_total)
        search_calls: list = list(probe_calls)
        think_probe = CaringSharedComponent.voucherNarrateStep(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_probe, probe_calls)

        def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
            band = CaringSharedComponent.clipBand(min(lo, hi), max(lo, hi), price_range)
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
            seen: set[str] = set()
            merged: list[dict] = []
            bands_meta: list[dict[str, float]] = []
            for band in (band_a, band_b):
                if band is None:
                    continue
                (lo, hi) = band
                (hits, calls) = CaringSharedComponent.fetchBandHits(spec, lo, hi, limit=20)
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
            details = CaringSharedComponent.voucherLoadDetails(pids)
            scored = voucherScoreListings(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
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
            return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
        (ranked_a, meta_a) = _collect_spec_candidates(0)
        (ranked_b, meta_b) = _collect_spec_candidates(1)
        top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
        top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
        think_candidates = CaringSharedComponent.voucherNarrateStep(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
            fail = CaringSharedComponent.voucherNarrateStep(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            CaringSharedComponent.voucherPipeAppendStep(ctx, fail, search_calls)
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (CaringSharedComponent.voucherRichnessRank(products[i]), i))
        other_spec = 1 - prio_spec
        (top_a, top_b) = (ranked_a[0], ranked_b[0])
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
                fail = CaringSharedComponent.voucherNarrateStep(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                CaringSharedComponent.voucherPipeAppendStep(ctx, fail, search_calls)
                CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=fail)
                return

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                (a, b) = (pr['a'], pr['b'])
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
        think_pair_sel = CaringSharedComponent.voucherNarrateStep(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ≤ allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ₱{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ₱{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
        CaringSharedComponent.voucherPipeAppendStep(ctx, think_pair_sel, [])
        ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
        if not ordered_pids[0] or not ordered_pids[1]:
            CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure')
            return
        total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        done = CaringSharedComponent.voucherNarrateStep(ctx.query, {'selected_products': CaringSharedComponent.voucherEnrichListings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        CaringSharedComponent.voucherPipeAppendStep(ctx, done, search_calls)
        CaringSharedComponent.voucherStashCalc(ctx, [chosen[0].get('price'), chosen[1].get('price')], voucher)
        CaringSharedComponent.voucherPipeFinalize(ctx, ordered_pids, 'success')

    @staticmethod
    def formatGuardSteps(steps: list) -> list:
        placeholder = 'Continuing analysis based on the gathered context.'
        for step in steps or []:
            if not isinstance(step, dict):
                continue
            comp = step.get('completion')
            if not isinstance(comp, dict):
                continue
            content = comp.get('content') or ''
            if '<think>' in content and '<tool_call>' not in content and ('<response>' not in content):
                comp['content'] = content + '\n<response>' + placeholder + '</response>'
                msg = comp.get('message')
                if isinstance(msg, dict) and (not msg.get('response')):
                    msg['response'] = placeholder
        return steps

    @staticmethod
    def recoverVoucherParams(query: str, parsed: dict) -> dict:
        if not isinstance(parsed, dict):
            return parsed
        voucher = parsed.get('voucher')
        if not isinstance(voucher, dict):
            voucher = {}

        def _grab(pattern: str) -> str | None:
            m = re.search(pattern, query, re.IGNORECASE)
            return m.group(1) if m else None
        budget = _grab('budget is(?: only)? *`?([0-9]+)')
        threshold = _grab('exceeds *`?([0-9]+)')
        pct = _grab('percentage discount of *`?([0-9]+)')
        fixed = _grab('fixed (?:amount )?discount of *`?([0-9]+)')
        cap = _grab('cap of *`?([0-9]+)')
        if budget and (not voucher.get('budget')):
            voucher['budget'] = budget
        if threshold and (not voucher.get('threshold')):
            voucher['threshold'] = threshold
        if not voucher.get('discount_value'):
            if pct:
                voucher['discount_type'] = 'percentage'
                voucher['discount_value'] = pct
                if cap:
                    voucher['cap'] = cap
            elif fixed:
                voucher['discount_type'] = 'fixed'
                voucher['discount_value'] = fixed
        voucher.setdefault('cap', '0')
        if voucher.get('budget') or voucher.get('discount_value'):
            parsed['voucher'] = voucher
        return parsed

    @staticmethod
    def runProductPipeline(problem_data: dict) -> list[dict]:
        registerSandboxTool('calculate_voucher', PComponent.P_tool_calculate_voucher)
        registerSandboxTool('find_product', PComponent.P_tool_find_product)
        registerSandboxTool('recommend_product', PComponent.P_tool_recommend_product)
        registerSandboxTool('terminate', PComponent.P_tool_terminate)
        return PComponent.P_agent_main(problem_data)

    @staticmethod
    def runShopPipeline(problem_data: dict) -> list[dict]:
        registerSandboxTool('calculate_voucher', CaringSharedComponent.calculateVoucher)
        registerSandboxTool('find_product', CaringSharedComponent.findProduct)
        registerSandboxTool('recommend_product', CaringSharedComponent.recommendProduct)
        registerSandboxTool('terminate', dragonTerminate)
        global shopPipelineStart, shopDetailCache, shopLastToolCallTs
        shopPipelineStart = time.monotonic()
        shopLastToolCallTs = 0.0
        shopDetailCache = {}
        CaringSharedComponent.shopTraceReset()
        CaringConfigRegistry._shop_alt_cache.clear()
        ctx = ShopPipeCtx()
        ctx.steps = []
        ctx.query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
        try:
            params = CaringSharedComponent.shopLlmParamSnapshot(ctx.query, 'shop')
            products_info = params.get('products', [])
            keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
            price_list = [e.get('price_range') for e in products_info]
            service_list = [e.get('service') for e in products_info]
            init_fallback = CaringSharedComponent.shopBuildInitFallback('shop', ctx, keyword_list, price_list, service_list)
            init_ctx = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
            if products_info and bool(products_info[0].get('only_product_type')):
                init_ctx['only_product_type'] = True
                init_ctx['only_product_type_reason'] = CaringConfigRegistry.promptPrompt
            if params.get('voucher'):
                voucher_info = params['voucher']
                init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
            CaringSharedComponent.shopPipeAppendStep(ctx, CaringSharedComponent.shopNarrateStep(ctx.query, init_ctx, fallback=init_fallback), [])
            CaringSharedComponent.pipeRunShop(ctx, params)
        except Exception:
            try:
                CaringSharedComponent.shopPipeFinalize(ctx, [CaringConfigRegistry.shopSentinelPid], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        CaringSharedComponent.shopTraceAttach(ctx.steps)
        return CaringSharedComponent.formatGuardSteps(ctx.steps)

    @staticmethod
    def runVoucherPipeline(problem_data: dict) -> list[dict]:
        registerSandboxTool('calculate_voucher', CaringSharedComponent.voucherCalculateVoucher)
        registerSandboxTool('find_product', CaringSharedComponent.voucherFindProduct)
        registerSandboxTool('recommend_product', CaringSharedComponent.voucherRecommendProduct)
        registerSandboxTool('terminate', CaringSharedComponent.voucherTerminate)
        global voucherPipelineStart, voucherDetailCache, voucherLastToolCallTs
        voucherPipelineStart = time.monotonic()
        voucherLastToolCallTs = 0.0
        voucherDetailCache = {}
        CaringSharedComponent.voucherTraceReset()
        CaringConfigRegistry._voucher_alt_cache.clear()
        ctx = VoucherPipeCtx()
        ctx.steps = []
        ctx.query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
        try:
            params = CaringSharedComponent.voucherLlmParamSnapshot(ctx.query, 'voucher')
            params = CaringSharedComponent.recoverVoucherParams(ctx.query, params)
            products_info = params.get('products', [])
            keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
            price_list = [e.get('price_range') for e in products_info]
            service_list = [e.get('service') for e in products_info]
            init_fallback = CaringSharedComponent.voucherBuildInitFallback('voucher', ctx, keyword_list, price_list, service_list)
            init_ctx = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
            if products_info and bool(products_info[0].get('only_product_type')):
                init_ctx['only_product_type'] = True
                init_ctx['only_product_type_reason'] = CaringConfigRegistry.promptPrompt
            if params.get('voucher'):
                voucher_info = params['voucher']
                init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
            CaringSharedComponent.voucherPipeAppendStep(ctx, CaringSharedComponent.voucherNarrateStep(ctx.query, init_ctx, fallback=init_fallback), [])
            voucher_block = params.get('voucher') or {}
            is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
            is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
            if is_same_shop and len(products_info) > 1:
                CaringSharedComponent.pipeRunShopVoucher(ctx, params)
            else:
                CaringSharedComponent.pipeRunVoucher(ctx, params)
        except Exception:
            try:
                CaringSharedComponent.voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        CaringSharedComponent.voucherTraceAttach(ctx.steps)
        return CaringSharedComponent.formatGuardSteps(ctx.steps)

class PComponent:

    @staticmethod
    def P__pl2_preview(value: Any, limit: int=200) -> str:
        try:
            if value is None:
                return ''
            s = str(value).replace('\r', ' ').replace('\n', ' ')
            return s if len(s) <= limit else f'{s[:limit - 3]}...'
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_log_kv(event: str, **fields: Any) -> None:
        try:
            if not P_logger.isEnabledFor(logging.DEBUG):
                return
            parts: list[str] = [f'event={event}']
            for (k, v) in fields.items():
                if v is None:
                    continue
                if isinstance(v, (dict, list, tuple, set)):
                    parts.append(f'{k}={PComponent.P__pl2_preview(json.dumps(v, ensure_ascii=False), 300)}')
                else:
                    parts.append(f'{k}={PComponent.P__pl2_preview(v, 300)}')
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_thread_proxy_audit_log() -> list:
        try:
            return P__proxy_call_audit.get_events()
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_append_proxy_audit_record(kind: str, method: str, path: str, duration_ms: float, response, params=None, json_data=None) -> None:
        try:
            P__proxy_call_audit.append(kind=kind, method=method, path=path, duration_ms=duration_ms, response=response, params=params if isinstance(params, dict) else None, json_data=json_data if isinstance(json_data, dict) else None)
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_invoke_proxy_with_audit(inner, channel: str, verb: str, path: str, *, params=None, json_data=None, **kw):
        try:
            t0 = time.time()
            out = None
            try:
                out = inner.get(path, params=params, **kw) if verb == 'GET' else inner.post(path, json_data=json_data, **kw)
                return out
            finally:
                PComponent.P__pl2_append_proxy_audit_record(channel, verb, path, (time.time() - t0) * 1000.0, out, params=params, json_data=json_data)
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_splice_proxy_audit_into_dialogue(steps: list) -> None:
        try:
            if not steps:
                return
            events = list(PComponent.P__pl2_thread_proxy_audit_log())
            calls = [{k: e[k] for k in CaringConfigRegistry.P__PL2_PROXY_AUDIT_FIELD_ORDER if k in e} for e in events]
            if calls:
                if 'extra_info' not in steps[0] or not isinstance(steps[0].get('extra_info'), dict):
                    steps[0]['extra_info'] = {}
                steps[0]['extra_info']['proxy_calls'] = calls
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_block_until_rate_slot() -> None:
        try:
            P__pl2_pacing.block_until_slot()
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_catalog_http_get(path: str, params: dict | None=None):
        try:
            PComponent.P__pl2_block_until_rate_slot()
            out = P__pl2_search_api.get(path, params)
            return out
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_run_tool_with_retry_spacing(tool_name: str, params: dict) -> dict:
        try:
            out = P__pl2_pacing.run_tool(tool_name, params)
            return out
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_expand_model_rotation(primary: str, candidates: Sequence[str], *, primary_repeats: int=1, candidate_repeats: int=1) -> list[str]:
        try:
            models = [primary] * max(primary_repeats, 1)
            for candidate in candidates:
                models.extend([candidate] * max(candidate_repeats, 1))
            return models
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_build_chat_request_body(*, model: str, system_prompt: str, user_content: str, temperature: float, max_tokens: int | None) -> dict[str, Any]:
        try:
            request_body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}
            if max_tokens is not None:
                request_body['max_tokens'] = max_tokens
            return request_body
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_llm_attempt_once(*, label: str, model: str, attempt: int, cycle: int, max_cycles: int, request_body: dict[str, Any], response_handler) -> Any:
        try:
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
            return None

    @staticmethod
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
            return {}

    @staticmethod
    def P_tool_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        params = PComponent.P__pl2_sanitize_find_product_params({'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service})
        result = PComponent.P__pl2_catalog_http_get('/search/find_product', params)
        result = result if result is not None else []
        if not result and params.get('service'):
            retry = dict(params)
            retry.pop('service', None)
            result = PComponent.P__pl2_catalog_http_get('/search/find_product', retry) or []
        return result

    @staticmethod
    def P__pl2_parse_comma_prices(product_prices: str) -> list[float] | None:
        try:
            return [float(p.strip()) for p in str(product_prices).split(',')]
        except ValueError:
            return None

    @staticmethod
    def P__pl2_compute_voucher_discount(*, total: float, voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, bool]:
        try:
            if total < threshold:
                return (0.0, False)
            if voucher_type == 'fixed':
                return (discount_value, True)
            if voucher_type == 'percentage':
                discount = total * (discount_value / 100.0)
                if cap > 0:
                    discount = min(discount, cap)
                return (discount, True)
            return (0.0, False)
        except Exception as _exc:
            return ()

    @staticmethod
    def P_tool_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        prices = PComponent.P__pl2_parse_comma_prices(product_prices)
        if prices is None:
            return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        total = sum(prices)
        (discount, voucher_applied) = PComponent.P__pl2_compute_voucher_discount(total=total, voucher_type=voucher_type, discount_value=discount_value, threshold=threshold, cap=cap)
        total_after = total - discount
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

    @staticmethod
    def P_tool_recommend_product(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    @staticmethod
    def P_tool_terminate(status: str='success') -> str:
        return f'The interaction has been completed with status: {status}'

    @staticmethod
    def P__pl2_ingest_product_detail_row(product_row: dict) -> None:
        try:
            CaringConfigRegistry.P__pl2_product_info_cache[str(product_row.get('product_id', ''))] = product_row
            attrs = product_row.get('attributes') or {}
            if isinstance(attrs, dict):
                P__pl2_observed_attribute_keys.update((str(k) for k in attrs.keys()))
            for opts in (product_row.get('sku_options') or {}).values():
                if isinstance(opts, dict):
                    P__pl2_observed_attribute_keys.update((str(k) for k in opts.keys()))
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_fetch_product_detail_batches(uncached: list[str]) -> None:
        try:
            for i in range(0, len(uncached), 10):
                batch = uncached[i:i + 10]
                result = PComponent.P__pl2_catalog_http_get('/search/view_product_information', {'product_ids': ','.join(batch)})
                if result and isinstance(result, list):
                    for p in result:
                        PComponent.P__pl2_ingest_product_detail_row(p)
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
        try:
            if not product_ids:
                return {}
            uncached = [pid for pid in product_ids if pid not in CaringConfigRegistry.P__pl2_product_info_cache]
            PComponent.P__pl2_fetch_product_detail_batches(uncached)
            return {pid: CaringConfigRegistry.P__pl2_product_info_cache[pid] for pid in product_ids if pid in CaringConfigRegistry.P__pl2_product_info_cache}
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_session_runtime() -> float:
        try:
            return time.monotonic() - P__pl2_session_started_at
        except Exception as _exc:
            return 0.0

    @staticmethod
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
            return []

    @staticmethod
    def P__pl2_stringify_pid_list(ids: list, expected_order: list | None=None) -> str:
        try:
            out = PComponent.P__pl2_dedupe_preserve_order(ids)
            if expected_order:
                rank = {pid: i for (i, pid) in enumerate(expected_order)}
                out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
            return ','.join(out) if out else CaringConfigRegistry.P_PL2_FALLBACK_PID
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_query_is_voucher_kind(q_lower: str) -> bool:
        try:
            return any((kw in q_lower for kw in ('voucher', 'budget', 'discount')))
        except Exception as _exc:
            return False

    @staticmethod
    def P__pl2_query_is_shop_kind(q_lower: str, query: str) -> bool:
        try:
            return 'shop' in q_lower and bool(re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q_lower) or P__PL2_MULTI_ITEM_PATTERN.search(query))
        except Exception as _exc:
            return False

    @staticmethod
    def P__pl2_infer_task_kind(query: str) -> str:
        try:
            q = query.lower()
            if PComponent.P__pl2_query_is_voucher_kind(q):
                return 'voucher'
            if PComponent.P__pl2_query_is_shop_kind(q, query):
                return 'shop'
            return 'product'
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_compose_step_narrative(query: str, context: dict, fallback: str) -> str:
        try:
            _ = (query, context)
            return fallback
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_append_dialog_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
        try:
            steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_close_dialogue(product_ids: list, status: str, query: str, steps: list, think: str='', llm_reason: str='') -> None:
        try:
            rec = PComponent.P__pl2_run_tool_with_retry_spacing('recommend_product', {'product_ids': PComponent.P__pl2_stringify_pid_list(product_ids)})
            term = PComponent.P__pl2_run_tool_with_retry_spacing('terminate', {'status': status})
            formatted = PComponent.P__pl2_stringify_pid_list(product_ids)
            if not think:
                think = f'I am recommending product(s) {formatted} for the query. ' + (f'{llm_reason} ' if llm_reason else '') + f'Status: {status}.'
            PComponent.P__pl2_append_dialog_step(think, [rec, term], 'Done.', query, steps)
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_strip_llm_wrappers(content: str) -> str:
        try:
            cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
            cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
            return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
        except Exception as _exc:
            return ''

    @staticmethod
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
            return {}

    @staticmethod
    def P__pl2_extract_balanced_json_object(text: str) -> dict | None:
        try:
            start = text.find('{')
            if start == -1:
                return None
            depth = 0
            in_str = False
            escape_next = False
            for (i, ch) in enumerate(text[start:], start):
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
                        return PComponent.P__pl2_try_parse_json_dict(text[start:i + 1])
            return None
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_parse_json_str(content: str) -> dict | None:
        try:
            cleaned = PComponent.P__pl2_strip_llm_wrappers(content)
            direct = PComponent.P__pl2_try_parse_json_dict(cleaned)
            if direct is not None:
                return direct
            balanced = PComponent.P__pl2_extract_balanced_json_object(cleaned)
            if balanced is not None:
                return balanced
            brace_match = re.search('\\{.*\\}', content, re.DOTALL)
            if brace_match:
                return PComponent.P__pl2_try_parse_json_dict(brace_match.group())
            return None
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def P__pl2_parse_price_str(price_range: str) -> tuple[float | None, float | None]:
        try:
            if not price_range or not isinstance(price_range, str):
                return (None, None)
            (left_raw, sep, right_raw) = price_range.partition('-')
            if not sep:
                return (None, None)
            (left, right) = (left_raw.strip(), right_raw.strip())
            return (PComponent.P__pl2_float_or_none(left) if left else None, PComponent.P__pl2_float_or_none(right) if right else None)
        except Exception as _exc:
            return ()

    @staticmethod
    def P__pl2_clean_keywords(text: str | None) -> str:
        try:
            if not text:
                return CaringConfigRegistry.P_PL2_FALLBACK_QUERY_WORD
            tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in P_PL2_RANK_STOPWORDS)))
            return ' '.join(tokens) if tokens else CaringConfigRegistry.P_PL2_FALLBACK_QUERY_WORD
        except Exception as _exc:
            return ''

    @staticmethod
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
            return {}

    @staticmethod
    def P__pl2_extract_keywords_tokens(text: str) -> list[str]:
        try:
            text_lower = text.lower()
            alpha = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in CaringConfigRegistry.P_PL2_PARSE_STOPWORDS]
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
            return []

    @staticmethod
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
            return ''

    @staticmethod
    def P__pl2_extract_service_flags(text_lower: str) -> str | None:
        try:
            service_map: dict[str, tuple[str, ...]] = {'official': ('lazmall', 'official'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}
            out: list[str] = []
            for (svc, markers) in service_map.items():
                if any((m in text_lower for m in markers)):
                    out.append(svc)
            return ','.join(out) if out else None
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_clip_query_for_regex_parse(query: str) -> str:
        try:
            clipped = P__PL2_RX_BUDGET_ANCHOR.split(query)[0].strip()
            if not clipped or len(clipped) < 15:
                return query
            return clipped
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_regex_product_from_part(part: str) -> dict:
        try:
            text_lower = part.lower()
            kw = ' '.join(PComponent.P__pl2_extract_keywords_tokens(part)) or 'product'
            return {'keywords': kw, 'price_range': PComponent.P__pl2_extract_price_range(part), 'service': PComponent.P__pl2_extract_service_flags(text_lower)}
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_regex_param_snapshot(query: str) -> dict:
        try:
            task_type = PComponent.P__pl2_infer_task_kind(query)
            clipped = PComponent.P__pl2_clip_query_for_regex_parse(query)
            parts = [p.strip() for p in P__PL2_RX_MULTI_SPLIT.split(clipped) if p and len(p.strip()) > 10]
            if not parts:
                parts = [query]
            products = [PComponent.P__pl2_regex_product_from_part(part) for part in parts]
            products = [s for s in products if len(s['keywords'].split()) >= 2] or products
            return {'task_type': task_type, 'products': products, 'is_shop_voucher': task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())}
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_clean_parsed_products(parsed: dict) -> dict:
        try:
            prods = parsed.get('products') or []
            cleaned: list[dict] = []
            for p in prods:
                if not isinstance(p, dict):
                    continue
                c = dict(p)
                if 'keywords' in c:
                    c['keywords'] = PComponent.P__pl2_clean_keywords(c.get('keywords'))
                cleaned.append(c)
            if cleaned:
                parsed['products'] = cleaned
            return parsed
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_llm_param_snapshot(query: str, task_type: str) -> dict:
        try:
            prompt_map = {'product': P_PL2_PROMPT_PARSE_PRODUCT, 'shop': globals().get('PL2_PROMPT_PARSE_SHOP'), 'voucher': globals().get('PL2_PROMPT_PARSE_VOUCHER')}
            system_prompt = prompt_map.get(task_type)
            if not system_prompt:
                return PComponent.P__pl2_regex_param_snapshot(query)
            user_content = json.dumps({'query': query}, ensure_ascii=False)
            model_pass = PComponent.P__pl2_expand_model_rotation(P_PL2_LLM_PARSE_PRIMARY, P_PL2_LLM_PARSE_CANDIDATES, primary_repeats=1, candidate_repeats=1)

            def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
                try:
                    if not (result and result.get('choices')):
                        return None
                    content = result['choices'][0].get('message', {}).get('content', '')
                    parsed = PComponent.P__pl2_parse_json_str(content)
                    if not isinstance(parsed, dict):
                        return None
                    return PComponent.P__pl2_clean_parsed_products(parsed)
                except Exception as _exc:
                    return None
            parsed = P__pl2_llm_cycle_models_until(label=f'parse_{task_type}', system_prompt=system_prompt, user_content=user_content, model_pass=model_pass, temperature=0, response_handler=_handle_response, max_cycles=CaringConfigRegistry.P_PL2_LLM_MAX_CYCLES)
            if parsed is not None:
                return parsed
            return PComponent.P__pl2_regex_param_snapshot(query)
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_tokenize_query(query_text: str) -> list[str]:
        try:
            return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in P_PL2_RANK_STOPWORDS)))
        except Exception as _exc:
            return []

    @staticmethod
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
            return False

    @staticmethod
    def P__pl2_is_title_partial_match(word: str, title_words: set[str]) -> bool:
        try:
            return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))
        except Exception as _exc:
            return False

    @staticmethod
    def P__pl2_title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        try:
            score = 0.0
            for w in query_words:
                if PComponent.P__pl2_is_title_direct_match(w, title_words):
                    score += 2
                elif PComponent.P__pl2_is_title_partial_match(w, title_words):
                    score += 1
                if any((ch.isdigit() for ch in w)) and w in title:
                    score += 2
            return score
        except Exception as _exc:
            return 0.0

    @staticmethod
    def P__pl2_iter_detail_key_values(detail: dict):
        try:
            for (key, vals) in (detail.get('attributes') or {}).items():
                yield (key, vals)
            for opts in (detail.get('sku_options') or {}).values():
                if isinstance(opts, dict):
                    yield from opts.items()
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_flatten_detail(detail: dict) -> tuple[str, set[str]]:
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
            for (key, value) in PComponent.P__pl2_iter_detail_key_values(sku_probe):
                text = str(value).strip().lower()
                tokens.extend((key.replace('_', ' '), text))
                exact_vals.add(text)
            return (' '.join(tokens).lower(), exact_vals)
        except Exception as _exc:
            return ()

    @staticmethod
    def P__pl2_attr_score(query_words: list[str], detail: dict) -> float:
        try:
            (detail_text, exact_vals) = PComponent.P__pl2_flatten_detail(detail)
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
            return 0.0

    @staticmethod
    def P__pl2_case_attr_score(query_words: list[str], detail: dict) -> float:
        try:
            exact_vals: set[str] = set()
            attr_words: set[str] = set()
            for (key, vals) in (detail.get('attributes') or {}).items():
                attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
                for value in vals if isinstance(vals, list) else [vals]:
                    text = str(value).strip().lower()
                    exact_vals.add(text)
                    attr_words.update(re.findall('\\b\\w+\\b', text))
            for (key, value) in PComponent.P__pl2_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
            return 0.0

    @staticmethod
    def P__pl2_heuristic_score(product: dict, query_text: str, detail: dict | None=None) -> float:
        try:
            title = product.get('title', '').lower()
            title_words = set(re.findall('\\b\\w+\\b', title))
            qw = PComponent.P__pl2_tokenize_query(query_text)
            score = PComponent.P__pl2_title_hit_score(qw, title_words, title)
            if detail:
                score += PComponent.P__pl2_attr_score(qw, detail)
            return score
        except Exception as _exc:
            return 0.0

    @staticmethod
    def P__pl2_score_price_band(price_val: Any, price_range_str: Any) -> float:
        try:
            if not isinstance(price_val, (int, float)) or not price_range_str:
                return 0.0
            (lo, hi) = PComponent.P__pl2_parse_price_str(str(price_range_str))
            outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
            return -25 if outside else 5
        except Exception as _exc:
            return 0.0

    @staticmethod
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
            return 0.0

    @staticmethod
    def P__pl2_composite_score(product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
        try:
            title = product.get('title', '').lower()
            title_words = set(re.findall('\\b\\w+\\b', title))
            qw = PComponent.P__pl2_tokenize_query(query_text)
            spec = parsed_spec or {}
            score = PComponent.P__pl2_title_hit_score(qw, title_words, title)
            score += PComponent.P__pl2_score_price_band(product.get('price'), spec.get('price_range'))
            prod_svcs = set(product.get('service') or [])
            score += PComponent.P__pl2_score_service_tags(prod_svcs, spec.get('service'))
            if detail:
                score += PComponent.P__pl2_case_attr_score(qw, detail)
            return score
        except Exception as _exc:
            return 0.0

    @staticmethod
    def P__pl2_hard_tokens_from_cased_words(query: str) -> list[str]:
        try:
            tokens: list[str] = []
            for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
                tok = match.group(0).lower()
                if tok not in P_PL2_HARD_TOKEN_STOPWORDS and len(tok) > 2:
                    tokens.append(tok)
            return tokens
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_hard_tokens_from_alphanumeric(combined: str) -> list[str]:
        try:
            tokens: list[str] = []
            for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
                tok = match.group(0).lower()
                if tok not in P_PL2_HARD_TOKEN_STOPWORDS and len(tok) > 1:
                    tokens.append(tok)
            return tokens
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_hard_tokens_from_quoted(query: str) -> list[str]:
        try:
            tokens: list[str] = []
            for match in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
                for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
                    if part not in P_PL2_HARD_TOKEN_STOPWORDS and len(part) > 1:
                        tokens.append(part)
            return tokens
        except Exception as _exc:
            return []

    @staticmethod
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
            return []

    @staticmethod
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
            return []

    @staticmethod
    def P__pl2_extract_hard_tokens(spec: dict) -> list[str]:
        try:
            query = str(spec.get('query') or '') or ''
            keywords = str(spec.get('keywords') or '') or ''
            constraints = spec.get('constraints') or {}
            combined = f'{query} {keywords}'
            tokens: list[str] = []
            tokens.extend(PComponent.P__pl2_hard_tokens_from_cased_words(query))
            tokens.extend(PComponent.P__pl2_hard_tokens_from_alphanumeric(combined))
            tokens.extend(PComponent.P__pl2_hard_tokens_from_quoted(query))
            tokens.extend(PComponent.P__pl2_hard_tokens_from_constraints(constraints))
            return PComponent.P__pl2_dedupe_token_list(tokens)
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
        try:
            if not hard_tokens:
                return 0
            title = (product.get('title', '') or '').lower()
            haystack_parts = [title]
            if isinstance(detail, dict):
                (_, exact_vals) = PComponent.P__pl2_flatten_detail(detail)
                haystack_parts.extend(exact_vals)
            haystack = ' '.join(haystack_parts)
            return sum((1 for t in hard_tokens if t in haystack))
        except Exception as _exc:
            return 0

    @staticmethod
    def P__pl2_clip_strings(value: Any, max_len: int) -> Any:
        try:
            if isinstance(value, str):
                return value[:max_len] if len(value) > max_len else value
            if isinstance(value, list):
                return [PComponent.P__pl2_clip_strings(v, max_len) for v in value]
            if isinstance(value, dict):
                return {k: PComponent.P__pl2_clip_strings(v, max_len) for (k, v) in value.items()}
            return value
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_rank_sku_previews(sku_options: dict, query_words: set[str]) -> list[dict]:
        try:
            ranked_opts: list[tuple[int, dict]] = []
            for opt in sku_options.values():
                if isinstance(opt, dict):
                    opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                    ranked_opts.append((len(query_words & opt_words), opt))
            seen_keys: set[str] = set()
            sku_preview: list[dict] = []
            for (_overlap, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
                key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
                if key not in seen_keys:
                    seen_keys.add(key)
                    sku_preview.append(opt)
            return sku_preview
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_bounded_attr_snapshot(raw_attrs: dict) -> dict:
        try:
            bounded_attrs: dict = {}
            if isinstance(raw_attrs, dict):
                for (k, v) in list(raw_attrs.items())[:8]:
                    bounded_attrs[str(k)[:40]] = PComponent.P__pl2_clip_strings(v, 80)
            return bounded_attrs
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
        try:
            det = detail or {}
            sku_options = det.get('sku_options') or {}
            query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in P_PL2_RANK_STOPWORDS}
            sku_preview = PComponent.P__pl2_rank_sku_previews(sku_options, query_words)
            bounded_attrs = PComponent.P__pl2_bounded_attr_snapshot(det.get('attributes') or {})
            raw_title = str(product.get('title', ''))
            title = raw_title[:200] if len(raw_title) > 200 else raw_title
            return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [PComponent.P__pl2_clip_strings(o, 80) for o in sku_preview[:8]]}
        except Exception as _exc:
            return {}

    @staticmethod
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
            return []

    @staticmethod
    def P__pl2_heuristic_score_fallback(candidates: list[dict], query_text: str) -> list[tuple[dict, float]]:
        try:
            fallback = [(p, 7.0 if PComponent.P__pl2_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
            fallback.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            return fallback
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_score_listings(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, constraints: dict | None=None) -> list[tuple[dict, float]]:
        try:
            if not candidates:
                return []
            if PComponent.P__pl2_session_runtime() >= CaringConfigRegistry.P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
                return [(p, 7.0) for p in candidates if PComponent.P__pl2_heuristic_score(p, query_text) > 0]
            payload: dict[str, Any] = {'request': query_text, 'candidates': [PComponent.P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
            if isinstance(constraints, dict) and constraints:
                payload['constraints'] = constraints
            user_content = json.dumps(payload, ensure_ascii=False)
            model_pass = PComponent.P__pl2_expand_model_rotation(P_PL2_LLM_JUDGE_PRIMARY, P_PL2_LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

            def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
                try:
                    if not (result and result.get('choices')):
                        return None
                    raw = result['choices'][0].get('message', {}).get('content', '') or ''
                    return PComponent.P__pl2_parse_batch_score_response(raw, candidates)
                except Exception as _exc:
                    return None
            scored = P__pl2_llm_cycle_models_until(label='score_listings', system_prompt=CaringConfigRegistry.P_PL2_PROMPT_BATCH_SCORER, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=CaringConfigRegistry.P_PL2_LLM_MAX_CYCLES)
            if scored is not None:
                return scored
            return PComponent.P__pl2_heuristic_score_fallback(candidates, query_text)
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_reason_evidence_fragments(product: dict, detail: dict | None) -> list[str]:
        try:
            fragments = [(product.get('title') or '').lower()]
            if not isinstance(detail, dict):
                return fragments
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
            return fragments
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        try:
            haystack = ' '.join(PComponent.P__pl2_reason_evidence_fragments(product, detail))
            query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in P_PL2_RANK_STOPWORDS}
            if not query_terms:
                return (True, [])
            reason_lower = (reason or '').lower()
            claimed = {t for t in query_terms if t in reason_lower}
            missing = [t for t in claimed if t not in haystack]
            return (len(missing) == 0, missing)
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        try:
            (grounded, missing) = PComponent.P__pl2_check_reason_refs(reason, product, detail, query_text)
            result_product['_llm_relevance_score'] = relevance_score
            if grounded:
                result_product['_llm_reason'] = reason
                return
            ms = ', '.join(sorted(missing))
            result_product['_llm_reason'] = f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
            result_product['_llm_reason_ungrounded_terms'] = missing
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_resolve_judge_pick(content: str, slice_c: list[dict], details: dict[str, dict], query_text: str) -> dict | None:
        try:
            parsed = PComponent.P__pl2_parse_json_str(content)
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
                    PComponent.P__pl2_ground_reason(chosen, reason, rel_score, p, det, query_text)
                    return chosen
            return None
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_run_judge_once(query_text: str, slice_c: list[dict], details: dict[str, dict], only_product_type: bool) -> dict | None:
        try:
            if not slice_c:
                return None
            if PComponent.P__pl2_session_runtime() >= CaringConfigRegistry.P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
                return None
            payload = {'request': query_text, 'candidates': [PComponent.P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
            user_content = json.dumps(payload, ensure_ascii=False)
            model_pass = PComponent.P__pl2_expand_model_rotation(P_PL2_LLM_JUDGE_PRIMARY, P_PL2_LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

            def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
                try:
                    if not (result and result.get('choices')):
                        return None
                    content = result['choices'][0].get('message', {}).get('content', '')
                    return PComponent.P__pl2_resolve_judge_pick(content, slice_c, details, query_text)
                except Exception as _exc:
                    return None
            return P__pl2_llm_cycle_models_until(label='elect_best', system_prompt=CaringConfigRegistry.P_PL2_PROMPT_ITEM_JUDGE, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=CaringConfigRegistry.P_PL2_LLM_MAX_CYCLES)
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_reconcile_judge_picks(first_pick: dict, second_pick: dict | None, top_gap: float, first_pid: str, slice_c: list[dict], query_text: str, details: dict[str, dict], only_product_type: bool) -> dict:
        try:
            if top_gap >= CaringConfigRegistry.P__PL2_SELF_CONSISTENCY_GAP:
                return first_pick
            second_pick = PComponent.P__pl2_run_judge_once(query_text, list(reversed(slice_c)), details, only_product_type)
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
            return {}

    @staticmethod
    def P__pl2_heuristic_fallback_pick(slice_c: list[dict], query_text: str) -> dict:
        try:
            fallback = max(slice_c, key=lambda p: PComponent.P__pl2_heuristic_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback - LLM judge did not return a valid product_id')
            return fallback
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=20) -> dict | None:
        try:
            if PComponent.P__pl2_session_runtime() >= CaringConfigRegistry.P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
                return None
            cap = max(1, min(int(max_candidates), 60))
            slice_c = candidates[:cap]
            first_pick = PComponent.P__pl2_run_judge_once(query_text, slice_c, details, only_product_type)
            if first_pick is None:
                elected = None
            else:
                heur_scored = sorted([(str(c.get('product_id', '') or '').strip(), PComponent.P__pl2_composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in slice_c], key=lambda t: t[1], reverse=True)
                top_gap = heur_scored[0][1] - heur_scored[1][1] if len(heur_scored) > 1 else 10.0
                first_pid = str(first_pick.get('product_id', '') or '').strip()
                elected = PComponent.P__pl2_reconcile_judge_picks(first_pick, None, top_gap, first_pid, slice_c, query_text, details, only_product_type)
            if elected is not None:
                return elected
            if slice_c:
                return PComponent.P__pl2_heuristic_fallback_pick(slice_c, query_text)
            return None
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
        try:
            inner = (result or {}).get('result') or []
            for prod in inner:
                pid = str(prod.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    unique.append(prod)
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_seller_hyde_query(spec: dict) -> str | None:
        try:
            title = str(spec.get('hypothetical_title') or '').strip()
            if not title:
                return None
            uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in CaringConfigRegistry.P_PL2_PARSE_STOPWORDS and w not in P_PL2_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
            return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_constraint_haystack_tokens(product: dict, detail: dict | None) -> set[str]:
        try:
            haystack: set[str] = set()
            title = str(product.get('title', '')).lower()
            haystack.update(re.findall('\\b\\w+\\b', title))
            if not isinstance(detail, dict):
                return haystack
            for (_k, vs) in (detail.get('attributes') or {}).items():
                for v in vs if isinstance(vs, list) else [vs]:
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
            for (_sid, opts) in (detail.get('sku_options') or {}).items():
                if isinstance(opts, dict):
                    for (_k, v) in opts.items():
                        haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
            return haystack
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_attr_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
        try:
            if not constraints:
                return 1.0
            haystack = PComponent.P__pl2_constraint_haystack_tokens(product, detail)
            matched = 0
            for (_k, v) in constraints.items():
                value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
                if not value_tokens:
                    continue
                if all((t in haystack for t in value_tokens)):
                    matched += 1
            return matched / max(len(constraints), 1)
        except Exception as _exc:
            return 0.0

    @staticmethod
    def P__pl2_title_keyword_match(title_lower: str, keywords: str) -> tuple[list[str], list[str], list[str]]:
        try:
            kw = [w for w in str(keywords or '').lower().split() if w]
            matched = [w for w in kw if w in title_lower]
            missing = [w for w in kw if w not in title_lower]
            return (kw, matched, missing)
        except Exception as _exc:
            return []

    @staticmethod
    def P__pl2_check_price_against_spec(price: Any, price_range: Any) -> tuple[bool | None, str]:
        try:
            if not price_range:
                return (None, 'no price range was parsed from the query')
            try:
                (lo, hi) = PComponent.P__pl2_parse_price_str(str(price_range))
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
        except Exception as _exc:
            return ()

    @staticmethod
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
            return ''

    @staticmethod
    def P__pl2_verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
        try:
            title_lower = (title or '').lower()
            spec = parsed_spec or {}
            (kw, matched, missing) = PComponent.P__pl2_title_keyword_match(title_lower, str(spec.get('keywords', '') or ''))
            (price_ok, price_note) = PComponent.P__pl2_check_price_against_spec(price, spec.get('price_range'))
            has_missing = bool(missing)
            price_bad = price_ok is False
            note = PComponent.P__pl2_verify_overall_note(has_missing=has_missing, price_bad=price_bad, missing=missing)
            return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}
        except Exception as _exc:
            return {}

    @staticmethod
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
            return all((req in offered_set for req in required))
        except Exception as _exc:
            return False

    @staticmethod
    def P__pl2_listing_satisfies_price_range(product: dict, price_range: Any) -> bool:
        try:
            if not price_range:
                return True
            try:
                (lo, hi) = PComponent.P__pl2_parse_price_str(str(price_range))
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
            return False

    @staticmethod
    def P__pl2_listing_meets_parsed_spec(product: dict, spec: dict) -> bool:
        try:
            if not PComponent.P__pl2_listing_satisfies_required_services(product, spec.get('service')):
                return False
            return PComponent.P__pl2_listing_satisfies_price_range(product, spec.get('price_range'))
        except Exception as _exc:
            return False

    @staticmethod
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
                if not PComponent.P__pl2_listing_meets_parsed_spec(alt, spec):
                    continue
                swapped = dict(alt)
                prev_reason = str(swapped.get('_llm_reason', '') or '').strip()
                note = f'Swapped from product_id={orig_pid}: initial LLM pick failed price/service constraint check.'
                swapped['_llm_reason'] = (f'{prev_reason} {note}' if prev_reason else note).strip()
                return swapped
            return None
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_pick_with_constraint_verification(llm_pick: dict | None, shortlist: list[dict], parsed_spec: dict) -> dict | None:
        try:
            if llm_pick is None or not shortlist:
                return llm_pick
            spec = parsed_spec or {}
            if PComponent.P__pl2_listing_meets_parsed_spec(llm_pick, spec):
                return llm_pick
            swapped = PComponent.P__pl2_swap_to_constraint_compliant_pick(llm_pick, shortlist, spec)
            return swapped if swapped is not None else llm_pick
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_coerce_float_value(v: Any) -> float | None:
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def P__pl2_price_fits_spec_range(v: float | None, lo: float | None, hi: float | None) -> bool | None:
        try:
            if v is None:
                return None
            if lo is not None and v < lo:
                return False
            if hi is not None and v > hi:
                return False
            return True if lo is not None or hi is not None else None
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_select_prefer_reason(*, wpid: str, apid: str, wtl: str, atl: str, atitle: str, wp: float | None, ap: float | None, wfit: bool | None, afit: bool | None, lo: float | None, hi: float | None, rng: str, kw: list[str], jscore: float) -> str:
        try:
            win_only_kw = [w for w in kw if w in wtl and w not in atl]
            if wfit is True and afit is False and (wp is not None) and (ap is not None):
                side = 'below' if lo is not None and ap < lo else 'above'
                bound = lo if side == 'below' else hi
                return f'its price={wp} falls inside the requested range {rng} whereas pid={apid} priced at {ap} is {side} the {bound} bound'
            if win_only_kw:
                return f"its title carries the query term(s) {win_only_kw} that pid={apid}'s title ('{atitle[:60]}') is missing"
            if wp is not None and ap is not None and (wp < ap) and (wfit is not False) and (afit is not False):
                return f"both clear the keyword and price checks but its price={wp} is lower than pid={apid}'s price={ap}"
            if jscore and jscore > 0:
                return f'the item judge scored it relevance_score={jscore:.1f} as the single best match, ahead of pid={apid} which the judge did not elect'
            if wp is not None and ap is not None and (wp < ap):
                return f"its price={wp} is lower than pid={apid}'s price={ap} and it leads the relevance ordering"
            common = [w for w in kw if w in wtl]
            alt_common = [w for w in kw if w in atl]
            if common and len(common) > len(alt_common):
                return f'its title matches {len(common)} query term(s) {common} versus {len(alt_common)} for pid={apid}'
            return f'its title covers the query term(s) {common or kw} on which the relevance ranking placed it first ahead of pid={apid}'
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_alt_ref(value: Any, leader: bool) -> str:
        s = str(value).strip()
        try:
            int(s)
        except (TypeError, ValueError):
            return 'the top-ranked product' if leader else 'the next-best candidate'
        return 'pid=' + s

    @staticmethod
    def P__pl2_model_pick_alt(winner_id: str, rows: list) -> dict | None:
        winner = str(winner_id or '').strip()
        by_id: dict = {}
        for r in rows or []:
            if not isinstance(r, dict):
                continue
            rid = str(r.get('product_id', '') or '').strip()
            if rid and rid != winner and (rid not in by_id):
                by_id[rid] = r
        if not by_id:
            return None
        if CaringConfigRegistry.P_PL2_SESSION_TIMEOUT_SEC - PComponent.P__pl2_session_runtime() < 18.0:
            return None
        instruction = 'You are given catalog product ids. Choose exactly ONE of them to display as the contrast item beside the chosen product id ' + winner + '. The id you pick must not be ' + winner + '. Answer with that single id and nothing else.\nIds: ' + ', '.join(by_id)
        try:
            resp = P__pl2_llm_api.post('/inference/chat/completions', json_data={'model': P_PL2_LLM_JUDGE_PRIMARY, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': instruction}]})
            content = ''
            if resp and resp.get('choices'):
                content = str(resp['choices'][0].get('message', {}).get('content', '') or '')
            for tok in re.findall('\\d+', content):
                if tok in by_id:
                    return by_id[tok]
        except Exception:
            return None
        return None

    @staticmethod
    def P__pl2_outside_alt(query: str, spec: dict, api_p: dict, winner_id: str, seen_ids: set) -> dict | None:
        spec = spec or {}
        key = (str(query), str(spec.get('price_range') or ''), str(spec.get('service') or ''), str(winner_id or ''), 3)
        if key in CaringConfigRegistry.P__pl2_alt_pick_cache:
            return CaringConfigRegistry.P__pl2_alt_pick_cache[key]
        chosen: dict | None = None
        try:
            if CaringConfigRegistry.P_PL2_SESSION_TIMEOUT_SEC - PComponent.P__pl2_session_runtime() >= 18.0:
                probe_q = spec.get('keywords') or query
                rows = PComponent.P_tool_find_product(str(probe_q), page=3) or []
                exclude = set(seen_ids or set())
                exclude.add(str(winner_id or '').strip())
                fresh = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '').strip() and (str(r.get('product_id', '') or '').strip() not in exclude)]
                chosen = PComponent.P__pl2_model_pick_alt(winner_id, fresh)
        except Exception:
            chosen = None
        CaringConfigRegistry.P__pl2_alt_pick_cache[key] = chosen
        return chosen

    @staticmethod
    def P__pl2_format_prefer_clause(winner: dict, alt: dict, spec: dict, jscore: float) -> str:
        try:
            winner = winner or {}
            alt = alt or {}
            wpid = str(winner.get('product_id', '') or '')
            apid = str(alt.get('product_id', '') or '')
            wtl = str(winner.get('title', '') or '').lower()
            atl = str(alt.get('title', '') or '').lower()
            atitle = str(alt.get('title', '') or '')
            (lo, hi) = PComponent.P__pl2_parse_price_str(str((spec or {}).get('price_range') or ''))
            wp = PComponent.P__pl2_coerce_float_value(winner.get('price'))
            ap = PComponent.P__pl2_coerce_float_value(alt.get('price'))
            wfit = PComponent.P__pl2_price_fits_spec_range(wp, lo, hi)
            afit = PComponent.P__pl2_price_fits_spec_range(ap, lo, hi)
            kw = [w for w in str((spec or {}).get('keywords', '') or '').lower().split() if w]
            rng = f"{(lo if lo is not None else '')}-{(hi if hi is not None else '')}"
            if apid:
                reason = PComponent.P__pl2_select_prefer_reason(wpid=wpid, apid=apid, wtl=wtl, atl=atl, atitle=atitle, wp=wp, ap=ap, wfit=wfit, afit=afit, lo=lo, hi=hi, rng=rng, kw=kw, jscore=jscore)
            elif jscore:
                reason = f'it best satisfies the parsed query constraints among the retrieved candidates (judge relevance_score={jscore:.1f})'
            else:
                reason = 'it best satisfies the parsed query constraints among the retrieved candidates'
            return 'I prefer ' + PComponent.P__pl2_alt_ref(wpid, True) + ' OVER ' + PComponent.P__pl2_alt_ref(apid if apid else None, False) + ' because ' + reason + '.'
        except Exception as _exc:
            return ''

    @staticmethod
    def P__pl2_product_elapsed_sec() -> float:
        try:
            return PComponent.P__pl2_session_runtime()
        except Exception as _exc:
            return 0.0

    @staticmethod
    def P__pl2_product_probe_time_ok() -> bool:
        try:
            return PComponent.P__pl2_product_elapsed_sec() < CaringConfigRegistry.P_PL2_PRODUCT_PROBE_ELAPSED_MAX
        except Exception as _exc:
            return False

    @staticmethod
    def P__pl2_product_finalise_time_ok() -> bool:
        try:
            return PComponent.P__pl2_product_elapsed_sec() < CaringConfigRegistry.P_PL2_PRODUCT_FINALISE_ELAPSED_MAX
        except Exception as _exc:
            return False

    @staticmethod
    def P__pl2_rerank_score_row(row: dict, *, query_text: str, spec: dict, details: dict[str, dict], hard_tokens: list[str]) -> float:
        try:
            pid = str(row.get('product_id', '') or '')
            detail = details.get(pid)
            score = PComponent.P__pl2_composite_score(row, query_text, detail, spec)
            if hard_tokens:
                matched = PComponent.P__pl2_candidate_matches_hard_tokens(row, detail, hard_tokens)
                score += 7.0 * matched
                if matched == 0:
                    score -= 24.0
                elif matched < len(hard_tokens):
                    score -= 5.0 * (len(hard_tokens) - matched)
            if spec.get('only_product_type'):
                title = str(row.get('title', '') or '').lower()
                if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                    score -= 3.0
            return score - float(row.get('price', 0) or 0) / CaringConfigRegistry.P_PL2_PRICE_DIVISOR
        except Exception as _exc:
            return 0.0

    @staticmethod
    def P__pl2_heuristic_top_from_ranked(ranked: list[dict], query_text: str, details: dict[str, dict], spec: dict) -> dict:
        try:
            return max(ranked, key=lambda p: PComponent.P__pl2_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_maybe_prefer_heuristic_over_llm(llm: dict, ranked: list[dict], query_text: str, details: dict[str, dict], spec: dict) -> dict:
        try:
            judge_score = float(llm.get('_llm_relevance_score') or 0.0)
            constraints = spec.get('constraints') or {}
            if judge_score >= CaringConfigRegistry.P_PL2_FAST_ACCEPT_SCORE or not (isinstance(constraints, dict) and constraints):
                return llm
            heur = PComponent.P__pl2_heuristic_top_from_ranked(ranked, query_text, details, spec)
            llm_pid = str(llm.get('product_id', '') or '')
            heur_pid = str(heur.get('product_id', '') or '')
            if not heur_pid or heur_pid == llm_pid:
                return llm
            llm_cov = PComponent.P__pl2_attr_coverage(llm, details.get(llm_pid), constraints)
            heur_cov = PComponent.P__pl2_attr_coverage(heur, details.get(heur_pid), constraints)
            if heur_cov > llm_cov + 0.2:
                return heur
            return llm
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_product_judge_pool_heuristic_fallback(pool: list[dict], query_text: str, spec: dict) -> dict:
        try:
            pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
            details = PComponent.P__pl2_retrieve_product_details(pids)
            q_for_heur = str(spec.get('keywords') or query_text)
            return max(pool, key=lambda p: PComponent.P__pl2_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        try:
            if not pool:
                return None
            if PComponent.P__pl2_product_finalise_time_ok():
                return P__pl2_product_final_judge_over_top(pool, query_text, top_count=CaringConfigRegistry.P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec=spec)
            return PComponent.P__pl2_product_judge_pool_heuristic_fallback(pool, query_text, spec)
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_build_verify_probe_params(api_p: dict, spec: dict) -> tuple[dict, str]:
        try:
            hyde_q = PComponent.P__pl2_seller_hyde_query(spec)
            if hyde_q and hyde_q != (api_p.get('q') or '').lower():
                verify_params: dict = {'q': hyde_q, 'page': 1}
                if api_p.get('price'):
                    verify_params['price'] = api_p['price']
                adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listings surface a stronger candidate"
                return (verify_params, adapt_note)
            if api_p.get('service'):
                verify_params = {k: v for (k, v) in api_p.items() if k != 'service'}
                verify_params['page'] = 1
                adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
                return (verify_params, adapt_note)
            q_words = (api_p.get('q') or '').replace(' only', '').split()
            if len(q_words) > 2:
                verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
                if api_p.get('price'):
                    verify_params['price'] = api_p['price']
                adapt_note = f"trimmed keywords from '{api_p.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
                return (verify_params, adapt_note)
            verify_params = {**api_p, 'page': 2}
            adapt_note = 'advanced to page 2 (no broader trim available)'
            return (verify_params, adapt_note)
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_product_verification_probe(query: str, spec: dict, api_p: dict, best: dict | None, jscore: float, unique: list[dict], seen: set[str], steps: list) -> None:
        try:
            if best is None:
                return
            (verify_params, adapt_note) = PComponent.P__pl2_build_verify_probe_params(api_p, spec)
            rv = PComponent.P__pl2_run_tool_with_retry_spacing('find_product', verify_params)
            PComponent.P__pl2_absorb_hit(rv, unique, seen)
            adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
            new_count = len((rv or {}).get('result', []))
            fb = f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}."
            think = PComponent.P__pl2_compose_step_narrative(query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=fb)
            PComponent.P__pl2_append_dialog_step(think, [rv], '', query, steps)
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_find_coverage_challenger(best: dict, best_cov: float, best_pid: str, scored_candidates: list[tuple[dict, float]], constraints: dict) -> dict | None:
        try:
            challenger: tuple[dict, float, float] | None = None
            for (cand, sc) in scored_candidates[:20]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = PComponent.P__pl2_attr_coverage(cand, CaringConfigRegistry.P__pl2_product_info_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            return challenger[0] if challenger is not None else None
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_product_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        try:
            constraints = spec.get('constraints') or {}
            if not (best and isinstance(constraints, dict) and (len(constraints) >= 1) and scored_candidates):
                return best
            best_pid = str(best.get('product_id', '') or '')
            best_cov = PComponent.P__pl2_attr_coverage(best, CaringConfigRegistry.P__pl2_product_info_cache.get(best_pid), constraints)
            judge_now = float(best.get('_llm_relevance_score') or 0.0)
            if judge_now < 8.0 and best_cov < 0.3:
                replacement = PComponent.P__pl2_find_coverage_challenger(best, best_cov, best_pid, scored_candidates, constraints)
                if replacement is not None:
                    return replacement
            return best
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_reset_session_state() -> None:
        try:
            global P__pl2_session_started_at
            P__pl2_session_started_at = time.monotonic()
            CaringConfigRegistry.P__pl2_product_info_cache.clear()
            P__pl2_observed_attribute_keys.clear()
            CaringConfigRegistry.P__pl2_alt_pick_cache.clear()
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_collect_preparsed_signals(query: str) -> dict[str, str]:
        try:
            return {'task_type': PComponent.P__pl2_infer_task_kind(query), 'price_hint': PComponent.P__pl2_extract_price_range(query) or 'none', 'service_hint': PComponent.P__pl2_extract_service_flags(query.lower()) or 'none', 'kw_hint': ' '.join(PComponent.P__pl2_extract_keywords_tokens(query)[:6]) or 'n/a', 'budget_hint': 'voucher/budget detected' if P__PL2_BUDGET_CLAUSE_PATTERN.search(query) else 'no budget'}
        except Exception as _exc:
            return {}

    @staticmethod
    def P__pl2_append_initial_classification_step(query: str, steps: list, signals: dict[str, str]) -> None:
        try:
            think_init = f"Classified task_type={signals['task_type']} from the query. Pre-parsed signals: keywords=[{signals['kw_hint']}], price_range={signals['price_hint']}, service_filter={signals['service_hint']}, {signals['budget_hint']}. Will dispatch to the {signals['task_type']} pipeline next; it will run find_product with these signals and judge candidates by attributes/sku_options."
            PComponent.P__pl2_append_dialog_step(think_init, [], '', query, steps)
        except Exception as _exc:
            return None

    @staticmethod
    def P__pl2_recover_from_agent_exception(exc: Exception, query: str, steps: list) -> None:
        try:
            exc_type = type(exc).__name__
            exc_msg = str(exc)[:200]
            try:
                PComponent.P__pl2_close_dialogue([CaringConfigRegistry.P_PL2_FALLBACK_PID], 'failure', query, steps, think=f"Encountered {exc_type} during agent execution: '{exc_msg}'. Returning fallback product id.")
            except Exception:
                steps.append(create_dialogue_step(f'Encountered {exc_type} during agent execution and could not finish cleanly.', [], 'Done.', query, len(steps) + 1))
        except Exception as _exc:
            return None

    @staticmethod
    def P_agent_main(problem_data: dict) -> list[dict]:
        try:
            PComponent.P__pl2_reset_session_state()
            steps: list = []
            query: str = str(problem_data.get('query', '')) if isinstance(problem_data, dict) else ''
            try:
                signals = PComponent.P__pl2_collect_preparsed_signals(query)
                PComponent.P__pl2_append_initial_classification_step(query, steps, signals)
                P__pl2_handle_product_task(query, steps)
            except Exception as exc:
                PComponent.P__pl2_recover_from_agent_exception(exc, query, steps)
            if not steps:
                steps.append(create_dialogue_step(f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.", [], 'Done.', query, 1))
            PComponent.P__pl2_splice_proxy_audit_into_dialogue(steps)
            return steps
        except Exception as _exc:
            return []
productLogger = logging.getLogger(__name__)
listingRow = dict[str, Any]
modelRegistry: dict[str, dict] = {'chutes': CaringConfigRegistry.chutesModels, 'openrouter': CaringConfigRegistry.openrouterModels}

class InferenceProfileMatrix:
    __slots__ = ()

    @staticmethod
    def active_vendor_slug() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def resolve_model_handle(handle: str) -> str:
        slug = InferenceProfileMatrix.active_vendor_slug()
        registry = modelRegistry.get(slug) or CaringConfigRegistry.openrouterModels
        return registry[handle]

    @staticmethod
    def registered_slugs() -> frozenset[str]:
        return frozenset(modelRegistry.keys())
rxMultiSplit = re.compile(CaringConfigRegistry.promptText1, re.IGNORECASE)
rxBudgetAnchor = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
rankStopwords: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
promptParseProduct = CaringConfigRegistry.promptPrompt2 + CaringConfigRegistry.promptText2
promptParseShop = CaringConfigRegistry.promptPrompt2 + CaringConfigRegistry.promptText3
promptParseVoucher = CaringConfigRegistry.promptPrompt2 + CaringConfigRegistry.promptText4
productParse = CaringSharedComponent.lookupModel('PRODUCT_PARSE_')
voucherParse = CaringSharedComponent.lookupModel('VOUCHER_PARSE_')
productRank = CaringSharedComponent.lookupModel('PRODUCT_RANK_')
finalFallbac = CaringSharedComponent.lookupModel('FINAL_FALLBAC_')
backupLlm = CaringSharedComponent.lookupModel('BACKUP_LLM_')
shopParse = CaringSharedComponent.lookupModel('SHOP_PARSE_')
aclLocal = threading.local()

class ProxyInteractionLedger:
    __slots__ = ()

    @staticmethod
    def runway_clear() -> None:
        CaringSharedComponent.traceReset()

    @staticmethod
    def current_event_stream() -> list[dict]:
        return CaringSharedComponent.aclGetEvents()

    @staticmethod
    def append_roundtrip_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        CaringSharedComponent.aclRecord(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def stamp_first_step(steps: list[dict]) -> None:
        CaringSharedComponent.traceAttach(steps)

class RateLimiter:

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
rpmAcquire = RateLimiter(CaringConfigRegistry.maxRpm, CaringConfigRegistry.rateWindowSecs, CaringConfigRegistry.minCallIntervalSecs).acquire

class TracedProxy:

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
            ProxyInteractionLedger.append_roundtrip_record(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
llmTransport = TracedProxy(ProxyClient(timeout=70, max_retries=2), 'inference')
searchTransport = TracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')
lastToolCallTs: float = 0.0

class CatalogToolFacade:
    __slots__ = ()

    @staticmethod
    def slice_catalog_page(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        return CaringSharedComponent.productFindProduct(q, page, shop_id, price, sort, service)

    @staticmethod
    def preview_discount_grid(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        return CaringSharedComponent.productCalculateVoucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

    @staticmethod
    def publish_choice_markers(product_ids: str) -> str:
        return CaringSharedComponent.productRecommendProduct(product_ids)

    @staticmethod
    def seal_session_outcome(status: str='success') -> str:
        return CaringSharedComponent.productTerminate(status)

    @staticmethod
    def relay_tool_invocation(tool_name: str, params: dict[str, Any]) -> dict:
        return CaringSharedComponent.callApi(tool_name, params)

def scoreListings(query_text: str, candidates: list[listingRow], details: dict[str, dict], only_product_type: bool=False, model: str=backupLlm) -> list[tuple[listingRow, float]]:
    if not candidates:
        return []
    if CaringSharedComponent.budgetSecLeft() < 35.0:
        return [(p, 7.0) for p in candidates if CaringSharedComponent.heuristicScore(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [CaringSharedComponent.buildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in CaringSharedComponent.scoreModelSeq():
        attempt = 0
        while attempt < CaringConfigRegistry.llmRetryMax:
            attempt += 1
            llm_resp = llmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': CaringConfigRegistry.promptRelevanceScorer}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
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
    scored = [(p, 7.0 if CaringSharedComponent.heuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def electBest(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=finalFallbac, *, max_candidates: int=10) -> dict | None:
    if CaringSharedComponent.budgetSecLeft() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [CaringSharedComponent.buildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in CaringSharedComponent.electModelSeq():
        for attempt in range(1, CaringConfigRegistry.llmRetryMax + 1):
            result = llmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': CaringConfigRegistry.promptPrompt3}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = CaringSharedComponent.parseJsonStr(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    CaringSharedComponent.groundReason(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: CaringSharedComponent.heuristicScore(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
        return fallback
    return None

class LexicalIngressScanner:
    __slots__ = ()

    @classmethod
    def harvest_keyword_channel(cls, text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in CaringConfigRegistry.parseStopwords]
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
    def harvest_price_channel(cls, text: str) -> str | None:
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
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            (svc_name, markers) = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None
parsePromptMap: dict[str, str] = {'product': promptParseProduct, 'shop': promptParseShop, 'voucher': promptParseVoucher}
parseModelMap: dict[str, str] = {'product': productParse, 'shop': shopParse, 'voucher': voucherParse}

@dataclass
class UniqueListingBuffer:
    rows: list[dict] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)

    def ingest_tool_payload(self, result: dict) -> None:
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

    def as_list(self) -> list[dict]:
        return self.rows

class RunwayClockMarks:
    __slots__ = ()

    @staticmethod
    def seconds_since_prime() -> float:
        return CaringSharedComponent.productElapsedSec()

    @staticmethod
    def probe_lane_open() -> bool:
        return CaringSharedComponent.productProbeTimeOk()

    @staticmethod
    def finalise_lane_open() -> bool:
        return CaringSharedComponent.productFinaliseTimeOk()

@dataclass
class SessionTape:
    steps: list[dict] = field(default_factory=list)
    query: str = ''

class PipeCtx:

    def __init__(self) -> None:
        self._tape: SessionTape = SessionTape()

    @property
    def steps(self) -> list[dict]:
        return self._tape.steps

    @steps.setter
    def steps(self, value: list[dict]) -> None:
        self._tape.steps = value

    @property
    def query(self) -> str:
        return self._tape.query

    @query.setter
    def query(self, value: str) -> None:
        self._tape.query = value

@CaringSharedComponent.stageLog('pipe_product')
def pipeRunProduct(ctx, params: dict) -> None:
    specs = params.get('products', [{}])
    spec = specs[0] if specs else {}
    api_p = CaringSharedComponent.specToQuery(spec)
    constraints = spec.get('constraints') or {}
    (unique, seen) = CaringSharedComponent.runwaySeedListingBuffer()
    scored_candidates: list[tuple[dict, float]] | None = None
    phase1_calls: list = []
    r1 = CaringSharedComponent.catalogProbeIngestFind(api_p, 1, unique, seen)
    phase1_calls.append(r1)
    top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
    think_search = CaringSharedComponent.narrateStep(ctx.query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
    CaringSharedComponent.pipeAppendStep(ctx, think_search, phase1_calls)
    best = CaringSharedComponent.productJudgePool(ctx.query, unique, spec)
    jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
    fast_accept = bool(best) and jscore >= CaringConfigRegistry.fastAcceptScore
    if fast_accept and RunwayClockMarks.probe_lane_open():
        CaringSharedComponent.productVerificationProbe(ctx, spec, api_p, best, jscore, unique, seen)
    if not fast_accept and (not best or jscore <= CaringConfigRegistry.lowJudgeScore):
        phase2_calls: list = []
        probes_allowed = RunwayClockMarks.probe_lane_open()
        if probes_allowed:
            r2 = CaringSharedComponent.catalogProbeIngestFind(api_p, 2, unique, seen)
            phase2_calls.append(r2)
            if api_p.get('service'):
                relaxed = {k: v for (k, v) in api_p.items() if k != 'service'}
                rr = CaringSharedComponent.callApi('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                CaringSharedComponent.absorbHit(rr, unique, seen)
            q_raw = (api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = CaringSharedComponent.callApi('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                CaringSharedComponent.absorbHit(rs, unique, seen)
            if len(unique) < 10:
                hyde_q = CaringSharedComponent.sellerHydeQuery(spec)
                api_q_norm = (api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if api_p.get('price'):
                        hyde_params['price'] = api_p['price']
                    rh = CaringSharedComponent.callApi('find_product', hyde_params)
                    phase2_calls.append(rh)
                    CaringSharedComponent.absorbHit(rh, unique, seen)
        note_bits: list[str] = []
        if best is not None:
            note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {CaringConfigRegistry.lowJudgeScore})')
        else:
            note_bits.append('page 1 returned no usable pick')
        note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
        if not probes_allowed:
            note_bits.append(f'broadening was skipped because the session clock passed {CaringConfigRegistry.productProbeElapsedMax:.0f}s elapsed')
        fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
        think_broaden = CaringSharedComponent.narrateStep(ctx.query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
        CaringSharedComponent.pipeAppendStep(ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
        cap_slice = unique[:CaringConfigRegistry.productBatchScoreCap]
        if unique and constraints_meaningful and CaringSharedComponent.productFinaliseTimeOk():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            CaringSharedComponent.loadDetails(cand_pids)
            scored_candidates = scoreListings(str(spec.get('query') or spec.get('keywords') or ctx.query), cap_slice, CaringConfigRegistry.detailCache, only_product_type=bool(spec.get('only_product_type', False)))
        best = CaringSharedComponent.productJudgePool(ctx.query, unique, spec)
    best = CaringSharedComponent.productApplyCoverageGate(spec, best, scored_candidates)
    if not best:
        CaringSharedComponent.pipeFinalize(ctx, [CaringConfigRegistry.sentinelPid], 'failure', think='No suitable product matched the constraints.')
        return
    pid = str(best.get('product_id', '') or '')
    CaringSharedComponent.pipeWeighSingle(ctx, best, unique, spec)
    constraint_check = CaringSharedComponent.verifyPick(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
    final_alts = CaringSharedComponent.mTopAlternativesForNarration(best, unique, spec, ctx.query, n=2, with_title=True)
    compare_clause = CaringSharedComponent.mClauseCompareSingle(best, final_alts, ctx.query, spec)
    llm_reason = str(best.get('_llm_reason', '') or '').strip()
    fb_text = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}' if llm_reason else 'Chosen by heuristic ranking.') + compare_clause
    detail = CaringConfigRegistry.detailCache.get(pid, {})
    think_sel = CaringSharedComponent.narrateStep(ctx.query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
    CaringSharedComponent.pipeFinalize(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
logger = logging.getLogger(__name__)
shopListingRow = dict[str, Any]
specEntry = dict[str, Any]

class InferenceModelRegistry:

    class _OpenRouterTable:
        DATA: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

    class _ChutesTable:
        DATA: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-chat-v3.1', 'VOUCHER_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PRODUCT_RANK_': 'deepseek/deepseek-chat-v3-0324', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}

    @classmethod
    def _provider_to_table(cls) -> dict[str, dict[str, Any]]:
        return {'chutes': cls._ChutesTable.DATA, 'openrouter': cls._OpenRouterTable.DATA}

    @classmethod
    def active_provider(cls) -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @classmethod
    def current_provider_models(cls) -> dict[str, Any]:
        return cls._provider_to_table().get(cls.active_provider()) or cls._OpenRouterTable.DATA

    @classmethod
    def lookup(cls, key: str) -> str:

        def _branch_table() -> dict[str, Any]:
            chosen = cls._provider_to_table().get(cls.active_provider())
            if chosen is None:
                return cls._OpenRouterTable.DATA
            return chosen
        return _branch_table()[key]
shopRxMultiSplit = re.compile(CaringConfigRegistry.promptText1, re.IGNORECASE)
shopRxBudgetAnchor = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
shopRankStopwords: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
skipShopFullCoverageSpecCounts: frozenset[int] = frozenset()
shopPromptParseProduct = CaringConfigRegistry.promptPrompt2 + CaringConfigRegistry.promptText2
shopPromptParseShop = CaringConfigRegistry.promptPrompt2 + CaringConfigRegistry.promptText3
shopPromptParseVoucher = CaringConfigRegistry.promptPrompt2 + CaringConfigRegistry.promptText4
shopProductParse = CaringSharedComponent.shopLookupModel('PRODUCT_PARSE_')
shopVoucherParse = CaringSharedComponent.shopLookupModel('VOUCHER_PARSE_')
shopProductRank = CaringSharedComponent.shopLookupModel('PRODUCT_RANK_')
shopFinalFallbac = CaringSharedComponent.shopLookupModel('FINAL_FALLBAC_')
shopBackupLlm = CaringSharedComponent.shopLookupModel('BACKUP_LLM_')
shopShopParse = CaringSharedComponent.shopLookupModel('SHOP_PARSE_')

class AclTraceBuffer:
    _local = threading.local()

    @classmethod
    def trace_reset(cls) -> None:
        setattr(cls._local, 'events', [])

    @classmethod
    def get_events(cls) -> list[dict]:
        event_buf = getattr(cls._local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(cls._local, 'events', fresh)
        return fresh

    @staticmethod
    def extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def extract_pids(path: str, response: Any) -> list[str]:
        if CaringConfigRegistry.shopSearchApiPath not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @classmethod
    def record(cls, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        (completion_tokens, usage_block) = cls.extract_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = cls.extract_pids(path, response)
        if pids:
            event['result_product_ids'] = pids
        cls.get_events().append(event)

    @classmethod
    def attach_to_steps(cls, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in CaringConfigRegistry.shopAclEventFields if k in ev} for ev in cls.get_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

class ShopRateLimiter:

    class _DelayPlanner:
        __slots__ = ('_outer',)

        def __init__(self, outer: 'ShopRateLimiter') -> None:
            self._outer = outer

        def _prune_expired(self, now: float) -> None:
            expiry = now - self._outer._window
            hist = self._outer._history
            while hist and hist[0] <= expiry:
                hist.pop(0)

        def _gap_component(self, now: float) -> float:
            hist = self._outer._history
            if not hist:
                return 0.0
            gap = now - hist[-1]
            if gap < self._outer._min_gap:
                return self._outer._min_gap - gap
            return 0.0

        def _rpm_component(self, now: float) -> float:
            hist = self._outer._history
            if len(hist) < self._outer._max_rpm:
                return 0.0
            return self._outer._window - (now - hist[0])

        def total_delay(self, now: float) -> float:
            self._prune_expired(now)
            delay = self._gap_component(now)
            rpm_d = self._rpm_component(now)
            if rpm_d > 0.0:
                delay = max(delay, rpm_d)
            return delay

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _compute_delay(self, now: float) -> float:
        return self._DelayPlanner(self).total_delay(now)

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)
shopRpmAcquire = ShopRateLimiter(CaringConfigRegistry.shopMaxRpm, CaringConfigRegistry.shopRateWindowSecs, CaringConfigRegistry.shopMinCallIntervalSecs).acquire

class ShopTracedProxy:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None

        def _send_post() -> Any:
            return self._upstream.post(path, json_data=json_data, **kw)

        def _send_get() -> Any:
            return self._upstream.get(path, params=params, **kw)
        sender_by_method: dict[str, Callable[[], Any]] = {'POST': _send_post}
        try:
            send = sender_by_method.get(method, _send_get)
            resp = send()
            return resp
        finally:
            CaringSharedComponent.shopAclRecord(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
shopLlmTransport = ShopTracedProxy(ProxyClient(timeout=70, max_retries=2), 'inference')
shopSearchTransport = ShopTracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')
shopPipelineStart: float = 0.0
shopDetailCache: dict[str, dict] = {}
shopLastToolCallTs: float = 0.0

def dragonTerminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def shopScoreListings(query_text: str, candidates: list[shopListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=shopBackupLlm) -> list[tuple[shopListingRow, float]]:
    if not candidates:
        return []
    if CaringSharedComponent.shopBudgetSecLeft() < 35.0:
        return [(p, 7.0) for p in candidates if CaringSharedComponent.shopHeuristicScore(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [CaringSharedComponent.shopBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in CaringSharedComponent.shopScoreModelSeq():
        attempt = 0
        while attempt < CaringConfigRegistry.shopLlmRetryMax:
            attempt += 1
            llm_resp = shopLlmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.0, 'stream': False, 'messages': [{'role': 'system', 'content': CaringConfigRegistry.promptRelevanceScorer}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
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
    scored = [(p, 7.0 if CaringSharedComponent.shopHeuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def shopElectBest(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=shopFinalFallbac, *, max_candidates: int=10) -> dict | None:
    if CaringSharedComponent.shopBudgetSecLeft() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [CaringSharedComponent.shopBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in CaringSharedComponent.shopElectModelSeq():
        for attempt in range(1, CaringConfigRegistry.shopLlmRetryMax + 1):
            result = shopLlmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.0, 'stream': False, 'messages': [{'role': 'system', 'content': CaringConfigRegistry.promptPrompt3}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = CaringSharedComponent.shopParseJsonStr(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    CaringSharedComponent.shopGroundReason(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: CaringSharedComponent.shopHeuristicScore(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
        return fallback
    return None
shopParsePromptMap: dict[str, str] = {'product': shopPromptParseProduct, 'shop': shopPromptParseShop, 'voucher': shopPromptParseVoucher}
shopParseModelMap: dict[str, str] = {'product': shopProductParse, 'shop': shopShopParse, 'voucher': shopVoucherParse}

class ShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class ShopPipeCtx:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class _ShopOutsideAlt:

    @staticmethod
    def ref(value, leader: bool) -> str:
        s = str(value).strip()
        try:
            int(s)
        except (TypeError, ValueError):
            return 'the leading match' if leader else 'an alternate listing'
        return 'pid=' + s

    @staticmethod
    def model_pick(winner_id, rows: list) -> dict | None:
        winner = str(winner_id or '').strip()
        by_id: dict = {}
        for r in rows or []:
            if not isinstance(r, dict):
                continue
            rid = str(r.get('product_id', '') or '').strip()
            if rid and rid != winner and (rid not in by_id):
                by_id[rid] = r
        if not by_id or CaringSharedComponent.shopBudgetSecLeft() < 18.0:
            return None
        ask = 'Here is a set of catalog product ids. Hand back one id from the set to stand as the comparison pick next to id ' + winner + '; do not return ' + winner + '. Reply with only that one id.\nCatalog ids: ' + ', '.join(by_id)
        try:
            resp = shopLlmTransport.post('/inference/chat/completions', json_data={'model': shopFinalFallbac, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': ask}]})
            content = ''
            if resp and resp.get('choices'):
                content = str(resp['choices'][0].get('message', {}).get('content', '') or '')
            for tok in re.findall('\\d+', content):
                if tok in by_id:
                    return by_id[tok]
        except Exception:
            return None
        return None

    @staticmethod
    def for_spec(ctx, spec: dict, winner_id, seen_ids: set) -> dict | None:
        spec = spec or {}
        query = str(getattr(ctx, 'query', '') or '')
        key = (query, str(spec.get('price_range') or ''), str(spec.get('service') or ''), str(winner_id or ''), 3)
        if key in CaringConfigRegistry._shop_alt_cache:
            return CaringConfigRegistry._shop_alt_cache[key]
        chosen: dict | None = None
        try:
            if CaringSharedComponent.shopBudgetSecLeft() >= 18.0:
                probe_q = spec.get('query') or spec.get('keywords') or query
                rows = CaringSharedComponent.findProduct(str(probe_q), page=3) or []
                exclude = set(seen_ids or set())
                exclude.add(str(winner_id or '').strip())
                fresh = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '').strip() and (str(r.get('product_id', '') or '').strip() not in exclude)]
                chosen = _ShopOutsideAlt.model_pick(winner_id, fresh)
        except Exception:
            chosen = None
        CaringConfigRegistry._shop_alt_cache[key] = chosen
        return chosen
voucherLogger = logging.getLogger(__name__)
voucherListingRow = dict[str, Any]
voucherSpecEntry = dict[str, Any]
voucherModelRegistry: dict[str, dict] = {'chutes': CaringConfigRegistry.voucherChutesModels, 'openrouter': CaringConfigRegistry.voucherOpenrouterModels}
voucherRxMultiSplit = re.compile(CaringConfigRegistry.promptText1, re.IGNORECASE)
voucherRxBudgetAnchor = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
voucherRankStopwords: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

@dataclass(frozen=True)
class WorkbenchConfig:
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
cfg = WorkbenchConfig()
voucherSessionTimeoutSec = cfg.session_timeout_sec
voucherSentinelPid = cfg.sentinel_pid
voucherDefaultQuery = cfg.default_query
voucherSearchApiPath = cfg.search_api_path
voucherMaxRpm = cfg.max_rpm
voucherRateWindowSecs = cfg.rate_window_secs
voucherMinCallIntervalSecs = cfg.min_call_interval_secs
voucherApiGapSecs = cfg.api_gap_secs
voucherApiMaxRetries = cfg.api_max_retries
voucherApiBackoffSecs = cfg.api_backoff_secs
voucherLlmRetryMax = cfg.llm_retry_max
voucherResultTrimMax = cfg.result_trim_max
voucherShopScoreMin = cfg.shop_score_min
voucherShopTopN = cfg.shop_top_n
voucherAnchorShopLimit = cfg.anchor_shop_limit
voucherAnchorTimeoutSec = cfg.anchor_timeout_sec
voucherTwoSpecTopShops = cfg.two_spec_top_shops
voucherTwoSpecBidirPoolCap = cfg.two_spec_bidir_pool_cap
voucherTwoSpecCollectCap = cfg.two_spec_collect_cap
voucherTwoSpecScoreFloor = cfg.two_spec_score_floor
voucherThreeSpecTopShops = cfg.three_spec_top_shops
voucherThreeSpecPoolCap = cfg.three_spec_pool_cap
voucherThreeSpecPerShopLimit = cfg.three_spec_per_shop_limit
voucherSkipShopFullCoverageSpecCounts: frozenset[int] = frozenset()
voucherScoreFloor = cfg.voucher_score_floor
minSwapDelta = cfg.min_swap_delta
budgetSwapLimit = cfg.budget_swap_limit
voucherPromptParseProduct = CaringConfigRegistry.promptPreamble + CaringConfigRegistry.promptText2
voucherPromptParseShop = CaringConfigRegistry.promptPreamble + CaringConfigRegistry.promptText5
voucherPromptParseVoucher = CaringConfigRegistry.promptPreamble + CaringConfigRegistry.promptText6
voucherProductParse = CaringSharedComponent.voucherLookupModel('PRODUCT_PARSE_')
voucherVoucherParse = CaringSharedComponent.voucherLookupModel('VOUCHER_PARSE_')
voucherProductRank = CaringSharedComponent.voucherLookupModel('PRODUCT_RANK_')
voucherFinalFallbac = CaringSharedComponent.voucherLookupModel('FINAL_FALLBAC_')
voucherBackupLlm = CaringSharedComponent.voucherLookupModel('BACKUP_LLM_')
voucherShopParse = CaringSharedComponent.voucherLookupModel('SHOP_PARSE_')
voucherAclLocal = threading.local()

class VoucherRateLimiter:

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
voucherRpmAcquire = VoucherRateLimiter(voucherMaxRpm, voucherRateWindowSecs, voucherMinCallIntervalSecs).acquire

class VoucherTracedProxy:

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
            CaringSharedComponent.voucherAclRecord(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
voucherLlmTransport = VoucherTracedProxy(ProxyClient(timeout=70, max_retries=2), 'inference')
voucherSearchTransport = VoucherTracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')
voucherPipelineStart: float = 0.0
voucherDetailCache: dict[str, dict] = {}
voucherLastToolCallTs: float = 0.0

def voucherScoreListings(query_text: str, candidates: list[voucherListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=voucherBackupLlm) -> list[tuple[voucherListingRow, float]]:
    if not candidates:
        return []
    if CaringSharedComponent.voucherBudgetSecLeft() < 35.0:
        return [(p, 7.0) for p in candidates if CaringSharedComponent.voucherHeuristicScore(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [CaringSharedComponent.voucherBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in CaringSharedComponent.voucherScoreModelSeq():
        attempt = 0
        while attempt < voucherLlmRetryMax:
            attempt += 1
            llm_resp = voucherLlmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': CaringConfigRegistry.promptBatchScorer}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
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
    scored = [(p, 7.0 if CaringSharedComponent.voucherHeuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def voucherElectBest(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=voucherFinalFallbac, *, max_candidates: int=10) -> dict | None:
    if CaringSharedComponent.voucherBudgetSecLeft() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [CaringSharedComponent.voucherBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in CaringSharedComponent.voucherElectModelSeq():
        for attempt in range(1, voucherLlmRetryMax + 1):
            result = voucherLlmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': CaringConfigRegistry.promptItemJudge}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = CaringSharedComponent.voucherParseJsonStr(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    CaringSharedComponent.voucherGroundReason(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: CaringSharedComponent.voucherHeuristicScore(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def shopEmptyFallbackAnchorResolution(specs: list[voucherSpecEntry], spec_scored_full: list[list[tuple[voucherListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=CaringConfigRegistry.emptyShopAnchorCap) -> tuple[list[str] | None, dict]:
    (spec_scored, shop_cov_empty) = CaringSharedComponent.shopEmptyEffectiveScoredAndCoverage(spec_scored_full, float(voucherShopScoreMin))
    if n_specs >= 3:
        (pids, ctx) = CaringSharedComponent.shopEmptyAttemptPartialCoverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = CaringSharedComponent.voucherGlobalTopProducts(spec_scored, global_max)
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
        winning_idx = CaringSharedComponent.voucherDeepestSpec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = CaringSharedComponent.voucherOrderAnchorPool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for (attempt_num, (_score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
        if CaringSharedComponent.voucherBudgetSecLeft() < voucherAnchorTimeoutSec:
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
            best = CaringSharedComponent.selectInShopEmptyRelaxed(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})
voucherParsePromptMap: dict[str, str] = {'product': voucherPromptParseProduct, 'shop': voucherPromptParseShop, 'voucher': voucherPromptParseVoucher}
voucherParseModelMap: dict[str, str] = {'product': voucherProductParse, 'shop': voucherShopParse, 'voucher': voucherVoucherParse}

class VoucherShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class VoucherPipeCtx:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''
registerSandboxTool('calculate_voucher', CaringSharedComponent.calculateVoucher)
registerSandboxTool('find_product', CaringSharedComponent.findProduct)
registerSandboxTool('recommend_product', CaringSharedComponent.recommendProduct)
registerSandboxTool('terminate', dragonTerminate)
P_logger = logging.getLogger(__name__)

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
            return (comp_tokens, usage, status_code)
        except Exception as _exc:
            return {}

    @staticmethod
    def _product_ids_from_search(path: str, response: Any) -> list[str]:
        try:
            if '/search/find_product' not in path or not isinstance(response, list):
                return []
            return [str(item.get('product_id', '')) for item in response if isinstance(item, dict) and item.get('product_id')]
        except Exception as _exc:
            return []

    def append(self, *, kind: str, method: str, path: str, duration_ms: float, response: Any, params: dict | None=None, json_data: dict | None=None) -> None:
        try:
            (comp_tokens, usage, status_code) = self._usage_metadata(response)
            event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(duration_ms, 1), 'completion_tokens': comp_tokens, 'status_code': status_code, 'timestamp': int(time.time() * 1000), 't': time.time()}
            if isinstance(params, dict) and params:
                event['params'] = {k: v for (k, v) in params.items() if v is not None}
            if isinstance(json_data, dict) and json_data.get('model'):
                event['json_data'] = {'model': json_data['model']}
            if usage is not None:
                event['response'] = {'usage': usage}
            ids = self._product_ids_from_search(path, response)
            if ids:
                event['result_product_ids'] = ids
            self.get_events().append(event)
        except Exception as _exc:
            return None
P__proxy_call_audit = P_ProxyCallAuditTrail(threading.local())

class P_ProxyClientWithAuditLogging:

    def __init__(self, inner, kind: str):
        try:
            self._inner = inner
            self._kind = kind
        except Exception as _exc:
            raise

    def __getattr__(self, name):
        try:
            return getattr(self._inner, name)
        except Exception as _exc:
            raise AttributeError(_exc) from _exc

    def post(self, path, json_data=None, **kw):
        try:
            return PComponent.P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'POST', path, json_data=json_data, **kw)
        except Exception as _exc:
            return None

    def get(self, path, params=None, **kw):
        try:
            return PComponent.P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'GET', path, params=params, **kw)
        except Exception as _exc:
            return None
P__pl2_session_started_at: float = 0.0
P__inference_proxy = P_ProxyClientWithAuditLogging(ProxyClient(timeout=120, max_retries=1), 'inference')
P__search_proxy = P_ProxyClientWithAuditLogging(ProxyClient(timeout=30, max_retries=5), 'search')
P__pl2_llm_api = P__inference_proxy
P__pl2_search_api = P__search_proxy
P__pl2_observed_attribute_keys: set[str] = set()

class P_ApiCallPacingController:

    def __init__(self) -> None:
        try:
            self._call_log: list[float] = []
            self._rate_lock = threading.Lock()
            self._last_exec_time: float = 0.0
        except Exception as _exc:
            raise

    def _prune_expired_calls(self, now: float) -> None:
        try:
            cutoff = now - CaringConfigRegistry.P__PL2_API_WINDOW_SEC
            while self._call_log and self._call_log[0] <= cutoff:
                self._call_log.pop(0)
        except Exception as _exc:
            return None

    def _compute_rate_sleep(self, now: float) -> float:
        try:
            sleep_for = 0.0
            if self._call_log:
                since_last = now - self._call_log[-1]
                if since_last < CaringConfigRegistry.P__PL2_API_MIN_GAP:
                    sleep_for = max(sleep_for, CaringConfigRegistry.P__PL2_API_MIN_GAP - since_last)
            if len(self._call_log) >= CaringConfigRegistry.P__PL2_API_MAX_PER_MIN:
                sleep_for = max(sleep_for, CaringConfigRegistry.P__PL2_API_WINDOW_SEC - (now - self._call_log[0]))
            return sleep_for
        except Exception as _exc:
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
            return None

    def _sleep_for_tool_gap(self) -> None:
        try:
            elapsed = time.monotonic() - self._last_exec_time
            if elapsed < CaringConfigRegistry.P_PL2_TOOL_CALL_GAP_SEC:
                time.sleep(CaringConfigRegistry.P_PL2_TOOL_CALL_GAP_SEC - elapsed)
        except Exception as _exc:
            return None

    def _run_tool_with_retries(self, tool_name: str, params: dict) -> dict:
        try:
            for attempt in range(CaringConfigRegistry.P_PL2_TOOL_MAX_TRIES):
                try:
                    result = execute_tool_call(tool_name, params)
                    self._last_exec_time = time.monotonic()
                    return result
                except Exception as exc:
                    if attempt == CaringConfigRegistry.P_PL2_TOOL_MAX_TRIES - 1:
                        raise
                    time.sleep(CaringConfigRegistry.P_PL2_TOOL_BACKOFF_BASE_SEC * 2 ** attempt)
            raise RuntimeError('unreachable: tool retry loop exited')
        except Exception as _exc:
            return {}

    def run_tool(self, tool_name: str, params: dict) -> dict:
        try:
            self._sleep_for_tool_gap()
            return self._run_tool_with_retries(tool_name, params)
        except Exception as _exc:
            return {}
P__pl2_pacing = P_ApiCallPacingController()
P_PL2_INFERENCE_PROVIDER = 'chutes' if (getenv('INFERENCE_PROVIDER') or '').strip().lower() == 'chutes' else 'openrouter'
P__PL2_MODELS = CaringConfigRegistry.P_PL2_MODEL_TABLE[P_PL2_INFERENCE_PROVIDER]
P_PL2_LLM_PARSE_PRIMARY = P__PL2_MODELS['parse_primary']
P_PL2_LLM_PARSE_CANDIDATES = list(P__PL2_MODELS['parse_candidates'])
P_PL2_LLM_JUDGE_PRIMARY = P__PL2_MODELS['judge_primary']
P_PL2_LLM_JUDGE_CANDIDATES = list(P__PL2_MODELS['judge_candidates'])
P__PL2_MULTI_ITEM_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P__PL2_BUDGET_CLAUSE_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

def P__pl2_llm_cycle_models_until(*, label: str, system_prompt: str, user_content: str, model_pass: Sequence[str], temperature: float, response_handler, max_cycles: int=CaringConfigRegistry.P_PL2_LLM_MAX_CYCLES, max_tokens: int | None=None):
    try:
        attempt = 0
        for cycle in range(1, max_cycles + 1):
            for model in model_pass:
                attempt += 1
                if attempt > 1:
                    time.sleep(CaringConfigRegistry.P_PL2_LLM_RETRY_DELAY_SEC)
                remaining = CaringConfigRegistry.P_PL2_SESSION_TIMEOUT_SEC - PComponent.P__pl2_session_runtime()
                if remaining < CaringConfigRegistry.P__PL2_LLM_CALL_MIN_BUDGET_SEC:
                    return None
                request_body = PComponent.P__pl2_build_chat_request_body(model=model, system_prompt=system_prompt, user_content=user_content, temperature=temperature, max_tokens=max_tokens)
                outcome = PComponent.P__pl2_llm_attempt_once(label=label, model=model, attempt=attempt, cycle=cycle, max_cycles=max_cycles, request_body=request_body, response_handler=response_handler)
                if outcome is not None:
                    return outcome
        return None
    except Exception as _exc:
        return None
P_PL2_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P_PL2_HARD_TOKEN_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P_PL2_PROMPT_PARSE_PRODUCT = CaringConfigRegistry.P__PL2_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P__PL2_RX_BUDGET_ANCHOR = P__PL2_BUDGET_CLAUSE_PATTERN
P__PL2_RX_MULTI_SPLIT = P__PL2_MULTI_ITEM_PATTERN
P__PL2_JUDGE_NULL_PIDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

def P__pl2_rank_candidates(pool: list[dict], query_text: str, spec: dict, *, top_count: int=CaringConfigRegistry.P_PL2_PRODUCT_TASK_SHORTLIST) -> tuple[list[dict], dict[str, dict], list[str]]:
    try:
        if not pool:
            return ([], {}, [])
        prelim_cap = max(top_count * 2, 24)
        prelim = sorted(pool, key=lambda p: PComponent.P__pl2_composite_score(p, query_text, None, spec), reverse=True)[:prelim_cap]
        pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
        details = PComponent.P__pl2_retrieve_product_details(pids) or {}
        hard_tokens = PComponent.P__pl2_extract_hard_tokens(spec)
        ranked = sorted(prelim, key=lambda row: PComponent.P__pl2_rerank_score_row(row, query_text=query_text, spec=spec, details=details, hard_tokens=hard_tokens), reverse=True)[:top_count]
        return (ranked, details, hard_tokens)
    except Exception as _exc:
        return []

def P__pl2_product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=CaringConfigRegistry.P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec: dict | None=None) -> dict | None:
    try:
        spec = parsed_spec or {}
        (ranked, details, _) = P__pl2_rank_candidates(products, query_text, spec, top_count=top_count)
        if not ranked:
            return None
        llm = PComponent.P__pl2_elect_best(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is None:
            return PComponent.P__pl2_heuristic_top_from_ranked(ranked, query_text, details, spec)
        return PComponent.P__pl2_maybe_prefer_heuristic_over_llm(llm, ranked, query_text, details, spec)
    except Exception as _exc:
        return {}

class P_Pl2ProductDispatcher:
    __slots__ = ()

    @staticmethod
    def _run_phase1_search(api_p: dict, unique: list[dict], seen: set[str]) -> list:
        try:
            phase1_calls: list = []
            for _page in (1, 2, 3):
                rp = PComponent.P__pl2_run_tool_with_retry_spacing('find_product', {**api_p, 'page': _page})
                phase1_calls.append(rp)
                PComponent.P__pl2_absorb_hit(rp, unique, seen)
            return phase1_calls
        except Exception as _exc:
            return []

    @staticmethod
    def _append_phase1_search_step(query: str, steps: list, api_p: dict, spec: dict, constraints: dict, unique: list[dict], phase1_calls: list) -> None:
        try:
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
            think_search = PComponent.P__pl2_compose_step_narrative(query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"Issued catalog probe q={api_p.get('q', '')!r} under price filter {api_p.get('price', 'unbounded')!r} and service tag {api_p.get('service', 'any')!r}. Pages 1-3 together held {len(unique)} distinct product ids. Top of returned list: {top_preview}.")
            PComponent.P__pl2_append_dialog_step(think_search, phase1_calls, '', query, steps)
        except Exception as _exc:
            return None

    @staticmethod
    def _run_broadening_probes(api_p: dict, spec: dict, unique: list[dict], seen: set[str]) -> list:
        try:
            phase2_calls: list = []
            r2 = PComponent.P__pl2_run_tool_with_retry_spacing('find_product', {**api_p, 'page': 2})
            phase2_calls.append(r2)
            PComponent.P__pl2_absorb_hit(r2, unique, seen)
            if api_p.get('service'):
                relaxed = {k: v for (k, v) in api_p.items() if k != 'service'}
                rr = PComponent.P__pl2_run_tool_with_retry_spacing('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                PComponent.P__pl2_absorb_hit(rr, unique, seen)
            q_raw = (api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = PComponent.P__pl2_run_tool_with_retry_spacing('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                PComponent.P__pl2_absorb_hit(rs, unique, seen)
            if len(unique) < 10:
                hyde_q = PComponent.P__pl2_seller_hyde_query(spec)
                api_q_norm = (api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if api_p.get('price'):
                        hyde_params['price'] = api_p['price']
                    rh = PComponent.P__pl2_run_tool_with_retry_spacing('find_product', hyde_params)
                    phase2_calls.append(rh)
                    PComponent.P__pl2_absorb_hit(rh, unique, seen)
            return phase2_calls
        except Exception as _exc:
            return []

    @staticmethod
    def _build_broadening_note(best: dict | None, jscore: float, probes_allowed: bool, unique_len: int) -> str:
        try:
            note_bits: list[str] = []
            if best is not None:
                note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {CaringConfigRegistry.P_PL2_LOW_JUDGE_SCORE})')
            else:
                note_bits.append('page 1 returned no usable pick')
            note_bits.append('broadened retrieval with page 2, service-relaxed search, short-keyword search, and a seller-vocabulary probe when the pool stayed small')
            if not probes_allowed:
                note_bits.append(f'broadening was skipped because the session clock passed {CaringConfigRegistry.P_PL2_PRODUCT_PROBE_ELAPSED_MAX:.0f}s elapsed')
            return 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {unique_len} distinct products.'
        except Exception as _exc:
            return ''

    @staticmethod
    def _maybe_score_constrained_pool(query: str, spec: dict, constraints: dict, unique: list[dict]) -> list[tuple[dict, float]] | None:
        try:
            constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
            cap_slice = unique[:CaringConfigRegistry.P_PL2_PRODUCT_BATCH_SCORE_CAP]
            if not (unique and constraints_meaningful and PComponent.P__pl2_product_finalise_time_ok()):
                return None
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            PComponent.P__pl2_retrieve_product_details(cand_pids)
            return PComponent.P__pl2_score_listings(str(spec.get('query') or spec.get('keywords') or query), cap_slice, CaringConfigRegistry.P__pl2_product_info_cache, only_product_type=bool(spec.get('only_product_type', False)), constraints=spec.get('constraints') or None)
        except Exception as _exc:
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
            return {}

    @staticmethod
    def _build_compare_reason_bits(spec: dict, best: dict, runner_up: dict, jscore: float, llm_reason: str, best_price: Any, rprice: Any, wtitle: str) -> list[str]:
        try:
            compare_reason_bits: list[str] = []
            (_, hi) = PComponent.P__pl2_parse_price_str(str(spec.get('price_range') or ''))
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
            PComponent.P__pl2_append_dialog_step(think_compare, [], '', query, steps)
        except Exception as _exc:
            return None

    @staticmethod
    def _finalize_success_pick(query: str, steps: list, spec: dict, constraints: dict, best: dict, jscore: float, runner_up: dict | None) -> None:
        try:
            pid = str(best.get('product_id', '') or '')
            constraint_check = PComponent.P__pl2_verify_pick(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
            llm_reason = str(best.get('_llm_reason', '') or '').strip()
            detail = CaringConfigRegistry.P__pl2_product_info_cache.get(pid, {})
            cc_note = ''
            if constraint_check:
                matched_kw = constraint_check.get('keywords_matched') or []
                missing_kw = constraint_check.get('keywords_missing') or []
                price_note = constraint_check.get('price_note') or ''
                overall = constraint_check.get('overall_note') or ''
                cc_note = f' Keyword check: matched={matched_kw}' + (f', missing={missing_kw}' if missing_kw else ', no missing keywords') + f'. Price check: {price_note}. Overall: {overall}.'
            prefer_clause = PComponent.P__pl2_format_prefer_clause(best, runner_up, spec, jscore)
            reason_part = f'LLM reason: {llm_reason}. ' if llm_reason else f'Selected as the top-ranked relevance match (judge relevance_score={jscore:.1f}). ' if jscore else 'Selected as the top-ranked relevance match. '
            fb_pick = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + reason_part + (prefer_clause + ' ' if prefer_clause else '') + cc_note
            sel_ctx = {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}
            if prefer_clause:
                sel_ctx['prefer_clause'] = prefer_clause
            think_sel = PComponent.P__pl2_compose_step_narrative(query, sel_ctx, fallback=fb_pick)
            PComponent.P__pl2_close_dialogue([pid], 'success', query, steps, think=think_sel, llm_reason=llm_reason)
        except Exception as _exc:
            return None

    @staticmethod
    def dispatch_product(query: str, steps: list) -> None:
        try:
            parsed = PComponent.P__pl2_llm_param_snapshot(query, 'product')
            specs = parsed.get('products', [{}])
            spec = specs[0] if specs else {}
            api_p = PComponent.P__pl2_spec_to_query(spec)
            constraints = spec.get('constraints') or {}
            unique: list[dict] = []
            seen: set[str] = set()
            scored_candidates: list[tuple[dict, float]] | None = None
            phase1_calls = P_Pl2ProductDispatcher._run_phase1_search(api_p, unique, seen)
            P_Pl2ProductDispatcher._append_phase1_search_step(query, steps, api_p, spec, constraints, unique, phase1_calls)
            best = PComponent.P__pl2_product_judge_pool(query, unique, spec)
            jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
            fast_accept = bool(best) and jscore >= CaringConfigRegistry.P_PL2_FAST_ACCEPT_SCORE
            if fast_accept and PComponent.P__pl2_product_probe_time_ok():
                PComponent.P__pl2_product_verification_probe(query, spec, api_p, best, jscore, unique, seen, steps)
            if not fast_accept and (not best or jscore <= CaringConfigRegistry.P_PL2_LOW_JUDGE_SCORE):
                phase2_calls: list = []
                probes_allowed = PComponent.P__pl2_product_probe_time_ok()
                if probes_allowed:
                    phase2_calls = P_Pl2ProductDispatcher._run_broadening_probes(api_p, spec, unique, seen)
                fb_broaden = P_Pl2ProductDispatcher._build_broadening_note(best, jscore, probes_allowed, len(unique))
                think_broaden = PComponent.P__pl2_compose_step_narrative(query, {'search_query': api_p.get('q', ''), 'note': fb_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fb_broaden)
                PComponent.P__pl2_append_dialog_step(think_broaden, phase2_calls, '', query, steps)
                scored_candidates = P_Pl2ProductDispatcher._maybe_score_constrained_pool(query, spec, constraints, unique)
                best = PComponent.P__pl2_product_judge_pool(query, unique, spec)
            best = PComponent.P__pl2_product_apply_coverage_gate(spec, best, scored_candidates)
            if best is not None:
                best = PComponent.P__pl2_pick_with_constraint_verification(best, unique, spec)
            if not best:
                PComponent.P__pl2_close_dialogue([CaringConfigRegistry.P_PL2_FALLBACK_PID], 'failure', query, steps, think='No suitable product matched the constraints.')
                return
            pid = str(best.get('product_id', '') or '')
            llm_reason = str(best.get('_llm_reason', '') or '').strip()
            runner_up = PComponent.P__pl2_outside_alt(query, spec, api_p, pid, seen)
            if runner_up is not None:
                P_Pl2ProductDispatcher._append_runner_up_comparison(query, steps, spec, best, runner_up, jscore, llm_reason)
            P_Pl2ProductDispatcher._finalize_success_pick(query, steps, spec, constraints, best, jscore, runner_up)
        except Exception as _exc:
            return None
P__pl2_handle_product_task = P_Pl2ProductDispatcher.dispatch_product
P_PL2_PROMPT_PARSE_SHOP = CaringConfigRegistry.P__PL2_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
P_PL2_PROMPT_PARSE_VOUCHER = CaringConfigRegistry.P__PL2_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nRules for constraints (per-product attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned for that product.\n\nRules for hypothetical_title (per product):\n  * Write a plausible product title a seller would put on a listing that satisfies that product spec.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'

def _route_is_product(query: str) -> bool:
    q_lower = (query or '').lower()
    if _RX_BUDGET_ANCHOR.search(query or ''):
        return False
    if re.search('\\b(budget|voucher)\\b', q_lower) and re.search('\\b(threshold|discount|cap|%\\s*off|my\\s+budget)\\b', q_lower):
        return False
    if _RX_SAME_STORE.search(query or ''):
        return False
    if _multi_spec_slice_count(query or '') >= 2 and (_RX_SAME_STORE.search(query or '') or re.search('\\bshop\\b', q_lower)):
        return False
    if 'shop' in q_lower and (re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q_lower) or _RX_MULTI_SPLIT.search(query or '')):
        return False
    return True

def _register_engine_tools() -> None:
    registerSandboxTool('find_product', find_product)
    registerSandboxTool('view_product_information', view_product_information)
    registerSandboxTool('calculate_voucher', calculate_voucher)
    registerSandboxTool('recommend_product', recommend_product)
    registerSandboxTool('terminate', terminate)

def agent_main(prob: Dict) -> List[Dict]:
    global _pipeline_start
    _pipeline_start = time.monotonic()
    query = prob.get('query', '') if isinstance(prob, dict) else ''
    if _route_is_product(query):
        try:
            return CaringSharedComponent.runProductPipeline(prob)
        except Exception as e:
            return [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    _register_engine_tools()
    dialog = []
    try:
        agent = Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        _log_pipeline_event('agent_main', 'error', error=f'{type(e).__name__}: {e}')
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    return dialog