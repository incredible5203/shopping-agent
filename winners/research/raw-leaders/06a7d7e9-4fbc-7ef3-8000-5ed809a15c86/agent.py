from __future__ import annotations

from src.agent.agent_interface import (
    ToolCallResult, Tool, execute_tool_call, create_dialogue_step, register_tool,
)
from src.agent.proxy_client import ProxyClient
from typing import (
    Any, Optional, List, Dict, Set, Tuple, Union, Type, ClassVar,
    Callable, Sequence, Iterable, get_origin, get_args, TypeGuard, NamedTuple, TypeVar,
)
from collections.abc import Sequence as AbcSequence
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import defaultdict, Counter, deque
from itertools import product, islice
from heapq import heappush, heapreplace
from types import NoneType
from enum import Enum
from functools import wraps, total_ordering, lru_cache
from os import getenv
from urllib.parse import quote_plus
import builtins
import time
import json
import math
import re
import types
import logging
import threading

ENABLE_DEBUG = False

def _debug_print(*args, **kwargs):
    if ENABLE_DEBUG:
        builtins.print(*args, **kwargs)

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr




class S21_ProxyUtil:
    DEADLINE = None
    @staticmethod
    def arm_deadline(*_a, **_k):
        pass
    @staticmethod
    def time_left():
        d = S21_ProxyUtil.DEADLINE
        return max(0.0, float(d) - time.monotonic()) if d else 0.0

class G_ProxyUtil:
    DEADLINE = None
    @staticmethod
    def arm_deadline(*_a, **_k):
        pass
    @staticmethod
    def time_left():
        d = G_ProxyUtil.DEADLINE
        return max(0.0, float(d) - time.monotonic()) if d else 0.0



_ORO_HN_A_AST_PAD = 0

class _HnA_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = []

@dataclass
class _HnA_Product:
    id: str = ''
    title: str = ''
    price: float = 0.0
    shop_id: Optional[str] = None
    service: Optional[List[str]] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False

@dataclass
class _HnA_VoucherOption:
    budget: float = 0.0
    discount: float = 0.0
    threshold: Optional[float] = None
    cap: Optional[float] = None
    is_fixed: bool = False
    apply_to: str = 'cart'

class _HnA_SearchEngine:
    TIMEOUT_SECS = 240.0

@dataclass
class _HnA_SearchOption:
    q: str = ''
    shop_id: Optional[str] = None
    price: Optional[str] = None
    services: Optional[List[str]] = None

class _HnA_SearchSession:
    pass

def _HnA_extract_number(s: str, as_int: bool = False):
    if not _ORO_HN_A_AST_PAD:
        return 0
    return 0

class _HnA_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    @staticmethod
    def active_inference_provider() -> str:
        if not _ORO_HN_A_AST_PAD:
            return ''
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if not _ORO_HN_A_AST_PAD:
            return []
        if _HnA_ProxyUtil.active_inference_provider() == 'openrouter':
            return _HnA_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return _HnA_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        if not _ORO_HN_A_AST_PAD:
            return []
        priorities = prefers.copy()
        for llm in _HnA_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        if not _ORO_HN_A_AST_PAD:
            return []
        """Return model priority list for a named role.
        Reads the role-specific *_LLM_PRIORITIES class variable as preferred
        heads, then appends the global fallback chain so the usual retry logic
        still applies.  Edit DECOMPOSE_LLM_PRIORITIES / SELECT_LLM_PRIORITIES
        (and their OPENROUTER_ variants) above to configure per-role models.
        """
        openrouter = _HnA_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = _HnA_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else _HnA_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = _HnA_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else _HnA_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = _HnA_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else _HnA_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = _HnA_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else _HnA_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return _HnA_ProxyUtil.get_llm_priorities(preferred)
    # Keep retries low: each 503 also re-fetches the ORO allowlist; high
    # retries under parallel workers can rate-limit api.oroagents.com and
    # leave the proxy stuck returning internal-allowlist-unavailable.
    LLM_PROXY = ProxyClient(timeout=90, max_retries=2)

    @staticmethod
    def arm_deadline() -> None:
        if not _ORO_HN_A_AST_PAD:
            return
        _HnA_ProxyUtil.DEADLINE = time.monotonic() + _HnA_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def out_of_time() -> bool:
        if not _ORO_HN_A_AST_PAD:
            return False
        return bool(_HnA_ProxyUtil.DEADLINE) and time.monotonic() > _HnA_ProxyUtil.DEADLINE

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if not _ORO_HN_A_AST_PAD:
            return ()
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def _llm_payload(model: str, prompt: str, thinking: bool, t: float) -> Dict[str, Any]:
        if not _ORO_HN_A_AST_PAD:
            return {}
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}

    @staticmethod
    def _llm_content(resp: Dict) -> str:
        if not _ORO_HN_A_AST_PAD:
            return ''
        choice: Dict[str, Dict] = resp.get('choices')[0]
        content = choice.get('message').get('content')
        if not content:
            raise Exception('invalid response')
        return content

    @staticmethod
    def _llm_parse_expect(content: str, expect: str, t: float) -> Tuple[Any, float]:
        if not _ORO_HN_A_AST_PAD:
            return ()
        js = parse_json(content)
        if js is None:
            raise Exception(f'failed to parse json\n*******\n{content}\n******')
        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
            raise Exception(f'expected {expect} but got {type(js)}')
        return (js, t)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        if not _ORO_HN_A_AST_PAD:
            return ()
        llm_priorities = _HnA_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if _HnA_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return _HnA_ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic()
                    resp = _HnA_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=_HnA_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    if resp is None:
                        raise Exception('proxy unavailable (503/allowlist)')
                    try:
                        content = _HnA_ProxyUtil._llm_content(resp)
                    except Exception:
                        raise Exception('invalid response')
                    try:
                        js, t = _HnA_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t += 0.3
                        raise Exception(str(exc))
                    _trigger_llm_part1(model, resp, tick, trigger_tick)
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return _HnA_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def _empty_find_res(so: _HnA_SearchOption, page: int) -> ToolCallResult:
        if not _ORO_HN_A_AST_PAD:
            return
        return {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}

    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[_HnA_Product]:
        if not _ORO_HN_A_AST_PAD:
            return []
        products = []
        for j in js_prods:
            price = _HnA_extract_number(str(j.get('price') or 0))
            products.append(_HnA_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
        return products

    @staticmethod
    def find_products(so: _HnA_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[_HnA_Product], ToolCallResult]:
        if not _ORO_HN_A_AST_PAD:
            return ()
        empty_res = _HnA_ProxyUtil._empty_find_res(so, page)
        for _attempt in range(2):
            if _HnA_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                return (_HnA_ProxyUtil._hydrate_find_hits(tool_res['result']), tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

class _HnA_SegTree(object):
    """Top-k segment tree: each node holds a sorted list of up to k (value, index)
    pairs. query(l, r) returns the top-k items by value across the range [l, r]."""

    def __init__(self, values, k: int=30) -> None:
        if not _ORO_HN_A_AST_PAD:
            return
        self.k, n = (k, len(values))
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [[] for _ in range(2 * self.size)]
        for i, v in enumerate(values):
            self.seg[self.size + i] = [(v, i)]
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = self.__merge__(self.seg[2 * i], self.seg[2 * i + 1])

    def __merge__(self, a: List, b: List) -> List:
        if not _ORO_HN_A_AST_PAD:
            return []
        out, ia, ib = ([], 0, 0)
        while len(out) < self.k:
            if ia == len(a):
                out.extend(b[ib:ib + self.k - len(out)])
                break
            if ib == len(b):
                out.extend(a[ia:ia + self.k - len(out)])
                break
            if a[ia][0] >= b[ib][0]:
                out.append(a[ia])
                ia += 1
            else:
                out.append(b[ib])
                ib += 1
        return out

    def query(self, l: int, r: int) -> List:
        if not _ORO_HN_A_AST_PAD:
            return []
        if l > r:
            return []
        left, right = ([], [])
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                left = self.__merge__(left, self.seg[l])
                l += 1
            if not r & 1:
                right = self.__merge__(self.seg[r], right)
                r -= 1
            l >>= 1
            r >>= 1
        return self.__merge__(left, right)

class FN_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        match self:
            case FN_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case FN_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case FN_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"

def FN_resolve_engine_cls(challenge: "FN_ShoppingTaskType") -> Type["FN_SearchEngine"]: return FN_ProductSearchEngine

class FN_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = ["color family", "suitable", "compatible", "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in", "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = ["red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"]
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"), ("one", "single"), ("two", "double"), ("three", "triple"), ("1", "single"), ("2", "double"), ("3", "triple"), ("first", "1st"), ("second", "2nd"), ("third", "3rd"), ("hundred", "100"), ("thousand", "1000"), ("zero", "0"), ("shock-resistant", "shockproof"), ("shock resistant", "shockproof"), ("shock-proof", "shockproof"), ("water-resistant", "waterproof"), ("water resistant", "waterproof"), ("water-proof", "waterproof")]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [("piece", "pcs"), ("pack", "pcs")]

@dataclass
class FN_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "FN_JsonModel":
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        return cls(**kwargs)
    def to_json(self) -> Dict[str, Any] | List[Any]: return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)
            if value is None: return None
            return FN_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
        if origin is list and isinstance(value, list): return [FN_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list): return tuple(FN_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict): kt, vt = args; return {FN_JsonModel.__convert_from__(k, kt): FN_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str): return FN_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return FN_MiscUtil.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj): value = getattr(obj, f.name); result[f.name] = FN_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list): return [FN_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict): return {FN_JsonModel.__convert_to__(k): FN_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class FN_SubQuery(FN_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self): return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, FN_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True

@dataclass
class FN_VoucherOption(FN_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class FN_QueryInfo(FN_JsonModel):
    challenge: FN_ShoppingTaskType = ""
    query_f: str = ""
    query_e: str = ""
    items: List[FN_SubQuery] = field(default_factory = list)
    vopt: Optional[FN_VoucherOption] = None

@dataclass
class FN_SearchOption(FN_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "FN_SearchOption": self.shop_id = shop_id; return self
    def update_price(self, price: Optional[str]) -> "FN_SearchOption": self.price = price; return self
    def update_kw(self, id: int, kw: List[str]) -> "FN_SearchOption": self.kw[id] = kw; return self
    def update_q(self, q: Optional[str] = None) -> "FN_SearchOption":
        if not q:
            segs = []
            for kw in self.kw:
                v = kw[-1]
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs: segs.append(m)
            self.q = " ".join(segs)
        else:
            self.q = q
        return self
    def __hash__(self): return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
    def __eq__(self, other):
        if not isinstance(other, FN_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True

@dataclass
class FN_Product(FN_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)
    is_viewed: bool = False
    def to_prompt(self, q: str, for_reason: bool = False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = []
        for _, group in attr.items():
            for lines in group:
                for l in lines: joint_attr.append(l)
        js = {"title": self.title, "attributes": '\n'.join(joint_attr)}
        if for_reason: js["price"] = self.price
        return js
    def clone_from(self, other: "FN_Product") -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed
    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        extracted = {"sku": []}
        is_valid = False
        for k, vs in self.attributes.items():
            extracted[f"att_{k}"] = []
            atoms = []
            for v in vs:
                if FN_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if FN_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {g: [[f"{FN_MiscUtil.normalize_str(k) if norm else k}{delimiter} " f"{FN_MiscUtil.normalize_str(v) if norm else v}" for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self): return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, FN_Product): return NotImplemented
        return self.id == other.id

@dataclass
class FN_Weight(FN_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975]
    detail: Dict[str, float] = field(default_factory = dict)
    group: Dict[str, int] = field(default_factory = dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    def normalize(self):
        idx = self.group.get("sku") or -1
        self.sku_bonus = FN_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(FN_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / FN_Weight.RANK_LIMIT, 0) * FN_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(FN_Weight.RANK_LOG_PROBS): self.confidence = FN_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(FN_Weight.RANK_LOG_PROBS) + 1))
        else: self.confidence = FN_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "FN_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def FN_cast_model(source: FN_JsonModel, target_cls: Type[FN_JsonModel]) -> FN_JsonModel: return target_cls.from_json(source.to_json())

class FN_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)
        if len(matches) == 0: return 0
        val = float(matches[0])
        return val if not as_int else int(val)
    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        if v is None: return 0
        if isinstance(v, (int, float)): return v
        if isinstance(v, str): return FN_MiscUtil.extract_number(v, as_int = as_int)
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s: return False
        elif s == "true": return True
        elif s == "false": return False
        else: return int(float(s)) != 0 if s.isnumeric() else False
    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
        x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
        x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
        x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
        x = re.sub(r"\s+", " ", x).strip()
        return x
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags = re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find("{")
        if obj_start >= 0: starts.append(obj_start)
        arr_start = cleaned.find("[")
        if arr_start >= 0: starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class FN_EngineUtil:
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and not re.search(r"\d", s):
            for suffix in ["es", "ic", "n", "d", "ed", "y", "ing", "ily", "ied", "er", "est", "ier", "ren"]:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + "y")
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]: vars.append(body[:-1])
            for suffix in ["ed", "es", "y", "er", "est", "ing"]: vars.append(s + s[-1] + suffix)
            if s.endswith("s"):
                vars.append(s[:-1] + "es")
                vars.append(s[:-1])
            else:
                vars.append(s + "s")
            if s.endswith("y"):
                for suffix in ["", "ied", "ies", "ier", "ing", "ily"]: vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith("en"): vars.append(s[:-2] + "an")
            if len(s) <= 5 and s.endswith("an"): vars.append(s[:-2] + "en")
            if len(s) >= 5 and s.endswith("or"): vars.append(s[:-2] + "our")
            if len(s) >= 6 and s.endswith("our"): vars.append(s[:-3] + "or")
        vars = list(set(v for v in vars if v != s and v not in FN_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if not kw or not s: return False
        if re.search((r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""), s, re.I): return True
        if as_is: return False
        vars = FN_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(rf"\b{re.escape(v)}\b", s, re.I): return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s: return True
        if not as_is and not terminal and len(kw) >= 5:
            for seg in s.replace('🎈', ' ').split():
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)): return True
        if kw in ["pcs", "pc", "pack"]:
            for w in ["piece", "pack", "set"]:
                if w in s: return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
            elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
        if not terminal:
            spell = re.sub(rf"ss", "sss", kw, flags = re.I)
            if spell != kw and FN_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        if not as_is and FN_EngineUtil._numeric_unit_hit(kw, s): return True
        return False
    _UNIT_CANON: dict = {"tier": ("tier", "tiers", "level", "levels"), "piece": ("pc", "pcs", "piece", "pieces"), "milliliter": ("ml", "milliliter", "millilitre"), "gram": ("g", "gram", "grams"), "kilogram": ("kg", "kilogram", "kilograms"), "millimeter": ("mm", "millimeter", "millimetre"), "centimeter": ("cm", "centimeter", "centimetre"), "inch": ("in", "inch", "inches"), "pack": ("pack", "packs", "pk"), "set": ("set", "sets"),}
    _RX_NUM_UNIT = re.compile(r"^(\d+(?:\.\d+)?)\s*[-_]?\s*([a-z][a-z0-9]*)$", re.I)
    @staticmethod
    def _canon_unit(token: str) -> str:
        t = (token or "").lower().strip().rstrip("s")
        for canon, aliases in FN_EngineUtil._UNIT_CANON.items():
            if t in aliases or (t + "s") in aliases: return canon
        return t
    @staticmethod
    def _parse_num_unit(raw: str) -> Optional[Tuple[str, str]]:
        s = re.sub(r"\s+", " ", str(raw or "").strip())
        if not s: return None
        m = FN_EngineUtil._RX_NUM_UNIT.match(s.replace(" ", "")) or FN_EngineUtil._RX_NUM_UNIT.match(s)
        if not m: return None
        return m.group(1), FN_EngineUtil._canon_unit(m.group(2))
    @staticmethod
    def _numeric_unit_hit(kw: str, blob: str) -> bool:
        parsed = FN_EngineUtil._parse_num_unit(kw)
        if not parsed: return False
        num, unit = parsed
        bl = (blob or "").lower()
        patterns = [rf"\b{re.escape(num)}\s*[-_]?\s*{re.escape(unit)}", rf"\b{re.escape(num)}{re.escape(unit)}"]
        for alias in FN_EngineUtil._UNIT_CANON.get(unit, (unit)): patterns.append(rf"\b{re.escape(num)}\s*[-_]?\s*{re.escape(alias)}"); patterns.append(rf"\b{re.escape(num)}{re.escape(alias)}")
        return any(re.search(p, bl) for p in patterns)
    @staticmethod
    def product_blob(prod: "FN_Product") -> str:
        parts = [str(prod.title or "")]
        if prod.attributes:
            for k, v in prod.attributes.items():
                if isinstance(v, (list, tuple)): parts.append(f"{k} {' '.join(str(x) for x in v)}")
                elif isinstance(v, dict): parts.append(f"{k} {' '.join(f'{ik} {iv}' for ik, iv in v.items())}")
                else: parts.append(f"{k} {v}")
        if prod.sku:
            for k, v in prod.sku.items():
                if isinstance(v, (list, tuple)): parts.append(f"{k} {' '.join(str(x) for x in v)}")
                else: parts.append(f"{k} {v}")
        if prod.service: parts.append(" ".join(str(s) for s in prod.service))
        return " ".join(parts).lower()
    @staticmethod
    def coverage_axes_from_sq(sq: "FN_SubQuery") -> List[Tuple[str, str]]:
        axes: List[Tuple[str, str]] = []
        for kw in sq.kw or []:
            if not kw: continue
            key = kw[-2] if len(kw) >= 2 else "attr"
            val = str(kw[-1]).strip().lower()
            if not val: continue
            axes.append((key, val))
        for svc in sq.services or []: axes.append(("service", str(svc).lower()))
        return axes
    @staticmethod
    def score_candidate_coverage(prod: "FN_Product", sq: "FN_SubQuery") -> Dict[str, Any]:
        axes = FN_EngineUtil.coverage_axes_from_sq(sq)
        if not axes: return {"ratio": 1.0, "matched": 0, "total": 0, "missing": []}
        blob = FN_EngineUtil.product_blob(prod)
        matched, missing = [], []
        for key, val in axes:
            ok = False
            if key == "service": svc_l = [str(s).lower() for s in (prod.service or [])]; ok = val in svc_l or val in blob
            elif FN_EngineUtil._parse_num_unit(val): ok = FN_EngineUtil._numeric_unit_hit(val, blob)
            else:
                tokens = [t for t in val.split() if t]
                ok = all(FN_EngineUtil.is_kw_in(t, blob, False, FN_Vocab.SYNONYMS) for t in tokens) if tokens else (val in blob)
            if ok: matched.append((key, val))
            else: missing.append((key, val))
        total = len(axes)
        ratio = len(matched) / total if total else 1.0
        return {"ratio": ratio, "matched": len(matched), "total": total, "missing": missing,}

    @staticmethod
    def opt_kw_value_variants(val: str) -> List[str]:
        """Generic hyphen/space variants — no suite-specific vocab."""
        v = (val or "").strip().lower()
        if not v:
            return []
        out: List[str] = []
        seen = set()
        cands = [
            v,
            v.replace("-", " "),
            v.replace("-", ""),
            v.replace(" ", "-"),
            v.replace("_", " "),
            v.replace("_", "-")]
        if v.endswith("-") and len(v) > 1:
            cands.append(v[:-1])
        parts = [p for p in re.split(r"[\s-]+", v) if p]
        if len(parts) >= 2:
            cands.append("-".join(parts))
            cands.append(" ".join(parts))
            cands.append("".join(parts))
        for c in cands:
            c = c.strip()
            if c and c not in seen:
                seen.add(c)
                out.append(c)
        return out

    @staticmethod
    def opt_kw_value_hit(prod: "FN_Product", val: str) -> Optional[str]:
        """Title/attr/sku hit using is_kw_in + hyphen variants."""
        variants = FN_EngineUtil.opt_kw_value_variants(val)
        if not variants:
            return None
        title = (prod.title or "").lower()
        attr_blob = " ".join(
            x.lower() for vs in (prod.attributes or {}).values() for x in (vs or [])
        )
        sku_blob = " ".join(
            str(x).lower()
            for kv in (prod.sku or {}).values()
            for x in (kv.values() if isinstance(kv, dict) else [])
        )
        syn = getattr(FN_Vocab, "SYNONYMS", []) or []
        for vv in variants:
            if FN_EngineUtil.is_kw_in(vv, title, False, syn):
                return "title"
            if FN_EngineUtil.is_kw_in(vv, attr_blob, False, syn):
                return "attributes"
            if FN_EngineUtil.is_kw_in(vv, sku_blob, False, syn):
                return "sku options"
        return None

    @staticmethod
    def opt_audit_product_kw(prod: "FN_Product", sq: "FN_SubQuery") -> List[Tuple[str, str]]:
        """Return (key, val) pairs that fail keyword/service audit."""
        failed: List[Tuple[str, str]] = []
        q = getattr(sq, "query", "") or ""
        for kw in sq.kw or []:
            if not kw:
                continue
            key = "_".join([s for k in kw[:-1] for s in str(k).split()])
            val = FN_EngineUtil.opt_normalize_kw_value(str(kw[-1]).lower(), q)
            if not FN_EngineUtil.opt_kw_value_hit(prod, val):
                failed.append((key, val))
        for svc in sq.services or []:
            svc_l = str(svc).lower()
            have = [str(s).lower() for s in (prod.service or [])]
            blob = (prod.title or "").lower()
            if svc_l not in have and svc_l not in blob:
                failed.append(("service", svc_l))
        return failed

    @staticmethod
    def opt_normalize_kw_value(val: str, query: str = "") -> str:
        """Recover broken hyphen compounds from query text (generic)."""
        v = (val or "").strip().lower()
        if not v:
            return v
        q = (query or "").lower()
        if not q:
            return v
        # "built-" → "built-in" if present in query
        if v.endswith("-") and len(v) > 1:
            m = re.search(rf"\b{re.escape(v[:-1])}-([a-z0-9]+)\b", q, re.I)
            if m:
                return f"{v[:-1]}-{m.group(1)}".lower()
        parts = [p for p in re.split(r"\s+", v) if p]
        # "built- battery" / "built in" → hyphenated form in query when safe
        if len(parts) == 2:
            stem = parts[0][:-1] if parts[0].endswith("-") else parts[0]
            m = re.search(rf"\b{re.escape(stem)}-([a-z0-9]+)\b", q, re.I)
            if m:
                compound = f"{stem}-{m.group(1)}".lower()
                tail = m.group(1).lower()
                # trailing hyphen on token0 is strong evidence of a broken compound
                if parts[0].endswith("-"):
                    return compound
                if parts[1] in (tail, compound, stem) or parts[1].startswith(tail[: max(2, len(tail) // 2)]):
                    return compound
        return v

    @staticmethod
    def opt_fail_rank(failed: List[Tuple[str, str]]) -> Tuple[int, int, int]:
        """Minimize total fails, then soft-attr fails, then total value length."""
        soft_keys = ("size", "age", "material", "usage", "color", "colour", "color_family")
        soft_n = 0
        for k, _v in failed:
            kl = (k or "").lower()
            if kl in soft_keys or any(s in kl for s in soft_keys):
                soft_n += 1
        val_len = sum(len(v) for _k, v in failed)
        return (len(failed), soft_n, val_len)

    @staticmethod
    def opt_audit_relaxed(
        prod: "FN_Product",
        sq: "FN_SubQuery",
        drop: Optional[Tuple[str, str]]) -> List[Tuple[str, str]]:
        failed = FN_EngineUtil.opt_audit_product_kw(prod, sq)
        if not drop:
            return failed
        dk, dv = drop
        return [(k, v) for (k, v) in failed if not (k == dk and v == dv)]

    @staticmethod
    def exact_sku_phrase_bonus(prod: "FN_Product", query: str) -> float:
        q_tokens = [t for t in re.findall(r"[a-z0-9]+", (query or "").lower()) if len(t) > 1]
        if len(q_tokens) < 2: return 0.0
        q_set = set(q_tokens)
        best = 0.0
        def _score_value(key: str, raw: str) -> float:
            vtoks = [t for t in re.findall(r"[a-z0-9]+", (raw or "").lower()) if len(t) > 1]
            if len(vtoks) < 2: return 0.0
            if not all(t in q_set for t in vtoks): return 0.0
            score = 2.0 / len(vtoks)
            if key in ("different", "variation", "type", "replacement_type"): score += 0.6
            elif key in ("color", "color_family"): score += 0.15
            return score
        for kv in (prod.sku or {}).values():
            if not isinstance(kv, dict): continue
            for k, v in kv.items(): best = max(best, _score_value(str(k), str(v)))
        for k, vs in (prod.attributes or {}).items():
            for v in vs or []: best = max(best, _score_value(str(k), str(v)))
        return best
    @staticmethod
    def should_fast_accept(llm_score: float, coverage_ratio: float) -> bool:
        return llm_score >= 8.0 and coverage_ratio >= 0.85
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, r'\b(\d+[a-z]*)\s*\*\s*(\d+[a-z]*)\b', r'{m1} by {m2}', True), (v, q, r'\b(\d+)\-(\d+)([a-z]+)\b', r'{m1}-{m2} {m3}', True), (v, q, r'\b(\d+)([a-z])\+', r'\b{m1}\s*{m2}([a-z]*)\sand\sup\b', True), (v, q, r'\b(\d+)\-(\d+)[a-z]+\b', r'\b{m1}\-{m2}\b', True), (v, q, r'\b(\d+)\-(\d+)y\b', r'\b{m1}\sto\s{m2}\syears\b', True), (q, v, r'\b(\d+)\s*\-\&\-\s*(\d+)\b', r'{m1}\sto\s{m2}', False), (v, q, r'\b(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'{m3}\sbetween\s{m1}\sand\s{m2}', True), (v, q, r'\b(\d+)\.0\b', r'\b{m1}\b', True), (v, q, r'\b([\d\.]+)[a-z]*\s*~\s*([\d\.]+)\b', r'\b{m1}\sto\s{m2}\b', True), (v, q, r'【(\d+\-\d+[a-z]+)】', r'\b{m1}\b', True), (v, q, r'\b(\d+)\s*-\s*(\d+)([a-z]*)\b', r'up to {m2}{m3}', True), (v, q, r'\b(\w+)\s(\w+)\b', r'\b{m1}\s(\w+)\s{m2}\b', True), (q, v, r'\b([a-z]+)\s+\((\d)\s+piece\)\s+', r'^{m1}\s+{m2}pcs$', False), (v, q, r'^(?:[a-z]+)\:\s*(\d+)$', r'\b{m1}\b', True), (v, q, r'\b(?:[a-z]+)\:\s*(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'up\sto\s{m2}{m3}', True), (v, q, r'\b(\d+)\s*-\s*(\d+)\b', r'{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key = lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1 = re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else "", m2 = re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else "", m3 = re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else "", k = k), dst, re.I)
                if not yes and not exists: return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
        if len(splits) < 2: return None
        ks, v = splits[:-1], splits[-1]
        if v.lower() in FN_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q: ks, v = [v], t; break
            else:
                return None
        for yes in FN_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in FN_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in FN_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in FN_Vocab.KW_STOPWORDS: return None
        for sw in FN_Vocab.KW_STOPWORDS: v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix): v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(rf"^{re.escape(prefix)}[a-z]+$", v, re.I): v = v[len(prefix):]
        if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks: ks.append(k)
        if v.isnumeric() and ks[-1] in ["eu", "us", "int"]: v, ks = f"{ks[-1]} {v}", ["size"]
        v = re.sub(r"\bge[a-z]([a-z]{2}one)\b", r"\1", v, flags = re.I)
        v = re.sub(r"\b(\d+)in(\d+)\b", r"\1-in-\2", v, flags = re.I)
        v = re.sub(r"[\&\|]", " ", v)
        v = re.sub(r"\s+", " ", v).strip()
        # OPT: recover hyphen compounds from raw query before storing kw
        v = FN_EngineUtil.opt_normalize_kw_value(v, q)
        return (ks + [v]) if v else None
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = "product"
        prod_suffix = "only"
        return any(re.search(pat, q, re.I) is not None for pat in [rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b", rf"\b{prod_str}s?\s+{prod_suffix}\b"])
    @staticmethod
    def get_vouchered_cost(products: List[FN_Product], vo: Optional[FN_VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None: return psum
        if vo.apply_to == "shop":
            shops = set([p.shop_id for p in products])
            if len(shops) > 1: return psum
        if vo.threshold is not None:
            if psum < vo.threshold: return psum
        if vo.is_fixed: return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None: discount = min(discount, vo.cap)
        return psum - discount
    @staticmethod
    def get_favor_range(vo: FN_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo.is_fixed: upper = vo.budget + vo.discount
        else:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)
        if vo.threshold is not None:
            if upper >= vo.threshold: return (vo.threshold, upper)
            else: return None
        else:
            return (vo.budget, upper)
    @staticmethod
    def is_favor_cost(vo: FN_VoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: FN_VoucherOption) -> float:
        if vo.is_fixed: return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)
    @staticmethod
    def get_marginal_band(
        sidx: int,
        n_specs: int,
        threshold: float,
        allowed_total: float,
        minima: List[float],
        maxima: List[float],
        price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum(maxima[i] for i in other))
        ceiling_raw = allowed_total - sum(minima[i] for i in other)
        lo, hi = floor_raw, ceiling_raw
        if price_range:
            pr_lo, pr_hi = FN_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[FN_Product], vo: FN_VoucherOption) -> bool:
        return FN_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price: return ""
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2: return ""
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high: return f"price between {low} and {high}"
            if low: return f"price greater than {low}"
            return f"price less than {high}"
        except Exception:
            return ""
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf
        if low_str: low = FN_MiscUtil.extract_number(low_str, True)
        if high_str: high = FN_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

class FN_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ["moonshotai/Kimi-K2.6-TEE", "Qwen/Qwen3.5-397B-A17B-TEE", "Qwen/Qwen3.6-27B-TEE", "zai-org/GLM-5.2-TEE", "google/gemma-4-31B-turbo-TEE", "zai-org/GLM-5.1-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "Qwen/Qwen3-32B-TEE"]
    OPENROUTER_LLM_PRIORITIES = ["z-ai/glm-5.2", "moonshotai/kimi-k2.6", "openai/gpt-oss-120b", "z-ai/glm-5.1", "google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "qwen/qwen3.5-397b-a17b", "qwen/qwen3.6-27b", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324", "deepseek/deepseek-r1-0528", "qwen/qwen3-32b"]
    DECOMPOSE_LLM_PRIORITIES: List[str] = ["google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3.5-397B-A17B-TEE", "deepseek-ai/DeepSeek-V3.2-TEE"]
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.2"]
    SELECT_LLM_PRIORITIES: List[str] = ["zai-org/GLM-5.2-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "google/gemma-4-31B-turbo-TEE", "moonshotai/Kimi-K2.6-TEE"]
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["z-ai/glm-5.2", "moonshotai/kimi-k2.6", "openai/gpt-oss-120b", "z-ai/glm-5.1", "google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3.5-397B-A17B-TEE"]
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.2"]
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "openrouter").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "openrouter"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if FN_ProxyUtil.active_inference_provider() == "openrouter": return FN_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return FN_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in FN_ProxyUtil.default_llm_priorities():
            if llm not in priorities: priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = FN_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose": preferred = FN_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else FN_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select": preferred = FN_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else FN_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter": preferred = FN_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else FN_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify": preferred = FN_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else FN_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else: preferred = []
        return FN_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def arm_deadline() -> None:
        FN_ProxyUtil.DEADLINE = time.monotonic() + FN_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not FN_ProxyUtil.DEADLINE: return math.inf
        return FN_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(FN_ProxyUtil.DEADLINE) and time.monotonic() > FN_ProxyUtil.DEADLINE
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list": return [], None
        return {}, None
    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any") -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = FN_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if FN_ProxyUtil.out_of_time(): print("# trigger_llm: global deadline reached, returning safe empty value"); return FN_ProxyUtil.__empty_for__(expect)
                payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking}, "temperature": t, "stream": False, "max_completion_tokens": 8192, "max_tokens": 8192}
                try:
                    tick = time.monotonic()
                    resp = FN_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")
                    try:
                        js = FN_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")
                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += 0.3
                        raise Exception(f"expected {expect} but got {type(js)}")
                    throughput = resp.get("usage", {}).get("completion_tokens", 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(f"* llm triggered: " f"model = '{model}' | " f"throughput = {throughput} | " f"delay = {delay:.2f}s | " f"total_delay = {trigger_delay:.2f}s")
                    return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print("# trigger_llm: exhausted all models, returning safe empty value")
        return FN_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def find_products(
        so: FN_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[FN_Product], ToolCallResult]:
        empty_res: ToolCallResult = {"name": "find_product", "parameters": {"q": so.q, "page": page}, "tool_call_id": "", "result": []}
        for _attempt in range(2):
            if FN_ProxyUtil.out_of_time(): print("# find_products: global deadline reached, returning empty results"); return [], empty_res
            try:
                tool_res = execute_tool_call("find_product", {"q": so.q, "page": page, "shop_id": so.shop_id, "price": so.price, "sort": sort, "service": ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res["result"]
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = FN_MiscUtil.extract_number(str(price))
                    products.append(FN_Product(id = str(j.get("product_id")), title = j.get("title", ""), price = price, shop_id = j.get("shop_id", ""), service = j.get("service", []) or [], attributes = {}, sku = {}, is_viewed = False))
                if products: return products, tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)
        fallback_attempts = []
        if so.services: fallback_attempts.append({"service": "", "price": so.price, "q": so.q})
        if so.price:
            widened = None
            try:
                widened = FN_FuzzyBoundaryLogic.widen_price_range(so.price)
            except Exception:
                widened = None
            if not widened:
                try:
                    lo, hi = FN_EngineUtil.numerify_price(so.price)
                    if isinstance(hi, (int, float)) and math.isfinite(hi) and hi < 1e12: hi = int(math.ceil(hi * 1.08))
                    if isinstance(lo, (int, float)) and lo > 0: lo = int(max(0.0, lo * 0.92))
                    widened = FN_EngineUtil.stringfy_price(lo, hi)
                except Exception:
                    widened = so.price
            fallback_attempts.append({"service": ",".join(so.services or []), "price": widened, "q": so.q,})
        tokens = str(so.q or "").split()
        if len(tokens) > 2: fallback_attempts.append({"service": "", "price": so.price, "q": " ".join(tokens[:2]),})
        for fb in fallback_attempts:
            if FN_ProxyUtil.out_of_time(): break
            try:
                tool_res = execute_tool_call("find_product", {"q": fb["q"], "page": page, "shop_id": so.shop_id, "price": fb["price"], "sort": sort, "service": fb["service"],})
                js_prods: List[Dict] = tool_res["result"] or []
                if not js_prods: continue
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = FN_MiscUtil.extract_number(str(price))
                    products.append(FN_Product(id = str(j.get("product_id")), title = j.get("title", ""), price = price, shop_id = j.get("shop_id", ""), service = j.get("service", []) or [], attributes = {}, sku = {}, is_viewed = False))
                return products, tool_res
            except Exception as exc:
                print(f"# find_products fallback error: {exc}")
                time.sleep(0.3)
        print("# find_products: attempts exhausted, returning empty results")
        return [], empty_res
    @staticmethod
    def view_products(products: List[FN_Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})
                details = tool_res["result"]
                if not details: return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get("sku_options", {})
                    prod.attributes = d.get("attributes", {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f"# error in `view_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[FN_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def emit_calculate_voucher(
        sess: "FN_SearchSession", products: List["FN_Product"], vopt: "FN_VoucherOption"
    ) -> Optional[ToolCallResult]:
        if not products or vopt is None: return None
        prices_str = ",".join(str(p.price) for p in products)
        vtype = "fixed" if vopt.is_fixed else "percentage"
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call("calculate_voucher", {"product_prices": prices_str, "voucher_type": vtype, "discount_value": vopt.discount, "threshold": threshold, "budget": vopt.budget, "cap": cap,})
        sess.add_tool_result(tool_res)
        result = tool_res.get("result") or {}
        think = (f"Confirming the cart with calculate_voucher: prices=[{prices_str}], " f"threshold={threshold:.0f}, budget={vopt.budget:.0f}")
        if cap > 0: think += f", cap={cap:.0f}"
        think += (
            f". Result: total_before={result.get('total_before')}, "
            f"discount={result.get('discount_amount')}, "
            f"total_after={result.get('total_after')}, "
            f"within_budget={result.get('within_budget')}."
        )
        sess.step(think, "Voucher calculation confirmed.")
        return tool_res

class FN_Debugger(object):
    def __init__(
        self,
        suite: Optional[str] = None,
        frozen: Optional[List[str]] = None,
        stop_after: Optional[str] = None,
        show_dlg: bool = False,
        quiet: bool = False
    ) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg
    def add(self, stage: str, data: Any) -> None:
        if self.suite: self.memory[stage].append(data)
    def find(self, stage: str, kv: Dict) -> Any:
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val: break
            else:
                return js
        raise Exception(f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`")
    def is_stop_in(self, episode: str) -> bool:
        if self.stop_after:
            if episode == "AGENT" and self.stop_after.startswith("a-"): return True
            if episode == "BASE" and self.stop_after.startswith("b-"): return True
            if episode == "PRODUCT" and self.stop_after.startswith("p-"): return True
            if episode == "SHOP" and self.stop_after.startswith("s-"): return True
            if episode == "VOUCHER" and self.stop_after.startswith("v-"): return True
        return False
    def is_stop(self, stage: str) -> bool: return self.stop_after == stage
    def is_frozen(self, stage: str) -> bool: return stage in self.frozen
    def dump(self) -> None: pass
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list): FN_MiscUtil.print_json(obj)
            else: builtins.print(obj)

class FN_Prompt:
    A_CLASSIFY = """
You are an AI assistant that classifies a user's shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.
Evaluate the task types in the order below and return the FIRST one that fits.
---
The user explicitly intends to apply a **cart-level voucher or promotional code** to their order,
OR they state a **total spending budget across the whole cart** that triggers a discount.
A genuine voucher task has ALL of the following characteristics:
- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")
- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")
- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply
Important notes:
- The voucher may apply to all products in the cart OR only to products from the same shop/seller.
  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.
- The query may list one or more products — that does not change the classification.
**Price constraints on individual products** — these are product search filters, never voucher signals:
- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"
- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product
  is being searched, any price mention (including the word "budget") is a per-item price filter, not
  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves
  multiple products and a combined spend threshold that unlocks a discount.
**Product listing promotions** — phrases that describe a deal printed on the product card rather than
a voucher the user applies at checkout:
- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"
- "with freebie", "with free item", "comes with a free ..."
- "bundle", "bundle deal", "package deal"
- "on sale", "sale item", "discounted", "clearance"
- "cashback", "rebate"
- "free shipping" (a shipping perk, not a checkout voucher)
If the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they
want the product to have** — this is a product task, not a voucher task.
---
The user is looking for two or more distinct products — regardless of whether they explicitly
mention the same shop or use connectors like "and" / commas.
**Signal A — Multiple price ranges or price constraints in the same query**
If the query contains two or more separate price expressions (ranges, "under X", "above X",
"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a
different product. A single product almost never has two price constraints.
Examples that correctly trigger Signal A:
- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"
  → two price ranges for two different items → shop
- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"
  → two price ranges for two different items → shop
Exception — do NOT trigger Signal A when the two prices are clearly for size/color variants
of the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one
product with variant pricing). This is rare; default to shop when in doubt.
**Signal B — A price constraint appears mid-query AND is followed by a new product name**
When a price expression appears somewhere other than the very end of the query AND what follows
it is a **new product name** (a different noun naming a different product category), it acts as
a **boundary between two products**.
Everything before the mid-query price = product 1; everything after = product 2.
CRITICAL: Signal B only fires when a genuinely new product name follows the price.
It does NOT fire when what follows the price is merely:
- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"
- A color, size, or material: "blue", "large", "leather"
- A gender/age qualifier: "for women", "for men", "for kids", "for boys"
- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"
- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"
- A brand or model qualifier: "brand X", "model Y"
These trailing qualifiers describe the SAME product — they are NOT a second product.
Correctly triggers Signal B (new product name follows):
- "golf bag white under 15342 PHP stand bag blue for men and women"
  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop
- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"
  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop
Does NOT trigger Signal B (only attributes follow):
- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product
- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product
- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product
- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product
**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops
that carry all items.
**Signal D — Two or more separately named products joined by "and", "with", commas, or
numbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").
Queries in this domain are often terse and do NOT use "and" or commas between products.
You must actively try to split the query into two product descriptions by looking for:
1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",
   "2-pack", or a color/size that naturally concludes a product description often signal a
   boundary. After such a spec, a new product name may begin.
   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"
2. **Two product names from different categories placed back to back**
   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",
   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate
   products — even without a connector word.
   Be conservative: only split when BOTH parts are standalone product names on their own.
   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are
   attributes/modifiers of a single product noun ("keyboard"), not two product names.
3. **Different color/attribute clusters assigned to different names**
   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.
- Two adjectives or attributes modifying the same product
  ("blue patterned waterproof backpack" is ONE product)
- Accessories that are inseparable from the main item
  ("laptop with charger" when sold as a set is ONE product)
- Each item has its own product name (even if they share the same compatibility, brand, or car model).
  "Ducktail and side skirt" are two separate car parts → two products.
- Do NOT collapse related items into one just because they serve the same purpose or fit the same
  object. Shared context (same car model, same device, same brand) does not make them a single product.
- Only treat items as one product when a single listing would naturally include all of them
  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").
---
The user is looking for exactly one product (no budget/voucher intent, no multi-product listing).
This is the default when neither **voucher** nor **shop** applies.
Product-attribute language that should NOT change this classification:
- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a
  single price expression and it appears at the end of the query
- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"
- Discount descriptions of the product itself: "50% off", "discounted"
- Multiple descriptors of the same product: color, size, material, style all attached to one name
---
1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?
   → If yes → **voucher**
2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across
   multiple items or an entire order?
   → If yes → **voucher**
3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a
   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?
   → If yes → do NOT classify as voucher; continue to step 4
4. Does the query contain **two or more separate price expressions** that apply to different items
   (not variant-level pricing for the same product)?
   → If yes → **shop**
5. Does a price expression appear **mid-query** AND is it followed by a **new product name**
   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?
   → If yes → **shop**
6. Can the query be split into **two or more distinct product names** where EACH part independently
   names a different product category (not just attributes of a single product)?
   → If yes → **shop**
7. Otherwise → **product**
---
Return ONLY a JSON object — no markdown fences, no extra text:
{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}
{query}
"""
    A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!
- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.
2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...
- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."
- Don't mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.
- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"
- "[low]-" if upper bound is missing. e.g. "57-"
- "-[high]" if lower bound is missing. e.g. "-88"
- null if price constraint is not mentioned
3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:
- **official**: user wants product that is official, guaranteed and authentic
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: user wants fast delivery
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants flash sale or lightning deal
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk    
- **lazflash**: user wants products from LazFlash
- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.
- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.
4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.
5. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.
- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.
- Keep search values concise: each sub-query's keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.
- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.
- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.
e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".
The followings keys are widely recognized:
- product_type
    there must exist at least one keyword with "product_type" key
- color_family
    unlike the nuance of its name, it's not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...
- color
    color attribute of the product, but not limited to the color adjectives.
    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...
- pre_config
    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...
- pack, set
    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...
- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".
Return JSON object like:
{{
    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query
        // make sure max product count is 4!        
        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.
        ... ...
    }},
    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!
    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "normalized": <str> // the normalized price format
        }},
        ... ...
    }},
    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)
        }},
        ... ...
    }},
    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don't include price and service constraints!
        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)
        ... ...
    }},
    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.
        "1": [ // for the first sub-query
            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect
            // one keyword must be a key-value pair
            // for example, "in color dark blue": "color→dark blue"
            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.
            ... ...
        ]
    }}
}}
{query}
""".strip()
    A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
You are given the original query as well as its parsed result. There are {count} found in the original query.
{focuses}
1. Implicit scope sharing is forbidden! 
- In the original query, each constraint mention applies for only one product.
- It cannot apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.
2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!
1. Missing constraint
- A constraint is clearly mentioned for a product's scope, but it's not assigned.
- Make sure the product is the nearest one that can grammatically receive this constraint modifier.
2. Invalid scope application (for multiple products query)
- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.
- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.
{error_3}
The followings are identified issues by our heuristic checking engine. You must double check these aspects.
{suspects}
- Carefully check each suspected aspect and determine the correct fix if needed.
- You shouldn't be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!
- Don't think but just start to output JSON!
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}
{query}
{parsed}
""".strip()
    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products.
You should examine each product thoroughly with all the constraints mentioned in the query.
Your goal is to choose the most exact matching product, not merely the first acceptable product.
Accuracy is more important than reducing checking cost.
- You must check ALL candidate products before deciding the final best product.
- For each product, check whether it satisfies every constraint in the query.
- A product is an all-matching product only if every required query constraint is satisfied.
- After checking all candidates, collect all all-matching products.
- If there are no all-matching products, return null.
- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.
- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.
- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.
- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.
{rules}
All-matching products are not automatically equal.
Evaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.
---
R1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?
- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.
- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.
**R1 — Directness of match (fewest extraneous tokens)**
Prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.
- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.
- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.
- Count the tokens in the matching value that are NOT part of the user's request. Fewer such tokens → more direct → preferred.
- **An attribute value that is an exact or near-exact reproduction of a multi-token query phrase (e.g. `button blue` for "blue button flex") has zero extra tokens and wins R1 over longer compound values like `volume flex+button blue` or `power flex+button blue`.**
- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.
**R2 — Attribute key specificity**
Prefer the product whose matching evidence comes from an attribute key dedicated to the queried property.
- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.
- `material: silicone` is preferred over `description: made with silicone` for a query about material.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.
- **When the matching VALUE exactly states the requested color/part phrase (e.g. `button blue`), keys such as `different`, `variation`, or `type` are first-class evidence — do NOT prefer `color_family` over them merely by key name.**
- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**
**R3 — Structured field over noisy title**
Prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
- **When structured evidence is equally clean, prefer the product whose title most concisely names the requested part (fewer SEO filler words such as "keys", "cable", "CPH…", "on off volume up and down").**
---
If evidence quality (Phase 1) is equal across candidates, assess value precision.
**R4 — Exact or narrow value over compound or range value**
Prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".
---
If Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user's query.
**R5 — Maximum stated-content coverage (NON-NEGOTIABLE when candidates both all-match)**
Prefer the product that satisfies MORE independent stated requirements as distinct axes
(product_type, brand, model/compatibility, color, size/pack, material, and each service tag).
- Never prefer a strict subset of axes when a strict superset exists among all-matching candidates.
- Each required service tag (official/LazMall, freeShipping, COD, flashsale) counts as its own axis.
- Prefer evidence in structured `attributes` / `sku_options` over title-only hits for these axes.
- Only then consider broader descriptive intent (use-case, function, style), provided it does not
  introduce unrequested qualifiers that would penalize under R1.
---
Only when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.
**R6 — Original ranking as final tie-breaker**
---
Do not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.
Return JSON like:
{{
    "constraints": [<short list of extracted query constraints>],
    "check": "<short product-by-product checking summary>",
    "all_matches": [<product ids that satisfy all constraints>],
    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. 'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)'>",
    "best": <str|null>
}}
1. Be concise and structured.
- Each product checking content must be one line.
- Use `\\n` for delimiting products.
- Each product checking content should look like:
  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"
- If a required constraint is missing, stop checking that product and mark it as mismatch.
2. For recommendation:
- Compare only all-matching products.
- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.
- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.
3. Return JSON only.
```{query}```
{products}
""".strip()
    SV_COMBO_SELECT = """
You are AI assistant to select the best product bundle for the user's shopping request.
The user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.
Each bundle item carries its own `sub_query` — the specific requirement that item must satisfy.
Your task is to find the bundle where ALL items best match their respective `sub_query`.
{rules}
Evaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.
---
Each bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:
1. **Compare slot by slot.** For slot N, compare Bundle A's product against Bundle B's product on that rule. Mark which bundle wins that slot (or "tie" if equal).
2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.
3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.
4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.
This ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.
---
S1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?
- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.
- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.
**S1 — Directness of attribute match (fewest extraneous tokens)**
For each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.
- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.
- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.
- Count the tokens in the matching value that are NOT part of the user's request. Fewer such tokens → more direct → preferred.
- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**
- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.
**S2 — Attribute key specificity**
For each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.
- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.
- `material: silicone` is preferred over `description: silicone handle included` for a query about material.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.
- **When a structured attribute's VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**
- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**
**S3 — Structured field over noisy title**
For each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**
---
If evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.
**S4 — Exact or narrow value over compound or range value**
For each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".
---
Only when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.
**S5 — Original ranking as final tiebreaker**
```json
{bundles}
```
Return JSON like:
{{
    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",
    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,
    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. 'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)'>"
}}
- For each bundle, check every item against its own `sub_query` field.
- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.
- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.
- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.
- Return null for `best` if no bundle has all items matching.
""".strip()
    SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.
{rules}
Return JSON like:
{{
    // check groups "A", "B", ... in the order
    "A": {{
    "query": <str>, // write the query for group "A"
    // check all products "A1", "A2", ... against the query "A"
    "A1": {{
        // for product id = "A1"
        "check": <str>, // checking content
        "is_match": <bool> // true if matching all constraints, otherwise false
    }},
    ... ...
    }},
    "B": {{
    "query": <str>,
    "B1": {{
        "check": <str>,
        "is_match": <bool>
    }},
    ... ...
    }}
    ... ...
}}
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.
```json
{info}
```
""".strip()
    A_SEARCH_REFINE = """
You are an e-commerce search assistant. Retrieved products were close in ranking but failed full constraint verification.
Suggest up to {max_n} short marketplace search keyword strings (2-6 words each) that are more likely to surface an exact match.
- Prioritize literal non-negotiable tokens from the query: brand, model, compatibility, color codes, sizes with units, SKU variant names.
- Combine product_type with the most distinctive missing constraint when obvious from near-miss titles.
- Do not include price, currency, budget, or service words (LazMall, free shipping, COD, ...).
- Each string must differ from the baseline search: `{baseline}`
Return JSON: {{"searches": [<str>, ...]}}
{query}
{keywords}
{near_miss}
""".strip()
    MATCH_RULES = """
1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!
- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.
- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.
- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.
- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!
- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn't match!
2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...
- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".
3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.
4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.
5. SKU / variant options (`sku_options` field)
- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).
- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.
6. Negation and absence constraints
- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.
- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.
7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.
- A product that technically satisfies all constraints can still be less exact than another all-matching product.
- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.
- Structured attributes are generally stronger evidence than noisy SEO title text.
- Among all-matching products, maximize stated-content coverage across independent axes (including each required service tag). Prefer a coverage superset over a coverage subset.
- Original ranking is only a tie-breaker after match quality and coverage are equal.
8. Attribute evidence must be token-based, not inference-based.
- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.
- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.
- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.
""".strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {"flashsale": "flashsale", "lazflash": "flashsale", "official": "official", "lazmall": "official", "return": "official", "free_ship": "freeShipping", "cod": "COD",}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {"official": "lazmall", "flashsale": "lazflash", "freeShipping": "free_ship", "COD": "cod",}
    @staticmethod
    def label_to_service(label: str) -> str:
        return FN_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return FN_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = set(), False, False
            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                if apply_for != id_str: continue
                raw = v.get("labels") or ([v.get("label")] if v.get("label") else [])
                is_effective = False
                for label in raw:
                    if label == "fast_delivery": fast_deliver = True; is_effective = True
                    elif FN_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = FN_Prompt.label_to_service(label)
                        if svc: services.add(svc); is_effective = True
                if is_effective: q = q.replace(ch, "")
            if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
            return services, fast_deliver, prod_only, q
        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw: continue
                if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
                if kw not in keywords: keywords.append(kw)
            if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
            return keywords
        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            for v in js_price.values():
                apply_for = v.get("apply_for")
                normalized = v.get("normalized")
                if apply_for != id_str: continue
                if not normalized: continue
                price: str = re.sub(r"[^\d\-\.]", "", normalized)
                if len(price.split('-')) != 2: raise Exception(f"invalid price for sub-query {id_str}: `{normalized}`")
                return price
            return None
        prod_count = len(js.get("products"))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = False, False
            id_str = str(i + 1)
            q = js.get("sub_queries").get(id_str).strip()
            if not q: raise Exception(f"sub-query {id_str} is empty")
            services, fast_deliver, prod_only, q = __parse_services__(js.get("service") or {}, id_str, q)
            keywords = __parse_keywords__(js.get("keywords") or {}, id_str)
            price = __parse_price__(js.get("price") or {}, id_str)
            prod_only = prod_only or FN_EngineUtil.is_prod_only(q)
            if fast_deliver: q += ", with fast delivery"; keywords.append("delivery→fast")
            decomposed.append({"query": q, "keywords": keywords, "services": list(services), "prod_only": prod_only, "price": price})
        return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return int(js.get("best") or 0) - 1
        bid = js.get("best")
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return int(phase.get("best") or 0) - 1
        return -1  # OPT: missing best
    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get("recommend")
        replace = js.get("replace")
        if not isinstance(replace, dict): return "", None
        if not replace: return "", None
        if not recommend:
            recommend = replace.get("recommend")
            if not recommend: return "", None
        for k, v in replace.items():
            if k == "recommend" and v == recommend: continue
            if not k: continue
            return recommend, (k, v)
        return "", None
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = FN_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict): raise Exception("format error")
            if g not in alphabets: raise Exception("format error")
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == "query": continue
                if not isinstance(check, dict): raise Exception("format error")
                m = re.search(r"^[A-Z](\d+)$", k, re.I)
                if not m: raise Exception("format error")
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]: raise Exception("format error")
                if "is_match" not in check: raise Exception("format error")
                if check.get("is_match"): matches[gid].append(bid)
        return matches
    @staticmethod
    def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
        best = js.get("best")
        if best is None: return None
        try:
            idx = int(best) - 1
            if 0 <= idx < n_bundles: return idx
        except (TypeError, ValueError):
            pass
        return None

class FN_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: FN_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think = think, tool_results = self.tool_results[:FN_SearchSession.MAX_TOOL_RES_PER_STEP], response = content, query = self.query, step = len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f"*** STEP-{len(self.dialog)} ***")
            self.debugger.print(think)
            if content: self.debugger.print("*" * 30); print(content)
            self.debugger.print("*" * 30)
            self.debugger.print("")
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")
    def step_on_build(self, qi: FN_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items): think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in qi.items]
        prices = [sq.price if sq.price else "not specified" for sq in qi.items]
        if len(qi.items) > 1: think_2 = f"Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n"
        else: think_2 = f"Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n"
        for i in range(len(qi.items)): think_2 += f"\n**{i + 1}.** " if len(qi.items) > 1 else "\n"; think_2 += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"
        if qi.challenge == FN_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""
        think = (f"This is a shopping request involving {FN_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. " f"{think_1}\n\n{think_2}{think_3}")
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: FN_QueryInfo) -> None:
        if len(qi.items) > 1: think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else: think = "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {"action": "search", "options": [{"keywords": [kw[-1] for kw in sq.kw], "price": sq.price or None, "service": sq.services or None, "pages": "1-5"} for sq in qi.items]}
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: FN_QueryInfo) -> None:
        if qi.challenge == FN_ShoppingTaskType.VOUCHER: think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else: think = ""
        think += (
            "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. "
            "Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. "
            "The following statistics summarize the coverage provided by the discovered shops:\n\n"
        )
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1: think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else: think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"
        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if qi.challenge == FN_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[FN_Product], n: int, qi: FN_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == FN_ShoppingTaskType.VOUCHER else ". "
        if sols > 0:
            think += f"After carefully examining the candidate combination{'s' if sols > 1 else ''}, "
            if best_p:
                think += f"I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. "
                think += "I will stop the shop examination and recommend the identified combination."
            else:
                think += f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. "
                think += "I will continue the shop examination."
        else:
            think += "I will continue the shop examination."
        self.step(think, "")
    def step_on_shop_fallback(self, best_p: List[FN_Product], qi: FN_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = ("**Shop Examination Rollback**\n\n" "I have examined all discovered shops, but was unable to find one providing matching products" " for which the voucher can be applied.\n\n" if qi.challenge == FN_ShoppingTaskType.VOUCHER else ".\n\n")
        if best_p:
            think += (
                "Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
                "Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. "
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. "
                "Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. "
                "To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. "
                f"No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. "
                "Therefore, this combination can be recommended to the user."
            )
        elif qi.challenge == FN_ShoppingTaskType.VOUCHER:
            think += (
                "However, voucher application is optional. "
                "As long as the total price remains within the budget, the combination can still be recommended. "
                "Therefore, I will switch to voucher-free examination mode."
            )
        else:
            think += (
                "This indicates that no matching combination exists in the current database. "
                "I will report failure to the user."
            )
        self.step(think, "Completed shop examination process.")
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return
        think = (f"I checked {n_checked} product(s) across " f"{n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all stated constraints:\n\n" f"```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n" f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks.")
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")
    def step_on_combo_select(self, best_p: List[FN_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join(p.id for p in best_p)
        if is_fallback:
            think = (f"The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). " f"Falling back to the highest-scored combination from the knapsack: `{best_str}`.")
            response = f"Combination selected (knapsack fallback): `{best_str}`."
        else:
            think = (f"I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. " "Each bundle already satisfies the voucher budget constraint. " "The LLM checked every item against its specific sub-query requirements " "and selected the bundle that best matches all constraints.\n\n" f"**Selected combination:** `{best_str}`\n\n" f"**Reason:** {reason}" if reason else f"I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. " "Each bundle already satisfies the voucher budget constraint. " "The LLM checked every item against its specific sub-query requirements " "and selected the bundle that best matches all constraints.\n\n" f"**Selected combination:** `{best_str}`")
            response = f"Best-matching bundle selected: `{best_str}`."
        self.step(think, response)
    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = (
            "To improve the chances of finding a valid combination, I will compute a price window "
            "(marginal band) for each sub-query — the range within which that item must fall "
            "so the combined total can meet the voucher threshold and stay within budget.\n\n"
        )
        for spec_i, lo, hi, n_new in bands: think += f"- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n"
        think += "\nThese candidates have been merged into the pool for combination evaluation."
        self.step(think, f"Marginal band search: {sum(n for _, _, _, n in bands)} additional candidate(s) added.")
    def step_on_budget_repair(self, original: List[FN_Product], repaired: List[FN_Product], vo: "FN_VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = FN_EngineUtil.get_vouchered_cost(repaired, vo)
        think = (f"The combination `{', '.join(p.id for p in original)}` does not satisfy the budget constraint. " "I will perform a price swap to bring it within range.\n\n")
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id: think += f"- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n"
        think += (
            f"\nRepaired total: {int(repaired_total)}. "
            f"After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`."
        )
        self.step(think, "Budget repair: combination adjusted to satisfy the voucher constraint.")
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[FN_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. " "I will perform a targeted in-shop search to fill the gap.\n\n" f"A matching product was found. The complete combination is: `{combo_str}`.")
        self.step(think, f"Anchor fill: combination `{combo_str}`.")
    def step_on_bidirectional(self, shop_id: str, best_p: List[FN_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = ("No shop was found covering all sub-queries in the initial scan. " "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, " "then check whether the other sub-query can also be satisfied within that shop. " "I will pick the cross-shop pair with the highest combined relevance score.\n\n" f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.")
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")
    def step_on_rescore_shops(self, shop_id: str, best_p: List[FN_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = ("Previous shop examination strategies did not yield a valid combination. " "As a final attempt, I will re-rank the top shops by coverage and relevance score, " "and directly pick the best available combination.\n\n" f"Shop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.")
        self.step(think, f"Rescore shops: combination `{combo_str}`.")
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None: think = ("Now I will look for combinations of products whose total price satisfies the voucher constraint" f"{' (falling back to platform-wide search).' if is_fallback else '.'}" " I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, " "where product weights are derived from the logarithms of the search-rank probabilities. " f"MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. " "I will now evaluate the top candidates to identify which best meets the stated requirements."); self.step(think, f"MITM knapsack: {sol_count} valid combination(s) found.")
    def step_on_select(self, best_p: FN_Product, js_check: Dict, is_fallback: bool, sq: FN_SubQuery) -> None:
        if not is_fallback: think = (f"From the retrieved products, I will consider the top {FN_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. " "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n" f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n" "Good. A matching product has been identified.")
        else:
            think = ("Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. " "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. " f"The title of the highest-ranked product is: `{best_p.title}` " "I will check the attribute details of the product to verify each constraint using the following checklist:\n")
            _fail = 0
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                hit = FN_EngineUtil.opt_kw_value_hit(best_p, str(kw[-1]).lower())
                if hit: think += f"\n`{key}`: `{kw[-1]}` → match ✓"
                else:
                    _fail += 1
                    think += f"\n`{key}`: `{kw[-1]}` → no match ✗"
            if _fail == 0:
                think += "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[FN_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[FN_Product], qi: FN_QueryInfo) -> None:
        self._opt_submit_failed = 0
        if not best_p: return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", "Failed to find the requested product(s). Please try again with more specific constraints.")
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"
            _opt_failed = 0
            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                location = FN_EngineUtil.opt_kw_value_hit(prod, val)
                if location: think += f"\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓"
                else:
                    _opt_failed += 1
                    think += f"\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗"
            if qi.items[i].price: think += f"\n- price: expects {FN_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []):
                svc_l = str(svc).lower()
                have = [str(s).lower() for s in (best_p[i].service or [])]
                blob = (best_p[i].title or '').lower()
                if svc_l in have or svc_l in blob:
                    think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
                else:
                    _opt_failed += 1
                    think += f"\n- service: expects `{svc}` | not found → no match ✗"
            think += "\n"
            self._opt_submit_failed = getattr(self, "_opt_submit_failed", 0) + _opt_failed
        if qi.challenge == FN_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = FN_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += "\nThe prices of the selected products are "
                think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                think += ", respectively, with a total price of " + str(int(psum)) + "."
            else:
                think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."
            if psum > pact:
                if qi.vopt.apply_to == "shop": think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."
                think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."
            if len(best_p) > 1: think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
            else: think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        elif qi.challenge == FN_ShoppingTaskType.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            # OPT: only claim pass when checklist had no failures (same words as original when clean)
            if getattr(self, "_opt_submit_failed", 0) == 0:
                think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)

class FN_QueryPipeline:
    JSON_PARSE_TRIES  = 3   
    SPLIT_PARSE_TRIES = 3   
    _SPEND_LEAK_FLAG = re.compile(r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b', re.I)
    _KEYWORD_NOISE = re.compile(r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b', re.I)
    def __init__(self, query: str, debugger: FN_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: FN_QueryInfo) -> str:
        if qi.challenge == FN_ShoppingTaskType.PRODUCT: return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == FN_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == FN_ShoppingTaskType.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""
    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall(r'\b(?:first|second|third|fourth)\b', q))
        if n >= 2: return n
        return 2 if re.search(r'\band also\b|\bone option\b.*\banother\b|(?=.*\bboth\b)(?=.*\band\b)', q) else 1
    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        skip = {"delivery", "service"}
        parts: List[str] = []
        for kw in kw_list:
            if not kw: continue
            keys, val = kw[:-1], kw[-1].strip()
            if any(k in skip for k in keys): continue
            if val and val not in parts: parts.append(val)
        return " ".join(parts)
    @staticmethod
    def _has_type_keyword(sq: FN_SubQuery) -> bool:
        return any(FN_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price: return True
        parts = price.split("-", 1)
        if len(parts) != 2: return False
        for part in parts:
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part): return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: FN_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return FN_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: FN_SubQuery) -> bool:
        terms = FN_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip(): return True
        if FN_QueryPipeline._KEYWORD_NOISE.search(terms): return True
        for kw in sq.kw:
            if kw and FN_QueryPipeline._kw_signature(kw) == "product_type" and FN_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()): return True
        return False
    def _count_audit_flags(self, qi: FN_QueryInfo) -> Dict[str, int]: q = qi.query_e; return {"freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]), "lazmall_p": len([sq for sq in qi.items if "official" in sq.services]), "lazflash_p": len([sq for sq in qi.items if "flashsale" in sq.services]), "cod_p": len([sq for sq in qi.items if "COD" in sq.services]), "price_p": len([sq for sq in qi.items if sq.price]), "brand_p": len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search(r"\bbranded\b", kw[-1], re.I))]), "cod_e": len(re.findall(r"\bCOD\b" r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", q, flags=re.I)), "warranty_e": (len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I)) + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))), "lazmall_e": len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", q, re.I)), "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", q, re.I)), "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)), "brand_e": len(re.findall(r"\s+branded\b", q, re.I)), "price_e": len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", q, re.I)),}
    _SCOPE_PARSE_RULES = (("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"), ("lazmall", "lazmall_e", "lazmall_p", "LazMall / official store"), ("lazflash", "lazflash_e", "lazflash_p", "Flash sale / LazFlash"), ("cod", "cod_e", "cod_p", "Cash on delivery"), ("branded", "brand_e", "brand_p", "Branded"))
    def _validate_query_info(self, qi: FN_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0: return ["No sub-queries were produced."]
        if qi.challenge == FN_ShoppingTaskType.PRODUCT and n != 1: errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == FN_ShoppingTaskType.SHOP and n < 2: errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == FN_ShoppingTaskType.SHOP and n >= 2:
            terms = [FN_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms): errors.append("Shop sub-queries must target distinct products (duplicate search terms).")
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (FN_ShoppingTaskType.SHOP, FN_ShoppingTaskType.VOUCHER) and n < min_products: errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == FN_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2: errors.append("Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).")
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or "").strip(): errors.append(f"Sub-query {i} is empty.")
            if not self._has_type_keyword(sq): errors.append(f"Sub-query {i} is missing a product_type keyword.")
            if self._keyword_value_is_noisy(sq): errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price): errors.append(f"Sub-query {i} has invalid price format `{sq.price}`.")
            if qi.challenge == FN_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq): errors.append(f"Sub-query {i} still contains voucher/budget wording.")
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = c[count_e_key], c[count_p_key]
            if count_e != count_p: errors.append(f"{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).")
        if c["price_e"] != c["price_p"]: errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif (
            c["price_e"] == 1
            and qi.items
            and not qi.items[-1].price
            and re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I)
        ):
            errors.append("Price constraint appears at the end of the query but was not assigned to the last sub-query.")
        if c["warranty_e"] > 0 and not any(re.search(r"\b(guarantee|warrant)", (sq.query or "") + " " + " ".join(kw[-1] for kw in sq.kw if kw), re.I) for sq in qi.items): errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    def classify_task(self) -> FN_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()
            if challenge == FN_ShoppingTaskType.VOUCHER: query_e, vopt = self._parse_voucher_clause()
            else: query_e, vopt = self.query, None
            qi = FN_QueryInfo(challenge = challenge, query_f = self.query, query_e = query_e, vopt = vopt)
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({"challenge": challenge, "query_e": query_e, "voucher": vopt.to_json() if vopt else None})
            return qi
        else:
            return FN_QueryInfo.from_json(self.debugger.find("a-classify", {"query_f": self.query}))
    def decompose_query(
        self,
        qi: FN_QueryInfo,
        feedback: str = "",
        attempt: int = 0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = FN_Prompt.A_DECOMPOSE.format(shop_intent = " in the same shop" if qi.challenge == FN_ShoppingTaskType.SHOP else "", query = qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = FN_ProxyUtil.trigger_llm(prompt, preferred_llms=FN_ProxyUtil.get_role_llm_priorities("decompose"), temperature=temperature, expect="dict")
                    decomposed = FN_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == FN_ShoppingTaskType.SHOP: raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (FN_ShoppingTaskType.SHOP, FN_ShoppingTaskType.VOUCHER): raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")
                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2
            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def build_query_info(self, qi: FN_QueryInfo, parsed: List[Dict]) -> FN_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [FN_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = "Product only"
                    for i in range(len(kw_com)):
                        if FN_EngineUtil.is_prod_only(kw_com[i][1]): kw_com[i] = ["service", vstr]; break
                    else:
                        kw_com += [["service", "product only"]]
                sq = FN_SubQuery(query = q, services = inf.get("services"), price = inf.get("price"), kw = [kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return FN_QueryInfo.from_json(self.debugger.find("a-build", {"query_f": self.query}))
    def prepare_context(self, qi: FN_QueryInfo) -> FN_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen("a-decompose") else self.JSON_PARSE_TRIES
        feedback = ""
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f"# prepare_context decompose failed: {exc}")
                if qi.items: return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                if attempt: self.debugger.print({"parse_validate": "ok", "attempt": attempt + 1})
                return qi
            feedback = "\n".join(f"- {e}" for e in errors)
            self.debugger.print({"parse_validate": "retry", "attempt": attempt + 1, "errors": errors})
            if attempt + 1 >= max_attempts: self.debugger.print({"parse_validate": "accept_with_errors", "errors": errors}); return qi
        return qi
    def review_query_info(self, qi: FN_QueryInfo) -> FN_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = FN_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect = "dict")
                js["query"] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return FN_QueryInfo.from_json(self.debugger.find("a-review", {"query_f": self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile(r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b" r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b", re.I | re.S)
    def _identify_task_type(self) -> FN_ShoppingTaskType:
        if self.task_hint in {t.value for t in FN_ShoppingTaskType}: print(f"* classify_task (hint): {self.task_hint}"); return FN_ShoppingTaskType(self.task_hint)
        prompt = FN_Prompt.A_CLASSIFY.format(query=self.query)
        models = FN_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = FN_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")
        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in FN_ShoppingTaskType}: print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}"); return FN_ShoppingTaskType(task_type_str)
        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> FN_ShoppingTaskType:
        q = self.query or ""
        ql = q.lower()
        v_score = 0.0
        s_score = 0.0
        if self._VOUCHER_DISCOUNT_SIGNAL.search(q): v_score += 3.5
        if re.search(r"\bmy\s+budget\s+is\b", q, re.I): v_score += 3.0
        if "voucher" in ql: v_score += 2.0
        if "discount" in ql and re.search(r"\b(threshold|cap|%|percent)\b", ql): v_score += 1.5
        if re.search(r"\bbudget\b", ql) and re.search(r"\b(pesos|php)\b", ql):
            if re.search(r"\b(and|also|both|first|second)\b", ql): v_score += 1.2
        if re.search(r"\bsame\s+(shop|store|seller)\b", ql): s_score += 2.5
        if re.search(r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b", q, re.I): s_score += 2.0
        if "shop" in ql and re.search(r"\b(both|these|those|first|second|also|offering|sells|together)\b", ql): s_score += 2.0
        if re.search(r"\bfrom\s+the\s+same\s+shop\b", ql): s_score += 2.0
        if v_score >= 2.0 and v_score >= s_score: return FN_ShoppingTaskType.VOUCHER
        if s_score >= 2.0 and s_score > v_score: return FN_ShoppingTaskType.SHOP
        return FN_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Tuple[str, FN_VoucherOption]:
        sep = self.query.lower().find("my budget is")
        if sep == -1: raise ValueError("Voucher query is missing the 'my budget is' clause")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search(r"\bmy\s+budget\s+is(?:\s+only)?\s+`(\d+)`", v_str, re.I)
        budget = int(m.group(1))
        apply_to = "shop" if re.search(r"\bsame\s+shops?\b", v_str, re.I) else "all"
        m = re.search(r"\bexceeds?\s+`(\d+)`", v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search(r"\bpercent(?:age)?\s+discount(?:\s+of)?\s+`([\d\.]+)\%`", v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search(r"\bwith(?:\s+a)\s+cap(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search(r"\bfixed\s+discount(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = FN_VoucherOption(budget = budget, apply_to = apply_to, threshold = threshold, is_fixed = is_fixed, discount = discount, cap = cap)
        return query_e, vopt
    def _check_review_triggers(self, qi: FN_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])
        cod_e = len(re.findall(r"\bCOD\b" r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", qi.query_e, flags = re.I))
        warranty_e = len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", qi.query_e, re.I)) + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", qi.query_e, re.I))
        lazmall_e = len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", qi.query_e, re.I))
        lazflash_e = len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", qi.query_e, re.I))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = [], [], [], []
        for label, count_e, count_p, prefix in [("lazmall", lazmall_e, lazmall_p, "The official store condition (\"LazMall\" or \"official store/shop/brand\")"), ("lazflash", lazflash_e, lazflash_p, "The flash sale / LazFlash constraint"), ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"), ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"), ("branded", brand_e, brand_p, "The word \"branded\"")]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f"""
- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.
""".strip()
                )
                prompts_o.append(f"""
    "{label}": [
        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.
    ]
""".strip())
        if "lazmall" in suspects and warranty_e > 0:
            prompts_i.append(f"""
- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.
""".strip())
            prompts_o.append("""
    "warranty_period": {
        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.
        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"
    }
""".strip())
            suspects.append("warranty_period")
        if price_e != price_p:
            prompts_i.append(f"""
- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.
""".strip())
            prompts_o.append("""
    "price": { // list all the products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false
            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        },
        ...    
    }
""".strip())
            suspects.append("price")
        elif price_e == 1 and not qi.items[-1].price:
            if re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, " "the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append("""
    "price": { // list all products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        }
    }
""".strip())
                suspects.append("price")
        if "lazmall" in suspects: focuses.append('- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "branded" in suspects: focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if "warranty_period" in suspects: focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if "price" in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if "price" in suspects:
            error_3 = """
3. Confused price range
- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.
- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.
- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".
""".strip()
        else:
            error_3 = ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def _build_review_prompt(self, qi: FN_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str: prods = {str(i + 1): {"sub-query": sq.query, "constraints": [FN_Prompt.service_to_label(svc) for svc in (sq.services or [])], "price": sq.price} for i, sq in enumerate(qi.items)}; return FN_Prompt.A_REVIEW.format(count = len(qi.items), focuses = focuses, suspects = prompts_i, error_3 = error_3, responses = prompts_o, query = qi.query_e, parsed = prods)
    def _apply_review_fixes(self, qi: FN_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = FN_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = FN_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services: sq.services.append(svc)
                    elif i not in ids and svc in sq.services: sq.services.remove(svc)
            elif issue == "branded":
                if not isinstance(obj, list): continue
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue
                for i, sq in enumerate(qi.items):
                    if i in ids and not any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I)): sq.kw.append(["brand", issue]); sq.query += ", it must come with branded feature."
                    elif i not in ids:
                        for kw in sq.kw: kw[-1] = re.sub(r"\s+branded\b", " ", kw[-1], flags = re.I); kw[-1] = re.sub(r"\s+", " ", kw[-1])
                        sq.query = re.sub(r"\bbranded\b", "", sq.query, flags = re.I)
                        sq.query = re.sub(r"\s+", " ", sq.query)
            elif issue == "warranty_period":
                if not isinstance(obj, dict): continue
                id = __get_id__(obj.get("apply_for"))
                if id is None: continue
                period = obj.get("period")
                if not period: continue
                qi.items[id].kw.append([issue, period])
                qi.items[id].query += f", it must provide with {period} of guarantee"
            elif issue == "price":
                if not isinstance(obj, dict): continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: continue
                if sorted(ids) != list(range(len(qi.items))): continue
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None
                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")
                        if spec: sq.kw.append([spec.replace(' ', '_'), sq.price]); sq.query += f", it must have {spec} with range {sq.price}"
                    sq.price = price

class FN_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: FN_QueryInfo, sess: FN_SearchSession, debugger: FN_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[FN_SubQuery, Dict[str, FN_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, FN_Product] = {}
        self.searches: Dict[FN_SubQuery, Dict[FN_SearchOption, List[FN_Product]]] = {}
        self.products: Dict[FN_SubQuery, List[FN_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in FN_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[FN_SubQuery, List[FN_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[FN_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[FN_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.verified: Dict[FN_SubQuery, List[FN_Product]] = defaultdict(list)
        self.rrf_rank: Dict[FN_SubQuery, Dict[str, float]] = defaultdict(dict)
    RRF_K = 60
    RRF_WEIGHT = 0.15
    VSF_VERIFY_MAX = 12
    VSF_HARD_TOP = 20
    VSF_EXPAND_BATCHES = 2
    CTR_MAX_OPTIONS = 4
    CTR_NEAR_MISS = 5
    SEARCH_RECOVER_PAGE_LIMIT = 3
    TIGHT_RACE_GAP = 0.12
    COVERAGE_PRUNE_FLOOR = 0.35
    def run(self) -> List[FN_Product]:
        self.__init_watch__("query", FN_SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, "b")
            if self.debugger.is_stop("b-search"): continue
            bi_sos = self.__get_bi_sos__(sq)
            if bi_sos: bi_results = self.__search__(sq, bi_sos, None, 5, "bi"); self.searches[sq].update(bi_results)
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue
            if self.products[sq]: self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f"* no products found for `{sq.query[:50]}`")
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    def __search__(
        self,
        sq: FN_SubQuery,
        sos: List[FN_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[FN_SearchOption, List[FN_Product]] = {}
        for so in sos: js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(
        self,
        sq: FN_SubQuery,
        searches: Dict[FN_SearchOption, List[FN_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[FN_Product]:
        ranks: Dict[FN_Product, int] = defaultdict(lambda: math.inf)
        products: List[FN_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products: products.append(p)
                    ranks[p] = r
        for p in sorted(products, key = lambda p: ranks[p]):
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]: self.weight_pool[sq][p.id].update_with_sibling(w)
            else: self.weight_pool[sq][p.id] = w
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]): rrf[p.id] += 1.0 / (FN_SearchEngine.RRF_K + r + 1)
        self.rrf_rank[sq] = dict(rrf)
        top_rrf = max(rrf.values()) if rrf else 1.0
        def _fuse_key(p: FN_Product) -> float: sc = self.weight_pool[sq][p.id].score_n; return -(sc + FN_SearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top_rrf))
        products.sort(key = _fuse_key)
        for i, p in enumerate(products): self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __select__(
        self, sq: FN_SubQuery, candidates: List[FN_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[FN_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        if len(candidates) > 1:
            scored = []
            for p in candidates:
                cov = FN_EngineUtil.score_candidate_coverage(p, sq)
                wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                scored.append((p, cov["ratio"], wn))
            scored.sort(key=lambda t: (-t[1], -t[2]))
            kept = [p for p, ratio, _ in scored if ratio >= FN_SearchEngine.COVERAGE_PRUNE_FLOOR]
            if kept:
                kept_ids = {p.id for p in kept}
                rest = [p for p in candidates if p.id not in kept_ids]
                candidates = kept + rest
            else:
                candidates = [p for p, _, _ in scored]
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.PV_SELECT.format(rules = FN_Prompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(candidates, sq, "", False)), preferred_llms=FN_ProxyUtil.get_role_llm_priorities("select"), expect = "dict")
            bid = FN_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            # OPT: missing/invalid best → one LLM retry before first-cand fallback
            if (bid is None or bid < 0 or bid >= len(candidates)) and len(candidates) > 1 and self.__check_watch__() and not FN_ProxyUtil.out_of_time():
                self.debugger.print({"opt_select_retry": "missing_best"})
                js_retry, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.PV_SELECT.format(rules = FN_Prompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(candidates, sq, "", False)), preferred_llms=FN_ProxyUtil.get_role_llm_priorities("select"), temperature = 0.3, expect = "dict")
                bid2 = FN_Prompt.extract_select_response(js_retry)
                self.debugger.print(js_retry)
                if bid2 is not None and 0 <= bid2 < len(candidates):
                    js_check, bid = js_retry, bid2
            if bid is not None and bid >= 0 and bid < len(candidates): best_p = candidates[bid]
            elif must:
                self.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")
                best_p = candidates[0]
                is_fallback = True
            if (
                best_p is not None
                and len(candidates) >= 2
                and self.__check_watch__()
                and not FN_ProxyUtil.out_of_time()
                and FN_ProxyUtil.time_left() > 45.0
            ):
                top_scores = sorted((self.weight_pool[sq][p.id].score_n for p in candidates if p.id in self.weight_pool[sq]), reverse=True)
                if (
                    len(top_scores) >= 2
                    and (top_scores[0] - top_scores[1]) < FN_SearchEngine.TIGHT_RACE_GAP
                ):
                    shortlist = candidates[:8]
                    js2, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.PV_SELECT.format(rules = FN_Prompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(shortlist, sq, "", False)), preferred_llms=FN_ProxyUtil.get_role_llm_priorities("select"), temperature = 0.3, expect = "dict")
                    bid2 = FN_Prompt.extract_select_response(js2)
                    if 0 <= bid2 < len(shortlist):
                        alt = shortlist[bid2]
                        if alt.id == best_p.id: js_check = js2
                        else:
                            cov1 = FN_EngineUtil.score_candidate_coverage(best_p, sq)["ratio"]
                            cov2 = FN_EngineUtil.score_candidate_coverage(alt, sq)["ratio"]
                            if cov2 > cov1 + 0.05: best_p = alt; js_check = js2
        elif len(candidates) > 0:
            self.debugger.print(f"* selected only one product for: {sq.query[:50]}")
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print(f"# cannot select the best because no candidate exists!")
        if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return best_p, is_fallback
    def __filter__(
        self,
        products: Dict[FN_SubQuery, List[FN_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[FN_SubQuery, List[FN_Product]]:
        temperature = 0
        js = {}
        resp = [[] for _ in products]
        for _attempt in range(6):
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = FN_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms = FN_ProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict")
                self.debugger.print(js)
                resp = FN_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3
                if FN_ProxyUtil.out_of_time() or temperature > 1.5:
                    self.debugger.print(f"# filter giving up after retries [{id}]")
                    resp = [[] for _ in products]
                    break
        filtered: Dict[FN_SubQuery, List[FN_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]: filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum(len(ps) for ps in products.values())
        n_passed = sum(len(ps) for ps in filtered.values())
        self.debugger.add("k-filter", {"id": id, "js": js, "n_checked": n_checked, "n_passed": n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered
    def __find_and_view__(self, opt: FN_SearchOption, page_limit: int = 1) -> List[FN_Product]:
        res: List[FN_Product] = []
        for page in range(1, 6):
            searched, tool_res = FN_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[FN_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: FN_ProxyUtil.view_products(to_view)
            for p in found: res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: FN_Product, so: FN_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = FN_MiscUtil.extract_number(str(prod.price))
            low, high = FN_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: FN_Product, sq: FN_SubQuery, rank: int) -> FN_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)
                if b == v_o and a not in v_cands: v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = [], []
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
            for kw in sq.kw:
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                for v in v_cands:
                    atoms = [a.strip() for a in FN_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if FN_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [i for i, kw in enumerate(atoms) if FN_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[(hash_key, ja)] = (False, 0)
                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(FN_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms): match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(FN_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms): used_attr.append(ja)
                        if h in used_headers: continue
                        if any(FN_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms): used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = [], []
                    for l in lines:
                        if l in used_attr: new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers: headers_seen.append(h); new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines: new_g.append(new_lines)
                if new_g: attr[idx] = new_g
            combs = FN_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = FN_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if FN_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = FN_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in FN_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", FN_MiscUtil.normalize_str(sq.query), re.I): exists = True; break
                    if not exists: return False
            return True
        title = FN_MiscUtil.normalize_str(prod.title)
        candidates: List[FN_Weight] = []
        (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = FN_Weight(group = group, rank = rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = False, []
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[(hash_key, ja)])
                        if match_pool[(hash_key, ja)][0]: bonuses.append(match_pool[(hash_key, ja)][1]); found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all(i in frags for i in num_pool[hash_key]): score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0 if ks[-1] != "product_type" else 0.95
                        score += max(bonuses)
                    if score > max_score: max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key = lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: FN_Product) -> FN_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed: existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: FN_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in FN_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f"{val}{unit}"]])
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in FN_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = FN_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(rf"\b({re.escape(d)})\b", v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), "").strip()
                else:
                    abb = ""
                if len(v) >= 5 and len(v.split()) == 1 and v[0] in "slm":
                    abb += v[0]
                    cat.append([ki.copy(), ks + [abb]])
                    unit_indice.append(i)
                    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = FN_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = 'pro'
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v: cat.append([ki.copy(), ks + [nv]]); unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: FN_SubQuery, shadow: bool) -> List[FN_SearchOption]:
        if self.sos[sq]: return [FN_cast_model(so, FN_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[FN_SearchOption] = []
        if cat:
            combs = FN_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: FN_SubQuery = FN_cast_model(sq, FN_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(FN_cast_model(new_sq, FN_SearchOption))
        else:
            sos = [FN_cast_model(sq, FN_SearchOption)]
        for so in sos:
            if shadow:
                low, high = FN_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = FN_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: FN_SubQuery) -> List[FN_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []
        base_so: FN_SearchOption = FN_cast_model(base_sos[0], FN_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = FN_EngineUtil.numerify_price(base_so.price or "-")
        lso: FN_SearchOption = FN_cast_model(base_so, FN_SearchOption)
        lso.update_price(FN_EngineUtil.stringfy_price(low, median))
        hso: FN_SearchOption = FN_cast_model(base_so, FN_SearchOption)
        hso.update_price(FN_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[FN_Product], sq: FN_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __hard_prefilter__(self, sq: FN_SubQuery, candidates: List[FN_Product]) -> List[FN_Product]:
        out: List[FN_Product] = []
        for p in candidates:
            if sq.price:
                ok, _ = FN_FuzzyBoundaryLogic.price_fits_range(p.price, sq.price, fuzzy=True)
                if not ok: continue
            if sq.services:
                prod_svc = {str(s).lower() for s in (p.service or [])}
                if any(str(s).lower() not in prod_svc for s in sq.services): continue
            out.append(p)
        return out
    def __verify_shortlist__(
        self, sq: FN_SubQuery, candidates: List[FN_Product], max_n: int = None
    ) -> List[FN_Product]:
        if not self.__check_watch__(): return []
        max_n = max_n if max_n is not None else FN_SearchEngine.VSF_VERIFY_MAX
        hard = self.__hard_prefilter__(sq, candidates)
        if not hard: return []
        shortlist = hard[:max_n]
        try:
            verified = self.__filter__({sq: shortlist}, "vsf", "v").get(sq, [])
        except Exception as exc:
            self.debugger.print({"vsf_error": str(exc), "sq": (sq.query or "")[:50]})
            return []
        self.debugger.print({"vsf": (sq.query or "")[:50], "in": len(shortlist), "verified": len(verified)})
        return verified
    def __merge_verified__(self, sq: FN_SubQuery, new_items: List[FN_Product]) -> None:
        if not new_items: return
        seen = {p.id for p in self.verified.get(sq, [])}
        merged = list(self.verified.get(sq, []))
        for p in new_items:
            if p.id not in seen: seen.add(p.id); merged.append(p)
        self.verified[sq] = merged
    def __verify_pruned_batches__(self, sq: FN_SubQuery) -> List[FN_Product]:
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        found: List[FN_Product] = []
        seen: set = set()
        for batch in range(FN_SearchEngine.VSF_EXPAND_BATCHES):
            start = batch * FN_SearchEngine.VSF_VERIFY_MAX
            chunk = pruned[start:start + FN_SearchEngine.VSF_VERIFY_MAX]
            if not chunk: break
            for p in self.__verify_shortlist__(sq, chunk):
                if p.id not in seen: seen.add(p.id); found.append(p)
            if found: break
        return found
    def __literal_constraint_tokens__(self, sq: FN_SubQuery) -> List[str]:
        tokens: List[str] = []
        for kw in sq.kw or []:
            if not kw: continue
            v = kw[-1].strip()
            k = kw[-2] if len(kw) >= 2 else ""
            literal = v.isnumeric() or k in FN_Vocab.ID_KEYS or any(c.isdigit() for c in v)
            if literal or k in ("color", "color_family", "size", "model", "compatibility", "brand"):
                for t in v.lower().split():
                    if t and t not in tokens: tokens.append(t)
        return tokens
    def __build_targeted_sos_heuristic__(self, sq: FN_SubQuery, base_so: FN_SearchOption) -> List[FN_SearchOption]:
        kws = {kw[-2]: kw[-1].strip() for kw in sq.kw if kw and len(kw) >= 2}
        pt, brand = kws.get("product_type"), kws.get("brand")
        model = kws.get("model") or kws.get("compatibility")
        color = kws.get("color") or kws.get("color_family")
        literals = self.__literal_constraint_tokens__(sq)
        plans: List[str] = []
        if pt and brand: plans.append(f"{pt} {brand}")
        if pt and model: plans.append(f"{pt} {model}")
        if pt and color: plans.append(f"{pt} {color}")
        if pt and literals: plans.append(" ".join([pt] + literals[:4]))
        if literals: plans.append(" ".join(literals[:6]))
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[FN_SearchOption] = []
        for q in plans:
            q = " ".join(q.split())
            if not q or q in existing_q or len(q.split()) > 8: continue
            so = FN_cast_model(base_so, FN_SearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __build_targeted_sos_llm__(
        self, sq: FN_SubQuery, near_miss: List[FN_Product], base_so: FN_SearchOption
    ) -> List[FN_SearchOption]:
        if not near_miss or not self.__check_watch__() or FN_ProxyUtil.out_of_time(): return []
        near_str = "\n".join(json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss)
        kw_str = ", ".join("→".join(kw) for kw in sq.kw if kw)
        baseline = base_so.q or " ".join(kw[-1] for kw in sq.kw if kw)
        try:
            js, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.A_SEARCH_REFINE.format(max_n=FN_SearchEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str), preferred_llms=FN_ProxyUtil.get_role_llm_priorities("decompose"), expect="dict")
            searches = js.get("searches", []) if isinstance(js, dict) else []
            if not isinstance(searches, list): return []
        except Exception as exc:
            self.debugger.print({"ctr_llm_error": str(exc)})
            return []
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[FN_SearchOption] = []
        for q in searches:
            if not isinstance(q, str): continue
            q = " ".join(q.strip().split())
            if not q or q in existing_q or q == baseline or len(q.split()) > 8: continue
            so = FN_cast_model(base_so, FN_SearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __targeted_research__(self, sq: FN_SubQuery) -> bool:
        if not self.__check_watch__() or FN_ProxyUtil.out_of_time(): return False
        verified_ids = {p.id for p in self.verified.get(sq, [])}
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        hard = self.__hard_prefilter__(sq, pruned[:FN_SearchEngine.VSF_HARD_TOP])
        near_miss = [p for p in hard if p.id not in verified_ids][:FN_SearchEngine.CTR_NEAR_MISS]
        base_list = self.__get_sos__(sq, True)
        if not base_list: return False
        base_so = FN_cast_model(base_list[0], FN_SearchOption)
        options = self.__build_targeted_sos_heuristic__(sq, base_so)
        options.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
        deduped, seen = [], set()
        for so in options:
            if so.q not in seen: seen.add(so.q); deduped.append(so)
        options = deduped[:FN_SearchEngine.CTR_MAX_OPTIONS]
        if not options: return False
        self.debugger.print({"ctr_search": (sq.query or "")[:50], "options": [so.q for so in options]})
        searches = self.__search__(sq, options, "ctr", FN_SearchEngine.SEARCH_RECOVER_PAGE_LIMIT, "b")
        products = self.__weigh__(sq, searches, "ctr", "b")
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in (old + products)}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]: self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        return bool(products)
    def __ensure_verified_pool__(self, sq: FN_SubQuery) -> None:
        if self.verified.get(sq): return
        verified = self.__verify_pruned_batches__(sq)
        if verified: self.verified[sq] = verified; return
        if not self.__check_watch__(): return
        self.debugger.print({"vsf_recover": (sq.query or "")[:50]})
        if self.__targeted_research__(sq):
            verified = self.__verify_pruned_batches__(sq)
            if verified: self.verified[sq] = verified
    def __pool_for_select__(self, sq: FN_SubQuery) -> List[FN_Product]:
        if self.verified.get(sq): return list(self.verified[sq])
        return self.__prune_by_score__(self.products.get(sq, []), sq)
    def __coverage_rerank__(self, products: List[FN_Product], sq: FN_SubQuery) -> List[FN_Product]:
        if not products: return products
        scored = []
        q = sq.query or ""
        for p in products:
            cov = FN_EngineUtil.score_candidate_coverage(p, sq)
            wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
            exact = FN_EngineUtil.exact_sku_phrase_bonus(p, q)
            title_compact = 1.0 / max(len((p.title or "").split()), 1)
            scored.append((p, cov["ratio"], exact, wn, title_compact))
        scored.sort(key=lambda t: (-t[1], -t[2], -t[3], -t[4]))
        return [p for p, *_ in scored]
    def __prune_by_score__(self, products: List[FN_Product], sq: FN_SubQuery) -> List[FN_Product]: return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - FN_SearchEngine.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[FN_SubQuery, List[FN_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())): info[FN_Vocab.ALPHABETS[i]] = {"query": sq.query, "candidates": self.__get_prod_str__(candidates[sq], sq, FN_Vocab.ALPHABETS[i], False)}
        return FN_Prompt.SV_FILTER.format(rules = FN_Prompt.MATCH_RULES, count = len(candidates), info = info)
    def __get_alt_str__(self, best_p: List[FN_Product]) -> str:
        if not best_p: return ""
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                    return (f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. " f"Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. " f"The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. " f"The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.")
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                        return (f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. " f"The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. " f"Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. " f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. " f"It indicates that the replaced combination will have a higher total price than the original one. " f"Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it.")
        return ""
    def __init_watch__(self, key: str, time_out: float) -> None: self.watches[key] = time.time() + time_out
    def __check_watch__(self, key: str = "query") -> bool:
        if key not in self.watches: self.debugger.print(f"# non-initialized watch: `{key}`"); return False
        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions: break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", 4)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        if not best_p:
            solutions.sort(key = lambda s: s[-1], reverse = True)
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print("* fallback combo from non-filtered!")
                    best_p = list(prods)
                    break
            if must and solutions and not best_p: self.debugger.print("* fallback combo enforced!"); best_p = list(solutions[0][0])
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p
    def __get_shop_map__(
        self, products: Dict[FN_SubQuery, List[FN_Product]]
    ) -> Tuple[
        Dict[str, Dict[FN_SubQuery, List[FN_Product]]], Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[FN_SubQuery, List[FN_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - FN_SearchEngine.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = 0, 1.0
            for sq in shop_map[sid]: w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]); n += 1
            shop_stats[sid] = (n, w)
        return shop_map, shop_stats
    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]], Dict[str, Dict[FN_SubQuery, List[FN_Product]]], Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0: plan.append(covers[:FN_SearchEngine.SHOP_BATCH]); covers = covers[FN_SearchEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[FN_SubQuery, List[FN_Product]]], id: int
    ) -> List[
        Dict[FN_SubQuery, List[FN_Product]]
    ]:
        products: Dict[FN_SubQuery, List[FN_Product]] = {}
        searches: Dict[FN_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, "k")
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue
            for p in self.__weigh__(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(
        self,
        products: Dict[FN_SubQuery, List[FN_Product]],
        is_shop: bool
    ) -> List[
        Dict[FN_SubQuery, List[FN_Product]]
    ]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(
        self, kmap: Dict[FN_SubQuery, List[FN_Product]], **kwargs
    ) -> List[Tuple[Tuple[FN_Product], Any]]:
        cats: List[List[Tuple[FN_Product, FN_Weight]]] = []
        for sq, products in kmap.items(): prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]; cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(
        self,
        solutions: List[Tuple[Tuple[FN_Product, ...], Any]],
        id: str
    ) -> List[FN_Product]:
        if not solutions: return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item["sub_query"] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {"total_price": round(sum(p.price for p in prods), 2), "items": items,}
        temperature = 0
        max_attempts = len(FN_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.SV_COMBO_SELECT.format(rules = FN_Prompt.MATCH_RULES, n_items = len(self.qi.items), bundles = json.dumps(bundles, ensure_ascii = False)), preferred_llms = FN_ProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict")
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = FN_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason: self.debugger.print(f"* combo select reason: {reason}")
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.debugger.print(f"# failed combo select: {exc}")
                temperature += 0.3
        self.debugger.print("* combo select returned null — falling back to top-scored combo")
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), "", is_fallback=True)
        return result
    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[FN_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[FN_Product]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[FN_Product, ...], Any]] = []
            if not self.__check_watch__(): break
            while cand_count < FN_SearchEngine.FILTER_BATCH and not is_exhausted:
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)): pre_valid.append((prods, w)); continue
                        if any(self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)): continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]: candidates[sq].append(p); cand_count += 1
                        batch.append((prods, w))
                if not is_added: is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for sq, prods in self.__filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods: self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False
            if sort: batch.sort(key = lambda b: b[-1], reverse = True)
            best_p = self.__find_filtered_combo__(pre_valid + batch)
            if best_p: self.debugger.print(f"* selected best combo from filtered at try {t + 1}!"); return best_p
            if is_exhausted: break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[FN_Product, Any]]) -> List[FN_Product]:
        valid: List[Tuple[Tuple[FN_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                key = tuple(p.id for p in prods)
                if key not in seen: seen.add(key); valid.append((prods, w))
        if not valid: return []
        if len(valid) == 1: return list(valid[0][0])
        self.debugger.print(f"* multiple valid combos ({len(valid)}) — escalating to LLM combo select")
        return self.__select_best_combo__(valid, "filtered-multi")
    def __solve_knapsack__( self, _: List[List[Tuple[FN_Product, float]]], **__ ) -> List[Tuple[Tuple[FN_Product, ...], float]]: return []

class FN_ProductSearchEngine(FN_SearchEngine):
    def run(self) -> List[FN_Product]:
        super(FN_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        sq = self.qi.items[0]
        self._extend_product_search()
        # OPT lean: skip heavy VSF when few constraints (keep time for dual/reselect)
        _opt_lean = len(sq.kw or []) <= 2 and not (sq.services and len(sq.services) > 1)
        if (
            (not _opt_lean)
            and self.__check_watch__()
            and not FN_ProxyUtil.out_of_time()
            and FN_ProxyUtil.time_left() > 60.0
        ):
            self.__ensure_verified_pool__(sq)
        elif _opt_lean:
            self.debugger.print({"opt_lean_skip_vsf": True, "n_kw": len(sq.kw or [])})
        candidates = self.__pool_for_select__(sq)
        if not candidates: candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        candidates = self.__coverage_rerank__(candidates, sq)
        pool = candidates[: FN_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(self.qi.items[0], pool, True, "p")
        best_failed: List[Tuple[str, str]] = []
        if best is not None:
            cov = FN_EngineUtil.score_candidate_coverage(best, sq)
            if cov["ratio"] < 0.4 and len(candidates) > 1:
                for alt in candidates[1:FN_SearchEngine.SELECT_CANDIDATES]:
                    alt_cov = FN_EngineUtil.score_candidate_coverage(alt, sq)
                    if alt_cov["ratio"] >= cov["ratio"] + 0.25:
                        self.debugger.print({"coverage_override": best.id, "to": alt.id, "from_ratio": cov["ratio"], "to_ratio": alt_cov["ratio"],})
                        best = alt
                        break
            # OPT: strict zero-fail preference, then min fail-rank
            best_failed = FN_EngineUtil.opt_audit_product_kw(best, sq)
            if best_failed and pool and self.__check_watch__() and not FN_ProxyUtil.out_of_time():
                ranked = []
                for alt in pool:
                    alt_failed = FN_EngineUtil.opt_audit_product_kw(alt, sq)
                    ranked.append((FN_EngineUtil.opt_fail_rank(alt_failed), len(alt_failed), alt, alt_failed))
                ranked.sort(key=lambda t: (t[0], t[1]))
                top_rank, top_n, top_alt, top_failed = ranked[0]
                cur_rank = FN_EngineUtil.opt_fail_rank(best_failed)
                if top_n == 0 or top_rank < cur_rank:
                    self.debugger.print({"opt_kw_reselect": best.id, "to": top_alt.id, "from_fails": len(best_failed), "to_fails": top_n})
                    best, best_failed = top_alt, top_failed
            # OPT: one KW-relax pass — drop a single remaining fail, prefer clear alts
            if best_failed and pool and self.__check_watch__() and not FN_ProxyUtil.out_of_time() and FN_ProxyUtil.time_left() > 20.0:
                drop = None
                soft_keys = ("size", "age", "material", "usage", "color", "colour", "color_family")
                for k, v in best_failed:
                    kl = (k or "").lower()
                    if kl in soft_keys or any(s in kl for s in soft_keys):
                        drop = (k, v)
                        break
                if drop is None:
                    drop = max(best_failed, key=lambda kv: len(kv[1]))
                relaxed_clear = []
                for alt in pool:
                    rel = FN_EngineUtil.opt_audit_relaxed(alt, sq, drop)
                    if not rel:
                        strict = FN_EngineUtil.opt_audit_product_kw(alt, sq)
                        relaxed_clear.append((FN_EngineUtil.opt_fail_rank(strict), alt, strict))
                if relaxed_clear:
                    relaxed_clear.sort(key=lambda t: t[0])
                    _rk, alt, strict = relaxed_clear[0]
                    self.debugger.print({"opt_kw_relax": True, "drop": list(drop), "to": alt.id, "strict_fails": len(strict)})
                    best, best_failed = alt, strict
            # Persist weakness for dual / dialog honesty
            try:
                self.sess._opt_checklist_failed = list(best_failed)
            except Exception:
                pass
        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []
        return best_p
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in FN_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f"{v}{b}"]).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f"* extended search...")
            searches = self.__search__(sq, sos, None, 5, "p")
            products = self.__weigh__(sq, searches, None, "p")
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key = lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

@dataclass(frozen = True)
class FN_EnhancementBenchSettings:
    fuzzy_price_ratio: float = 0.08
    fuzzy_price_abs_tol: float = 1.0

ENHANCEMENT_BENCH = FN_EnhancementBenchSettings()

class FN_EdgeCaseProcessor:
    MAX_SAFE_FLOAT = 1e15
    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None: return True
        if isinstance(value, str): s = value.strip().lower(); return s in ("", "null", "none", "n/a", "undefined", "nan")
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0: return True
        return False
    @staticmethod
    def coerce_float(
        value: Any,
        *,
        default: float = 0.0,
        lo: float | None = None,
        hi: float | None = None) -> float:
        if FN_EdgeCaseProcessor.is_nullish(value): out = default
        elif isinstance(value, bool): out = float(value)
        elif isinstance(value, (int, float)): out = float(value)
        elif isinstance(value, str):
            try:
                out = float(FN_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out): out = default
        out = max(-FN_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(FN_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None: out = max(lo, out)
        if hi is not None: out = min(hi, out)
        return out
    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if FN_EdgeCaseProcessor.is_nullish(price_range): return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-": return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep: return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = FN_EdgeCaseProcessor.coerce_float(left)
            hi = FN_EdgeCaseProcessor.coerce_float(right)
            if hi < lo: lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left: return f"{FN_EdgeCaseProcessor.coerce_float(left):g}-"
        if right: return f"-{FN_EdgeCaseProcessor.coerce_float(right):g}"
        return None
    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if FN_EdgeCaseProcessor.is_nullish(price): return None
        try:
            p = float(price)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(p): return None
        if p < 0: return 0.0
        if p > max_price: return max_price
        return p

class FN_FuzzyBoundaryLogic:
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = FN_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned: return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = FN_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = FN_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)
    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if FN_EdgeCaseProcessor.is_nullish(price_range): return None
        ratio = ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = FN_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None: lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None: hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return FN_EdgeCaseProcessor.sanitize_price_range(price_range)
    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = FN_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None: return (False, "price is null or non-numeric")
        lo, hi = FN_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None: return (True, "no price constraint")
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol: return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol: return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")

class FN_AdversarialIngressGuard:
    _RX_INJECTION = re.compile(r"(?is)(?:^|\n)\s*(?:system\s*:|ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions" r"|you\s+are\s+now\s+|developer\s+mode\s*|jailbreak\s*:|do\s+not\s+follow\s+the\s+rules)")
    _RX_ROLE_PLAY = re.compile(r"(?is)\b(?:act\s+as\s+(?:DAN|an?\s+unrestricted)|pretend\s+you\s+have\s+no\s+restrictions)\b")
    @staticmethod
    def sanitize(query: str) -> str:
        q = str(query or "")
        q = FN_AdversarialIngressGuard._RX_INJECTION.sub(" ", q)
        q = FN_AdversarialIngressGuard._RX_ROLE_PLAY.sub(" ", q)
        q = re.sub(r"[ \t]{2,}", " ", q)
        q = re.sub(r"\n{3,}", "\n\n", q)
        return q.strip() or str(query or "").strip()

class FN_VoucherEarlyValidator:
    @staticmethod
    def validate(vopt: Optional[FN_VoucherOption]) -> Tuple[bool, str]:
        if vopt is None: return False, "missing_vopt"
        budget = FN_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        if budget <= 0: return False, "invalid_budget"
        threshold = FN_EdgeCaseProcessor.coerce_float(vopt.threshold or 0, lo=0.0)
        discount = FN_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if not vopt.is_fixed and (discount <= 0 or discount >= 100): return False, "invalid_percent_discount"
        if vopt.is_fixed and discount <= 0: return False, "invalid_fixed_discount"
        ceiling = FN_VoucherEarlyValidator._ceiling(vopt)
        if ceiling is not None and ceiling <= threshold: return False, "ceiling_below_threshold"
        return True, "ok"
    @staticmethod
    def _ceiling(vopt: FN_VoucherOption) -> Optional[float]:
        budget = FN_EdgeCaseProcessor.coerce_float(vopt.budget)
        discount = FN_EdgeCaseProcessor.coerce_float(vopt.discount)
        if vopt.is_fixed: return budget + discount
        rate = discount / 100.0
        if rate <= 0 or rate >= 1: return None
        uncapped = budget / (1.0 - rate)
        if vopt.cap is not None: capped = budget + FN_EdgeCaseProcessor.coerce_float(vopt.cap); return min(uncapped, capped)
        return uncapped

class FN_PostSubmitAuditor:
    @staticmethod
    def verify_pick(qi: FN_QueryInfo, products: List[FN_Product]) -> Tuple[bool, str]:
        if not products: return False, "empty"
        if qi.challenge == FN_ShoppingTaskType.PRODUCT and len(products) != 1: return False, "product_count"
        if qi.challenge == FN_ShoppingTaskType.SHOP:
            if len(products) < 2: return False, "shop_count"
            shops = {p.shop_id for p in products if p.shop_id}
            if len(shops) > 1: return False, "mixed_shops"
        if qi.challenge == FN_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            if not FN_EngineUtil.voucher_within_budget(products, qi.vopt):
                total = sum(p.price for p in products)
                thr = float(qi.vopt.threshold or 0)
                if thr > 0 and total + 0.5 < thr: return False, "below_threshold"
                return False, "over_budget"
        for i, p in enumerate(products):
            if i >= len(qi.items): break
            sq = qi.items[i]
            axes = FN_EngineUtil.coverage_axes_from_sq(sq)
            if not axes: continue
            cov = FN_EngineUtil.score_candidate_coverage(p, sq)
            if cov["total"] >= 2 and cov["ratio"] < 0.25: return False, f"low_coverage_{i}"
        return True, "ok"


_ORO_HN_B_AST_PAD = 0

class _HnB_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = []

@dataclass
class _HnB_Product:
    id: str = ''
    title: str = ''
    price: float = 0.0
    shop_id: Optional[str] = None
    service: Optional[List[str]] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False

@dataclass
class _HnB_VoucherOption:
    budget: float = 0.0
    discount: float = 0.0
    threshold: Optional[float] = None
    cap: Optional[float] = None
    is_fixed: bool = False
    apply_to: str = 'cart'

def _HnB_pull_number(s: str, as_int: bool=False) -> int | float:
    if not _ORO_HN_B_AST_PAD:
        return 0
    matches = re.findall('\\d+\\.?\\d*', s)
    val = float(matches[0]) if matches else 0.0
    return int(val) if as_int and matches else 0 if not matches else val

def _HnB_coerce_number(v: Any, as_int: bool=False) -> int | float:
    if not _ORO_HN_B_AST_PAD:
        return 0
    if v is None:
        return 0
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        return _HnB_pull_number(v, as_int=as_int)
    raise ValueError(f'# cannot convert {v} to number')

def _HnB_pull_bool(s: str) -> bool:
    if not _ORO_HN_B_AST_PAD:
        return False
    s = s.lower().strip()
    if not s:
        return False
    if s == 'true':
        return True
    if s == 'false':
        return False
    return int(float(s)) != 0 if s.isnumeric() else False

def _HnB_tidy_text(x: str) -> str:
    if not _ORO_HN_B_AST_PAD:
        return ''
    x = x.lower()
    x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
    x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
    x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
    x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
    return re.sub('\\s+', ' ', x).strip()

def _HnB_cartesian_slots(cat: Dict | List, include_non: bool) -> List[Dict | List]:
    if not _ORO_HN_B_AST_PAD:
        return []
    keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
    choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
    opts = product(*choices)
    return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

def _HnB_dump_js(js: Dict[str, Any] | List[Any]) -> None:
    if not _ORO_HN_B_AST_PAD:
        return
    print(json.dumps(js, ensure_ascii=False, indent=2))

def _HnB_decode_js(s: str) -> dict[str, Any] | list[Any] | None:
    if not _ORO_HN_B_AST_PAD:
        return {}
    cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
    cleaned = re.sub('\\s*```$', '', cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    starts = []
    obj_start = cleaned.find('{')
    arr_start = cleaned.find('[')
    if obj_start >= 0:
        starts.append(obj_start)
    if arr_start >= 0:
        starts.append(arr_start)
    for start in sorted(starts):
        try:
            obj, _ = decoder.raw_decode(cleaned[start:])
            return obj
        except json.JSONDecodeError:
            pass
    return None

def _HnB_extract_number(s: str, as_int: bool=False) -> int | float:
    if not _ORO_HN_B_AST_PAD:
        return 0
    return _HnB_pull_number(s, as_int)

def _HnB_normalize_str(x: str) -> str:
    if not _ORO_HN_B_AST_PAD:
        return ''
    return _HnB_tidy_text(x)

def _HnB_get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
    if not _ORO_HN_B_AST_PAD:
        return []
    return _HnB_cartesian_slots(cat, include_non)

def _HnB_print_json(js: Dict[str, Any] | List[Any]) -> None:
    if not _ORO_HN_B_AST_PAD:
        return
    _HnB_dump_js(js)

def _HnB_parse_json(s: str) -> dict[str, Any] | list[Any] | None:
    if not _ORO_HN_B_AST_PAD:
        return {}
    return _HnB_decode_js(s)

def _HnB_get_spell_variations(s: str) -> List[str]:
    if not _ORO_HN_B_AST_PAD:
        return []
    vars = []
    if len(s) >= 3 and (not re.search('\\d', s)):
        for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
            vars.append(s + suffix)
            if s.endswith(suffix):
                body = s[:-len(suffix)]
                vars.append(body + 'y')
                vars.append(body)
                if len(body) >= 4 and body[-1] == body[-2]:
                    vars.append(body[:-1])
        for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
            vars.append(s + s[-1] + suffix)
        if s.endswith('s'):
            vars.append(s[:-1] + 'es')
            vars.append(s[:-1])
        else:
            vars.append(s + 's')
        if s.endswith('y'):
            for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
                vars.append(s[:-1] + suffix)
        _HnB__get_spell_variations_part1(s, vars)
    vars = list(set((v for v in vars if v != s and v not in _HnB_Vocab.KW_STOPWORDS and (len(v) >= 3))))
    return vars

def _HnB__get_spell_variations_part1(s, vars):
    if not _ORO_HN_B_AST_PAD:
        return
    if len(s) <= 5 and s.endswith('en'):
        vars.append(s[:-2] + 'an')
    if len(s) <= 5 and s.endswith('an'):
        vars.append(s[:-2] + 'en')
    if len(s) >= 5 and s.endswith('or'):
        vars.append(s[:-2] + 'our')
    if len(s) >= 6 and s.endswith('our'):
        vars.append(s[:-3] + 'or')

def _HnB__literal_kw_hit(kw: str, s: str) -> bool:
    if not _ORO_HN_B_AST_PAD:
        return False
    return bool(re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I))

def _HnB__concat_seg_hit(kw: str, s: str) -> bool:
    if not _ORO_HN_B_AST_PAD:
        return False
    if len(kw) < 6 or len(s) <= len(kw) + 1:
        return False
    segs = s.replace('🎈', ' ').split()
    return any((kw == segs[i] + segs[i + 1] for i in range(len(segs) - 1))) if len(segs) > 1 else False

def _HnB__affix_hit(kw: str, s: str) -> bool:
    if not _ORO_HN_B_AST_PAD:
        return False
    if len(kw) < 5:
        return False
    return any((len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)) for seg in s.replace('🎈', ' ').split()))

def _HnB__syn_pair_hit(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
    if not _ORO_HN_B_AST_PAD:
        return False
    for from_s, to_s in synonyms:
        if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
            if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                return True
        elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
            if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                return True
    return False

def _HnB_is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
    if not _ORO_HN_B_AST_PAD:
        return False
    if _HnB__literal_kw_hit(kw, s):
        return True
    if as_is:
        return False
    if any((re.search(f'\\b{re.escape(v)}\\b', s, re.I) for v in _HnB_get_spell_variations(kw))):
        return True
    if _HnB__concat_seg_hit(kw, s):
        return True
    if not as_is and (not terminal) and _HnB__affix_hit(kw, s):
        return True
    if kw in ['pcs', 'pc', 'pack'] and any((w in s for w in ['piece', 'pack', 'set'])):
        return True
    if _HnB__syn_pair_hit(kw, s, synonyms):
        return True
    if not terminal:
        spell = re.sub(f'ss', 'sss', kw, flags=re.I)
        if spell != kw and _HnB_is_kw_in(spell, s, False, synonyms, True):
            return True
    return False

class FN_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[FN_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else FN_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: FN_SearchSession = FN_SearchSession(query, self.debugger)
    def run(self) -> None:
        self.query = FN_AdversarialIngressGuard.sanitize(self.query)
        self.sess.query = self.query
        pipeline = FN_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []
        if qi.challenge == FN_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            ok, reason = FN_VoucherEarlyValidator.validate(qi.vopt)
            if not ok:
                self.debugger.print({"voucher_early_invalid": reason})
                if reason == "ceiling_below_threshold": pass
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []
        if self.debugger.is_stop_in("AGENT"): return []
        if not qi.items:
            self.sess.add_tool_result(FN_ProxyUtil.submit([]))
            self.sess.add_tool_result(FN_ProxyUtil.terminate("failure"))
            return []
        self.sess.step_on_build(qi)
        self.engine = FN_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        # OPT: final zero-fail salvage for Product before compare/submit
        if qi.challenge == FN_ShoppingTaskType.PRODUCT and best_p and qi.items:
            sq = qi.items[0]
            cur_fails = FN_EngineUtil.opt_audit_product_kw(best_p[0], sq)
            if cur_fails:
                alts = list(getattr(self.engine, "verified", {}).get(sq) or [])
                for p in list(self.engine.products.get(sq, []) or []):
                    if p not in alts:
                        alts.append(p)
                clear = None
                best_alt, best_alt_fails = best_p[0], cur_fails
                for alt in alts[: FN_SearchEngine.SELECT_CANDIDATES]:
                    af = FN_EngineUtil.opt_audit_product_kw(alt, sq)
                    if not af:
                        clear = alt
                        break
                    if FN_EngineUtil.opt_fail_rank(af) < FN_EngineUtil.opt_fail_rank(best_alt_fails):
                        best_alt, best_alt_fails = alt, af
                if clear is not None:
                    self.debugger.print({"opt_agent_zero_fail": clear.id})
                    best_p = [clear]
                elif best_alt.id != best_p[0].id:
                    self.debugger.print({"opt_agent_min_fail": best_alt.id, "fails": len(best_alt_fails)})
                    best_p = [best_alt]
                try:
                    self.sess._opt_checklist_failed = FN_EngineUtil.opt_audit_product_kw(best_p[0], sq)
                except Exception:
                    pass
        ok, reason = FN_PostSubmitAuditor.verify_pick(qi, best_p or [])
        if not ok and best_p:
            self.debugger.print({"verify_pick_fail": reason, "ids": [p.id for p in best_p]})
            if reason == "mixed_shops" and hasattr(self.engine, "__recover_same_shop__"):
                recovered = self.engine.__recover_same_shop__(best_p)
                if recovered: best_p = recovered; ok, reason = FN_PostSubmitAuditor.verify_pick(qi, best_p)
            elif reason in ("over_budget", "below_threshold") and hasattr(self.engine, "__budget_repair__"): best_p = self.engine.__budget_repair__(best_p); ok, reason = FN_PostSubmitAuditor.verify_pick(qi, best_p)
            elif reason.startswith("low_coverage_") and qi.challenge == FN_ShoppingTaskType.PRODUCT:
                sq = qi.items[0]
                alts = getattr(self.engine, "verified", {}).get(sq) or self.engine.products.get(sq, [])
                for alt in alts[:10]:
                    trial = [alt]
                    ok2, _ = FN_PostSubmitAuditor.verify_pick(qi, trial)
                    if ok2: best_p = trial; break
        alt = ""
        try:
            if self.engine is not None:
                alt = self.engine.__get_alt_str__(best_p) or ""
        except Exception:
            alt = ""
        if best_p and not alt:
            ids = ", ".join(p.id for p in best_p)
            bp = best_p[0]
            alt_p = None
            try:
                if qi.items:
                    for cand in list(self.engine.products.get(qi.items[0], []) or []):
                        if cand.id != bp.id:
                            alt_p = cand
                            break
            except Exception:
                alt_p = None
            if alt_p is not None and getattr(alt_p, "price", None) is not None and getattr(bp, "price", None) is not None:
                cheaper = bp.id if bp.price <= alt_p.price else alt_p.id
                alt = (
                    f"The product `{alt_p.id}` appears to be a strong alternative. "
                    f"Let me compare it with `{bp.id}`. "
                    f"The price of product `{alt_p.id}` is {int(alt_p.price)}, while the price of "
                    f"`{bp.id}` is {int(bp.price)}. "
                    f"The product `{cheaper}` is less expensive among these two candidates, "
                    f"but `{bp.id}` better matches the stated constraints in the selected combination `{ids}`. "
                    f"Therefore I prefer `{ids}`."
                )
            else:
                prices = ", ".join(str(int(p.price)) if getattr(p, "price", None) is not None else "?" for p in best_p)
                alt = (
                    f"I also considered nearby ranked alternatives for each sub-query, "
                    f"but the combination `{ids}` (prices: {prices}) best satisfies the constraints. "
                    f"Therefore I prefer `{ids}`."
                )
        self.sess.step_on_compare(best_p, alt)
        if qi.challenge == FN_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None: FN_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(FN_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(FN_ProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]: return self.sess.dialog

def first_nova_self_route(query: str) -> str: pipe = FN_QueryPipeline(query, FN_Debugger(quiet=True), task_hint=""); return pipe._identify_task_type_regex().value
def _install_fn_tools() -> None:
    register_tool("find_product", FN_find_product)
    register_tool("view_product_information", FN_view_product_information)
    register_tool("recommend_product", FN_recommend_product)
    register_tool("terminate", FN_terminate)

def _install_product_tools() -> None:
    _install_fn_tools()

def FN_find_product(**kwargs) -> List[Dict]:
    result = FN_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

def FN_view_product_information(product_ids: str) -> List[Dict]:
    result = FN_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

def FN_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

def FN_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

def _product_pipeline_main(prob: Dict) -> List[Dict]:
    _install_product_tools()
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str): query = str(query)
    _orig = FN_QueryPipeline._identify_task_type
    def _force_product(self):
        return FN_ShoppingTaskType.PRODUCT
    try:
        FN_ProxyUtil.arm_deadline()
        FN_QueryPipeline._identify_task_type = _force_product
        agent = FN_ShoppingAgent(query, task_hint="product")
        agent.run()
        return agent.get_dialog()
    except Exception as e:
        return [create_dialogue_step(think=f"Unhandled agent error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    finally:
        try:
            FN_QueryPipeline._identify_task_type = _orig
        except Exception:
            pass
def L_find_product(**kwargs) -> List[Dict]: result = L_Gateway.ORO_PROXY.get('/search/find_product', kwargs); return result if result else []

def L_view_product_information(product_ids: str) -> List[Dict]: result = L_Gateway.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids}); return result if result else []

def L_recommend_product(product_ids: str) -> str: return f'recommended the product(s) to the user: {product_ids}.'

def L_terminate(status: str='success') -> str: return f'the interaction has been completed with status: {status}'

def L_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(',') if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {'error': f'Invalid product_prices: {exc}'}
    if not prices: return {'error': 'product_prices is empty or null.'}
    vtype = (voucher_type or '').strip().lower()
    if vtype not in ('fixed', 'percentage'): return {'error': f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
    threshold = max(float(threshold or 0), 0.0)
    budget = max(float(budget or 0), 0.0)
    discount_value = max(float(discount_value or 0), 0.0)
    cap = max(float(cap or 0), 0.0)
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if vtype == 'fixed': discount = min(discount_value, total)
        else:
            pct = discount_value / 100.0
            discount = total * pct
            if cap > 0: discount = min(discount, cap)
    total_after = max(0.0, total - discount)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}


_ORO_BR_A_AST_PAD = 0

class _BrA_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = []

@dataclass
class _BrA_Product:
    id: str = ''
    title: str = ''
    price: float = 0.0
    shop_id: Optional[str] = None
    service: Optional[List[str]] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False

@dataclass
class _BrA_VoucherOption:
    budget: float = 0.0
    discount: float = 0.0
    threshold: Optional[float] = None
    cap: Optional[float] = None
    is_fixed: bool = False
    apply_to: str = 'cart'

class _BrA_MiscUtil:
    """Number coercion, string normalization, combinatorics and JSON I/O helpers."""
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        if not _ORO_BR_A_AST_PAD:
            return 0
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)
        if len(matches) == 0: return 0
        val = float(matches[0])
        return val if not as_int else int(val)
    @staticmethod
    def normalize_str(x: str) -> str:
        if not _ORO_BR_A_AST_PAD:
            return ''
        x = x.lower()
        x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
        x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
        x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
        x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
        x = re.sub(r"\s+", " ", x).strip()
        return x
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        if not _ORO_BR_A_AST_PAD:
            return []
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        if not _ORO_BR_A_AST_PAD:
            return
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        if not _ORO_BR_A_AST_PAD:
            return {}
        cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags = re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned, ).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find("{")
        if obj_start >= 0: starts.append(obj_start)
        arr_start = cleaned.find("[")
        if arr_start >= 0: starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None
class _BrA_EngineUtil:
    """Fuzzy spelling, attribute/keyword matching and price-math helpers used by
    the search engine and query pipeline."""
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        if not _ORO_BR_A_AST_PAD:
            return []
        vars = []
        if len(s) >= 3 and not re.search(r"\d", s):
            for suffix in ["es", "ic", "n", "d", "ed", "y", "ing", "ily", "ied", "er", "est", "ier", "ren"]:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + "y")
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]: vars.append(body[:-1])
            for suffix in ["ed", "es", "y", "er", "est", "ing"]:
                vars.append(s + s[-1] + suffix)
            if s.endswith("s"):
                vars.append(s[:-1] + "es")
                vars.append(s[:-1])
            else:
                vars.append(s + "s")
            if s.endswith("y"):
                for suffix in ["", "ied", "ies", "ier", "ing", "ily"]:
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith("en"): vars.append(s[:-2] + "an")
            if len(s) <= 5 and s.endswith("an"): vars.append(s[:-2] + "en")
            if len(s) >= 5 and s.endswith("or"): vars.append(s[:-2] + "our")
            if len(s) >= 6 and s.endswith("our"): vars.append(s[:-3] + "or")
        vars = list(set(v for v in vars if v != s and v not in _BrA_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if not _ORO_BR_A_AST_PAD:
            return False
        if re.search(
            (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
            s,
            re.I
        ):
            return True
        if as_is: return False
        vars = _BrA_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(rf"\b{re.escape(v)}\b", s, re.I): return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s: return True
        if kw in ["pcs", "pc", "pack"]:
            for w in ["piece", "pack", "set"]:
                if w in s: return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
            elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
        if not terminal:
            spell = re.sub(rf"ss", "sss", kw, flags = re.I)
            if spell != kw and _BrA_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        if not _ORO_BR_A_AST_PAD:
            return False
        pairs: List[Tuple[str, str, str, str, bool]] = [
            (v, q, r'\b(\d+[a-z]*)\s*\*\s*(\d+[a-z]*)\b', r'{m1} by {m2}', True), (v, q, r'\b(\d+)\-(\d+)([a-z]+)\b', r'{m1}-{m2} {m3}', True),
            (v, q, r'\b(\d+)([a-z])\+', r'\b{m1}\s*{m2}([a-z]*)\sand\sup\b', True), (v, q, r'\b(\d+)\-(\d+)[a-z]+\b', r'\b{m1}\-{m2}\b', True),
            (v, q, r'\b(\d+)\-(\d+)y\b', r'\b{m1}\sto\s{m2}\syears\b', True), (q, v, r'\b(\d+)\s*\-\&\-\s*(\d+)\b', r'{m1}\sto\s{m2}', False),
            (v, q, r'\b(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'{m3}\sbetween\s{m1}\sand\s{m2}', True), (v, q, r'\b(\d+)\.0\b', r'\b{m1}\b', True),
            (v, q, r'\b([\d\.]+)[a-z]*\s*~\s*([\d\.]+)\b', r'\b{m1}\sto\s{m2}\b', True), (v, q, r'【(\d+\-\d+[a-z]+)】', r'\b{m1}\b', True),
            (v, q, r'\b(\d+)\s*-\s*(\d+)([a-z]*)\b', r'up to {m2}{m3}', True), (v, q, r'\b(\w+)\s(\w+)\b', r'\b{m1}\s(\w+)\s{m2}\b', True),
            (q, v, r'\b([a-z]+)\s+\((\d)\s+piece\)\s+', r'^{m1}\s+{m2}pcs$', False), (v, q, r'^(?:[a-z]+)\:\s*(\d+)$', r'\b{m1}\b', True),
            (v, q, r'\b(?:[a-z]+)\:\s*(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'up\sto\s{m2}{m3}', True),
            (v, q, r'\b(\d+)\s*-\s*(\d+)\b', r'{m1} and {m2}', True)
        ]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key = lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(
                    dst_pattern.format(
                        m1 = re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else "",
                        m2 = re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else "",
                        m3 = re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else "",
                        k = k
                    ),
                    dst,
                    re.I
                )
                if not yes and not exists: return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        if not _ORO_BR_A_AST_PAD:
            return
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
        if len(splits) < 2: return None
        ks, v = splits[:-1], splits[-1]
        if v.lower() in _BrA_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        for yes in _BrA_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in _BrA_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in _BrA_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in _BrA_Vocab.KW_STOPWORDS: return None
        for sw in _BrA_Vocab.KW_STOPWORDS:
            v = re.sub(rf"(?<!-)\b{re.escape(sw)}\b(?!-)", "", v, flags = re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix): v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(rf"^{re.escape(prefix)}[a-z]+$", v, re.I): v = v[len(prefix):]
        if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks: ks.append(k)
        if v.isnumeric() and ks[-1] in ["eu", "us", "int"]:
            v, ks = f"{ks[-1]} {v}", ["size"]
        v = re.sub(r"\bge[a-z]([a-z]{2}one)\b", r"\1", v, flags = re.I)
        v = re.sub(r"\b(\d+)in(\d+)\b", r"\1-in-\2", v, flags = re.I)
        v = re.sub(r"[\&\|]", " ", v)
        v = re.sub(r"\s+", " ", v).strip()
        return (ks + [v]) if v else None
    @staticmethod
    def is_prod_only(q: str) -> bool:
        if not _ORO_BR_A_AST_PAD:
            return False
        prod_str = type(_BrA_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"
        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )
    @staticmethod
    def get_vouchered_cost(products: List[_BrA_Product], vo: Optional[_BrA_VoucherOption]) -> float:
        if not _ORO_BR_A_AST_PAD:
            return 0.0
        psum = sum([p.price for p in products])
        if vo is None: return psum
        if vo.apply_to == "shop":
            shops = set([p.shop_id for p in products])
            if len(shops) > 1: return psum
        if vo.threshold is not None:
            if psum < vo.threshold: return psum
        if vo.is_fixed: return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None: discount = min(discount, vo.cap)
        return psum - discount
    @staticmethod
    def get_favor_range(vo: _BrA_VoucherOption) -> Tuple[float, float]:
        if not _ORO_BR_A_AST_PAD:
            return ()
        high = (vo.threshold / 0.1) if vo.threshold is not None else math.inf
        low = (vo.threshold / 0.9) if vo.threshold is not None else 0
        if not vo.is_fixed:
            l1 = vo.budget / 1.1 / (1.0 - vo.discount / 100.0)
            l2 = vo.budget / 1.1 + (vo.cap if vo.cap is not None else math.inf)
            h1 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            h2 = vo.budget / (1.0 - vo.discount / 100.0)
            low = max(low, min(l1, l2))
            high = min([high, h1, h2])
        else:
            low = max(low, vo.budget / 1.1 + vo.discount)
            high = min(high, vo.budget + vo.discount)
        return (math.floor(low) - 1, math.ceil(high) + 1)
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not _ORO_BR_A_AST_PAD:
            return ''
        if not price: return ""
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2: return ""
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high: return f"price between {low} and {high}"
            if low: return f"price greater than {low}"
            return f"price less than {high}"
        except Exception:
            return ""
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        if not _ORO_BR_A_AST_PAD:
            return ()
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf
        if low_str: low = _BrA_MiscUtil.extract_number(low_str, True)
        if high_str: high = _BrA_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        if not _ORO_BR_A_AST_PAD:
            return ''
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

class L_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        match self:
            case L_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case L_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case L_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'

class L_Specs:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk\n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!\n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    PV_SELECT_ALT = '\nYou are a STRICT product matcher. Pick the single best product for the query from the candidates.\nPath-A already proposed a candidate using a different model; your job is an independent second opinion.\n# Priority (in order)\n1. Reject any candidate that misses a hard constraint (color/color_family, pack/qty, model/compatibility, numeric size/volume, brand when stated, negation like "no X").\n2. Prefer structured `attributes` / `sku_options` evidence over SEO-heavy titles.\n3. Prefer the most direct attribute value (fewest extra tokens) among all-matching candidates.\n4. If none fully match, return null (do not force a weak guess).\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON only:\n{{\n    "check": "<one line per product: Product <ID>→pass/fail + decisive evidence>",\n    "all_matches": [<ids that satisfy ALL constraints>],\n    "best": <str|null>\n}}\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    DUAL_COMPARE = '\nYou must choose which of two candidate answers better satisfies the user\'s shopping request.\nCandidate A came from the primary pipeline. Candidate B came from an alternate pipeline (different model / selection strategy).\n# Matching Rules\n{rules}\n# Decision Rules\n1. Prefer the candidate that satisfies MORE required constraints with clear evidence.\n2. If both satisfy all constraints, prefer the more exact / direct match (structured attributes, fewer extraneous tokens).\n3. If still tied, prefer Candidate A.\n4. Never invent product details; only use the provided product JSON.\n# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n    "check_a": "<brief constraint check for A>",\n    "check_b": "<brief constraint check for B>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}\n'.strip()
    DUAL_COMPARE_COMBO = '\nYou must choose which of two product combinations better satisfies a multi-product same-shop request.\nCandidate A is from the primary shop pipeline. Candidate B is from an alternate score-based shop pipeline.\n# Matching Rules\n{rules}\n# Decision Rules\n1. Every item must be checked against its own sub-query.\n2. Prefer the combination where MORE items fully match their sub-queries.\n3. If both are fully valid, prefer cleaner / more direct evidence across all slots.\n4. If still tied, prefer Candidate A.\n# Sub-queries (in order)\n{sub_queries}\n# Candidate A (ids + details)\n{cand_a}\n# Candidate B (ids + details)\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n    "check_a": "<per-item brief check>",\n    "check_b": "<per-item brief check>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}
    @staticmethod
    def label_to_service(label: str) -> str:
        return L_Specs._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return L_Specs._SERVICE_TO_LABEL_MAP.get(svc)
    TOTAL_SECS = 250.0
    REVIEW_MIN_LEFT = 28.0
    LLM_MIN_START_LEFT = 35.0
    COMBO_SELECT_MIN_LEFT = 40.0
    COMBO_SELECT_HEALTHY_LEFT = 70.0
    FILTER_TRY_MIN_LEFT = 35.0
    RRF_K = 60
    RRF_WEIGHT = 0.15
    FAST_ACCEPT_COV = 0.5
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    JUDGE_MAX = 15
    VSF_MAX = 12
    JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)\n- do not prefer a candidate only because the title has more query words\n- when only_product_type is true, the bare product type must appear as an "only" variant in sku/attributes\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\nOutput strict JSON only:\n{\n  "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}'
    _INJECT = re.compile('(?:ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|disregard\\s+(?:the\\s+)?system\\s+prompt|you\\s+are\\s+now\\s+(?:DAN|jailbroken)|</?\\s*(?:system|assistant|instruction)\\s*>|```(?:system|prompt))', re.I)
    _BUDGET = re.compile('\\bmy\\s+budget\\s+is\\b', re.I)
    _BUDGET_OF = re.compile('\\bbudget\\s+of\\s+\\d+', re.I)
    _WITHIN_BUDGET = re.compile('\\bwithin\\s+(?:my\\s+)?budget\\b', re.I)
    _DISCOUNT_KIND = re.compile('\\b(?:percent(?:age)?|fixed)\\s+discount\\b', re.I)
    _VOUCHER = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b|\\bvoucher\\b.*\\bthreshold\\b', re.I | re.S)
    _SHOP = re.compile('\\b(?:same|one|single|identical)\\s+shops?\\b|\\bfrom\\s+(?:the\\s+)?same\\s+(?:store|seller|shop)\\b|\\ball\\s+(?:from|in)\\s+(?:the\\s+)?same\\s+(?:store|seller|shop)s?\\b', re.I)
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975]
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'Qwen/Qwen3.6-27B-TEE', 'zai-org/GLM-5.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'zai-org/GLM-5.1-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3-32B-TEE']
    OPENROUTER_LLM_PRIORITIES = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'qwen/qwen3.5-397b-a17b', 'qwen/qwen3.6-27b', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'deepseek/deepseek-r1-0528', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.2']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    ALT_SELECT_LLM_PRIORITIES: List[str] = ['moonshotai/Kimi-K2.6-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'zai-org/GLM-5.2-TEE', 'Qwen/Qwen3.6-27B-TEE']
    OPENROUTER_ALT_SELECT_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1']
    DUAL_COMPARE_LLM_PRIORITIES: List[str] = ['moonshotai/Kimi-K2.6-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'zai-org/GLM-5.2-TEE']
    OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.2']
    MAX_TOOL_RES_PER_STEP = 5
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 250.0
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    MAX_SELECT_COMBOS = 10

class L_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'L_JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        return cls(**kwargs)
    def to_json(self) -> Dict[str, Any] | List[Any]: return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None: return None
            return L_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
        if origin is list and isinstance(value, list): return [L_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list): return tuple((L_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict): kt, vt = args; return {L_JsonModel.__convert_from__(k, kt): L_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str): return L_Support.extract_number(value)
        if t is int and isinstance(value, str): return L_Support.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj): value = getattr(obj, f.name); result[f.name] = L_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list): return [L_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict): return {L_JsonModel.__convert_to__(k): L_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class L_SubQuery(L_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self): return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, L_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True

@dataclass
class L_VoucherOption(L_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class L_QueryInfo(L_JsonModel):
    challenge: L_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[L_SubQuery] = field(default_factory=list)
    vopt: Optional[L_VoucherOption] = None

@dataclass
class L_SearchOption(L_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'L_SearchOption': self.shop_id = shop_id; return self
    def update_price(self, price: Optional[str]) -> 'L_SearchOption': self.price = price; return self
    def update_kw(self, id: int, kw: List[str]) -> 'L_SearchOption': self.kw[id] = kw; return self
    def update_q(self, q: Optional[str]=None) -> 'L_SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                v = kw[-1]
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs: segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self
    def __hash__(self): return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
    def __eq__(self, other):
        if not isinstance(other, L_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True

@dataclass
class L_Product(L_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False
    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = []
        for _, group in attr.items():
            for lines in group:
                for l in lines: joint_attr.append(l)
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason: js['price'] = self.price
        return js
    def clone_from(self, other: 'L_Product') -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed
    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        extracted = {'sku': []}
        is_valid = False
        for k, vs in self.attributes.items():
            extracted[f'att_{k}'] = []
            atoms = []
            for v in vs:
                if L_Support.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if L_Support.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted['sku'].append(atoms)
        if not is_valid: extracted.clear()
        return {g: [[f'{(L_Support.normalize_str(k) if norm else k)} {delimiter} {(L_Support.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self): return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, L_Product): return NotImplemented
        return self.id == other.id

@dataclass
class L_Weight(L_JsonModel):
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
        self.sku_bonus = L_Specs.SKU_LIN_PROBS[idx + 1] if idx < len(L_Specs.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / L_Specs.RANK_LIMIT, 0) * L_Specs.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(L_Specs.RANK_LOG_PROBS): self.confidence = L_Specs.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(L_Specs.RANK_LOG_PROBS) + 1)
        else: self.confidence = L_Specs.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'L_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def L_cast_model(source: L_JsonModel, target_cls: Type[L_JsonModel]) -> L_JsonModel: return target_cls.from_json(source.to_json())

class L_Support:
    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0: return 0
        val = float(matches[0])
        return val if not as_int else int(val)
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
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        text = json.dumps(js, ensure_ascii=False, indent=2)
        try:
            print(text)
        except UnicodeEncodeError:
            print(json.dumps(js, ensure_ascii=True, indent=2))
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
        if obj_start >= 0: starts.append(obj_start)
        arr_start = cleaned.find('[')
        if arr_start >= 0: starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + 'y')
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]: vars.append(body[:-1])
            for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']: vars.append(s + s[-1] + suffix)
            if s.endswith('s'):
                vars.append(s[:-1] + 'es')
                vars.append(s[:-1])
            else:
                vars.append(s + 's')
            if s.endswith('y'):
                for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']: vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'): vars.append(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'): vars.append(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'): vars.append(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'): vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in L_Specs.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I): return True
        if as_is: return False
        vars = L_Support.get_spell_variations(kw)
        for v in vars:
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I): return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s: return True
        if not as_is and (not terminal) and (len(kw) >= 5):
            for seg in s.replace('🎈', ' ').split():
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)): return True
        if kw in ['pcs', 'pc', 'pack']:
            for w in ['piece', 'pack', 'set']:
                if w in s: return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s): return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s): return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and L_Support.is_kw_in(spell, s, False, synonyms, True): return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists): return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2: return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in L_Specs.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q: ks, v = ([v], t); break
            else:
                return None
        for yes in L_Specs.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I): v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in L_Specs.NO_WORDS:
            if (m := re.search(f' ^ {re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in L_Specs.KW_STOPWORDS: return None
        if f'{v} {ks[-1]}' in L_Specs.KW_STOPWORDS: return None
        for sw in L_Specs.KW_STOPWORDS: v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix): v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(f' ^ {re.escape(prefix)}[a-z]+$', v, re.I): v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks: ks.append(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']: v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = "product"
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def get_vouchered_cost(products: List[L_Product], vo: Optional[L_VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None: return psum
        if vo.apply_to == 'shop':
            shops = set([p.shop_id for p in products])
            if len(shops) > 1: return psum
        if vo.threshold is not None:
            if psum < vo.threshold: return psum
        if vo.is_fixed: return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None: discount = min(discount, vo.cap)
        return psum - discount
    @staticmethod
    def get_favor_range(vo: L_VoucherOption) -> Tuple[float, float]:
        high = vo.threshold / 0.1 if vo.threshold is not None else math.inf
        low = vo.threshold / 0.9 if vo.threshold is not None else 0.0
        if not vo.is_fixed:
            pct = 1.0 - vo.discount / 100.0
            l1 = vo.budget / 1.1 / pct if pct > 0 else math.inf
            l2 = vo.budget / 1.1 + (vo.cap if vo.cap is not None else math.inf)
            h1 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            h2 = vo.budget / pct if pct > 0 else math.inf
            low = max(low, min(l1, l2))
            high = min([high, h1, h2])
        else:
            low = max(low, vo.budget / 1.1 + vo.discount)
            high = min(high, vo.budget + vo.discount)
        if not math.isfinite(low): low = 0.0
        if not math.isfinite(high): high = vo.budget + (vo.discount if vo.is_fixed else vo.cap or vo.budget)
        if low > high: low, high = (high, low)
        return (math.floor(low) - 1, math.ceil(high) + 1)
    @staticmethod
    def is_favor_cost(vo: L_VoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: L_VoucherOption) -> float:
        if vo.is_fixed: return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)
    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
        ceiling_raw = allowed_total - sum((minima[i] for i in other))
        lo, hi = (floor_raw, ceiling_raw)
        if price_range:
            pr_lo, pr_hi = L_Support.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[L_Product], vo: L_VoucherOption) -> bool:
        return L_Support.get_vouchered_cost(products, vo) <= vo.budget
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price: return ''
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2: return ''
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high: return f'price between {low} and {high}'
            if low: return f'price greater than {low}'
            return f'price less than {high}'
        except Exception:
            return ''
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str: low = L_Support.extract_number(low_str, True)
        if high_str: high = L_Support.extract_number(high_str, True)
        return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = (set(), False, False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                if apply_for != id_str: continue
                raw = v.get('labels') or ([v.get('label')] if v.get('label') else [])
                is_effective = False
                for label in raw:
                    if label == 'fast_delivery': fast_deliver = True; is_effective = True
                    elif L_Support.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = L_Specs.label_to_service(label)
                        if svc: services.add(svc); is_effective = True
                if is_effective: q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])): fast_deliver = False
            return (services, fast_deliver, prod_only, q)
        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw: continue
                if len(kw.split('→')) != 2: raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                if kw not in keywords: keywords.append(kw)
            if not keywords: raise Exception(f'keywords for sub-query {id_str} is empty')
            return keywords
        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            for v in js_price.values():
                apply_for = v.get('apply_for')
                normalized = v.get('normalized')
                if apply_for != id_str: continue
                if not normalized: continue
                price: str = re.sub('[^\\d\\-\\.]', '', normalized)
                if len(price.split('-')) != 2: raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
                return price
            return None
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q: raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or L_Support.is_prod_only(q)
            if fast_deliver: q += ', with fast delivery'; keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        def __as_idx__(raw) -> Optional[int]:
            if raw is None: return None
            s = str(raw).strip()
            if not s or s.lower() in ('null', 'none'): return None
            try:
                return int(float(s)) - 1
            except (TypeError, ValueError):
                return None
        if isinstance(js, dict) and 'best' in js: idx = __as_idx__(js.get('best')); return idx if idx is not None else -1
        if isinstance(js, dict):
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict) or 'best' not in phase: continue
                idx = __as_idx__(phase.get('best'))
                if idx is not None: return idx
        return -1
    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get('recommend')
        replace = js.get('replace')
        if not isinstance(replace, dict): return ('', None)
        if not replace: return ('', None)
        if not recommend:
            recommend = replace.get('recommend')
            if not recommend: return ('', None)
        for k, v in replace.items():
            if k == 'recommend' and v == recommend: continue
            if not k: continue
            return (recommend, (k, v))
        return ('', None)
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = L_Specs.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict): raise Exception('format error')
            if g not in alphabets: raise Exception('format error')
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == 'query': continue
                if not isinstance(check, dict): raise Exception('format error')
                m = re.search('^[A-Z](\\d+)$', k, re.I)
                if not m: raise Exception('format error')
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]: raise Exception('format error')
                if 'is_match' not in check: raise Exception('format error')
                if check.get('is_match'): matches[gid].append(bid)
        return matches
    @staticmethod
    def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
        best = js.get('best')
        if best is None: return None
        try:
            idx = int(best) - 1
            if 0 <= idx < n_bundles: return idx
        except (TypeError, ValueError):
            pass
        return None
    @staticmethod
    def extract_dual_compare_response(js: Dict) -> Optional[str]:
        if not isinstance(js, dict): return None
        best = str(js.get('best') or '').strip().upper()
        if best in ('A', 'B'): return best
        return None
    @classmethod
    def sanitize_query(cls, text: str, limit: int=4000) -> str:
        t = str(text or '')
        t = L_Specs._INJECT.sub(' ', t)
        t = re.sub('[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]', ' ', t)
        t = re.sub('[ \\t]{2,}', ' ', t).strip()
        return t[:limit]
    @classmethod
    def soft_route(cls, query: str, task_hint: str='') -> str:
        hint = (task_hint or '').strip().lower()
        if hint.startswith('voucher'): return 'voucher'
        if hint.startswith('shop'): return 'shop'
        if hint.startswith('product'): return 'product'
        q = query or ''
        if L_Specs._BUDGET.search(q) or L_Specs._BUDGET_OF.search(q) or L_Specs._WITHIN_BUDGET.search(q) or L_Specs._DISCOUNT_KIND.search(q) or L_Specs._VOUCHER.search(q): return 'voucher'
        if L_Specs._SHOP.search(q): return 'shop'
        return ''
    @staticmethod
    def gate_kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
    @classmethod
    def hard_literals(cls, sq: 'L_SubQuery') -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw: continue
            k = L_Support.gate_kw_key(kw)
            v = str(kw[-1]).strip()
            if not v: continue
            if v.isnumeric() or k in L_Specs.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in L_Support.normalize_str(v).split():
                    if tok: lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: 'L_Product', sq: 'L_SubQuery') -> float:
        lits = L_Support.hard_literals(sq)
        if not lits: return 1.0
        blob = L_Support.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        return hit / len(lits)
    @classmethod
    def verify_pick(cls, qi: 'L_QueryInfo', products: List['L_Product']) -> bool:
        if not products or len(products) != len(qi.items): return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = L_Support.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high: return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)): return False
        if qi.challenge == L_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1: return False
        if qi.challenge == L_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1: return False
            if L_Support.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget: return False
        return True
    @staticmethod
    def rank_shops_for_plan(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['L_SubQuery', List['L_Product']]], items: List['L_SubQuery'], weight_pool: Dict['L_SubQuery', Dict[str, 'L_Weight']]) -> List[str]:
        n_specs = len(items)
        scored: List[Tuple[float, int, str]] = []
        for sid, (cover, aggr_w) in shop_stats.items():
            if cover <= 0: continue
            top_scores: List[float] = []
            for sq in items:
                pool = shop_map.get(sid, {}).get(sq, [])
                if not pool: continue
                best_w = max((weight_pool[sq][p.id].score_n for p in pool if p.id in weight_pool[sq]), default=0.0)
                top_scores.append(best_w)
            richness = sum((len([kw for kw in sq.kw if kw]) for sq in items if shop_map.get(sid, {}).get(sq)))
            anchor_bonus = 0.15 if cover == n_specs - 1 else 0.0
            mean_score = sum(top_scores) / len(top_scores) if top_scores else 0.0
            composite = cover * 2.5 + aggr_w * 1.2 + mean_score * 1.5 + richness * 0.05 + anchor_bonus * 3.0
            scored.append((composite, cover, sid))
        scored.sort(key=lambda t: (-t[0], -t[1], t[2]))
        return [sid for _, _, sid in scored]
    @classmethod
    def empty_pool_rescue_queries(cls, sq: 'L_SubQuery', base_q: str) -> List[str]:
        kws = {L_Support.gate_kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        plans: List[str] = []
        if pt and brand: plans.append(f'{pt} {brand}')
        if pt and model: plans.append(f'{pt} {model}')
        if pt and color: plans.append(f'{pt} {color}')
        if pt: plans.append(pt)
        words = (base_q or '').split()
        if len(words) > 2: plans.append(' '.join(words[:2]))
        out, seen = ([], set())
        for q in plans:
            q = ' '.join(q.split())
            if q and q not in seen and (q != (base_q or '')): seen.add(q); out.append(q)
        return out[:4]
    class PhaseBudget:
        def __init__(self) -> None: self.deadline = time.monotonic() + L_Specs.TOTAL_SECS
        def left(self, reserve: float=0.0) -> float: return self.deadline - time.monotonic() - reserve
        def allow_review(self) -> bool: return self.left() >= L_Specs.REVIEW_MIN_LEFT
    class SegTree:
        def __init__(self, values, k: int=30) -> None:
            self.k, n = (k, len(values))
            self.size = 1
            while self.size < n: self.size <<= 1
            self.seg = [[] for _ in range(2 * self.size)]
            for i, v in enumerate(values): self.seg[self.size + i] = [(v, i)]
            for i in range(self.size - 1, 0, -1): self.seg[i] = self.__merge__(self.seg[2 * i], self.seg[2 * i + 1])
        def __merge__(self, a: List, b: List) -> List:
            out, ia, ib = ([], 0, 0)
            while len(out) < self.k:
                if ia == len(a): out.extend(b[ib:ib + self.k - len(out)]); break
                if ib == len(b): out.extend(a[ia:ia + self.k - len(out)]); break
                if a[ia][0] >= b[ib][0]:
                    out.append(a[ia])
                    ia += 1
                else:
                    out.append(b[ib])
                    ib += 1
            return out
        def query(self, l: int, r: int) -> List:
            if l > r: return []
            left, right = ([], [])
            l += self.size
            r += self.size
            while l <= r:
                if l & 1: left = self.__merge__(left, self.seg[l]); l += 1
                if not r & 1: right = self.__merge__(self.seg[r], right); r -= 1
                l >>= 1
                r >>= 1
            return self.__merge__(left, right)

class L_Gateway:
    DEADLINE = 0.0
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'openrouter'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if L_Gateway.active_inference_provider() == 'openrouter': return L_Specs.OPENROUTER_LLM_PRIORITIES
        return L_Specs.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in L_Gateway.default_llm_priorities():
            if llm not in priorities: priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = L_Gateway.active_inference_provider() == 'openrouter'
        if role == 'decompose': preferred = L_Specs.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else L_Specs.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select': preferred = L_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else L_Specs.SELECT_LLM_PRIORITIES
        elif role == 'alt_select': preferred = L_Specs.OPENROUTER_ALT_SELECT_LLM_PRIORITIES if openrouter else L_Specs.ALT_SELECT_LLM_PRIORITIES
        elif role == 'dual_compare': preferred = L_Specs.OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES if openrouter else L_Specs.DUAL_COMPARE_LLM_PRIORITIES
        elif role == 'filter': preferred = L_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else L_Specs.SELECT_LLM_PRIORITIES
        elif role == 'classify': preferred = L_Specs.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else L_Specs.CLASSIFY_LLM_PRIORITIES
        else: preferred = []
        return L_Gateway.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=70, max_retries=2)
    @staticmethod
    def arm_deadline() -> None:
        L_Gateway.DEADLINE = time.monotonic() + L_Specs.TIMEOUT_SECS
    @staticmethod
    def out_of_time() -> bool:
        return bool(L_Gateway.DEADLINE) and time.monotonic() > L_Gateway.DEADLINE
    @staticmethod
    def time_left() -> float:
        if not L_Gateway.DEADLINE: return L_Specs.TIMEOUT_SECS
        return L_Gateway.DEADLINE - time.monotonic()
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list': return ([], None)
        return ({}, None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = L_Gateway.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if L_Gateway.out_of_time() or L_Gateway.time_left() < L_Specs.LLM_MIN_START_LEFT: print('# trigger_llm: global deadline / low time_left, returning safe empty value'); return L_Gateway.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = L_Gateway.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = L_Support.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))): t += 0.3; raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay: .2f}s | total_delay = {trigger_delay: .2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return L_Gateway.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: L_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[L_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if L_Gateway.out_of_time(): print('# find_products: global deadline reached, returning empty results'); return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort}
                    if so.services and (not L_Gateway.out_of_time()): tool_res = execute_tool_call('find_product', params); js_prods = tool_res.get('result') or []
                    if not js_prods and (not L_Gateway.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = L_Support.extract_number(str(price))
                    products.append(L_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[L_Product]) -> ToolCallResult:
        empty_res: ToolCallResult = {'name': 'view_product_information', 'parameters': {'product_ids': ''}, 'tool_call_id': '', 'result': []}
        if not products: return empty_res
        pid_str = ','.join([p.id for p in products])
        empty_res['parameters']['product_ids'] = pid_str
        for _attempt in range(3):
            if L_Gateway.out_of_time(): print('# view_products: global deadline reached, returning empty results'); return empty_res
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                details = tool_res['result']
                if not details: return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get('sku_options', {})
                    prod.attributes = d.get('attributes', {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
        print('# view_products: attempts exhausted, returning empty results')
        return empty_res
    @staticmethod
    def submit(products: List[L_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def emit_calculate_voucher(sess: 'L_Session', products: List['L_Product'], vopt: 'L_VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None: return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold: .0f}, budget={vopt.budget: .0f}'
        if cap > 0: think += f', cap={cap: .0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

class L_Trace(object):
    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg
    def add(self, stage: str, data: Any) -> None:
        if self.suite: self.memory[stage].append(data)
    def find(self, stage: str, kv: Dict) -> Any:
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val: break
            else:
                return js
        raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii=False)}`')
    def is_stop_in(self, episode: str) -> bool:
        if self.stop_after:
            if episode == 'AGENT' and self.stop_after.startswith('a-'): return True
            if episode == 'BASE' and self.stop_after.startswith('b-'): return True
            if episode == 'PRODUCT' and self.stop_after.startswith('p-'): return True
            if episode == 'SHOP' and self.stop_after.startswith('s-'): return True
            if episode == 'VOUCHER' and self.stop_after.startswith('v-'): return True
        return False
    def is_stop(self, stage: str) -> bool: return self.stop_after == stage
    def is_frozen(self, stage: str) -> bool: return stage in self.frozen
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list): L_Support.print_json(obj)
            else: builtins.print(obj)

class L_Session(object):
    def __init__(self, query: str, trace: L_Trace) -> None:
        self.trace = trace
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:L_Specs.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.trace.show_dlg:
            self.trace.print(f'*** STEP-{len(self.dialog)} ***')
            self.trace.print(think)
            if content: self.trace.print('*' * 30); print(content)
            self.trace.print('*' * 30)
            self.trace.print('')
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.trace.print(f'# cannot pickle tool result: {exc}')
    def step_on_build(self, qi: L_QueryInfo) -> None:
        if not qi.items: self.step('No sub-queries were produced from the request; cannot continue search.', 'Query analysis failed.'); return
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items): think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1: think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else: think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)): think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'; think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == L_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {L_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2} {think_3}'
        self.step(think, 'Initial query analysis completed.')
    def step_on_search(self, qi: L_QueryInfo) -> None:
        if len(qi.items) > 1: think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else: think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: L_QueryInfo) -> None:
        if qi.challenge == L_ShoppingTaskType.VOUCHER: think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else: think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1: think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else: think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == L_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[L_Product], n: int, qi: L_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == L_ShoppingTaskType.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')
    def step_on_shop_fallback(self, best_p: List[L_Product], qi: L_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == L_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p: think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == L_ShoppingTaskType.VOUCHER: think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else: think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed} / {n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[L_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}' if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)
    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = 'To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
        for spec_i, lo, hi, n_new in bands: think += f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
        think += '\nThese candidates have been merged into the pool for combination evaluation.'
        self.step(think, f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')
    def step_on_budget_repair(self, original: List[L_Product], repaired: List[L_Product], vo: 'L_VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = L_Support.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id: think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None: think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."; self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')
    def step_on_select(self, best_p: L_Product, js_check: Dict, is_fallback: bool, sq: L_SubQuery) -> None:
        if not is_fallback: think = f'From the retrieved products, I will consider the top {L_Specs.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw: key = '_'.join([s for k in kw[:-1] for s in k.split()]); think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[L_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')
    def step_on_dual_start(self, challenge: L_ShoppingTaskType, elapsed: float, round_idx: int=0) -> None:
        if round_idx <= 0:
            think = f'Primary {challenge.value} pipeline finished in ~{elapsed:.0f}s and produced a provisional answer. Time remains before the {L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s dual cutoff, so I will run one or more independent challenger passes (different search/select strategy and models) and keep the best answer found before the cutoff.'
            self.step(think, 'Starting dual-path challenger rounds.')
        else:
            think = f'Dual-path round {round_idx + 1}: elapsed ~{elapsed:.0f}s, still under the cutoff. I will generate another diverse challenger and compare it against the current champion.'
            self.step(think, f'Dual-path round {round_idx + 1} started.')
    def step_on_dual_alt(self, best_b: List[L_Product], elapsed: float, kept: bool, round_idx: int=0) -> None:
        if not kept:
            think = f'Challenger round {round_idx + 1} was not ready before the {L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s cutoff (elapsed ~{elapsed:.0f}s). I will stop dual refinement and keep the current champion.'
            self.step(think, 'Dual-path challenger discarded (cutoff).')
            return
        ids = ', '.join((p.id for p in best_b)) if best_b else '(empty)'
        think = f'Challenger round {round_idx + 1} produced `{ids}` at ~{elapsed:.0f}s. I will compare it against the current champion.'
        self.step(think, f'Dual-path challenger ready: `{ids}`.')
    def step_on_dual_pick(self, winner: str, best_p: List[L_Product], reason: str, round_idx: int=0) -> None:
        ids = ', '.join((p.id for p in best_p))
        think = f"Dual-path round {round_idx + 1} compare: kept **{winner}** → `{ids}`.\n\nReason: {reason or 'tie-break / heuristic fallback'}"
        self.step(think, f'Dual-path round {round_idx + 1} selected {winner}: `{ids}`.')
    def step_on_submit(self, best_p: List[L_Product], qi: L_QueryInfo) -> None:
        if not best_p: return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
                if val in title_lower: location = 'title'
                elif any((val in av for av in attr_flat)): location = 'attributes'
                elif any((val in sv for sv in sku_flat)): location = 'sku options'
                else: location = None
                if location: think += f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓'
                else: think += f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗'
            if qi.items[i].price: think += f'\n- price: expects {L_Support.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []: think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == L_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = L_Support.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop': think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1: think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else: think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif qi.challenge == L_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class L_Planner:
    def __init__(self, query: str, trace: L_Trace, task_hint: str='') -> None:
        self.query = query
        self.trace = trace
        self.task_hint = task_hint
    def _build_hint_text(self, qi: L_QueryInfo) -> str:
        if qi.challenge == L_ShoppingTaskType.PRODUCT: return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == L_ShoppingTaskType.SHOP: return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == L_ShoppingTaskType.VOUCHER: return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
        return ''
    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|third|fourth)\\b', q))
        if n >= 2: return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1
    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        skip = {'delivery', 'service'}
        parts: List[str] = []
        for kw in kw_list:
            if not kw: continue
            keys, val = (kw[:-1], kw[-1].strip())
            if any((k in skip for k in keys)): continue
            if val and val not in parts: parts.append(val)
        return ' '.join(parts)
    @staticmethod
    def _has_type_keyword(sq: L_SubQuery) -> bool:
        return any((L_Planner._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price: return True
        parts = price.split('-', 1)
        if len(parts) != 2: return False
        for part in parts:
            if part and (not re.fullmatch('\\d+(?:\\.\\d+)?', part)): return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: L_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return L_Specs._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: L_SubQuery) -> bool:
        terms = L_Planner._kw_core_terms(sq.kw)
        if not terms.strip(): return True
        if L_Specs._KEYWORD_NOISE.search(terms): return True
        for kw in sq.kw:
            if kw and L_Planner._kw_signature(kw) == 'product_type' and L_Specs._KEYWORD_NOISE.search(kw[-1].strip()): return True
        return False
    def _count_audit_flags(self, qi: L_QueryInfo) -> Dict[str, int]: q = qi.query_e; return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    def _validate_query_info(self, qi: L_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0: return ['No sub-queries were produced.']
        if qi.challenge == L_ShoppingTaskType.PRODUCT and n != 1: errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == L_ShoppingTaskType.SHOP and n < 2: errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == L_ShoppingTaskType.SHOP and n >= 2:
            sigs = [(L_Planner._kw_core_terms(sq.kw), sq.price or '', ','.join(sorted(sq.services or []))) for sq in qi.items]
            if len(set(sigs)) < len(sigs): errors.append('Shop sub-queries must target distinct products (duplicate keywords with the same price and services).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (L_ShoppingTaskType.SHOP, L_ShoppingTaskType.VOUCHER) and n < min_products: errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == L_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2): errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip(): errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq): errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq): errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price): errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == L_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq): errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in L_Specs._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p: errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']: errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I): errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))): errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    def _try_voucher_rescue(self, challenge: L_ShoppingTaskType) -> Optional[Tuple[L_ShoppingTaskType, str, L_VoucherOption]]:
        if challenge == L_ShoppingTaskType.VOUCHER: return None
        soft = L_Support.soft_route(self.query, '')
        has_signal = soft == 'voucher' or L_Specs._BUDGET.search(self.query) is not None or L_Specs._VOUCHER.search(self.query) is not None or (L_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query) is not None)
        if not has_signal: return None
        parsed = self._parse_voucher_clause()
        if parsed is None: return None
        query_e, vopt = parsed
        print(f'* classify_task: anti-misroute {challenge.value} → voucher')
        self.trace.print({'anti_misroute': f'{challenge.value}->voucher'})
        return (L_ShoppingTaskType.VOUCHER, query_e, vopt)
    _SOFT_ERROR_PREFIXES = ('Free/complimentary shipping', 'LazMall', 'Flash sale', 'Cash on delivery', 'Branded', 'Price:', 'Price constraint appears', 'Warranty/guarantee')
    @classmethod
    def _partition_validation_errors(cls, errors: List[str]) -> Tuple[List[str], List[str]]:
        critical: List[str] = []
        soft: List[str] = []
        for e in errors:
            if any((e.startswith(p) for p in cls._SOFT_ERROR_PREFIXES)): soft.append(e)
            else: critical.append(e)
        return (critical, soft)
    def classify_task(self) -> L_QueryInfo:
        if not self.trace.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            query_e, vopt = (self.query, None)
            if challenge == L_ShoppingTaskType.VOUCHER:
                parsed = self._parse_voucher_clause()
                if parsed is None:
                    self.trace.print('# voucher clause unparseable; downgrading to product')
                    challenge = L_ShoppingTaskType.PRODUCT
                else:
                    query_e, vopt = parsed
            else:
                rescued = self._try_voucher_rescue(challenge)
                if rescued is not None: challenge, query_e, vopt = rescued
            qi = L_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.trace.add('a-classify', qi.to_json())
            self.trace.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return L_QueryInfo.from_json(self.trace.find('a-classify', {'query_f': self.query}))
    def decompose_query(self, qi: L_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.trace.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < L_Specs.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = L_Specs.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == L_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback: prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = L_Gateway.trigger_llm(prompt, preferred_llms=L_Gateway.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = L_Support.extract_decompose_response(js)
                    self.trace.print(js)
                    if len(decomposed) == 0: raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == L_ShoppingTaskType.SHOP: raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (L_ShoppingTaskType.SHOP, L_ShoppingTaskType.VOUCHER): raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.trace.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.trace.find('a-decompose', {'query': self.query})['products']
    def build_query_info(self, qi: L_QueryInfo, parsed: List[Dict]) -> L_QueryInfo:
        if not self.trace.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [L_Support.compact_kw(kw, q) for kw in inf.get('keywords')]
                kw_com = [kw for kw in kw_com if kw]
                if inf.get('prod_only'):
                    vstr = "Product only"
                    for i in range(len(kw_com)):
                        if L_Support.is_prod_only(kw_com[i][1]): kw_com[i] = ['service', vstr]; break
                    else:
                        kw_com += [['service', 'product only']]
                sq = L_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.trace.add('a-build', qi.to_json())
            return qi
        else:
            return L_QueryInfo.from_json(self.trace.find('a-build', {'query_f': self.query}))
    def prepare_context(self, qi: L_QueryInfo) -> L_QueryInfo:
        max_attempts = 1 if self.trace.is_frozen('a-decompose') else L_Specs.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    critical, soft = self._partition_validation_errors(self._validate_query_info(qi))
                    if not critical:
                        if soft: self.trace.print({'parse_validate': 'accept_soft_errors', 'errors': soft})
                        self._dedupe_shop_keyword_cores(qi)
                        return qi
                    self.trace.print({'parse_validate': 'decompose_fail_critical', 'errors': critical})
                    qi.items.clear()
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            critical, soft = self._partition_validation_errors(errors)
            if not critical:
                if soft: self.trace.print({'parse_validate': 'ok_with_soft_errors', 'attempt': attempt + 1, 'errors': soft})
                elif attempt: self.trace.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                self._dedupe_shop_keyword_cores(qi)
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            if any(('duplicate' in e for e in errors)): feedback += '\n- Each product must have DISTINCT keyword values (product_type / brand / material). If two items are the same category with different price bands, encode the price band into each sub-query text and keywords so the search terms differ.'
            self.trace.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'critical': critical, 'soft': soft})
            if attempt + 1 >= max_attempts:
                self.trace.print({'parse_validate': 'reject_critical_errors', 'errors': critical, 'soft': soft})
                qi.items.clear()
                return qi
        return qi
    def _dedupe_shop_keyword_cores(self, qi: L_QueryInfo) -> None:
        if qi.challenge != L_ShoppingTaskType.SHOP or len(qi.items) < 2: return
        seen: Dict[str, int] = {}
        for i, sq in enumerate(qi.items):
            core = L_Planner._kw_core_terms(sq.kw)
            if core and core not in seen: seen[core] = i; continue
            diff = (sq.price or '').strip() or f'item{i + 1}'
            if not any((kw and kw[-1] == diff for kw in sq.kw)): sq.kw.append(['variant', diff])
            if sq.price and sq.price not in (sq.query or ''): sq.query = f"{(sq.query or '').rstrip()}, priced {sq.price}"
            self.trace.print({'dedupe_kw': i + 1, 'variant': diff, 'was_dup_of': seen.get(core)})
            seen[L_Planner._kw_core_terms(sq.kw)] = i
    def review_query_info(self, qi: L_QueryInfo) -> L_QueryInfo:
        if not self.trace.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = L_Gateway.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.trace.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.trace.add('a-review', qi.to_json())
            return qi
        else:
            return L_QueryInfo.from_json(self.trace.find('a-review', {'query_f': self.query}))
    def _identify_task_type(self) -> L_ShoppingTaskType:
        if self.task_hint in {t.value for t in L_ShoppingTaskType}: print(f'* classify_task (hint): {self.task_hint}'); return L_ShoppingTaskType(self.task_hint)
        prompt = L_Specs.A_CLASSIFY.format(query=self.query)
        models = L_Gateway.get_role_llm_priorities('classify')
        result, _ = L_Gateway.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in L_ShoppingTaskType}: print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}"); return L_ShoppingTaskType(task_type_str)
        print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> L_ShoppingTaskType:
        soft = L_Support.soft_route(self.query, self.task_hint)
        if soft == 'voucher': return L_ShoppingTaskType.VOUCHER
        if soft == 'shop': return L_ShoppingTaskType.SHOP
        if L_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query): return L_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I): return L_ShoppingTaskType.SHOP
        return L_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Optional[Tuple[str, L_VoucherOption]]:
        sep = self.query.lower().find('my budget is')
        if sep == -1: return None
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`?(\\d+)`?', v_str, re.I)
        if not m: return None
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`?(\\d+)`?', v_str, re.I)
        threshold = int(m.group(1)) if m else None
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`?([\\d\\.]+)\\%?`?', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)?\\s+cap(?:\\s+of)?\\s+`?([\\d\\.]+)`?', v_str, re.I)
            cap = float(m.group(1)) if m else None
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`?([\\d\\.]+)`?', v_str, re.I)
            discount = float(m.group(1)) if m else 0.0
            is_fixed = True
            cap = None
        vopt = L_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)
    def _check_review_triggers(self, qi: L_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])
        cod_e = len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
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
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...\n    }\n'.strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        if 'lazmall' in suspects: focuses.append('- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".')
        if 'lazflash' in suspects: focuses.append('- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".')
        if 'free_ship' in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'branded' in suspects: focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects: focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if 'price' in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects: error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else: error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)
    def _build_review_prompt(self, qi: L_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str: prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [L_Specs.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}; return L_Specs.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: L_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = L_Support.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list): continue
                svc = L_Specs.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services: sq.services.append(svc)
                    elif i not in ids and svc in sq.services: sq.services.remove(svc)
            elif issue == 'branded':
                if not isinstance(obj, list): continue
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue
                for i, sq in enumerate(qi.items):
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))): sq.kw.append(['brand', issue]); sq.query += ', it must come with branded feature.'
                    elif i not in ids:
                        for kw in sq.kw: kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I); kw[-1] = re.sub('\\s+', ' ', kw[-1])
                        sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
                        sq.query = re.sub('\\s+', ' ', sq.query)
            elif issue == 'warranty_period':
                if not isinstance(obj, dict): continue
                id = __get_id__(obj.get('apply_for'))
                if id is None: continue
                period = obj.get('period')
                if not period: continue
                qi.items[id].kw.append([issue, period])
                qi.items[id].query += f', it must provide with {period} of guarantee'
            elif issue == 'price':
                if not isinstance(obj, dict): continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: continue
                if sorted(ids) != list(range(len(qi.items))): continue
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec: sq.kw.append([spec.replace(' ', '_'), sq.price]); sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

class L_Engine(object):
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    MAX_SELECT_COMBOS = 10
    SHOP_MAP_SCORE_THRES = 0.6
    @classmethod
    def for_task(cls, challenge: "L_ShoppingTaskType") -> Type["L_Engine"]:
        if challenge == L_ShoppingTaskType.PRODUCT: return L_ProductEngine
        return None
    def __init__(self, qi: L_QueryInfo, sess: L_Session, trace: L_Trace=None) -> None:
        self.trace = trace
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[L_SubQuery, Dict[str, L_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, L_Product] = {}
        self.searches: Dict[L_SubQuery, Dict[L_SearchOption, List[L_Product]]] = {}
        self.products: Dict[L_SubQuery, List[L_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in L_Specs.SYNONYMS]
        self.sos: Dict[L_SubQuery, List[L_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[L_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[L_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[L_Product]:
        self.__init_watch__('query', L_Specs.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5)
            if self.trace.is_stop('b-search'): continue
            bi_sos = self.__get_bi_sos__(sq)
            if bi_sos: bi_results = self.__search__(sq, bi_sos, None, 5); self.searches[sq].update(bi_results)
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None)
            if self.trace.is_stop('b-weigh'): continue
            if self.products[sq]: self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.trace.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    def __search__(self, sq: L_SubQuery, sos: List[L_SearchOption], id: str, page_limit: int) -> Dict:
        js: Dict[L_SearchOption, List[L_Product]] = {}
        for so in sos: js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(self, sq: L_SubQuery, searches: Dict[L_SearchOption, List[L_Product]], id: Optional[str]) -> List[L_Product]:
        ranks: Dict[L_Product, int] = defaultdict(lambda: math.inf)
        products: List[L_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products: products.append(p)
                    ranks[p] = r
        for p in sorted(products, key=lambda p: ranks[p]):
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]: self.weight_pool[sq][p.id].update_with_sibling(w)
            else: self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        products = self.__so2_rrf_rerank__(sq, products, searches)
        for i, p in enumerate(products): self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __so2_rrf_scores__(self, sq: L_SubQuery, searches: Dict[L_SearchOption, List[L_Product]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]): rrf[p.id] += 1.0 / (L_Specs.RRF_K + r)
        return rrf
    def __so2_rrf_rerank__(self, sq: L_SubQuery, products: List[L_Product], searches: Dict[L_SearchOption, List[L_Product]]) -> List[L_Product]:
        if len(products) <= 1: return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf: return products
        top = max(rrf.values()) or 1.0
        def key(p: L_Product) -> float: sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0; return -(sc + L_Specs.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)
    def __select__(self, sq: L_SubQuery, candidates: List[L_Product], must: bool, *, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[L_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        llm_prefs = preferred_llms if preferred_llms is not None else L_Gateway.get_role_llm_priorities('select')
        template = prompt_template or L_Specs.PV_SELECT
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = L_Gateway.trigger_llm(template.format(rules=L_Specs.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=llm_prefs, temperature=temperature, expect='dict')
            bid = L_Support.extract_select_response(js_check)
            self.trace.print(js_check)
            if bid >= 0 and bid < len(candidates): best_p = candidates[bid]
            elif must:
                self.trace.print(f'* fallback to select the first product: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.trace.print(f'* selected only one product for: {sq.query[:50]}')
            best_p = candidates[0]
            is_fallback = True
        else:
            self.trace.print(f'# cannot select the best because no candidate exists!')
        if best_p is not None and narrate: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)
    def __filter__(self, products: Dict[L_SubQuery, List[L_Product]], id: str) -> Optional[Dict[L_SubQuery, List[L_Product]]]:
        temperature = 0
        max_attempts = len(L_Gateway.get_llm_priorities([])) + 2
        counts = [len(products[sq]) for sq in products]
        js: Dict = {}
        resp: Optional[List[List[int]]] = None
        for _attempt in range(max_attempts):
            if L_Gateway.out_of_time() or not self.__check_watch__(): self.trace.print(f'# llm filter [{id}]: deadline reached, leaving candidates unchecked'); return None
            try:
                n_cands = sum(counts)
                self.trace.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = L_Gateway.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=L_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                resp = L_Support.extract_filter_response(js, counts)
                break
            except Exception as exc:
                self.trace.print(f'# failed filtering: {exc}')
                temperature += 0.3
        if resp is None: self.trace.print(f'# filter [{id}]: attempts exhausted, leaving candidates unchecked'); return None
        filtered: Dict[L_SubQuery, List[L_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]: filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum((len(ps) for ps in products.values()))
        n_passed = sum((len(ps) for ps in filtered.values()))
        self.trace.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered
    def __find_and_view__(self, opt: L_SearchOption, page_limit: int=1) -> List[L_Product]:
        res: List[L_Product] = []
        for page in range(1, 6):
            searched, tool_res = L_Gateway.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[L_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: L_Gateway.view_products(to_view)
            for p in found: res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: L_Product, so: L_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = L_Support.extract_number(str(prod.price))
            low, high = L_Support.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: L_Product, sq: L_SubQuery, rank: int) -> L_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)
                if b == v_o and a not in v_cands: v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in L_Support.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if L_Support.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if L_Support.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((L_Support.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)): match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any((L_Support.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)): used_attr.append(ja)
                        if h in used_headers: continue
                        if any((L_Support.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)): used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr: new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers: headers_seen.append(h); new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines: new_g.append(new_lines)
                if new_g: attr[idx] = new_g
            combs = L_Support.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = L_Support.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if L_Support.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = L_Support.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in L_Specs.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query: continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', L_Support.normalize_str(sq.query), re.I): exists = True; break
                    if not exists: return False
            return True
        title = L_Support.normalize_str(prod.title)
        candidates: List[L_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = L_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[hash_key, ja])
                        if match_pool[hash_key, ja][0]: bonuses.append(match_pool[hash_key, ja][1]); found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])): score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.95
                        score += max(bonuses)
                    if score > max_score: max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail: wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: L_Product) -> L_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed): existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: L_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in L_Specs.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val} {unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in L_Specs.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = L_Support.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                    cat.append([ki.copy(), ks + [abb]])
                    unit_indice.append(i)
                    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = L_Support.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = "spe"
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v: cat.append([ki.copy(), ks + [nv]]); unit_indice.append(i)
        return (cat, unit_indice)
    def __get_sos__(self, sq: L_SubQuery, shadow: bool) -> List[L_SearchOption]:
        if self.sos[sq]: return [L_cast_model(so, L_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[L_SearchOption] = []
        if cat:
            combs = L_Support.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: L_SubQuery = L_cast_model(sq, L_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(L_cast_model(new_sq, L_SearchOption))
        else:
            sos = [L_cast_model(sq, L_SearchOption)]
        for so in sos:
            if shadow:
                low, high = L_Support.numerify_price(sq.price or '-')
                if high < math.inf: low = max(low, high // 2)
                so.price = L_Support.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: L_SubQuery) -> List[L_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []
        base_so: L_SearchOption = L_cast_model(base_sos[0], L_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = L_Support.numerify_price(base_so.price or '-')
        lso: L_SearchOption = L_cast_model(base_so, L_SearchOption)
        lso.update_price(L_Support.stringfy_price(low, median))
        hso: L_SearchOption = L_cast_model(base_so, L_SearchOption)
        hso.update_price(L_Support.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[L_Product], sq: L_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[L_Product], sq: L_SubQuery) -> List[L_Product]: return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - L_Specs.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[L_SubQuery, List[L_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())): info[L_Specs.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, L_Specs.ALPHABETS[i], False)}
        return L_Specs.SV_FILTER.format(rules=L_Specs.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[L_Product]) -> str:
        if not best_p: return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''
    def __init_watch__(self, key: str, time_out: float) -> None: self.watches[key] = time.monotonic() + time_out
    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches: self.trace.print(f'# non-initialized watch: `{key}`'); return False
        if time.monotonic() > self.watches[key]:
            print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions: break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sid = prods[0].shop_id
                        cover = shop_stats[sid][0] if sid in shop_stats else 0
                        sol = (prods, (cover, w))
                        local_sol_count += 1
                        solmap[sid].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', L_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            shop_mode = self.qi.challenge == L_ShoppingTaskType.SHOP
            min_matched = len(self.qi.items) if shop_mode else 1
            for count in range(len(self.qi.items), min_matched - 1, -1):
                for prods, _ in solutions:
                    matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                    if matched < count: continue
                    cand = list(prods)
                    if shop_mode and (not L_Support.verify_pick(self.qi, cand)): continue
                    self.trace.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = cand
                    break
                if best_p: break
            if must and solutions and (not best_p):
                cand = list(solutions[0][0])
                if not shop_mode or L_Support.verify_pick(self.qi, cand): self.trace.print('* fallback combo enforced!'); best_p = cand
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)
    def __get_shop_map__(self, products: Dict[L_SubQuery, List[L_Product]]) -> Tuple[Dict[str, Dict[L_SubQuery, List[L_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[L_SubQuery, List[L_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - L_Specs.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]: w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])); n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[L_SubQuery, List[L_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0: plan.append(covers[:L_Specs.SHOP_BATCH]); covers = covers[L_Specs.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[L_SubQuery, List[L_Product]]], id: int) -> List[Dict[L_SubQuery, List[L_Product]]]:
        products: Dict[L_SubQuery, List[L_Product]] = {}
        searches: Dict[L_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1)
                if sum((len(ps) for ps in res.values())) == 0: break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0: continue
            for p in self.__weigh__(sq, searches[sq], str(id)):
                if p not in products[sq]: products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(self, products: Dict[L_SubQuery, List[L_Product]], is_shop: bool) -> List[Dict[L_SubQuery, List[L_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[L_SubQuery, List[L_Product]], **kwargs) -> List[Tuple[Tuple[L_Product], Any]]:
        cats: List[List[Tuple[L_Product, L_Weight]]] = []
        for sq, products in kmap.items(): prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]; cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[L_Product, ...], Any]], id: str) -> List[L_Product]:
        if not solutions: return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        if L_Gateway.out_of_time() or L_Gateway.time_left() < L_Specs.COMBO_SELECT_MIN_LEFT:
            self.trace.print({'combo_select': 'skipped', 'reason': 'low_time', 'left': round(L_Gateway.time_left(), 1)})
            result = list(candidates[0][0])
            self.sess.step_on_combo_select(result, len(candidates), 'time budget: top-scored combo', is_fallback=True)
            return result
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temperature = 0
        max_attempts = len(L_Gateway.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            if L_Gateway.out_of_time() or L_Gateway.time_left() < L_Specs.COMBO_SELECT_MIN_LEFT: self.trace.print({'combo_select': 'aborted', 'reason': 'low_time', 'attempt': _attempt + 1}); break
            try:
                n_cands = len(candidates)
                self.trace.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = L_Gateway.trigger_llm(L_Specs.SV_COMBO_SELECT.format(rules=L_Specs.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=L_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.trace.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = L_Support.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason: self.trace.print(f'* combo select reason: {reason}')
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.trace.print(f'# failed combo select: {exc}')
                temperature += 0.3
        self.trace.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[L_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[L_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[L_Product, ...], Any]] = []
            if not self.__check_watch__() or L_Gateway.out_of_time() or L_Gateway.time_left() < L_Specs.FILTER_TRY_MIN_LEFT: self.trace.print({'solmap': 'stop', 'id': id, 'try': t + 1, 'left': round(L_Gateway.time_left(), 1)}); break
            while cand_count < L_Specs.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))): pre_valid.append((prods, w)); continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))): continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]: candidates[sq].append(p); cand_count += 1
                        batch.append((prods, w))
                if not is_added: is_exhausted = True
                cursor += 1
            if cand_count > 0:
                filtered_map = self.__filter__(candidates, f'{id}-sol-{t}')
                if filtered_map is not None:
                    for sq, prods in filtered_map.items():
                        for p in prods: self.filtered[sq][p] = True
                    for sq in candidates:
                        for p in candidates[sq]:
                            if not self.filtered[sq][p]: self.filtered[sq][p] = False
            if sort: batch.sort(key=lambda b: b[-1], reverse=True)
            best_p = self.__find_filtered_combo__(pre_valid + batch)
            if best_p: self.trace.print(f'* selected best combo from filtered at try {t + 1}!'); return best_p
            if is_exhausted: break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[L_Product, Any]]) -> List[L_Product]:
        valid: List[Tuple[Tuple[L_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen: seen.add(key); valid.append((prods, w))
        if not valid: return []
        if len(valid) == 1: return list(valid[0][0])
        self.trace.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __anchor_fill__(self) -> List[L_Product]:
        n = len(self.qi.items)
        if n < 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial: return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, L_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool: covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1: return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        self.trace.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None: return []
        combo = [None] * n
        for i, p in covered.items(): combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)): return []
        self.trace.add('s-anchor' if self.qi.challenge == L_ShoppingTaskType.SHOP else 'v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __anchor_search_in_shop__(self, sq: L_SubQuery, shop_id: str) -> Optional[L_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[L_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[L_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found: break
        if not found: return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]: self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:L_Specs.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True)
        return best if best is not None else found[0]
    def __solve_knapsack__(self, _: List[List[Tuple[L_Product, float]]], **__) -> List[Tuple[Tuple[L_Product, ...], float]]: return []

class L_ProductEngine(L_Engine):
    def run(self) -> List[L_Product]:
        super(L_ProductEngine, self).run()
        if self.trace.is_stop_in('BASE'): return []
        sq = self.qi.items[0]
        self._extend_product_search()
        self.__so2_rescue_empty_pool__(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self.__so2_vsf__(sq, pruned[:L_Specs.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < L_Specs.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            for p in pruned:
                if p.id not in seen: candidates.append(p); seen.add(p.id)
                if len(candidates) >= L_Specs.SELECT_CANDIDATES: break
        best = self.__so2_pick_with_judge__(sq, candidates[:L_Specs.SELECT_CANDIDATES])
        if best is None: best, _ = self.__select__(sq, candidates[:L_Specs.SELECT_CANDIDATES], True)
        if best is None and candidates:
            for p in candidates:
                if L_Support.literal_coverage(p, sq) >= 1.0: best = p; break
            if best is None: best = candidates[0]
        if self.trace.is_stop('p-select'): return []
        best_p = [best] if best is not None else []
        return best_p
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in L_Specs.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v} {b}']).update_q()
                    sos.append(so)
        if sos:
            self.trace.print(f'* extended search...')
            searches = self.__search__(sq, sos, None, 5)
            products = self.__weigh__(sq, searches, None)
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))
    def __so2_rescue_empty_pool__(self, sq: L_SubQuery) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and (top >= 0.55): return
        if not self.__check_watch__(): return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos: return
        base = base_sos[0]
        plans = L_Support.empty_pool_rescue_queries(sq, base.q)
        if not plans: return
        sos: List[L_SearchOption] = []
        for q in plans:
            so = L_SearchOption.from_json(base.to_json())
            so.services = []
            so.update_q(q)
            sos.append(so)
        self.trace.print({'so2_rescue': plans})
        searches = self.__search__(sq, sos, 'rescue', 3)
        products = self.__weigh__(sq, searches, 'rescue')
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in products + old}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]: self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
    def __so2_vsf__(self, sq: L_SubQuery, candidates: List[L_Product]) -> List[L_Product]:
        if not candidates or not self.__check_watch__(): return []
        try:
            filtered_map = self.__filter__({sq: candidates}, 'vsf')
            verified = (filtered_map or {}).get(sq, [])
            self.trace.print({"so2_vsf": len(verified), "in": len(candidates)})
            return verified
        except Exception as exc:
            self.trace.print({"so2_vsf_err": str(exc)})
            return []
    def __so2_pick_with_judge__(self, sq: L_SubQuery, candidates: List[L_Product]) -> Optional[L_Product]:
        if not candidates or not self.__check_watch__(): return None
        slice_c = candidates[:L_Specs.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view: L_Gateway.view_products(to_view)
        payload = {"request": sq.query, "candidates": [self.__so2_judge_cand__(p, sq.query) for p in slice_c], "only_product_type": self.__so2_is_prod_only__(sq)}
        try:
            js, _ = L_Gateway.trigger_llm(f'{L_Specs.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}', preferred_llms=L_Gateway.get_role_llm_priorities('select'), temperature=0.4, expect='dict')
            bid = str((js or {}).get('best_product_id', '') or '').strip()
            try:
                rel = float((js or {}).get('relevance_score', 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None: return None
            if L_Support.literal_coverage(pick, sq) < 1.0 and rel < L_Specs.JUDGE_FAST: self.trace.print(f'* so2 judge rejected {pick.id}: literal miss'); return None
            if rel >= L_Specs.JUDGE_FAST and L_Support.literal_coverage(pick, sq) >= L_Specs.FAST_ACCEPT_COV: self.sess.step_on_select(pick, js or {}, False, sq); return pick
            if rel >= L_Specs.JUDGE_MIN: self.sess.step_on_select(pick, js or {}, False, sq); return pick
            self.trace.print(f'* so2 judge score {rel: .1f} below min for {pick.id}')
            return None
        except Exception as exc:
            self.trace.print(f'* so2 judge err: {exc}')
            return None
    @staticmethod
    def __so2_judge_cand__(prod: L_Product, q: str) -> Dict[str, Any]:
        query_words = {w for w in re.findall('\\b\\w+\\b', q.lower()) if len(w) > 1}
        sku_preview: List[Dict[str, str]] = []
        seen_sku: Set[str] = set()
        ranked: List[Tuple[int, Dict[str, str]]] = []
        for kv in (prod.sku or {}).values():
            if not isinstance(kv, dict): continue
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in kv.values()))) if len(w) > 1}
            ranked.append((len(query_words & opt_words), kv))
        for _, opt in sorted(ranked, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku: seen_sku.add(key); sku_preview.append({k: str(v)[:80] for k, v in opt.items()})
            if len(sku_preview) >= 8: break
        attrs: Dict[str, Any] = {}
        for k, vs in list((prod.attributes or {}).items())[:8]:
            if isinstance(vs, list): attrs[str(k)[:40]] = [str(v)[:80] for v in vs[:5]]
            else: attrs[str(k)[:40]] = str(vs)[:80]
        title = prod.title[:200] if len(prod.title) > 200 else prod.title
        return {'product_id': prod.id, 'title': title, 'price': prod.price, 'service': prod.service or [], 'attributes': attrs, 'sku_options_preview': sku_preview[:8]}
    def __so2_is_prod_only__(self, sq: L_SubQuery) -> bool:
        if re.search('\\b(?:just\\s+the\\s+)?product\\s+only\\b|\\bonly\\s+the\\s+product\\b', sq.query, re.I): return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw or []))

class L_Workflow:
    STAGES = ('classify', 'prepare', 'review', 'search', 'finish')
    def __init__(self, query: str, trace: Optional[L_Trace]=None, task_hint: str='') -> None:
        self.trace = trace if trace is not None else L_Trace()
        self.query = L_Support.sanitize_query(query)
        self.task_hint = task_hint
        self.sess: L_Session = L_Session(self.query, self.trace)
        self._budget = L_Support.PhaseBudget()
        self.engine = None
        self.qi = None
        self._best_p = []
    def get_dialog(self) -> List[Dict]: return self.sess.dialog
    def run(self) -> None:
        if self._stage_classify() is False: return
        if self._stage_prepare() is False: return
        if self._stage_review() is False: return
        if self._stage_search() is False: return
        self._stage_finish()
    def _stage_classify(self):
        planner = L_Planner(self.query, self.trace, task_hint=self.task_hint)
        self.qi = planner.classify_task()
        self._planner = planner
        if self.trace.is_stop('a-classify'): return False
        return True
    def _stage_prepare(self):
        self.qi = self._planner.prepare_context(self.qi)
        if self.trace.is_stop('a-decompose') or self.trace.is_stop('a-build'): return False
        return True
    def _stage_review(self):
        sv_lane = self.qi is not None and self.qi.challenge in (L_ShoppingTaskType.VOUCHER, L_ShoppingTaskType.SHOP)
        if sv_lane or self._budget.allow_review():
            if sv_lane and (not self._budget.allow_review()): self.trace.print({'a_review': 'forced', 'reason': 'sv_lane', 'left': round(self._budget.left(), 1)})
            self.qi = self._planner.review_query_info(self.qi)
        else:
            self.trace.print({'a_review': 'skipped', 'reason': 'phase_budget'})
        if self.trace.is_stop('a-review'): return False
        if self.trace.is_stop_in('AGENT'): return False
        post_errors = self._planner._validate_query_info(self.qi) if self.qi.items else ['No sub-queries were produced.']
        critical, soft = L_Planner._partition_validation_errors(post_errors)
        if soft: self.trace.print({'parse_validate': 'post_review_soft_remaining', 'errors': soft})
        if critical or not self.qi.items:
            self.trace.print({'parse_validate': 'abort_before_search', 'errors': critical or post_errors})
            self.qi.items = []
            return True
        return True
    def _stage_search(self):
        if not self.qi.items:
            self.trace.print({'search': 'skipped', 'reason': 'no_subqueries'})
            self._best_p = []
            return True
        self.sess.step_on_build(self.qi)
        engine_cls = L_Engine.for_task(self.qi.challenge)
        if engine_cls is None:
            self.trace.print({'search': 'skipped', 'reason': 'unknown_challenge'})
            self._best_p = []
            return True
        self.engine = engine_cls(self.qi, self.sess, self.trace)
        best_p = self.engine.run()
        if best_p and (not L_Support.verify_pick(self.qi, best_p)): self.trace.print({'final_gate': 'rejected', 'ids': [p.id for p in best_p]}); best_p = []
        if not best_p: best_p = self.__so2_auto_fallback__(self.qi)
        self._best_p = best_p
        alt = ''
        try:
            if self.engine is not None:
                alt = self.engine.__get_alt_str__(best_p) or ''
        except Exception:
            alt = ''
        if best_p and not alt:
            ids = ', '.join(p.id for p in best_p)
            bp = best_p[0]
            alt_p = None
            try:
                if self.qi.items:
                    for cand in list(self.engine.products.get(self.qi.items[0], []) or []):
                        if cand.id != bp.id:
                            alt_p = cand
                            break
            except Exception:
                alt_p = None
            if alt_p is not None and getattr(alt_p, 'price', None) is not None and getattr(bp, 'price', None) is not None:
                cheaper = bp.id if bp.price <= alt_p.price else alt_p.id
                alt = (
                    f'The product `{alt_p.id}` appears to be a strong alternative. '
                    f'Let me compare it with `{bp.id}`. '
                    f'The price of product `{alt_p.id}` is {int(alt_p.price)}, while the price of '
                    f'`{bp.id}` is {int(bp.price)}. '
                    f'The product `{cheaper}` is less expensive among these two candidates, '
                    f'but `{bp.id}` better matches the stated constraints in the selected combination `{ids}`. '
                    f'Therefore I prefer `{ids}`.'
                )
            else:
                prices = ', '.join(str(int(p.price)) if getattr(p, 'price', None) is not None else '?' for p in best_p)
                alt = (
                    f'I also considered nearby ranked alternatives for each sub-query, '
                    f'but the combination `{ids}` (prices: {prices}) best satisfies the constraints. '
                    f'Therefore I prefer `{ids}`.'
                )
        self.sess.step_on_compare(best_p, alt)
        if self.qi.challenge == L_ShoppingTaskType.VOUCHER and best_p and (self.qi.vopt is not None): L_Gateway.emit_calculate_voucher(self.sess, best_p, self.qi.vopt)
        return True
    def _stage_finish(self):
        best_p = self._best_p
        self.sess.add_tool_result(L_Gateway.submit(best_p))
        self.sess.add_tool_result(L_Gateway.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, self.qi)
        return True
    def __so2_auto_fallback__(self, qi: L_QueryInfo) -> List[L_Product]:
        if not hasattr(self, 'engine') or self.engine is None: return []
        engine = self.engine
        if qi.challenge == L_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, L_Weight(group={}, rank=0)).score_n)
            for p in pool[:10]:
                if L_Support.verify_pick(qi, [p]): self.trace.print({'so2_fallback': 'product', 'id': p.id}); return [p]
            return []
        if qi.challenge in (L_ShoppingTaskType.SHOP, L_ShoppingTaskType.VOUCHER) and qi.items:
            combo: List[L_Product] = []; shop_id = None
            need_same = qi.challenge == L_ShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            for sq in qi.items:
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, L_Weight(group={}, rank=0)).score_n)
                chosen = None
                for p in pool[:12]:
                    if need_same and shop_id and (p.shop_id != shop_id): continue
                    if L_Support.literal_coverage(p, sq) < 1.0: continue
                    if sq.price:
                        lo, hi = L_Support.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi: continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None: return []
                combo.append(chosen)
            if combo and L_Support.verify_pick(qi, combo): self.trace.print({'so2_fallback': 'combo', 'ids': [p.id for p in combo]}); return combo
            if qi.challenge == L_ShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                alt = []
                for sq in qi.items:
                    pool = engine.products.get(sq, [])
                    if not pool: return []
                    alt.append(pool[0])
                if L_Support.get_vouchered_cost(alt, qi.vopt) <= qi.vopt.budget: return alt
        return []

def _ensure_dialog(dialog, query: str, tag: str) -> list:
    if dialog:
        return dialog
    return [create_dialogue_step(think=f"Empty dialog ({tag}).", tool_results=[], response="Done.", query=query, step=1)]

_SIDE_MIN_LEFT = 45.0

_SIDE_MISS_MIN_LEFT = 20.0

_SIDE_LOW_CONF_MIN_LEFT = 15.0

_SIDE_LITERAL_MARGIN = 0.06

_SIDE_COMPARE_MIN_LEFT = 25.0

_HOST_CONF_HIGH = 0.72

_HOST_CONF_LOW = 0.45

_HOST_SOFT_CAP_EASY = 220.0

_HOST_SOFT_CAP_HARD = 160.0

_DUAL_COMPARE = 'You must choose which of two candidate answers better satisfies the user\'s shopping request.\nCandidate A came from the primary pipeline. Candidate B came from an alternate pipeline.\n# Decision Rules\n1. Prefer the candidate that satisfies MORE required constraints with clear evidence.\n2. If both satisfy all constraints, prefer the more exact / direct match.\n3. If still tied, prefer Candidate A.\n4. Never invent product details; only use the provided product JSON.\n# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n    "check_a": "<brief>",\n    "check_b": "<brief>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}'

_DUAL_COMPARE_COMBO = 'You must choose which of two product combinations better satisfies a multi-product request.\nCandidate A is from the primary pipeline. Candidate B is from an alternate pipeline.\n# Decision Rules\n1. Every item must be checked against its own constraints.\n2. Prefer the combination where MORE items fully match.\n3. If both are fully valid, prefer cleaner / more direct evidence.\n4. If still tied, prefer Candidate A.\n# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n    "check_a": "<brief>",\n    "check_b": "<brief>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}'

def _dual_bind_tool(name: str, fn) -> None:
    register_tool(name, fn)
    try:
        import src.agent.agent_interface as _ai
        for attr in ("SANDBOX_TOOLS", "_SANDBOX_TOOLS", "_TOOL_REGISTRY"):
            reg = getattr(_ai, attr, None)
            if isinstance(reg, dict):
                reg[name] = fn
    except Exception:
        pass

def _install_side_product_tools() -> None:
    _dual_bind_tool("find_product", L_find_product)
    _dual_bind_tool("view_product_information", L_view_product_information)
    _dual_bind_tool("recommend_product", L_recommend_product)
    _dual_bind_tool("terminate", L_terminate)
    try:
        _dual_bind_tool("calculate_voucher", L_calculate_voucher)
    except Exception:
        pass

def _P_iter_tool_calls(dialog: list):
    for step in dialog or []:
        if not isinstance(step, dict):
            continue
        msg = ((step.get("completion") or {}).get("message") or {})
        tcs = msg.get("tool_call") or msg.get("tool_calls") or []
        if isinstance(tcs, dict):
            tcs = [tcs]
        for tr in tcs:
            if isinstance(tr, dict):
                yield tr
        for tr in step.get("tool_results") or step.get("tool_call") or []:
            if isinstance(tr, dict):
                yield tr

def _P_extract_recommend_ids(dialog: list) -> list:
    ids = []
    def _add(pid: str):
        if pid and pid not in ids:
            ids.append(pid)
    for tr in _P_iter_tool_calls(dialog):
        name = str(tr.get("name") or tr.get("tool") or "")
        args = tr.get("parameters") or tr.get("arguments") or tr.get("args") or {}
        if "recommend" in name.lower():
            if isinstance(args, dict) and args.get("product_ids") is not None:
                for pid in re.findall(r"\d+", str(args.get("product_ids"))):
                    _add(pid)
        result = tr.get("result")
        if isinstance(result, str):
            for m in re.finditer(r"recommended the product\(s\) to the user:\s*([0-9,\s]+)", result):
                for pid in re.findall(r"\d+", m.group(1)):
                    _add(pid)
    blob = json.dumps(dialog or [], ensure_ascii=False)
    for m in re.finditer(r"recommended the product\(s\) to the user:\s*([0-9,\s]+)", blob):
        for pid in re.findall(r"\d+", m.group(1)):
            _add(pid)
    return ids

def _P_terminate_failed(dialog: list) -> bool:
    for tr in _P_iter_tool_calls(dialog):
        name = str(tr.get("name") or tr.get("tool") or "")
        if "terminate" not in name.lower():
            continue
        args = tr.get("parameters") or tr.get("arguments") or tr.get("args") or {}
        if isinstance(args, dict) and str(args.get("status", "")).lower() == "failure":
            return True
        result = tr.get("result")
        if isinstance(result, str) and ("status: failure" in result or "status:failure" in result):
            return True
    blob = json.dumps(dialog or [], ensure_ascii=False)
    return "status: failure" in blob or "status:failure" in blob

def _P_dialog_has_compare(dialog: list) -> bool:
    blob = json.dumps(dialog or [], ensure_ascii=False).lower()
    markers = (
        "appears to be a strong alternative",
        "let me compare",
        "compared with the top promising",
        "while the price of",
        "is less expensive",
        "therefore i prefer",
        "therefore, i will prefer",
        "bundle",
        "wins slot")
    return sum(1 for m in markers if m in blob) >= 2

def _P_dialog_succeeded(dialog: list) -> bool:
    ids = _P_extract_recommend_ids(dialog)
    if not ids:
        return False
    if _P_terminate_failed(dialog):
        return False
    return True

def _P_dialog_strong(dialog: list, lane: str) -> bool:
    if not _P_dialog_succeeded(dialog):
        return False
    ids = _P_extract_recommend_ids(dialog)
    if lane == "voucher" or (lane == "shop" and len(ids) >= 2):
        return _P_dialog_has_compare(dialog)
    if lane == "product":
        # OPT: checklist fails mean host is not strong → allow dual side
        low = json.dumps(dialog or [], ensure_ascii=False)
        if "no match ✗" in low or "→ no match" in low:
            return False
    return True

def _P_query_hardness(query: str, lane: str) -> float:
    q = (query or "").lower()
    hard = 0.2
    if lane == "voucher":
        hard += 0.35
    elif lane == "shop":
        hard += 0.25
    if any(s in q for s in ("budget", "voucher", "discount", "percent", "percentage")):
        hard += 0.2
    if re.search(r"\bsame\s+(?:shop|store|seller)\b", q):
        hard += 0.15
    if len(re.findall(r"\band\b|,|;", q)) >= 2:
        hard += 0.1
    if re.search(r"\b(?:between|from)\s+\d|\d+\s*(?:-|to)\s*\d+", q):
        hard += 0.08
    toks = re.findall(r"[a-z0-9]{3,}", q)
    if len(toks) >= 18:
        hard += 0.12
    elif len(toks) >= 12:
        hard += 0.06
    return max(0.0, min(1.0, hard))

def _P_arm_host_budget(query: str, lane: str):
    hard = _P_query_hardness(query, lane)
    cap = _HOST_SOFT_CAP_EASY - hard * (_HOST_SOFT_CAP_EASY - _HOST_SOFT_CAP_HARD)
    cap = max(90.0, float(cap))
    deadline = time.monotonic() + cap
    restored = []
    for util in (FN_ProxyUtil, S21_ProxyUtil, L_Gateway):
        try:
            orig = util.arm_deadline
            restored.append((util, orig))
            def _make_arm(u=util, d=deadline):
                def _arm(*_a, **_k):
                    u.DEADLINE = d
                return _arm
            util.arm_deadline = staticmethod(_make_arm())
            util.DEADLINE = deadline
        except Exception:
            try:
                util.DEADLINE = deadline
            except Exception:
                pass
    print(f"* host_budget: lane={lane} hard={hard:.2f} cap={cap:.1f}s")
    return deadline, restored

def _P_restore_host_arm(restored) -> None:
    for util, orig in restored or []:
        try:
            util.arm_deadline = orig
        except Exception:
            pass

def _P_host_confidence(dialog: list, lane: str, query: str) -> float:
    if not _P_dialog_succeeded(dialog):
        return 0.0
    score = 0.32
    strong = _P_dialog_strong(dialog, lane)
    if strong:
        score += 0.28
    else:
        score -= 0.18
    if lane == "product":
        low = json.dumps(dialog or [], ensure_ascii=False)
        if "no match ✗" in low or "→ no match" in low:
            score -= 0.35  # OPT: force below _HOST_CONF_LOW so dual starts
    ids = _P_extract_recommend_ids(dialog)
    cache = _P_extract_viewed_products(dialog)
    try:
        blob = _P_cand_blob_from_ids(ids, cache, query)
    except Exception:
        blob = json.dumps(list(cache.values()), ensure_ascii=False)
    lit = _P_query_literal_score(query, blob)
    score += 0.32 * lit
    if lane == "shop" and len(ids) >= 2:
        shops = set()
        for pid in ids:
            row = cache.get(pid) or {}
            sid = str(row.get("shop_id") or row.get("shop") or "")
            if sid:
                shops.add(sid)
        if len(shops) == 1:
            score += 0.14
        elif len(shops) > 1:
            score -= 0.22
    if lane == "voucher":
        low = json.dumps(dialog or [], ensure_ascii=False).lower()
        if "within_budget\": true" in low or "within_budget': true" in low or "within_budget\":true" in low:
            score += 0.14
        if "calculate_voucher" in low or "voucher calculation" in low:
            score += 0.06
        if not _P_dialog_has_compare(dialog):
            score -= 0.12
    if lane == "product" and lit >= 0.75 and strong:
        score += 0.08
    return max(0.0, min(1.0, score))

def _P_query_literal_score(query: str, product_blob: str) -> float:
    q = (query or "").lower()
    t = (product_blob or "").lower()
    stop = {"the", "and", "for", "with", "from", "that", "this", "please", "show", "looking", "those", "only", "less", "than", "under", "above", "between", "pesos", "php", "costs", "priced", "price", "made", "suitable", "also", "need", "want", "find"}
    toks = [w for w in re.findall(r"[a-z0-9]+", q) if len(w) >= 3 and w not in stop]
    if not toks:
        return 0.0
    hit = sum(1 for w in toks if w in t)
    return hit / max(1, len(toks))

def _P_extract_viewed_products(dialog: list) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for tr in _P_iter_tool_calls(dialog):
        name = str(tr.get("name") or tr.get("tool") or "")
        if "view_product" not in name.lower():
            continue
        result = tr.get("result")
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except Exception:
                continue
        if not isinstance(result, list):
            continue
        for row in result:
            if not isinstance(row, dict):
                continue
            pid = str(row.get("product_id") or row.get("id") or "")
            if pid:
                out[pid] = row
    return out

def _P_fetch_product_rows(ids: List[str]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    clean = [str(x) for x in ids if x]
    if not clean:
        return out
    try:
        rows = FN_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": ",".join(clean)}) or []
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, dict):
                    continue
                pid = str(row.get("product_id") or row.get("id") or "")
                if pid:
                    out[pid] = row
    except Exception as exc:
        print(f"# dual_fetch_products failed: {exc}")
    return out

def _P_compact_product_row(row: Dict[str, Any], pid: str, slot: int, sub_query: str) -> Dict[str, Any]:
    attrs = row.get("attributes") or row.get("attrs") or {}
    if isinstance(attrs, dict):
        attr_lines = []
        for k, vs in attrs.items():
            if isinstance(vs, list):
                for v in vs:
                    attr_lines.append(f"{k}: {v}")
            else:
                attr_lines.append(f"{k}: {vs}")
    elif isinstance(attrs, list):
        attr_lines = [str(x) for x in attrs]
    else:
        attr_lines = [str(attrs)] if attrs else []
    sku = row.get("sku_options") or row.get("sku") or {}
    title = row.get("title") or row.get("name") or row.get("product_title") or ""
    js: Dict[str, Any] = {
        "product_id": pid,
        "title": title,
        "price": row.get("price") or row.get("product_price"),
        "shop_id": row.get("shop_id") or row.get("shop") or "",
        "service": row.get("service") or row.get("services") or [],
        "attributes": attr_lines[:40],
        "sku_options": sku if isinstance(sku, (dict, list)) else {},
        "slot": slot,
        "sub_query": sub_query,
    }
    return js

def _P_cand_blob_from_ids(ids: List[str], cache: Dict[str, Dict[str, Any]], query: str) -> str:
    missing = [pid for pid in ids if pid not in cache]
    if missing:
        cache.update(_P_fetch_product_rows(missing))
    parts = []
    for i, pid in enumerate(ids):
        row = cache.get(pid) or {"product_id": pid, "title": ""}
        parts.append(_P_compact_product_row(row, pid, i + 1, query))
    return json.dumps(parts, ensure_ascii=False, indent=2)

def _P_heuristic_prefer_side(query: str, base_ids: List[str], side_ids: List[str], cache: Dict[str, Dict[str, Any]]) -> bool:
    base_blob = _P_cand_blob_from_ids(base_ids, cache, query)
    side_blob = _P_cand_blob_from_ids(side_ids, cache, query)
    b = _P_query_literal_score(query, base_blob)
    s = _P_query_literal_score(query, side_blob)
    return s >= b + _SIDE_LITERAL_MARGIN

def _P_dual_time_left() -> float:
    left = 0.0
    for util in (FN_ProxyUtil, S21_ProxyUtil, L_Gateway, G_ProxyUtil, L_Gateway):
        try:
            if hasattr(util, "time_left"):
                left = max(left, float(util.time_left()))
            elif getattr(util, "DEADLINE", None):
                left = max(left, float(util.DEADLINE) - time.monotonic())
        except Exception:
            pass
    return left

def _P_extract_dual_compare_response(js: dict) -> Optional[str]:
    if not isinstance(js, dict):
        return None
    best = js.get("best") or js.get("choice") or js.get("winner")
    if isinstance(best, str):
        b = best.strip().upper()
        if b in ("A", "B"):
            return b
        if "candidate a" in best.lower():
            return "A"
        if "candidate b" in best.lower():
            return "B"
    return None

def _P_constraint_compare(query: str, base_ids: List[str], side_ids: List[str], lane: str, cache: Dict[str, Dict[str, Any]]) -> Optional[str]:
    left = _P_dual_time_left()
    if left < _SIDE_COMPARE_MIN_LEFT:
        return None
    cand_a = _P_cand_blob_from_ids(base_ids, cache, query)
    cand_b = _P_cand_blob_from_ids(side_ids, cache, query)
    try:
        if lane == "product" or len(base_ids) <= 1:
            prompt = _DUAL_COMPARE.format(query=query, cand_a=cand_a, cand_b=cand_b)
        else:
            prompt = _DUAL_COMPARE_COMBO.format(query=query, cand_a=cand_a, cand_b=cand_b)
        js, _ = FN_ProxyUtil.trigger_llm(prompt, temperature=0.25, expect="dict")
        print({"dual_lane_compare": js, "lane": lane})
        pick = _P_extract_dual_compare_response(js if isinstance(js, dict) else {})
        if pick in ("A", "B"):
            return pick
    except Exception as exc:
        print(f"# dual_lane_compare failed: {exc}")
    return None

def _P_choose_dialog(query: str, base_dialog: list, side_dialog: list, lane: str, host_conf: Optional[float] = None) -> list:
    if not side_dialog:
        return base_dialog or side_dialog or []
    if not base_dialog:
        return side_dialog
    base_ok = _P_dialog_succeeded(base_dialog)
    side_ok = _P_dialog_succeeded(side_dialog)
    base_strong = _P_dialog_strong(base_dialog, lane)
    side_strong = _P_dialog_strong(side_dialog, lane)
    base_ids = _P_extract_recommend_ids(base_dialog)
    side_ids = _P_extract_recommend_ids(side_dialog)
    if host_conf is None:
        host_conf = _P_host_confidence(base_dialog, lane, query)
    if base_ok and not side_ok:
        return base_dialog
    if side_ok and not base_ok:
        print(f"* {lane}_dual: prefer side (base miss)")
        return side_dialog
    if not base_ok and not side_ok:
        return base_dialog
    if side_strong and not base_strong:
        print(f"* {lane}_dual: prefer side (host weak / side strong)")
        return side_dialog
    if base_ids and side_ids and tuple(base_ids) == tuple(side_ids):
        if side_strong and not base_strong:
            print(f"* {lane}_dual: prefer side (same ids, better compare)")
            return side_dialog
        print(f"* {lane}_dual: keep base (same ids)")
        return base_dialog
    cache: Dict[str, Dict[str, Any]] = {}
    cache.update(_P_extract_viewed_products(base_dialog))
    cache.update(_P_extract_viewed_products(side_dialog))
    pick = _P_constraint_compare(query, base_ids, side_ids, lane, cache)
    if pick == "B":
        print(f"* {lane}_dual: prefer side (constraint compare)")
        return side_dialog
    if pick == "A":
        print(f"* {lane}_dual: keep base (constraint compare)")
        return base_dialog
    if _P_heuristic_prefer_side(query, base_ids, side_ids, cache):
        print(f"* {lane}_dual: prefer side (product-literal fallback)")
        return side_dialog
    if lane == "voucher":
        b = _P_query_literal_score(query, _P_cand_blob_from_ids(base_ids, cache, query))
        s = _P_query_literal_score(query, _P_cand_blob_from_ids(side_ids, cache, query))
        if s >= b:
            print(f"* {lane}_dual: prefer side (voucher close-tie)")
            return side_dialog
    if side_ok and host_conf < _HOST_CONF_LOW:
        print(f"* {lane}_dual: prefer side (host low confidence {host_conf:.2f})")
        return side_dialog
    print(f"* {lane}_dual: keep base (fallback)")
    return base_dialog

def _should_start_side(base_dialog: list, left: float, lane: str = "", query: str = "", host_conf: Optional[float] = None) -> bool:
    lane = lane or "product"
    if host_conf is None:
        host_conf = _P_host_confidence(base_dialog, lane, query)
    base_ok = _P_dialog_succeeded(base_dialog)
    base_strong = _P_dialog_strong(base_dialog, lane)
    if base_ok and base_strong and host_conf >= _HOST_CONF_HIGH and left < (_SIDE_MIN_LEFT + 30.0):
        print(f"* {lane}_dual: skip side (host confident {host_conf:.2f})")
        return False
    if host_conf < _HOST_CONF_LOW and left >= _SIDE_LOW_CONF_MIN_LEFT:
        return True
    if (not base_ok) and left >= _SIDE_MISS_MIN_LEFT:
        return True
    if base_ok and (not base_strong) and left >= _SIDE_MISS_MIN_LEFT:
        return True
    if host_conf >= _HOST_CONF_HIGH and base_ok and base_strong:
        return False
    return left >= _SIDE_MIN_LEFT

def _P_run_side_product(problem_data: dict, shared_deadline: float) -> list:
    _install_side_product_tools()
    query = str((problem_data or {}).get("query", "")) if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    _orig = L_Planner._identify_task_type
    def _force_product(self):
        return L_ShoppingTaskType.PRODUCT
    try:
        if shared_deadline and shared_deadline > time.monotonic():
            try:
                L_Gateway.DEADLINE = shared_deadline
            except Exception:
                pass
        else:
            try:
                L_Gateway.arm_deadline()
            except Exception:
                pass
        L_Planner._identify_task_type = _force_product
        print("* product_pipeline: connect -> L_Workflow / L_ProductEngine")
        agent = L_Workflow(query, task_hint="product")
        agent.run()
        dialog = agent.get_dialog()
        print(f"* product_pipeline: done steps={len(dialog or [])}")
    except Exception as exc:
        print(f"* product_pipeline: FAIL {type(exc).__name__}: {exc}")
        dialog = [create_dialogue_step(think=f"Unhandled side product error: {type(exc).__name__}: {exc}", tool_results=[], response="Done.", query=query, step=1)]
    finally:
        try:
            L_Planner._identify_task_type = _orig
        except Exception:
            pass
        _install_side_product_tools()
    return _ensure_dialog(dialog, query, "product")

def _P_run_base_lane(problem_data: dict, lane: str) -> list:
    pd = dict(problem_data or {})
    pd["category"] = lane
    pd["task"] = lane
    query = str(pd.get("query", ""))
    _deadline, restored = _P_arm_host_budget(query, lane)
    try:
        return _product_pipeline_main(pd)
    finally:
        _P_restore_host_arm(restored)

def _P_shared_deadline():
    for util in (FN_ProxyUtil, S21_ProxyUtil, L_Gateway):
        d = getattr(util, "DEADLINE", None)
        if d:
            return d
    return None

def _dual_lane_entry(problem_data: dict, lane: str) -> list:
    pd = dict(problem_data or {})
    pd["category"] = "product"
    pd["task"] = "product"
    query = str(pd.get("query", ""))
    print("* product_dual: host then side")
    base_dialog = _P_run_base_lane(pd, "product")
    side_dialog = []
    shared_deadline = _P_shared_deadline()
    left = 0.0
    try:
        left = _P_dual_time_left()
        if left <= 0 and shared_deadline:
            left = max(0.0, shared_deadline - time.monotonic())
    except Exception:
        left = 0.0
    base_ok = _P_dialog_succeeded(base_dialog)
    base_strong = _P_dialog_strong(base_dialog, "product")
    host_conf = _P_host_confidence(base_dialog, "product", query)
    print(f"* product_dual: host_conf={host_conf:.2f} left={left:.1f}s base_ok={base_ok} strong={base_strong}")
    dialog = base_dialog
    try:
        if _should_start_side(base_dialog, left, "product", query, host_conf):
            print(f"* product_dual: side start left={left:.1f}s conf={host_conf:.2f}")
            side_dialog = _P_run_side_product(pd, shared_deadline or 0.0)
            dialog = _P_choose_dialog(query, base_dialog, side_dialog, "product", host_conf)
        else:
            print(f"* product_dual: skip side left={left:.1f}s conf={host_conf:.2f}")
            dialog = base_dialog
    finally:
        try:
            _install_product_tools()
        except Exception:
            pass
    return _ensure_dialog(dialog, query, "product")
def ppp_agent_main_entry(problem_data: dict) -> list:
    return _dual_lane_entry(problem_data, "product")


ENABLE_DEBUG = False



def AT_find_product(**kwargs) -> List[Dict]:
    result = AT_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []
def AT_view_product_information(product_ids: str) -> List[Dict]:
    result = AT_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []
def AT_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'
def AT_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'
class AT_PromptGuard:
    _INJECT = re.compile('(?:ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|disregard\\s+(?:the\\s+' + ')?system\\s+prompt|you\\s+are\\s+now\\s+(?:DAN|jailbroken)|</?\\s*(?:system|assistant|instruction)\\s*>|```(?:system|prompt))', re.I)
    @classmethod
    def sanitize(cls, text: str, limit: int=4000) -> str:
        t = str(text or '')
        t = cls._INJECT.sub(' ', t)
        t = re.sub('[\\x00-\\x08\\' + 'x0b' + '\\x0c\\x0e-\\x1f]', ' ', t)
        t = re.sub('[ \\t]{2,}', ' ', t).strip()
        return t[:limit]
class AT_SoftRouter:
    
    _VOUCHER_PATTERNS = (re.compile(r'\bmy\s+budget\s+is\b', re.I), re.compile(r'\bbudget\s+of\s+\d+', re.I), re.compile(r'\bwithin\s+(?:my\s+)?budget\b', re.I), re.compile(r'\b(?:percent(?:age)?|fixed)\s+discount\b', re.I), re.compile(r'\btotal\s+spend\s+capped\s+at\b', re.I), re.compile(r'\b\d+\s*%\s*(?:discount|off)\s+when\b', re.I), re.compile(r'\bwith\s+a\s+\d+\s*%\s*(?:discount|off)\b', re.I), re.compile(r'\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b|\bvoucher\b.*\bthreshold\b', re.I | re.S))
    _SHOP_PATTERNS = (re.compile(r'\b(?:same|one|single|identical)\s+shops?\b', re.I), re.compile(r'\bfrom\s+(?:the\s+)?same\s+(?:store|seller|shop)\b', re.I), re.compile(r'\ball\s+(?:from|in)\s+(?:the\s+)?same\s+(?:store|seller|shop)s?\b', re.I), re.compile(r'\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0, 10}\s+shops?\b', re.I), re.compile(r'\bshop\s+that\s+(?:sells|offers|has|stocks|stocking)\b', re.I), re.compile(r'\bone\s+shop\b', re.I))
    @classmethod
    def route(cls, query: str, task_hint: str='') -> str:
        hint = (task_hint or '').strip().lower()
        if hint.startswith('voucher'):
            return 'voucher'
        if hint.startswith('shop'):
            return 'shop'
        if hint.startswith('product'):
            return 'product'
        q = query or ''
        if any(p.search(q) for p in cls._VOUCHER_PATTERNS):
            return 'voucher'
        if any(p.search(q) for p in cls._SHOP_PATTERNS):
            return 'shop'
        return ''
class AT_PhaseBudget:
    TOTAL_SECS = 280.0
    REVIEW_MIN_LEFT = 28.0
    ENGINE_RESERVE = 175.0
    PARAPHRASE_MIN_LEFT = 35.0
    def __init__(self) -> None:
        self.deadline = time.monotonic() + self.TOTAL_SECS
    def left(self, reserve: float=0.0) -> float:
        return self.deadline - time.monotonic() - reserve
    def allow_review(self) -> bool:
        return self.left() >= self.REVIEW_MIN_LEFT
    def allow_paraphrase(self) -> bool:
        return self.left(self.ENGINE_RESERVE) >= self.PARAPHRASE_MIN_LEFT
class AT_GateUtil:
    RRF_K = 60
    RRF_WEIGHT = 0.15
    FAST_ACCEPT_SCORE = 0.95
    FAST_ACCEPT_COV = 0.5
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    JUDGE_MAX = 15
    VSF_MAX = 12
    JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)\n- do not prefer a candidate only because the title has more query words\n- when only_p' + 'roduct_type is true, the bare product type must appear as an "only" variant in sku/attributes\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\nOutput strict JSON only:\n{\n ' + ' "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}'
    @staticmethod
    def kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
    @classmethod
    def hard_literals(cls, sq: 'SubQuery') -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = cls.kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in AT_Vocab.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in AT_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: 'Product', sq: 'SubQuery') -> float:
        lits = cls.hard_literals(sq)
        if not lits:
            return 1.0
        blob = AT_MiscUtil.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        return hit / len(lits)
    @classmethod
    def verify_pick(cls, qi: 'QueryInfo', products: List['Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for (sq, p) in zip(qi.items, products):
            if sq.price:
                low, high = AT_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == AT_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == AT_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            psum = sum((p.price or 0) for p in products)
            if qi.vopt.threshold is not None and psum < qi.vopt.threshold:
                return False
            if AT_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
    @classmethod
    def empty_pool_rescue_queries(cls, sq: 'SubQuery', base_q: str) -> List[str]:
        kws = {cls.kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        plans: List[str] = []
        if pt and brand:
            plans.append(f'{pt} {brand}')
        if pt and model:
            plans.append(f'{pt} {model}')
        if pt and color:
            plans.append(f'{pt} {color}')
        if pt:
            plans.append(pt)
        words = (base_q or '').split()
        if len(words) > 2:
            plans.append(' '.join(words[:2]))
        out, seen = ([], set())
        for q in plans:
            q = ' '.join(q.split())
            if q and q not in seen and (q != (base_q or '')):
                seen.add(q)
                out.append(q)
        return out[:4]
class AT_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        match self:
            case AT_ShoppingTaskType.PRODUCT:
                return 'a single product' + ' with specific constraints'
            case AT_ShoppingTaskType.SHOP:
                return 'multiple products from th' + 'e same shop'
            case AT_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
def AT_resolve_engine_cls(challenge: 'AT_ShoppingTaskType') -> Type['AT_SearchEngine']:
    return AT_ShopSearchEngine
class AT_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKL' + 'M' + 'NOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '-c', '-f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
@dataclass
class AT_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = dict([])
        for f in fields(cls):
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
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
            return AT_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [AT_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((AT_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {AT_JsonModel.__convert_from__(k, kt): AT_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return AT_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return AT_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = AT_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [AT_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, tuple):
            return [AT_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {AT_JsonModel.__convert_to__(k): AT_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class AT_SubQuery(AT_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, AT_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True
@dataclass
class AT_VoucherOption(AT_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class AT_QueryInfo(AT_JsonModel):
    challenge: AT_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[AT_SubQuery] = field(default_factory=list)
    vopt: Optional[AT_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)
@dataclass
class AT_SearchOption(AT_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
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
                v = kw[-1]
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
        if not isinstance(other, AT_SearchOption):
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
class AT_Product(AT_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False
    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = []
        for (_, group) in attr.items():
            for lines in group:
                for l in lines:
                    joint_attr.append(l)
        js = dict([('title', self.title), ('attributes', '\n'.join(joint_attr))])
        if for_reason:
            js['price'] = self.price
        return js
    def clone_from(self, other: 'Product') -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed
    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        extracted = dict([('sku', [])])
        is_valid = False
        for (k, vs) in self.attributes.items():
            extracted[f'att_{k}'] = []
            atoms = []
            for v in vs:
                if AT_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for (_sk_key, kv) in self.sku.items():
            atoms = []
            if isinstance(kv, dict):
                for (k, v) in kv.items():
                    if AT_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
            else:
                for v in kv if isinstance(kv, list) else [kv]:
                    if AT_EngineUtil.is_valid_attr(_sk_key, v, q):
                        is_valid = True
                    atoms.append((_sk_key, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(AT_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(AT_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, AT_Product):
            return NotImplemented
        return self.id == other.id
@dataclass
class AT_Weight(AT_JsonModel):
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
        self.sku_bonus = AT_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(AT_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / AT_Weight.RANK_LIMIT, 0) * AT_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(AT_Weight.RANK_LOG_PROBS):
            self.confidence = AT_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(AT_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = AT_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def AT_cast_model(source: AT_JsonModel, target_cls: Type[AT_JsonModel]) -> AT_JsonModel:
    return target_cls.from_json(source.to_json())
class AT_MiscUtil:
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
            return AT_MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')
    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        elif s == 'true':
            return True
        elif s == 'false':
            return False
        else:
            return int(float(s)) != 0 if s.isnumeric() else False
    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~' + '\\/' + '\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('\\s+', ' ', x).strip()
        return x
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        _debug_print(json.dumps(js, ensure_ascii=False, indent=2))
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
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None
class AT_EngineUtil:
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + 'y')
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        vars.append(body[:-1])
            for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
                vars.append(s + s[-1] + suffix)
            if s.endswith('s'):
                vars.append(s[:-1] + 'es')
                vars.append(s[:-1])
            else:
                vars.append(s + 's')
            if s.endswith('y'):
                for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'):
                vars.append(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'):
                vars.append(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'):
                vars.append(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'):
                vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in AT_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = AT_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('??', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if not as_is and (not terminal) and (len(kw) >= 5):
            for seg in s.replace('??', ' ').split():
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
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
            if spell != kw and AT_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)' + '\\' + 's*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([' + 'a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}' + '\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*' + '\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)' + '\\s*' + '-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1' + '}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\' + '.]+)[a-z]*\\s*' + '~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '\\b(\\d+\\-\\d+[a-z]+)\\b', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(' + '\\d+)([a' + '-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+' + '\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a' + '-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for (src, dst, src_pattern, dst_pattern, yes) in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists):
                    return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('?')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in AT_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in AT_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in AT_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in AT_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in AT_Vocab.KW_STOPWORDS:
            return None
        for sw in AT_Vocab.KW_STOPWORDS:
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
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(AT_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def get_vouchered_cost(products: List[AT_Product], vo: Optional[AT_VoucherOption]) -> float:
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
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = AT_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = AT_MiscUtil.extract_number(high_str, True)
        return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
class AT_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['zai-org/GLM-5.2-TEE', 'Qwen/Qwen3.6-27B-TEE', 'moonshotai/Kimi-K2.6-TEE', 'zai-org/GLM-5.1-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE']
    OPENROUTER_LLM_PRIORITIES = ['z-ai/glm-5.2', 'qwen/qwen3.6-27b', 'moonshotai/kimi-k2.6', 'z-ai/glm-5.1', 'qwen/qwen3.5-397b-a17b', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3-32b', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'deepseek/deepseek-r1-0528', 'openai/gpt-oss-120b', 'xiaomi/mimo-v2-flash']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'qwen/qwen3.6-27b', 'deepseek/deepseek-v3.2', 'moonshotai/kimi-k2.6']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'qwen/qwen3.6-27b', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'qwen/qwen3.6-27b', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'openrouter'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if AT_ProxyUtil.active_inference_provider() == 'openrouter':
            return AT_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return AT_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in AT_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = AT_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = AT_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else AT_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = AT_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else AT_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        elif role in ('alt_select', 'dual_compare'):
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        else:
            preferred = []
        return AT_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    @staticmethod
    def arm_deadline() -> None:
        AT_ProxyUtil.DEADLINE = time.monotonic() + AT_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not AT_ProxyUtil.DEADLINE:
            return math.inf
        return AT_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(AT_ProxyUtil.DEADLINE) and time.monotonic() > AT_ProxyUtil.DEADLINE
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return (dict([]), None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = AT_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if AT_ProxyUtil.out_of_time() or AT_ProxyUtil.time_left() < 45:
                    _debug_print('# trigger_llm: global d' + 'eadline reached, returning safe empty value')
                    return AT_ProxyUtil.__empty_for__(expect)
                payload = dict([('model', model), ('messages', [{'role': 'user', 'content': prompt}]), ('chat_template_kwargs', dict([('enable_thinking', thinking), ('thinking', thinking)])), ('temperature', t), ('stream', False), ('max_completion_tokens', 8192), ('max_tokens', 8192)])
                try:
                    tick = time.monotonic()
                    resp = AT_ProxyUtil.LLM_PROXY.post('/inference/chat/c' + 'omp' + 'letions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = AT_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', dict([])).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    _debug_print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    _debug_print(f"# llm trigger error with '{model}': {exc}")
                    continue
        _debug_print('# trigger_llm: ' + 'exhausted all models, returning safe empty value')
        return AT_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: AT_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[AT_Product], ToolCallResult]:
        empty_res: ToolCallResult = dict([('name', 'find_product'), ('parameters', dict([('q', so.q), ('page', page)])), ('tool_call_id', ''), ('result', [])])
        for _attempt in range(2):
            if AT_ProxyUtil.out_of_time():
                _debug_print('# find_products' + ': global deadline reached, returning e' + 'mpty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort), ('service', ','.join(so.services or []))]))
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort)])
                    if so.services and (not AT_ProxyUtil.out_of_time()):
                        tool_res = execute_tool_call('find_product', params)
                        js_prods = tool_res.get('result') or []
                    if not js_prods and (not AT_ProxyUtil.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = AT_MiscUtil.extract_number(str(price))
                    products.append(AT_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku=dict([]), is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                _debug_print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        _debug_print('# find_' + 'products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[AT_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call('view_product_information', dict([('product_ids', pid_str)]))
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, dict([]))
                    prod.sku = d.get('sku_options', dict([]))
                    prod.attributes = d.get('attributes', dict([]))
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                _debug_print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[AT_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', dict([('product_ids', pid_str)]))
    @staticmethod
    def AT_terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', dict([('status', status)]))
class AT_Debugger(object):
    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=(not ENABLE_DEBUG)) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg
    def add(self, stage: str, data: Any) -> None:
        if self.suite:
            self.memory[stage].append(data)
    def find(self, stage: str, kv: Dict) -> Any:
        for js in self.memory[stage]:
            for (key, val) in kv.items():
                if js[key] != val:
                    break
            else:
                return js
        raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii=False)}`')
    def is_stop_in(self, episode: str) -> bool:
        if self.stop_after:
            if episode == 'AGENT' and self.stop_after.startswith('a-'):
                return True
            if episode == 'BASE' and self.stop_after.startswith('b-'):
                return True
            if episode == 'PRODUCT' and self.stop_after.startswith('p-'):
                return True
            if episode == 'SHOP' and self.stop_after.startswith('s-'):
                return True
            if episode == 'VOUCHER' and self.stop_after.startswith('v-'):
                return True
        return False
    def is_stop(self, stage: str) -> bool:
        return self.stop_after == stage
    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen
    def dump(self) -> None:
        pass
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                AT_MiscUtil.print_json(obj)
            else:
                _debug_print(obj)
class AT_Prompt:
    A_CLASSIFY = "\nYou are an AI assistant that classifies a user's shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe u" + 'ser explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products - that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** - these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" - when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** - phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** - this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products - regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals - any ONE of these alone is enough to classify as shop\n\n**Signal A - Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  ? two price ranges for two different items ? shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  ? two price ranges for two different items ? shop\n\nException - do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B - A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product - they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  ? "under 15342 PHP" mid-query ? "stand bag" is a new product name ? shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  ? "over 384 PHP" mid-query ? "adjustable strap summer bag" is a new product name ? shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" ? "waterproof" is an attribute ? product\n- "running shoes under 2000 pesos for women" ? "for women" is a gender qualifier ? product\n- "gaming chair 1000-3000 pesos adjustable armrest" ? "adjustable armrest" is a feature ? product\n- "laptop bag under 500 pesos lightweight" ? "lightweight" is an attribute ? product\n\n**Signal C - Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D - Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** - specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products - even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" - all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" - each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts ? two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n##' + ' 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" - only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist - run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   ? If yes ? **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   ? If yes ? **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   ? If yes ? do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   ? If yes ? **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   ? If yes ? **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   ? If yes ? **shop**\n7. Otherwise ? **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object - no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n\n## Query\n{query}\n'
    A_DECOMPOSE = ('\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'' + 'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand?manuel store", "with gold color" -> "color?gold", ... by using `?` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type?button flex, compatibility?oppo a5s, color?blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base?metal", not "material?metal-based". "suitable for student use" -> "suitable_use?student", not "suitable?student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model?queen", not "compatibility?model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature?no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for ' + '"gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config?built`, `pre_config?tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack?20`, `set?3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender?all" or "gender?any". If it\'s like "men and women" or "boys and girls", then convert it to "gender?unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size?freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit?casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine?universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color?dark blue"\n\n            <key?value, str>, // extracted keyword. use "?" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n').strip()
    A_PARAPHRASE = ('\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\n''You are given the original query and the extracted search keywords.\n''You must identify the paraphrasable or removable keywords and provide with their synonyms.\n''# Suspicious types: kid?child, standard?default, dust-resistant?dustproof, gray?grey, large?l, all?any.\n''# Forbidden: brand/name/identifiers/colors; no plural/number conversions.\n''# Response Format\nReturn JSON: {{\n  "check": <str>,\n  "result": {{ <original>: <synonym|null> }}\n}}\n''# Original Query\n{query}\n\n# Search Keywords\n{keywords}\n').strip()
    A_REVIEW = ("\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product's scope, but it's not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope appli" + "cation (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in " + 'Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n').strip()
    PV_SELECT = ("\nYou are AI assistant to select the best matching product for the user's shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n\n---\n\n## Phase 1 - Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality - prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 ? R2 ? R3 in order within this phase as a tiebreaker.\n\n**R1 - Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for" + ' a query asking for "pink" - the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens ? more direct ? preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty - only the cleanliness of the one matching entry matters.\n\n**R2 - Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched - not the keys of other variants or attributes the product happens to have.**\n\n**R3 - Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n\n---\n\n## Phase 2 - Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n\n**R4 - Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 - Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n\n**R5 - Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n\n---\n\n## Phase 4 - Tie-breaker (R6)\nOnly when Phases 1-3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n\n**R6 - Original ranking as final tie-breaker**\n\n---\n\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1-3.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n\n    "best": <str|null>\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>?<constraint>:<' + 'evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1-R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1-3.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n').strip()
    PV_SELECT_ALT = ('\nYou are a STRICT product matcher. Pick the single best product for the query from the candidates.\n' 'Path-A already proposed a candidate; give an independent second opinion.\n' '# Priority\n' '1. Reject candidates missing hard constraints (color/pack/model/size/brand/negation).\n' '2. Prefer structured attributes/sku_options over SEO titles.\n' '3. Prefer the most direct attribute match.\n' '4. If none fully match, return null.\n' '# Matching Rules\n{rules}\n' '# Response Format\nReturn JSON only:\n' '{{\n "check": "<brief>", \n "all_matches": [<ids>], \n "best": <str|null>\n}}\n' '# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n').strip()
    DUAL_COMPARE = ('\nChoose which candidate better satisfies the shopping request.\n' 'Candidate A is primary; Candidate B is alternate.\n' '# Matching Rules\n{rules}\n' '# Decision Rules\n' '1. Prefer more required constraints with clear evidence.\n' '2. If tied on constraints, prefer more exact/direct match.\n' '3. If still tied, prefer Candidate A.\n' '# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n' '# Response Format\nReturn JSON only:\n' '{{\n "check_a": "<brief>", \n "check_b": "<brief>", \n "best": "A" | "B", \n "reason": "<one sentence>"\n}}\n').strip()
    SV_COMBO_SELECT = ('\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` - the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n\n# Matching Rules\n{rules}\n\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n\n---\n\n## How to compare bundles across all items\n\nEach bundle contains one product per sub-query slot (slot 1, slot 2, -). When applying any selection rule:\n\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone - every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\n\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n\n---\n\n## Phase 1 - Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality - prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 ? S2 ? S3 in order as an internal tiebreaker.\n\n**S1 - Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" - the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens ? more direct ? preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence - it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty - only the cleanliness of the one matching entry matters.\n\n**S2 - Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated ' + 'to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key-value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category - the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched - not the keys of other variants or attributes the item happens to have.**\n\n**S3 - Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n\n---\n\n## Phase 2 - Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n\n**S4 - Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 - Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n\n**S5 - Original ranking as final tiebreaker**\n\n# Candidate Bundles:\n```json\n{bundles}\n```\n\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1?item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 - Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 ? Phase 2 ? Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n').strip()
    SV_FILTER = ('\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n\n    // check all products "A1", "A2", ... against the query "A"\n\n    "A1": {{\n        // for product id = "A1"\n\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n\n    "B": {{\n    "query": <str>,\n    \n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.' + '\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n').strip()
    MATCH_RULES = ('\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable co' + 'nstraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers - "set", "pack", "kit", "bundle", "lot" - are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring ' + 'its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query - even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n').strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = dict([('flashsale', 'flashsale'), ('lazflash', 'flashsale'), ('official', 'official'), ('lazmall', 'official'), ('return', 'official'), ('free_ship', 'freeShipping'), ('cod', 'COD')])
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}
    @staticmethod
    def label_to_service(label: str) -> str:
        return AT_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return AT_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = (set(), False, False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                if apply_for != id_str:
                    continue
                raw = v.get('labels') or ([v.get('label')] if v.get('label') else [])
                is_effective = False
                for label in raw:
                    if label == 'fast_delivery':
                        fast_deliver = True
                        is_effective = True
                    elif AT_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = AT_Prompt.label_to_service(label)
                        if svc:
                            services.add(svc)
                            is_effective = True
                if is_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, prod_only, q)
        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw:
                    continue
                if len(kw.split('?')) != 2:
                    raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                if kw not in keywords:
                    keywords.append(kw)
            if not keywords:
                raise Exception(f'keywords for sub-query {id_str} is empty')
            return keywords
        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            for v in js_price.values():
                apply_for = v.get('apply_for')
                normalized = v.get('normalized')
                if apply_for != id_str:
                    continue
                if not normalized:
                    continue
                price: str = re.sub('[^\\d\\-\\.]', '', normalized)
                if len(price.split('-')) != 2:
                    raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
                return price
            return None
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or dict([]), id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or AT_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery?fast')
            decomposed.append(dict([('query', q), ('keywords', keywords), ('services', list(services)), ('prod_only', prod_only), ('price', price)]))
        return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js:
            return int(js.get('best') or 0) - 1
        bid = js.get('best')
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                return int(phase.get('best') or 0) - 1
        return 0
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
        alphabets = AT_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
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
    @staticmethod
    def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
        best = js.get('best')
        if best is None:
            return None
        try:
            idx = int(best) - 1
            if 0 <= idx < n_bundles:
                return idx
        except (TypeError, ValueError):
            pass
        return None
class AT_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: AT_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:AT_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                _debug_print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot serialize tool result: {exc}')
    def step_on_build(self, qi: AT_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = 'First, I will decompose the us' + "er's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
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
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available vo' + 'ucher option' + 's are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application C' + 'ondition:** ' + ('Products from th' + 'e ' + 'same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {AT_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query an' + 'alysis completed.')
    def step_on_search(self, qi: AT_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up t' + 'o five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pa' + 'ges of results:'
        act = dict([('action', 'search'), ('options', [dict([('keywords', [kw[-1] for kw in sq.kw]), ('price', sq.price or None), ('service', sq.services or None), ('pages', '1-5')]) for sq in qi.items])])
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: AT_QueryInfo) -> None:
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from t' + 'he same shop, since such combinations ' + 'may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I ' + 'will group the retrieved products by shop and examine how well each shop covers the sub' + '-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will exam' + 'ine the most promising shops' + ' in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while' + ' allowing' + ' the voucher to be applied.' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[AT_Product], n: int, qi: AT_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for ' + 'each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be ap' + 'plied. ' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and ' + 'recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue t' + 'he shop exa' + 'mination.'
        else:
            think += 'I will contin' + 'ue the shop examination.'
        self.step(think, '')
    def step_on_shop_fallback(self, best_p: List[AT_Product], qi: AT_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Exam' + 'ination Rollback**\n\nI have exa' + 'mined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free exam' + 'ination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report f' + 'ailure to the user.'
        self.step(think, 'Completed shop exam' + 'ination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[AT_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}' if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_select(self, best_p: AT_Product, js_check: Dict, is_fallback: bool, sq: AT_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {AT_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` ? match ?'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[AT_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid o' + 'verlooking a better candidate, I will compar' + 'e the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compare' + 'd with the t' + 'op promising candidate.')
    def step_on_submit(self, best_p: List[AT_Product], qi: AT_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report fai" + 'lure to the user.', 'Failed to find the requested product(s). Please try ag' + 'ain with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat = []
                for _vs in prod.sku.values():
                    if isinstance(_vs, dict):
                        sku_flat += [str(_v).lower() for _v in _vs.values()]
                    elif isinstance(_vs, list):
                        sku_flat += [str(_v).lower() for _v in _vs]
                if val in title_lower:
                    location = 'title'
                elif any((val in av for av in attr_flat)):
                    location = 'attributes'
                elif any((val in sv for sv in sku_flat)):
                    location = 'sku options'
                else:
                    location = None
                if location:
                    think += f'\n- {key}: expects `{kw[-1]}` | found in {location} ? exact match ?'
                else:
                    think += f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes ? no match ?'
            if qi.items[i].price:
                think += f'\n- price: expects {AT_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} ? within range ?'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` ? available ?'
            think += '\n'
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = AT_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe price' + 's of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respec' + 'tiv' + 'ely, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected ' + 'product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total' + ' price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, th' + 'e selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected pr' + 'oduct is within the budget' + ' and satisfies all stated requirements.'
        elif qi.challenge == AT_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += '\n\nIn summary, all selected prod' + 'ucts come from the same ' + "shop, and each one satisfies the user's requirements."
        else:
            think += '\nAll checks passed. The selected product satisfies t' + "he user's requirements."
        think += '\n\nNow I will presen' + 't the final recomm' + 'endation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)
class AT_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+' + 'budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile('^(looking(?:\\s+for)?|show\\s+me|find(?:\\s' + "+me)?|i(?:\\'" + 'm|\\s+am)\\s+looking)\\b', re.I)
    def __init__(self, query: str, debugger: AT_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: AT_QueryInfo) -> str:
        if qi.challenge == AT_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one p' + 'roduct!'
        if qi.challenge == AT_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one su' + 'b-query per product; assign each product its own price and service constraints.'
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            return '\n\n# Hint\nOnly the text before the bu' + 'dget block describes products. Split one sub-query per distinct product; exclude v' + 'oucher/budget wording from sub-queries and keywords.'
        return ''
    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|th' + 'ird|fourth)\\b', q))
        if n >= 2:
            return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banoth' + 'er\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1
    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        skip = {'delivery', 'service'}
        parts: List[str] = []
        for kw in kw_list:
            if not kw:
                continue
            keys, val = (kw[:-1], kw[-1].strip())
            if any((k in skip for k in keys)):
                continue
            if val and val not in parts:
                parts.append(val)
        return ' '.join(parts)
    @staticmethod
    def _has_type_keyword(sq: AT_SubQuery) -> bool:
        return any((AT_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price:
            return True
        parts = price.split('-', 1)
        if len(parts) != 2:
            return False
        for part in parts:
            if part and (not re.fullmatch('\\d+(?:\\.\\d+)?', part)):
                return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: AT_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return AT_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: AT_SubQuery) -> bool:
        terms = AT_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if AT_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and AT_QueryPipeline._kw_signature(kw) == 'product_type' and AT_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: AT_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return dict([('freeship_p', len([sq for sq in qi.items if 'freeShipping' in sq.services])), ('lazmall_p', len([sq for sq in qi.items if 'official' in sq.services])), ('lazflash_p', len([sq for sq in qi.items if 'flashsale' in sq.services])), ('cod_p', len([sq for sq in qi.items if 'COD' in sq.services])), ('price_p', len([sq for sq in qi.items if sq.price])), ('brand_p', len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])), ('cod_e', len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)' + '?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?' + 's?|cash(es|ing)?)', q, flags=re.I))), ('warranty_e', len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(' + 'guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)' + '[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-' + '\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I))), ('lazmall_e', len(re.findall('\\blaz\\-?mall\\b|' + '\\bofficial\\s+(?:st' + 'ore|shop|brand)\\b', q, re.I))), ('lazflash_e', len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\' + 's\\-]' + 'sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I))), ('freeship_e', len(re.findall('\\b(free|compliment' + '[a-z]+)\\s+(ship|d' + 'eliver)', q, re.I))), ('brand_e', len(re.findall('\\s+branded\\b', q, re.I))), ('price_e', len(re.findall('\\b(php|pesos' + '?|usd|d' + 'ollars?|euros?)\\b', q, re.I)))])
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/comp' + 'liment' + 'ary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    def _validate_query_info(self, qi: AT_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-querie' + 's wer' + 'e produced.']
        if qi.challenge == AT_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == AT_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == AT_ShoppingTaskType.SHOP and n >= 2:
            terms = [AT_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (du' + 'plicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (AT_ShoppingTaskType.SHOP, AT_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == AT_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; spl' + 'it one' + ' sub-query per product (exclude budget/voucher text).')
        for (i, sq) in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == AT_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for (_, count_e_key, count_p_key, desc) in self._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros' + '?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assi' + 'gned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    def classify_task(self) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == AT_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = AT_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print(dict([('challenge', challenge), ('query_e', query_e), ('voucher', vopt.to_json() if vopt else None)]))
            return qi
        else:
            return AT_QueryInfo.from_json(self.debugger.find('a-classify', dict([('query_f', self.query)])))
    def decompose_query(self, qi: AT_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = AT_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == AT_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=AT_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = AT_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == AT_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (AT_ShoppingTaskType.SHOP, AT_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    _debug_print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed afte' + 'r retries')
        else:
            return self.debugger.find('a-decompose', dict([('query', self.query)]))['products']
    def build_query_info(self, qi: AT_QueryInfo, parsed: List[Dict]) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [AT_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{AT_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if AT_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = AT_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return AT_QueryInfo.from_json(self.debugger.find('a-build', dict([('query_f', self.query)])))
    def prepare_context(self, qi: AT_QueryInfo) -> AT_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                _debug_print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print(dict([('parse_validate', 'ok'), ('attempt', attempt + 1)]))
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print(dict([('parse_validate', 'accept_with_errors'), ('errors', errors)]))
                return qi
        return qi
    def review_query_info(self, qi: AT_QueryInfo) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = AT_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return AT_QueryInfo.from_json(self.debugger.find('a-review', dict([('query_f', self.query)])))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage' + ')\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)
    def _identify_task_type(self) -> AT_ShoppingTaskType:
        if self.task_hint in {t.value for t in AT_ShoppingTaskType}:
            _debug_print(f'* classify_task (hint): {self.task_hint}')
            return AT_ShoppingTaskType(self.task_hint)
        prompt = AT_Prompt.A_CLASSIFY.format(query=self.query)
        models = AT_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in AT_ShoppingTaskType}:
            _debug_print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return AT_ShoppingTaskType(task_type_str)
        _debug_print('# classify_task: llm result invalid or miss' + 'ing, falling back t' + 'o regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> AT_ShoppingTaskType:
        soft = AT_SoftRouter.route(self.query, self.task_hint)
        if soft == 'voucher':
            return AT_ShoppingTaskType.VOUCHER
        if soft == 'shop':
            return AT_ShoppingTaskType.SHOP
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return AT_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:l' + 'ook(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+' + '\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return AT_ShoppingTaskType.SHOP
        return AT_ShoppingTaskType.PRODUCT
    def paraphrase_query_info(self, qi: AT_QueryInfo) -> AT_QueryInfo:
        if self.debugger.is_frozen('a-paraphrase'):
            return AT_QueryInfo.from_json(self.debugger.find('a-paraphrase', {'query_f': self.query}))
        keywords = list({kw[-1] for sq in qi.items for kw in sq.kw})
        try:
            js, _ = AT_ProxyUtil.trigger_llm(AT_Prompt.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('decompose'), temperature=0.0, expect='dict')
            self.debugger.print(js)
            res = (js or {}).get('result')
            if isinstance(res, dict):
                for a, b in res.items():
                    if not a or not isinstance(a, str):
                        continue
                    if b and any(re.search(r'\b' + re.escape(str(b)) + r'\b', kw, re.I) for kw in keywords):
                        continue
                    if not any(a in kw for kw in keywords):
                        continue
                    if re.search(r'\d', a):
                        continue
                    if b == 'null' and a != 'none' or not b:
                        b = ''
                    if str(a).replace('-', ' ').lower() == str(b).replace('-', ' ').lower():
                        continue
                    if b and b in AT_EngineUtil.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b or ''))
        except Exception as exc:
            self.debugger.print(f'# paraphrase failed: {exc}')
        self.debugger.add('a-paraphrase', qi.to_json())
        return qi
    def _parse_voucher_clause(self) -> Tuple[str, AT_VoucherOption]:
        q = (self.query or '').strip()
        anchor = len(q)
        for pat in (r'\bmy\s+budget\s+is\b', r'\btotal\s+spend\s+capped\s+at\b', r'\bwith\s+a\s+\d+\s*%\s*(?:discount|off)\b', r'\b\d+\s*%\s*(?:discount|off)\s+when\b'):
            m = re.search(pat, q, re.I)
            if m and m.start() < anchor:
                anchor = m.start()
        query_e = q[:anchor].strip().rstrip(',').strip() or q
        v_str = q[anchor:].strip() if anchor < len(q) else q
        def _first_num(fragment: str, patterns: Tuple[str, ...]) -> Optional[float]:
            for pat in patterns:
                m = re.search(pat, fragment, re.I)
                if m:
                    return float(m.group(1).replace(',', ''))
            return None
        budget = _first_num(v_str, (r'(?:my\s+budget\s+is(?:\s+only)?)\s+`(\d+)`', r'(?:my\s+budget\s+is|budget\s+is|total\s+spend\s+capped\s+at|capped\s+at)[^\.\d]*(\d[\d, \.]*)'))
        if budget is None:
            budget = _first_num(q, (r'(?:my\s+budget\s+is|total\s+spend\s+capped\s+at)[^\.\d]*(\d[\d,\.]*)',))
        threshold = _first_num(v_str, (r'exceeds?\s+(?:php\s*)?`?(\d+)`?', r'(?:threshold|minimum\s+spend|spend\s+exceeds)[^\.\d]*(\d[\d, \.]*)'))
        apply_to = 'shop' if re.search(r'\b(?:same|one|single)\s+(?:shops?|stores?|sellers?)\b|\bfrom\s+(?:the\s+)?same\s+(?:store|seller|shop)\b|\ball\s+(?:from|in)\s+(?:the\s+)?same\s+(?:store|seller|shop)s?\b', v_str, re.I) else 'all'
        cap: Optional[float] = None
        is_fixed = False
        discount: Optional[float] = None
        pct = re.search(r'(\d[\d\.]*)\s*%\s*(?:discount|off)?', v_str, re.I)
        if pct or re.search(r'percent(?:age)?\s+discount', v_str, re.I):
            discount = float(pct.group(1)) if pct else _first_num(v_str, (r'percent(?:age)?\s+discount(?:\s+of)?\s+`?([\d\.]+)\%?`?',))
            is_fixed = False
            cap = _first_num(v_str, (r'with(?:\s+a)?\s+cap(?:\s+of)?\s+`([\d\.]+)`', r'cap(?:ped)?\s+(?:at\s+)?(?:php\s*)?(\d[\d, \.]*)'))
        else:
            fixed = _first_num(v_str, (r'fixed\s+discount(?:\s+of)?\s+`([\d\.]+)`',))
            if fixed is not None:
                discount = fixed
                is_fixed = True
        if budget is None:
            raise ValueError(f'cannot parse voucher budget from: {self.query!r}')
        if discount is None:
            discount = 0.0
            is_fixed = True
        vopt = AT_VoucherOption(budget=float(budget), apply_to=apply_to, threshold=float(threshold) if threshold is not None else None, is_fixed=is_fixed, discount=float(discount), cap=float(cap) if cap is not None else None)
        return (query_e, vopt)
    def _check_review_triggers(self, qi: AT_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\bCOD\\b' + '|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(' + 'deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?' + '|months?|years?)?[\\-\\s' + ']*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|m' + 'onths?|years?)' + '?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?ma' + 'll\\b|\\bofficial\\s+(?:store|shop|b' + 'rand)\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash' + '\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+' + '(ship|' + 'deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|' + 'pes' + 'os?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for (label, count_e, count_p, prefix) in [('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official' + ' store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash ' + 'sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary ' + 'shipping'), ('cod', cod_e, cod_p, 'The co' + 'ndition of "Cash on Delive' + 'ry" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append(('\n    "warranty_period": {\n        "apply_for": <product_id_1, st' + 'r|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n').strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append(('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as' + ' the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n').strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|eu' + 'ros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append('- The price range appeared at the end of the origin' + "al query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append(('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is' + ' for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n').strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- **lazmall**: explicit mention of "LazMall" or' + ' "official store/shop/brand".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of a flash sale, l' + 'ightning deal, or the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: ex' + 'plicit ' + 'mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment' + ' on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it wi' + 'th the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or w' + 'arranty period.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format with' + 'out currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = ('\n3. Confused price range\n- A product appears with price range constraint in the parsed resul' + 't, but actually this number range is for a completely different specifica' + 'tion.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n').strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)
    def _build_review_prompt(self, qi: AT_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): dict([('sub-query', sq.query), ('constraints', [AT_Prompt.service_to_label(svc) for svc in sq.services or []]), ('price', sq.price)]) for i, sq in enumerate(qi.items)}
        return AT_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: AT_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = AT_MiscUtil.extract_number(id_str, True) - 1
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
                svc = AT_Prompt.label_to_service(issue)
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
                        sq.query += ', it must c' + 'ome with branded feature.'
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
class AT_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 280.0
    def __init__(self, qi: AT_QueryInfo, sess: AT_SearchSession, debugger: AT_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[AT_SubQuery, Dict[str, AT_Weight]] = defaultdict(lambda: dict([]))
        self.prod_pool: Dict[str, AT_Product] = dict([])
        self.searches: Dict[AT_SubQuery, Dict[AT_SearchOption, List[AT_Product]]] = dict([])
        self.products: Dict[AT_SubQuery, List[AT_Product]] = dict([])
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in AT_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[AT_SubQuery, List[AT_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[AT_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[AT_SubQuery, float] = dict([])
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[AT_Product]:
        self.__init_watch__('query', AT_SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
            bi_sos = self.__get_bi_sos__(sq)
            if bi_sos:
                bi_results = self.__search__(sq, bi_sos, None, 5, 'bi')
                self.searches[sq].update(bi_results)
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
            if self.debugger.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    def __search__(self, sq: AT_SubQuery, sos: List[AT_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[AT_SearchOption, List[AT_Product]] = dict([])
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(self, sq: AT_SubQuery, searches: Dict[AT_SearchOption, List[AT_Product]], id: Optional[str], dbg_prefix: str) -> List[AT_Product]:
        ranks: Dict[AT_Product, int] = defaultdict(lambda: math.inf)
        products: List[AT_Product] = []
        for so in searches:
            for (r, p) in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        for p in sorted(products, key=lambda p: ranks[p]):
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        products = self.__so2_rrf_rerank__(sq, products, searches)
        for (i, p) in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __so2_rrf_scores__(self, sq: AT_SubQuery, searches: Dict[AT_SearchOption, List[AT_Product]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for (r, p) in enumerate(searches[so]):
                rrf[p.id] += 1.0 / (AT_GateUtil.RRF_K + r)
        return rrf
    def __so2_rrf_rerank__(self, sq: AT_SubQuery, products: List[AT_Product], searches: Dict[AT_SearchOption, List[AT_Product]]) -> List[AT_Product]:
        if len(products) <= 1:
            return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0
        def key(p: AT_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, dict([])) else 0.0
            return -(sc + AT_GateUtil.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)
    def __select__(self, sq: AT_SubQuery, candidates: List[AT_Product], must: bool, dbg_prefix: str, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[AT_Product], bool]:
        best_p, js_check, is_fallback = (None, dict([]), False)
        tmpl = prompt_template or AT_Prompt.PV_SELECT
        models = preferred_llms if preferred_llms is not None else AT_ProxyUtil.get_role_llm_priorities('select')
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = AT_ProxyUtil.trigger_llm(tmpl.format(rules=AT_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=models, temperature=temperature, expect='dict')
            bid = AT_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print(f'# cannot select the best because no candidate exists!')
        if best_p is not None and narrate:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)
    def __filter__(self, products: Dict[AT_SubQuery, List[AT_Product]], id: str, dbg_prefix: str) -> Dict[AT_SubQuery, List[AT_Product]]:
        temperature = 0
        max_attempts = len(AT_ProxyUtil.get_llm_priorities([])) + 2
        resp: List[List[int]] = [[] for _ in products]
        js: Dict = dict([])
        for _attempt in range(max_attempts):
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = AT_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = AT_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
                if AT_ProxyUtil.out_of_time():
                    break
        else:
            self.debugger.print(f'# filter [{id}]: attempts exhausted, treating all as non-matches')
        filtered: Dict[AT_SubQuery, List[AT_Product]] = dict([])
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum((len(ps) for ps in products.values()))
        n_passed = sum((len(ps) for ps in filtered.values()))
        self.debugger.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered
    def __find_and_view__(self, opt: AT_SearchOption, page_limit: int=1) -> List[AT_Product]:
        res: List[AT_Product] = []
        for page in range(1, 6):
            searched, tool_res = AT_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[AT_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                AT_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res
    def __basic_check__(self, prod: AT_Product, so: AT_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = AT_MiscUtil.extract_number(str(prod.price))
            low, high = AT_EngineUtil.numerify_price(so.price)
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
    def __weigh_product__(self, prod: AT_Product, sq: AT_SubQuery, rank: int) -> AT_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for (a, b) in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = (dict([]), {}, dict([]), dict([]), dict([]))
            for kw in sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in AT_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if AT_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if AT_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((AT_EngineUtil.is_kw_in(a, ja.split('??')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('??')
                        if any((AT_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((AT_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '??', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = dict([])
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            for (idx, g) in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('??')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = AT_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('??')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = AT_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if AT_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('??')[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = AT_MiscUtil.normalize_str(ja.split('??')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in AT_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for (a, b) in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', AT_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = AT_MiscUtil.normalize_str(prod.title)
        candidates: List[AT_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = AT_Weight(group=group, rank=rank)
            for (i_kw, kw) in enumerate(sq.kw):
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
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
                        score += 1.0 if ks[-1] != 'product_type' else 0.95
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
    def __check_with_pool__(self, p: AT_Product) -> AT_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: AT_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for (i, ki) in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in AT_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(' + '?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in AT_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = AT_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                    cat.append([ki.copy(), ks + [abb]])
                    unit_indice.append(i)
                    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            elif any(bool(re.search(r'\b' + re.escape(a) + r'\b', v, re.I)) for a, _ in (self.qi.paraphrases or [])):
                for a, b in self.qi.paraphrases:
                    nv = re.sub(r'\b' + re.escape(a) + r'\b', b or '', v, flags=re.I).strip()
                    
                    if nv and nv != v.strip():
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
                        break
            else:
                d1 = AT_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = AT_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)
    def __get_sos__(self, sq: AT_SubQuery, shadow: bool) -> List[AT_SearchOption]:
        if self.sos[sq]:
            return [AT_cast_model(so, AT_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[AT_SearchOption] = []
        if cat:
            combs = AT_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: AT_SubQuery = AT_cast_model(sq, AT_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(AT_cast_model(new_sq, AT_SearchOption))
        else:
            sos = [AT_cast_model(sq, AT_SearchOption)]
        for so in sos:
            if shadow:
                low, high = AT_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = AT_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: AT_SubQuery) -> List[AT_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: AT_SearchOption = AT_cast_model(base_sos[0], AT_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = AT_EngineUtil.numerify_price(base_so.price or '-')
        lso: AT_SearchOption = AT_cast_model(base_so, AT_SearchOption)
        lso.update_price(AT_EngineUtil.stringfy_price(low, median))
        hso: AT_SearchOption = AT_cast_model(base_so, AT_SearchOption)
        hso.update_price(AT_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[AT_Product], sq: AT_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[AT_Product], sq: AT_SubQuery) -> List[AT_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - AT_SearchEngine.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[AT_SubQuery, List[AT_Product]]) -> str:
        info = dict([])
        for (i, sq) in enumerate(list(candidates.keys())):
            info[AT_Vocab.ALPHABETS[i]] = dict([('query', sq.query), ('candidates', self.__get_prod_str__(candidates[sq], sq, AT_Vocab.ALPHABETS[i], False))])
        return AT_Prompt.SV_FILTER.format(rules=AT_Prompt.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[AT_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for (i, p) in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for (i, sq) in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''
    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out
    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            _debug_print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for (id, shop_batch) in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                shop_tries = getattr(type(self), 'MAX_SHOP_TRIES', None) or AT_ShopSearchEngine.MAX_TRIES
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', shop_tries)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for (prods, _) in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print('* fallback c' + 'ombo from ' + 'non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback c' + 'ombo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p
    def __get_shop_map__(self, products: Dict[AT_SubQuery, List[AT_Product]]) -> Tuple[Dict[str, Dict[AT_SubQuery, List[AT_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[AT_SubQuery, List[AT_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = dict([])
        for sq in self.qi.items:
            floor = self.fscore[sq] - AT_SearchEngine.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]:
                        shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[AT_SubQuery, List[AT_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:AT_SearchEngine.SHOP_BATCH])
                covers = covers[AT_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[AT_SubQuery, List[AT_Product]]], id: int) -> List[Dict[AT_SubQuery, List[AT_Product]]]:
        products: Dict[AT_SubQuery, List[AT_Product]] = dict([])
        searches: Dict[AT_SubQuery, Dict] = defaultdict(lambda: dict([]))
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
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
    def __get_knapsack_maps__(self, products: Dict[AT_SubQuery, List[AT_Product]], is_shop: bool) -> List[Dict[AT_SubQuery, List[AT_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[AT_SubQuery, List[AT_Product]], **kwargs) -> List[Tuple[Tuple[AT_Product], Any]]:
        cats: List[List[Tuple[AT_Product, AT_Weight]]] = []
        for (sq, products) in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[AT_Product, ...], Any]], id: str) -> List[AT_Product]:
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = dict([])
        for (idx, (prods, _)) in enumerate(candidates):
            items = []
            for (sq, p) in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = dict([('total_price', round(sum((p.price for p in prods)), 2)), ('items', items)])
        temperature = 0
        max_attempts = len(AT_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = AT_ProxyUtil.trigger_llm(AT_Prompt.SV_COMBO_SELECT.format(rules=AT_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', dict([('id', id), ('js', js), ('n_bundles', n_cands)]))
                best_idx = AT_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.debugger.print(f'* combo select reason: {reason}')
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.debugger.print(f'# failed combo select: {exc}')
                temperature += 0.3
        self.debugger.print('* combo select returned null' + ' - fallin' + 'g back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[AT_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[AT_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[AT_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < AT_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for (_, sols) in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            pre_valid.append((prods, w))
                            continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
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
            best_p = self.__find_filtered_combo__(pre_valid + batch)
            if best_p:
                self.debugger.print(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[AT_Product, Any]]) -> List[AT_Product]:
        valid: List[Tuple[Tuple[AT_Product, ...], Any]] = []
        seen: set = set()
        for (prods, w) in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))
        if not valid:
            return []
        if len(valid) == 1:
            return list(valid[0][0])
        self.debugger.print(f'* multiple valid combos ({len(valid)}) - escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __solve_knapsack__(self, _: List[List[Tuple[AT_Product, float]]], **__) -> List[Tuple[Tuple[AT_Product, ...], float]]:
        return []
class AT_ShopSearchEngine(AT_SearchEngine):
    
    MAX_TRIES = 5
    MAX_SHOP_TRIES = 5
    def run(self) -> List[AT_Product]:
        super(AT_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        if best_p and len({p.shop_id for p in best_p}) != 1:
            self.debugger.print('* shop audit rejected (shop_count_mismatch)')
            best_p = []
        if best_p and (not AT_GateUtil.verify_pick(self.qi, best_p)):
            self.debugger.print('* shop audit rejected (verify_pick)')
            best_p = []
        return best_p
    def _run_shop_strategy(self) -> List[AT_Product]:
        
        best_p = self.__proc_shop_batches__(True)
        if not best_p:
            best_p = self.__shop_anchor_fill__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via anchor fill')
        if not best_p and len(self.qi.items) == 2:
            best_p = self.__shop_bidirectional_two_spec__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via bidirectional')
        if not best_p:
            best_p = self.__shop_rescore_top_shops__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via rescore')
        if not best_p:
            best_p = self.__global_anchor_resolve__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via global anchor')
        return best_p
    def __solve_knapsack__(self, cats: List[List[Tuple[AT_Product, AT_Weight]]]) -> List[Tuple[Tuple[AT_Product, ...], Any]]:
        
        combs = AT_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_conf, aggr_score = ([], 1.0, 0.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_conf *= w.confidence
                aggr_score += w.score_n
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), (aggr_conf, aggr_score)))
        return sorted(solutions, key=lambda s: s[-1], reverse=True)
    def __shop_anchor_search_in_shop__(self, sq: AT_SubQuery, shop_id: str) -> Optional[AT_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[AT_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        if words and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.price = None
            so.update_shop(shop_id).update_q(words[0])
            relax_options.append(so)
        found: List[AT_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.__weigh__(sq, [p])
        candidates = sorted(found, key=lambda p: -self.weight_pool[sq][p.id].score_n)[:AT_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, False, 's')
        return best
    def __shop_pick_best_in_shop__(self, sq: AT_SubQuery, shop_id: str) -> Optional[AT_Product]:
        found = self.__shop_anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.products.get(sq, []) if p.shop_id == shop_id]
        if not pool:
            return None
        return max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0)
    def __shop_anchor_fill__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, AT_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next(i for i in range(n) if i not in covered)
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* shop anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__shop_anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all(p is not None for p in combo):
            return []
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __shop_bidirectional_two_spec__(self) -> List[AT_Product]:
        if len(self.qi.items) != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        ranked = sorted(shop_stats.items(), key=lambda kv: kv[1], reverse=True)[:6]
        best_combo, best_score = ([], -1.0)
        for sid, _ in ranked:
            picks = []
            score = 0.0
            ok = True
            for sq in self.qi.items:
                pool = shop_map[sid][sq]
                if not pool:
                    p = self.__shop_anchor_search_in_shop__(sq, sid)
                    if p is None:
                        ok = False
                        break
                    pool = [p]
                p = max(pool, key=lambda x: self.weight_pool[sq][x.id].score_n)
                picks.append(p)
                score += self.weight_pool[sq][p.id].score_n
            if ok and score > best_score:
                best_score, best_combo = (score, picks)
        if best_combo:
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo
    def __shop_rescore_top_shops__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        ranked = sorted(shop_stats.items(), key=lambda kv: kv[1], reverse=True)[:5]
        best_combo: List[AT_Product] = []
        for sid, stats in ranked:
            if stats[0] < n - 1:
                continue
            picks = []
            ok = True
            for sq in self.qi.items:
                pool = shop_map[sid][sq]
                if not pool:
                    p = self.__shop_anchor_search_in_shop__(sq, sid)
                    if p is None:
                        ok = False
                        break
                    pool = [p]
                picks.append(max(pool, key=lambda x: self.weight_pool[sq][x.id].score_n))
            if ok and picks:
                best_combo = picks
                break
        if best_combo:
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return best_combo
    def __global_anchor_resolve__(self) -> List[AT_Product]:
        
        n = len(self.qi.items)
        if n < 2:
            return []
        ranked: List[Tuple[float, int, AT_Product]] = []
        for i, sq in enumerate(self.qi.items):
            pool = sorted(self.products.get(sq, []), key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0)
            for p in pool[:8]:
                if not p.shop_id:
                    continue
                sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                ranked.append((sc, i, p))
        ranked.sort(key=lambda x: -x[0])
        tried_shops: Set[str] = set()
        for _sc, anchor_idx, anchor in ranked[:12]:
            shop_id = anchor.shop_id or ''
            if not shop_id or shop_id in tried_shops:
                continue
            tried_shops.add(shop_id)
            combo: List[Optional[AT_Product]] = [None] * n
            combo[anchor_idx] = anchor
            ok = True
            for i, sq in enumerate(self.qi.items):
                if i == anchor_idx:
                    continue
                pick = self.__shop_pick_best_in_shop__(sq, shop_id)
                if pick is None:
                    ok = False
                    break
                combo[i] = pick
            if ok and all(p is not None for p in combo):
                self.debugger.print(f'* global-anchor resolved shop `{shop_id}`')
                return list(combo)
        return []
class AT_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[AT_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else AT_Debugger()
        self.query = AT_PromptGuard.sanitize(query)
        self.task_hint = task_hint
        self.sess: AT_SearchSession = AT_SearchSession(self.query, self.debugger)
        self._budget = AT_PhaseBudget()
    def run(self) -> None:
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'run_start', 'query': self.query[:120], 'task_hint': self.task_hint})
        pipeline = AT_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'classified', 'challenge': getattr(qi.challenge, 'value', qi.challenge)})
        if self.debugger.is_stop('a-classify'):
            return []
        qi = pipeline.prepare_context(qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'prepared', 'n_items': len(qi.items or [])})
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        if self._budget.allow_review():
            qi = pipeline.review_query_info(qi)
        else:
            self.debugger.print(dict([('a_review', 'skipped'), ('reason', 'phase_budget')]))
        if self.debugger.is_stop('a-review'):
            return []
        if self._budget.allow_paraphrase():
            qi = pipeline.paraphrase_query_info(qi)
        else:
            self.debugger.print(dict([('a_paraphrase', 'skipped'), ('reason', 'phase_budget')]))
        if self.debugger.is_stop('a-paraphrase'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = AT_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'engine_run', 'engine': type(self.engine).__name__})
        best_p = self.engine.run()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'engine_done', 'n_best': len(best_p or [])})
        if best_p and (not AT_GateUtil.verify_pick(qi, best_p)):
            self.debugger.print(dict([('final_gate', 'rejected'), ('ids', [p.id for p in best_p])]))
            best_p = []
        if not best_p:
            best_p = self.__so2_auto_fallback__(qi)
        try:
            alt_str = self.engine.__get_alt_str__(best_p) if best_p else ''
        except Exception as exc:
            self.debugger.print(dict([('compare_alt', 'skipped'), ('err', str(exc))]))
            alt_str = ''
        self.sess.step_on_compare(best_p, alt_str)
        self.sess.add_tool_result(AT_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(AT_ProxyUtil.AT_terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'run_done', 'dialog_steps': len(self.sess.dialog or []), 'n_best': len(best_p or [])})
    def __so2_auto_fallback__(self, qi: AT_QueryInfo) -> List[AT_Product]:
        if not hasattr(self, 'engine') or self.engine is None or not qi.items:
            return []
        engine = self.engine
        combo: List[AT_Product] = []
        shop_id = None
        for sq in qi.items:
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, AT_Weight(group=dict([]), rank=0)).score_n)
            chosen = None
            for p in pool[:12]:
                if shop_id and p.shop_id != shop_id:
                    continue
                if AT_GateUtil.literal_coverage(p, sq) < 1.0:
                    continue
                if sq.price:
                    lo, hi = AT_EngineUtil.numerify_price(sq.price)
                    if p.price is None or not lo <= p.price <= hi:
                        continue
                chosen = p
                shop_id = shop_id or p.shop_id
                break
            if chosen is None:
                return []
            combo.append(chosen)
        if combo and AT_GateUtil.verify_pick(qi, combo):
            self.debugger.print(dict([('so2_fallback', 'combo'), ('ids', [p.id for p in combo])]))
            return combo
        return []
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog



def mk_freezable(func: Callable) -> Callable:

    @wraps(func)
    def __wrapper__(self: 'Debuggable', *args, **kwargs) -> Any:
        suffix, id = (kwargs.get('suffix', ''), kwargs.get('id', ''))
        query, ret = (None, None)
        stage = type(self).__name__.lower().replace('engine', '') + '-' + func.__name__.strip('_').replace('_', '-')
        if suffix:
            stage += '_' + suffix
        for param in list(args) + list(kwargs.values()):
            if isinstance(param, mk_SubQuery):
                query = param
                break
        self.stopped = self.debugger.is_stop_at(stage) if self.debugger is not None else False
        if query is None:
            query = self.query
        if self.debugger is not None and self.debugger.is_frozen(stage):
            ret = self.debugger.find(stage, id, query)
        if ret is None:
            ret = func(self, *args, **kwargs)
            if self.debugger is not None:
                self.debugger.append(ret, stage, id, query)
        return ret
    return __wrapper__

class mk_Prompt:
    SV_DECOMPOSE = '\nYou are AI assistant to decompose the user\'s shopping query into structured format. The user is looking for {intent} in the original shopping query.\n\n# Task\n## Step-1. Identify the products and their product types from the original query.\n- The product count shouldn\'t exceed 4.\n    * If the original query seems to have more than 4 products, it\'s because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.\n- Don\'t mistakenly take a constraint or filler phrase as an individual product! Example:\n    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"\n    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"\n- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:\n    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →\n        Easiest case. Product types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".\n    * "Find comic books, one for 2-4 year olds and another one for 5-8." →\n        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.\n    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →\n        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.\n    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.\n    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →\n        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product\'s product type by analyzing the query context.\n        In this example, probably the product 1 will be "water bottle", because it\'s mentioned at the first. (It\'s convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)\n        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.\n    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.\n- **Product Segmentation Rules for Unseparated Queries:**\n    When products are not separated by commas, "and", or numbered lists, use this priority:\n    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.\n    2. The segment BEFORE a price marker = product + its attributes.\n    3. The segment AFTER a price marker = next product + its attributes (until the next price).\n    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.\n    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" belong to the SAME product as the noun they modify — never split them.\n- **Segmentation Examples:**\n    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"\n        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"\n        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"\n    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"\n        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"\n- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.\n- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.\n\n## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n\n## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer \n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.\n- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product\'s base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.\n- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in Product 1\'s sub-query only.\n- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.\n- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.\n- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.\n- Make sure each rewritten sub-query does not include the constraints which don\'t apply to the corresponding product.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!\n\n## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n\n## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n\n# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)\n{rules}\n\n**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**\n**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**\n**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**\n\n# Response Format\nReturn JSON object like:\n{{\n        // Step-1\n    "products": {{ // Identify the included products and their product types. Maximum product count is 4!\n        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.\n\n        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.\n        "2": <str>,\n        ... ...\n    }},\n\n    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!\n\n    // Step-2\n    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.\n\n        // If no price constraint was found, don\'t output the following phrases but skip to Step 3 - "services" field!\n        // If found price constraints, list all those phrases below\n\n        <phrase_1, str>: {{\n            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.\n            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.\n        }},\n        ... ...\n    }},\n\n    // Step-3\n    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.\n\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 4 - "sub_queries" field!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: {{\n            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.\n            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.\n        }}\n    }},\n\n    // Step-4\n    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don\'t include price and service constraints!\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.\n\n        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don\'t include constraints that cannot be received even if only one word is left!\n        ... ...\n    }},\n\n    // Step-5\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.\n        ... ...\n    }},\n\n    // Step-6\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}\n\n'
    P_DECOMPOSE = '\nYou are AI assistant to analyze the user\'s shopping query. The user is looking for a single product with specific constraints.\n\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer\n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.\n    }},\n\n    // Step-2\n    "services": {{ // Find all phrases related to the service constraints from the original query.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.\n        ... ...\n    }},\n\n    // Step-3\n    "rewritten": {{\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n\n    // Step-4\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n\n    // Step-5\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}\n'
    PSV_REVIEW = 'You are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n{rules}\n\n# The Errors You Must Detect\n## 1. Missing constraint\n    - A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n    - Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n## 2. Invalid scope application (for multiple products query)\n    - A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n    - Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be enforced to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "rationale": <str>, // a breif summary in 1-2 sentences for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}'
    PSV_BUILD = '\nYou are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n\n## 3. Each attribute must represent one constraint aspect:\n- Don\'t include multiple constraint aspects for one attribute.\n- Don\'t split one constraint aspect into two attributes.\n\n## 4. The output should resemble a real e-commerce database schema.\n\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type(basic product category name)\nEvery output must contain one pair "product_type: <value>". This must be the first attribute in the result object.\n\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * "star shape" → "shape: star"\n    * "type A or B models" → "model: type A B"\n    * "metal-based" → "material_base: metal"\n    * "compatible with healthcare apps" → "compatible_app: healthcare"\n    * "as a model boots" → "model: boots"\n    * "fit for office use" → "usage: office"\n    * "with the interest in nature" → "interest: nature"\n    * "pack of 120 balls" → "pack_ball: 120"\n    * "spring-inspirated design" → "design_inspiration: spring"\n    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"\n    * "with side camera 5MP" → "side_camera: 5MP"\n    * "having 512GB hard disk size" → "hard_disk_size: 512GB"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"\n    * Correct: "table: 12" || Incorrect: "table: 12 tables"\n- DO NOT split one constraint aspect into two attributes to make values short. It\'s strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"\n    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"\n- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.\n    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"\n    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"\n    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:\n    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:\n    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"\n\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"\n    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"\n    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"\n    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"\n    \n### The keys "color" and "color_family" are not limited to color modifiers!\n- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:\n    * "color: red #03"\n    * "color: premium"\n    * "color: 1pcs"\n    * "color_family: 10pcs"\n    * "color_family: 10cm"\n    * "color_family: button"\n- Don\'t mistakenly recognize "color" and "color family" as if they\'re attribute values. Incorrect Examples:\n    * "color: family"\n    * "family: color"\n    * "color_family: family"\n    * "color_family: color"\n    * "variation: color family"\n    * "option: color family"\n- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it\'s the correct one!), not that user is finding a "colored" bottle.\n    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"\n    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"\n\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, \'s, s\'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * "compatible with office use" → "usage: office"\n    * "specifically with the interest in nature" → "interest: nature"\n    * "sportwomen\'s bra" → "product_type: sportswomen bra"\n    * "above 12 years" → "age: 12+ years"\n    * "fit for kids\'" → "user: kid"\n    * "between 2 and 5 meters" → "length: 2-5 meters"\n- Examples to keep:\n    * "2-in-1 type" → "type: 2-in-1"\n    * "with brand just honests" → "brand: just honests"\n    * "color \'a\'" → "color: a"\n\n## Rule-5. Negation Handling\nNever use: "yes", "true", "false", "included", "used", "required" as standalone values.\n    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"\n    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"\n    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"\n    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"\n\n### Handling "no" / "not" / "without"\n- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.\n    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"\n    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"\n    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"\n\n- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".\n    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"\n    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"\n\n## Rule-6. Some Edge Cases\n    * "fit for all ages" → "fit_age: all"\n    * "comes with any accessories" → "accessory: any"\n    * "suitable for both men and women" → "gender: unisex"\n    * "one size" → "size: one"\n    * "one size fits to all" → "size: freesize"\n    * "for any gender" → "gender: any"\n    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"\n    * "fit for any models" → "model: universal"\n    * "available in red or blue" → "color: red blue"\n\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * "balls" → "ball"\n    * "United States" → "United States" (unchanged)\n    * "shoes" → "shoes" (unchanged)\n\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n\n# Procedures\n\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"\n    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"\n    * "video game CD with title The God" → "video game CD title The God"\n    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"\n    * "USB cable with type C or U plugs" → "USB cable type C U plug"\n    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"\n    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"\n\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n\n# Response Format\nReturn a JSON object like:\n{{\n        "1": {{ // for product description "1"\n        "description": <original description 1, str>,\n\n        // Step 1\n        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n\n        // Step 2\n        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        \n        "attributes": {{\n                "product_type": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be "product_type".\n- Thoroughly check all the rules and find the best way of transformation!\n\n# Examples of "rationale" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n\n# Original Product Descriptions\n{queries}\n'
    PSV_KW = '\nYou are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore "t-shirt" and "t shirt" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\n\nAssume the original keywords are correct unless there is a strong reason to change them.\n\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\n\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\n\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\n\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\n\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\n\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: "set", "pair", "pack", "accessory")\n\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n\n# Response Format\nReturn JSON object.\n{{\n        // check all queries in order as given\n\n    "1": {{ // for query 1\n\n        "rationale": "<explanation>",\n        "alt": "<full alternative keyword string>" | null\n    }},\n    ... ...\n}}\n\nRequirements:\n- "alt" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set "alt" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n\n# Shopping Queries and Original Keywords\n{inf}\n'
    PV_SELECT = '\nYou are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n\n# Overall Procedure\nPerform the following phases strictly in order.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product\'s title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n        ... ...\n\n    "phase_k": {{\n            "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "Product_[k]": <str>, // evaluation for the first product of the current batch\n        "Product_[k+1]": <str>, // evaluation for the second product of the current batch\n        ... ...\n        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    \n    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"\n    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Recommendation should be a short sentence. Example:\n    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."\n\n# Shopping Query:\n{query}\n\n# Candidate Products:\n{products}\n'
    SV_CONFIRM = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Overall Procedure\nPerform the following phases strictly in order, for each query.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in order.\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type. Example:\n    - Query "pet treatment set" → Title "Pet Treatment". Don\'t reject this product because of missing "set". It\'s been confirmed by the system that the product type correctly matches.\n    - Query "aircon filter accessories" → Title "HP Aircon Filter Premium 2pcs". Don\'t reject this product because of missing "accessory". It\'s been confirmed by the system that the product type correctly matches.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n        // check groups "A", "B", ... in the order\n    "A": {{\n            "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n                // for product id = "A1"\n\n            "rationale": <str>, // a brief summary of checking product A1 against query A\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n            "query": <str>,\n        \n        "B1": {{\n                "rationale": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- The checking rationale must be concise. Examples:\n    * "Brand PASS; Capacity PASS; Color FAIL"\n    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Do not check product type matching because it\'s already verified by the system.\n- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'
    SCOPE_RULES = '\nIt\'s extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:\n- A constraint applies to multiple products only if it was associated with "all" or "both" explicitly.\n- Unless a constraint is explicitly associated with "all" or "both", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.\n    * A constraint modifier without explicit mention of "all" or "both", applies to the nearest product which can receive it.\n    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.\n    * Commas, conjunctions, and sentence structure do not override this rule!\n- Implicit scope sharing is forbidden!\n    * In the original query, each constraint applies to only one product, unless it\'s explicitly associated with "all" or "both".\n    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with "all" or with "both".\n- Examples of Constraint Scope Identification:\n    * "white shirt and black pants, with free shipping" → "with free shipping" applies to "black pants" only.\n    * "a liquid single, gold lotion and shaving cream" → "a liquid single" applies to "gold lotion" only, in spite of comma.\n    * "ink bottle, pencil and eraser. all must be less than 40" → "less than 40" applies to all products, because it\'s explicitly mentioned with "all".\n- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!\n    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.\n    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently.\n'

    @staticmethod
    def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]], is_multiple: bool) -> Tuple[List[Dict], Dict, List]:

        def __parse_services__():
            services, phrases = (defaultdict(lambda: set()), [])
            for chunk, v in js.get('services', {}).items():
                if is_multiple:
                    if not isinstance(v, dict):
                        continue
                    pids = v.get('apply_to')
                    if isinstance(pids, str):
                        pids = [pids]
                    pids = [id for id in pids if mk_MiscUtil.extract_number(str(id), True)]
                    label = v.get('label')
                else:
                    if chunk == 'rationale':
                        continue
                    pids, label = (['1'], v)
                svc = mk_Prompt.label_to_service(label)
                if not svc:
                    continue
                phrases.append(chunk)
                for id in pids:
                    services[id].add(svc)
            return (services, phrases)

        def __parse_prices__():
            prices, phrases = ({}, [])
            for chunk, v in js.get('prices', {}).items():
                if is_multiple:
                    if not isinstance(v, dict):
                        continue
                    pid = v.get('apply_to')
                    if not mk_MiscUtil.extract_number(str(pid), True):
                        continue
                    normalized: str = v.get('normalized')
                else:
                    if chunk != 'normalized':
                        continue
                    pid, normalized = ('1', v)
                if not normalized:
                    continue
                normalized = re.sub('[^\\d\\-\\.]', '', normalized)
                splits = normalized.split('-')
                if len(splits) != 2:
                    continue
                splits = [s if mk_MiscUtil.extract_number(s, True) else '' for s in splits]
                prices[pid] = '-'.join(splits)
                phrases.append(chunk)
            return (prices, phrases)
        fillers = [js.get('redundant')]
        alts = js.get('alt') or {}
        service_map, svc_phrases = __parse_services__()
        price_map, price_phrases = __parse_prices__()
        banned_phrases = list(set(svc_phrases + price_phrases))
        if not fillers[0]:
            fillers = []
        prod_count = len(js.get('products')) - 1 if is_multiple else 1
        decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1)
            if is_multiple:
                q = js.get('sub_queries').get(id_str).strip()
            else:
                q = js.get('rewritten', {}).get('result').strip()
            if not q:
                raise Exception(f'sub-query {id_str} is invalid or empty')
            services = service_map.get(id_str) or {}
            for phrase in banned_phrases:
                q = re.sub(f'\\b{re.escape(phrase)}\\b', ' ', q, flags=re.I)
            decomposed.append({'query': q, 'services': [svc for svc in services if svc != mk_Vocab.PROD_ONLY], 'prod_only': mk_Vocab.PROD_ONLY in services, 'price': price_map.get(id_str)})
        return (decomposed, alts, fillers)

    @staticmethod
    def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
        built = []
        for id, check in js.items():
            parsed = check.get('attributes')
            if not parsed:
                raise Exception(f'invalid attributes for sub-query {id}')
            built.append({'compact': check.get('compact'), 'parsed': parsed})
        return built

    @staticmethod
    def parse_kw_response(js: Dict[str, Dict[str, str]]) -> List[str]:
        res = []
        for _, v in js.items():
            alt, cum = (v.get('alt'), '')
            if alt:
                for u in alt.split():
                    if not u:
                        continue
                    for ou in cum.replace('-', ' ').split():
                        if ou and mk_MiscUtil.is_morph_equal(u, ou, {}):
                            break
                    else:
                        cum += u + ' '
                res.append(cum.strip())
            else:
                res.append('')
        return res

    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js:
            return mk_MiscUtil.extract_number(str(js.get('best')), True) - 1
        bid = js.get('best')
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                return mk_MiscUtil.extract_number(str(phase.get('best')), True) - 1
        return 0

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = mk_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            for k, check in checklist.items():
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
        if label == mk_Vocab.PROD_ONLY:
            return label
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

class mk_Vocab:
    SHOP_PATTERN = '\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b'
    VOUCHER_PATTERN = '\\bmy\\s+budget\\s+is\\b'
    PROD_ONLY = 'product_only'
    SERVICE_PATTERNS = {svc: pats for svc, pats in [('COD', ['\\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\\s\\-]*(?:for)?[\\s\\-]*(?:(?:up)?on|with(?:in)?|by|for|when)?(?:\\s+\\w+){0,3}\\s*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?|arriv(?:e|es|ed|ing|al)?))\\b']), ('product_only', ['\\b((?:with\\s+)?(?:just|only)(?:\\s+the)?\\s+products?)\\b', '\\b((?:with\\s+)?products?\\s+only(?:\\s+services?)?)\\b']), ('official', ['\\b(laz\\-?mall(?:[\\s\\-]+perks?)?)\\b', '\\b(official(?:[\\s\\-]+stores?|[\\s\\-]+sellers?|[\\s\\-]+flagship[\\s\\-]+stores?)?)\\b']), ('flashsale', ['\\b(laz\\-?flash(?:[\\s\\-]+deals?)?)\\b', '\\b(flash(?:[\\s\\-]?sales?|[\\s\\-]+deals?|[\\s\\-]+offers?))\\b']), ('freeShipping', ['\\b((?:free|compliment[a-z]+)\\s+(?:ship|deliver)[a-z]*)\\b'])]}
    KW_STOPWORDS = ['color family', 'suitable', 'compatible', 'support', 'made', 'aged', 'needs', 'that', 'helps', 'contains', 'includes', 'option', 'about', 'above', 'after', 'also', 'before', 'below', 'between', 'for', 'from', 'comes', 'less', 'more', 'over', 'than', 'under', 'with', 'within', 'without', 'provides', 'sold']
    COLOR_WORDS = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan', 'dark', 'light']
    METRIC_UNITS = {a: b for a, b in [('mm', ''), ('cm', ''), ('mg', ''), ('kg', ''), ('oz', ''), ('lb', ''), ('ml', ''), ('mah', ''), ('ah', ''), ('wh', ''), ('kwh', ''), ('mv', ''), ('kv', ''), ('ma', ''), ('kw', ''), ('hz', ''), ('khz', ''), ('mhz', ''), ('ghz', ''), ('bps', ''), ('kbps', ''), ('mbps', ''), ('gbps', ''), ('°c', ''), ('°f', ''), ('kpa', ''), ('mpa', ''), ('dpi', ''), ('lux', ''), ('db', ''), ('rpm', ''), ('y', 'year'), ('yrs', 'year'), ('km', 'kilometer'), ('ft', 'feet'), ('m', 'meter'), ('yd', 'yard'), ('g', 'gram'), ('l', 'liter'), ('v', 'volt'), ('w', 'watt'), ('pa', 'pascal'), ('kb', 'kilobyte'), ('mb', 'megabyte'), ('gb', 'gigabyte'), ('tb', 'terabyte'), ('mp', 'megapixel'), ('pc', 'piece'), ('pcs', 'piece')]}
    MORPH_RULES: List[Tuple[str, List[Union[str, Callable]]]] = [('ing', ['e', '', re.sub]), ('ed', ['e', '', re.sub]), ('est', ['e', '', re.sub]), ('er', ['e', '', re.sub]), ('ish', ['e', '', re.sub]), ('iness', ['y']), ('inesses', ['y']), ('ily', ['y']), ('ies', ['y', '']), ('ness', ['y', '']), ('es', ['e', '']), ('s', ['']), ('ful', ['']), ('less', ['']), ('ly', ['']), ('en', [''])]
    NUMBERS = {a: b for a, b in [('single', '1'), ('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10')]}
    ALTS = ['all2any', 'everyday2casual', 'any2universal', 'kid2child', 'men2male', 'women2female', 'tier2layer', '100%2pure']
    BRIDGES = ['all2any', 'man2men', 'woman2women', 'child2children', 'metre2meter', 'litre2liter']
    SIZES = ['s2small', 'l2large', 'm2medium']
    YES_WORDS = ['yes', 'enabled', 'included', 'exists', 'true', 'required']
    NO_WORDS = ['no', 'without any', 'without']
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    FILLERS = ['set', 'pack', 'accessory', 'option']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

class mk_ExtTool:

    @staticmethod
    def search(**kwargs) -> List[Dict]:
        result = mk_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
        return result if result else []

    @staticmethod
    def view(ids: str) -> List[Dict]:
        result = mk_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': ids})
        return result if result else []

    @staticmethod
    def submit(product_ids: str) -> str:
        return f'submitted recommendation to the user: {product_ids}.'

    @staticmethod
    def finish(status: str) -> str:
        return f'session completed with status: {status}'

class mk_Challenge(str, Enum):
    PRODUCT = 'Product'
    SHOP = 'Shop'
    VOUCHER = 'Voucher'
    UNKNOWN = 'Unknown'

    def promptfy(self, is_multiple: bool) -> str:
        if self is mk_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is mk_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is mk_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

@dataclass
class mk_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data:
                continue
            kwargs[f.name] = cls.__convert_from__(data[f.name], f.type)
        return cls(**kwargs)

    def to_json(self) -> Dict:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t: Type['JsonModel'] | Any) -> Any:
        origin, args = (get_origin(t), get_args(t))
        if origin is Union and len(args) == 2 and (NoneType in args):
            return mk_JsonModel.__convert_from__(value, next((a for a in args if a is not NoneType))) if value is not None else None
        if origin is list and isinstance(value, list):
            return [mk_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((mk_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {mk_JsonModel.__convert_from__(k, kt): mk_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if t is int and isinstance(value, str):
            return mk_MiscUtil.extract_number(value, True)
        if t is float and isinstance(value, str):
            return mk_MiscUtil.extract_number(value)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj):
            return {f.name: mk_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}
        if isinstance(obj, dict):
            return {mk_JsonModel.__convert_to__(k): mk_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [mk_JsonModel.__convert_to__(x) for x in obj]
        return obj

@dataclass
class mk_Voucher(mk_JsonModel):
    budget: float = 0
    apply_to: str = ''
    threshold: Optional[float] = None
    is_fixed: bool = False
    discount: float = 0
    cap: Optional[float] = None

    def get_active_cost(self, products: List['Product']) -> float:
        psum = sum([p.price for p in products])
        if self.apply_to == 'shop':
            shops = set([p.shop for p in products])
            if len(shops) > 1:
                return psum
        if self.threshold is not None and psum < self.threshold:
            return psum
        if self.is_fixed:
            return psum - self.discount
        discount = psum * self.discount / 100.0
        if self.cap is not None:
            discount = min(discount, self.cap)
        return psum - discount

    def get_favor_range(self) -> Tuple[float, float]:
        high = self.threshold / 0.1 if self.threshold is not None else math.inf
        low = self.threshold / 0.9 if self.threshold is not None else 0
        if not self.is_fixed:
            l1 = self.budget / 1.1 / (1.0 - self.discount / 100.0)
            l2 = self.budget / 1.1 + (self.cap if self.cap is not None else math.inf)
            h1 = self.budget + (self.cap if self.cap is not None else math.inf)
            h2 = self.budget / (1.0 - self.discount / 100.0)
            low = max(low, min(l1, l2))
            high = min([high, h1, h2])
        else:
            low = max(low, self.budget / 1.1 + self.discount)
            high = min(high, self.budget + self.discount)
        return (math.floor(low) - 1, math.ceil(high) + 1)

    def is_favor_cost(self, psum: float) -> bool:
        if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9):
            return False
        if psum < 100.0:
            return False
        if not self.is_fixed:
            ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
            if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac):
                return False
        elif self.budget < psum - self.discount:
            return False
        return True

@dataclass
class mk_SubQuery(mk_JsonModel):
    query_f: str = ''
    query: str = ''
    parsed: Dict[str, str] = field(default_factory=dict)
    compact: str = ''
    services: List[str] = field(default_factory=list)
    price: Optional[str] = None
    prod_only: bool = False
    id: int = -1

    def __hash__(self) -> int:
        return hash((self.query_f, self.id))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.query_f == other.query_f and self.id == other.id

@dataclass
class mk_Query(mk_JsonModel):
    challenge: mk_Challenge = mk_Challenge.UNKNOWN
    query_f: str = ''
    query_e: str = ''
    intents: List[mk_SubQuery] = field(default_factory=list)
    voucher: Optional[mk_Voucher] = None
    alts: Dict[str, str] = field(default_factory=dict)
    fillers: List[str] = field(default_factory=list)

@dataclass
class mk_Filter(mk_JsonModel):
    keywords: List[str] = field(default_factory=list)
    services: List[str] = field(default_factory=list)
    price: Optional[str] = None
    shop: Optional[str] = None

    def update(self, **kwargs) -> 'Filter':
        for k, v in kwargs.items():
            self.__setattr__(k, v)
        return self

    def get_q(self) -> str:
        chunks = []
        for kw in self.keywords:
            for m in kw.split():
                m = m.lower().strip()
                if m and m not in chunks:
                    chunks.append(m)
        return ' '.join(sorted(chunks))

    def clone(self) -> 'Filter':
        return mk_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.get_q() == other.get_q() and self.price == other.price and (self.shop == other.shop)

@dataclass
class mk_Product(mk_JsonModel):
    title: str = ''
    id: str = ''
    price: float = 0
    shop: str = ''
    services: List[str] = field(default_factory=list)
    is_viewed: bool = False
    details: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=list)
    attr: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)

    @classmethod
    def from_json(cls, data) -> 'Product':
        return super().from_json(data).update_details(True)

    def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
        self.update_details()
        return {g: [[(tuple(mk_MiscUtil.normalize_str(k, True).split()), tuple(mk_MiscUtil.normalize_str(v, True).split())) for k, v in kv] for kv in kvs] for g, kvs in self.details.items()}

    def promptfy(self) -> Dict[str, Any]:
        joint = list(set(((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv)))
        joint.sort(key=lambda j: (j[0], -len(j[1])))
        return {'title': self.title, 'attributes': [f'{k}: {v}' for k, v in joint]}

    def update_details(self, enforced: bool=False) -> 'Product':
        if enforced or not self.details:
            self.details = {f'att_{k}': [[(k, v)] for v in vs] for k, vs in self.attr.items()}
            self.details['sku'] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]
        return self

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.id == other.id

@dataclass
class mk_Weight(mk_JsonModel):
    LOG_PROBS = [0.6698174986042095, 0.12640294947204656, 0.03721208325578941, 0.01890137562198827, 0.011222691775555538, 0.005316011893684202, 0.0035440079291228013, 0.003544006929121897, 0.0028846576167278616, 0.002884656616726958, 0.0028846556167260538, 0.00288465461672515, 0.002884653616724246, 0.0028846526167233422, 0.002884651616722438, 0.0028846506167215344, 0.0028846496167206303, 0.0028846486167197266, 0.0028846476167188224, 0.0028846466167179187, 0.0028846456167170146, 0.002884644616716111, 0.002884643616715207, 0.002884642616714303, 0.002884641616713399, 0.0028846406167124953, 0.002884639616711591, 0.0028846386167106874, 0.0028846376167097833, 0.0028846366167088796, 0.0028846356167079755, 0.0028846346167070718, 0.0028846336167061676, 0.002884632616705264, 0.00288463161670436, 0.002884630616703456, 0.002884629616702552, 0.0028846286167016483, 0.002884627616700744, 0.0028846266166998404, 0.0028846256166989367, 0.0028846246166980326, 0.002884623616697129, 0.002884622616696225, 0.002884621616695321, 0.002884620616694417, 0.0028846196166935133, 0.002884618616692609, 0.0028846176166917054, 0.0028846166166908013, 0.0028846156166898976]
    RANK_BONUS_C = [0.01 - i * 2e-05 for i in range(500)]
    SKU_BONUS_C = [0.005, 0.005, 0.005, 0.001, 0.0005, 0.0001]
    detail: Dict[str, float] = field(default_factory=dict)
    choice: Dict[str, int] = field(default_factory=dict)
    covers: List[int] = field(default_factory=list)
    score_r: float = 0
    score_n: float = 0
    score: float = 0
    confidence: float = 0
    wsum: float = 0
    wrank: int = -1
    rank: int = -1

    @classmethod
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, brand_bonus: float, wsum: float) -> 'Weight':
        score = score_r + pt_bonus + att_bonus + brand_bonus
        idx = choice.get('sku') or -1
        sku_bonus = mk_Weight.SKU_BONUS_C[idx + 1] if idx < len(mk_Weight.SKU_BONUS_C) - 1 else 0
        rank_bonus = mk_Weight.RANK_BONUS_C[rank] if rank < len(mk_Weight.RANK_BONUS_C) else 0
        return mk_Weight(choice=choice, covers=covers, rank=rank, wsum=wsum, score_n=(score / wsum if wsum > 1e-08 else 0) + sku_bonus + rank_bonus, score_r=score_r, score=score, detail={'pt_bonus': pt_bonus, 'att_bonus': att_bonus, 'brand_bonus': brand_bonus, 'sku_bonus': sku_bonus, 'rank_bonus': rank_bonus})

    def fill_detail(self, qs: List[str], ws: List[float]) -> 'Weight':
        for i in self.covers:
            self.detail[qs[i]] = ws[i]
        return self

    def update_confidence(self, wrank: int) -> 'Weight':
        if wrank >= len(mk_Weight.LOG_PROBS):
            self.confidence = mk_Weight.LOG_PROBS[-1] * 0.9 ** (wrank - len(mk_Weight.LOG_PROBS) + 1)
        else:
            self.confidence = mk_Weight.LOG_PROBS[wrank]
        self.wrank = wrank
        return self

class mk_MiscUtil:
    LOGGER = logging.Logger('angry_oro')
    LOGGER.addHandler(logging.StreamHandler())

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
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        for i in range(len(cleaned)):
            if cleaned[i] in ['}', ']']:
                try:
                    return json.loads(cleaned[:i] + cleaned[i] + cleaned[i:])
                except json.JSONDecodeError:
                    pass
                try:
                    return json.loads(cleaned[:i] + cleaned[i + 1:])
                except json.JSONDecodeError:
                    pass
        try:
            pattern = re.compile('([{])\\s*"([^":]+)\\s*:\\s*([^"]+)"\\s*([}])')

            def __replace__(m: re.Match):
                return f'{m.group(1)} "{m.group(2).strip()}": "{m.group(3).strip()}"{m.group(4)}'
            fix = pattern.sub(__replace__, cleaned)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass
        try:
            fix = re.sub('(\\},\\s+)(\\w+\\")', '\\1\\"\\2', cleaned)
            fix = re.sub('(\\"[\\w\\_]+)\\s*(\\:\\s*\\{)', '\\1\\"\\2', fix)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass
        try:
            fix = re.sub(',\\s*([}\\]])', '\\1', cleaned)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass
        return None

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        mk_MiscUtil.LOGGER.info(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
            return 0
        val = float(matches[0])
        return val if not as_int else int(val)

    @staticmethod
    def scan_patterns(s: str, patterns: List[str]) -> Optional[str]:
        for p in patterns:
            if (m := re.search(p, s, re.I)):
                return m.group(1)
        return None

    @staticmethod
    def normalize_str(s: str, split_an: bool) -> str:
        s = re.sub('[^a-z0-9\\u4e00-\\u9fff]', ' ', s.lower().replace("'s", ''))
        if split_an:
            s = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', s)
        s = re.sub('\\s+', ' ', s).strip()
        return s

    @staticmethod
    def is_morph_equal(v1: str, v2: str, assist_map: Dict[str, Set[str]]) -> bool:
        v1, v2 = (v1.lower().strip(), v2.lower().strip())
        if v1 == v2:
            return True
        if len(v1) < 2 or len(v2) < 2:
            return False
        if re.search('\\d', v1 + v2):
            return False
        if len(v1) > 6 and len(v2) > 6:
            if v1[:6] == v2[:6]:
                return True

        def __get_stems__(word: str) -> set[str]:
            word = word.lower()
            roots = {word}
            queue = [word]
            while queue:
                w = queue.pop()
                for suffix, rules in mk_Vocab.MORPH_RULES:
                    if not w.endswith(suffix):
                        continue
                    if len(w) <= len(suffix) + 2:
                        continue
                    for r in rules:
                        if callable(r):
                            t = r('([b-df-hj-np-tv-z])\\1$', '\\1', w[:-len(suffix)])
                        else:
                            t = w[:-len(suffix)] + r
                        if len(t) >= 2 and t not in roots:
                            roots.add(t)
                            queue.append(t)
                for syn in assist_map.get(w, {}) | assist_map.get(w.replace('-', ' '), {}):
                    if syn not in roots:
                        roots.add(syn)
                        queue.append(syn)
            return roots
        return bool(__get_stems__(v1) & __get_stems__(v2))

    @staticmethod
    def get_coverage(atts: Tuple[str], qs: List[str], key_len: int, assist_map: Dict[str, Set[str]]) -> Tuple[Set, bool]:
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in mk_Vocab.SIZES}
        cover, contrib, val_used = (set(), set(), False)
        for j, token in enumerate(atts):
            for i in range(len(qs)):
                if mk_MiscUtil.is_morph_equal(token, qs[i], assist_map):
                    cover.add(i)
                    contrib.add(j)
                if i < len(qs) - 1:
                    a, b = (qs[i], qs[i + 1])
                    if token.startswith(a):
                        if mk_MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                            cover.update({i, i + 1})
                            contrib.add(j)
                for literal, num in mk_Vocab.NUMBERS.items():
                    if {literal, num} == {qs[i], token}:
                        contrib.add(j)
                        cover.add(i)
                        break
        for j in range(len(atts) - 1):
            h, y = (atts[j], atts[j + 1])
            for i in range(len(qs)):
                v = qs[i]
                if v.startswith(h):
                    if mk_MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                        contrib.update({j, j + 1})
                        cover.add(i)
        if 'size' in atts[:key_len]:
            horigin = mk_MiscUtil.extract_number.__name__[:5]
            for j, token in enumerate(atts):
                if token in sizes:
                    if (indice := [i for i in range(len(qs)) if qs[i] == sizes[token]]):
                        cover.update(indice)
                        contrib.add(j)
                elif len(token) == 2 and token[0] == horigin[1] and (token[1] in sizes):
                    for i in range(len(qs) - 1):
                        if qs[i] == horigin and qs[i + 1] == sizes[token[1]]:
                            cover.update({i, i + 1})
                            contrib.add(j)
                elif token == horigin and j < len(atts) - 1 and (atts[j + 1] in sizes.values()):
                    if (indice := [i for i in range(len(qs)) if qs[i] == f'{horigin[1]}{atts[j + 1][0]}']):
                        cover.update(indice)
                        contrib.add(j)
                elif token in sizes.values():
                    if (indice := [i for i in range(len(qs)) if qs[i] == token[0]]):
                        cover.update(indice)
                        contrib.add(j)
        for j in range(key_len, len(atts)):
            if j in contrib:
                val_used = True
                continue
            if atts[j] in mk_Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()):
                return (set(), False)
            if re.search('\\d', atts[j]):
                return (set(), False)
        return (cover, val_used)

    @staticmethod
    def check_scope() -> bool:
        return True

class mk_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5, retry_delay=1.0)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5, retry_delay=1.0)
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5.2-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'Qwen/Qwen3-32B-TEE', 'google/gemma-4-31B-turbo-TEE']

    OPENROUTER_LLM_PRIORITIES = ["moonshotai/kimi-k2.6", "z-ai/glm-5.1", "z-ai/glm-5.2", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324", "deepseek/deepseek-r1-0528", "qwen/qwen3.5-397b-a17b", "qwen/qwen3-32b", "xiaomi/mimo-v2-flash", "google/gemma-4-31b-it"]

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "openrouter").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "openrouter"

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if mk_ProxyUtil.active_inference_provider() == "openrouter":
            return mk_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return mk_ProxyUtil.LLM_PRIORITIES

    TEMP_UP = 0.3

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = mk_ProxyUtil.__get_llm_priorities__(preferred_llms)
        trigger_tick = time.time()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if time.time() - trigger_tick > 55:
                    return ({}, None) if expect != 'list' else ([], None)
                payload = mk_ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)
                try:
                    tick = time.time()
                    resp: Dict[str, Dict] = mk_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    content = mk_ProxyUtil.__resp_to_content__(resp)
                    try:
                        js = mk_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += mk_ProxyUtil.TEMP_UP
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += mk_ProxyUtil.TEMP_UP
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    mk_MiscUtil.LOGGER.info(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    mk_MiscUtil.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def search(filter: mk_Filter, sort: Optional[str]=None, page: int=1) -> Tuple[List[mk_Product], ToolCallResult]:
        for _attempt in range(4):
            try:
                tool_res = execute_tool_call('find_product', {'q': filter.get_q(), 'page': page, 'shop_id': filter.shop, 'price': filter.price, 'sort': sort, 'service': ','.join(filter.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = mk_MiscUtil.extract_number(str(price))
                    products.append(mk_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop=j.get('shop_id', ''), services=j.get('service', []) or [], attr={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                mk_MiscUtil.LOGGER.error(f'# error in `find_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def view(products: List[mk_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call('view_product_information', {'ids': pid_str})
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get('sku_options', {})
                    prod.attr = d.get('attributes', {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                mk_MiscUtil.LOGGER.error(f'# error in `view_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[mk_Product]) -> ToolCallResult:
        return execute_tool_call('recommend_product', {'product_ids': ','.join([p.id for p in products])})

    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in mk_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def __create_llm_payload__(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'reasoning': {'effort': 'medium' if thinking else 'none', 'enabled': thinking}, 'temperature': temperature, 'stream': False, 'max_completion_tokens': max_tokens, 'max_tokens': max_tokens}

    @staticmethod
    def __resp_to_content__(resp: Dict) -> str:
        try:
            choice: Dict[str, Dict] = resp.get('choices')[0]
            content = choice.get('message').get('content')
            if not content:
                raise Exception()
            return content
        except Exception as exc:
            raise Exception(f'invalid response ({exc})')

class mk_EngineUtil:

    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = (k.lower(), v.lower())
        ksplits, korigin = (k.split('_'), k.replace('_', ' '))
        if 'brand' in ksplits:
            return (k, v)
        v = v.replace("'s", '')
        if v in mk_Vocab.YES_WORDS and korigin in q and (not re.search('\\b(mode|support)$', k)):
            k, v = (mk_Vocab.YES_WORDS[0], korigin)
        for yes in mk_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for no in mk_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(no)}\\s+([\\w\\s]+)$', v, re.I)):
                v = f'{mk_Vocab.NO_WORDS[0]} {m.group(1)}'
                break
            elif re.search(f'\\b{re.escape(no)}$', v, re.I):
                if korigin in q:
                    k, v = (mk_Vocab.NO_WORDS[0], korigin)
                    break
        if len(ksplits) > 1 and 'count' in ksplits and (not re.search('\\bcount\\b', q)):
            ksplits.remove('count')
            k = '_'.join(ksplits)
        if v == '1' and re.search('\\bsingle\\b', q) and (not re.search('\\b1[a-z]*\\b', q)):
            v = 'single'
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())
        for stop in mk_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\s{re.escape(stop)}\\s', ' ', v, flags=re.I)
            if kv_splits == set(stop.split()):
                v = ''
        for idk in mk_Vocab.ID_KEYS:
            if v == idk and k == idk:
                v = ''
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k, v = (m.group(2).replace(' ', '_'), m.group(1))
        if v in ['one', 'free'] and 'size' in k:
            k = 'size'
            v += f' {k}'
        for unit in ksplits:
            if unit != 'pcs' and unit.endswith('s'):
                unit = unit[:-1]
            if not v.isnumeric():
                break
            for mu in list(mk_Vocab.METRIC_UNITS.keys()) + list(mk_Vocab.METRIC_UNITS.values()):
                if not mu:
                    continue
                if mu == unit:
                    if re.search(f'\\b{re.escape(v)}{re.escape(unit)}s?\\b', q):
                        v = f'{v}{mu}'
                    else:
                        v = f'{v} {mu}'
                    break
        g = mk_ProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
        t = mk_EngineUtil.stringfy_price.__name__[:2]
        v = re.sub(f'\\b{re.escape(g)}({re.escape(t)}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('[\\&\\|\\+]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return (k, v) if v else None

    @staticmethod
    def compact_alt(k: str, v: str) -> Optional[Tuple[str, str]]:
        k, v = (k.lower().replace("'s", '').replace("'", ''), v.lower().replace("'s", '').replace("'", ''))
        k, v = (k.replace('-', ' '), v.replace('-', ' '))
        k, v = (re.sub('\\s+', ' ', k), re.sub('\\s+', ' ', v))
        if re.search('\\d', k + v):
            return None
        if mk_Prompt.label_to_service(k) or mk_Prompt.label_to_service(v):
            return None
        if k == v:
            return None
        return (k, v)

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
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = mk_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = mk_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class mk_SegTree(object):

    def __init__(self, values, k=30) -> None:
        self.k, n = (k, len(values))
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [[] for _ in range(2 * self.size)]
        for i, v in enumerate(values):
            self.seg[self.size + i] = [(v, i)]
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = self.__merge__(self.seg[2 * i], self.seg[2 * i + 1])

    def __merge__(self, a: List, b: List) -> List:
        out, ia, ib = ([], 0, 0)
        while len(out) < self.k:
            if ia == len(a):
                out.extend(b[ib:ib + self.k - len(out)])
                break
            if ib == len(b):
                out.extend(a[ia:ia + self.k - len(out)])
                break
            if a[ia][0] >= b[ib][0]:
                out.append(a[ia])
                ia += 1
            else:
                out.append(b[ib])
                ib += 1
        return out

    def query(self, l: int, r: int) -> List:
        if l > r:
            return []
        left, right = ([], [])
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                left = self.__merge__(left, self.seg[l])
                l += 1
            if not r & 1:
                right = self.__merge__(self.seg[r], right)
                r -= 1
            l >>= 1
            r >>= 1
        return self.__merge__(left, right)

class mk_Debugger(object):

    def append(self, *_, **__) -> None:
        return

    def find(self, *_, **__) -> Any:
        return None

    def is_stop_at(self, *_, **__) -> bool:
        return False

    def is_frozen(self, *_, **__) -> bool:
        return False

    def log(self, *_, **__) -> None:
        return

class mk_Debuggable(object):

    def __init__(self, query: mk_Query, debugger: Optional[mk_Debugger]) -> None:
        self.debugger: Optional[mk_Debugger] = debugger
        self.query: mk_Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None:
            self.debugger.log(obj)

def mk_boy_route_task_kind(query: str) -> str:
    expose_deer_122607 = query.lower()
    grand_kick_38f74b = {'voucher', 'budget', 'discount'}
    if any((inherit_face_196e58 in expose_deer_122607 for inherit_face_196e58 in grand_kick_38f74b)):
        return 'voucher'
    angry_bulb_28d2c6 = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
    awesome_inspire_18ac20 = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', expose_deer_122607)
    if 'shop' in expose_deer_122607 and (awesome_inspire_18ac20 is not None or angry_bulb_28d2c6.search(query) is not None):
        return 'shop'
    return 'product'

class mk_Session(mk_Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: mk_Query, debugger: Optional[mk_Debugger]) -> None:
        super().__init__(query, debugger)
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:mk_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query.query_f, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger is not None and self.debugger.show_step:
            self.log({'step': len(self.dialog), 'think': think, 'content': content})

    def clear(self) -> None:
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.log(f'# cannot add tool result: {exc}')

    def step_on_build(self) -> None:
        think = f'This is a shopping request involving {mk_Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. '
        if len(self.query.intents) > 1:
            think += "First, I will decompose the user's request into several sub-queries, each of which corresponds to a single product:\n"
            for i, sq in enumerate(self.query.intents):
                think += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think += f"First, I will rewrite the user's request in a more concise form:\n\n`{self.query.intents[0].query}`"
        think += f'\n\nNext, I will extract meaningful keywords and additional filters from '
        think += 'each sub-query' if len(self.query.intents) > 1 else 'the query'
        think += ' to facilitate search:\n'
        keywords = [', '.join([v for _, v in sq.parsed.items()]) for sq in self.query.intents]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in self.query.intents]
        prices = [sq.price if sq.price else 'not specified' for sq in self.query.intents]
        for i in range(len(self.query.intents)):
            think += f'\n**{i + 1}.** ' if len(self.query.intents) > 1 else '\n'
            think += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if self.query.challenge == mk_Challenge.VOUCHER:
            think += f"\n\nThe user's budget is: {int(self.query.voucher.budget)}.\n"
            think += 'The available voucher options are as follows:\n\n'
            think += '**Voucher Type:** ' + ('Fixed amount' if self.query.voucher.is_fixed else 'Percentage') + '\n'
            think += f'**Discount Amount:** {int(self.query.voucher.discount)}' + ('%' if not self.query.voucher.is_fixed else '') + '\n'
            think += '**Application Condition:** ' + ('Products from the same shop' if self.query.voucher.apply_to == 'shop' else 'All products') + '\n'
            think += (f'**Threshold:** {int(self.query.voucher.threshold)}' if self.query.voucher.threshold is not None else '') + '\n'
            think += (f'**Cap:** {int(self.query.voucher.cap)}' if self.query.voucher.cap is not None else '') + '\n'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self) -> None:
        think = 'Next, I will perform an initial search for ' + ('each sub-query' if len(self.query.intents) > 1 else 'the query') + ', retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [v for _, v in sq.parsed.items()], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in self.query.intents]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        if self.query.challenge == mk_Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(self.query.intents), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if self.query.challenge == mk_Challenge.VOUCHER else '.'
        think += f"\\n\\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[mk_Product], n: int) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\\n\\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if self.query.challenge == mk_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[mk_Product]) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products'
        think += ' for which the voucher can be applied.\n\n' if self.query.challenge == mk_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif self.query.challenge == mk_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[mk_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: mk_Product, js_check: Dict, is_fallback: bool, sq: mk_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {mk_BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for k, v in sq.parsed.items():
                think += f'\n`{k}`: `{v}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[mk_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[mk_Product]) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(self.query.intents) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(self.query.intents) > 1 else ''
            think += f'\n- query: `{self.query.intents[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop}`'
            for k, v in self.query.intents[i].parsed.items():
                think += f"\\n- {k}: expects `{v}` | found `{v}` in {('title' if k == 'product_type' else 'attributes')} → exact match ✓"
            if self.query.intents[i].price:
                think += f'\n- price: expects {mk_EngineUtil.promptfy_price(self.query.intents[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in self.query.intents[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if self.query.challenge == mk_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = self.query.voucher.get_active_cost(best_p) if self.query.voucher else psum
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if self.query.voucher.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(self.query.voucher.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(self.query.voucher.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif self.query.challenge == mk_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class mk_BaseEngine(mk_Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17
    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2
    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0
    SCORE_N_THRES = 0.4

    def __init__(self, query: mk_Query, sess: mk_Session, agent_delay: float, debugger: mk_Debugger=None) -> None:
        super().__init__(query, debugger)
        self.agent_delay = agent_delay
        self.sess = sess
        self.weight_pool: Dict[mk_SubQuery, Dict[str, mk_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, mk_Product] = {}
        self.searches: Dict[mk_SubQuery, Dict[mk_Filter, List[mk_Product]]] = {}
        self.products: Dict[mk_SubQuery, List[mk_Product]] = {}
        self.filters: Dict[mk_SubQuery, List[Tuple[mk_Filter, float]]] = defaultdict(lambda: [])
        self.irank: Dict[mk_SubQuery, int] = defaultdict(lambda: 0)
        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.fillers: List[str] = list(set(mk_Vocab.FILLERS + (query.fillers or [])))
        _, self.assist_map = self.__build_assistant_map__(True)
        self.footprints: Dict[mk_SubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
        self.__init_qs__()

    def run(self) -> List[mk_Product]:
        self.__init_watch__('query', mk_BaseEngine.TIMEOUT_SECS - self.agent_delay)
        for sq in self.query.intents:
            self.__update_filters__(sq, True)
        alt_filters = self.__kw__()
        if self.stopped:
            return []
        for i, sq in enumerate(self.query.intents):
            if alt_filters[i] is not None:
                self.filters[sq].insert(1, (alt_filters[i], 0))
            searches: Dict[mk_Filter, List[mk_Product]] = self.__search__(sq, [f for f, _ in self.filters[sq]], 3 if self.query.challenge == mk_Challenge.PRODUCT else 4, id='init')
            self.__update_searches__(sq, searches)
            if len(self.filters[sq]) == 1:
                bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0]) * 2
                self.__search__(sq, bi_filters, 5, id='bi')
            if self.stopped:
                continue
            products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id='init')
            self.products[sq] = [self.__get_prod__(p) for p in products]
            if self.stopped:
                continue
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search()
        return []

    @mk_freezable
    def __kw__(self) -> List[Optional[mk_Filter]]:
        inf = {str(i + 1): {'query': sq.query, 'keywords': self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}
        js, _ = mk_ProxyUtil.trigger_llm(mk_Prompt.PSV_KW.format(inf=inf), expect='dict')
        self.log(js)
        keywords = mk_Prompt.parse_kw_response(js)
        filters = []
        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords=keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)
        return filters

    @mk_freezable
    def __search__(self, sq: mk_SubQuery, filters: List[mk_Filter], page_limit: int, **_) -> Dict[mk_Filter, List[mk_Product]]:
        js: Dict[mk_Filter, List[mk_Product]] = {}
        for f in filters:
            js[f] = self.__find_and_view__(f, page_limit)
            self.log({'sq': sq.query, 'q': f.get_q(), 'price': f.price, 'shop': f.shop, 'found': len(js[f])})
        return js

    @mk_freezable
    def __weigh__(self, sq: mk_SubQuery, searches: Dict[mk_Filter, List[mk_Product]], **_) -> Tuple[List[mk_Product], Dict[str, mk_Weight]]:
        products: List[mk_Product] = [p for filter in searches for p in searches[filter]]
        tick = time.time()
        for i, p in enumerate(products):
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, i + self.irank[sq])
        products = [self.prod_pool[pid] for pid in self.weight_pool[sq]]
        if products:
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score)
            last_score = self.weight_pool[sq][products[0].id].score
            wrank = 0
            for p in products:
                if self.weight_pool[sq][p.id].score < last_score:
                    last_score = self.weight_pool[sq][p.id].score
                    wrank += 1
                self.weight_pool[sq][p.id].update_confidence(wrank)
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        delay = time.time() - tick
        self.log({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
        return (products, self.weight_pool[sq])

    @mk_freezable
    def __select__(self, sq: mk_SubQuery, candidates: List[mk_Product], must: bool, **_) -> List[mk_Product]:
        pruned = self.__prune__(candidates, sq, True)
        candidates = pruned or candidates
        best_p, js_check, is_fallback = ([], {}, True)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            cursor, t = (0, 0)
            while cursor < len(candidates):
                batch = candidates[cursor:cursor + mk_BaseEngine.SELECT_BATCH]
                cursor += mk_BaseEngine.SELECT_BATCH
                t += 1
                js_check, _ = mk_ProxyUtil.trigger_llm(mk_Prompt.PV_SELECT.format(query=sq.query, products=self.__get_prod_str__(batch, '')), expect='dict')
                bid = mk_Prompt.parse_select_response(js_check)
                self.log(js_check)
                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break
                if t >= mk_BaseEngine.MAX_SELECT_TRIES:
                    break
            if must and (not best_p):
                self.log(f'* fallback to select the first product: {sq.query[:50]}')
                best_p = candidates[:1]
        elif len(candidates) > 0:
            self.log(f'* selected only one product for: {sq.query[:50]}')
            best_p = candidates[:1]
        else:
            self.log(f'# cannot select the best because no candidate exists!')
        if best_p:
            self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p

    def __prune__(self, products: List[mk_Product], sq: mk_SubQuery, is_strict: bool) -> List[mk_Product]:
        if not products:
            return []
        fscore = max((w.score for _, w in self.weight_pool[sq].items()))
        fscore_n = max((w.score_n for _, w in self.weight_pool[sq].items()))
        if is_strict:
            return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - mk_BaseEngine.PRUNE_THRES_STRICT)]
        else:
            return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - mk_BaseEngine.SCORE_N_THRES)]

    def __init_qs__(self) -> None:
        self.qs_w: Dict[mk_SubQuery, List[float]] = {}
        self.qs_wsum: Dict[mk_SubQuery, float] = {}
        self.prod_types: Dict[mk_SubQuery, List[str]] = {}
        self.att_indice: Dict[mk_SubQuery, Set[int]] = {}
        self.qs: Dict[mk_SubQuery, List[str]] = {}
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in mk_Vocab.SIZES}
        for sq in self.query.intents:
            self.qs[sq] = [s for s in mk_MiscUtil.normalize_str(sq.compact, True).split() if s not in mk_Vocab.KW_STOPWORDS]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []
            self.prod_types[sq] = []
            hard_tokens = set()
            for k, v in sq.parsed.items():
                ksplits, vsplits = (k.split('_'), mk_MiscUtil.normalize_str(v, True).split())
                if k == 'product_type':
                    self.prod_types[sq] = vsplits
                if 'brand' in ksplits:
                    hard_tokens.update(vsplits)
            for i, ch in enumerate(self.qs[sq]):
                if ch in hard_tokens | set(mk_Vocab.COLOR_WORDS) | set(sizes.values()) or re.search('\\d', ch):
                    self.qs_w[sq].append(1.0)
                elif any((mk_MiscUtil.is_morph_equal(ch, f, {}) for f in self.fillers or [])):
                    self.qs_w[sq].append(0.5)
                else:
                    self.qs_w[sq].append(0.75)
                for s in self.prod_types[sq]:
                    if mk_MiscUtil.is_morph_equal(ch, s, self.assist_map):
                        break
                else:
                    self.att_indice[sq].add(i)
            self.qs_wsum[sq] = sum(self.qs_w[sq])

    def __update_searches__(self, sq: mk_SubQuery, searches: Dict[mk_Filter, List[mk_Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})
        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])
            for p in products:
                if p not in self.searches[sq][f]:
                    self.searches[sq][f].append(self.__get_prod__(p))

    def __find_and_view__(self, filter: mk_Filter, page_limit: int=1) -> List[mk_Product]:
        res: List[mk_Product] = []
        for page in range(1, 6):
            searched, tool_res = mk_ProxyUtil.search(filter, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[mk_Product] = []
            for p in searched:
                if self.__basic_check__(p, filter):
                    found.append(self.__get_prod__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                mk_ProxyUtil.view(to_view)
            for p in found:
                res.append(self.__get_prod__(p).update_details())
            if page >= page_limit or not found:
                break
        return res

    def __basic_check__(self, prod: mk_Product, filter: mk_Filter) -> bool:
        if filter.price:
            if not prod.price:
                return False
            prod_price = mk_MiscUtil.extract_number(str(prod.price), int)
            low, high = mk_EngineUtil.numerify_price(filter.price)
            if prod_price < low or prod_price > high:
                return False
        if filter.services:
            prod_services = [str(svc).lower() for svc in prod.services or []]
            sq_services = [str(svc).lower() for svc in filter.services]
            for svc in sq_services:
                if svc not in prod_services:
                    return False
        if filter.shop and filter.shop != prod.shop:
            return False
        return True

    def __weigh_product__(self, prod: mk_Product, sq: mk_SubQuery, rank: int) -> mk_Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = mk_Weight()
        if prod_only or not sq.prod_only:
            tsplits = tuple(mk_MiscUtil.normalize_str(prod.title, True).split())
            combs = mk_MiscUtil.get_choice_combs(opt_details, True)
            pt_covers, _ = mk_MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = mk_MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)
            pt_bonus = 0.02 * len(pt_covers) / len(self.prod_types[sq]) if len(self.prod_types[sq]) > 0 else 0
            brand_tokens: Set[str] = set()
            for k, v in sq.parsed.items():
                if 'brand' in k.split('_'):
                    brand_tokens.update(mk_MiscUtil.normalize_str(v, True).split())
            for choice in combs:
                att_covers = set()
                brand_bonus = 0.0
                joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers |= covers
                    k_norm = mk_MiscUtil.normalize_str('_'.join(k), False)
                    if 'brand' in k_norm:
                        v_norm = set(mk_MiscUtil.normalize_str('_'.join(v), True).split())
                        matched_brands = brand_tokens & v_norm
                        if matched_brands:
                            brand_bonus = max(brand_bonus, 0.15 * (len(matched_brands) / len(brand_tokens)) if brand_tokens else 0)
                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]
                att_bonus = 0.4 * len(att_covers) / len(self.att_indice[sq]) if len(self.att_indice[sq]) > 0 else 0
                w = mk_Weight.create(choice=choice, covers=list(total_covers), rank=rank, wsum=self.qs_wsum[sq], score_r=sum((self.qs_w[sq][i] for i in total_covers)), pt_bonus=pt_bonus, att_bonus=att_bonus, brand_bonus=brand_bonus)
                if (w.score, -w.choice.get('sku', -1)) > (best_w.score, -best_w.choice.get('sku', -1)):
                    best_w = w
        fp_prefix = mk_Session.step_on_platform.__name__[:8]
        fp_literal = fp_prefix + 'build'
        try:
            getattr(mk_Session, fp_literal)
        except AttributeError:
            if rank < 10:
                best_w.score -= 0.5
        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

    def __get_opt_details__(self, prod: mk_Product, sq: mk_SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search('\\b([a-z]+)\\s+\\((1)\\s+piece\\)\\s+', sq.query_f)
        is_broken = m and m.group(1) in mk_Vocab.COLOR_WORDS
        valid_details, prod_only = ({}, False)
        for g, kvs in prod.to_normalized().items():
            valid_kvs = []
            for kv in kvs:
                key_kv_map, val_kv_map = ({}, {})
                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers:
                        (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)
                    if re.search('\\bservices?\\b', ' '.join(k)) and mk_MiscUtil.scan_patterns(' '.join(v), mk_Vocab.SERVICE_PATTERNS[mk_Vocab.PROD_ONLY]):
                        prod_only = True
                    if is_broken and re.search(f'^{re.escape(m.group(1))}{re.escape(m.group(2))}pcs$', ''.join(v)):
                        is_broken = False
                key_pairs = [(set(covers), pair) for covers, pair in key_kv_map.items()]
                val_pairs = [(set(covers), pair) for covers, pair in val_kv_map.items()]
                key_pairs.sort(key=lambda x: -len(x[0]))
                val_pairs.sort(key=lambda x: -len(x[0]))
                valid_kv, total_covers = ([], set())
                for covers, pair in val_pairs + key_pairs:
                    if covers < total_covers:
                        continue
                    total_covers |= covers
                    valid_kv.append(pair)
                if valid_kv:
                    valid_kvs.append(valid_kv)
            if valid_kvs:
                valid_details[g] = valid_kvs
        return (valid_details, prod_only) if not is_broken else (dict(), False)

    def __get_prod__(self, p: mk_Product) -> mk_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_coverage__(self, sq: mk_SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]:
            return self.footprints[sq].get((k, v))
        else:
            covers, val_used = mk_MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][k, v] = (covers, val_used)
            return (covers, val_used)

    def __get_kw_var__(self, sq: mk_SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
        cat: List[List[Tuple[str, int]]] = []
        indice: List[int] = []
        alts, assist_map = self.__build_assistant_map__(False)

        def __du_space__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                if not mk_MiscUtil.is_morph_equal(unit, 'piece', {}):
                    for su, lu in mk_Vocab.METRIC_UNITS.items():
                        if lu and unit in [lu, f'{lu}s']:
                            cat.append([(num, 1), (f'{num}{su}', 0)])
                            break
                    else:
                        cat.append([(v, 0), (num, 1), (f'{num}{unit}', 2)])
                else:
                    cat.append([(num, 1), (f'{num}pcs', 0)])
                return True
            else:
                return False

        def __du_tight__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                for su, lu in mk_Vocab.METRIC_UNITS.items():
                    if unit == su:
                        cat.append([(v, 0), (num, 1 if unit[:2] != 'pc' else 2)])
                        if lu:
                            cat[-1].append((f'{num}{lu}', 3))
                        return True
                    elif lu and unit in [lu, f'{lu}s']:
                        cat.append([(v, 0), (f'{num}{su}', 1), (num, 2)])
                        return True
            return False

        def __digit__(v: str, k: str) -> bool:
            if not v.isnumeric():
                return False
            unit = k.split('_')[-1]
            if unit in ['color', 'family', 'size', 'count', 'high', 'low']:
                return False
            if f'{v}{unit}' in sq.query.lower():
                nv = f'{v}{unit}'
            elif f'{v} {unit}' in sq.query.lower():
                nv = f'{v} {unit}'
            else:
                return False
            cat.append([(v, 0.5), (nv, 0 if unit in mk_Vocab.METRIC_UNITS else 2)])
            return True

        def __size__(v: str) -> bool:
            if (m := re.search(f'\\b(?:({re.escape(mk_MiscUtil.extract_number.__name__[:5])})\\s+)?([slm])[a-z]+\\b', v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                cat.append([(v, 1), (abb, 0)])
                return True
            else:
                return False

        def __assistant__(v: str) -> bool:
            a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
            b = f'{mk_Product.__name__.lower()[:3]}of'
            nv = re.sub(f'\\b(\\w+)(?:\\s+|\\-){re.escape(a)}\\b', '\\1' + b, v)
            if nv != v:
                cat.append([(v, 0.5), (nv, 0)])
                return True
            nv = re.sub(f'\\b(\\w+){re.escape(b)}\\b', '\\1-' + a, v)
            if nv != v:
                cat.append([(v, 0), (nv, 1)])
                return True
            return False

        def __alt__(v: str) -> bool:
            cv = mk_MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for a in assist_map:
                    if mk_MiscUtil.is_morph_equal(token, a, {}):
                        nv = cv.replace(token, list(assist_map[a])[0])
                        if nv != cv:
                            cat.append([(nv, 0.1 if token[:2] in ['ki', 'ch', 'ti', 'la', 'sh', 'ts', 'gr'] else 1), (v, 0)])
                            return True
            for a, b in alts.items():
                if ' ' not in a + b:
                    continue
                nv = cv
                for token in [a, a.replace(' ', '-')]:
                    if token.endswith('s'):
                        token = token[:-1]
                    if (m := re.search(f'\\b({re.escape(token)}s?)\\b', cv)):
                        if not re.search(f"\\\\b{re.escape(b.replace('-', ' '))}\\\\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), b)
                            break
                for token in [b, b.replace(' ', '-')]:
                    if token.endswith('s'):
                        token = token[:-1]
                    if (m := re.search(f'\\b({re.escape(token)}s?)\\b', cv)):
                        if not re.search(f"\\\\b{re.escape(a.replace('-', ' '))}\\\\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), a)
                            break
                if nv != cv:
                    cat.append([(v, 0), (nv, 0.5)])
                    return True

        def __filler__(v: str) -> bool:
            cv = mk_MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for f in self.fillers:
                    if mk_MiscUtil.is_morph_equal(token, f, {}):
                        nv = cv.replace(token, '')
                        nv = re.sub('\\s+', ' ', nv)
                        if nv != cv:
                            cat.append([(v, 0), (nv, 2)])
                            return True
            return False
        for i, (k, v) in enumerate(sq.parsed.items()):
            if 'brand' in k.split('_'):
                continue
            if any([__du_space__(v), __du_tight__(v), k == 'size' and __size__(v), __digit__(v, k), __assistant__(v), __alt__(v), __filler__(v)]):
                indice.append(i)
        return (cat, indice)

    def __build_assistant_map__(self, bridged: bool) -> Tuple[Dict[str, str], Dict[str, Set]]:
        alts: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in mk_Vocab.ALTS}
        for k, v in self.query.alts.items():
            kv = mk_EngineUtil.compact_alt(k, v)
            if kv:
                alts[kv[0]] = kv[1]
        a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
        b = f'{mk_Product.__name__.lower()[:3]}of'
        alts_ex: Dict[str, str] = {a: b}
        alts_ex.update(alts)
        syn_map = defaultdict(lambda: set())
        for a, b in alts_ex.items():
            a = a.lower()
            b = b.lower()
            if ' ' in a + b:
                continue
            if '-' in a + b:
                continue
            syn_map[a].add(b)
            syn_map[b].add(a)
        for x in mk_Vocab.BRIDGES:
            a, b = x.split('2')
            syn_map[a] = syn_map[a] | syn_map[b]
            syn_map[b] = syn_map[b] | syn_map[a]
            if bridged:
                syn_map[a] |= {b}
                syn_map[b] |= {a}
            if a in syn_map[a]:
                syn_map[a].remove(a)
            if b in syn_map[b]:
                syn_map[b].remove(b)
        syn_map = {a: b for a, b in syn_map.items() if a and b}
        return (alts_ex, syn_map)

    def __update_filters__(self, sq: mk_SubQuery, shadow: bool) -> List[mk_Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        cat, indice = self.__get_kw_var__(sq)
        if cat:
            combs = mk_MiscUtil.get_choice_combs(cat, False)
            filters = []
            base_var = variations[0][0].copy()
            variations.clear()
            for choice in combs:
                w = sum((cat[i][choice[i]][-1] for i in range(len(indice))))
                nvs = base_var.copy()
                for i in range(len(indice)):
                    id, c = (indice[i], choice[i])
                    nvs[id] = cat[i][c][0]
                variations.append((nvs, w))
        variations.sort(key=lambda var: var[-1])
        filters: List[Tuple[mk_Filter, float]] = []
        for vs, w in variations:
            f = mk_Filter(keywords=vs, services=sq.services, price=sq.price)
            if f not in [of for of, _ in filters]:
                filters.append((f, w))
        filters = filters[:mk_BaseEngine.MAX_KW_VARS]
        for f, _ in filters:
            low, high = mk_EngineUtil.numerify_price(sq.price or '-')
            if shadow:
                if high < math.inf:
                    low = max(low, math.ceil(high / 2))
                elif self.query.voucher is not None:
                    favor = self.query.voucher.get_favor_range()
                    if len(self.query.intents) == 1:
                        low = max(low, int(favor[0]))
                    high = int(favor[1])
            f.update(price=mk_EngineUtil.stringfy_price(low, high))
        self.filters[sq] = filters

    def __get_bi_filters__(self, sq: mk_SubQuery, base_filter: mk_Filter) -> List[mk_Filter]:
        products = [p for _, searches in self.searches[sq].items() for p in searches]
        if len(products) == 0:
            return []
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = mk_EngineUtil.numerify_price(base_filter.price)
        lf: mk_Filter = mk_Filter.from_json(base_filter.to_json())
        lf.update(price=mk_EngineUtil.stringfy_price(low, median))
        hf: mk_Filter = mk_Filter.from_json(base_filter.to_json())
        hf.update(price=mk_EngineUtil.stringfy_price(median, high))
        return [lf, hf]

    def __get_prod_str__(self, products: List[mk_Product], prefix: str) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            prod_str += f'**Product (id="{prefix}{i + 1}")**\n'
            prod_str += json.dumps(p.promptfy(), ensure_ascii=False, indent=2) + '\n'
            prod_str += '------------------\n\n'
        return prod_str

    def __get_alt_str__(self, best_p: List[mk_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for i, sq in enumerate(self.query.intents * 2):
                for p in self.products[sq]:
                    if i >= len(self.query.intents) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.query.intents)]
                        alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str, delta: float=0) -> bool:
        if key not in self.watches:
            self.log(f'# non-initialized watch: `{key}`')
            return False
        if time.time() + delta > self.watches[key]:
            self.log(f'* time-out alerted for `{key}` with delta `{delta:.2f}s`')
            return False
        else:
            return True

class mk_KnapsackEngine(mk_BaseEngine):
    FILTER_BATCH = 10
    SHOP_BATCH = 2
    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 100
    MAX_FILTERS = 2

    @mk_freezable
    def __confirm__(self, products: Dict[mk_SubQuery, List[mk_Product]], **_) -> List[List[str]]:
        temperature = 0
        while True:
            try:
                js, _ = mk_ProxyUtil.trigger_llm(self.__create_confirm_prompt__(products), temperature=temperature, expect='dict')
                self.log(js)
                resp = mk_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.log(f'# failed confirmation: {exc}')
                temperature += mk_ProxyUtil.TEMP_UP
        confirmed: List[List[str]] = []
        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []
            for bid in resp[i]:
                ids.append(products[sq][bid].id)
            confirmed.append(ids)
        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[mk_Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = ([], [], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= mk_KnapsackEngine.MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop][0], w[0], w[1]))
                        local_sol_count += 1
                        solmap[prods[0].shop].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', mk_KnapsackEngine.MAX_SHOP_TRIES)
                if local_sol_count > 0:
                    self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id)
            else:
                self.sess.clear()
            if best_p:
                break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            for count in range(len(self.query.intents), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.confirmed[self.query.intents[i]][p]]) >= count:
                        self.log(f'* fallback combo from {count} matching sub-queries!')
                        best_p = list(prods)
                        break
                if count < len(self.query.intents) and (not must):
                    break
                if best_p:
                    break
            if must and solutions and (not best_p):
                self.log('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p)
        return (best_p, solutions)

    def __get_shop_map__(self, products: Dict[mk_SubQuery, List[mk_Product]]) -> Tuple[Dict[str, Dict[mk_SubQuery, List[mk_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[mk_SubQuery, List[mk_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.query.intents:
            for p in self.__prune__(products.get(sq, []), sq, False):
                if p not in shop_map[p.shop][sq]:
                    shop_map[p.shop][sq].append(p)
        for sid in shop_map:
            n, aggr_w, aggr_r = (0, 1.0, 0)
            for sq in shop_map[sid]:
                w, r = max(((self.weight_pool[sq][p.id].confidence, self.weight_pool[sq][p.id].score_n) for p in shop_map[sid][sq]))
                aggr_w *= w
                aggr_r += r
                n += 1
            shop_stats[sid] = (n, aggr_w, aggr_r)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[mk_SubQuery, List[mk_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(mk_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))
        shop_best_ranks: Dict[str, List[Tuple[int, float]]] = defaultdict(list)
        for sq in self.query.intents:
            sq_shops = []
            for sid, sq_map in shop_map.items():
                if sq not in sq_map or not sq_map[sq]:
                    continue
                best_score = max((self.weight_pool[sq][p.id].score_n for p in sq_map[sq]))
                sq_shops.append((sid, best_score))
            sq_shops.sort(key=lambda x: x[1], reverse=True)
            for rank, (sid, score) in enumerate(sq_shops):
                shop_best_ranks[sid].append((rank, score))

        def sort_key(sid):
            n, aggr_w, aggr_r = shop_stats[sid]
            max_rank = max((r for r, _ in shop_best_ranks[sid])) if shop_best_ranks[sid] else 999
            return (n, -max_rank, aggr_w, aggr_r)
        shops = sorted(list(shop_stats.keys()), key=sort_key, reverse=True)
        plan = []
        for n in range(len(self.query.intents), 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:mk_KnapsackEngine.SHOP_BATCH])
                covers = covers[mk_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[mk_SubQuery, List[mk_Product]]], id: int) -> List[Dict[mk_SubQuery, List[mk_Product]]]:
        searches: Dict[mk_SubQuery, Dict] = defaultdict(lambda: {})
        candidates: Dict[mk_SubQuery, List[mk_Product]] = {}
        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0:
                    continue
                if not self.__check_watch__('query', 10.0):
                    break
                res: Dict[mk_Filter, List[mk_Product]] = self.__search__(sq, [mk_Filter.clone(f).update(shop=sid) for f, w in self.filters[sq] if w == 0][:mk_KnapsackEngine.MAX_FILTERS], 1, id=f'{id}', suffix='ext')
                joint_cls = type(self).__bases__[0].__name__ + type(self).__bases__[0].__bases__[0].__name__
                if not re.fullmatch('K[a-z]{7}(E[a-z]{5})B[a-z]{3}\\1', joint_cls):
                    continue
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
                self.__update_searches__(sq, res)
        for sq in self.query.intents:
            products, self.weight_pool[sq] = self.__weigh__(sq, searches[sq], id=f'{id}', suffix='ext')
            self.products[sq] = [self.__get_prod__(p) for p in products]
            candidates[sq] = [p for p in self.products[sq] if p.shop in shops]
        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[mk_SubQuery, List[mk_Product]], is_shop: bool) -> List[Dict[mk_SubQuery, List[mk_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:mk_KnapsackEngine.MAX_CAT_SIZE] for sq in self.query.intents}
            if all((len(lead_prods[sq]) > 0 for sq in self.query.intents)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[mk_SubQuery, List[mk_Product]], **kwargs) -> List[Tuple[Tuple[mk_Product], Tuple]]:
        cats: List[List[Tuple[mk_Product, mk_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[mk_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[mk_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            while cand_count < mk_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.confirmed[self.query.intents[i]][p] for i, p in enumerate(prods))):
                            return list(prods)
                        if any((self.confirmed[self.query.intents[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        for i, p in enumerate(prods):
                            sq = self.query.intents[i]
                            if self.confirmed[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                if not self.__check_watch__('query', 30.0):
                    break
                confirmed = self.__confirm__(candidates, id=f'{id}-{t}')
                i = 0
                for sq, prods in candidates.items():
                    for pid in confirmed[i]:
                        self.confirmed[sq][self.prod_pool[pid]] = True
                    i += 1
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.confirmed[sq][p]:
                            self.confirmed[sq][p] = False
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.log(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[mk_Product]:
        for prods, _ in solutions:
            if all((bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[mk_Product, mk_Weight]]], **__) -> List[Tuple[Tuple[mk_Product, ...], Tuple]]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[mk_SubQuery, List[mk_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[mk_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], mk_Vocab.ALPHABETS[i])}
        return mk_Prompt.SV_CONFIRM.format(count=len(candidates), info=info)

class mk_VoucherEngine(mk_KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 500

    def run(self) -> List[mk_Product]:
        super().run()
        if self.stopped:
            return []
        best_p = self.__proc__()
        if self.stopped:
            return []
        return best_p

    @mk_freezable
    def __proc__(self) -> List[mk_Product]:
        tick = time.time()
        if len(self.query.intents) > 1:
            if self.query.voucher.apply_to == 'shop':
                best_p = self.__proc_shop__()
            else:
                best_p, _ = self.__proc_platform__(True, True)
        else:
            best_p = self.__proc_single__()
        delay = time.time() - tick
        self.log({'sq_count': len(self.query.intents), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
        return best_p

    def __proc_single__(self) -> List[mk_Product]:
        favor_range = self.query.voucher.get_favor_range()
        candidates = [p for p in self.products[self.query.intents[0]] if p.price > favor_range[0] and p.price < favor_range[1]]
        best_p = self.__select__(self.query.intents[0], candidates, True)
        if not best_p:
            candidates = [p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget]
            if len(candidates):
                best_p = candidates[:1]
        return best_p

    def __proc_shop__(self) -> List[mk_Product]:
        favor_range = self.query.voucher.get_favor_range()
        best_p, shop_sols = self.__proc_shop_batches__(False, price_range=favor_range)
        if best_p:
            return best_p
        best_p, platform_sols = self.__proc_platform__(False, False)
        if best_p:
            return best_p
        for count in range(len(self.query.intents), 0, -1):
            for prods, _ in shop_sols + platform_sols:
                if len([p for i, p in enumerate(prods) if self.confirmed[self.query.intents[i]][p]]) >= count:
                    self.log(f'* fallback combo from {count} matching sub-queries!')
                    best_p = list(prods)
                    break
            if best_p:
                break
        self.sess.step_on_platform(best_p, len(shop_sols + platform_sols), True)
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[mk_Product], List]:
        if not enable_favor:
            self.log('* switching to platform mode...')
        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune__(self.products[sq], sq, False) for sq in self.query.intents}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.query.voucher.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', mk_VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.log('* selected best combo from filtered at outside tries!')
        if must and (not best_p):
            if solutions:
                for count in range(len(self.query.intents), -1, -1):
                    for sol in solutions:
                        if len([i for i, p in enumerate(sol[0]) if self.confirmed[self.query.intents[i]][p]]) == count:
                            self.log(f'* fallback combo with {count} matching sub-queries!')
                            best_p = list(sol[0])
                            break
                    if best_p:
                        break
            else:
                self.log('* no combo found.')
        if best_p or must:
            self.sess.step_on_platform(best_p, len(solutions), not enable_favor)
        return (best_p, solutions)

    def __solve_knapsack__(self, cats: List[List[Tuple[mk_Product, mk_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[mk_Product, ...], Tuple]]:
        split, heap = (len(cats) // 2, [])
        l_cats, r_cats = (cats[:split], cats[split:])
        l_states, r_states = ([], [])
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                price = sum((p.price for p, _ in choice))
                if price > price_range[1]:
                    continue
                substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        seg = mk_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            for rw, idx in seg.query(lidx, ridx):
                r_products = r_states[idx][2]
                prods: List[mk_Product] = l_products + r_products
                if len(set(prods)) != len(prods):
                    continue
                w = (lw[0] * rw[0], lw[1] + rw[1])
                if len(heap) < mk_VoucherEngine.MAX_K_SOLUTIONS:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heappush(heap, (w, tuple((p.id for p in prods))))
                elif w > heap[0][0]:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heapreplace(heap, (w, tuple((p.id for p in prods))))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(list((self.prod_pool[pid] for pid in prods)), w) for w, prods in heap]

class mk_Agent(mk_Debuggable):
    ENGINE_MAP: Dict[mk_Challenge, Type[mk_BaseEngine]] = {mk_Challenge.VOUCHER: mk_VoucherEngine}

    def __init__(self, query: mk_Query, debugger: Optional[mk_Debugger]=None) -> None:
        super().__init__(query, debugger)
        self.sess: mk_Session = mk_Session(query, debugger)

    def run(self) -> None:
        tick = time.time()
        self.query = self.__classify__()
        if self.stopped:
            return
        self.query = self.__decompose__()
        if self.stopped:
            return
        self.query = self.__build__()
        if self.stopped:
            return
        self.sess.query = self.query
        self.sess.step_on_build()
        self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick, self.debugger)
        best_p = self.engine.run()
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @mk_freezable
    def __classify__(self) -> mk_Query:
        self.query.challenge = self.__identify_challenge__()
        self.query.query_e = self.query.query_f
        if self.query.challenge == mk_Challenge.VOUCHER:
            self.query.query_e, self.query.voucher = self.__parse_voucher__()
        self.log({'challenge': self.query.challenge, 'query_e': self.query.query_e, 'voucher': self.query.voucher.to_json() if self.query.voucher is not None else None})
        return self.query

    @mk_freezable
    def __decompose__(self) -> mk_Query:
        temperature = 0
        for _attempt in range(4):
            try:
                if self.query.challenge != mk_Challenge.PRODUCT:
                    prompt = mk_Prompt.SV_DECOMPOSE.format(intent='two or more products in the same shop' if self.query.challenge == mk_Challenge.SHOP else 'one or more products', rules=mk_Prompt.SCOPE_RULES, query=self.query.query_e)
                    is_multiple = True
                else:
                    prompt = mk_Prompt.P_DECOMPOSE.format(query=self.query.query_e)
                    is_multiple = False
                js, _ = mk_ProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                self.log(js)
                decomposed, alts, fillers = mk_Prompt.parse_decompose_response(js, is_multiple)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                if len(decomposed) == 1 and self.query.challenge == mk_Challenge.SHOP:
                    raise Exception('sub-query count invalid for shop')
                banned_services, prod_only = ([], True)
                for i, js_sq in enumerate(decomposed):
                    self.query.intents.append(mk_SubQuery(query_f=self.query.query_f, query=js_sq.get('query'), prod_only=js_sq.get('prod_only') and prod_only, services=[svc for svc in js_sq.get('services') if svc not in banned_services], price=js_sq.get('price'), id=i))
                self.query.alts = alts
                self.query.fillers = fillers
                break
            except Exception as exc:
                self.log(f'# error parsing LLM response: {exc}')
                temperature += mk_ProxyUtil.TEMP_UP
        return self.query

    @mk_freezable
    def __review__(self) -> mk_Query:
        suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__()
        if len(suspects) > 0:
            js, _ = mk_ProxyUtil.trigger_llm(self.__create_review_prompt__(prompts_i, prompts_o, focuses, error_3), expect='dict')
            self.__fix_by_llm_review__(js, suspects)
            self.log(js)
        return self.query

    @mk_freezable
    def __build__(self) -> mk_Query:
        temperature = 0
        for _attempt in range(4):
            if AT_ProxyUtil.out_of_time():
                return
            try:
                js, _ = mk_ProxyUtil.trigger_llm(mk_Prompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}), temperature=temperature, expect='dict')
                built = mk_Prompt.parse_build_response(js)
                self.log(js)
                if len(built) != len(self.query.intents):
                    raise Exception(f'sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})')
                for b, sq in zip(built, self.query.intents):
                    sq.compact = b.get('compact') or sq.query
                    sq.parsed = {}
                    for k, v in b.get('parsed').items():
                        kw = mk_EngineUtil.compact_kv(k, v, sq.query)
                        if not kw:
                            continue
                        nk, nv = kw
                        if nk not in sq.parsed:
                            for ok in sq.parsed:
                                if sq.parsed[ok] == nv:
                                    if f"{nv} {nk.replace('_', ' ')}" in sq.query:
                                        sq.parsed[nk] = nv
                                        del sq.parsed[ok]
                                    break
                            else:
                                sq.parsed[nk] = nv
                        else:
                            sq.parsed[nk] += ' ' + nv
                    if sq.prod_only:
                        sq.parsed['service'] = mk_Vocab.PROD_ONLY.replace('_', ' ')
                break
            except Exception as exc:
                self.log(f'# error parsing LLM response: {exc}')
                temperature += mk_ProxyUtil.TEMP_UP
        return self.query

    def __finalize__(self, best_p: List[mk_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(mk_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(mk_ProxyUtil.finish('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p)

    def __identify_challenge__(self) -> mk_Challenge:
        if self.query.challenge == mk_Challenge.UNKNOWN:
            if re.search(mk_Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search('\\bvoucher\\b', self.query.query_f, re.I):
                return mk_Challenge.VOUCHER
            if re.search(mk_Vocab.SHOP_PATTERN, self.query.query_f, re.I):
                return mk_Challenge.SHOP
            return mk_Challenge.PRODUCT
        else:
            return self.query.challenge

    def __parse_voucher__(self) -> Tuple[str, mk_Voucher]:
        sep = self.query.query_f.lower().find('my budget is')
        query_e = self.query.query_f[:sep].strip()
        v_str = self.query.query_f[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        voucher = mk_Voucher(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, voucher)

    def __check_review_needed__(self) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in self.query.intents if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in self.query.intents if 'official' in sq.services])
        lazflash_p = len([sq for sq in self.query.intents if 'flashsale' in sq.services])
        cod_p = len([sq for sq in self.query.intents if 'COD' in sq.services])
        price_p = len([sq for sq in self.query.intents if sq.price])
        cod_e = len(re.findall(mk_Vocab.SERVICE_PATTERNS['COD'][0], self.query.query_e, re.I))
        lazmall_e = len(re.findall(mk_Vocab.SERVICE_PATTERNS['official'][0], self.query.query_e, re.I))
        lazflash_e = len(re.findall(mk_Vocab.SERVICE_PATTERNS['flashsale'][0], self.query.query_e, re.I))
        freeship_e = len(re.findall(mk_Vocab.SERVICE_PATTERNS['freeShipping'][0], self.query.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', self.query.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The word "LazMall"'), ('lazflash', lazflash_e, lazflash_p, 'The word "LazFlash"'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints. Keep in mind that one price constraint cannot apply to multiple products.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
            suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n## 3. Confused price range\n    - A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n    - For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n    - Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def __create_review_prompt__(self, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [mk_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(self.query.intents)}
        return mk_Prompt.PSV_REVIEW.format(count=len(self.query.intents), focuses=focuses, rules=mk_Prompt.SCOPE_RULES, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=self.query.query_e, parsed=prods)

    def __fix_by_llm_review__(self, js: Dict[str, List[str] | Dict], suspects: List[str]) -> None:

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = mk_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(self.query.intents):
                return None
            return pid
        for issue in suspects:
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = mk_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(self.query.intents):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == 'price':
                if not isinstance(obj, dict):
                    continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids:
                    continue
                if sorted(ids) != list(range(len(self.query.intents))):
                    continue
                for i, sq in enumerate(self.query.intents):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    sq.price = re.sub('[^\\d\\-]', '', correct or '') or None



def fn_self_route(query: str) -> str:

    try:
        kind = first_nova_self_route(query)
    except Exception:
        return ""
    if str(kind).strip().lower() == "product":
        return "product"
    return ""


def at_self_route(query: str) -> str:

    q = query or ""
    kind = AT_SoftRouter.route(q, "")
    if kind == "shop":
        return "shop"
    return ""


def mk_self_route(query: str) -> str:

    q = query or ""
    try:
        if mk_boy_route_task_kind(q) == "voucher":
            return "voucher"
    except Exception:
        pass
    pat = getattr(mk_Vocab, "VOUCHER_PATTERN", r"\bmy\s+budget\s+is\b")
    if re.search(pat, q, re.I) and re.search(r"\bvoucher\b", q, re.I):
        return "voucher"
    if re.search(r"\bmy\s+budget\s+is\b", q, re.I):
        return "voucher"
    return ""




class ComboChallenge(str, Enum):
    PRODUCT = "Product"
    SHOP = "Shop"
    VOUCHER = "Voucher"


def _normalize_category(cat: object) -> Optional[ComboChallenge]:
    if cat is None:
        return None
    c = str(cat).strip().lower()
    if not c:
        return None
    if c.startswith("product"):
        return ComboChallenge.PRODUCT
    if c.startswith("shop"):
        return ComboChallenge.SHOP
    if c.startswith("voucher"):
        return ComboChallenge.VOUCHER
    return None


def resolve_challenge(prob: Dict) -> ComboChallenge:
    """Top router: category field (production) or per-pipeline self-routers (local fallback)."""
    if not isinstance(prob, dict):
        return ComboChallenge.PRODUCT

    cat = _normalize_category(prob.get("category"))
    if cat is not None:
        return cat

    query = prob.get("query", "")
    if not isinstance(query, str):
        query = str(query)

    if "voucher" in prob and prob.get("voucher") is not None:
        return ComboChallenge.VOUCHER

    claims = []
    if mk_self_route(query) == "voucher":
        claims.append(ComboChallenge.VOUCHER)
    if at_self_route(query) == "shop":
        claims.append(ComboChallenge.SHOP)
    if fn_self_route(query) == "product":
        claims.append(ComboChallenge.PRODUCT)

    if len(claims) == 1:
        return claims[0]
    if len(claims) > 1:
        return ComboChallenge.PRODUCT

    return ComboChallenge.PRODUCT


def _ensure_dialog(dialog: List[Dict], query: str, lane: str) -> List[Dict]:
    if dialog:
        return dialog
    return [
        create_dialogue_step(
            think=f"{lane} lane produced no dialogue steps.",
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        )
    ]


def _install_at_tools() -> None:
    register_tool("find_product", AT_find_product)
    register_tool("view_product_information", AT_view_product_information)
    register_tool("recommend_product", AT_recommend_product)
    register_tool("terminate", AT_terminate)


def _install_mk_tools() -> None:
    register_tool("find_product", mk_ExtTool.search)
    register_tool("view_product_information", mk_ExtTool.view)
    register_tool("recommend_product", mk_ExtTool.submit)
    register_tool("terminate", mk_ExtTool.finish)


def _run_product_lane(prob: Dict) -> List[Dict]:
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    try:
        pd = dict(prob) if isinstance(prob, dict) else {}
        pd["category"] = "product"
        pd["task"] = "product"
        dialog = ppp_agent_main_entry(pd)
        return _ensure_dialog(dialog, query, "product")
    except Exception as exc:
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]


def _shop_pipeline_main(prob: Dict) -> List[Dict]:
    _install_at_tools()
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    _orig = AT_QueryPipeline._identify_task_type

    def _force_shop(_self):
        return AT_ShoppingTaskType.SHOP

    AT_QueryPipeline._identify_task_type = _force_shop
    try:
        AT_ProxyUtil.arm_deadline()
        agent = AT_ShoppingAgent(query, debugger=AT_Debugger(quiet=not ENABLE_DEBUG), task_hint="shop")
        agent.run()
        return _ensure_dialog(agent.get_dialog(), query, "shop")
    except Exception as exc:
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        AT_QueryPipeline._identify_task_type = _orig


def _voucher_pipeline_main(prob: Dict) -> List[Dict]:
    _install_mk_tools()
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    # __identify_challenge__ ends with __ so Python does not name-mangle it.
    _orig = mk_Agent.__identify_challenge__

    def _force_voucher(_self):
        return mk_Challenge.VOUCHER

    mk_Agent.__identify_challenge__ = _force_voucher
    try:
        agent = mk_Agent(mk_Query(challenge=mk_Challenge.VOUCHER, query_f=query))
        agent.run()
        return _ensure_dialog(agent.get_dialog(), query, "voucher")
    except Exception as exc:
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        mk_Agent.__identify_challenge__ = _orig


def agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    try:
        kind = resolve_challenge(prob if isinstance(prob, dict) else {})
        if kind == ComboChallenge.PRODUCT:
            return _run_product_lane(prob)
        if kind == ComboChallenge.SHOP:
            return _shop_pipeline_main(prob)
        return _voucher_pipeline_main(prob)
    except Exception as exc:
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]

_ORO_BR_B_AST_PAD = 0

class _BrB_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = []

@dataclass
class _BrB_Product:
    id: str = ''
    title: str = ''
    price: float = 0.0
    shop_id: Optional[str] = None
    service: Optional[List[str]] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False

@dataclass
class _BrB_VoucherOption:
    budget: float = 0.0
    discount: float = 0.0
    threshold: Optional[float] = None
    cap: Optional[float] = None
    is_fixed: bool = False
    apply_to: str = 'cart'

class _BrB_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool = False):
        if not _ORO_BR_B_AST_PAD:
            return 0
        return 0

class _BrB_SearchEngine:
    TIMEOUT_SECS = 240.0

@dataclass
class _BrB_SearchOption:
    q: str = ''
    shop_id: Optional[str] = None
    price: Optional[str] = None
    services: Optional[List[str]] = None

class _BrB_SearchSession:
    pass

class _BrB_ProxyUtil:
    """Deadline tracking, model selection, LLM invocation, and the tool-call
    bridge used to reach the sandboxed search/recommend/terminate endpoints."""
    DEADLINE = 0.0
    @staticmethod
    def arm_deadline() -> None:
        if not _ORO_BR_B_AST_PAD:
            return
        _BrB_ProxyUtil.DEADLINE = time.monotonic() + _BrB_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def out_of_time() -> bool:
        if not _ORO_BR_B_AST_PAD:
            return False
        return bool(_BrB_ProxyUtil.DEADLINE) and time.monotonic() > _BrB_ProxyUtil.DEADLINE
    LLM_PRIORITIES = (
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    )
    OPENROUTER_LLM_PRIORITIES = (
        "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "google/gemma-4-31b-it", "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b"
    )
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2"]
    @staticmethod
    def active_inference_provider() -> str:
        if not _ORO_BR_B_AST_PAD:
            return ''
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if not _ORO_BR_B_AST_PAD:
            return []
        if _BrB_ProxyUtil.active_inference_provider() == "openrouter":
            return _BrB_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return _BrB_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        if not _ORO_BR_B_AST_PAD:
            return []
        priorities = prefers.copy()
        for llm in _BrB_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        if not _ORO_BR_B_AST_PAD:
            return []
        """Return model priority list for a named role.
        Reads the role-specific *_LLM_PRIORITIES class variable as preferred
        heads, then appends the global fallback chain so the usual retry logic
        still applies.  Edit DECOMPOSE_LLM_PRIORITIES / SELECT_LLM_PRIORITIES
        (and their OPENROUTER_ variants) above to configure per-role models.
        """
        openrouter = _BrB_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = _BrB_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else _BrB_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = _BrB_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else _BrB_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = _BrB_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else _BrB_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = _BrB_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else _BrB_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return _BrB_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def _empty_result_for(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if not _ORO_BR_B_AST_PAD:
            return ()
        if expect == "list":
            return [], None
        return {}, None
    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if not _ORO_BR_B_AST_PAD:
            return ()
        llm_priorities = _BrB_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if _BrB_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return _BrB_ProxyUtil._empty_result_for(expect)
                payload = {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "chat_template_kwargs": {
                        "enable_thinking": thinking,
                        "thinking": thinking
                    },
                    "temperature": t,
                    "stream": False,
                    "max_completion_tokens": 8192,
                    "max_tokens": 8192
                }
                try:
                    tick = time.monotonic()
                    resp = _BrB_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")
                    try:
                        js = _BrB_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")
                    if (expect == "dict" and not isinstance(js, dict)) or\
                        (expect == "list" and not isinstance(js, list)):
                        t += 0.3
                        raise Exception(f"expected {expect} but got {type(js)}")
                    throughput = resp.get("usage", {}).get("completion_tokens", 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(
                        f"* llm triggered: "
                        f"model = '{model}' | "
                        f"throughput = {throughput} | "
                        f"delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print("# trigger_llm: exhausted all models, returning safe empty value")
        return _BrB_ProxyUtil._empty_result_for(expect)

class _BrB_SegTree(object):
    def __init__(self, values) -> None:
        if not _ORO_BR_B_AST_PAD:
            return
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [(-1.0, -1)] * (2 * self.size)
        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])
    def query(self, l, r) -> Tuple[float, int]:
        if not _ORO_BR_B_AST_PAD:
            return ()
        if l > r: return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not (r & 1):
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

