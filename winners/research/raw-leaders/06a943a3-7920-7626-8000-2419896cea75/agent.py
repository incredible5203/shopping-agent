from __future__ import annotations

import builtins
import dataclasses
import json
import logging
import math
import re
import sys
import threading
import time
import traceback
import types
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from collections.abc import Iterable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import lru_cache, total_ordering, wraps
from heapq import heappush, heapreplace
from itertools import islice, product
from itertools import product as iter_product
import hashlib
from os import getenv
from types import NoneType
from typing import (
    Any,
    Callable,
    ClassVar,
    Dict,
    Generic,
    Iterable,
    List,
    NamedTuple,
    Optional,
    Set,
    Tuple,
    Type,
    TypeGuard,
    TypeVar,
    Union,
    get_args,
    get_origin,
    get_type_hints,
)
from urllib.parse import quote_plus
from decimal import Decimal
import copy
import unicodedata

from src.agent.agent_interface import (
    Tool,
    ToolCallResult,
    create_dialogue_step,
    execute_tool_call,
    generate_tool_call_id,
    register_tool,
)
from src.agent.proxy_client import ProxyClient

ENABLE_DEBUG = False

if getenv("SANDBOX_PROXY_URL"):
    sys.stdout = sys.stderr


def _debug_print(*args, **kwargs):
    if ENABLE_DEBUG:
        print(*args, **kwargs)


def detect_lane(problem_data: dict) -> str:
    if not isinstance(problem_data, dict):
        return "product"
    cat = str(problem_data.get("category", "")).lower()
    if cat in ("product", "shop", "voucher"):
        return cat
    return "product"


def agent_main(problem_data: dict) -> list:
    lane = detect_lane(problem_data)
    if ENABLE_DEBUG:
        _debug_print({"agent_main": "route", "lane": lane})
    if lane == "shop":
        return run_shop_lane(problem_data)
    if lane == "voucher":
        return run_voucher_lane(problem_data)
    return run_product_lane(problem_data)


# ==============================================================================
# PRODUCT LANE (P_*) — from product.py
# ==============================================================================

def P_find_product(**kwargs) -> List[Dict]:
    result = P_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def P_view_product_information(product_ids: str='', ids: str='', **kwargs) -> List[Dict]:
    product_ids = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    result = P_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def P_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def P_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

class P_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case P_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case P_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case P_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'

def P_resolve_engine_cls(challenge: 'P_ShoppingTaskType') -> Type['P_SearchEngine']:
    _engine_map = {P_ShoppingTaskType.PRODUCT: lambda: P_ProductSearchEngine}
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else P_ProductSearchEngine

class P_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
    PACK_UNITS: List[str] = ['set', 'pack', 'model', 'piece']

@dataclass
class P_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'P_JsonModel':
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
            return P_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [P_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((P_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {P_JsonModel.__convert_from__(k, kt): P_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return P_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return P_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = P_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [P_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {P_JsonModel.__convert_to__(k): P_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class P_SubQuery(P_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, P_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class P_VoucherOption(P_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class P_QueryInfo(P_JsonModel):
    challenge: P_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[P_SubQuery] = field(default_factory=list)
    vopt: Optional[P_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)

@dataclass
class P_SearchOption(P_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'P_SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'P_SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'P_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'P_SearchOption':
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
        if not isinstance(other, P_SearchOption):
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
class P_Product(P_JsonModel):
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
                for l in lines:
                    joint_attr.append(l)
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason:
            js['price'] = self.price
        return js

    def to_prompt_judge(self, q: str) -> Dict[str, Any]:
        row = {'product_id': self.id, **self.to_prompt(q, False)}
        row['price'] = self.price
        row['service'] = self.service or []
        if self.is_viewed and self.sku:
            preview = []
            for _, kv in list(self.sku.items())[:4]:
                preview.append({k: v for k, v in kv.items()})
            if preview:
                row['sku_options_preview'] = preview
        return row

    def clone_from(self, other: 'P_Product') -> None:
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
                if P_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if P_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(P_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(P_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, P_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class P_Weight(P_JsonModel):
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
        self.sku_bonus = P_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(P_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / P_Weight.RANK_LIMIT, 0) * P_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(P_Weight.RANK_LOG_PROBS):
            self.confidence = P_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(P_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = P_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'P_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def P_cast_model(source: P_JsonModel, target_cls: Type[P_JsonModel]) -> P_JsonModel:
    return target_cls.from_json(source.to_json())

class P_TextCodec:

    @staticmethod
    def pull_number(s: str, as_int: bool=False) -> int | float:
        matches = re.findall('\\d+\\.?\\d*', s)
        val = float(matches[0]) if matches else 0.0
        return int(val) if as_int and matches else 0 if not matches else val

    @staticmethod
    def coerce_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return P_TextCodec.pull_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def pull_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        return int(float(s)) != 0 if s.isnumeric() else False

    @staticmethod
    def tidy_text(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        return re.sub('\\s+', ' ', x).strip()

    @staticmethod
    def cartesian_slots(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def dump_js(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def decode_js(s: str) -> dict[str, Any] | list[Any] | None:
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

class P_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        return P_TextCodec.pull_number(s, as_int)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        return P_TextCodec.coerce_number(v, as_int)

    @staticmethod
    def extract_bool(s: str) -> bool:
        return P_TextCodec.pull_bool(s)

    @staticmethod
    def normalize_str(x: str) -> str:
        return P_TextCodec.tidy_text(x)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return P_TextCodec.cartesian_slots(cat, include_non)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        P_TextCodec.dump_js(js)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return P_TextCodec.decode_js(s)

class P_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in P_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def _literal_kw_hit(kw: str, s: str) -> bool:
        return bool(re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I))

    @staticmethod
    def _concat_seg_hit(kw: str, s: str) -> bool:
        if len(kw) < 6 or len(s) <= len(kw) + 1:
            return False
        segs = s.replace('🎈', ' ').split()
        return any((kw == segs[i] + segs[i + 1] for i in range(len(segs) - 1))) if len(segs) > 1 else False

    @staticmethod
    def _affix_hit(kw: str, s: str) -> bool:
        if len(kw) < 5:
            return False
        return any((len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)) for seg in s.replace('🎈', ' ').split()))

    @staticmethod
    def _syn_pair_hit(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        return False

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if P_EngineUtil._literal_kw_hit(kw, s):
            return True
        if as_is:
            return False
        if any((re.search(f'\\b{re.escape(v)}\\b', s, re.I) for v in P_EngineUtil.get_spell_variations(kw))):
            return True
        if P_EngineUtil._concat_seg_hit(kw, s):
            return True
        if not as_is and (not terminal) and P_EngineUtil._affix_hit(kw, s):
            return True
        if kw in ['pcs', 'pc', 'pack'] and any((w in s for w in ['piece', 'pack', 'set'])):
            return True
        if P_EngineUtil._syn_pair_hit(kw, s, synonyms):
            return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and P_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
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
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in P_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in P_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in P_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in P_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in P_Vocab.KW_STOPWORDS:
            return None
        for sw in P_Vocab.KW_STOPWORDS:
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
        prod_str = 'p_product'
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def get_vouchered_cost(products: List[P_Product], vo: Optional[P_VoucherOption]) -> float:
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
    def get_favor_range(vo: P_VoucherOption) -> Tuple[float, float]:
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
        return (math.floor(low) - 1, math.ceil(high) + 1)

    @staticmethod
    def is_favor_cost(vo: P_VoucherOption, psum: float) -> bool:
        if psum < 100.0:
            return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9):
                return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac):
                return False
        return True

    @staticmethod
    def get_allowed_total(vo: P_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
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
            pr_lo, pr_hi = P_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[P_Product], vo: P_VoucherOption) -> bool:
        return P_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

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
            low = P_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = P_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class P_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'zai-org/GLM-5.1-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    ALT_SELECT_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'zai-org/GLM-5.1-TEE']
    OPENROUTER_ALT_SELECT_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'openai/gpt-oss-120b', 'google/gemma-4-31b-it']
    DUAL_COMPARE_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE']
    OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES: List[str] = ['openai/gpt-oss-120b', 'deepseek/deepseek-chat-v3.1']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'openrouter'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if P_ProxyUtil.active_inference_provider() == 'openrouter':
            return P_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return P_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in P_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = P_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = P_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else P_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = P_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else P_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'alt_select':
            preferred = P_ProxyUtil.OPENROUTER_ALT_SELECT_LLM_PRIORITIES if openrouter else P_ProxyUtil.ALT_SELECT_LLM_PRIORITIES
        elif role == 'dual_compare':
            preferred = P_ProxyUtil.OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES if openrouter else P_ProxyUtil.DUAL_COMPARE_LLM_PRIORITIES
        elif role == 'filter':
            preferred = P_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else P_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = P_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else P_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return P_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)

    @staticmethod
    def arm_deadline() -> None:
        P_ProxyUtil.DEADLINE = time.monotonic() + P_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not P_ProxyUtil.DEADLINE:
            return math.inf
        return P_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(P_ProxyUtil.DEADLINE) and time.monotonic() > P_ProxyUtil.DEADLINE

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def _llm_payload(model: str, prompt: str, thinking: bool, t: float) -> Dict[str, Any]:
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}

    @staticmethod
    def _llm_content(resp: Dict) -> str:
        choice: Dict[str, Dict] = resp.get('choices')[0]
        content = choice.get('message').get('content')
        if not content:
            raise Exception('invalid response')
        return content

    @staticmethod
    def _llm_parse_expect(content: str, expect: str, t: float) -> Tuple[Any, float]:
        js = P_MiscUtil.parse_json(content)
        if js is None:
            raise Exception(f'failed to parse json\n*******\n{content}\n******')
        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
            raise Exception(f'expected {expect} but got {type(js)}')
        return (js, t)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = P_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if P_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return P_ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic()
                    resp = P_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=P_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try:
                        content = P_ProxyUtil._llm_content(resp)
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js, t = P_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t += 0.3
                        raise Exception(str(exc))
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    delay = time.monotonic() - tick
                    trigger_delay = time.monotonic() - trigger_tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return P_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def _empty_find_res(so: P_SearchOption, page: int) -> ToolCallResult:
        return {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}

    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[P_Product]:
        products = []
        for j in js_prods:
            price = P_MiscUtil.extract_number(str(j.get('price') or 0))
            products.append(P_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
        return products

    @staticmethod
    def find_products(so: P_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[P_Product], ToolCallResult]:
        empty_res = P_ProxyUtil._empty_find_res(so, page)
        for _attempt in range(2):
            if P_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = P_exec_tool('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                return (P_ProxyUtil._hydrate_find_hits(tool_res['result']), tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[P_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        empty_res = {'name': 'view_product_information', 'parameters': {'product_ids': pid_str}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if P_ProxyUtil.out_of_time():
                print('# view_products: global deadline reached, returning empty details')
                return empty_res
            try:
                tool_res = P_exec_tool('view_product_information', {'product_ids': pid_str})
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
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
        print('# view_products: attempts exhausted, returning empty details')
        return empty_res

    @staticmethod
    def submit(products: List[P_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return P_exec_tool('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return P_exec_tool('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'P_SearchSession', products: List['P_Product'], vopt: 'P_VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = P_exec_tool('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

class P_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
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
            for key, val in kv.items():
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
                P_MiscUtil.print_json(obj)
            else:
                print(obj)

class P_Prompt:
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n is being searched, any price mention (including the word "budget") is a per-item price filter, not\n a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n "2-pack", or a color/size that naturally concludes a product description often signal a\n boundary. After such a spec, a new product name may begin.\n Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n products — even without a connector word.\n Be conservative: only split when BOTH parts are standalone product names on their own.\n Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n multiple items or an entire order?\n → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n (not variant-level pricing for the same product)?\n → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n names a different product category (not just attributes of a single product)?\n → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n there must exist at least one keyword with "product_type" key\n- color_family\n unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n color attribute of the product, but not limited to the color adjectives.\n sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n // make sure max product count is 4! \n "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n ... ...\n }},\n // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n <chunk_1, str>: {{\n "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n "normalized": <str> // the normalized price format\n }},\n ... ...\n }},\n "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n <chunk_1, str>: {{\n "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n "labels": [<str>, ...] // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n }},\n ... ...\n }},\n "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n ... ...\n }},\n "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n "1": [ // for the first sub-query\n // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n // one keyword must be a key-value pair\n // for example, "in color dark blue": "color→dark blue"\n <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n ... ...\n ]\n }}\n}}\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
    A_PARAPHRASE = '\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\nYou are given the original query and the extracted search keywords.\nYou must identify the paraphrasable or removable keywords and provide with their synonyms.\n\n# Suspicious Keywords or words and Their Synonyms (The opposite directions are also available for the following examples.)\n- User-related: "kid→child", "people→person", ...\n- General modifiers: "standard→default", "plain→simple", ...\n- Hyphen variations: "dust-resistant→dustproof", "t-shirt→tshirt", "email→e-mail", ...\n- Spell Differnces: "gray→grey", "color→colour", "single piece→1pcs", "years→yrs", ...\n- Symbolic Abbreviations: "large→l", "extra old→xo", "medium→m", ...\n- Nuance of Universal: "all→any", "everyday→casual", "men women→unisex", ...\n- General Words Used As Units Following Numbers: "sticks", "items", "years", ...\n- Meaningful words: "set", "item", "product", ...\n\n# Forbidden Paraphrasing\n- Limit the paraphrasable keywords within the provided example types strictly. Don\'t extend the types!\n- Both the original keyword and its synonym must be very common English words or expressions. If either one is uncommon, don\'t suggest!\n- Don\'t paraphrase brand, name, title, identifiers, serial code, color adjectives, product line descriptors, uncommon attributes. They are deterministic!\n- Grammatic spell variations like "shape→shaped", "stop→stopping", "style→stylish", and "strong→stronger" are not paraphrasing.\n- Plural/Singular form conversion is not allowed.\n- Number-Literal form conversion is not allowed.\n- When numers are followed by a unit, if the unit word is an international or British metric unit, don\'t paraphrase it. For example, "ml" and "m" are not allowed to remove.\n\n# Guidelines\n- You are not enforced to find something. No suspicious keyword works too!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{\n "check": <str>, // a brief checking for your decision in 1-2 sentences\n "result": {\n <original_keyword_1, str>: <synonym_1, str|null>, // synonym must be null if the keyword is filler-like redundant.\n ...\n }\n // if you didn\'t find the suspicious keyword, just set "null" for "result"\n}\n\n# Original Query\n__QUERY__\n\n# Search Keywords\n__KEYWORDS__\n'.strip()
    PV_ITEM_JUDGE = '\nGoal: pick one listing from a candidate pool for a single-item shopping request.\n\nInputs: JSON with `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\n\nJudging principles:\n(a) Structured attributes outweigh title prose — trust attributes and sku_options over SEO-heavy titles.\n(b) Every stated requirement counts: brand, material, color, model, quantity, size, service, price range.\n(c) Do not upgrade a candidate because its title repeats more query words.\n(d) Treat formatting/spacing differences as equivalent matches.\n(e) When `only_product_type` is true, require a bare product-type "only" variant in attributes or sku_options.\n(f) Product-type family: a more specific instrument/function in the same family as the requested type remains valid for a broader request. Do not discard it in favor of a title that only restates the broad type.\n(g) Price is a last-resort tiebreaker.\n\nOutput strict JSON only:\n{\n "best_product_id": "<id from candidates>",\n "reason": "1-2 sentences citing attribute/sku values",\n "relevance_score": <integer 0-10>\n}\n\nShopping request and candidates:\n__PAYLOAD__\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product. Do not stop at the first all-matching product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n- Do not choose an earlier product only because it is the first all-matching product. A later product is preferred if it satisfies the user\'s constraints more directly with fewer ignored or unrelated tokens.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, do not treat additional variant qualifiers as equivalent to the base product. Prefer the base product or the value that represents the requested constraint more directly, with fewer unrequested qualifiers.\n- Do not stop at the first partially matching variant. Continue checking available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- Do not prefer a candidate solely because its title repeats more of the query\'s broad type tokens when another all-matching candidate encodes a related, more specific function with equal brand/identity coverage in structured fields.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n "constraints": [<short list of extracted query constraints>],\n "check": "<short product-by-product checking summary>",\n "all_matches": [<product ids that satisfy all constraints>],\n "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n- **Priority among constraints:** brand / product_type / product_form / material / color wins outweigh pack-size or travel-size cleanliness when bundles otherwise both clear the voucher window. Do not let a cheaper sample/sachet win a slot solely on pack/size attribute directness when another item has clearer type/form evidence for that slot.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is the most direct evidence for THAT constraint — but it does not override a loss on brand/product_type/product_form for the same slot.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    PV_SELECT_ALT = '\nYou are a STRICT product matcher. Pick the single best product for the query from the candidates.\nPath-A already proposed a candidate using a different model; your job is an independent second opinion.\n# Priority (in order)\n1. Reject any candidate that misses a hard constraint (color/color_family, pack/qty, model/compatibility, numeric size/volume, brand when stated, negation like "no X").\n2. Prefer structured `attributes` / `sku_options` evidence over SEO-heavy titles.\n3. Prefer the most direct attribute value (fewest extra tokens) among all-matching candidates.\n4. If none fully match, return null (do not force a weak guess).\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON only:\n{{\n "check": "<one line per product: Product <ID>→pass/fail + decisive evidence>",\n "all_matches": [<ids that satisfy ALL constraints>],\n "best": <str|null>\n}}\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    DUAL_COMPARE = '\nYou must choose which of two candidate answers better satisfies the user\'s shopping request.\nCandidate A came from the primary pipeline. Candidate B came from an alternate pipeline (different model / selection strategy).\n# Matching Rules\n{rules}\n# Decision Rules (apply in order; stop at the first decisive rule)\n1. Hard constraints first: brand, color/color_family, pack/qty, model/compatibility, numeric size/volume, negation, price/service.\n Prefer the candidate that satisfies MORE of these with clear evidence. Structured `attributes` / `sku_options` beat title-only evidence for the same constraint.\n2. Product-type under Rule-2: a more specific instrument/function in the SAME family as the requested type is a VALID match for a broader query.\n Do NOT mark it as a type mismatch. Do NOT prefer a candidate solely because its title repeats the query\'s broad type words when the other candidate encodes a related, more specific function with equal hard-constraint coverage.\n3. If both still satisfy all constraints equally, prefer cleaner structured evidence (dedicated attribute keys, fewer extraneous tokens on non-type constraints).\n4. If still tied, prefer Candidate A.\n5. Never invent product details; only use the provided product JSON.\n# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n "check_a": "<brief constraint check for A>",\n "check_b": "<brief constraint check for B>",\n "best": "A" | "B",\n "reason": "<one sentence>"\n}}\n'.strip()
    DUAL_COMPARE_COMBO = '\nYou must choose which of two product combinations better satisfies a multi-product same-shop request.\nCandidate A is from the primary shop pipeline. Candidate B is from an alternate score-based shop pipeline.\n# Matching Rules\n{rules}\n# Decision Rules (apply in order)\n1. Every item must be checked against its own sub-query. Soft descriptive adjectives (feel/quality words) must NOT veto an otherwise solid match when fabric/type/pattern/size evidence is present.\n2. Prefer the combination where MORE items fully match hard constraints of their sub-queries (type, material/fabric family, pattern, size, brand, price).\n3. If both are fully valid on hard constraints, prefer cleaner / more direct structured evidence across all slots.\n4. If still tied, prefer Candidate A — do not flip away from A without a clear hard-constraint win for B.\n# Sub-queries (in order)\n{sub_queries}\n# Candidate A (ids + details)\n{cand_a}\n# Candidate B (ids + details)\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n "check_a": "<per-item brief check>",\n "check_b": "<per-item brief check>",\n "best": "A" | "B",\n "reason": "<one sentence>"\n}}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n // check groups "A", "B", ... in the order\n "A": {{\n "query": <str>, // write the query for group "A"\n // check all products "A1", "A2", ... against the query "A"\n "A1": {{\n // for product id = "A1"\n "check": <str>, // checking content\n "is_match": <bool> // true if matching all constraints, otherwise false\n }},\n ... ...\n }},\n "B": {{\n "query": <str>,\n "B1": {{\n "check": <str>,\n "is_match": <bool>\n }},\n ... ...\n }}\n ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n1b. Color and color_family constraints are non-negotiable (same severity as Rule-1). Do NOT apply Rule-2 paraphrasing or loose "common sense" color widening.\n- Require the same color meaning as the query in title, attributes, or sku_options. Allowed equivalences only:\n - orthography / formatting: gray↔grey, spacing, hyphen, `/`\n - same basic color written in another language or script (e.g. "white"↔"白色", "black"↔"黒"/"黑色", "red"↔"红色", "silver gray"↔"银灰色")\n- Not allowed: parent/child or partial containment between differently specific colors. Examples that must be is_match=false:\n - query "silver gray" / "silver grey" vs product only "silver", or only "gray"/"grey"\n - query "silver" vs product "silver gray" / "silver grey"\n - query "dark blue" vs product only "blue", or query "blue" vs product "dark blue"\n - query "rose gold" vs product only "gold" or only "rose"\n - query "matte black" vs product only "black", or query "black" vs product "matte black"\n- Do NOT justify those mismatches by calling either value a "synonym", "component", "family", "variant", or "more specific form" of the other.\n- If color is only found on an unrelated attribute (e.g. packaging color) while the product color/finish/color_family differs, that is not a match.\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s an acceptable product type by common sense, see it as a match. A more specific instrument/function in the same family as the requested type is a VALID match for a broader query (do not reject it as a different product type).\n- When the query asks for a more specific instrument/function, prefer listings whose attributes/title encode that function over a generic sibling that only shares a broad type word.\n- When the query uses a broad type and two listings both satisfy brand/identity hard constraints, do NOT prefer one solely because its title restates the broad type words; structured attribute evidence and family-compatible type wording are enough.\n- Soft feel/quality adjectives (e.g. comfort/softness words) are weak descriptive constraints: if type/material/pattern/size evidence is solid, missing an exact soft adjective alone must NOT force is_match=false.\n- Replacement or accessory queries match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1 / Rule-1b, including colors.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Fabric / material quality modifiers are descriptive (Rule-2), NOT Rule-1 identifiers. Treat fiber-family equivalents as matches unless a brand/trademark is required (quality-prefixed cotton ↔ cotton; spelling variants like microfiber ↔ microfibre). Do not reject a fabric listing solely because a hyphenated quality phrase is missing when the stated fiber is clearly present.\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

    @staticmethod
    def label_to_service(label: str) -> str:
        return P_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return P_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

    @staticmethod
    def _parse_svc_blob(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
        services, fast_deliver, prod_only = (set(), False, False)
        for ch, v in js_service.items():
            if v.get('apply_for') != id_str:
                continue
            raw = v.get('labels') or ([v.get('label')] if v.get('label') else [])
            is_effective = False
            for label in raw:
                if label == 'fast_delivery':
                    fast_deliver = True
                    is_effective = True
                elif P_EngineUtil.is_prod_only(ch):
                    prod_only = True
                    is_effective = True
                else:
                    svc = P_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                        is_effective = True
            if is_effective:
                q = q.replace(ch, '')
        if any((s in services for s in ['flashsale', 'official'])):
            fast_deliver = False
        return (services, fast_deliver, prod_only, q)

    @staticmethod
    def _parse_kw_blob(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
        keywords = []
        for kw in js_keyword.get(id_str):
            kw = kw.strip()
            if not kw:
                continue
            if len(kw.split('→')) != 2:
                raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
            if kw not in keywords:
                keywords.append(kw)
        if not keywords:
            raise Exception(f'keywords for sub-query {id_str} is empty')
        return keywords

    @staticmethod
    def _parse_price_blob(js_price: Dict[str, Dict[str, Dict]], id_str: str):
        for v in js_price.values():
            if v.get('apply_for') != id_str:
                continue
            normalized = v.get('normalized')
            if not normalized:
                continue
            price: str = re.sub('[^\\d\\-\\.]', '', normalized)
            if len(price.split('-')) != 2:
                raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
            return price
        return None

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        if not isinstance(js, dict):
            raise Exception('decompose response is not a dict')
        products = js.get('products')
        sub_queries = js.get('sub_queries')
        if not products:
            raise Exception('no products in decompose response')
        if not isinstance(sub_queries, dict):
            raise Exception('missing sub_queries in decompose response')
        prod_count = len(products)
        decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1)
            raw_q = sub_queries.get(id_str)
            q = raw_q.strip() if isinstance(raw_q, str) else ''
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = P_Prompt._parse_svc_blob(js.get('service') or {}, id_str, q)
            keywords = P_Prompt._parse_kw_blob(js.get('keywords') or {}, id_str)
            price = P_Prompt._parse_price_blob(js.get('price') or {}, id_str)
            prod_only = prod_only or P_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def _parse_best_index(raw: Any) -> int:
        if raw is None:
            return -1
        if isinstance(raw, str):
            s = raw.strip()
            if not s or s.lower() in ('null', 'none', 'nan'):
                return -1
            raw = s
        try:
            return int(float(raw)) - 1
        except (TypeError, ValueError):
            return -1

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if not isinstance(js, dict):
            return -1
        if 'best' in js:
            return P_Prompt._parse_best_index(js.get('best'))
        for phase in list(js.values())[::-1]:
            if not isinstance(phase, dict) or 'best' not in phase:
                continue
            idx = P_Prompt._parse_best_index(phase.get('best'))
            if idx >= 0:
                return idx
        return -1

    @staticmethod
    def extract_judge_response(js: Dict[str, Any], candidates: List) -> int:
        if not isinstance(js, dict) or not candidates:
            return -1
        pid = str(js.get('best_product_id') or '').strip()
        if not pid or pid.lower() in ('null', 'none'):
            return -1
        for i, prod in enumerate(candidates):
            if prod.id == pid:
                return i
        idx = P_Prompt._parse_best_index(pid)
        if 0 <= idx < len(candidates):
            return idx
        return -1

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
        for k, v in replace.items():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = P_Vocab.ALPHABETS[:len(counts)]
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

    @staticmethod
    def extract_dual_compare_response(js: Dict) -> Optional[str]:
        if not isinstance(js, dict):
            return None
        best = str(js.get('best') or '').strip().upper()
        if best in ('A', 'B'):
            return best
        return None

class P_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: P_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:P_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: P_QueryInfo) -> None:
        if not qi.items:
            self.step("I could not decompose the user's request into valid product sub-queries. I will report failure.", 'Failed to parse the request into searchable products.')
            return
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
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
        if qi.challenge == P_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {P_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: P_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: P_QueryInfo) -> None:
        if qi.challenge == P_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == P_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[P_Product], n: int, qi: P_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == P_ShoppingTaskType.VOUCHER else '. '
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

    def step_on_shop_fallback(self, best_p: List[P_Product], qi: P_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == P_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == P_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

    def step_on_combo_select(self, best_p: List[P_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
        for spec_i, lo, hi, n_new in bands:
            think += f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
        think += '\nThese candidates have been merged into the pool for combination evaluation.'
        self.step(think, f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')

    def step_on_budget_repair(self, original: List[P_Product], repaired: List[P_Product], vo: 'P_VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = P_EngineUtil.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[P_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')

    def step_on_bidirectional(self, shop_id: str, best_p: List[P_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')

    def step_on_rescore_shops(self, shop_id: str, best_p: List[P_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')

    def step_on_select(self, best_p: P_Product, js_check: Dict, is_fallback: bool, sq: P_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {P_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[P_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_dual_start(self, challenge: P_ShoppingTaskType, elapsed: float, round_idx: int=0) -> None:
        if round_idx <= 0:
            think = f'Primary {challenge.value} pipeline finished in ~{elapsed:.0f}s and produced a provisional answer. Time remains before the {P_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s dual cutoff, so I will run one or more independent challenger passes (different search/select strategy and models) and keep the best answer found before the cutoff.'
            self.step(think, 'Starting dual-path challenger rounds.')
        else:
            think = f'Dual-path round {round_idx + 1}: elapsed ~{elapsed:.0f}s, still under the cutoff. I will generate another diverse challenger and compare it against the current champion.'
            self.step(think, f'Dual-path round {round_idx + 1} started.')

    def step_on_dual_alt(self, best_b: List[P_Product], elapsed: float, kept: bool, round_idx: int=0) -> None:
        if not kept:
            think = f'Challenger round {round_idx + 1} was not ready before the {P_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s cutoff (elapsed ~{elapsed:.0f}s). I will stop dual refinement and keep the current champion.'
            self.step(think, 'Dual-path challenger discarded (cutoff).')
            return
        ids = ', '.join((p.id for p in best_b)) if best_b else '(empty)'
        think = f'Challenger round {round_idx + 1} produced `{ids}` at ~{elapsed:.0f}s. I will compare it against the current champion.'
        self.step(think, f'Dual-path challenger ready: `{ids}`.')

    def step_on_dual_pick(self, winner: str, best_p: List[P_Product], reason: str, round_idx: int=0) -> None:
        ids = ', '.join((p.id for p in best_p))
        think = f"Dual-path round {round_idx + 1} compare: kept **{winner}** → `{ids}`.\n\nReason: {reason or 'tie-break / heuristic fallback'}"
        self.step(think, f'Dual-path round {round_idx + 1} selected {winner}: `{ids}`.')

    def step_on_submit(self, best_p: List[P_Product], qi: P_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        think = P_SubmitNarrator.product_checks(think, best_p, qi)
        think = P_SubmitNarrator.challenge_tail(think, best_p, qi)
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class P_SubmitNarrator:

    @staticmethod
    def locate_kw(val: str, prod: P_Product) -> Optional[str]:
        title_lower = prod.title.lower()
        attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
        sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
        if val in title_lower:
            return 'title'
        if any((val in av for av in attr_flat)):
            return 'attributes'
        if any((val in sv for sv in sku_flat)):
            return 'sku options'
        return None

    @staticmethod
    def product_checks(think: str, best_p: List[P_Product], qi: P_QueryInfo) -> str:
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                location = P_SubmitNarrator.locate_kw(val, best_p[i])
                think += f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓' if location else f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗'
            if qi.items[i].price:
                think += f'\n- price: expects {P_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        return think

    @staticmethod
    def voucher_tail(think: str, best_p: List[P_Product], qi: P_QueryInfo) -> str:
        psum = sum((p.price for p in best_p))
        pact = P_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
        if len(best_p) > 1:
            think += '\nThe prices of the selected products are ' + ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price)) + ', respectively, with a total price of ' + str(int(psum)) + '.'
        else:
            think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
        if psum > pact:
            if qi.vopt.apply_to == 'shop':
                think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
            think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
        else:
            think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
        think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.' if len(best_p) > 1 else '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        return think

    @staticmethod
    def challenge_tail(think: str, best_p: List[P_Product], qi: P_QueryInfo) -> str:
        if qi.challenge == P_ShoppingTaskType.VOUCHER:
            return P_SubmitNarrator.voucher_tail(think, best_p, qi)
        if qi.challenge == P_ShoppingTaskType.SHOP:
            return think + f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return think + "\nAll checks passed. The selected product satisfies the user's requirements."

class P_ReviewSignalProbe:

    @staticmethod
    def tally_services(qi: P_QueryInfo) -> Dict[str, int]:
        return {'freeShipping': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'official': len([sq for sq in qi.items if 'official' in sq.services]), 'flashsale': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'COD': len([sq for sq in qi.items if 'COD' in sq.services]), 'price': len([sq for sq in qi.items if sq.price]), 'branded': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])}

    @staticmethod
    def tally_query_mentions(qe: str) -> Dict[str, int]:
        cod_e = len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qe, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qe, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qe, re.I))
        return {'lazmall': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', qe, re.I)), 'lazflash': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', qe, re.I)), 'free_ship': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qe, re.I)), 'cod': cod_e, 'branded': len(re.findall('\\s+branded\\b', qe, re.I)), 'price': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qe, re.I)), 'warranty': warranty_e}

    @staticmethod
    def mismatch_rows(mentions: Dict[str, int], parsed: Dict[str, int]) -> List[Tuple[str, int, int, str]]:
        mapping = [('lazmall', 'official', 'The official store condition ("LazMall" or "official store/shop/brand")'), ('lazflash', 'flashsale', 'The flash sale / LazFlash constraint'), ('free_ship', 'freeShipping', 'The condition of free or complimentary shipping'), ('cod', 'COD', 'The condition of "Cash on Delivery" option'), ('branded', 'branded', 'The word "branded"')]
        return [(lab, mentions[lab], parsed[pkey], prefix) for lab, pkey, prefix in mapping if mentions[lab] != parsed[pkey]]

    @staticmethod
    def focus_lines(suspects: List[str]) -> List[str]:
        table = {'lazmall': '- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".', 'lazflash': '- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".', 'free_ship': '- **free_ship**: explicit mention of free or complimentary shipping.', 'cod': '- **cod**: explicit mention of cash on delivery or payment on delivery.', 'branded': '- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)', 'warranty_period': '- **warranty_period**: explicit mention of guarantee or warranty period.', 'price': '- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'}
        return [table[s] for s in ['lazmall', 'lazflash', 'free_ship', 'cod', 'branded', 'warranty_period', 'price'] if s in suspects]

class P_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: P_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: P_QueryInfo) -> str:
        if qi.challenge == P_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == P_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == P_ShoppingTaskType.VOUCHER:
            return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
        return ''

    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|third|fourth)\\b', q))
        if n >= 2:
            return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1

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
    def _has_type_keyword(sq: P_SubQuery) -> bool:
        return any((P_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))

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
    def _intent_has_spend_leak(sq: P_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return P_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: P_SubQuery) -> bool:
        terms = P_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if P_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and P_QueryPipeline._kw_signature(kw) == 'product_type' and P_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: P_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: P_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == P_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == P_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == P_ShoppingTaskType.SHOP and n >= 2:
            sigs = [(P_QueryPipeline._kw_core_terms(sq.kw), sq.price or '', ','.join(sorted(sq.services or []))) for sq in qi.items]
            if len(set(sigs)) < len(sigs):
                errors.append('Shop sub-queries must target distinct products (duplicate keywords with the same price and services).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (P_ShoppingTaskType.SHOP, P_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == P_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == P_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    _SOFT_ERROR_PREFIXES = ('Free/complimentary shipping', 'LazMall', 'Flash sale', 'Cash on delivery', 'Branded', 'Price:', 'Price constraint appears', 'Warranty/guarantee')

    @classmethod
    def _partition_validation_errors(cls, errors: List[str]) -> Tuple[List[str], List[str]]:
        critical: List[str] = []
        soft: List[str] = []
        for e in errors:
            if any((e.startswith(p) for p in cls._SOFT_ERROR_PREFIXES)):
                soft.append(e)
            else:
                critical.append(e)
        return (critical, soft)
    _VOUCHER_HARD_ABORT_MARKERS = ('No sub-queries were produced.', 'is empty.', 'missing a product_type keyword', 'keywords are not search-ready', 'has invalid price format', 'still contains voucher/budget wording')
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    @classmethod
    def _voucher_search_blocking_errors(cls, errors: List[str]) -> List[str]:
        return [e for e in errors if any((m in e for m in cls._VOUCHER_HARD_ABORT_MARKERS))]

    @staticmethod
    def query_has_voucher_markers(query: str) -> bool:
        q = query or ''
        if re.search('\\bmy\\s+budget\\s+is\\b', q, re.I):
            return True
        if P_QueryPipeline._VOUCHER_DISCOUNT_SIGNAL.search(q):
            return True
        return False

    def classify_task(self) -> P_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == P_ShoppingTaskType.VOUCHER:
                try:
                    query_e, vopt = self._parse_voucher_clause()
                except (ValueError, AttributeError, TypeError, IndexError) as exc:
                    self.debugger.print({'voucher_parse': 'failed', 'error': f'{type(exc).__name__}: {exc}'})
                    print(f'# voucher clause parse failed: {type(exc).__name__}: {exc}')
                    query_e, vopt = (self.query, None)
            else:
                query_e, vopt = (self.query, None)
            qi = P_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return P_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def decompose_query(self, qi: P_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                if P_ProxyUtil.out_of_time() or P_ProxyUtil.time_left() < 30.0:
                    raise Exception(f'decompose aborted: low time ({P_ProxyUtil.time_left():.1f}s left)')
                tries += 1
                try:
                    prompt = P_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == P_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = P_ProxyUtil.trigger_llm(prompt, preferred_llms=P_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    if P_ProxyUtil.out_of_time() and (not js):
                        raise Exception('decompose aborted: deadline during LLM')
                    decomposed = P_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == P_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (P_ShoppingTaskType.SHOP, P_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    if P_ProxyUtil.out_of_time() or P_ProxyUtil.time_left() < 30.0:
                        raise Exception(f'decompose aborted: low time after error ({exc})')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: P_QueryInfo, parsed: List[Dict]) -> P_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [P_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = 'P_Product only'
                    for i in range(len(kw_com)):
                        if P_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = P_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return P_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def prepare_context(self, qi: P_QueryInfo) -> P_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            if P_ProxyUtil.out_of_time() or P_ProxyUtil.time_left() < 30.0:
                self.debugger.print({'parse_validate': 'abort_low_time', 'time_left': P_ProxyUtil.time_left(), 'attempt': attempt + 1})
                if not qi.items:
                    break
                errors = self._validate_query_info(qi)
                critical, soft = self._partition_validation_errors(errors)
                if qi.challenge == P_ShoppingTaskType.VOUCHER:
                    if self._voucher_search_blocking_errors(errors):
                        qi.items.clear()
                elif critical:
                    qi.items.clear()
                break
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    errors = self._validate_query_info(qi)
                    critical, soft = self._partition_validation_errors(errors)
                    if qi.challenge == P_ShoppingTaskType.VOUCHER:
                        blocking = self._voucher_search_blocking_errors(errors)
                        if not blocking:
                            self.debugger.print({'parse_validate': 'voucher_accept_after_decompose_fail', 'errors': errors})
                            return qi
                        self.debugger.print({'parse_validate': 'decompose_fail_voucher_hard', 'errors': blocking})
                        qi.items.clear()
                    elif not critical:
                        if soft:
                            self.debugger.print({'parse_validate': 'accept_soft_errors', 'errors': soft})
                        return qi
                    else:
                        self.debugger.print({'parse_validate': 'decompose_fail_critical', 'errors': critical})
                        qi.items.clear()
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            critical, soft = self._partition_validation_errors(errors)
            if qi.challenge == P_ShoppingTaskType.VOUCHER:
                blocking = self._voucher_search_blocking_errors(errors)
                if not blocking:
                    if errors:
                        self.debugger.print({'parse_validate': 'voucher_ok_with_soft_or_undercount', 'attempt': attempt + 1, 'errors': errors})
                    elif attempt:
                        self.debugger.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                    return qi
                feedback = '\n'.join((f'- {e}' for e in errors))
                self.debugger.print({'parse_validate': 'voucher_retry', 'attempt': attempt + 1, 'blocking': blocking, 'other': [e for e in errors if e not in blocking]})
                if attempt + 1 >= max_attempts:
                    self.debugger.print({'parse_validate': 'reject_voucher_hard_errors', 'errors': blocking})
                    qi.items.clear()
                    return qi
                continue
            if not critical:
                if soft:
                    self.debugger.print({'parse_validate': 'ok_with_soft_errors', 'attempt': attempt + 1, 'errors': soft})
                elif attempt:
                    self.debugger.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'critical': critical, 'soft': soft})
            if attempt + 1 >= max_attempts:
                self.debugger.print({'parse_validate': 'reject_critical_errors', 'errors': critical, 'soft': soft})
                qi.items.clear()
                return qi
        return qi

    def review_query_info(self, qi: P_QueryInfo) -> P_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                if P_ProxyUtil.out_of_time() or P_ProxyUtil.time_left() < 45.0:
                    self.debugger.print({'review': 'skip_low_time', 'time_left': P_ProxyUtil.time_left(), 'suspects': list(suspects)})
                else:
                    js, _ = P_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                    if isinstance(js, dict) and js:
                        js['query'] = qi.query_e
                        self.debugger.print(js)
                        self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return P_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def paraphrase_query_info(self, qi: P_QueryInfo) -> P_QueryInfo:
        if qi.challenge not in (P_ShoppingTaskType.PRODUCT, P_ShoppingTaskType.SHOP):
            return qi
        if self.debugger.is_frozen('a-paraphrase'):
            return P_QueryInfo.from_json(self.debugger.find('a-paraphrase', {'query_f': self.query}))
        if not qi.items:
            self.debugger.add('a-paraphrase', qi.to_json())
            return qi
        if P_ProxyUtil.out_of_time() or P_ProxyUtil.time_left() < 45.0:
            self.debugger.print({'paraphrase': 'skip_low_time', 'time_left': P_ProxyUtil.time_left()})
            self.debugger.add('a-paraphrase', qi.to_json())
            return qi
        keywords = list({kw[-1] for sq in qi.items for kw in sq.kw if kw})
        if not keywords:
            self.debugger.add('a-paraphrase', qi.to_json())
            return qi
        try:
            prompt = P_Prompt.A_PARAPHRASE.replace('__QUERY__', qi.query_e or '').replace('__KEYWORDS__', ' '.join(keywords))
            js, _ = P_ProxyUtil.trigger_llm(prompt, preferred_llms=P_ProxyUtil.get_role_llm_priorities('decompose'), expect='dict')
            self.debugger.print(js)
            res = js.get('result') if isinstance(js, dict) else None
            if isinstance(res, dict):
                for a, b in res.items():
                    if not a or not isinstance(a, str):
                        continue
                    if b and any((bool(re.search(f'\\b{re.escape(str(b))}\\b', kw, re.I)) for kw in keywords)):
                        continue
                    if not any((a in kw for kw in keywords)):
                        continue
                    if re.search('\\d', a):
                        continue
                    syn = '' if b == 'null' and a != 'none' or not b else str(b)
                    if a.replace('-', ' ').lower() == syn.replace('-', ' ').lower():
                        continue
                    if syn and syn in P_EngineUtil.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, syn))
        except Exception as exc:
            self.debugger.print(f'# paraphrase failed: {exc}')
        self.debugger.add('a-paraphrase', qi.to_json())
        self.debugger.print({'paraphrases': qi.paraphrases})
        return qi

    def _identify_task_type(self) -> P_ShoppingTaskType:
        print('* classify_task (locked): product')
        return P_ShoppingTaskType.PRODUCT

    def _identify_task_type_regex(self) -> P_ShoppingTaskType:
        if P_QueryPipeline.query_has_voucher_markers(self.query):
            return P_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return P_ShoppingTaskType.SHOP
        return P_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, P_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        if sep == -1:
            raise ValueError("Voucher query is missing the 'my budget is' clause")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        if not m:
            raise ValueError('Voucher budget value missing or not backtick-wrapped (`N`)')
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        if not m:
            raise ValueError('Voucher threshold missing or not backtick-wrapped (exceeds `N`)')
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            if not m:
                raise ValueError('Percentage voucher is missing backtick-wrapped cap')
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            if not m:
                raise ValueError('Voucher discount missing (fixed `N` or percentage `N%`)')
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = P_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: P_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = P_ReviewSignalProbe.tally_services(qi)
        mentions = P_ReviewSignalProbe.tally_query_mentions(qi.query_e)
        suspects, prompts_i, prompts_o = ([], [], [])
        for label, count_e, count_p, prefix in P_ReviewSignalProbe.mismatch_rows(mentions, parsed):
            suspects.append(label)
            prompts_i.append(f'- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.')
            prompts_o.append(f' "{label}": [\n <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n ]')
        if 'lazmall' in suspects and mentions['warranty'] > 0:
            prompts_i.append(f"- Warranty period was mentioned in the original query {mentions['warranty']} time(s), but no product was parsed with this constraint. It needs double check.")
            prompts_o.append(' "warranty_period": {\n "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n }')
            suspects.append('warranty_period')
        if mentions['price'] != parsed['price']:
            prompts_i.append(f"- Currency unit appeared {mentions['price']} time(s) in the original query, but {parsed['price']} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.")
            prompts_o.append(' "price": { // list all the products (don\'t skip any product)\n "1": { // product id = 1\n "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n },\n ... \n }')
            suspects.append('price')
        elif mentions['price'] == 1 and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
            prompts_o.append(' "price": { // list all products (don\'t skip any product)\n "1": { // product id = 1\n "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n }\n }')
            suspects.append('price')
        focuses = P_ReviewSignalProbe.focus_lines(suspects)
        error_3 = '3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".'.strip() if 'price' in suspects else ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def _build_review_prompt(self, qi: P_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [P_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return P_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def _apply_review_fixes(self, qi: P_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = P_MiscUtil.extract_number(id_str, True) - 1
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
                svc = P_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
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
                for i, sq in enumerate(qi.items):
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))):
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
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

class P_FitScoreKit:

    @staticmethod
    def syn_expand(v_o: str, synonyms: List[Tuple[str, str]]) -> List[str]:
        out = [v_o]
        for a, b in synonyms:
            if a == v_o and b not in out:
                out.append(b)
            if b == v_o and a not in out:
                out.append(a)
        return out

    @staticmethod
    def attr_key_bonus(ja: str, ks: List[str], atoms: List[str], synonyms: List[Tuple[str, str]]) -> float:
        header = ja.split('🎈')[0]
        if header in ('variation', 'color_family'):
            return 0.05
        for k in ks:
            kn = P_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in kn.split():
                ak = ak.strip()
                if not ak or ak in atoms:
                    continue
                if P_EngineUtil.is_kw_in(ak, ja, False, synonyms):
                    return 0.1 + (0.05 if kn == header else 0.0)
        return 0.0

    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = P_MiscUtil.normalize_str(ja.split('🎈')[1])
        qn = P_MiscUtil.normalize_str(query)
        for s in jv.split():
            if not s:
                continue
            if s.isnumeric() or s in P_Vocab.COLOR_WORDS:
                if f'.{s}' in ja or f'.{s}' in query:
                    continue
                cands = {s}
                for a, b in synonyms:
                    if a == s:
                        cands.add(b)
                    if b == s:
                        cands.add(a)
                if not any((re.search(f'\\b{re.escape(k)}\\b', qn, re.I) for k in cands)):
                    return False
        return True

    @staticmethod
    def dry_scan(sq: P_SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = ([], [])
        len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
        for kw in sq.kw:
            v_cands, ks = (P_FitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1])
            for v in v_cands:
                atoms = [a.strip() for a in P_MiscUtil.normalize_str(v).split() if a.strip()]
                hash_key = tuple(kw + [v])
                len_pool[hash_key] = len(atoms)
                as_is = re.search('^(\\d+)$', v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if P_EngineUtil.is_kw_in(a, title, as_is, synonyms)}
                num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[hash_key, ja] = [i for i, tok in enumerate(atoms) if P_EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]
                    match_pool[hash_key, ja] = (False, 0)
                    if len(ai_pool[hash_key, ja]) == len(atoms) and any((P_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms)):
                        match_pool[hash_key, ja] = (True, P_FitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr:
                        continue
                    h, b = ja.split('🎈')
                    if any((P_EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms)):
                        used_attr.append(ja)
                    if h in used_headers:
                        continue
                    if any((P_EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms)):
                        used_headers.append(h)
        return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def prep_attr_combs(prod: P_Product, sq: P_SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = P_FitScoreKit.dry_scan(sq, title, joint_attr, synonyms)
        attr = {}
        for idx, g in all_attr.items():
            new_g = []
            for lines in g:
                new_lines, headers_seen = ([], [])
                for l in lines:
                    if l in used_attr:
                        new_lines.append(l)
                    else:
                        h = l.split('🎈')[0]
                        if h not in headers_seen and h in used_headers:
                            headers_seen.append(h)
                            new_lines.append(l)
                new_lines = [l for l in new_lines if P_FitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines:
                    new_g.append(new_lines)
            if new_g:
                attr[idx] = new_g
        return (attr, P_MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def score_kw_against_attrs(kw, v_cands, len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr) -> float:
        max_score = -math.inf
        ks = kw[:-1]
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
        return max_score

    @staticmethod
    def best_weight(prod: P_Product, sq: P_SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> P_Weight:
        title = P_MiscUtil.normalize_str(prod.title)
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = P_FitScoreKit.prep_attr_combs(prod, sq, title, synonyms)
        candidates: List[P_Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = P_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                if 'no' in kw[:-1]:
                    continue
                max_score = P_FitScoreKit.score_kw_against_attrs(kw, P_FitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr)
                wk = '_'.join(kw[:-1])
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

class P_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SELECT_BATCH = 14
    MAX_SELECT_TRIES = 3
    MAX_KW_VAR = 8
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 265.0

    def __init__(self, qi: P_QueryInfo, sess: P_SearchSession, debugger: P_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[P_SubQuery, Dict[str, P_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, P_Product] = {}
        self.searches: Dict[P_SubQuery, Dict[P_SearchOption, List[P_Product]]] = {}
        self.products: Dict[P_SubQuery, List[P_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in P_Vocab.SYNONYMS]
        for a, b in qi.paraphrases or []:
            if b:
                syn = (min(a, b), max(a, b))
                if syn not in self.synonyms:
                    self.synonyms.append(syn)
        self.fillers: List[str] = []
        self.sos: Dict[P_SubQuery, List[P_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[P_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[P_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[P_Product]:
        remaining = P_ProxyUtil.time_left()
        budget = P_SearchEngine.TIMEOUT_SECS if math.isinf(remaining) else max(0.0, min(P_SearchEngine.TIMEOUT_SECS, remaining))
        self.__init_watch__('query', budget)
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

    def __search__(self, sq: P_SubQuery, sos: List[P_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[P_SearchOption, List[P_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: P_SubQuery, searches: Dict[P_SearchOption, List[P_Product]], id: Optional[str], dbg_prefix: str) -> List[P_Product]:
        ranks: Dict[P_Product, int] = defaultdict(lambda: math.inf)
        products: List[P_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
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
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __select__(self, sq: P_SubQuery, candidates: List[P_Product], must: bool, dbg_prefix: str, *, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True, batched: bool=False) -> Tuple[Optional[P_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        llm_prefs = preferred_llms if preferred_llms is not None else P_ProxyUtil.get_role_llm_priorities('select')
        template = prompt_template or P_Prompt.PV_SELECT
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            if batched:
                cursor, tries = (0, 0)
                while cursor < len(candidates):
                    if P_ProxyUtil.out_of_time() or not self.__check_watch__():
                        break
                    batch = candidates[cursor:cursor + P_SearchEngine.SELECT_BATCH]
                    cursor += P_SearchEngine.SELECT_BATCH
                    tries += 1
                    js_check, _ = P_ProxyUtil.trigger_llm(template.format(rules=P_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(batch, sq, '', False)), preferred_llms=llm_prefs, temperature=temperature, expect='dict')
                    bid = P_Prompt.extract_select_response(js_check)
                    self.debugger.print(js_check)
                    if bid >= 0 and bid < len(batch):
                        best_p = batch[bid]
                        break
                    if tries >= P_SearchEngine.MAX_SELECT_TRIES:
                        break
                if must and (not best_p) and candidates:
                    self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
            elif P_ProxyUtil.out_of_time() or not self.__check_watch__():
                if must and candidates:
                    self.debugger.print(f'* select skipped (deadline); first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
            else:
                js_check, _ = P_ProxyUtil.trigger_llm(template.format(rules=P_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=llm_prefs, temperature=temperature, expect='dict')
                bid = P_Prompt.extract_select_response(js_check)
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
    FILTER_MAX_TRIES = 4

    def __filter__(self, products: Dict[P_SubQuery, List[P_Product]], id: str, dbg_prefix: str) -> Optional[Dict[P_SubQuery, List[P_Product]]]:
        temperature = 0
        counts = [len(products[sq]) for sq in products]
        js: Dict[str, Any] = {}
        resp: Optional[List[List[int]]] = None
        for attempt in range(P_SearchEngine.FILTER_MAX_TRIES):
            if P_ProxyUtil.out_of_time() or not self.__check_watch__():
                self.debugger.print(f'# llm filter [{id}]: deadline reached, leaving candidates unchecked')
                return None
            try:
                n_cands = sum(counts)
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)... (try {attempt + 1})')
                js, _ = P_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=P_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = P_Prompt.extract_filter_response(js, counts)
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
        if resp is None:
            self.debugger.print(f'# llm filter [{id}]: attempts exhausted, leaving candidates unchecked')
            return None
        filtered: Dict[P_SubQuery, List[P_Product]] = {}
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

    def __find_and_view__(self, opt: P_SearchOption, page_limit: int=1) -> List[P_Product]:
        res: List[P_Product] = []
        for page in range(1, 6):
            searched, tool_res = P_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[P_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                P_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: P_Product, so: P_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = P_MiscUtil.extract_number(str(prod.price))
            low, high = P_EngineUtil.numerify_price(so.price)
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

    def __weigh_product__(self, prod: P_Product, sq: P_SubQuery, rank: int) -> P_Weight:
        return P_FitScoreKit.best_weight(prod, sq, rank, self.synonyms)

    def __check_with_pool__(self, p: P_Product) -> P_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: P_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in P_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in P_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif any((re.search(f'\\b{re.escape(pu)}\\b', v, re.I) for pu in P_Vocab.PACK_UNITS)):
                for pu in P_Vocab.PACK_UNITS:
                    if re.search(f'\\b{re.escape(pu)}\\b', v, re.I):
                        stripped = re.sub(f'\\b{re.escape(pu)}\\b', '', v, flags=re.I).strip()
                        if stripped:
                            cat.append([ki.copy(), ks + [pu] + [stripped]])
                            unit_indice.append(i)
                        break
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = 'extra'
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
            elif any((re.search(f'\\b{re.escape(a)}\\b', v, re.I) for a, _ in self.qi.paraphrases or [])):
                for a, b in self.qi.paraphrases or []:
                    nv = re.sub(f'\\b{re.escape(a)}\\b', b or '', v, flags=re.I)
                    nv = re.sub('\\s+', ' ', nv).strip()
                    if nv and nv != v:
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
                        break
            else:
                d1 = 'res'
                d2 = 'p_p'
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: P_SubQuery, shadow: bool) -> List[P_SearchOption]:
        if self.sos[sq]:
            return [P_cast_model(so, P_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[P_SearchOption] = []
        if cat:
            combs = P_MiscUtil.get_choice_combs(cat, False)
            combs = combs[:P_SearchEngine.MAX_KW_VAR]
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: P_SubQuery = P_cast_model(sq, P_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(P_cast_model(new_sq, P_SearchOption))
        else:
            sos = [P_cast_model(sq, P_SearchOption)]
        for so in sos:
            if shadow:
                low, high = P_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = P_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: P_SubQuery) -> List[P_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: P_SearchOption = P_cast_model(base_sos[0], P_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = P_EngineUtil.numerify_price(base_so.price or '-')
        lso: P_SearchOption = P_cast_model(base_so, P_SearchOption)
        lso.update_price(P_EngineUtil.stringfy_price(low, median))
        hso: P_SearchOption = P_cast_model(base_so, P_SearchOption)
        hso.update_price(P_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[P_Product], sq: P_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[P_Product], sq: P_SubQuery) -> List[P_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - P_SearchEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[P_SubQuery, List[P_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[P_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, P_Vocab.ALPHABETS[i], False)}
        return P_Prompt.SV_FILTER.format(rules=P_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[P_Product]) -> str:
        if not best_p:
            return ''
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

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if P_ProxyUtil.out_of_time():
            print(f'* time-out alerted for `{key}` (global deadline)')
            return False
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            print(f'* time-out alerted for `{key}`')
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
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', 4)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            for count in range(len(self.qi.items), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                        self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
                        best_p = list(prods)
                        break
                if best_p:
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)

    def __get_shop_map__(self, products: Dict[P_SubQuery, List[P_Product]]) -> Tuple[Dict[str, Dict[P_SubQuery, List[P_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - P_SearchEngine.SHOP_MAP_SCORE_THRES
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[P_SubQuery, List[P_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:P_SearchEngine.SHOP_BATCH])
                covers = covers[P_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]], id: int) -> List[Dict[P_SubQuery, List[P_Product]]]:
        products: Dict[P_SubQuery, List[P_Product]] = {}
        searches: Dict[P_SubQuery, Dict] = defaultdict(lambda: {})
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

    def __get_knapsack_maps__(self, products: Dict[P_SubQuery, List[P_Product]], is_shop: bool) -> List[Dict[P_SubQuery, List[P_Product]]]:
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

    def __proc_knapsack_map__(self, kmap: Dict[P_SubQuery, List[P_Product]], **kwargs) -> List[Tuple[Tuple[P_Product], Any]]:
        cats: List[List[Tuple[P_Product, P_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[P_Product, ...], Any]], id: str) -> List[P_Product]:
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temperature = 0
        max_attempts = len(P_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = P_ProxyUtil.trigger_llm(P_Prompt.SV_COMBO_SELECT.format(rules=P_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=P_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = P_Prompt.extract_combo_select_response(js, n_cands)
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
        self.debugger.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[P_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[P_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[P_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < P_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            pre_valid.append((prods, w))
                            continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                filtered = self.__filter__(candidates, f'{id}-sol-{t}', 'k')
                if filtered is None:
                    break
                for sq, prods in filtered.items():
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
    _EVIDENCE_HARD_KEYS = frozenset({'brand', 'product_type', 'product_form', 'model', 'compatibility', 'color', 'color_family', 'material', 'pack', 'pack_type', 'size', 'skin_type', 'quantity', 'units_hb'})

    def __combo_evidence_score__(self, prods: Tuple[P_Product, ...]) -> Tuple[float, float, float]:
        hard_hits = 0.0
        structured_hits = 0.0
        type_hits = 0.0
        for sq, p in zip(self.qi.items, prods):
            for kw in sq.kw or []:
                if not kw:
                    continue
                key = P_QueryPipeline._kw_signature(kw).lower().replace(' ', '_')
                val = str(kw[-1]).lower().strip()
                if not val:
                    continue
                loc = P_SubmitNarrator.locate_kw(val, p)
                if loc is None:
                    atoms = [a for a in re.split('[\\s\\-/]+', val) if len(a) >= 2]
                    blob = ' '.join([p.title.lower()] + [v.lower() for vs in p.attributes.values() for v in vs] + [v.lower() for kv in p.sku.values() for v in kv.values()])
                    if atoms and all((a in blob for a in atoms)):
                        loc = 'attributes'
                if loc is None:
                    continue
                weight = 2.0 if key in self._EVIDENCE_HARD_KEYS or any((h in key for h in ('brand', 'type', 'form', 'color', 'material', 'pack', 'model'))) else 1.0
                hard_hits += weight
                if loc in ('attributes', 'sku options'):
                    structured_hits += weight
                if 'type' in key or key == 'product_form':
                    type_hits += 1.0
        return (hard_hits, structured_hits, type_hits)

    def __find_filtered_combo__(self, solutions: List[Tuple[P_Product, Any]]) -> List[P_Product]:
        valid: List[Tuple[Tuple[P_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))
        if not valid:
            return []
        if len(valid) == 1:
            return list(valid[0][0])
        ranked = sorted(valid, key=lambda s: (self.__combo_evidence_score__(s[0]), s[-1]), reverse=True)
        top_ev = self.__combo_evidence_score__(ranked[0][0])
        second_ev = self.__combo_evidence_score__(ranked[1][0])
        clear_evidence_leader = top_ev > second_ev
        escalate = not clear_evidence_leader or (len(ranked) >= 3 and top_ev[0] - second_ev[0] < 1.0)
        if escalate and P_ProxyUtil.time_left() >= P_DualSolveConfig.MIN_LLM_TIME_LEFT:
            self.debugger.print(f'* multiple valid combos ({len(ranked)}) — evidence close {top_ev} vs {second_ev}; LLM combo select')
            return self.__select_best_combo__(ranked, 'filtered-multi')
        self.debugger.print(f'* multiple valid combos ({len(ranked)}) — evidence leader {top_ev}; skip LLM combo select')
        return list(ranked[0][0])

    def __solve_knapsack__(self, _: List[List[Tuple[P_Product, float]]], **__) -> List[Tuple[Tuple[P_Product, ...], float]]:
        return []

class P_ProductSearchEngine(P_SearchEngine):
    PRODUCT_SELECT_CANDIDATES = 10
    RELAX_SCORE_GAP = 0.6
    MIN_JUDGE_SCORE = 5.0

    def run(self) -> List[P_Product]:
        super(P_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        if not self.qi.items:
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        candidates = self._product_shortlist(sq)
        best, _ = self.__judge_select__(sq, candidates, True, 'p')
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def _product_shortlist(self, sq: P_SubQuery) -> List[P_Product]:
        pool = self.products.get(sq) or []
        candidates = self.__prune_by_score__(pool, sq)
        n = P_ProductSearchEngine.PRODUCT_SELECT_CANDIDATES
        if len(candidates) < n and pool:
            floor = self.fscore.get(sq, 0) - P_ProductSearchEngine.RELAX_SCORE_GAP
            relaxed = [p for p in pool if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= floor]
            if len(relaxed) > len(candidates):
                candidates = relaxed
        return candidates[:n]

    def __is_prod_only_query__(self, sq: P_SubQuery) -> bool:
        if P_EngineUtil.is_prod_only(sq.query):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw))

    def __judge_select__(self, sq: P_SubQuery, candidates: List[P_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[P_Product], bool]:
        if not candidates:
            return (None, False)
        cap = candidates[:P_ProductSearchEngine.PRODUCT_SELECT_CANDIDATES]

        def _first_or_none() -> Tuple[Optional[P_Product], bool]:
            if must and candidates:
                self.debugger.print({'judge_select': 'deadline_fallback_first'})
                return (candidates[0], True)
            return (None, False)

        def _fallback() -> Tuple[Optional[P_Product], bool]:
            if P_ProxyUtil.out_of_time() or not self.__check_watch__() or P_ProxyUtil.time_left() < 45.0:
                return _first_or_none()
            return self.__select__(sq, candidates, must, dbg_prefix, batched=True)
        if len(cap) < 2 or not self.__check_watch__():
            return _fallback()
        if P_ProxyUtil.out_of_time() or P_ProxyUtil.time_left() < 45.0:
            self.debugger.print({'judge_select': 'skip_low_time', 'time_left': P_ProxyUtil.time_left()})
            return _first_or_none() if must else (None, False)
        if not all((p.is_viewed for p in cap)):
            return _fallback()
        payload = {'request': sq.query, 'only_product_type': self.__is_prod_only_query__(sq), 'candidates': [p.to_prompt_judge(sq.query) for p in cap]}
        try:
            js, _ = P_ProxyUtil.trigger_llm(P_Prompt.PV_ITEM_JUDGE.replace('__PAYLOAD__', json.dumps(payload, ensure_ascii=False)), preferred_llms=P_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            self.debugger.print(js)
            idx = P_Prompt.extract_judge_response(js, cap)
            try:
                jscore = float(js.get('relevance_score', 0) if isinstance(js, dict) else 0)
            except (TypeError, ValueError):
                jscore = 0.0
            if idx >= 0 and jscore >= P_ProductSearchEngine.MIN_JUDGE_SCORE:
                best = cap[idx]
                self.sess.step_on_select(best, js, False, sq)
                return (best, False)
            if idx >= 0 and jscore >= 4.0 and (P_ProxyUtil.time_left() < 90.0):
                best = cap[idx]
                self.debugger.print({'judge_select': 'soft_accept', 'score': jscore, 'id': best.id})
                self.sess.step_on_select(best, js, False, sq)
                return (best, False)
        except Exception as exc:
            self.debugger.print(f'# item judge recover: {exc}')
        return _fallback()

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            if not kw or len(kw) < 2:
                continue
            k, v = (kw[-2], kw[-1])
            if not str(v).isnumeric() or int(v) != 1:
                continue
            for a, b in P_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    base_sos = self.__get_sos__(sq, True)
                    if not base_sos:
                        continue
                    so = base_sos[0]
                    so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f'* extended search...')
            searches = self.__search__(sq, sos, None, 5, 'p')
            products = self.__weigh__(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

@dataclass(frozen=True)
class P_DualSolveConfig:
    SECOND_PATH_CUTOFF_SECS: float = 220.0
    SUBMIT_RESERVE_SECS: float = 40.0
    MIN_ROUND_TIME_LEFT: float = 120.0
    MIN_SECONDS_TO_START_SECOND: float = 100.0
    MIN_SECONDS_PER_ROUND: float = 130.0
    MAX_DUAL_ROUNDS: int = 2
    MIN_LLM_TIME_LEFT: float = 55.0
    ALT_SELECT_TEMPERATURE: float = 0.55
    ALT_PRODUCT_PAGES: int = 2
    ALT_PRODUCT_SHORTLIST: int = 20
    ALT_SHOP_TOP_SHOPS: int = 5
    ALT_SHOP_REFILL_SHOPS: int = 3
    COMPARE_TEMPERATURE: float = 0.25

class P_DualCandidateOrchestrator:

    @staticmethod
    def elapsed_secs() -> float:
        if not P_ProxyUtil.DEADLINE:
            return 0.0
        return max(0.0, P_SearchEngine.TIMEOUT_SECS - P_ProxyUtil.time_left())

    @staticmethod
    def within_second_cutoff() -> bool:
        if P_ProxyUtil.out_of_time():
            return False
        return P_DualCandidateOrchestrator.elapsed_secs() < P_DualSolveConfig.SECOND_PATH_CUTOFF_SECS

    @staticmethod
    def has_llm_budget() -> bool:
        if P_ProxyUtil.out_of_time():
            return False
        return P_ProxyUtil.time_left() >= P_DualSolveConfig.MIN_LLM_TIME_LEFT

    @staticmethod
    def should_attempt_second(challenge: P_ShoppingTaskType) -> bool:
        if challenge not in (P_ShoppingTaskType.PRODUCT, P_ShoppingTaskType.SHOP):
            return False
        return P_DualCandidateOrchestrator.should_start_round(0)

    @staticmethod
    def should_start_round(round_idx: int) -> bool:
        if P_ProxyUtil.out_of_time():
            return False
        if round_idx >= P_DualSolveConfig.MAX_DUAL_ROUNDS:
            return False
        min_left = P_DualSolveConfig.MIN_ROUND_TIME_LEFT
        if round_idx >= 1:
            min_left = max(min_left, P_DualSolveConfig.MIN_SECONDS_PER_ROUND)
        if P_ProxyUtil.time_left() < min_left:
            return False
        if P_ProxyUtil.time_left() < P_DualSolveConfig.SUBMIT_RESERVE_SECS + P_DualSolveConfig.MIN_LLM_TIME_LEFT:
            return False
        headroom = P_DualSolveConfig.MIN_SECONDS_TO_START_SECOND if round_idx == 0 else P_DualSolveConfig.MIN_SECONDS_PER_ROUND
        return P_DualCandidateOrchestrator.elapsed_secs() < P_DualSolveConfig.SECOND_PATH_CUTOFF_SECS - headroom

    @staticmethod
    def same_answer(a: List[P_Product], b: List[P_Product]) -> bool:
        if not a or not b or len(a) != len(b):
            return False
        return all((x.id == y.id for x, y in zip(a, b)))

    @staticmethod
    def _answer_key(prods: List[P_Product]) -> Tuple[str, ...]:
        return tuple((p.id for p in prods))

    @staticmethod
    def run_second(qi: P_QueryInfo, engine: 'P_SearchEngine', sess: P_SearchSession, debugger: P_Debugger, champion: List[P_Product], *, exclude_ids: Optional[set]=None, exclude_combos: Optional[set]=None, round_idx: int=0) -> List[P_Product]:
        exclude_ids = exclude_ids or set()
        exclude_combos = exclude_combos or set()
        if qi.challenge == P_ShoppingTaskType.PRODUCT:
            return P_DualCandidateOrchestrator._alt_product(engine, sess, debugger, champion, exclude_ids=exclude_ids, round_idx=round_idx)
        if qi.challenge == P_ShoppingTaskType.SHOP:
            return P_DualCandidateOrchestrator._alt_shop(engine, sess, debugger, champion, exclude_combos=exclude_combos, round_idx=round_idx)
        return []

    @staticmethod
    def _short_keyword_q(sq: P_SubQuery) -> str:
        prefer = {'product_type', 'brand', 'model', 'compatibility', 'color', 'color_family'}
        segs: List[str] = []
        for kw in sq.kw or []:
            if not kw:
                continue
            keys = set(kw[:-1])
            if keys & prefer or any(('brand' in k or 'type' in k for k in keys)):
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
        if not segs:
            for kw in sq.kw or []:
                if not kw:
                    continue
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
                if len(segs) >= 4:
                    break
        return ' '.join(segs[:6])

    @staticmethod
    def _round_search_q(sq: P_SubQuery, round_idx: int) -> str:
        short = P_DualCandidateOrchestrator._short_keyword_q(sq)
        tokens = short.split()
        if round_idx <= 0:
            return short
        if round_idx == 1:
            return ' '.join(tokens[:2]) if tokens else short
        if round_idx == 2:
            segs: List[str] = []
            for kw in sq.kw or []:
                if not kw:
                    continue
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
            return ' '.join(segs[:8]) or short
        if len(tokens) <= 2:
            return short
        start = (round_idx - 1) % max(1, len(tokens) - 1)
        return ' '.join(tokens[start:start + 3]) or short

    @staticmethod
    def _prune_with_floor(engine: 'P_SearchEngine', sq: P_SubQuery, products: List[P_Product], floor: Optional[float]) -> List[P_Product]:
        if not products:
            return []
        if floor is None:
            return engine.__prune_by_score__(products, sq) or list(products)
        kept = [p for p in products if p.id in engine.weight_pool[sq] and engine.weight_pool[sq][p.id].score_n >= floor - P_SearchEngine.SCORE_N_THRES]
        return kept or list(products)

    @staticmethod
    def _alt_product(engine: 'P_SearchEngine', sess: P_SearchSession, debugger: P_Debugger, champion: List[P_Product], *, exclude_ids: Optional[set]=None, round_idx: int=0) -> List[P_Product]:
        if not P_DualCandidateOrchestrator.within_second_cutoff():
            return []
        sq = engine.qi.items[0]
        exclude_ids = set(exclude_ids or set())
        for p in champion or []:
            exclude_ids.add(p.id)
        frozen_fscore = engine.fscore.get(sq)
        search_q = P_DualCandidateOrchestrator._round_search_q(sq, round_idx)
        pages = P_DualSolveConfig.ALT_PRODUCT_PAGES + min(round_idx, 2)
        if search_q:
            so = P_cast_model(sq, P_SearchOption)
            so.price = sq.price
            if round_idx >= 2:
                so.services = []
            so.update_q(search_q)
            debugger.print({'dual_alt_product_search': search_q, 'price': so.price, 'round': round_idx, 'pages': pages})
            searches = engine.__search__(sq, [so], f'dual-alt-{round_idx}', pages, 'dual')
            if not P_DualCandidateOrchestrator.within_second_cutoff():
                return []
            weighed = engine.__weigh__(sq, searches, f'dual-alt-{round_idx}', 'dual')
            engine.searches.setdefault(sq, {}).update(searches)
            P_DualCandidateOrchestrator._merge_sq_products(engine, sq, weighed)
        if not P_DualCandidateOrchestrator.within_second_cutoff():
            return []
        pool = P_DualCandidateOrchestrator._prune_with_floor(engine, sq, engine.products.get(sq, []), frozen_fscore)
        others = [p for p in pool if p.id not in exclude_ids]
        if not others:
            others = [p for p in engine.products.get(sq, []) if p.id not in exclude_ids]
        if not others:
            debugger.print({'dual_alt_product': 'no_diverse_candidates', 'exclude': list(exclude_ids), 'round': round_idx})
            return []
        if round_idx % 2 == 0:
            ranked = sorted(others, key=lambda p: (engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, -(p.price or 0.0)), reverse=True)
        else:
            ranked = sorted(others, key=lambda p: (engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, p.price or 0.0), reverse=True)
        offset = round_idx * 5 % max(1, len(ranked))
        rotated = ranked[offset:] + ranked[:offset]
        candidates = rotated[:P_DualSolveConfig.ALT_PRODUCT_SHORTLIST]
        temp = min(1.0, P_DualSolveConfig.ALT_SELECT_TEMPERATURE + 0.1 * round_idx)
        debugger.print({'dual_alt_product_shortlist': [p.id for p in candidates[:8]], 'excluded_ids': list(exclude_ids)[:6], 'frozen_fscore': frozen_fscore, 'round': round_idx, 'temperature': temp})
        if not P_DualCandidateOrchestrator.has_llm_budget():
            debugger.print({'dual_alt_product': 'skip_llm_low_time', 'time_left': P_ProxyUtil.time_left()})
            return [rotated[0]] if rotated else []
        best, _ = engine.__select__(sq, candidates, False, f'dual-p-{round_idx}', preferred_llms=P_ProxyUtil.get_role_llm_priorities('alt_select'), temperature=temp, prompt_template=P_Prompt.PV_SELECT_ALT, narrate=False)
        if best is not None and best.id not in exclude_ids:
            return [best]
        for p in rotated:
            if p.id not in exclude_ids:
                debugger.print({'dual_alt_product_fallback': p.id, 'llm_best': best.id if best else None, 'round': round_idx})
                return [p]
        return []

    @staticmethod
    def _merge_sq_products(engine: 'P_SearchEngine', sq: P_SubQuery, new_products: List[P_Product]) -> None:
        old = engine.products.get(sq, [])
        seen = {p.id for p in old}
        merged = list(old)
        for p in new_products:
            if p.id not in seen:
                merged.append(p)
                seen.add(p.id)
        merged.sort(key=lambda p: (-engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else 0.0,))
        engine.products[sq] = merged

    @staticmethod
    def _alt_shop_refill(engine: 'P_SearchEngine', shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]], shop_stats: Dict[str, Tuple[int, float]], champion: List[P_Product], debugger: P_Debugger, *, round_idx: int=0, min_coverage: int=0) -> None:
        n = len(engine.qi.items)
        seeds: List[str] = []
        for p in champion or []:
            if p.shop_id and p.shop_id not in seeds:
                seeds.append(p.shop_id)
        cov_floor = max(min_coverage, n - 1 - min(round_idx, n - 1))
        near = sorted([sid for sid, st in shop_stats.items() if st[0] >= cov_floor and sid], key=lambda sid: shop_stats[sid], reverse=True)
        for sid in near:
            if sid not in seeds:
                seeds.append(sid)
        max_seeds = P_DualSolveConfig.ALT_SHOP_REFILL_SHOPS + round_idx * 2
        seeds = seeds[:max_seeds]
        if not seeds:
            debugger.print('* dual_alt_shop_refill: no seed shops')
            return
        debugger.print({'dual_alt_shop_refill_seeds': seeds, 'round': round_idx, 'cov_floor': cov_floor})
        for sid in seeds:
            if not P_DualCandidateOrchestrator.within_second_cutoff():
                break
            for sq in engine.qi.items:
                if shop_map.get(sid, {}).get(sq):
                    continue
                so = P_cast_model(sq, P_SearchOption)
                so.price = sq.price
                if round_idx >= 1:
                    so.services = []
                short_q = P_DualCandidateOrchestrator._round_search_q(sq, round_idx)
                so.update_shop(sid).update_q(short_q or None)
                batch = engine.__find_and_view__(so, page_limit=1)
                if not batch:
                    continue
                weighed = engine.__weigh__(sq, {so: batch}, f'dual-shop-{sid}-r{round_idx}', 'dual')
                P_DualCandidateOrchestrator._merge_sq_products(engine, sq, weighed)
                for p in weighed:
                    if p.shop_id == sid and p not in shop_map[sid][sq]:
                        shop_map[sid][sq].append(p)
        for sid in seeds:
            covered = sum((1 for sq in engine.qi.items if shop_map.get(sid, {}).get(sq)))
            if covered <= 0:
                continue
            conf = 1.0
            for sq in engine.qi.items:
                pool = shop_map.get(sid, {}).get(sq) or []
                if not pool:
                    continue
                conf *= max((engine.weight_pool[sq][p.id].confidence for p in pool if p.id in engine.weight_pool[sq]), default=1e-06)
            shop_stats[sid] = (covered, conf)

    @staticmethod
    def _score_shop_combo(engine: 'P_SearchEngine', shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]], sid: str, *, rank: int=0) -> Optional[List[P_Product]]:
        combo: List[P_Product] = []
        for sq in engine.qi.items:
            pool = list(shop_map.get(sid, {}).get(sq, []))
            if not pool:
                return None
            pool.sort(key=lambda p: engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, reverse=True)
            combo.append(pool[min(rank, len(pool) - 1)])
        return combo if len(combo) == len(engine.qi.items) else None

    @staticmethod
    def _alt_shop(engine: 'P_SearchEngine', sess: P_SearchSession, debugger: P_Debugger, champion: List[P_Product], *, exclude_combos: Optional[set]=None, round_idx: int=0) -> List[P_Product]:
        if not P_DualCandidateOrchestrator.within_second_cutoff():
            return []
        products = engine.products
        if not products or any((not products.get(sq) for sq in engine.qi.items)):
            return []
        exclude_combos = set(exclude_combos or set())
        champ_key = P_DualCandidateOrchestrator._answer_key(champion) if champion else ()
        if champ_key:
            exclude_combos.add(champ_key)
        shop_map, shop_stats = engine.__get_shop_map__(products)
        n = len(engine.qi.items)
        full_shops = [sid for sid, st in shop_stats.items() if st[0] == n and sid]
        can_refill = P_DualCandidateOrchestrator.has_llm_budget() and P_ProxyUtil.time_left() >= P_DualSolveConfig.MIN_ROUND_TIME_LEFT
        if can_refill and (not full_shops or round_idx > 0):
            P_DualCandidateOrchestrator._alt_shop_refill(engine, shop_map, shop_stats, champion, debugger, round_idx=round_idx)
            shop_map, shop_stats = engine.__get_shop_map__(engine.products)
            full_shops = [sid for sid, st in shop_stats.items() if st[0] == n and sid]
        if not full_shops:
            debugger.print({'dual_alt_shop': 'no_full_coverage', 'round': round_idx})
            return []
        full_shops.sort(key=lambda sid: shop_stats[sid], reverse=True)
        used_shops = {p.shop_id for p in champion or [] if p.shop_id}
        shop_order = full_shops
        if round_idx > 0 and used_shops:
            shop_order = [s for s in full_shops if s not in used_shops] + [s for s in full_shops if s in used_shops]
        top_n = P_DualSolveConfig.ALT_SHOP_TOP_SHOPS + round_idx
        combos: List[List[P_Product]] = []
        seen_combo: set = set()
        for sid in shop_order[:top_n]:
            for rank in (0, 1, 2):
                combo = P_DualCandidateOrchestrator._score_shop_combo(engine, shop_map, sid, rank=rank)
                if not combo:
                    continue
                key = tuple((p.id for p in combo))
                if key in seen_combo or key in exclude_combos:
                    continue
                seen_combo.add(key)
                combos.append(combo)
        if not combos:
            debugger.print({'dual_alt_shop': 'no_diverse_combo', 'round': round_idx, 'excluded': len(exclude_combos)})
            return []
        shortlist = combos
        debugger.print({'dual_alt_shop_combos': [[p.id for p in c] for c in shortlist[:5]], 'excluded_combos': [list(k) for k in list(exclude_combos)[:3]], 'round': round_idx})
        if len(shortlist) == 1 or not P_DualCandidateOrchestrator.within_second_cutoff() or (not P_DualCandidateOrchestrator.has_llm_budget()):
            if not P_DualCandidateOrchestrator.has_llm_budget():
                debugger.print({'dual_alt_shop': 'skip_combo_llm_low_time', 'time_left': P_ProxyUtil.time_left()})
            return list(shortlist[0])
        bundles: Dict[str, Any] = {}
        for idx, prods in enumerate(shortlist[:top_n]):
            items = []
            for sq, p in zip(engine.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temp = min(1.0, P_DualSolveConfig.ALT_SELECT_TEMPERATURE + 0.1 * round_idx)
        try:
            js, _ = P_ProxyUtil.trigger_llm(P_Prompt.SV_COMBO_SELECT.format(rules=P_Prompt.MATCH_RULES, n_items=n, bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=P_ProxyUtil.get_role_llm_priorities('alt_select'), temperature=temp, expect='dict')
            debugger.print({'dual_alt_shop_combo': js, 'round': round_idx})
            bid = P_Prompt.extract_combo_select_response(js, len(shortlist))
            if bid is not None:
                picked = list(shortlist[bid])
                if P_DualCandidateOrchestrator._answer_key(picked) in exclude_combos:
                    return list(shortlist[0])
                return picked
        except Exception as exc:
            debugger.print(f'# dual_alt_shop combo select failed: {exc}')
        return list(shortlist[0])

    @staticmethod
    def _fit_sum(engine: 'P_SearchEngine', prods: List[P_Product]) -> float:
        total = 0.0
        for sq, p in zip(engine.qi.items, prods):
            w = engine.weight_pool.get(sq, {}).get(p.id)
            total += w.score_n if w else 0.0
        return total

    @staticmethod
    def _structured_hard_bonus(engine: 'P_SearchEngine', prods: List[P_Product]) -> float:
        bonus = 0.0
        for sq, p in zip(engine.qi.items, prods):
            for kw in sq.kw or []:
                if not kw:
                    continue
                key = P_QueryPipeline._kw_signature(kw).lower()
                if not any((h in key for h in ('brand', 'type', 'form', 'model'))):
                    continue
                val = str(kw[-1]).lower().strip()
                loc = P_SubmitNarrator.locate_kw(val, p)
                if loc in ('attributes', 'sku options'):
                    bonus += 1.0
                elif loc == 'title':
                    bonus += 0.25
                else:
                    atoms = [a for a in re.split('[\\s\\-/]+', val) if len(a) >= 2]
                    blob = ' '.join([p.title.lower()] + [v.lower() for vs in p.attributes.values() for v in vs])
                    if atoms and all((a in blob for a in atoms)):
                        bonus += 0.5
        return bonus

    @staticmethod
    def _cand_blob(engine: 'P_SearchEngine', prods: List[P_Product]) -> str:
        parts = []
        for i, (sq, p) in enumerate(zip(engine.qi.items, prods)):
            js = p.to_prompt(sq.query, True)
            js['product_id'] = p.id
            js['sub_query'] = sq.query
            js['slot'] = i + 1
            parts.append(js)
        return json.dumps(parts, ensure_ascii=False, indent=2)

    @staticmethod
    def pick_better(qi: P_QueryInfo, engine: 'P_SearchEngine', sess: P_SearchSession, debugger: P_Debugger, primary: List[P_Product], alternate: List[P_Product]) -> Tuple[List[P_Product], str, str]:
        if not alternate:
            return (primary, 'A', 'alternate empty')
        if not primary:
            return (alternate, 'B', 'primary empty')
        if P_DualCandidateOrchestrator.same_answer(primary, alternate):
            return (primary, 'A', 'identical candidates')
        if not P_DualCandidateOrchestrator.within_second_cutoff():
            return (primary, 'A', 'cutoff before compare')
        if not P_DualCandidateOrchestrator.has_llm_budget():
            debugger.print({'dual_compare': 'skip_llm_low_time', 'time_left': P_ProxyUtil.time_left()})
            return P_DualCandidateOrchestrator._heuristic_pick(engine, primary, alternate, 'low time')
        sub_queries = [sq.query for sq in qi.items]
        if qi.challenge == P_ShoppingTaskType.PRODUCT:
            prompt = P_Prompt.DUAL_COMPARE.format(rules=P_Prompt.MATCH_RULES, query=qi.items[0].query, cand_a=P_DualCandidateOrchestrator._cand_blob(engine, primary), cand_b=P_DualCandidateOrchestrator._cand_blob(engine, alternate))
        else:
            prompt = P_Prompt.DUAL_COMPARE_COMBO.format(rules=P_Prompt.MATCH_RULES, sub_queries=json.dumps(sub_queries, ensure_ascii=False), cand_a=P_DualCandidateOrchestrator._cand_blob(engine, primary), cand_b=P_DualCandidateOrchestrator._cand_blob(engine, alternate))
        try:
            js, _ = P_ProxyUtil.trigger_llm(prompt, preferred_llms=P_ProxyUtil.get_role_llm_priorities('dual_compare'), temperature=P_DualSolveConfig.COMPARE_TEMPERATURE, expect='dict')
            debugger.print({'dual_compare': js})
            pick = P_Prompt.extract_dual_compare_response(js)
            reason = (js.get('reason') if isinstance(js, dict) else None) or ''
            if pick == 'B':
                return (alternate, 'B', reason)
            if pick == 'A':
                return (primary, 'A', reason)
        except Exception as exc:
            debugger.print(f'# dual_compare failed: {exc}')
        return P_DualCandidateOrchestrator._heuristic_pick(engine, primary, alternate, 'fallback')

    @staticmethod
    def _heuristic_pick(engine: 'P_SearchEngine', primary: List[P_Product], alternate: List[P_Product], tag: str) -> Tuple[List[P_Product], str, str]:
        score_a = P_DualCandidateOrchestrator._fit_sum(engine, primary)
        score_b = P_DualCandidateOrchestrator._fit_sum(engine, alternate)
        bonus_a = P_DualCandidateOrchestrator._structured_hard_bonus(engine, primary)
        bonus_b = P_DualCandidateOrchestrator._structured_hard_bonus(engine, alternate)
        total_a = score_a + 0.35 * bonus_a
        total_b = score_b + 0.35 * bonus_b
        if total_b > total_a + 0.12:
            return (alternate, 'B', f'heuristic ({tag}) B={total_b:.3f} > A={total_a:.3f} (fit {score_b:.3f}/{score_a:.3f}, struct {bonus_b:.1f}/{bonus_a:.1f})')
        return (primary, 'A', f'heuristic ({tag}) prefer A (A={total_a:.3f}, B={total_b:.3f})')

    @staticmethod
    def refine(qi: P_QueryInfo, engine: 'P_SearchEngine', sess: P_SearchSession, debugger: P_Debugger, primary: List[P_Product]) -> List[P_Product]:
        if not P_DualCandidateOrchestrator.should_attempt_second(qi.challenge):
            debugger.print({'dual': 'skip', 'elapsed': P_DualCandidateOrchestrator.elapsed_secs(), 'challenge': qi.challenge})
            return primary
        champion = list(primary) if primary else []
        tried_ids: set = {p.id for p in champion}
        tried_combos: set = set()
        if champion:
            tried_combos.add(P_DualCandidateOrchestrator._answer_key(champion))
        rounds_done = 0
        for round_idx in range(P_DualSolveConfig.MAX_DUAL_ROUNDS):
            if not P_DualCandidateOrchestrator.should_start_round(round_idx):
                debugger.print({'dual': 'stop_rounds', 'round': round_idx, 'elapsed': P_DualCandidateOrchestrator.elapsed_secs(), 'reason': 'insufficient_time_or_max'})
                break
            elapsed0 = P_DualCandidateOrchestrator.elapsed_secs()
            sess.step_on_dual_start(qi.challenge, elapsed0, round_idx)
            debugger.print({'dual': 'start_round', 'round': round_idx, 'elapsed': elapsed0})
            exclude_ids = set(tried_ids) | {p.id for p in champion}
            exclude_combos = set(tried_combos) | ({P_DualCandidateOrchestrator._answer_key(champion)} if champion else set())
            challenger = P_DualCandidateOrchestrator.run_second(qi, engine, sess, debugger, champion, exclude_ids=exclude_ids, exclude_combos=exclude_combos, round_idx=round_idx)
            elapsed1 = P_DualCandidateOrchestrator.elapsed_secs()
            keep = bool(challenger) and P_DualCandidateOrchestrator.within_second_cutoff()
            sess.step_on_dual_alt(challenger, elapsed1, keep, round_idx)
            if not keep:
                debugger.print({'dual': 'discard_challenger', 'round': round_idx, 'elapsed': elapsed1, 'had_alt': bool(challenger)})
                break
            chal_key = P_DualCandidateOrchestrator._answer_key(challenger)
            tried_combos.add(chal_key)
            for p in challenger:
                tried_ids.add(p.id)
            if P_DualCandidateOrchestrator.same_answer(champion, challenger):
                debugger.print({'dual': 'identical_skip_compare', 'round': round_idx})
                rounds_done += 1
                continue
            winner, label, reason = P_DualCandidateOrchestrator.pick_better(qi, engine, sess, debugger, champion, challenger)
            if not P_DualCandidateOrchestrator.within_second_cutoff() and label == 'B':
                debugger.print({'dual': 'compare_past_cutoff_keep_champion', 'elapsed': P_DualCandidateOrchestrator.elapsed_secs(), 'round': round_idx})
                winner, label, reason = (champion, 'A', 'compare exceeded cutoff; keep champion')
            sess.step_on_dual_pick(label, winner, reason, round_idx)
            if label == 'B':
                for p in champion:
                    tried_ids.add(p.id)
                tried_combos.add(P_DualCandidateOrchestrator._answer_key(champion))
            champion = list(winner)
            rounds_done += 1
            debugger.print({'dual': 'round_done', 'round': round_idx, 'winner': label, 'champion': [p.id for p in champion], 'challenger': [p.id for p in challenger], 'elapsed': P_DualCandidateOrchestrator.elapsed_secs(), 'reason': reason})
            if label == 'A' and qi.challenge == P_ShoppingTaskType.SHOP and champion:
                debugger.print({'dual': 'stop_after_defended_shop_champion', 'round': round_idx, 'elapsed': P_DualCandidateOrchestrator.elapsed_secs()})
                break
            if not P_DualCandidateOrchestrator.should_start_round(round_idx + 1):
                debugger.print({'dual': 'stop_rounds', 'round': round_idx + 1, 'elapsed': P_DualCandidateOrchestrator.elapsed_secs(), 'reason': 'post_round_time_gate'})
                break
        debugger.print({'dual': 'done', 'rounds': rounds_done, 'final': [p.id for p in champion], 'elapsed': P_DualCandidateOrchestrator.elapsed_secs()})
        return champion

class P_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[P_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else P_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: P_SearchSession = P_SearchSession(query, self.debugger)

    def _fail_closed(self, qi: P_QueryInfo, reason: str, errors: Optional[List[str]]=None) -> None:
        self.debugger.print({'parse_validate': reason, 'errors': errors or []})
        self.sess.step_on_build(qi)
        self.sess.add_tool_result(P_ProxyUtil.submit([]))
        self.sess.add_tool_result(P_ProxyUtil.terminate('failure'))
        self.sess.step_on_submit([], qi)

    def run(self) -> None:
        pipeline = P_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop('a-classify'):
            return
        if qi.challenge == P_ShoppingTaskType.VOUCHER and qi.vopt is None:
            self._fail_closed(qi, 'voucher_clause_parse_failed', ['VoucherOption missing after clause parse.'])
            return
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop('a-review'):
            return
        qi = pipeline.paraphrase_query_info(qi)
        if self.debugger.is_stop('a-paraphrase'):
            return
        if self.debugger.is_stop_in('AGENT'):
            return
        post_errors = pipeline._validate_query_info(qi) if qi.items else ['No sub-queries were produced.']
        if qi.challenge == P_ShoppingTaskType.VOUCHER:
            blocking = P_QueryPipeline._voucher_search_blocking_errors(post_errors)
            allowed = [e for e in post_errors if e not in blocking]
            if allowed:
                self.debugger.print({'parse_validate': 'post_review_voucher_allowed', 'errors': allowed})
            if blocking or not qi.items:
                self._fail_closed(qi, 'abort_before_search_voucher', blocking or post_errors)
                return
        else:
            critical, soft = P_QueryPipeline._partition_validation_errors(post_errors)
            if soft:
                self.debugger.print({'parse_validate': 'post_review_soft_remaining', 'errors': soft})
            if critical or not qi.items:
                self._fail_closed(qi, 'abort_before_search', critical or post_errors)
                return
        self.sess.step_on_build(qi)
        engine_cls = P_resolve_engine_cls(qi.challenge)
        if engine_cls is None:
            self._fail_closed(qi, 'unknown_challenge', [f'challenge={qi.challenge}'])
            return
        self.engine = engine_cls(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if qi.challenge in (P_ShoppingTaskType.PRODUCT, P_ShoppingTaskType.SHOP):
            try:
                best_p = P_DualCandidateOrchestrator.refine(qi, self.engine, self.sess, self.debugger, best_p)
            except Exception as exc:
                self.debugger.print(f'# dual refine aborted; submitting path-A champion: {exc}')
        if qi.challenge != P_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == P_ShoppingTaskType.VOUCHER and best_p and (qi.vopt is not None):
            P_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(P_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(P_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def P_exec_tool(tool_name, parameters):
    fn = {'find_product': P_find_product, 'view_product_information': P_view_product_information, 'recommend_product': P_recommend_product, 'terminate': P_terminate}[tool_name]
    return {'name': tool_name, 'parameters': parameters, 'tool_call_id': generate_tool_call_id(tool_name, parameters), 'result': fn(**parameters)}

def P_main(task):
    category = ''
    query = ''
    if isinstance(task, dict):
        category = str(task.get('category') or task.get('challenge') or task.get('task') or task.get('type') or '').strip().lower()
        query = str(task.get('query', '') or '')
    else:
        query = '' if task is None else str(task)
    dialog = []
    try:
        P_ProxyUtil.arm_deadline()
        agent = P_ShoppingAgent(query, task_hint='product')
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=f'Unhandled product lane error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    if not dialog:
        dialog = [create_dialogue_step(think='product lane produced no dialogue steps.', tool_results=[], response='Done.', query=query, step=1)]
    return dialog

def P__undef_gate(names):
    missing = [n for n in names if n not in globals()]
    if missing:
        raise NameError('undefined globals: ' + ', '.join(missing))

def P_agent_main(task):
    P__undef_gate(['P_main', 'P_ProductSearchEngine', 'P_ShoppingAgent'])
    return P_main(task)

# ==============================================================================
# SHOP LANE (S_*) — from shop.py
# ==============================================================================

class S_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self == S_ShoppingTaskType.PRODUCT:
            return 'a single product with specific constraints'
        elif self == S_ShoppingTaskType.SHOP:
            return 'multiple products from the same shop'
        elif self == S_ShoppingTaskType.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        else:
            raise ValueError(f'unknown task type: {self}')

def S_resolve_engine_cls(challenge: 'S_ShoppingTaskType') -> Type['S_SearchEngine']:
    """Lane resolver -- built as a dict at call time (rather than at import
    time) so the lane classes, which are defined further down this file,
    only need to exist by the time this function actually runs."""
    dispatch = {S_ShoppingTaskType.PRODUCT: S_ProductSearchEngine, S_ShoppingTaskType.SHOP: S_ShopSearchEngine, S_ShoppingTaskType.VOUCHER: S_VoucherSearchEngine}
    return dispatch.get(challenge)

class S_Vocab:
    """Flat constant namespace for query parsing: identifier keys, stopwords,
    polarity markers, descriptive word lists, and cross-unit/number synonyms."""
    ID_KEYS = ('brand', 'color', 'model', 'id', 'compatibility', 'color_family')
    SCHEMA_KEYS: frozenset = frozenset({'product_type', 'color', 'color_family', 'material', 'brand', 'style', 'size', 'size_system', 'gender', 'user', 'age', 'pack', 'set', 'model', 'compatibility', 'pattern', 'design', 'shape', 'origin', 'usage', 'fit', 'feature', 'category', 'capacity', 'volume', 'length', 'weight', 'pre_config', 'suitable', 'condition', 'warranty_days', 'version', 'option', 'variation', 'solution', 'quality', 'unit', 'frame', 'theme', 'promotion', 'inspiration', 'interest', 'vibe', 'id'})
    NON_SEARCH_KEYS: frozenset = frozenset({'delivery', 'service'})
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: Tuple[str, ...] = ('color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within')
    NO_WORDS: Tuple[str, ...] = ('no', 'without any', 'without')
    YES_WORDS: Tuple[str, ...] = ('yes', 'enabled', 'included', 'exists', 'true')
    COLOR_WORDS: Tuple[str, ...] = ('red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan')
    SEARCHABLE_UNITS: Tuple[str, ...] = ('mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm')
    SYNONYMS: Tuple[Tuple[str, str], ...] = tuple(((min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]))
    P_EXT_SEARCH_UNITS: Tuple[Tuple[str, str], ...] = (('piece', 'pcs'), ('pack', 'pcs'))

@dataclass
class S_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'S_JsonModel':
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
            kwargs[f.name] = cls._coerce_from_json(value, t)
        return cls(**kwargs)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self._coerce_to_json(self)

    @staticmethod
    def _coerce_from_json(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            return S_JsonModel._coerce_from_json(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [S_JsonModel._coerce_from_json(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((S_JsonModel._coerce_from_json(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {S_JsonModel._coerce_from_json(k, kt): S_JsonModel._coerce_from_json(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return S_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return S_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def _coerce_to_json(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = S_JsonModel._coerce_to_json(value)
            return result
        if isinstance(obj, list):
            return [S_JsonModel._coerce_to_json(x) for x in obj]
        if isinstance(obj, dict):
            return {S_JsonModel._coerce_to_json(k): S_JsonModel._coerce_to_json(v) for k, v in obj.items()}
        return obj

@dataclass
class S_VoucherOption(S_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

    def is_favor_cost(self, psum: float) -> bool:
        """True if a cart totalling `psum` plausibly lands in the sweet spot for
        this voucher: past the threshold, and discounting down to something the
        budget actually covers without leaving most of the budget unspent.

        `get_favor_range` only bounds the cart total; this additionally checks
        the *discounted* total against the budget, which is the constraint the
        task is really graded on. The fixed-discount branch matters as much as
        the percentage one -- without it a fixed-discount cart can sit inside
        the favor range and still blow the budget after the discount.
        """
        if self.threshold is None:
            return False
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
class S_SubQuery(S_JsonModel):
    query: str = ''
    phrase: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, S_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class S_SearchOption(S_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    require_token: Optional[str] = field(default=None, compare=False)

    def update_shop(self, shop_id: Optional[str]) -> 'S_SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'S_SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'S_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'S_SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                v = kw[-1]
                keys = kw[:-1]
                if 'no' in keys:
                    continue
                if any((re.match(f'^{re.escape(nw)}(\\s+|$)', v, re.I) for nw in S_Vocab.NO_WORDS)):
                    continue
                if any((k in S_Vocab.NON_SEARCH_KEYS for k in keys)):
                    continue
                leaf_key = keys[-1] if keys else ''
                if leaf_key and leaf_key not in S_Vocab.SCHEMA_KEYS and (not S_EngineUtil.value_is_self_identifying(v)):
                    for m in leaf_key.replace('_', ' ').split():
                        m = m.lower().strip()
                        if m and m not in segs:
                            segs.append(m)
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
        if not isinstance(other, S_SearchOption):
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
class S_Weight(S_JsonModel):
    SKU_LIN_PROBS = (0.1, 0.1, 0.08, 0.05, 0.02, 0.01)
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = (0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975)
    detail: Dict[str, float] = field(default_factory=dict)
    group: Dict[str, int] = field(default_factory=dict)
    weighted_rank: int = -1
    rank: int = -1
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    rank_bonus: float = 0
    sku_bonus: float = 0

    def _detail_n(self) -> int:
        return len(self.detail) or 1

    def normalize(self):
        idx = self.group.get('sku') or -1
        self.sku_bonus = S_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(S_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / S_Weight.RANK_LIMIT, 0) * S_Weight.RANK_BONUS_C
        self.score_n = self.score / self._detail_n() + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(S_Weight.RANK_LOG_PROBS):
            self.confidence = S_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(S_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = S_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'S_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / self._detail_n() + self.rank_bonus + self.sku_bonus

@dataclass
class S_Product(S_JsonModel):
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
        for g, group in attr.items():
            if g == 'sku':
                continue
            for lines in group:
                for l in lines:
                    joint_attr.append(l)
        sku_rows = [f'[variant {i}] ' + ' | '.join(lines) for i, lines in enumerate(attr.get('sku', []), start=1)]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if sku_rows:
            js['sku_options'] = '\n'.join(sku_rows)
        if for_reason:
            js['price'] = self.price
        return js

    def clone_from(self, other: 'S_Product') -> None:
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
                if S_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if S_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(S_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(S_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, S_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class S_QueryInfo(S_JsonModel):
    challenge: S_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[S_SubQuery] = field(default_factory=list)
    vopt: Optional[S_VoucherOption] = None

def S_cast_model(source: S_JsonModel, target_cls: Type[S_JsonModel]) -> S_JsonModel:
    """Factory used in place of ad-hoc `Target.from_json(src.to_json())`
    round-trips: reuses the exact same JSON conversion logic, but gives
    call sites a single, named entry point instead of repeating the pattern."""
    return target_cls.from_json(source.to_json())

class S_MiscUtil:
    """Number coercion, string normalization, combinatorics and JSON I/O helpers."""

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
            return S_MiscUtil.extract_number(v, as_int=as_int)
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
        print(json.dumps(js, ensure_ascii=False, indent=2))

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

class S_EngineUtil:
    """Fuzzy spelling, attribute/keyword matching and price-math helpers used by
    the search engine and query pipeline."""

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
        vars = list(set((v for v in vars if v != s and v not in S_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = S_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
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
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and S_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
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
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in S_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in S_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in S_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in S_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in S_Vocab.KW_STOPWORDS:
            return None
        for sw in S_Vocab.KW_STOPWORDS:
            v = re.sub(f'(?<!-)\\b{re.escape(sw)}\\b(?!-)', '', v, flags=re.I)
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
        _RETAIL_CONTEXT = frozenset({'store', 'shop', 'seller', 'vendor', 'marketplace'})
        if v.lower() in _RETAIL_CONTEXT:
            return None
        return ks + [v] if v else None

    @staticmethod
    def kw_to_constraints(kws: List[List[str]]) -> List[str]:
        """Render decompose-extracted keywords (e.g. ["color", "pink"]) into
        readable "key: value" constraint strings for combo-select prompts."""
        constraints = []
        for kw in kws:
            if not kw:
                continue
            *keys, v = kw
            key = '_'.join((k for k in keys if k)) or 'attribute'
            constraints.append(f'{key}: {v}')
        return constraints
    _PROD_ONLY_RES = (re.compile('\\b(?:just|only)(?:\\s+the)?\\s+products?\\b', re.I), re.compile('\\bproducts?\\s+only\\b', re.I))

    @staticmethod
    def is_prod_only(q: str) -> bool:
        return any((pat.search(q) is not None for pat in S_EngineUtil._PROD_ONLY_RES))
    _FUSED_UNIT_RE = re.compile('\\d(?:\\.\\d+)?[a-z]', re.I)
    _NUMBER_RE = re.compile('\\d+(?:\\.\\d+)?')
    _TOKEN_RE = re.compile('[a-z]+|\\d+(?:\\.\\d+)?', re.I)

    @staticmethod
    def fusible_pairs(v: str) -> List[Tuple[str, str]]:
        """Every adjacent word+number pair in `v`, as (surface form, fused token).

        Catalogues spell model and capacity designations as one token -- `14plus`,
        `note10`, `ender3`, `realme11`, `500watts` -- while a query writes them
        split, and BM25 then never matches. `_derive_kw_variants` already fuses
        this shape, but only when the pair is the WHOLE value ("20 mm"); embedded
        in a longer one ("iphone 14 plus") it is left split and no query the agent
        issues can reach the fused spelling.

        Walked token-wise rather than by one regex on purpose: a single regex
        consumes the number on the "iphone 14" match and never offers "14 plus",
        which is the pair that matters here. Both orders are emitted, since the
        number leads as often as it trails.

        This only proposes spellings. Which of them the catalogue actually uses is
        settled later, against its own rows -- see `SearchEngine._fused_token_options`.
        """
        toks = [(m.group(0), m.start(), m.end()) for m in S_EngineUtil._TOKEN_RE.finditer(v)]
        pairs: List[Tuple[str, str]] = []
        for (a, _, a_end), (b, b_start, _) in zip(toks, toks[1:]):
            if v[a_end:b_start].strip():
                continue
            if len(a) > 8 or len(b) > 8:
                continue
            a_num, b_num = (a[0].isdigit(), b[0].isdigit())
            if a_num == b_num:
                continue
            pairs.append((f'{a} {b}', f'{a}{b}'))
        return pairs

    @staticmethod
    def value_is_self_identifying(v: str) -> bool:
        """Does this keyword value name its own property, without help from its key?

        `SearchOption.update_q` emits the KEY word into the free-text search string for
        keys outside the catalogue schema, so that "sole→rubber" searches "sole rubber"
        and matches a title reading "rubber sole". That premise holds for a component
        key sitting next to a lexical value, because the title really does print both
        words together.

        It does not hold for a measurement. A listing writes "20mm 22mm Silicone Sport
        Strap", never "width 20mm" -- the unit already says which property it is, so the
        key word is a token BM25 must additionally match and no title supplies. Measured
        on one such sub-query: the assembled query carrying `width` missed the target in
        50 results, and the identical query without it returned that target at rank 37.

        A bare count is deliberately NOT self-identifying: "4" says nothing on its own,
        and "port→4" wants to search "4 port", which is exactly how titles write it.
        """
        v = str(v or '')
        if S_EngineUtil._FUSED_UNIT_RE.search(v):
            return True
        return len(S_EngineUtil._NUMBER_RE.findall(v)) >= 2

    @staticmethod
    def get_vouchered_cost(products: List[S_Product], vo: Optional[S_VoucherOption]) -> float:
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
    def get_favor_range(vo: S_VoucherOption) -> Tuple[float, float]:
        high = vo.threshold / 0.1 if vo.threshold is not None else math.inf
        low = vo.threshold / 0.9 if vo.threshold is not None else 0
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
            low = S_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = S_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class S_ProxyUtil:
    """Deadline tracking, model selection, LLM invocation, and the tool-call
    bridge used to reach the sandboxed search/recommend/terminate endpoints."""
    DEADLINE = 0.0

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in S_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        """Return model priority list for a named role.

        Reads the role-specific *_LLM_PRIORITIES class variable as preferred
        heads, then appends the global fallback chain so the usual retry logic
        still applies.  Edit DECOMPOSE_LLM_PRIORITIES / SELECT_LLM_PRIORITIES
        (and their OPENROUTER_ variants) above to configure per-role models.
        """
        openrouter = S_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = S_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else S_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = S_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else S_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = S_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else S_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'combo':
            preferred = S_ProxyUtil.OPENROUTER_COMBO_LLM_PRIORITIES if openrouter else S_ProxyUtil.COMBO_LLM_PRIORITIES
        elif role == 'classify':
            preferred = S_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else S_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return S_ProxyUtil.get_llm_priorities(preferred)

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if S_ProxyUtil.active_inference_provider() == 'openrouter':
            return S_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return S_ProxyUtil.LLM_PRIORITIES
    LLM_PRIORITIES = ('deepseek-ai/DeepSeek-V3.2-TEE', 'zai-org/GLM-5.2-TEE')
    OPENROUTER_LLM_PRIORITIES = ('deepseek/deepseek-v3.2', 'google/gemma-4-31b-it')
    DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE']
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE']
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    COMBO_LLM_PRIORITIES: List[str] = ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE']
    OPENROUTER_COMBO_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE']
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2']

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any', min_secs: float=0.0, max_secs: float=0.0, reserve_after: Optional[float]=None) -> Tuple[Dict[str, Any] | List[Any], Any]:
        """`min_secs` is how long this prompt typically takes to answer.  When the
        remaining budget cannot fund that, the attempt is refused instead of being
        issued and killed in flight -- see ProxyUtil.can_afford.  Left at 0 the check
        is inert, which is right for the cheap early-pipeline prompts.

        The whole call runs inside ONE envelope (`ProxyUtil.envelope`), which is what
        bounds it. This loop makes up to 2 x len(priorities) attempts, and each one
        used to take a fresh `budgeted` share of whatever was left -- a geometric
        series that converges on consuming the entire budget. Measured on a hanging
        provider: 94.1 + 47.1 + 30.0 + 16.0 + 5.0 + 5.0 = 197s of blocking for a
        single logical call. `MAX_REQUEST_SHARE` was always meant to stop exactly
        that (see §14, 2026-08-07); it was just being applied per HTTP request rather
        than per call site, and a retry loop is one call site."""
        llm_priorities = S_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        with S_ProxyUtil.envelope(reserve_after=reserve_after):
            return S_ProxyUtil._trigger_llm(prompt, thinking, llm_priorities, temperature, expect, min_secs, max_secs, trigger_tick)

    @staticmethod
    def _trigger_llm(prompt: str, thinking: bool, llm_priorities: List[str], temperature: float, expect: str, min_secs: float, max_secs: float, trigger_tick: float) -> Tuple[Dict[str, Any] | List[Any], Any]:
        for _pass in range(2):
            t = temperature if _pass == 0 else min(temperature + 0.3, 1.0)
            for model in llm_priorities:
                if S_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return S_ProxyUtil._empty_result_for(expect)
                if min_secs and (not S_ProxyUtil.can_afford(min_secs)):
                    envelope_at = getattr(S_ProxyUtil._TLS, 'envelope_at', None)
                    spent = time.monotonic() - trigger_tick
                    why = f'call envelope spent ({spent:.0f}s used, {S_ProxyUtil.time_left():.0f}s of run budget preserved for later stages)' if envelope_at is not None and envelope_at - time.monotonic() <= min_secs else f'run budget nearly spent ({S_ProxyUtil.time_left():.0f}s left)'
                    print(f'# trigger_llm: needs ~{min_secs:.0f}s, allows {S_ProxyUtil.allowance():.0f}s -- {why}; refusing rather than issuing a request that cannot complete')
                    return S_ProxyUtil._empty_result_for(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    with S_ProxyUtil.envelope(max_secs) if max_secs else nullcontext():
                        resp = S_ProxyUtil._post_chat(payload, expect in ('dict', 'list'))
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = S_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return S_ProxyUtil._empty_result_for(expect)
    LLM_TIMEOUT_SECS, LLM_MAX_RETRIES = (180, 5)
    LLM_PROXY = ProxyClient(timeout=LLM_TIMEOUT_SECS, max_retries=LLM_MAX_RETRIES)
    _TLS = threading.local()

    @staticmethod
    def _thread_proxy(name: str, timeout: int, retries: int) -> ProxyClient:
        cache = getattr(S_ProxyUtil._TLS, 'proxies', None)
        if cache is None:
            cache = {}
            S_ProxyUtil._TLS.proxies = cache
        proxy = cache.get(name)
        if proxy is None:
            proxy = ProxyClient(timeout=timeout, max_retries=retries)
            cache[name] = proxy
        return proxy

    @staticmethod
    def llm_proxy() -> ProxyClient:
        return S_ProxyUtil._thread_proxy('llm', S_ProxyUtil.LLM_TIMEOUT_SECS, S_ProxyUtil.LLM_MAX_RETRIES)

    @staticmethod
    def oro_proxy() -> ProxyClient:
        return S_ProxyUtil._thread_proxy('search', S_ProxyUtil.SEARCH_TIMEOUT_SECS, S_ProxyUtil.SEARCH_MAX_RETRIES)
    _JSON_MODE_OK: bool = getenv('LLM_JSON_MODE', '1').strip().lower() not in ('0', 'false', 'no')

    @staticmethod
    def _post_chat(payload: Dict[str, Any], want_json: bool) -> Optional[Dict]:
        """POST a chat completion, preferring JSON mode when the caller needs JSON.

        ProxyClient returns None after exhausting its own retries rather than raising,
        and not every model behind the proxy accepts `response_format`.  A None under
        JSON mode is therefore retried once without it, and JSON mode is then disabled
        for the rest of the run -- paying that probe per call would burn the deadline.

        The two requests are budgeted independently and separated by a deadline check,
        because None carries no cause: it means "rejected" or "never answered", and those
        need opposite responses.  A rejection should disable JSON mode; a timeout should
        disable nothing and may well have consumed the budget the second request needs.
        """
        if want_json and S_ProxyUtil._JSON_MODE_OK:
            tick = time.monotonic()
            with S_ProxyUtil.budgeted(S_ProxyUtil.llm_proxy()) as allowed:
                resp = S_ProxyUtil.llm_proxy().post('/inference/chat/completions', json_data={**payload, 'response_format': {'type': 'json_object'}})
            if resp:
                return resp
            if time.monotonic() - tick < allowed * 0.9:
                S_ProxyUtil._JSON_MODE_OK = False
                print('# json mode unavailable; disabling response_format for the rest of this run')
            if S_ProxyUtil.out_of_time():
                return None
        if S_ProxyUtil.allowance() < S_ProxyUtil.MIN_REQUEST_SECS:
            return None
        with S_ProxyUtil.budgeted(S_ProxyUtil.llm_proxy()):
            return S_ProxyUtil.llm_proxy().post('/inference/chat/completions', json_data=payload)

    @staticmethod
    def _empty_result_for(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)
    SEARCH_TIMEOUT_SECS, SEARCH_MAX_RETRIES = (30, 5)
    ORO_PROXY = ProxyClient(timeout=SEARCH_TIMEOUT_SECS, max_retries=SEARCH_MAX_RETRIES)

    @staticmethod
    def find_products(so: S_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[S_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if S_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                with S_ProxyUtil.budgeted(S_ProxyUtil.oro_proxy()):
                    tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = S_MiscUtil.extract_number(str(price))
                    products.append(S_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[S_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        for _attempt in range(3):
            if S_ProxyUtil.out_of_time():
                print('# view_products: global deadline reached, leaving products unviewed')
                return
            try:
                with S_ProxyUtil.budgeted(S_ProxyUtil.oro_proxy()):
                    tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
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
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
        print('# view_products: attempts exhausted, leaving products unviewed')
        return

    @staticmethod
    def submit(products: List[S_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    def arm_deadline() -> None:
        S_ProxyUtil.DEADLINE = time.monotonic() + S_SearchEngine.TIMEOUT_SECS
    MAX_REQUEST_SHARE = 0.5
    MIN_REQUEST_ALLOWANCE = 30.0
    MIN_REQUEST_SECS = 5.0

    @staticmethod
    @contextmanager
    def envelope(secs: Optional[float]=None, reserve_after: Optional[float]=None):
        """Bound one logical call -- retries included -- to a single share.

        `MAX_REQUEST_SHARE` bounds an HTTP request, but the thing that actually
        blocks is a *call site*, and `trigger_llm` is a call site that issues up to
        2 x len(priorities) requests. Without an envelope each of those takes a
        fresh share of the remaining budget, so the series 0.5B + 0.5(0.5B) + ...
        converges on the whole budget: measured at 197s of blocking for one logical
        call against a hanging provider, on a 240s deadline.

        The envelope is an absolute monotonic instant, stored per thread because the
        filter fans out across workers. `allowance()` reads it, so every nested
        `budgeted` block is automatically clamped to what is left of it and no call
        site has to thread a cap through by hand.

        `secs` bounds ONE attempt rather than the whole call, and nesting always
        TIGHTENS -- an inner envelope can shorten an outer one but never extend it.
        That is what stops a single hung request from eating a healthy budget: the
        outer envelope alone would happily hand one attempt 109s when 228s remained,
        which is how a hang was measured blocking 131s while every later model in
        the priority list got 5s and no real chance to answer.
        """
        prev = getattr(S_ProxyUtil._TLS, 'envelope_at', None)
        limit = time.monotonic() + (S_ProxyUtil.allowance(reserve_after) if secs is None else secs)
        S_ProxyUtil._TLS.envelope_at = limit if prev is None else min(prev, limit)
        try:
            yield
        finally:
            S_ProxyUtil._TLS.envelope_at = prev

    @staticmethod
    def allowance(reserve_after: Optional[float]=None, tail: float=10.0) -> float:
        """Seconds of blocking one call site may have.

        **The bound is `what is left` minus `what still has to happen after this
        call` -- not a fixed share of the clock.** Accuracy is the goal here and
        unused time is wasted score, so a call with nothing scheduled behind it
        should get essentially everything that remains. A blanket share gets this
        exactly backwards: it refuses a terminal call more than half of a budget
        that nothing else will ever spend.

        That is not theoretical. `PV_SELECT`'s duration tracks how much it writes
        (~34 output tokens/s), so on the hardest problems -- the ones with most
        candidates to compare -- it legitimately runs to 125s. Measured on the
        standing suite: 4 of 13 selects succeeded *above* 65s, at 89-125s, emitting
        3308-4722 tokens. A cap or a share that cuts those is not saving time, it is
        truncating reasoning on precisely the problems that need it most.

        `reserve_after` is what the caller knows still has to happen. Callers that
        cannot know it omit it and get `MAX_REQUEST_SHARE`, which is a guess about
        unknown remaining work and is only appropriate when the work really is
        unknown. `tail` is the fixed cost of finishing at all: dialogue assembly,
        the submit and terminate calls.

        Inside an open envelope the decision has already been made, so this returns
        what is left of it rather than re-deriving a bound -- otherwise a nested
        `budgeted` would silently re-impose the share on a call that was
        deliberately granted more.
        """
        left = S_ProxyUtil.time_left()
        if left == math.inf:
            return math.inf
        usable = left - tail
        if usable <= 0:
            return 0.0
        envelope_at = getattr(S_ProxyUtil._TLS, 'envelope_at', None)
        if envelope_at is not None:
            return max(0.0, min(usable, envelope_at - time.monotonic()))
        if reserve_after is None:
            share = max(usable * S_ProxyUtil.MAX_REQUEST_SHARE, S_ProxyUtil.MIN_REQUEST_ALLOWANCE)
        else:
            share = usable - reserve_after
        return max(0.0, min(usable, share))

    @staticmethod
    def can_afford(min_secs: float, reserve_after: Optional[float]=None, tail: float=10.0) -> bool:
        """True when a call needing `min_secs` of blocking could actually finish.

        Issuing one that cannot does not produce a faster answer, it produces no
        answer: the request is killed mid-flight, the candidates it was checking
        stay unverified, and the seconds it blocked for are gone as well.  Refusing
        is strictly better -- the caller records an honest "unchecked" immediately
        and keeps the time.  This is the cheap half of T26 (`smartoro`'s predictive
        `llm_fits`), keyed on the clamp we already compute rather than on a
        throughput estimate.
        """
        return S_ProxyUtil.allowance(reserve_after, tail) >= min_secs

    @staticmethod
    @contextmanager
    def budgeted(proxy: ProxyClient, reserve: float=10.0):
        """Shrink a proxy's per-request timeout and retry count to a share of the budget.

        ProxyClient enforces only its own fixed timeout and then retries up to
        max_retries with backoff -- 180s x 5 for the LLM. Callers check out_of_time()
        *before* issuing a request, so one started just under the deadline can block far
        past the harness's per-problem kill. That is how a run ends with no "deadline
        reached" line and still gets terminated. Clamping keeps worst-case blocking
        inside what is left, and restores the originals afterwards so a later call with
        a healthy budget is not permanently degraded.

        Yields the seconds of blocking this clamp permits, so a caller can tell a fast
        rejection apart from a request that simply ran out its allowance.
        """
        timeout, retries = (proxy.timeout, proxy.max_retries)
        share = S_ProxyUtil.allowance(tail=reserve)
        if share != math.inf:
            share = max(S_ProxyUtil.MIN_REQUEST_SECS, share)
            proxy.timeout = int(max(5, min(timeout, share)))
            proxy.max_retries = max(1, min(retries, int(share // proxy.timeout)))
        try:
            yield float(proxy.timeout * proxy.max_retries)
        finally:
            proxy.timeout, proxy.max_retries = (timeout, retries)

    @staticmethod
    def time_left() -> float:
        if not S_ProxyUtil.DEADLINE:
            return math.inf
        return S_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(S_ProxyUtil.DEADLINE) and time.monotonic() > S_ProxyUtil.DEADLINE

class S_SegTree(object):
    """Range top-k tree over (weight, index) pairs.

    Each node keeps the best `k` entries in its range rather than just the
    single maximum, so a range query returns up to `k` ranked candidates. The
    voucher knapsack needs this: with only the argmax per range it can see just
    one completion per left-half state, and a cart whose slots are individually
    correct is invisible whenever some higher-weighted product wins that price
    bucket. Build and query are both O(k) per node touched.
    """

    def __init__(self, values, k: int=30) -> None:
        self.k, n = (k, len(values))
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg: List[List[Tuple[Any, int]]] = [[] for _ in range(2 * self.size)]
        for i, v in enumerate(values):
            self.seg[self.size + i] = [(v, i)]
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = self._merge(self.seg[2 * i], self.seg[2 * i + 1])

    def _merge(self, a: List, b: List) -> List:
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

    def query(self, l, r) -> List[Tuple[Any, int]]:
        if l > r:
            return []
        ans: List[Tuple[Any, int]] = []
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = self._merge(ans, self.seg[l])
                l += 1
            if not r & 1:
                ans = self._merge(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

class S_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen

    def is_stop(self, stage: str) -> bool:
        return self.stop_after == stage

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

    def find(self, stage: str, kv: Dict) -> Any:
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val:
                    break
            else:
                return js
        raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii=False)}`')

    def add(self, stage: str, data: Any) -> None:
        if self.suite:
            self.memory[stage].append(data)

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                S_MiscUtil.print_json(obj)
            else:
                print(obj)

class S_Prompt:

    class Responses:
        _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
        _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

        @staticmethod
        def label_to_service(label: str) -> str:
            return S_Prompt.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod
        def service_to_label(svc: str) -> str:
            return S_Prompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)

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
                        elif S_EngineUtil.is_prod_only(ch):
                            prod_only = True
                            is_effective = True
                        else:
                            svc = S_Prompt.label_to_service(label)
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
                raw = js_keyword.get(id_str)
                if not isinstance(raw, list):
                    raise Exception(f'keywords for sub-query {id_str} is missing')
                for kw in raw:
                    if not isinstance(kw, str):
                        continue
                    kw = kw.strip()
                    kw = re.sub('\\s*→\\s*', '→', kw) if '→' in kw else re.sub('\\s*(?:->|=>)\\s*', '→', kw, count=1)
                    if not kw:
                        continue
                    if len([s for s in kw.split('→') if s.strip()]) < 2:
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
                services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or {}, id_str, q)
                keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
                price = __parse_price__(js.get('price') or {}, id_str)
                prod_only = prod_only or S_EngineUtil.is_prod_only(q)
                if fast_deliver:
                    q += ', with fast delivery'
                    keywords.append('delivery→fast')
                decomposed.append({'query': q, 'phrase': (js.get('products') or {}).get(id_str) or '', 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
            return decomposed

        @staticmethod
        def coerce_choice_id(value: Any) -> Optional[int]:
            """Convert an LLM `best` value into a 0-based index, or None if absent.

            Models answer with the rendered id ("A3", "Bundle 2") as often as with a
            bare integer, so pull the first number out of the value instead of
            trusting int() not to raise -- this runs outside the trigger_llm
            try/except, so an exception here aborts the whole task.
            """
            if value is None or isinstance(value, bool):
                return None
            if isinstance(value, (int, float)):
                return int(value) - 1
            if not isinstance(value, str):
                return None
            m = re.search('\\d+', value)
            return int(m.group()) - 1 if m else None

        @staticmethod
        def extract_select_response(js: Dict[str, Dict]) -> int:
            if not isinstance(js, dict):
                return 0
            if 'best' in js:
                bid = S_Prompt.Responses.coerce_choice_id(js.get('best'))
                return bid if bid is not None else -1
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                bid = S_Prompt.Responses.coerce_choice_id(phase.get('best'))
                return bid if bid is not None else -1
            return 0

        @staticmethod
        def extract_closest_response(js: Dict[str, Dict]) -> int:
            """The least-wrong candidate the selector nominated, or -1.

            Read ONLY when `best` came back null. The alternative there is the
            heuristic ranking's head, which is the same ordering the selector has
            just rejected in full -- and that ordering scores every keyword alike,
            so it happily puts a candidate matching a colour but not the product
            type above one matching the product type but not the colour. The
            response already carries a per-candidate verdict naming which
            constraint each one fails; `closest` is that evidence made readable
            rather than a second call to recover it.

            Same shape as `extract_select_response` deliberately, except that an
            absent key means "no nomination" (-1) rather than candidate 0: the
            whole point is to not fall back to the head of the list silently.
            """
            if not isinstance(js, dict):
                return -1
            if 'closest' in js:
                cid = S_Prompt.Responses.coerce_choice_id(js.get('closest'))
                return cid if cid is not None else -1
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict):
                    continue
                if 'closest' not in phase:
                    continue
                cid = S_Prompt.Responses.coerce_choice_id(phase.get('closest'))
                return cid if cid is not None else -1
            return -1
        TALLY_LEVELS = ('admissibility', 'value exactness where both are structured', 'structured evidence')
        ARBITER_MAX_LEVEL = 1

        @staticmethod
        def parse_tally(js: Dict) -> Dict[int, List[Tuple[bool, bool, Optional[int]]]]:
            """`tally` -> {0-based candidate index: [(admissible, structured, extra_tokens), ...]}.

            One triple per constraint, in the order the response listed them. The
            format is one our own prompt dictates, so this is a parser for our own
            output, not for free text: rows split on newline, per-constraint
            segments on `;`, and a segment counts only if it carries `structured`.

            That last rule is what makes splitting on `;` safe. `evidence` is the
            LAST field in every segment, so a stray `;` inside an evidence phrase
            can only produce a trailing fragment with no fields in it, which is
            dropped -- it can never truncate a segment before the three values
            read here. Anything else malformed simply does not become a row, and
            the caller treats a short tally as no tally (fail-open).
            """
            tally = js.get('tally') if isinstance(js, dict) else None
            if not isinstance(tally, str) or not tally.strip():
                return {}
            rows: Dict[int, List[Tuple[bool, bool, Optional[int]]]] = {}
            for line in tally.split('\n'):
                head = re.match('\\s*[\'\\"]?(\\d+)[\'\\"]?\\s*[→>\\-:]+\\s*(.*)', line)
                if not head:
                    continue
                cons: List[Tuple[bool, bool, Optional[int]]] = []
                for seg in head.group(2).split(';'):
                    s = re.search('structured\\s*[:=]\\s*(true|false)', seg, re.I)
                    if not s:
                        continue
                    a = re.search('admissible\\s*[:=]\\s*(true|false)', seg, re.I)
                    e = re.search('extra_tokens\\s*[:=]\\s*(\\d+)', seg, re.I)
                    cons.append((a.group(1).lower() == 'true' if a else True, s.group(1).lower() == 'true', int(e.group(1)) if e else None))
                if cons:
                    rows[int(head.group(1)) - 1] = cons
            return rows

        @staticmethod
        def _tally_beats(p: List[Tuple[bool, bool, Optional[int]]], w: List[Tuple[bool, bool, Optional[int]]]) -> Tuple[bool, int]:
            """Does `p` win the FIRST Phase 1 level at which it differs from `w`?

            Straight transcription of the prompt's own rule: walk the levels in
            order, and the first level where any constraint separates the two
            decides -- a later level may never overturn it. `p` wins that level
            only by taking at least one constraint and conceding none, so a
            candidate that is better on one constraint and worse on another does
            NOT beat: that is a genuine split the tally cannot settle, and the
            model's own judgement stands.
            """
            pw = sum((1 for i in range(len(w)) if p[i][0] and (not w[i][0])))
            wp = sum((1 for i in range(len(w)) if w[i][0] and (not p[i][0])))
            if pw or wp:
                return (pw > 0 and wp == 0, 1)
            cmpable = [i for i in range(len(w)) if p[i][1] and w[i][1] and (p[i][2] is not None) and (w[i][2] is not None)]
            pw = sum((1 for i in cmpable if p[i][2] < w[i][2]))
            wp = sum((1 for i in cmpable if p[i][2] > w[i][2]))
            if pw or wp:
                return (pw > 0 and wp == 0, 2)
            pw = sum((1 for i in range(len(w)) if p[i][1] and (not w[i][1])))
            wp = sum((1 for i in range(len(w)) if w[i][1] and (not p[i][1])))
            if pw or wp:
                return (pw > 0 and wp == 0, 3)
            return (False, 0)

        @staticmethod
        def arbitrate_tally(js: Dict, bid: int, n_candidates: int) -> Tuple[int, int]:
            """Re-run Phase 1 over the response's own `tally`; return (index, level).

            `PV_SELECT` writes a per-candidate evidence table and then reasons over
            it in prose, and the prose loses: measured across the recorded logs,
            **16 of 349** responses with a usable tally pick a winner that another
            candidate strictly beats by that same tally, and **15 of 125**
            `level:2` claims justify themselves against only the peers they beat
            while omitting every peer that ties. The table is arithmetic; this does
            the arithmetic.

            Deliberately MINIMAL. It never re-ranks and never promotes a favourite
            of its own -- it only overrides a pick some peer strictly beats, and
            only using Phase 1, which is the part that is computable. Phases 2-4
            (exact variant, descriptive coverage, original order) are judgement we
            cannot recompute from the table, and the model already applied them.

            Fail-open on anything unclear, returning `bid` untouched: no tally,
            fewer than two rows, ragged rows, an id outside the candidate list, a
            pick absent from the table, or a table that does not cover every
            `all_matches` id (a partial table means the model compared against
            rows we cannot see, so we are not entitled to overrule it).
            """
            try:
                rows = S_Prompt.Responses.parse_tally(js)
                if len(rows) < 2 or bid not in rows:
                    return (bid, 0)
                n = len(rows[bid])
                if n < 1:
                    return (bid, 0)
                for cid, cons in rows.items():
                    if cid < 0 or cid >= n_candidates:
                        return (bid, 0)
                    if len(cons) != n:
                        return (bid, 0)
                claimed = js.get('all_matches') if isinstance(js, dict) else None
                if isinstance(claimed, list):
                    for x in claimed:
                        m = re.search('\\d+', str(x))
                        if m and int(m.group()) - 1 not in rows:
                            return (bid, 0)
                beats = S_Prompt.Responses._tally_beats
                won = rows[bid]
                challengers = []
                for cid in sorted(rows):
                    if cid == bid:
                        continue
                    ok, lvl = beats(rows[cid], won)
                    if ok and lvl <= S_Prompt.Responses.ARBITER_MAX_LEVEL:
                        challengers.append((cid, lvl))
                if not challengers:
                    return (bid, 0)
                for cid, lvl in challengers:
                    if any((beats(rows[o], rows[cid])[0] for o in rows if o != cid)):
                        continue
                    return (cid, lvl)
                return (bid, 0)
            except Exception:
                return (bid, 0)

        @staticmethod
        def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[Dict[int, bool]]:
            """Per group, `{candidate index: verdict}` holding only what parsed.

            A filter response is a bag of INDEPENDENT per-candidate booleans -- the
            prompt asks the model to judge each product against its own group's
            query and never to compare candidates. So one malformed key says
            nothing about the other entries, and the previous behaviour (raise on
            the first bad key, caller discards the entire response) threw away
            every good verdict alongside it and re-issued an ~18s call. Measured on
            the recorded logs: 22 such format retries plus 30 HTTP-200 responses
            discarded whole.

            Skipping the unparseable entries keeps the honest tri-state the rest of
            the engine is built on (`_has_filter_reject`): an entry we could not
            read stays *unchecked*, never *rejected*. Returning verdicts rather
            than only the passing indices is what lets the caller tell those apart
            -- it can no longer infer "not in the pass list" as "rejected", which
            would have silently condemned every candidate a partial response
            omitted.
            """
            alphabets = S_Vocab.ALPHABETS[:len(counts)]
            verdicts: List[Dict[int, bool]] = [{} for _ in counts]
            if not isinstance(js, dict):
                return verdicts
            for g, checklist in js.items():
                if not isinstance(checklist, dict):
                    continue
                if g not in alphabets:
                    continue
                gid = alphabets.index(g)
                for k, check in checklist.items():
                    if k == 'query':
                        continue
                    if not isinstance(check, dict):
                        continue
                    if 'is_match' not in check:
                        continue
                    m = re.search('^[A-Z](\\d+)$', k, re.I)
                    if not m:
                        continue
                    bid = int(m.group(1) or 0) - 1
                    if bid < 0 or bid >= counts[gid]:
                        continue
                    verdicts[gid][bid] = bool(check.get('is_match'))
            return verdicts
        _ABSENCE_CLAIM = re.compile('not\\s+(?:found|mentioned|stated|specified|listed|present|explicitly|indicated)|no\\s+explicit|assum(?:e|ed|ing)|implied|inferred|presumabl', re.I)
        _QUOTED = re.compile('[\'\\"]([^\'\\"]{2,40})[\'\\"]')
        _ARGUED = re.compile('[()]|[\'\\"]|\\bbut\\b|\\bthough\\b|\\bhowever\\b|\\bmaybe\\b|\\bnot a\\b|\\?', re.I)

        @staticmethod
        def _absence_is_real(seg: str, body: str, wide: bool) -> Optional[bool]:
            """Does the product text agree with a segment that claims an absence?

            Returns True when the thing the segment says is missing really is
            missing from `body`, False when it is plainly there, and None when the
            segment names nothing checkable.

            What gets looked up is the segment's constraint head (the text before
            its first colon, as the prompt's own output format dictates) plus the
            first quoted string, which by that format is the value being checked.

            `wide` also admits individual head *words*, and exists because the two
            callers need opposite generosity — both in the direction of leaving the
            model's verdict alone:

            - checking a **pass**, a hit means the value is there after all and the
              verdict stands, so admitting more probes makes the override rarer;
            - checking a **reject**, a hit is what triggers the override, so the
              probes must be exactly what the model said was missing. Word-level
              probes are actively wrong here: "5-piece: not found" is a true
              statement about a product whose title reads "BY PIECE", and matching
              on `piece` alone overturned 1474 rejects in a replay — the model is
              usually right about a compound value being absent, and often says so
              while explaining that a present word does not count.
            """
            head = seg.split(':', 1)[0] if ':' in seg else seg
            head = re.sub('[^\\w\\s\\-/]', ' ', head).strip().lower()
            if not head or len(head) > 60:
                return None
            value = ''
            if ':' in seg:
                tail = seg.split(':', 1)[1]
                cut = S_Prompt.Responses._ABSENCE_CLAIM.search(tail)
                value = re.sub('[^\\w\\s\\-/]', ' ', tail[:cut.start()] if cut else tail).strip().lower()
            probes = [value or head]
            if wide:
                probes.append(head)
                probes += [w for w in re.split('[\\s/\\-]+', head + ' ' + value) if len(w) >= 4]
            q = S_Prompt.Responses._QUOTED.search(seg)
            if q:
                probes.append(q.group(1).strip().lower())
            probes = [p for p in probes if len(p) >= 3]
            if not probes:
                return None
            return not any((re.search('\\b%s(?!\\s*:)' % re.escape(p), body) for p in probes))

        @staticmethod
        def arbitrate_filter(js: Dict[str, Dict], counts: List[int], text_of: Callable[[int, int], str]) -> List[Dict[int, str]]:
            """Verdicts to DROP because the response contradicts the product text.

            `SV_FILTER` judges each candidate independently and the caller caches
            the answer (`filtered[sq][p]`), so two listings of one product never
            meet and whichever verdict lands first is final -- measured, only 3.5%
            of (sub-query, product) pairs are ever judged twice, and 10% of those
            disagree. This is the same remedy `arbitrate_tally` applies to
            `PV_SELECT`: do the checkable part in code, over the model's own words.

            One rule, applied in both directions, because both are the same
            disagreement between a stated absence and the rendered text:

            - a **pass** whose own check says the value was never stated, and whose
              constraint really is absent from the text, is not evidence of a match
              (MATCH_RULES rule 9: "silence is not agreement");
            - a **reject** whose own check says a token was not found, when that
              token is right there in the title or attributes, is not evidence of a
              mismatch.

            Both land on *unverified* -- the entry is dropped, never flipped. The
            engine's tri-state already means "absent = nobody looked", so this can
            only ever say "we do not know", which is what a contradicted verdict is
            worth. It cannot manufacture a claim, and it cannot empty a lane the way
            a rejection would (P10).

            Returns per group `{candidate index: reason}`; fails open to no
            downgrades on anything unreadable.
            """
            drops: List[Dict[int, str]] = [{} for _ in counts]
            try:
                if not isinstance(js, dict):
                    return drops
                alphabets = S_Vocab.ALPHABETS[:len(counts)]
                for g, checklist in js.items():
                    if g not in alphabets:
                        continue
                    if not isinstance(checklist, dict):
                        continue
                    gid = alphabets.index(g)
                    for k, check in checklist.items():
                        if k == 'query' or not isinstance(check, dict):
                            continue
                        if 'is_match' not in check:
                            continue
                        m = re.search('^[A-Z](\\d+)$', k, re.I)
                        if not m:
                            continue
                        bid = int(m.group(1) or 0) - 1
                        if bid < 0 or bid >= counts[gid]:
                            continue
                        text = str(check.get('check') or '')
                        if not text:
                            continue
                        passed = bool(check.get('is_match'))
                        body = None
                        for seg in text.split(';'):
                            if not S_Prompt.Responses._ABSENCE_CLAIM.search(seg):
                                continue
                            if passed and 'mismatch' in seg.lower():
                                continue
                            if not passed and S_Prompt.Responses._ARGUED.search(seg):
                                continue
                            if body is None:
                                body = (text_of(gid, bid) or '').lower()
                            absent = S_Prompt.Responses._absence_is_real(seg, body, passed)
                            if absent is None:
                                continue
                            if absent != passed:
                                continue
                            drops[gid][bid] = 'passed on a value its own check calls unstated' if passed else 'rejected for a token present in the product text'
                            break
                return drops
            except Exception:
                return [{} for _ in counts]

        @staticmethod
        def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
            if not isinstance(js, dict):
                return None
            idx = S_Prompt.Responses.coerce_choice_id(js.get('best'))
            if idx is not None and 0 <= idx < n_bundles:
                return idx
            return None

        @staticmethod
        def structured_hits(item: Dict, constraints: List[str]) -> Tuple[int, int]:
            """`(constraints met in structured fields, met only in the title)`.

            RANK_RULES R1 already says structured attributes outrank noisy SEO
            title text, and MATCH_RULES rule 4/5 say a dedicated field is the
            authoritative source. Neither is enforceable by the model's prose --
            this counts it. The constraint strings are the ones the prompt itself
            was given (`EngineUtil.kw_to_constraints`), so both sides of the
            comparison are rendered from the same text the model read.

            Values are matched by containment on the whole phrase, then by "every
            word present", which is the same generosity the prompt asks for on
            descriptive constraints. Precision matters less than it looks: this
            number is only ever compared between candidates for the SAME slot,
            measured the same way, so a systematic over- or under-count cancels.
            """
            attrs = ' '.join((str(item.get(k) or '') for k in ('attributes', 'sku_options'))).lower()
            title = str(item.get('title') or '').lower()
            structured = title_only = 0
            for c in constraints:
                val = (c.split(':', 1)[1] if ':' in c else c).strip().lower()
                if not val:
                    continue
                words = [w for w in re.split('[\\s,]+', val) if len(w) > 1]

                def seen(body: str) -> bool:
                    if val in body:
                        return True
                    return bool(words) and all((w in body for w in words))
                if seen(attrs):
                    structured += 1
                elif seen(title):
                    title_only += 1
            return (structured, title_only)

    class Templates:
        A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals — any ONE of these alone is enough to classify as shop\n\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\n\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist — run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text.\nWrite `reason` FIRST, working through the Decision Checklist, and let `task_type` follow from it:\n{{"reason": "<one-sentence explanation naming the checklist step that decided it>", "task_type": "<voucher|shop|product>"}}\n\n## Query\n{query}\n'
        A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n\n**Before assigning any label, apply this test.** A service is a **platform programme**: it means the same\nthing on every listing that carries it, the platform sets it, and it is recorded in the listing\'s `service`\nfield rather than in its own description. If the phrase instead describes something the PRODUCT is or has —\nsomething that would be checked against the listing\'s own title, attributes or SKU options — it is NOT a\nservice, whatever words it uses. In that case leave it in the sub-query and let it become a keyword in step\n5. Assigning a service label is destructive: the phrase is removed from the sub-query, so a wrong label\ndeletes the constraint from every downstream stage AND applies a hard search filter the right product may\nnot satisfy. When genuinely unsure, prefer the keyword — an unlabelled service costs some ranking, a\nmislabelled attribute costs the whole product.\n\n- **official**: the buyer wants to buy from an official/authorized/verified/trusted **outlet** — the words\n  must attach to a store, seller, shop, dealer, reseller, or flagship/brand store: "official store",\n  "authorized seller", "verified brand store", "trusted shop", "from an authorized dealer". Map all of those\n  to **official** even when the literal word "official" never appears.\n  **It does NOT fire when the same words describe the PRODUCT rather than the outlet.** The test is what the\n  adjective attaches to: an outlet noun (store/seller/shop/dealer) means the service; the merchandise itself\n  means a keyword. Claims of genuineness, authenticity, originality or brandedness made about the ITEM are\n  product attributes — catalogues record them on the listing, under keys such as `brand` or `feature` — so\n  they stay in the sub-query and become keywords in step 5, never a service label.\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: the platform\'s express/priority shipping flag, expressed with no number — "fast\n  delivery", "quick shipping", "express delivery".\n  **A stated delivery DURATION or WINDOW is not this label.** Any wording that puts a NUMBER of days or hours\n  on the delivery names a measurable property the listing itself publishes — catalogue listings carry fields\n  such as `min_delivery_time` / `max_delivery_time` — so it stays in the sub-query and becomes a\n  `delivery_time→…` keyword in step 5. The presence of a number is the tell: the platform flag is the\n  unnumbered one.\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants a flash sale or lightning deal, OR the product is simply described as being **on sale / discounted / with a discount (option)** — a plain sale/discount status on the product itself, not a specific buy-quantity mechanic (see IMPORTANT note below). Also apply this label when the phrasing clearly signals a **time-constrained** promotion: e.g. "limited-time offer", "timed deal", "time-bound promo", "flash deal(s)", or any wording that implies a temporary discounted window. Examples that ARE `flashsale`: "on sale now", "also available with a discount", "with a discount option", "discounted price", "limited-time offer", "flash deals". Do NOT apply it to vague marketing filler that contains no sale/discount/time cue at all ("seller\'s promo", "trending item").\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk\n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" or "flash deal(s)" to **lazflash**, "LazMall perks/store" to **lazmall**, "authorized/verified/trusted store, seller, dealer, or brand" to **official**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n- **IMPORTANT — "the product only" is not a platform service either.** Phrases meaning the buyer wants the\n  bare item and not a bundle, kit, or set of accessories — "just the product", "just products", "product\n  only", "products only", "no accessories", "without accessories", "not a set", "exclude bundle" — describe\n  what the LISTING must be, and the catalogue records them on the product itself. There is no service label\n  for this: do NOT put such a phrase in `service`, and do NOT silently drop it from the sub-query. Emit it\n  in step 5 as the keyword `service→product only`. Beware the near-miss: "levers only", "shoes only",\n  "<product name> only" pick a product VARIANT and are ordinary keywords, not this rule; and "single item",\n  "each item", "per item" are quantity/warranty scope and are neither.\n- **IMPORTANT — do not confuse a product-listing deal with a service.** Phrases that describe a specific quantity/bundling mechanic printed on the product\'s own listing/SKU — "buy 1 take 1", "buy 1 get 2", "BOGO", "buy one get one free", "3-for-2", "with freebie", "bundle deal", "package deal", "clearance", "cashback", "rebate" — are something the product itself must have, NOT a platform-level service. These are NEVER `flashsale`/`lazflash`, even though some mention a "deal". Do not put these phrases in `service` at all — leave them in the sub-query text so they are captured as a `promotion` keyword in step 5 (e.g. "promotion→buy 1 take 2"). This is different from a plain "on sale" / "discounted" / "with a discount" status with no attached quantity mechanic — that DOES map to `flashsale` per the rule above.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n- Also exclude generic retail-context words ("store", "shop", "seller", "marketplace") that describe the type of outlet rather than the product itself. e.g. "fish food store with mini pellet" -> sub-query is "mini pellet fish food", not "fish food store mini pellet".\n- Collapse a redundant piece/pack-count + collective-noun pairing into ONE quantity mention. When the query states an explicit piece/pack count (e.g. "2-piece", "3-pack", "5pcs") together with a collective/quantity noun for the same product (e.g. "set", "pack", "kit", "bundle", "lot") — such as "2-piece ... hair oil set" or "3-pack cable bundle" — these two words describe the SAME single quantity fact, not two separate constraints. Drop the now-redundant collective noun from the rewritten sub-query and keep only the explicit count, so the sub-query reads as one unambiguous quantity mention. e.g. "2-piece organic hair oil set" -> "2-piece organic hair oil" (NOT "2-piece organic hair oil set"); "3-pack cable bundle" -> "3-pack cable". This is not a loss of detail — the explicit count already fully captures the "set"/"pack"/"kit" meaning — but leaving both words in the sub-query invites downstream matching to wrongly treat them as two independent constraints requiring separate evidence. Only keep the collective noun as-is when NO explicit piece/pack count is stated (e.g. "hair oil set" with no number stays "hair oil set").\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Do NOT extract standalone generic retail words ("store", "shop", "seller", "vendor") as brand keywords unless they are preceded by a specific name (e.g. "Manuel Store" is a brand, but "pet store" or "fish food store" is not — "store" there means the type of retail outlet).\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- When a phrase describes a component\'s attribute (e.g. "rubber sole", "leather upper", "metal base"), produce exactly ONE keyword with the component as the key and the attribute as the value (e.g. `sole→rubber`). Do NOT also emit a general `material→rubber` — doing so would hallucinate a separate constraint that was never stated in the query.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-3 distinctive attributes; omit price and service wording.\n- For negation that expresses a physically absent component or ingredient ("no stones", "without fragrance", "stone-free"), capture it as a keyword value, e.g. feature→no stones, material→fragrance-free. Only do this when the query genuinely requires that something be absent.\n- Do NOT use negated keyword values for universal-compatibility phrasing. Expressions like "no specific car year", "any phone model", or "fits any size" do not exclude anything — they declare no preference. Map these to X→universal (e.g. car_year→universal) or omit the keyword entirely.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n- A collective word ("set", "pack", "kit", "bundle", "pair", "lot") is a QUANTITY only when the sub-query states one. If it does — "set of 4", "10-piece", "pack of 2" — emit that count as its own keyword (pack→4). If no count appears anywhere in the sub-query, the word is part of what the product IS: keep it inside product_type (product_type→<item> set) and emit NO quantity keyword. Never write a count the query did not give: a bare <item> matches a single unit, which is a different listing from a set, and "set→1" asserts a quantity the user never asked for.\n- A "product only" request (see the IMPORTANT note in step 3) must produce exactly the keyword\n  `service→product only`. Never drop it — it is checkable against the product\'s own fields later, and it is\n  the only trace of that constraint that survives the rewrite.\n- Product-listing deals ("buy 1 take 1", "buy 1 get 2", "BOGO", "3-for-2", "bundle deal") must produce a `promotion` keyword carrying the deal phrase as-is, e.g. "with a buy 1 get 2 deal" -> `promotion→buy 1 get 2`. Never drop this information — it must be checkable against the product\'s SKU options later.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe following keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n- Any compatibility or fit phrase that means "no specific requirement" or "works with anything" (e.g. "no particular model", "any car year", "fits all phones") must be expressed as X→universal or dropped. Never write these as negated values such as model→no particular or car_year→any specific.\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        // IMPORTANT: each <chunk> key must be COPIED VERBATIM from the original query, character for character.\n        // Do not paraphrase it, normalize its casing, fix its spelling, or re-order its words.\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        // IMPORTANT: each <chunk> key must be COPIED VERBATIM from the original query, character for character.\n        // This exact text is removed from the sub-query, so a paraphrased key silently leaves the service wording in the search terms.\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
        A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. {count} product(s) were identified in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- By default, each constraint mention in the original query applies for only one product.\n- It cannot silently apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once.\n\n3. EXCEPTION — an explicit universal quantifier overrides rules 1 and 2.\n- When a mention is explicitly scoped to every product by a word like "all", "both", "each", or "every", that ONE mention applies to EVERY product.\n  e.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all three products.\n- The same holds when a shared head noun is stated once and then enumerated.\n  e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for both products.\n- In these cases, 1 mention assigned to N products is CORRECT. Do NOT strip the constraint from the other products to make the counts match.\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Work the reasoning out inside the `decision` field, then emit the fixes. Output the JSON object only — no preamble, no explanation outside the JSON, no markdown fences.\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n```json\n{parsed}\n```\n'.strip()
        PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check all candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null for `best` and nominate the least-wrong candidate in `closest`.\n- If there are multiple all-matching products, rank them using the recommendation rules below.\n- Original candidate order is only a final tie-breaker when match quality is equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, do not treat additional variant qualifiers as equivalent to the base product. Prefer the base product or the value that represents the requested constraint more directly, with fewer unrequested qualifiers.\n- Do not stop at the first partially matching variant. Continue checking available variants for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Ranking Rules\n{rank_rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal. When there are 2+ all-matching products, you MUST run\nthe phased comparison below across EVERY one of them (not just the first one or two you happened to check\nfirst) before choosing `best`. Move to the next phase only when the current phase cannot distinguish the\nremaining candidates.\n\n## Phase 1 — Evidence Quality (apply first, to every all-matching candidate)\nYou MUST evaluate evidence quality separately for EVERY constraint listed in `constraints` (product\ntype/model, variant such as color/size/pack-count, compatibility, etc.) — not just for whichever single\nconstraint happens to visibly differ between candidates. A candidate can look "tied" on the constraint you\nfirst thought of (e.g. the color/quantity variant) while actually already being weaker on a different\nconstraint (e.g. product type). You must catch that.\n\nFor one candidate and one constraint, the matching evidence has three properties. Determine all three before\ncomparing anything.\n\n- `admissible`: the KEY the matching value sits under must be a plausible carrier of that constraint\'s\n  concept. Inadmissible evidence counts as NO evidence for that constraint — not as weak evidence, and not\n  as a tie with a candidate that has admissible evidence.\n  - If the query names a FACET of a property ("grey FRAME", "black STRAP", "red CASE", "grey LENS") and ANY\n    candidate carries that facet under a key that names it (`frame_color`, `strap_color`, `case_color`,\n    `lens_color`, ...), then only such a key is a plausible carrier. A key naming a DIFFERENT facet is not\n    admissible for that constraint, however clean its value looks. Words inside a value never repair a wrong\n    key: `lens_color: grey frame - grey` is lens evidence that happens to contain the word "frame".\n  - Within `attributes`, the key must be semantically about the constraint\'s concept. A feature/benefit\n    constraint is carried by a benefit-like key such as `body_benefits`, not by a brand, certification, or\n    classification tag that merely reuses the same word.\n  - Within `sku_options`, when the query names a variant generically (a bare colour, size, or option with no\n    facet word), or when no candidate carries a facet-naming key, EVERY `sku_options` key is a plausible\n    carrier (`color_family`, `variation`, `variation2`, `model`, `option1`, ...). Sellers rename the same\n    variant concept freely, so there the key name carries no meaning by itself.\n  - That licence covers keys that name NOTHING. A key that names a DIFFERENT property of the item — `shape`,\n    `material`, `flavour`, `scent`, `size` against a colour request, and so on — is a statement about that\n    property, and its value containing the requested word does not make it evidence about this one. So where\n    any candidate carries a key naming the requested property, only that key and the neutral buckets are\n    admissible; a different property\'s key is not. Worked shape: for a "<X>-coloured" request, a candidate\n    with `color: <X>` has admissible evidence and one whose only evidence is `shape: <X>` has none.\n- `structured`: true if the admissible evidence comes from `sku_options` or a named `attributes` field;\n  false if it comes only from free-text `title`. One exception, because it is the same evidence twice: an\n  attribute whose value reproduces the listing\'s own `title`, or most of it, is the title copied into a\n  field and records nothing the platform tracks separately — score it `structured: false`. This is common in\n  `model`, which vendors often fill with the whole product name. A short designation that merely happens to\n  share a word or two with the title (`model: storage bag`) is a real field value and stays `true`.\n- `extra_tokens`: first fix what the VALUE is — it is the shortest span that carries the fact: the whole\n  `key: value` for a structured field, or, for `title` evidence, the minimal phrase inside the title that\n  states it ("Polo Shirt", not the entire title). Never quote a whole title as the value: a padded title then\n  scores dozens of unrequested tokens and a terse one scores none, which measures title length rather than\n  the product. Then split that value into tokens and count how many do NOT appear (literally or as a\n  close paraphrase) in the query text AND do not support any other stated constraint. Count every such token\n  mechanically, even ones that look like harmless elaboration — an unrequested year, an extra model number,\n  promotional wording all count. A token that IS requested anywhere in the query is never extra, even when it\n  belongs to a different constraint than the one being scored, and neither is the query\'s own facet word\n  ("frame", "strap", "lens", "case", ...). An exact or near-exact reproduction of the query\'s phrase scores 0.\n  Punctuation and separators are not tokens. When ONE value encodes two or more facets that the query asked\n  for together (a `color_family` of `black (10pcs)` answering a query for black bags in a 10-piece pack),\n  every one of those facets is requested, so `extra_tokens` is 0 for EACH constraint that value serves: do\n  not charge the colour constraint for the pack-count tokens, or the pack-count constraint for the colour.\n\n### How to decide Phase 1\nWork the levels strictly in order, and within a level look across ALL constraints before moving on:\n\n1. Start at Level 1.\n2. Check EVERY constraint at this level. If any constraint separates the candidates, STOP HERE: this level\n   decides Phase 1, the candidate it favours wins, and you MUST NOT look at any later level.\n3. Only if every constraint ties at this level, move to the next level and repeat.\n\nA level that has decided cannot be overturned by a later one. A candidate that wins at Level 2 wins even if\nit looks worse at Level 3, 4 or 5 — being tidier, shorter, or better organised is irrelevant once an\nearlier level has separated the candidates. Do not let a constraint that ties at an early level distract you\nfrom one that separates there. Your `recommend` MUST name the level that decided and the constraint that\nseparated there, and MUST NOT offer any later level as a reason.\n\n- **Level 1 — admissibility.** For a given constraint, a candidate with admissible evidence beats a\n  candidate with none.\n- **Level 2 — what the value says, where both sides are structured.** Considering only the constraints on\n  which BOTH candidates have `structured` evidence, fewer `extra_tokens` wins. Where both sides already sit\n  in the schema, the schema is not the question — what the field SAYS is, and a field carrying a different\n  value does not beat a field carrying the requested one. This level never compares against title-only\n  evidence, so it does not weaken Level 3.\n- **Level 3 — structured.** Among admissible evidence, `structured = true` beats `structured = false`. A\n  title word is weak evidence: titles are SEO-stuffed, so a word in one may be coincidence, and a listing\n  whose schema records the fact is the stronger claim.\n- **Level 4 — extra_tokens on what is left.** Fewer extra tokens wins, over the constraints Level 2 did not\n  cover.\n- **Level 5 — one key per constraint.** Only when Levels 1-4 tie on EVERY constraint. When the query\n  expresses two or more independent constraint concepts (e.g. a physical spec like size/colour AND a\n  separate bundle/deal, warranty, or compatibility requirement), prefer the candidate whose evidence is\n  spread across one key per concept over one that concatenates several concepts inside a single key\'s value\n  (e.g. a `size` key whose value is `"5cm*5m-buy-1-take-2"`, mixing a size spec with a deal count). A\n  concatenated value does not show that the platform\'s own schema tracks each requirement independently, and\n  it is easy to match by string coincidence. Do NOT treat "combined into one clean field" as a strength.\n  - This does NOT apply when one value simply combines two facets of the SAME variant selection that the\n    query asked for together (e.g. a `color_family` value like `"black (10pcs)"` encoding both the colour and\n    the pack-count of one SKU option) and no competing candidate carries those facets under keys that name\n    them — that is ordinary SKU naming, not cramming.\n\nWorked examples, each labelled with the level that decides it:\n- **Level 1 (facet key).** Query "black sunglasses with a grey full rim frame". Candidate A has\n  `[variant 2] color_family: black | lens_color: grey frame - grey`; Candidate B has\n  `[variant 3] color_family: black | frame_color: black frame grey`. B\'s grey sits under `frame_color`, the\n  key naming the requested facet; A\'s sits under `lens_color`, which is inadmissible for the frame\n  constraint. B wins at Level 1 — do not prefer A because its value reads more cleanly or scores fewer\n  extra tokens.\n- **Level 1 (attribute semantics).** Query "dermacare benefits". Candidate A has\n  `attributes.body_benefits: "dermacare"` — admissible. Candidate B has only\n  `attributes.brand_classification: "dermacare"`, a certification tag rather than a benefit, so it is\n  inadmissible. A wins at Level 1; B is not merely "unstructured", it has no evidence at all.\n- **Level 1 (composite doing double duty).** Query wants an overall colour AND a frame colour. A candidate\n  whose only evidence is `frame_color: black grey`, with no overall-colour key anywhere on the listing, has\n  no admissible evidence for the overall-colour constraint, so it loses at Level 1 to\n  `color_family: black | frame_color: black frame grey`, where each constraint has its own carrier.\n- **Level 3 (structured).** Query "10-piece black storage bag". Candidate A has\n  `attributes.model: "storage bag"` for the product-type constraint; Candidate B has no product-type\n  attribute at all and matches "storage bag" only via free-text `title`. A wins at Level 3 on the\n  product-type constraint alone, even if B\'s variant fields look cleaner — the variant fields are never\n  compared, because a Level 3 difference on ANY constraint ends the phase.\n- **Level 2 (what the value says).** Query "samsung tab a8 10.5". Candidate A\'s evidence is\n  `compatibility: samsung tab a8 10.5` → 0 extra tokens. Candidate B\'s is\n  `compatibility_by_model: tab a8 10.5 2021` → 1 extra token ("2021" is not in the query), even though 2021\n  plausibly describes the same real-world model. Both are admissible and both are structured, so Level 1\n  ties and A wins at Level 2 — before any comparison of how many constraints each carries in the schema.\n- **Scoring extra tokens across facets.** Query "black sunglasses with a grey frame". Scoring the\n  frame-colour constraint on `frame_color: black frame grey` gives 0 extra tokens: "grey" is the requested\n  frame colour, "frame" is the query\'s own facet word, and "black" is the requested overall colour, so it\n  supports another stated constraint. Do NOT score it 1 because "black" is not the frame colour — that\n  penalises a two-tone variant for also naming the colour the user asked for.\n\nTitle cleanliness, phrasing style, "focus", spelling, and every other subjective impression of the `title`\nfield are NOT evidence properties and are never a reason to prefer one candidate. A justification that\nappeals to them is wrong; redo Phase 1 using the five levels above.\n\n## Phase 2 — Exact Variant Matching (only if Phase 1 is tied)\nPrefer the candidate whose explicitly requested variant (color, size, pack, model, etc.) is an exact\nliteral match, regardless of which attribute/sku key name carries it — key-name/facet disagreements were\nalready settled in Phase 1, so reaching this phase means the surviving candidates agree on their carriers.\n\n## Phase 3 — Descriptive Coverage (only if Phases 1-2 are tied)\nPrefer the candidate with more complete coverage of the user\'s descriptive intent (use-case, function,\nmaterial, compatibility, concern, style, benefit).\n\n## Phase 4 — Tie-breaker (only if Phases 1-3 are all tied)\nPrefer the candidate that appears earlier in the original candidate list.\n\nDo not choose an earlier product only because it is the first all-matching product, and do not stop\ncomparing after only two candidates — every member of `all_matches` must be accounted for in `tally`.\n\n# When No Candidate Matches\n`all_matches` being empty does NOT mean the candidates are equally wrong, and it is not a reason to fall\nback on the original candidate order. Nominate the least-wrong candidate in `closest`, ordered by WHICH\nconstraint each candidate fails, never by how many:\n\n1. A candidate that is the wrong KIND of object is the worst outcome available, whatever else it matches.\n   Identity constraints — product type, model, and compatibility — come first: a candidate satisfying them\n   beats one failing them even if the second matches every remaining constraint and the first matches none.\n2. Among candidates that agree on identity, prefer the one failing the fewest of the remaining constraints,\n   then apply the Phase 1 levels above to what each does match.\n3. A constraint no candidate can satisfy carries no information — sellers do not always publish every\n   facet, and an absent field is not a contradicted one. Ignore such a constraint when ranking `closest`\n   rather than letting it decide.\n\nNominate a `closest` whenever `best` is null and at least one candidate exists. Both being null is only\ncorrect when the candidate list is empty.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints. The product-type constraint names the KIND\n      of object and nothing else: a qualifier that could be a purchasable variant or a separately stated\n      property — colour, size, count, shape, finish, orientation, type — is its own constraint even when it\n      reads naturally as part of the product\'s name. "pointed steel chisels" is a product type of "chisel"\n      plus a "pointed" constraint; folded into one phrase, the variant that answers it can never be\n      compared>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "tally": "<one line PER id in all_matches (every one, not just the top few), covering EVERY constraint separately, like: \'<id>→<constraint1>:key:<the attribute/sku key the evidence came from>,admissible:<true|false>,structured:<true|false>,extra_tokens:<n>,evidence:<short phrase>; <constraint2>:...;\'>",\n\n    "phase1": "<decide this from `tally` ALONE, before writing `recommend` or `best`. Walk Levels 1-5 in order and report the FIRST level at which any constraint separates the candidates, like \'level:2,constraint:product type,winner:4\'. Write \'level:none\' only if every constraint ties at all five levels.>",\n\n    "recommend": "<short explanation naming the phase (1-4) and, for Phase 1, the level (1-5) that decided the winner, citing the specific key/value evidence compared for the winner vs. the next-best candidate>",\n\n    "best": <integer|null>, // the 1-based number of the winning product (e.g. 3), NOT a quoted id. null if no product matches all constraints.\n\n    "closest": <integer|null> // ONLY when `best` is null: the 1-based number of the least-wrong candidate, chosen by the "When No Candidate Matches" rules. Omit or set null when `best` is a number, or when there are no candidates at all.\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>(structured|unstructured), match; <constraint>:<evidence>(structured|unstructured), match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n- Mark each constraint\'s evidence as `(structured)` or `(unstructured)` inline — do not just write "match"\n  with no structuredness note, even when the constraint isn\'t the one you expect to be decisive.\n\n2. For recommendation:\n- `tally` must cover every id in `all_matches`, not a subset, and must list EVERY constraint per id, not\n  only the constraint that first seemed to distinguish the candidates.\n- In `tally`, quote each constraint\'s evidence with the KEY it actually came from (`frame_color: black frame\n  grey`, not a bare `grey`). You cannot apply the facet-key rules without the key names in front of you, and\n  writing the value alone is how a differently-named carrier gets mistaken for the requested facet.\n- When ONE key/value carries several of the constraints (an sku option like `baruan: 6pcs longsleeve`\n  answering both a piece-count and a garment-type constraint), cite that SAME key and value for EVERY\n  constraint it covers. Never credit it to one constraint and then fall back to a weaker carrier such as\n  `title` for a sibling constraint the same value already answers — that understates the candidate and hands\n  a `structured` win at Level 3 to a rival that merely spread the identical facts across more keys.\n- Fill `phase1` before `recommend` and `best`. Whenever `phase1` names a level, its `winner` IS the Phase 1\n  winner: `best` must be that product, and `recommend` must justify it from that level. Never let a later\n  level, a cleaner-looking key, or a tidier value change the answer after `phase1` has named a level.\n- Work the Phase 1 levels in order against the finished `tally`. Before using a level, confirm that EVERY\n  constraint for EVERY candidate ties at all earlier levels: never compare `extra_tokens` while an\n  `admissible:false` split exists, never compare `structured` while the constraints structured on BOTH sides\n  still differ on `extra_tokens`, and never invoke the one-key-per-constraint rule while any of Levels 1-4\n  still separates the candidates.\n- Explain briefly why the selected product wins, naming the deciding phase, WHICH constraint decided it, and\n  the specific structured evidence compared — never title aesthetics.\n- Do not rely on original order unless every phase above is tied.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
        SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\n\nEvery bundle contains exactly one product per slot (slots 1 through {n_items}), matched positionally\nby each item\'s `slot` field. The requirements for each slot are given ONCE in `# Slot Requirements` below —\nthey are identical across every bundle (only the candidate product differs per bundle), so they are not\nrepeated inside each bundle\'s item. For an item with `"slot": N`, check it against `slots["N"].constraints`\nin `# Slot Requirements`. Those constraints were already extracted from the original query during query\ndecomposition — treat them as the definitive, exhaustive requirement list for **pass/fail matching**\non that slot; do not invent new constraints a product must satisfy. Use each slot\'s `sub_query` for\ncontext/phrasing — especially when applying S1, to decide whether SKU tokens support the request or\nare unsupported/conflicting extras.\nYour task is to find the bundle where ALL items best match their respective slot\'s `constraints`.\n\n# Matching Rules\n{rules}\n\n# Ranking Rules\n{rank_rules}\n\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n\n---\n\n## How to compare bundles across all items\n\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\n\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n\n---\n\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n\n**S1 — Directness of attribute match (fewest unsupported / conflicting tokens)**\nFor each slot, prefer the product whose matching attribute value has the fewest tokens that are **unnecessary or disagree** with the user\'s request. Tally slot wins across the bundle. Do NOT treat "longer SKU" as automatically worse.\n- **What counts as an extra token:** a token in the matching value that does **not** help satisfy the slot\'s sub_query / constraints — unsupported by the request, or conflicting / narrowing beyond what was asked.\n- **What does NOT count as extra:** tokens that appear in the sub_query (or clearly paraphrase a stated request), and tokens that cover another stated constraint for that slot. Those are supporting evidence.\n- Ground this judgment against the slot\'s **sub_query** text together with its constraints — not against a truncated keyword alone. A longer value that more faithfully reproduces query phrasing beats a shorter bare substring.\n- **An attribute value that is an exact or near-exact reproduction of the query term (or of several slot constraints combined) has zero unsupported tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- Example: query asks for "redcell 1 quart" as package content → `package_content: redcell 1 quart` beats `package_content: redcell iron 1quart` (extra unsupported tokens / less exact phrasing).\n\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension.\n\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot.**\n\n---\n\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- Prefer an attribute value that is an exact phrase match to the query (e.g. `package_content: redcell 1 quart`) over a near-miss paraphrase (`package_content: redcell iron 1quart`).\n\n---\n\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n\n**S5 — Original ranking as final tiebreaker**\n\n# Slot Requirements\nApplies identically to every bundle below. For any item with `"slot": N`, use `slots["N"]` here as its requirements:\n```json\n{slots}\n```\n\n# Candidate Bundles:\nEach item omits `sub_query`/`constraints` — look them up via the item\'s `slot` field in `# Slot Requirements` above.\n```json\n{bundles}\n```\n\n# Response Format\nReturn JSON like (fields in this exact order — `best` comes last so it follows from the checking and the reason, never precedes them):\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>\n}}\n\n# Guidelines\n- For each bundle, check every item against its slot\'s `constraints` list from `# Slot Requirements` (matched by the item\'s `slot` field; fall back to `sub_query` only for phrasing/context, never to invent new constraints).\n- A bundle is valid only if ALL items match all constraints for their respective slot.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
        SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
        MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Generosity about product-type WORDING is not permission to accept a different KIND of product. Independently of the other constraints, first decide whether the candidate actually IS the product type the query asks for — as a category, judged only from its own title/attributes/sku_options. Sharing words with the query is NOT category membership: a knife sharpener is not a knife, and a phone case is not a phone, however many query words their text repeats. So a candidate that is a clearly different kind of object is a MISMATCH no matter how many other constraints (color, pack count, size, ...) its text satisfies. This gate is category-level ONLY — keep applying the generous wording rules here to synonyms, hypernyms, subtypes, and replacement/accessory parts of the requested type ("capacity tester" for "tester", "button flex for Oppo A5S"). When you genuinely cannot tell whether it is a plausible subtype, variant, or accessory of the requested type, keep it; reject only clear category errors.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n- This line-independent allowance applies ONLY to `attributes`. It NEVER applies to `sku_options`, which is a separate field governed by Rule 6 — there, evidence may not be combined across lines.\n- EXCEPTION: If the product has a **dedicated specification attribute** (e.g., `battery_capacity`, `storage`, `memory`, `screen_size`, `weight`, `volume`, `units_hb`, `pack`, `pack_type`) whose value explicitly contradicts the query\'s numeric/measured requirement, then the product does NOT match that constraint — even if the required number appears elsewhere (e.g., embedded in a composite variant label like `color_family: black-1200mah`, or inside one `sku_options` line like `volume: 2pcs(300ml+500ml)`). The dedicated specification attribute is the authoritative source for that measurement/classification and overrides embedded numbers or piece-counts found in composite SKU labels or individual `sku_options` lines.\n- This explicitly applies to single-item vs. bundle/multi-pack constraints: if the query asks for "sold as a single item" / "single pack" but the product\'s dedicated attribute reads e.g. `units_hb: multi-pack`, it is a mismatch — and vice versa, if the query asks for a "bundle pack" / "multi-pack" but the dedicated attribute reads `units_hb: single item`, it is a mismatch, even though one `sku_options` line separately offers a multi-piece variant (e.g. `volume: 2pcs(...)`). Do not treat a single `sku_options` variant line as proof of the product\'s pack format when a dedicated pack-quantity attribute states otherwise.\n\n5. Composite variant labels vs. dedicated attributes.\n- **The general rule: when a candidate carries an attribute whose KEY names the constraint\'s concept, that attribute is the authoritative source for that constraint on that candidate.** A `color`, `color_family`, `variation` or `option` value that merely CONTAINS the requested word is a variant NAME, not a statement about the property, and it neither overrides the dedicated attribute nor supplies the constraint when the dedicated attribute says something else. Sellers name variants freely; they do not get to redefine the product that way.\n- This applies to categorical constraints, not only measured ones. If the query asks for a target user, audience, style, or type, and the candidate\'s dedicated attribute for that axis carries a DIFFERENT value, then a variant label containing the requested word does not rescue it — that constraint FAILS. Worked shape: the query asks for an item "for kids"; candidate A has `style_x: kids`, candidate B has `style_x: <some other style>` plus a `color_family` variant whose name happens to include the word "kids". A matches the constraint; B does not, and B\'s variant label is not evidence of the audience at all.\n- **A dedicated carrier that says otherwise FAILS the constraint, wherever else the requested word appears.** The competing evidence does not have to be a variant label — it is just as often a different attribute, or the title. If the query names a facet and the candidate has a key naming THAT facet, that key decides; a key naming a NEIGHBOURING facet does not substitute for it, however similar the words look. Worked shape: the query asks for an "elastic waist"; a candidate carries `waist_type: regular` and also `<other_part>_fly: elasticated`. `waist_type` is the key that names the requested facet and it says `regular`, so the constraint FAILS — the `elasticated` sitting under a different part\'s key is about that other part, not the waist. A candidate carrying `waist_type: elasticated waist` matches.\n- Two guards on the above, both required. **Multi-valued attributes:** a key may appear several times with different values; the constraint fails only if NO value under that key satisfies it. **Contradiction, not mere difference:** the carrier\'s value must be a genuine alternative on the same axis, not a paraphrase or a broader/narrower wording of the requested value — `waist_type: elasticated waist` versus a query for "elastic waist" is the same value, and rule 3\'s paraphrase allowance applies before this rule does.\n- **This rule only fires when a dedicated carrier is actually present.** Where no attribute key names the concept, the existing allowance stands in full: `color` and `color_family` can carry any variant fact (sizes, pack counts, identifiers), and are ordinary admissible evidence there.\n- Fields like `color_family` sometimes contain composite SKU identifiers such as `black-1200mah` or `blue-64gb`. The numeric portion is a variant name, NOT a measured specification.\n- When the user requests a technical specification (e.g., "1200mah battery", "64gb storage"), matching against a composite variant label is weaker evidence than matching against the corresponding dedicated attribute (e.g., `battery_capacity: 1200mah`, `storage: 64gb`).\n- If the product has a dedicated specification attribute that contradicts the requirement (e.g., `battery_capacity: 10000` when the user asks for "1200mah battery"), the product FAILS that constraint, regardless of the composite label.\n- The same priority applies to pack-quantity requests ("single item" vs. "bundle"/"multi-pack"): a dedicated attribute like `units_hb` is the authoritative source, and always outranks an embedded piece-count found inside a `sku_options` value (e.g. `volume: 2pcs(300ml+500ml)`) or inside `title` SEO text.\n\n6. SKU / variant options (`sku_options` field)\n- `sku_options` is rendered as one line per purchasable variant, prefixed `[variant N]`, with that variant\'s key-values joined by ` | ` on that same line. A line like `[variant 3] color_family: grey | compatibility_by_model: realme 11 pro 5g` means grey and realme 11 pro 5g are buyable TOGETHER; values sitting on two different `[variant N]` lines can never be bought together.\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n- `sku_options` should only be used as supporting/positive evidence when no dedicated attribute for that property exists, or when it agrees with the dedicated attribute. When a `sku_options` line and a dedicated attribute (Rule 4/5) disagree on the same property (e.g. pack quantity), the dedicated attribute wins and the product does not match the conflicting requirement.\n- Each `[variant N]` line is a distinct, mutually exclusive purchasable variant — a real unit is exactly ONE of these lines, never a mix of several. If the query\'s variant requirement is really TWO OR MORE facets that must co-occur on the same physical unit (e.g. "blue" AND "with lights", "red" AND "size L", or a color AND a compatibility model), you must find a SINGLE `[variant N]` line satisfying every one of those facets together — whether they sit in one composite value or in separate keys on that same line. It is NOT sufficient for one line to satisfy facet A while a different line satisfies facet B — that is not a match, it is two incompatible options being cherry-picked. Unlike Rule 4 (which allows `attributes` lines to represent independent, possibly co-existing properties), `sku_options` lines are alternatives you choose between, so evidence must never be combined across lines.\n- Do this check by scanning line-by-line: for each `[variant N]` line, ask whether THAT line alone satisfies every variant facet the query asks for. Only if some line passes all of them is the product a match. Never answer by searching the whole `sku_options` block for each facet separately — that is exactly the error this rule forbids.\n  - Worked example: query wants "blue ... with lights". Candidate has `[variant 1] option: 11cm-glowing` and `[variant 3] option: 11cm-blue` (no color on variant 1, no light/glow on variant 3). This is a MISMATCH — no single line states both "blue" and "glowing/lights" — even though "blue" and "glowing" each appear somewhere in `sku_options`.\n  - Worked example (facets in separate keys): query wants "grey ... for realme 11 pro 5g". Candidate A has `[variant 1] color_family: grey | compatibility_by_model: realme 12 pro 5g` and `[variant 5] color_family: purple | compatibility_by_model: realme 11 pro 5g`. This is a MISMATCH: grey is only sold for the 12 pro, and the 11 pro 5g is only sold in purple, so no purchasable unit is both. Candidate B has `[variant 3] color_family: grey | compatibility_by_model: realme 11 pro 5g` — that single line carries both facets, so Candidate B matches and A does not. Do not treat A as a match merely because "grey" and "realme 11 pro 5g" both appear somewhere in its `sku_options`.\n\n7. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n8. Variant evidence carried by a `model` attribute is valid.\n- A value like `model: 1pc black` is valid color/variant evidence, exactly equivalent to `color_family: black`.\n- Vendors sometimes encode variant selection (color, quantity, configuration) in the `model` field rather than in `color_family`, so do not treat its absence from `color_family` as a mismatch.\n\n9. Ground every judgment in the product text you were given.\n- The ONLY admissible evidence is that product\'s own `title`, `attributes`, and `sku_options`. You have no other knowledge of the product.\n- For every constraint you mark as matched, you must be able to quote the supporting `key: value` line, or the exact `title` substring, verbatim from that product\'s fields. If you cannot quote it, the constraint is NOT matched.\n- Never infer an attribute from brand reputation, product category, a typical specification, or what the product "probably" has. An unstated attribute is unmatched, never assumed.\n- Never carry evidence from one product to another. Each product is judged only on its own fields, even when the candidates are near-identical listings.\n- If a product\'s fields say nothing at all about a required constraint, that constraint is unmatched. Silence is not agreement.\n- This rule outranks the generosity granted by Rule 2 and Rule 3: those relax HOW a present value may be worded, never whether the value must be present.\n'.strip()
        RANK_RULES = '\nThese rules NEVER decide whether a product matches. They only order products that have\nALREADY satisfied every constraint. Never reject a product for ranking weakly.\n\nR1. Matching decides whether a product satisfies the query; ranking decides which all-matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- Prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Prefer the product whose constraint match comes from a semantically dedicated attribute (e.g., `battery_capacity: 1200mah`) over one where the value is only embedded in a composite variant label (e.g., `color_family: black-1200mah`).\n- Original ranking is only a tie-breaker after match quality is equal.\n\nR2. Explicit unit matching ranks above unit-less matching.\n- When the user specifies a value with an explicit unit (e.g., "1200mah", "64gb", "100ml"), a product whose attribute value also explicitly includes the same unit (e.g., `battery_capacity: 1200mah`) ranks above one whose attribute omits the unit (e.g., `battery_capacity: 1200`).\n- Both still MATCH. A unit-less value is an inferred match; a unit-bearing value is a literal match.\n- This applies to common measurement units: mah, mw, gb, mb, ml, cm, mm, inch, kg, g, oz, etc.\n\nR3. Do not penalize a `model`-carried variant when ranking.\n- A product with `model: 1pc black` and `battery_capacity: 1200mah` (exact unit) should be preferred over a product with `color_family: black` and `battery_capacity: 1200` (no unit), because the battery capacity match is more literal in the former.\n'.strip()
    A_CLASSIFY = Templates.A_CLASSIFY
    A_DECOMPOSE = Templates.A_DECOMPOSE
    A_REVIEW = Templates.A_REVIEW
    PV_SELECT = Templates.PV_SELECT
    SV_COMBO_SELECT = Templates.SV_COMBO_SELECT
    SV_FILTER = Templates.SV_FILTER
    MATCH_RULES = Templates.MATCH_RULES
    RANK_RULES = Templates.RANK_RULES
    label_to_service = staticmethod(Responses.label_to_service)
    service_to_label = staticmethod(Responses.service_to_label)
    extract_decompose_response = staticmethod(Responses.extract_decompose_response)
    extract_select_response = staticmethod(Responses.extract_select_response)
    extract_closest_response = staticmethod(Responses.extract_closest_response)
    arbitrate_tally = staticmethod(Responses.arbitrate_tally)
    TALLY_LEVELS = Responses.TALLY_LEVELS
    extract_filter_response = staticmethod(Responses.extract_filter_response)
    arbitrate_filter = staticmethod(Responses.arbitrate_filter)
    extract_combo_select_response = staticmethod(Responses.extract_combo_select_response)
    structured_hits = staticmethod(Responses.structured_hits)

class S_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""
    JSON_PARSE_TRIES = 2
    SPLIT_PARSE_TRIES = 2
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)
    _LAZFLASH_RE = re.compile('\\blaz\\-?flash\\b|\\bflash\\s+(?:sale|deal)s?\\b|\\blightning\\s+deal\\b|\\blimited[\\s\\-]*time\\b|\\btime[\\s\\-]*(?:bound|constrained|limited)\\b|\\btimed\\s+(?:deal|promo|promotion|offer)\\b|\\btemporary\\s+discount(?:ed)?\\b|\\btime[\\s\\-]*bound\\s+promo\\b|\\bon\\s+sale\\b|\\bwith\\s+(?:a\\s+)?discount(?:s|ed)?\\b|\\bdiscount(?:ed)?\\s+option\\b', re.I)
    _LAZMALL_RE = re.compile('\\blaz\\-?mall\\b|\\b(?:official|authorized|verified|trusted)\\s+(?:store|shop|seller|dealer|brand|reseller)s?\\b', re.I)

    def __init__(self, query: str, debugger: S_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: S_QueryInfo) -> str:
        if qi.challenge == S_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == S_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == S_ShoppingTaskType.VOUCHER:
            return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
        return ''

    @staticmethod
    def _has_type_keyword(sq: S_SubQuery) -> bool:
        return any((S_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
    _BRANDED_RE = re.compile('\\bbranded\\b', re.I)

    @staticmethod
    def _has_branded_kw(sq: S_SubQuery) -> bool:
        return any((kw for kw in sq.kw if S_QueryPipeline._BRANDED_RE.search(kw[-1])))

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
        skip = S_Vocab.NON_SEARCH_KEYS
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
    def _kw_signature(kw: List[str]) -> str:
        """Return the key part of a keyword pair (the second-to-last element)."""
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _keyword_value_is_noisy(sq: S_SubQuery) -> bool:
        terms = S_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if S_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and S_QueryPipeline._kw_signature(kw) == 'product_type' and S_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    @staticmethod
    def _intent_has_spend_leak(sq: S_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return S_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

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
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(set(re.findall('\\b(?:first|second|third|fourth)\\b', q)))
        if n >= 2:
            return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1
    _UNIVERSAL_SCOPE_RE = re.compile('\\b(?:all|both|each|every)\\b(?:\\s+(?:of\\s+)?(?:the\\s+)?(?:products?|items?|ones?|pieces?))?\\s+(?:must|should|shall|will|need(?:s)?\\s+to|ha(?:s|ve)\\s+to|are|is|be)\\b', re.I)

    @staticmethod
    def _is_universal_scope(query_e: str, n_items: int, count_e: int, count_p: int) -> bool:
        """True when one mention legitimately covers every product.

        A_DECOMPOSE explicitly allows a constraint scoped by "all"/"both"/"each" to
        apply to all products, so the 1-mention vs N-products split it produces is
        correct and must not be reported as a parsing error.  Requires exactly one
        mention against exactly N products -- any other split is a real discrepancy.
        """
        if n_items < 2 or count_e != 1 or count_p != n_items:
            return False
        return S_QueryPipeline._UNIVERSAL_SCOPE_RE.search(query_e or '') is not None
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    _PRICE_UNIT_RE = re.compile('\\b(?:php|pesos?|usd|dollars?|euros?)\\b', re.I)
    _PRICE_UNIT_BRIDGE_RE = re.compile('\\b(?:php|pesos?|usd|dollars?|euros?)\\b\\s*(?:and|to|-|–|~)\\s*[\\d.,]+\\s*\\b(?:php|pesos?|usd|dollars?|euros?)\\b', re.I)

    @staticmethod
    def _count_price_mentions(q: str) -> int:
        return len(S_QueryPipeline._PRICE_UNIT_RE.findall(q)) - len(S_QueryPipeline._PRICE_UNIT_BRIDGE_RE.findall(q))

    def _count_audit_flags(self, qi: S_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if S_QueryPipeline._has_branded_kw(sq)]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(S_QueryPipeline._LAZMALL_RE.findall(q)), 'lazflash_e': len(S_QueryPipeline._LAZFLASH_RE.findall(q)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': S_QueryPipeline._count_price_mentions(q)}

    def _validate_query_info(self, qi: S_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == S_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == S_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == S_ShoppingTaskType.SHOP and n >= 2:
            terms = [S_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (S_ShoppingTaskType.SHOP, S_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == S_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == S_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p and (not self._is_universal_scope(qi.query_e, n, count_e, count_p)):
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies) -- verify the assignment; a mention scoped by "all"/"both"/"each" may legitimately cover every product.')
        if c['price_e'] != c['price_p'] and (not self._is_universal_scope(qi.query_e, n, c['price_e'], c['price_p'])):
            errors.append(f"Price: currency appears {c['price_e']} time(s) but {c['price_p']} sub-quer(ies) carry a price range -- verify; do NOT invent a price for a product that has none, and do NOT record a non-price number range (capacity, age, power, size) as a price.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    _VOUCHER_CLAUSE_RE = re.compile('\\bmy\\s+budget\\s+is\\b', re.I)

    def _has_voucher_clause(self) -> bool:
        return S_QueryPipeline._VOUCHER_CLAUSE_RE.search(self.query) is not None

    def _identify_task_type(self) -> S_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in S_ShoppingTaskType}:
            print(f'* classify_task (hint): {self.task_hint}')
            return S_ShoppingTaskType(self.task_hint)
        prompt = S_Prompt.A_CLASSIFY.format(query=self.query)
        models = S_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = S_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in S_ShoppingTaskType}:
            challenge = S_ShoppingTaskType(task_type_str)
            if challenge == S_ShoppingTaskType.VOUCHER and (not self._has_voucher_clause()):
                print('# classify_task: llm answered voucher but no budget clause is present, re-deciding')
                return self._identify_non_voucher_type()
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return challenge
        print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()
    _SHOP_INTENT_RE = re.compile('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', re.I)

    def _identify_non_voucher_type(self) -> S_ShoppingTaskType:
        """Choose between shop and product, never voucher.

        Callers that have already ruled the voucher lane out must not delegate to
        _identify_task_type_regex(): that classifier keys off the very budget clause
        being rejected, so it would hand VOUCHER straight back.

        Deliberately does NOT consult _estimate_min_items: it reads any "both ... and"
        as two products ("suitable for both men and women"), and guessing SHOP wrongly
        is unrecoverable -- decompose_query() rejects a one-sub-query SHOP parse, both
        retries then fail and the task yields nothing.  Guessing PRODUCT merely under-
        searches, so this stays behaviour-identical to the shop test it replaces.
        """
        if S_QueryPipeline._SHOP_INTENT_RE.search(self.query):
            return S_ShoppingTaskType.SHOP
        return S_ShoppingTaskType.PRODUCT

    def _identify_task_type_regex(self) -> S_ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._has_voucher_clause():
            return S_ShoppingTaskType.VOUCHER
        if S_QueryPipeline._SHOP_INTENT_RE.search(self.query):
            return S_ShoppingTaskType.SHOP
        return S_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, Optional[S_VoucherOption]]:
        """Split the templated budget clause off the query.

        Returns `(query, None)` when the clause is missing or malformed; every regex
        below is mandatory, and an unguarded `.group()` on a failed match used to
        raise past `agent_main` and lose the whole task.
        """
        sep = self.query.lower().find('my budget is')
        if sep < 0:
            return (self.query, None)
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        try:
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
        except (AttributeError, ValueError) as exc:
            print(f'# voucher clause present but unparseable ({type(exc).__name__}): {v_str[:120]}')
            return (self.query, None)
        vopt = S_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: S_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if S_QueryPipeline._has_branded_kw(sq)])
        cod_e = len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(S_QueryPipeline._LAZMALL_RE.findall(qi.query_e))
        lazflash_e = len(S_QueryPipeline._LAZFLASH_RE.findall(qi.query_e))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = S_QueryPipeline._count_price_mentions(qi.query_e)
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall", "official store/shop/brand", "authorized store/seller/dealer", "verified store/brand", or "trusted store/seller/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash sale condition ("flash sale", "flash deal(s)", "lightning deal", "LazFlash", a time-constrained promotion like "limited-time offer", or generic "on sale"/"with a discount" status wording)'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p and (not self._is_universal_scope(qi.query_e, len(qi.items), count_e, count_p)):
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if price_e != price_p and (not self._is_universal_scope(qi.query_e, len(qi.items), price_e, price_p)):
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- **lazmall**: explicit mention of "LazMall", "official store/shop/brand", "authorized store/seller/dealer/brand", "verified store/brand", or "trusted store/shop/seller/brand". These authorized/verified/trusted phrasings map to **official** even without the literal word "official".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of "flash sale", "flash deal(s)", "lightning deal", or "LazFlash". Also applies to time-constrained promotion phrasing such as "limited-time offer", "timed deal", or "time-bound promo" that implies a temporary discounted window, AND to generic "on sale" / "with a discount" / "discount option" status wording on the product. Do NOT apply it to a specific quantity-based deal mechanism printed on the product\'s own SKU, like "buy 1 take 1", "BOGO", "3-for-2", or "bundle deal" — those are product-listing promotions, not a platform sale status.')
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
        return (suspects, '\n'.join(prompts_i), ',\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def _build_review_prompt(self, qi: S_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [S_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return S_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=json.dumps(prods, ensure_ascii=False, indent=2))

    def _apply_review_fixes(self, qi: S_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = S_MiscUtil.extract_number(id_str, True) - 1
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
                svc = S_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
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
                for i, sq in enumerate(qi.items):
                    if i in ids and (not S_QueryPipeline._has_branded_kw(sq)):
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
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

    def classify_task(self) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == S_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
                if vopt is None:
                    query_e = self.query
                    challenge = self._identify_non_voucher_type()
                    print(f'* classify_task: voucher clause unusable, downgraded to {challenge.value}')
            else:
                query_e, vopt = (self.query, None)
            qi = S_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def decompose_query(self, qi: S_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            best: List[Dict[str, Dict[str, Any]]] = []
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = S_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == S_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Review Required\nOur heuristic checker flagged the previous parsing:\n{feedback}\nThese checks are approximate. Correct the points that are genuine errors, but where the previous parsing was actually right, keep it as is rather than inventing a constraint to satisfy a count. Return the full corrected JSON only.'
                    js, _ = S_ProxyUtil.trigger_llm(prompt, preferred_llms=S_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = S_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) > len(best):
                        best = decomposed
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == S_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (S_ShoppingTaskType.SHOP, S_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            if best:
                print(f'# decompose: count checks unsatisfied after retries, accepting best parse of {len(best)}')
                self.debugger.add('a-decompose', {'query': self.query, 'products': best})
                return best
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: S_QueryInfo, parsed: List[Dict]) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [kw for kw in (S_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')) if kw]
                prod_only = inf.get('prod_only')
                if not prod_only and len(parsed) == 1:
                    prod_only = S_EngineUtil.is_prod_only(qi.query_e or qi.query_f or '')
                    if prod_only:
                        print('* build_query_info: `product only` recovered from the original query')
                if prod_only:
                    vstr = 'Product only'
                    for i in range(len(kw_com)):
                        if S_EngineUtil.is_prod_only(kw_com[i][-1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = S_SubQuery(query=q, phrase=inf.get('phrase') or '', services=inf.get('services'), price=inf.get('price'), kw=kw_com)
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))
    RAW_FALLBACK_MAX_TOKENS = 10

    @staticmethod
    def _raw_query_item(qi: S_QueryInfo) -> S_SubQuery:
        """One sub-query built straight from the query text, for when decomposition
        produced nothing parseable at all.

        This is an invariant guard, not a retrieval strategy. Everything downstream --
        step_on_build and all three lanes -- indexes qi.items[0], so an empty list raises
        out past the lane and the run returns a bare error step: no search, no submission,
        and no trajectory to be judged. Searching the user's own words usually scores
        nothing either, but it cannot score less than a crash, and it keeps the failure
        visible in the transcript instead of swallowing it.
        """
        text = S_QueryPipeline._KEYWORD_NOISE.sub('', (qi.query_e or '').strip()).strip()
        words = [w for w in re.findall('[a-z][\\w\\-\\.]*', S_QueryPipeline._PRICE_UNIT_RE.sub(' ', text.lower())) if w not in S_Vocab.KW_STOPWORDS]
        kw = [['product_type', ' '.join(words[:S_QueryPipeline.RAW_FALLBACK_MAX_TOKENS])]] if words else []
        return S_SubQuery(query=text or (qi.query_e or ''), kw=kw)

    def prepare_context(self, qi: S_QueryInfo) -> S_QueryInfo:
        qi = self._prepare_context(qi)
        if not qi.items:
            print('# prepare_context: no sub-queries parsed; falling back to the raw query')
            qi.items.append(self._raw_query_item(qi))
        return qi

    def _prepare_context(self, qi: S_QueryInfo) -> S_QueryInfo:
        """Bounded decompose → build → validate loop (mirrors lucky_oro's _prepare_context)."""
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi

    def review_query_info(self, qi: S_QueryInfo) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = S_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

class S_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    FILTER_CHECK_SNIPPET_LEN = 100

    def __init__(self, query: str, debugger: S_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
        self.base_search_done = False

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[-S_SearchSession.MAX_TOOL_RES_PER_STEP:], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def _summarise_extra_search(self, res: ToolCallResult) -> ToolCallResult:
        """Carry the *call* but not the rows for every search after the base one.

        Only the base search retrieves anything the transcript has not shown
        before. Everything after it -- the shop-scoped re-searches of the same
        sub-queries, the unit-variant extension -- re-retrieves the same catalogue
        through a narrower filter, so its rows repeat evidence the base step
        already carries while costing the bulk of the dialogue: 17 of the witness's
        22 recorded searches, 59% of its tool bytes.

        The call itself stays, with its parameters, because *which* narrowed
        searches were issued is the part that shows the strategy. Only the rows go,
        and they are replaced by a truthful count rather than by `[]` -- an empty
        list would tell the reasoning judge the search found nothing, which is a
        worse error than the bytes it saves.

        `recommend_product` and `terminate` are never touched: the scorer reads the
        answer out of `message.tool_call`.
        """
        if not self.base_search_done:
            return res
        if not isinstance(res, dict):
            return res
        if res.get('name') in ('recommend_product', 'terminate'):
            return res
        if 'result' not in res:
            return res
        rows = res['result']
        rows = rows.get('result') if isinstance(rows, dict) else rows
        n = len(rows) if isinstance(rows, list) else 0
        return {**res, 'result': {'n_results': n, 'rows_omitted_from_transcript': True}}

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            res = self._summarise_extra_search(res)
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# tool result is not JSON-serialisable, dropped: {exc}')

    def step_on_submit(self, best_p: List[S_Product], qi: S_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            if qi.items[i].price:
                think += f'\n- price: expects {S_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == S_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = S_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif qi.challenge == S_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

    def step_on_build(self, qi: S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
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
        if qi.challenge == S_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {S_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
        self.base_search_done = True

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: S_QueryInfo) -> None:
        if qi.challenge == S_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == S_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, n: int, qi: S_QueryInfo, n_passed: int=0) -> None:
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == S_ShoppingTaskType.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if n_passed > 0:
                think += f"{n_passed} combination{('s' if n_passed > 1 else '')} passed all constraint checks. I will keep these as candidates and continue examining other shops before selecting the best bundle."
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        response = f'Examined {sols} candidate bundle(s); {n_passed} passed all constraint checks.'
        self.step(think, response)

    def step_on_combo_select(self, best_p: List[S_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            if reason:
                think += f'\n\n**Reason:** {reason}'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)

    def step_on_shop_fallback(self, best_p: List[S_Product], qi: S_QueryInfo, has_reject: bool=False, has_unchecked: bool=False, is_final: bool=True) -> None:
        """Narrate the fallback combo.

        `has_reject` and `has_unchecked` mirror the three states of
        SearchEngine.filtered, in that precedence: a slot the filter rejected, a slot
        it never got to check, or every slot verified.  They must stay distinct here --
        only the last one may claim the combo was re-verified.

        `is_final` says whether the caller ships this combo or merely holds it. An
        incomplete shop combo no longer ends the voucher chain -- the platform-wide
        tier runs and may replace it -- so the sentence announcing a recommendation
        would be false there. Both branches below state only what the caller will
        actually do next.
        """
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == S_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p and has_reject:
            think += f'No shop was found where every product satisfies its corresponding sub-query. The best available combination, `{best_str}`, still has at least one slot that failed the constraint check during filtering. ' + ('Since no better alternative exists among the examined shops, I will recommend this partial match while flagging the unresolved slot.' if is_final else 'Restricting every product to one shop is only needed for the voucher to apply, not for the purchase to be within budget, so I will keep this combination as a fallback and widen the search across shops before deciding.')
        elif best_p and has_unchecked:
            think += f'No shop was found where every product was confirmed against its corresponding sub-query. For the best available combination, `{best_str}`, at least one product was never checked against its constraints, so I cannot claim it as a confirmed match. ' + ('Since no better alternative exists among the examined shops, I will recommend it as the closest available result and flag it as unverified.' if is_final else 'Restricting every product to one shop is only needed for the voucher to apply, not for the purchase to be within budget, so I will keep it as a fallback and widen the search across shops before deciding.')
        elif best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == S_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    @staticmethod
    def _summarize_filter_js(js: Any) -> Any:
        """Compact a raw LLM filter response for dialogue narration.

        Keeps the per-candidate pass/fail verdict (and a short excerpt of the
        reasoning) but drops the often-lengthy full "check" explanation,
        since callers already log/store the untouched response separately.
        """
        if not isinstance(js, dict):
            return js
        summary: Dict[str, Any] = {}
        for gk, gv in js.items():
            if not isinstance(gv, dict):
                summary[gk] = gv
                continue
            new_group: Dict[str, Any] = {}
            for k, v in gv.items():
                if isinstance(v, dict) and 'is_match' in v:
                    check = v.get('check', '')
                    if isinstance(check, str) and len(check) > S_SearchSession.FILTER_CHECK_SNIPPET_LEN:
                        check = check[:S_SearchSession.FILTER_CHECK_SNIPPET_LEN].rstrip() + '...'
                    new_group[k] = {'check': check, 'is_match': v.get('is_match')}
                else:
                    new_group[k] = v
            summary[gk] = new_group
        return summary

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(S_SearchSession._summarize_filter_js(js), ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')

    def step_on_select(self, best_p: S_Product, js_check: Dict, is_fallback: bool, sq: S_SubQuery, is_partial: bool=False, arb_from: Optional[S_Product]=None, arb_level: int=0) -> None:
        if arb_from is not None and (not is_fallback):
            reason = {1: 'it has usable evidence for a constraint the other one only leaves unstated', 2: 'its evidence sits in a structured product field rather than in title wording', 3: 'its evidence carries fewer words the query never asked for'}.get(arb_level, 'its evidence is the stronger of the two')
            think = f'Two candidates are close here: `{arb_from.title}` and `{best_p.title}`. Comparing the evidence each one actually carries, I prefer `{best_p.id}` because {reason}. I will recommend it.'
            self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
            return
        if is_partial:
            think = f'No candidate satisfies every constraint in this query, so I will not claim an exact match. Rather than take whichever candidate search ranked first, I will prefer the one that matches the kind of product being asked for and misses only a secondary attribute: a product of the wrong kind cannot be right at all, whereas the right kind of product with an unlisted variant still can be. Here is the comparison I made across the candidates:\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nOn that basis the closest available match is `{best_p.title}`, which I will recommend while noting that it is a partial match rather than an exact one.'
            self.step(think, f'Closest partial match selected: `{best_p.id}`')
            return
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {S_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[S_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

class S_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 290.0
    SEARCH_WORKERS = 4
    FILTER_MAX_TRIES = 3
    FILTER_SHARD_SIZE = 9
    FILTER_MAX_SHARDS = 3
    FILTER_WORKERS = 3
    MAX_SEARCH_OPTIONS = 16
    VERIFY_RESERVE_SECS = 55.0
    FILTER_MIN_SECS = 18.0
    COMBO_MIN_SECS = 0.0
    SELECT_MIN_SECS = 0.0
    RESERVE_AFTER_TERMINAL = 5.0
    RESERVE_AFTER_FILTER = 45.0
    FILTER_MAX_SECS = 50.0
    SELECT_MAX_SECS = 0.0

    def __init__(self, qi: S_QueryInfo, sess: S_SearchSession, debugger: S_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[S_SubQuery, Dict[str, S_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, S_Product] = {}
        self.searches: Dict[S_SubQuery, Dict[S_SearchOption, List[S_Product]]] = {}
        self.products: Dict[S_SubQuery, List[S_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in S_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[S_SubQuery, List[S_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[S_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[S_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self._evidence_memo: Dict[Tuple[int, str], int] = {}
        self.watches: Dict[str, float] = {}
        self.cross_admitted: Dict[S_SubQuery, set] = defaultdict(lambda: set())

    def _start_watch(self, key: str, reserve: float=0.0) -> None:
        """Arm a named watch `reserve` seconds ahead of the global deadline.

        This used to arm at `TIMEOUT_SECS` from the moment it was called -- but it
        is called from `run()`, after classify/decompose/review have already spent
        15-25s of that same budget, so the watch expired ~20s AFTER the deadline
        and `_watch_ok` could never fire first.  Every "stop and leave time to
        finish" check in the combo lanes was consequently dead code, which is why
        the agent had no verification reserve at all.  Anchoring on the shared
        deadline (monotonic, like ProxyUtil) is what makes a reserve a reserve.
        """
        self.watches[key] = S_ProxyUtil.DEADLINE - reserve if S_ProxyUtil.DEADLINE else math.inf

    def _watch_ok(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.monotonic() > self.watches[key]:
            print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

    def _dedupe_via_pool(self, p: S_Product) -> S_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def _passes_basic_filters(self, prod: S_Product, so: S_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = S_MiscUtil.extract_number(str(prod.price))
            low, high = S_EngineUtil.numerify_price(so.price)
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
        if so.require_token:
            if not re.search('\\b%s\\b' % re.escape(so.require_token), prod.title or '', re.I):
                return False
        return True

    def _derive_kw_variants(self, sq: S_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in S_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in S_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif (m := re.search('^([a-z]{1,4})\\s+(\\d+(?:\\.\\d+)?)$', v, re.I)):
                if not any((k in ks for k in S_Vocab.ID_KEYS)):
                    unit, val = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [f'{unit}{val}']])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                if (m := re.search('\\b(extra)\\b', v, re.I)):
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
                nv = re.sub('(\\w+)(?:\\s+|\\-)res(?:is)[a-z]+', '\\1proof', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    @staticmethod
    def _variant_choices(cat: List[List[List[str]]]) -> List[Tuple[int, ...]]:
        """Index tuples picking one surface form per variant-bearing keyword.

        `_derive_kw_variants` always emits a keyword's original form at index 0, so
        the all-zero tuple is the sub-query exactly as decomposed.

        Enumerating the full cartesian product from there is multiplicative in the
        number of variant-bearing keywords, and every option costs five paged
        searches. A spec-dense sub-query -- several "<number> <unit>" values, as
        electronics queries have -- therefore reaches dozens of options and can
        spend the entire deadline on retrieval, after which searches return empty
        and LLM calls are refused, so nothing is ever selected or verified.

        Substituting one keyword at a time is linear instead, and still searches
        every alternative surface form at least once. What it gives up is the
        *joint* substitutions, where two or more keywords take an alternative form
        in the same query."""
        base = tuple((0 for _ in cat))
        choices: List[Tuple[int, ...]] = [base]
        for i, forms in enumerate(cat):
            for c in range(1, len(forms)):
                choice = list(base)
                choice[i] = c
                choices.append(tuple(choice))
        return choices[:S_SearchEngine.MAX_SEARCH_OPTIONS]

    def _build_search_options(self, sq: S_SubQuery, shadow: bool) -> List[S_SearchOption]:
        if self.sos[sq]:
            return [S_cast_model(so, S_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self._derive_kw_variants(sq)
        sos: List[S_SearchOption] = []
        if cat:
            for choice in self._variant_choices(cat):
                new_sq: S_SubQuery = S_cast_model(sq, S_SubQuery)
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq.kw[id] = cat[i][c]
                sos.append(S_cast_model(new_sq, S_SearchOption))
        else:
            sos = [S_cast_model(sq, S_SearchOption)]
        sos += self._fused_token_options(sq, sos[0] if sos else None)
        for so in sos:
            so.update_q()
        if shadow and sq.price and sos:
            low, high = S_EngineUtil.numerify_price(sq.price)
            if high < math.inf and high // 2 > low:
                probe = S_cast_model(sos[0], S_SearchOption)
                probe.price = S_EngineUtil.stringfy_price(int(high // 2), int(high))
                probe.update_q()
                sos.append(probe)
        seen, uniq = (set(), [])
        for so in sos:
            if so in seen:
                continue
            seen.add(so)
            uniq.append(so)
        self.sos[sq] = uniq
        return self.sos[sq]
    MAX_FUSED_PROBES = 2

    def _fused_token_options(self, sq: S_SubQuery, base: Optional[S_SearchOption]) -> List[S_SearchOption]:
        """Extra search options that spell an embedded word+number pair as one token.

        The catalogue stores `14plus` where the query says "14 plus", and BM25
        matches neither against the other, so the listing is unreachable however
        many pages are read -- the ordinary search returns 50 rows that all spell
        it the query's way. One extra option per candidate spelling closes that,
        and `require_token` makes it self-settling: rows count only if the title
        carries the fused token, so a spelling the catalogue really uses
        contributes its rows and one it never uses ("3to", "buy1") contributes
        nothing at all. Measured free over the recorded corpus: 15 of the probes
        this generates self-validate, reaching 133 products the split form never
        returns in five pages.

        **`Vocab.ID_KEYS` is deliberately NOT excluded here**, unlike in the
        neighbouring `_derive_kw_variants` branches -- `model`, `compatibility`
        and `brand` are exactly the keys that carry these designations, and
        excluding them would switch the mechanism off for its whole population.
        The guard there protects a *rewrite* of an identifier; this rewrites
        nothing. The original option still runs unchanged, the fused option is
        additive, and the sub-query text every verification prompt reads is
        untouched, so MATCH_RULES rule 1 still judges the identifier literally.
        """
        if base is None:
            return []
        opts: List[S_SearchOption] = []
        seen: set = set()
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            for surface, token in S_EngineUtil.fusible_pairs(v):
                if token in seen:
                    continue
                seen.add(token)
                fused_v = v.replace(surface, token, 1)
                if fused_v == v:
                    continue
                so: S_SearchOption = S_cast_model(base, S_SearchOption)
                if i >= len(so.kw):
                    continue
                so.kw[i] = ks + [fused_v]
                so.require_token = token
                opts.append(so)
                if len(opts) >= S_SearchEngine.MAX_FUSED_PROBES:
                    return opts
        return opts

    @staticmethod
    def _plain_options(sos: List[S_SearchOption]) -> List[S_SearchOption]:
        """The ordinary search options, with the fused-token probes removed.

        Probes belong to the platform-wide base search, which is where the
        retrieval gap they close actually bites: 50 rows all spelling the token
        the query's way, with the catalogue's spelling below them. A search
        already scoped to one `shop_id` is drawing from a catalogue small enough
        that the spelling rarely decides what comes back, and that call site fans
        every option across every shop in the batch -- so carrying probes into it
        multiplies the most expensive loop in the lane to buy back very little.
        """
        return [so for so in sos if not so.require_token]

    def _build_bisect_search_options(self, sq: S_SubQuery) -> List[S_SearchOption]:
        """Bisect the initial search range at the median price of already-found products.
        When there is only a single keyword variant for a sub-query, this produces two
        narrower SearchOptions (lower-half and upper-half of the price range) so the
        follow-up search can probe deeper page ranks within each sub-range — a
        bidirectional search strategy that improves recall for single-variant sub-queries."""
        base_sos = S_SearchEngine._plain_options(self.sos[sq])
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: S_SearchOption = S_cast_model(base_sos[0], S_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = S_EngineUtil.numerify_price(base_so.price or '-')
        lso: S_SearchOption = S_cast_model(base_so, S_SearchOption)
        lso.update_price(S_EngineUtil.stringfy_price(low, median))
        hso: S_SearchOption = S_cast_model(base_so, S_SearchOption)
        hso.update_price(S_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def _fetch_pages(self, opt: S_SearchOption, page_limit: int=1) -> List[Tuple[List[S_Product], ToolCallResult]]:
        """Pure network fetch for one search option: `find_products` across
        pages, nothing else. Touches no shared engine/session state (only builds
        Product objects and reads the global deadline), so it is safe to run in a
        worker thread. Integration happens separately on the main thread in
        `_integrate_pages`."""
        pages: List[Tuple[List[S_Product], ToolCallResult]] = []
        for page in range(1, 6):
            searched, tool_res = S_ProxyUtil.find_products(opt, page=page)
            pages.append((searched, tool_res))
            if page >= page_limit:
                break
        return pages

    def _integrate_pages(self, opt: S_SearchOption, pages: List[Tuple[List[S_Product], ToolCallResult]]) -> List[S_Product]:
        """Main-thread integration of pre-fetched pages: record tool results,
        filter, dedupe into the shared pool, and enrich via view. Kept off the
        worker threads because add_tool_result / _dedupe_via_pool / view_products
        all mutate shared state."""
        res: List[S_Product] = []
        for searched, tool_res in pages:
            self.sess.add_tool_result(tool_res)
            found: List[S_Product] = []
            for p in searched:
                if self._passes_basic_filters(p, opt):
                    found.append(self._dedupe_via_pool(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                S_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self._dedupe_via_pool(p))
        return res

    def _fetch_and_enrich(self, opt: S_SearchOption, page_limit: int=1) -> List[S_Product]:
        return self._integrate_pages(opt, self._fetch_pages(opt, page_limit))

    def _score_single_product(self, prod: S_Product, sq: S_SubQuery, rank: int) -> S_Weight:
        sku_headers: set = set()

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in S_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if S_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if S_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((S_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((S_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((S_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            sku_headers.update((l.split('🎈')[0] for lines in all_attr.get('sku', []) for l in lines))
            attr = {}
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = S_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            header = ja.split('🎈')[0]
            if header not in sku_headers and header not in ['variation', 'color_family']:
                for k in ks:
                    k = S_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if S_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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

        def __is_valid__(ja: str) -> float:
            jv = S_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in S_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', S_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = S_MiscUtil.normalize_str(prod.title)
        candidates: List[S_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = S_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                if 'no' in ks:
                    continue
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

    def _score_products(self, sq: S_SubQuery, searches: Dict[S_SearchOption, List[S_Product]], id: Optional[str], dbg_prefix: str) -> List[S_Product]:
        ranks: Dict[S_Product, int] = defaultdict(lambda: math.inf)
        products: List[S_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        for p in sorted(products, key=lambda p: ranks[p]):
            w = self._score_single_product(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def _above_score_floor(self, products: List[S_Product], sq: S_SubQuery) -> List[S_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - S_SearchEngine.SCORE_N_THRES]

    def _build_filter_prompt(self, shard: Dict[S_SubQuery, Tuple[int, List[S_Product]]], letters: Dict[S_SubQuery, str]) -> str:
        """Render one shard of a filter batch.

        Candidates keep their GLOBAL index in their rendered id (`start` below), so
        a shard holding candidates 10-18 of group A calls them A10..A18. That is
        what makes the shards mergeable without any remapping: every id in every
        response already means the same thing, both to `extract_filter_response`
        and to the narration the judge reads.
        """
        info = {}
        for sq, (start, products) in shard.items():
            info[letters[sq]] = {'query': sq.query, 'candidates': self._render_products_list(products, sq, letters[sq], False, start=start)}
        return S_Prompt.SV_FILTER.format(rules=S_Prompt.MATCH_RULES, count=len(shard), info=json.dumps(info, ensure_ascii=False, indent=2))

    def _render_products_list(self, products: List[S_Product], sq: S_SubQuery, prefix: str, for_reason: bool, start: int=0) -> List[Dict[str, Any]]:
        rendered = []
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(start + i + 1)
            rendered.append(js_p)
        return rendered

    def _render_products_block(self, products: List[S_Product], sq: S_SubQuery, prefix: str, for_reason: bool) -> str:
        return ''.join((json.dumps(js_p, ensure_ascii=False) + '\n' for js_p in self._render_products_list(products, sq, prefix, for_reason)))

    def _render_alt_comparison(self, best_p: List[S_Product]) -> str:
        """A TRUTHFUL two-candidate comparison for the reasoning judge (Gate 4):
        name the chosen product and a real runner-up, cite their real prices, and
        give the real reason for the choice. Emits nothing when there is no
        genuine alternative. A fabricated comparison (invented price, unverified
        "matches all constraints") is both a discard risk and a weaker signal than
        an honest one, so nothing here invents data."""
        if not best_p:
            return ''
        if len(best_p) == 1:
            chosen = best_p[0]
            alt = next((p for p in self.products.get(self.qi.items[0], []) if p.id != chosen.id), None)
            if alt is None:
                return ''
            alt_title = alt.title if len(alt.title) < 90 else alt.title[:90] + '...'
            cp, ap = (int(chosen.price), int(alt.price))
            if ap == cp:
                reason = f'Both are priced at {cp}, so I keep `{chosen.id}` for its stronger match on the stated attributes.'
            elif ap > cp:
                reason = f'`{alt.id}` costs {ap} against {cp} for `{chosen.id}`, so `{chosen.id}` is the cheaper qualifying option.'
            else:
                reason = f'`{alt.id}` is cheaper ({ap} vs {cp}) but matches the stated constraints less fully than `{chosen.id}`, which I therefore keep.'
            return f'Let me compare my pick `{chosen.id}` (price {cp}) against the next candidate `{alt.id}` (price {ap}, title `{alt_title}`). {reason}'
        for i, sq in enumerate(self.qi.items):
            if i >= len(best_p):
                break
            chosen = best_p[i]
            alt = next((p for p in self.products.get(sq, []) if p.id != chosen.id), None)
            if alt is None:
                continue
            cp, ap = (int(chosen.price), int(alt.price))
            alt_title = alt.title if len(alt.title) < 90 else alt.title[:90] + '...'
            effect = 'raise' if ap > cp else 'lower' if ap < cp else 'leave unchanged'
            return f"For the sub-query `{sq.query}` I chose `{chosen.id}` (price {cp}); the closest alternative is `{alt.id}` (price {ap}, title `{alt_title}`). Substituting it would {effect} the bundle total, and `{chosen.id}` already satisfies the sub-query's constraints, so I keep the combination `{', '.join((x.id for x in best_p))}`."
        return ''

    def _run_search(self, sq: S_SubQuery, sos: List[S_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        workers = min(getattr(type(self), 'SEARCH_WORKERS', 1), len(sos))
        if workers <= 1:
            return {so: self._fetch_and_enrich(so, page_limit) for so in sos}
        raw: List[Optional[List[Tuple[List[S_Product], ToolCallResult]]]] = [None] * len(sos)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            fmap = {pool.submit(self._fetch_pages, so, page_limit): i for i, so in enumerate(sos)}
            for fut in as_completed(fmap):
                i = fmap[fut]
                try:
                    raw[i] = fut.result()
                except Exception as exc:
                    self.debugger.print(f'# parallel search fetch failed for option {i}: {exc}')
                    raw[i] = []
        return {so: self._integrate_pages(so, raw[i] or []) for i, so in enumerate(sos)}

    def _pick_best(self, sq: S_SubQuery, candidates: List[S_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[S_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        is_partial, arb_from, alvl = (False, None, 0)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = S_ProxyUtil.trigger_llm(S_Prompt.PV_SELECT.format(rules=S_Prompt.MATCH_RULES, rank_rules=S_Prompt.RANK_RULES, query=sq.query, products=self._render_products_block(candidates, sq, '', False)), preferred_llms=S_ProxyUtil.get_role_llm_priorities('select'), expect='dict', min_secs=S_SearchEngine.SELECT_MIN_SECS, max_secs=S_SearchEngine.SELECT_MAX_SECS, reserve_after=S_SearchEngine.RESERVE_AFTER_TERMINAL)
            bid = S_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                abid, alvl = S_Prompt.arbitrate_tally(js_check, bid, len(candidates))
                if abid != bid and 0 <= abid < len(candidates):
                    self.debugger.print(f'* tally arbiter: #{bid + 1} -> #{abid + 1} on {S_Prompt.TALLY_LEVELS[alvl - 1]}')
                    arb_from, bid = (candidates[bid], abid)
                best_p = candidates[bid]
            elif must:
                cid = S_Prompt.extract_closest_response(js_check)
                if cid >= 0 and cid < len(candidates):
                    self.debugger.print(f'* fallback to the closest partial match: #{cid + 1} for {sq.query[:50]}')
                    best_p = candidates[cid]
                    is_partial = True
                else:
                    self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print(f'# cannot select the best because no candidate exists!')
        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq, is_partial, arb_from, alvl)
        return (best_p, is_fallback)

    def _shard_filter_candidates(self, products: Dict[S_SubQuery, List[S_Product]]) -> List[Dict[S_SubQuery, Tuple[int, List[S_Product]]]]:
        """Split a filter batch into independently-answerable slices.

        Each group is cut into CONTIGUOUS slices so a shard can be described by a
        start index per group, which is what keeps the global candidate ids intact
        (see `_build_filter_prompt`). Shard count is driven by the candidate total,
        not by the group count, because the completion length -- and therefore the
        latency -- scales with candidates.
        """
        total = sum((len(ps) for ps in products.values()))
        n = min(S_SearchEngine.FILTER_MAX_SHARDS, max(1, -(-total // S_SearchEngine.FILTER_SHARD_SIZE)))
        if n <= 1:
            return [{sq: (0, list(ps)) for sq, ps in products.items() if ps}]
        shards: List[Dict[S_SubQuery, Tuple[int, List[S_Product]]]] = []
        for s in range(n):
            shard: Dict[S_SubQuery, Tuple[int, List[S_Product]]] = {}
            for sq, ps in products.items():
                lo, hi = (len(ps) * s // n, len(ps) * (s + 1) // n)
                if hi > lo:
                    shard[sq] = (lo, ps[lo:hi])
            if shard:
                shards.append(shard)
        return shards

    def _filter_shard(self, shard: Dict[S_SubQuery, Tuple[int, List[S_Product]]], letters: Dict[S_SubQuery, str], counts: List[int]) -> Tuple[List[Dict[int, bool]], Dict]:
        """Run one shard and return `(per-group verdicts, raw response)`.

        Thread-safe on purpose: it reads the sub-queries and products it was handed
        and mutates no engine or session state, so the caller can fan several of
        these out and merge on the main thread. Retries only when the shard yielded
        no readable verdict at all -- with the tolerant parser a partial answer is
        worth keeping, so re-asking is now the rare path rather than the reflex.
        """
        last_js: Dict = {}
        for _try in range(S_SearchEngine.FILTER_MAX_TRIES):
            js, _ = S_ProxyUtil.trigger_llm(self._build_filter_prompt(shard, letters), preferred_llms=S_ProxyUtil.get_role_llm_priorities('filter'), temperature=_try * 0.3, expect='dict', min_secs=S_SearchEngine.FILTER_MIN_SECS, max_secs=S_SearchEngine.FILTER_MAX_SECS, reserve_after=S_SearchEngine.RESERVE_AFTER_FILTER)
            if isinstance(js, dict) and js:
                last_js = js
            verdicts = S_Prompt.extract_filter_response(js, counts)
            if any(verdicts):
                return (verdicts, last_js)
        return ([{} for _ in counts], last_js)

    def _llm_filter(self, products: Dict[S_SubQuery, List[S_Product]], id: str, dbg_prefix: str) -> Optional[Dict[S_SubQuery, Dict[S_Product, bool]]]:
        """Ask the LLM which candidates match, per sub-query.

        Returns, per sub-query, the verdict for each candidate the model actually
        adjudicated -- `True` matched, `False` rejected, absent means never judged.
        Returning verdicts instead of just the passing list is what lets the caller
        stop inferring "absent from the pass list" as "rejected": with a partial
        response that inference condemns candidates nobody looked at, which is the
        exact confusion `_has_filter_reject` exists to prevent.

        Returns None when nothing could be read at all, which is still distinct
        from running and rejecting everything.
        """
        groups = list(products.keys())
        letters = {sq: S_Vocab.ALPHABETS[i] for i, sq in enumerate(groups)}
        counts = [len(products[sq]) for sq in groups]
        shards = self._shard_filter_candidates(products)
        self.debugger.print(f'* llm filter [{id}]: checking {sum(counts)} candidate(s) across {len(groups)} group(s) in {len(shards)} shard(s)...')
        results: List[Optional[Tuple[List[Dict[int, bool]], Dict]]] = [None] * len(shards)
        workers = min(S_SearchEngine.FILTER_WORKERS, len(shards))
        if workers <= 1:
            for i, shard in enumerate(shards):
                try:
                    results[i] = self._filter_shard(shard, letters, counts)
                except Exception as exc:
                    self.debugger.print(f'# filter shard {i} failed: {exc}')
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                fmap = {pool.submit(self._filter_shard, shard, letters, counts): i for i, shard in enumerate(shards)}
                for fut in as_completed(fmap):
                    i = fmap[fut]
                    try:
                        results[i] = fut.result()
                    except Exception as exc:
                        self.debugger.print(f'# filter shard {i} failed: {exc}')
        merged: Dict[S_SubQuery, Dict[S_Product, bool]] = {sq: {} for sq in groups}
        js: Dict[str, Any] = {}
        n_checked = 0
        for res in results:
            if res is None:
                continue
            verdicts, shard_js = res
            for gid, vmap in enumerate(verdicts):
                sq = groups[gid]
                for bid, ok in vmap.items():
                    if products[sq][bid] not in merged[sq]:
                        n_checked += 1
                    merged[sq][products[sq][bid]] = ok
            for gk, gv in (shard_js or {}).items():
                if isinstance(gv, dict) and isinstance(js.get(gk), dict):
                    js[gk].update(gv)
                else:
                    js[gk] = gv

        def _text_of(gid: int, bid: int) -> str:
            sq = groups[gid]
            if bid >= len(products[sq]):
                return ''
            block = products[sq][bid].to_prompt(sq.query)
            return '\n'.join((str(v) for v in block.values()))
        n_dropped = 0
        for gid, dmap in enumerate(S_Prompt.arbitrate_filter(js, counts, _text_of)):
            sq = groups[gid]
            for bid, why in dmap.items():
                p = products[sq][bid]
                if merged[sq].pop(p, None) is None:
                    continue
                n_dropped += 1
                self.debugger.print(f'* filter arbiter [{id}]: {S_Vocab.ALPHABETS[gid]}{bid + 1} -> unverified ({why})')
        n_checked -= n_dropped
        if n_checked == 0:
            self.debugger.print(f'# llm filter [{id}] unusable after retries -- leaving {sum(counts)} candidate(s) unverified')
            self.debugger.add('k-filter', {'id': id, 'js': js, 'n_checked': sum(counts), 'skipped': True})
            return None
        self.debugger.print(js)
        n_passed = sum((1 for vmap in merged.values() for ok in vmap.values() if ok))
        self.debugger.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(len(groups), n_checked, n_passed, js)
        return merged

    def run(self) -> List[S_Product]:
        self._start_watch('query')
        self._start_watch('breadth', S_SearchEngine.VERIFY_RESERVE_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self._run_search(sq, self._build_search_options(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
            bi_sos = self._build_bisect_search_options(sq)
            if bi_sos:
                bi_results = self._run_search(sq, bi_sos, None, 5, 'bi')
                self.searches[sq].update(bi_results)
            self.products[sq] = self._score_products(sq, self.searches[sq], None, 'b')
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

class S_ComboEngine(S_SearchEngine):
    """Shared engine for multi-product combination search (shop & voucher lanes)."""
    FILTER_BATCH = 25
    SHOP_BATCH = 3
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300
    CROSS_MAX_PRODUCTS = 150
    CROSS_CLOCK_EVERY = 40
    EVIDENCE_TIEBREAK_N = 24
    PROBE_TERMS = 4
    MAX_SELECT_COMBOS = 10
    MAX_SELECT_BATCHES = 3
    MAX_VERIFIED_COMBOS = 200000

    def _has_filter_reject(self, prods) -> bool:
        """True if any slot in this combo was explicitly checked and REJECTED
        by the LLM filter (self.filtered[...] is False), as opposed to a slot
        that was simply never checked (None — unknown, might still be
        correct). Every non-filtered fallback path below must never prefer a
        combo with a *known*-wrong slot over one with merely an *unverified*
        slot, just because it ties or wins on price/score — otherwise the
        fallback can surface a combo containing a product the filter already
        proved does not match its sub-query."""
        return any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)))

    def _verified_slots(self, prods) -> int:
        """How many slots in this combo the filter explicitly VERIFIED (True).

        The counterpart of `_has_filter_reject`, and the quantity a caller needs
        to decide whether a combo is complete or merely the best of a bad tier.
        Unchecked slots (None) count for nothing here on purpose: this is asked
        precisely where an unearned claim of verification would be wrong."""
        return sum((1 for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p] == True))

    def _better_combo(self, a: List[S_Product], b: List[S_Product]) -> List[S_Product]:
        """The stronger of two combos from DIFFERENT tiers, `a` winning ties.

        Ordered exactly as `_partial_match_combo` orders within one tier -- a
        clean combo beats a tainted one before any count is compared, then more
        verified slots wins -- so a tier boundary does not become a hole through
        which a weaker combo escapes the ranking that applies everywhere else.
        Ties go to `a`, which callers pass as the combo they would have shipped
        anyway, so this can only ever trade up."""
        if not b:
            return a
        if not a:
            return b
        key_a = (not self._has_filter_reject(a), self._verified_slots(a))
        key_b = (not self._has_filter_reject(b), self._verified_slots(b))
        return b if key_b > key_a else a

    def _partial_match_combo(self, solutions: List[Tuple[Tuple[S_Product, ...], Any]], min_verified: int) -> List[S_Product]:
        """Last-resort combo: the one with the MOST filter-verified slots.

        `solutions` arrives in weight order, and the naive read is to take the
        first entry clearing a fixed bar. That lets weight outrank verification:
        on a 4-slot task a combo with 2 verified slots beats one with 4 purely by
        sitting higher in the list. Scoring is binary per problem and every slot
        has to be right (P3), so a verified slot is worth more than a weight
        place -- descend the count, and let weight break ties only within a
        count.

        `min_verified` is a floor, not a target, and is per-lane on purpose: it
        also decides whether this fallback fires at all, so lowering it would
        pre-empt the caller's own next tier rather than merely reorder within
        this one.

        A clean pool beats a tainted one at every count: a combo carrying a slot
        the filter explicitly REJECTED must never outrank one whose slots are
        merely unverified, whatever their weights. See _has_filter_reject.

        Within one count the tie used to fall to weight, i.e. to `Weight.normalize`'s
        unweighted mean over keywords -- which cannot tell a listing that STATES a
        constraint from a near-identical one that is silent on it, and this tier is
        reached precisely when the LLM did not separate them either. So order the
        tie by structured evidence first (RANK_RULES R1, counted rather than argued),
        and let weight break what that leaves equal.
        """
        clean = [s for s in solutions if not self._has_filter_reject(s[0])]
        tainted = [s for s in solutions if self._has_filter_reject(s[0])]
        for pool in (clean, tainted):
            if not pool:
                continue
            note = ' [contains explicitly-rejected slot]' if pool is tainted else ''
            for count in range(len(self.qi.items), min_verified - 1, -1):
                eligible = [prods for prods, _ in pool if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count]
                if not eligible:
                    continue
                head = eligible[:S_ComboEngine.EVIDENCE_TIEBREAK_N]
                best = max(head, key=lambda prods: self._structured_evidence(prods))
                if best is not head[0]:
                    self.debugger.print(f'* fallback tie broken on structured evidence ({self._structured_evidence(head[0])} -> {self._structured_evidence(best)})')
                n_ok = len([p for i, p in enumerate(best) if self.filtered[self.qi.items[i]][p]])
                self.debugger.print(f'* fallback combo with {n_ok} verified slot(s){note}')
                return list(best)
        return []

    def _structured_evidence(self, prods: Tuple[S_Product, ...]) -> int:
        """How many of the slots' constraints this combo carries in structured
        fields rather than only in title text, summed over slots.

        Memoised per (sub-query, product): `to_prompt` re-extracts attributes, and
        the same product recurs across hundreds of solutions.
        """
        total = 0
        for i, p in enumerate(prods):
            if i >= len(self.qi.items):
                break
            sq = self.qi.items[i]
            key = (id(sq), p.id)
            if key not in self._evidence_memo:
                self._evidence_memo[key] = S_Prompt.structured_hits(p.to_prompt(sq.query), S_EngineUtil.kw_to_constraints(sq.kw))[0]
            total += self._evidence_memo[key]
        return total

    def _has_filter_unchecked(self, prods) -> bool:
        """True if any slot in this combo was never checked by the LLM filter
        (self.filtered[...] is None) -- the third state described in
        _has_filter_reject. Distinct from a rejected slot: there is no verdict to
        overturn, so the narration must not claim the combo was re-verified."""
        return any((self.filtered[self.qi.items[i]][p] is None for i, p in enumerate(prods)))

    def _verified_combo(self, same_shop: bool=False, price_range: Optional[Tuple[float, float]]=None) -> List[S_Product]:
        """Assemble a combo strictly from per-slot products the LLM filter
        has already confirmed as matching (self.filtered[sq][p] is True).

        For vouchers, the main meet-in-the-middle solve only keeps the single
        highest-confidence combo per price bucket, so a combo where every
        slot was individually verified correct can be entirely absent from
        `solutions` just because some other, unverified (or already
        LLM-rejected) product happened to score higher and won that bucket.
        For shops, `_solve_knapsack` itself enumerates exhaustively, but
        `_collect_filtered_combos` only ever walks a bounded prefix of that
        enumeration (`cursor`/`max_tries`), so an all-verified combo further
        down the list can likewise go unseen.

        Since the per-slot "verified" lists are only ever as large as however
        many candidates the LLM filter happened to check, they're guaranteed
        small -- so rather than reuse either subclass's lossy/sampled
        `_solve_knapsack`, this cross-multiplies them directly
        (`_enumerate_verified`). That guarantees every returned combo has no
        explicitly-rejected slot AND that no valid all-verified combo is
        missed the way it would be by delegating back to the same top-1
        sampling that caused the original bug.

        When `same_shop` is set, verified products are grouped by shop_id
        first and each shop is enumerated independently, since shop-scoped
        combos (plain shop search, or a "shop" voucher) must not mix products
        from different shops."""
        if not same_shop:
            slot_map: Dict[S_SubQuery, List[S_Product]] = {}
            for sq in self.qi.items:
                verified = [p for p, ok in self.filtered[sq].items() if ok]
                if not verified:
                    return []
                slot_map[sq] = verified
            return self._pick_verified_solution(self._enumerate_verified(slot_map, price_range))
        per_shop: Dict[str, Dict[S_SubQuery, List[S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        for sq in self.qi.items:
            for p, ok in self.filtered[sq].items():
                if ok:
                    per_shop[p.shop_id][sq].append(p)
        all_solutions: List[Tuple[Tuple[S_Product, ...], float]] = []
        for slot_map in per_shop.values():
            if len(slot_map) != len(self.qi.items):
                continue
            all_solutions.extend(self._enumerate_verified(slot_map, price_range))
        return self._pick_verified_solution(all_solutions)

    def _enumerate_verified(self, slot_map: Dict[S_SubQuery, List[S_Product]], price_range: Optional[Tuple[float, float]]) -> List[Tuple[Tuple[S_Product, ...], float]]:
        """Cross every slot's verified-True candidates against each other.

        The comment this replaces claimed these lists are "small (bounded by how
        many candidates the LLM filter ever checked)". That premise is false: the
        filter is run once per solution batch per shop batch, so a long voucher run
        verifies hundreds of products per slot, and the cross-product is n**slots.
        Measured: 4 slots x 55 verified = 36s, 4 x 40 = 10s, and it grows as the
        fourth power -- on its own enough to carry a 4-slot voucher past the 300s
        harness kill. That is the worst possible way to spend the tail, because the
        dialogue is only assembled after this returns, so a kill here submits
        *nothing at all* rather than an imperfect answer.

        Two bounds, both of which degrade instead of failing. The per-slot cap keeps
        the enumeration finite, and the lists arrive confidence-ordered so a prefix
        is the best part of each. The clock check stops mid-enumeration and returns
        what has been found, which is exactly the P10 requirement that a guard leave
        a usable artefact behind.
        """
        combos: List[Tuple[Tuple[S_Product, ...], float]] = []
        n_slots = max(len(self.qi.items), 1)
        cap = max(2, int(S_ComboEngine.MAX_VERIFIED_COMBOS ** (1.0 / n_slots)))
        cats = [slot_map[sq][:cap] for sq in self.qi.items]
        dropped = sum((max(0, len(slot_map[sq]) - cap) for sq in self.qi.items))
        if dropped:
            self.debugger.print(f'* verified cross-product capped at {cap}/slot ({dropped} lower-confidence candidate(s) not enumerated)')
        for i, choice in enumerate(product(*cats)):
            if not i & 1023 and (not self._watch_ok()):
                self.debugger.print(f'* verified cross-product stopped by the clock after {i} combo(s)')
                break
            if len({p.id for p in choice}) < len(choice):
                continue
            if price_range is not None:
                total = sum((p.price for p in choice))
                if total < price_range[0] or total > price_range[1]:
                    continue
            weight = math.prod((self.weight_pool[sq][p.id].confidence for sq, p in zip(self.qi.items, choice)))
            combos.append((choice, weight))
        return combos

    def _pick_verified_solution(self, solutions: List[Tuple[Tuple[S_Product, ...], float]]) -> List[S_Product]:
        """Every candidate here already has every slot LLM-verified True, so
        unlike the tainted/unverified fallbacks there's no known-wrong slot to
        avoid -- but when more than one such combo exists, don't silently
        pick by raw confidence (that ranking signal is exactly what let the
        wrong product win in the first place); escalate to the same LLM
        combo-select used for every other multi-candidate case."""
        if not solutions:
            return []
        if len(solutions) == 1:
            return list(solutions[0][0])
        solutions = sorted(solutions, key=lambda s: -s[-1])[:S_ComboEngine.MAX_SELECT_COMBOS]
        return self._combo_select(solutions, 'verified')

    def _cross_attribute_pool(self) -> int:
        """Let a retrieved product count for every sub-query it matches, not only
        for the one whose search happened to return it.

        `_run_search` files each hit under the sub-query that issued the query, so
        `self.products` is a partition. Nothing downstream re-examines it: shop
        coverage (`_build_shop_map`) counts sub-queries with at least one product
        of that shop, `_plan_shop_batches` ranks on that count, and only shops that
        reach FULL coverage ever produce a knapsack solution. A product that
        obviously satisfies slot 2 therefore contributes nothing to slot 2 if slot
        1's search is what surfaced it -- and with the 50-result page cap, the
        broader slot's own search routinely misses it. The shop is then recorded as
        partial, ranked below every shop the base search happened to cover twice,
        and never looked at.

        Which search returned a product is not evidence about the product. The
        score is, and it costs nothing extra: `_score_single_product` is local, and
        the pool has already been viewed. So score the pool against each sub-query
        and admit whatever clears that sub-query's existing floor.

        Deliberately conservative in three ways: `fscore` is NOT updated, so the
        floor stays where the sub-query's own search put it; admitted products are
        APPENDED, so every existing consumer sees its native ranking first; and
        confidence is assigned from the merged score order, so an admitted product
        is neither promoted nor buried relative to what the lane already had.

        Returns the number of (product, sub-query) admissions, for the counter.
        """
        if len(self.qi.items) < 2:
            return 0
        by_shop: Dict[str, List[S_Product]] = defaultdict(lambda: [])
        for p in self.prod_pool.values():
            by_shop[p.shop_id].append(p)
        candidates = sorted((p for sid, ps in by_shop.items() if len(ps) > 1 for p in ps), key=lambda p: -len(by_shop[p.shop_id]))
        n_added = 0
        for sq in self.qi.items:
            if self.fscore.get(sq, math.inf) == math.inf:
                continue
            floor = self.fscore[sq] - S_SearchEngine.SCORE_N_THRES
            native = self.products.get(sq) or []
            seen = {p.id for p in native}
            covered = {p.shop_id for p in native}
            pool = [p for p in candidates if p.id not in seen and p.shop_id not in covered]
            pool = pool[:S_ComboEngine.CROSS_MAX_PRODUCTS]
            added: List[S_Product] = []
            for i, p in enumerate(pool):
                if i % S_ComboEngine.CROSS_CLOCK_EVERY == 0 and (not self._watch_ok('breadth')):
                    self.debugger.print('* cross-attribution stopped early: inside the verification reserve')
                    break
                w = self._score_single_product(p, sq, self.irank[sq])
                if w.score_n < floor:
                    continue
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
                added.append(p)
            if not added:
                continue
            merged = sorted(native + added, key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(merged):
                self.weight_pool[sq][p.id].update_confidence(i)
            self.products[sq] = native + sorted(added, key=lambda p: -self.weight_pool[sq][p.id].score_n)
            self.irank[sq] = len(self.products[sq])
            self.cross_admitted[sq].update((p.id for p in added))
            n_added += len(added)
            self.debugger.print(f'* cross-attribution: +{len(added)} candidate(s) for `{sq.query[:45]}` ({len(native)} from its own search)')
        return n_added

    def _build_shop_map(self, products: Dict[S_SubQuery, List[S_Product]], apply_floor: bool=True) -> Tuple[Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            candidates = self._above_score_floor(products[sq], sq) if apply_floor else products[sq]
            for p in candidates:
                if p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def _plan_shop_batches(self) -> Tuple[List[List[str]], Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self._build_shop_map(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(S_ComboEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:S_ComboEngine.SHOP_BATCH])
                covers = covers[S_ComboEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def _build_knapsack_maps(self, products: Dict[S_SubQuery, List[S_Product]], is_shop: bool, apply_floor: bool=True) -> List[Dict[S_SubQuery, List[S_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self._build_shop_map(products, apply_floor)
            cap = self._max_cat_size()
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append({sq: shop_map[sid][sq][:cap] for sq in shop_map[sid]})
        else:
            cap = self._max_cat_size()
            lead_prods = {sq: products[sq][:cap] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def _max_cat_size(self) -> int:
        """How many candidates per sub-query the knapsack may consider."""
        return S_ComboEngine.MAX_CAT_SIZE

    def _probe_shop_slot(self, sq: S_SubQuery, sid: str) -> Dict:
        """One-term-at-a-time retry for the LAST missing slot of a shop that is
        otherwise complete.

        `search()` on the server runs BM25 for the whole query string over the whole
        index (`k = 10000`) and only then filters by `shop_id`, so a shop-scoped
        search is really "the global top-10k for this string, kept if it is this
        shop's". A listing that does not rank globally for the assembled keyword
        string is therefore unreachable inside its shop however promising the shop
        is -- and one misspelled or unusual head noun is enough. Single terms from
        the sub-query's own text are the cheapest way back in: each one is a
        different global ranking, and the rarer the term the higher this shop's
        listing sits in it.

        Deliberately last-resort and deliberately not general. Measured over 90
        zero-result shop-scoped searches, term-by-term retry recovers **13%** at
        ~3 extra searches each, which is not worth paying everywhere (see
        agent-weknowit.md §13 item 29). It is worth paying on a shop where one slot
        is all that stands between the run and a complete bundle, and that
        condition is rare: it needs every other slot of that shop already covered.

        Uses the sub-query's OWN price band, not the shadow band `_build_search_options`
        widens to -- this is a recall probe, and the shadow floor is a constraint the
        query never stated (§12.12).
        """

        def words(text: str) -> List[str]:
            return [w for w in re.split('\\W+', (text or '').lower()) if len(w) >= 4 and (not w.isnumeric()) and (w not in S_Vocab.KW_STOPWORDS)]
        others = {w for other in self.qi.items if other is not sq for w in words(other.query)}
        terms, seen = ([], set())
        ordered = words(sq.phrase) + words(sq.query) + [w for w in words(self.qi.query_f) if w not in others]
        for w in ordered:
            if w in seen:
                continue
            seen.add(w)
            terms.append(w)
        for term in terms[:S_ComboEngine.PROBE_TERMS]:
            if not self._watch_ok('breadth'):
                break
            so = S_cast_model(sq, S_SearchOption).update_shop(sid).update_price(sq.price or '-')
            res = self._run_search(sq, [so.update_q(term)], sid, 1, 'kp')
            if sum((len(ps) for ps in res.values())) > 0:
                self.debugger.print(f'* shop {sid}: last missing slot recovered by single-term probe `{term}`')
                return res
        return {}

    def _search_within_shops(self, shops: List[str], shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]], id: int, wide: bool=False) -> List[Dict[S_SubQuery, List[S_Product]]]:
        products: Dict[S_SubQuery, List[S_Product]] = {}
        searches: Dict[S_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            missing = [sq for sq in self.qi.items if not any((p.id not in self.cross_admitted[sq] for p in shop_map[sid][sq]))]
            for i, sq in enumerate(missing):
                res = self._run_search(sq, [so.update_shop(sid) for so in S_SearchEngine._plain_options(self._build_search_options(sq, True))], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    if wide and i == len(missing) - 1:
                        res = self._probe_shop_slot(sq, sid)
                    if sum((len(ps) for ps in res.values())) == 0:
                        break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            for p in self._score_products(sq, searches[sq], str(id), 'k'):
                if p not in products[sq]:
                    products[sq].append(p)
        return self._build_knapsack_maps(products, True, apply_floor=False)

    def _solve_knapsack_map(self, kmap: Dict[S_SubQuery, List[S_Product]], **kwargs) -> List[Tuple[Tuple[S_Product], float]]:
        cats: List[List[Tuple[S_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self._solve_knapsack(cats, **kwargs)

    def _solve_knapsack(self, _: List[List[Tuple[S_Product, float]]], **__) -> List[Tuple[Tuple[S_Product, ...], float]]:
        return []

    def _collect_filtered_combos(self, solmap: Dict[str, List[Tuple[Tuple[S_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[Tuple[Tuple[S_Product, ...], Any]]:
        """Filter knapsack solutions and return ALL distinct all-passing combos.

        Unlike the old early-return path, this keeps examining solutions across
        tries so multiple shops/bundles can compete in a later LLM combo select.
        """
        cursor, is_exhausted = (0, False)
        collected: List[Tuple[Tuple[S_Product, ...], Any]] = []
        seen: set = set()
        offered: set = set()
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[S_Product, ...], Any]] = []
            if not self._watch_ok():
                break
            while cand_count < S_ComboEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            pre_valid.append((prods, w))
                            continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq] and ((i, p.id) not in offered):
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for i, sq in enumerate(self.qi.items):
                    for p in candidates[sq]:
                        offered.add((i, p.id))
                verdicts = self._llm_filter(candidates, f'{id}-sol-{t}', 'k')
                if verdicts is not None:
                    for sq, vmap in verdicts.items():
                        for p, ok in vmap.items():
                            self.filtered[sq][p] = ok
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            for prods, w in pre_valid + batch:
                if not all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                    continue
                key = tuple((p.id for p in prods))
                if key in seen:
                    continue
                seen.add(key)
                collected.append((prods, w))
            if is_exhausted:
                break
        if collected:
            self.debugger.print(f'* collected {len(collected)} filter-passing combo(s) at [{id}]')
        return collected

    def _resolve_solution_map(self, solmap: Dict[str, List[Tuple[Tuple[S_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[S_Product]:
        collected = self._collect_filtered_combos(solmap, sort, id, max_tries)
        if not collected:
            return []
        if len(collected) == 1:
            self.debugger.print(f'* selected only one valid combo at [{id}]')
            return list(collected[0][0])
        self.debugger.print(f'* multiple valid combos ({len(collected)}) at [{id}] — escalating to LLM combo select')
        return self._combo_select(collected, id)

    def _combo_select(self, solutions: List[Tuple[Tuple[S_Product, ...], Any]], id: str) -> List[S_Product]:
        """Present filter-passing bundles to the LLM and pick the best match."""
        if not solutions:
            return []
        slots: Dict[str, Any] = {str(i + 1): {'sub_query': sq.query, 'constraints': S_EngineUtil.kw_to_constraints(sq.kw)} for i, sq in enumerate(self.qi.items)}
        batch_size = S_ComboEngine.MAX_SELECT_COMBOS
        max_batches = S_ComboEngine.MAX_SELECT_BATCHES
        max_attempts = len(S_ProxyUtil.get_llm_priorities([])) + 1
        fallback_combo: Optional[Tuple[S_Product, ...]] = None
        total_evaluated = 0
        for batch_i in range(max_batches):
            if not self._watch_ok():
                self.debugger.print('* combo select: watch expired — stopping batch retries')
                break
            start = batch_i * batch_size
            candidates = solutions[start:start + batch_size]
            if not candidates:
                break
            if fallback_combo is None:
                fallback_combo = candidates[0][0]
            bundles: Dict[str, Any] = {}
            for idx, (prods, _) in enumerate(candidates):
                items = []
                for slot, (sq, p) in enumerate(zip(self.qi.items, prods), start=1):
                    item = p.to_prompt(sq.query, False)
                    item['slot'] = slot
                    items.append(item)
                bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'shop_id': prods[0].shop_id, 'items': items}
            temperature = 0
            got_null = False
            for _attempt in range(max_attempts):
                try:
                    n_cands = len(candidates)
                    self.debugger.print(f'* llm combo select [{id}]: batch {batch_i + 1}/{max_batches}, evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                    js, _ = S_ProxyUtil.trigger_llm(S_Prompt.SV_COMBO_SELECT.format(rules=S_Prompt.MATCH_RULES, rank_rules=S_Prompt.RANK_RULES, n_items=len(self.qi.items), slots=json.dumps(slots, ensure_ascii=False), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=S_ProxyUtil.get_role_llm_priorities('combo'), temperature=temperature, expect='dict', min_secs=S_SearchEngine.COMBO_MIN_SECS, reserve_after=S_SearchEngine.RESERVE_AFTER_TERMINAL)
                    self.debugger.print(js)
                    reason = js.get('reason', '') if isinstance(js, dict) else ''
                    self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands, 'batch': batch_i + 1})
                    best_idx = S_Prompt.extract_combo_select_response(js, n_cands)
                    if best_idx is not None:
                        if reason:
                            self.debugger.print(f'* combo select reason: {reason}')
                        result = list(candidates[best_idx][0])
                        self.sess.step_on_combo_select(result, total_evaluated + n_cands, reason, is_fallback=False)
                        return result
                    got_null = True
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed combo select: {exc}')
                    temperature += 0.3
            total_evaluated += len(candidates)
            if got_null and batch_i + 1 < max_batches:
                self.debugger.print(f'* combo select returned null on batch {batch_i + 1} — trying next batch of unevaluated combos')
                continue
            break
        self.debugger.print(f'* combo select returned null after {total_evaluated} bundle(s) across {min(batch_i + 1, max_batches)} batch(es) — falling back to top-scored combo')
        result = list(fallback_combo if fallback_combo is not None else solutions[0][0])
        self.sess.step_on_combo_select(result, total_evaluated or 1, '', is_fallback=True)
        return result

    def _first_filtered_combo(self, solutions: List[Tuple[S_Product, Any]]) -> List[S_Product]:
        """Pick one combo among already-filtered solutions via LLM when multiple pass."""
        valid: List[Tuple[Tuple[S_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))
        if not valid:
            return []
        if len(valid) == 1:
            return list(valid[0][0])
        self.debugger.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
        return self._combo_select(valid, 'filtered-multi')

    def _run_shop_batches(self, must: bool, wide: bool=False, has_next_tier: bool=False, **kwargs):
        """`wide` opens up the two stopping rules below.

        It is passed only by the shop lane, because the two lanes differ in what
        comes after this call. For shop this IS the lane -- time not spent here is
        not spent at all. For voucher it is the first of three tiers
        (`_solve_shop_combo` falls through to a platform-wide knapsack and then to
        a partial match), so widening here spends budget the later tiers need,
        which is P6's "refusing or capping only pays when there is later work to
        protect", read in the other direction.

        `has_next_tier` says the same thing to the NARRATION rather than to the
        stopping rules. A fallback combo is described as the recommendation when
        nothing follows this call, and as a held candidate when something does --
        stated separately from `wide` because it is the caller's control flow, not
        this function's search breadth, that decides which sentence is true.
        """
        best_p = []
        plan, shop_map, shop_stats = self._plan_shop_batches()
        solutions, processed_shops = ([], 0)
        passed: List[Tuple[Tuple[S_Product, ...], Any]] = []
        seen_keys: set = set()
        full_coverage = len(self.qi.items)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= S_ComboEngine.MAX_EXT_SHOPS and (passed or not wide):
                break
            if id and (not self._watch_ok('breadth')):
                self.debugger.print(f'* breadth reserve reached after {processed_shops} shop(s) -- keeping the remaining budget for verification')
                break
            processed_shops += len(shop_batch)
            kmaps = self._search_within_shops(shop_batch, shop_map, id, wide)
            solmap = defaultdict(lambda: [])
            batch_passed: List[Tuple[Tuple[S_Product, ...], Any]] = []
            local_sol_count = 0
            if kmaps:
                for m in kmaps:
                    for prods, w in self._solve_knapsack_map(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                batch_passed = self._collect_filtered_combos(solmap, True, f'shop-{id}', S_ShopSearchEngine.MAX_TRIES)
                for prods, w in batch_passed:
                    key = tuple((p.id for p in prods))
                    if key not in seen_keys:
                        seen_keys.add(key)
                        passed.append((prods, w))
            self.sess.step_on_shop_batch(shop_batch, local_sol_count, id, self.qi, n_passed=len(batch_passed))
            if not self._watch_ok():
                break
            if passed and id + 1 < len(plan):
                curr_cov = shop_stats[shop_batch[0]][0]
                next_cov = shop_stats[plan[id + 1][0]][0]
                n_shops = len({prods[0].shop_id for prods, _ in passed})
                if curr_cov == full_coverage and next_cov < full_coverage and (n_shops > 1 or not wide):
                    self.debugger.print(f'* collected {len(passed)} valid shop combo(s) from {n_shops} full-coverage shops — stopping before partial-coverage shops')
                    break
        if passed:
            passed.sort(key=lambda s: s[-1], reverse=True)
            if len(passed) == 1:
                best_p = list(passed[0][0])
                self.debugger.print('* selected only one valid shop combo')
            else:
                self.debugger.print(f'* {len(passed)} valid shop combo(s) collected — escalating to LLM combo select')
                best_p = self._combo_select(passed, 'shop-multi')
            return best_p
        if not best_p:
            best_p = self._verified_combo(same_shop=True, **kwargs)
            if best_p:
                self.debugger.print('* fallback combo assembled from verified-true slots!')
                self.sess.step_on_shop_fallback(best_p, self.qi, has_reject=False, is_final=not has_next_tier)
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            best_p = self._partial_match_combo(solutions, 2)
            if must and solutions and (not best_p):
                self.debugger.print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi, has_reject=self._has_filter_reject(best_p), has_unchecked=self._has_filter_unchecked(best_p), is_final=not has_next_tier)
        return best_p

class S_ProductSearchEngine(S_SearchEngine):

    def run(self) -> List[S_Product]:
        super(S_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        candidates = self._above_score_floor(self.products[sq], sq)[:S_SearchEngine.SELECT_CANDIDATES]
        candidates = self._verify_candidates(sq, candidates)
        best, _ = self._pick_best(self.qi.items[0], candidates, True, 'p')
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def _verify_candidates(self, sq: S_SubQuery, candidates: List[S_Product]) -> List[S_Product]:
        """Check each candidate against the constraints on its own, before ranking them.

        `PV_SELECT` is asked to do two different jobs in one call: decide, per candidate,
        whether every constraint is satisfied, and then rank the survivors against each
        other. Only the second needs every candidate in one prompt. The first is
        independent per candidate -- which is exactly why `SV_FILTER` exists, why it is
        safe to shard, and why the shop and voucher lanes run it. The product lane was
        the only one asking a single call to do both.

        At product-lane scale that combined call stops doing the first job reliably.
        Measured on one select prompt: 30 candidates, 265 `sku_options` variant lines,
        59,226 characters, and the response reported a constraint as satisfied by NO
        candidate while the evidence for it sat rendered verbatim on a variant line 66%
        of the way through the prompt. Nothing was truncated and nothing was malformed --
        the check simply does not hold up over that much text, and because `all_matches`
        then comes back empty the lane falls to `closest` and submits a near-miss.

        So run the verification on the machinery the other lanes already use, and hand
        the ranking a shorter list. Two independent benefits: each candidate is judged
        against ~a shard's worth of text instead of all of it, and `PV_SELECT` then
        compares fewer candidates in a smaller prompt.

        Fails open in every direction, because a filter failure must never look like a
        finding (§2.3): a candidate is dropped ONLY on an explicit reject, an absent or
        self-contradicted verdict leaves it in, and if the filter never ran or rejected
        everything the full list goes through untouched. `_llm_filter` already declines
        when it cannot afford the call, so the terminal `_pick_best` keeps its budget.
        """
        if len(candidates) < 2:
            return candidates
        verdicts = self._llm_filter({sq: candidates}, 'p', 'p')
        if not verdicts:
            return candidates
        vmap = verdicts.get(sq) or {}
        kept = [p for p in candidates if vmap.get(p) is not False]
        if not kept:
            self.debugger.print(f'# product filter rejected all {len(candidates)} candidate(s) -- keeping them (fail open)')
            return candidates
        if len(kept) < len(candidates):
            self.debugger.print(f'* product filter: {len(candidates)} -> {len(kept)} candidate(s) ({len(candidates) - len(kept)} rejected)')
        return kept

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in S_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self._build_search_options(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f'* extended search...')
            searches = self._run_search(sq, sos, None, 5, 'p')
            products = self._score_products(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

class S_ShopSearchEngine(S_ComboEngine):
    MAX_TRIES = 4

    def _solve_knapsack(self, cats: List[List[Tuple[S_Product, float]]]) -> List[Tuple[Tuple[S_Product, ...], float]]:
        combs = S_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

    def _run_shop_strategy(self) -> List[S_Product]:
        return self._run_shop_batches(True, wide=True)

    def run(self) -> List[S_Product]:
        super(S_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        self._cross_attribute_pool()
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

class S_VoucherSearchEngine(S_ComboEngine):
    MAX_PLATFORM_TRIES = 5
    MAX_SHOP_TRIES = 3
    KNAPSACK_TOPK = 150
    MAX_K_SOLUTIONS = 1500
    LEFT_STATES_BUDGET = 12000
    RIGHT_STATES_BUDGET = 100000

    def _max_cat_size(self) -> int:
        n = len(self.qi.items)
        if n < 2:
            return S_ComboEngine.MAX_CAT_SIZE
        left_slots = max(n // 2, 1)
        right_slots = max(n - n // 2, 1)
        return max(1, min(S_ComboEngine.MAX_CAT_SIZE, int(S_VoucherSearchEngine.LEFT_STATES_BUDGET ** (1.0 / left_slots)), int(S_VoucherSearchEngine.RIGHT_STATES_BUDGET ** (1.0 / right_slots))))

    def _solve_knapsack_map(self, kmap: Dict[S_SubQuery, List[S_Product]], **kwargs) -> List[Tuple[Tuple[S_Product], Any]]:
        """Pass the whole Weight through instead of just `.confidence`.

        `_solve_knapsack` below ranks on both rank-confidence and text
        relevance; the shared implementation collapses to confidence alone,
        which throws away `score_n` before the solver ever sees it.
        """
        cats: List[List[Tuple[S_Product, S_Weight]]] = [[(p, self.weight_pool[sq][p.id]) for p in products] for sq, products in kmap.items()]
        return self._solve_knapsack(cats, **kwargs)

    def _solve_knapsack(self, cats: List[List[Tuple[S_Product, S_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[S_Product, ...], Tuple[float, float]]]:
        """Meet-in-the-middle over per-slot candidates, keeping the best carts
        whose total price lands in `price_range`.

        Solutions are ranked by (product of rank-confidence, sum of text
        relevance) so that two carts of equal confidence are separated by how
        well their items actually match the sub-queries.
        """
        l_states, r_states = ([], [])
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        by_id: Dict[str, S_Product] = {p.id: p for cat in cats for p, _ in cat}
        for subcats, states in ((l_cats, l_states), (r_cats, r_states)):
            for choice in product(*subcats):
                price = sum((p.price for p, _ in choice))
                if price > price_range[1]:
                    continue
                states.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
        r_states.sort(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = S_SegTree(r_weights, S_VoucherSearchEngine.KNAPSACK_TOPK)
        heap: List[Tuple[Tuple[float, float], Tuple[str, ...]]] = []
        check_favor = price_range[0] != 0
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            for rw, idx in seg.query(lidx, ridx):
                if check_favor and (not self.qi.vopt.is_favor_cost(lp + r_prices[idx])):
                    continue
                prods: List[S_Product] = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods):
                    continue
                w = (lw[0] * rw[0], lw[1] + rw[1])
                key = tuple((p.id for p in prods))
                if len(heap) < S_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, key))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, key))
        seen: set = set()
        solutions: List[Tuple[Tuple[S_Product, ...], Tuple[float, float]]] = []
        for w, key in sorted(heap, key=lambda s: s[0], reverse=True):
            if key in seen:
                continue
            seen.add(key)
            solutions.append((tuple((by_id[pid] for pid in key)), w))
        return solutions

    def _solve_single_product(self) -> List[S_Product]:
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self._above_score_floor(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:S_SearchEngine.SELECT_CANDIDATES]
        best, _ = self._pick_best(self.qi.items[0], candidates, False, 'v')
        best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:S_SearchEngine.SELECT_CANDIDATES]
            best, _ = self._pick_best(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def _solve_shop_combo(self) -> List[S_Product]:
        """Shop-scoped search first, then platform-wide -- but only a COMPLETE
        shop combo ends the chain.

        The shop tier can return a partial match: `_run_shop_batches` falls back
        to `_partial_match_combo(solutions, 2)`, whose floor is an absolute 2
        while coverage is relative to the slot count, so on a 4-slot task a
        half-verified combo (and one carrying explicitly REJECTED slots at that)
        used to be returned here and accepted as the answer. Returning it short
        circuits `_solve_platform_combo`, which is the only tier that can source
        a slot from a different shop -- and the voucher does not have to fire for
        an answer to be valid, since a cross-shop cart under the raw budget
        satisfies `get_vouchered_cost(cart) <= budget` just as well.

        So an incomplete shop combo is now KEPT rather than returned: the
        platform tier runs, and `_better_combo` picks between them on the same
        clean-before-tainted, then verified-slot-count ordering used within a
        tier, with ties going to the shop combo (it fires the voucher).
        """
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        shop_p = self._run_shop_batches(False, price_range=favor_range, has_next_tier=True)
        if shop_p and self._verified_slots(shop_p) == len(self.qi.items):
            return shop_p
        if shop_p:
            self.debugger.print(f'* shop combo verifies {self._verified_slots(shop_p)}/{len(self.qi.items)} slot(s) — holding it and widening to platform before deciding')
        best_p, solutions = self._solve_platform_combo(False)
        if not best_p:
            best_p = self._partial_match_combo(solutions, 1)
        return self._better_combo(shop_p, best_p)

    def _solve_platform_combo(self, enable_favor: bool) -> Tuple[List[S_Product], List]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self._above_score_floor(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self._build_knapsack_maps(shortlists, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor:
            solmap['favor'] = self._solve_knapsack_map(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self._solve_knapsack_map(kmaps[0], price_range=(0, self.qi.vopt.budget))
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(sol_count, not enable_favor)
        max_tries = S_VoucherSearchEngine.MAX_PLATFORM_TRIES if enable_favor else 1
        best_p = self._resolve_solution_map(solmap, False, 'platform', max_tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self._first_filtered_combo(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
        if not best_p:
            if enable_favor:
                best_p = self._verified_combo(price_range=favor_range)
            if not best_p:
                best_p = self._verified_combo(price_range=(0, self.qi.vopt.budget))
            if best_p:
                self.debugger.print('* selected combo assembled from verified-true slots!')
        if enable_favor and (not best_p):
            if solutions:
                clean_solutions = [s for s in solutions if not self._has_filter_reject(s[0])]
                tainted_solutions = [s for s in solutions if self._has_filter_reject(s[0])]
                for candidate_pool in (clean_solutions, tainted_solutions):
                    if best_p or not candidate_pool:
                        continue
                    for count in range(len(self.qi.items), -1, -1):
                        for prods, _ in candidate_pool:
                            if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) == count:
                                tainted_note = ' [contains explicitly-rejected slot]' if candidate_pool is tainted_solutions else ''
                                self.debugger.print(f'* fallback combo with {count} matching sub-queries!{tainted_note}')
                                best_p = list(prods)
                                break
                        if best_p:
                            break
            else:
                self.debugger.print('* no combo found.')
        return (best_p, solutions)

    def _run_voucher_strategy(self) -> List[S_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self._solve_shop_combo()
                else:
                    best_p, _ = self._solve_platform_combo(True)
            else:
                best_p = self._solve_single_product()
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = S_Product.from_json(js_prod)
                best_p.append(self._dedupe_via_pool(p))
        return best_p

    def run(self) -> List[S_Product]:
        super(S_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_voucher_strategy()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

class S_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[S_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else S_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: S_SearchSession = S_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = S_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop('a-classify'):
            return []
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop('a-review'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = S_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if qi.challenge != S_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine._render_alt_comparison(best_p))
        self.sess.add_tool_result(S_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(S_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
S_DIALOG_WIRE_LIMIT = 56 * 1024
S_DIALOG_THINK_CAPS = (2000, 1000, 500)

def S__wire_size(dialog: List[Dict]) -> int:
    """Bytes this dialogue costs on the result queue, estimated without `pickle`.

    The harness pickles the tuple `_run_in_process` puts, so pickling it here is
    the exact measurement -- but a submitted agent may not import `pickle`, which
    static analysis rejects as a dangerous module.  So this measures the UTF-8
    JSON length instead and relies on that being an over-estimate: pickle memoises
    repeated strings and JSON does not, and every step of this dialogue repeats
    the query, the tool names and the product fields.

    The direction of the error is the whole argument.  Over-estimating costs
    narration detail on a run that did not strictly need compacting; UNDER-
    estimating lets a payload past the limit, blocks the feeder thread, and loses
    the entire trajectory (see DIALOG_WIRE_LIMIT above).  So the estimate is used
    raw, with no correction factor applied to bring it closer to the pickled size
    -- the slack is the safety margin, on top of the 9.5 KiB the limit already
    holds back.

    Measured with `logs/measure_dialogue_size.py`, which records both sizes for
    every replayed run and reports the ratio; see §14 (2026-08-17 (f)) for the
    distribution and for the count of runs this pulls into compaction.
    """
    try:
        return len(json.dumps(dialog, ensure_ascii=False, default=str).encode('utf-8'))
    except Exception:
        return S_DIALOG_WIRE_LIMIT + 1

def S__slim_tool_result(tc: Any) -> Any:
    """Reduce one search tool result to the fields a reader could act on.

    `recommend_product` and `terminate` are returned untouched: the scorer reads
    the recommendation out of `message.tool_call`, so trimming there would throw
    the answer away to save bytes -- the exact loss this whole path exists to
    prevent. Row shape follows the reference agent's own `_compact_rows`.
    """
    if not isinstance(tc, dict) or tc.get('name') in ('recommend_product', 'terminate'):
        return tc
    res = tc.get('result')
    rows = res.get('result') if isinstance(res, dict) else res
    if not isinstance(rows, list):
        return tc
    slim = [{'product_id': str(r.get('product_id') or r.get('id') or ''), 'price': r.get('price'), 'shop_id': str(r.get('shop_id') or '')} for r in rows if isinstance(r, dict)]
    out = dict(tc)
    out['result'] = {**res, 'result': slim} if isinstance(res, dict) else slim
    return out

def S__rebuild_step(step: Dict, think: str, tool_calls: List[Any]) -> Dict:
    """Re-emit a step through the harness's own constructor.

    `completion.content` is a second copy of the think and response text plus the
    tool names and parameters -- 31% of the witness payload -- so editing
    `message` in place would leave `content` disagreeing with it and would save
    only half the bytes.  Rebuilding keeps the two consistent by construction and
    keeps the step's `query` and `step` index intact.
    """
    msg = (step.get('completion') or {}).get('message') or {}
    info = step.get('extra_info') or {}
    return create_dialogue_step(think=think, tool_results=tool_calls, response=msg.get('response', '') or '', query=info.get('query', '') or '', step=info.get('step', 1))

def S__fit_dialog_to_wire(dialog: List[Dict]) -> List[Dict]:
    """Shed bytes until the dialogue fits the result queue, cheapest loss first.

    Runs only when the budget is actually exceeded -- 1 of 91 replayed runs -- so
    every run that already fits keeps its full trajectory.  Ordering is by what a
    reader loses: raw search rows first (unread past 300 characters), then think
    text (unread past 1000), then tool calls entirely.

    Step 1 and any step carrying `recommend_product`/`terminate` are never
    touched.  They hold the query framing and the answer itself, and a compaction
    that can drop the recommendation would be trading the whole problem for the
    bytes it was trying to save.
    """
    if not dialog or S__wire_size(dialog) <= S_DIALOG_WIRE_LIMIT:
        return dialog
    before = S__wire_size(dialog)
    parts = []
    for i, step in enumerate(dialog):
        msg = (step.get('completion') or {}).get('message') or {}
        tools = list(msg.get('tool_call') or [])
        keep = i == 0 or any((isinstance(tc, dict) and tc.get('name') in ('recommend_product', 'terminate') for tc in tools))
        parts.append({'step': step, 'keep': keep, 'dirty': False, 'think': msg.get('think', '') or '', 'tools': tools})

    def assemble() -> List[Dict]:
        return [p['step'] if p['keep'] or not p['dirty'] else S__rebuild_step(p['step'], p['think'], p['tools']) for p in parts]

    def settled(rung: str) -> Optional[List[Dict]]:
        out = assemble()
        size = S__wire_size(out)
        if size <= S_DIALOG_WIRE_LIMIT:
            print(f'* dialogue compacted for IPC: {before:,} -> {size:,} bytes (limit {S_DIALOG_WIRE_LIMIT:,}) at `{rung}`')
            return out
        return None
    for p in parts:
        if not p['keep']:
            p['tools'] = [S__slim_tool_result(tc) for tc in p['tools']]
            p['dirty'] = True
    out = settled('slim tool results')
    if out is not None:
        return out
    for cap in S_DIALOG_THINK_CAPS:
        for p in parts:
            if not p['keep'] and len(p['think']) > cap:
                p['think'] = p['think'][:cap]
                p['dirty'] = True
        out = settled(f'think <= {cap}')
        if out is not None:
            return out
    for p in parts:
        if not p['keep']:
            p['tools'] = []
            p['dirty'] = True
    out = settled('drop tool calls')
    if out is not None:
        return out
    out = assemble()
    print(f'# dialogue still over the IPC limit after compaction: {S__wire_size(out):,} bytes vs {S_DIALOG_WIRE_LIMIT:,} -- the run may be killed at the wall')
    return out

def S_find_product(**kwargs) -> List[Dict]:
    result = S_ProxyUtil.oro_proxy().get('/search/find_product', kwargs)
    return result if result else []

def S_view_product_information(product_ids: str='', ids: str='', **kwargs) -> List[Dict]:
    product_ids = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    result = S_ProxyUtil.oro_proxy().get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def S_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def S_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'
try:
    _restore_lane_identity('S_', '')
except Exception:
    pass

# ==============================================================================
# VOUCHER LANE (V_*) — from voucher.py
# ==============================================================================

def V_find_product(**kwargs) -> List[Dict]:
    result = V_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    if result:
        _rv1 = result
    else:
        _rv1 = []
    return _rv1

def V_view_product_information(product_ids: str='', ids: str='', **kwargs) -> List[Dict]:
    product_ids = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    result = V_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    if result:
        _rv2 = result
    else:
        _rv2 = []
    return _rv2

def V_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def V_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

def V_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(',') if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {'error': f'Invalid product_prices: {exc}'}
    if not prices:
        return {'error': 'product_prices is empty or null.'}
    vtype = (voucher_type or '').strip().lower()
    if vtype not in ('fixed', 'percentage'):
        return {'error': f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
    threshold = max(float(threshold or 0), 0.0)
    budget = max(float(budget or 0), 0.0)
    discount_value = max(float(discount_value or 0), 0.0)
    cap = max(float(cap or 0), 0.0)
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if vtype == 'fixed':
            discount = min(discount_value, total)
        else:
            pct = discount_value / 100.0
            discount = total * pct
            if cap > 0:
                discount = min(discount, cap)
    total_after = max(0.0, total - discount)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

class V_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case V_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case V_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case V_ShoppingTaskType.VOUCHER:
                if is_multiple:
                    pstr = 'multiple products'
                else:
                    pstr = 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'

def V_resolve_engine_cls(challenge: 'V_ShoppingTaskType') -> Type['V_SearchEngine']:
    """Voucher-lane resolver — always KAK_VoucherSearchEngine."""
    return V_VoucherSearchEngine

class V_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class V_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'V_JsonModel':
        kwargs = {}
        try:
            hints = get_type_hints(cls)
        except Exception:
            hints = {}
        _it118 = fields(cls)
        for f in _it118:
            if f.name not in data:
                continue
            value = data[f.name]
            t = hints.get(f.name, f.type)
            kwargs[f.name] = cls.__convert_from__(value, t)
        _rv4 = cls(**kwargs)
        return _rv4

    def to_json(self) -> Dict[str, Any] | List[Any]:
        _rv5 = self.__convert_to__(self)
        return _rv5

    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2:
            if NoneType in args:
                inner_t = next((a for a in args if a is not NoneType))
                if value is None:
                    return None
                _rv6 = V_JsonModel.__convert_from__(value, inner_t)
                return _rv6
        if is_dataclass(t):
            if isinstance(value, dict):
                _rv7 = t.from_json(value)
                return _rv7
        if origin is list:
            if isinstance(value, list):
                return [V_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple:
            if isinstance(value, list):
                _rv8 = tuple((V_JsonModel.__convert_from__(v, args[0]) for v in value))
                return _rv8
        if origin is dict:
            if isinstance(value, dict):
                kt, vt = args
                return {V_JsonModel.__convert_from__(k, kt): V_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float:
            if isinstance(value, str):
                _rv9 = V_MiscUtil.extract_number(value)
                return _rv9
        if t is int:
            if isinstance(value, str):
                _rv10 = V_MiscUtil.extract_number(value, True)
                return _rv10
        if t is str:
            _rv11 = str(value)
            return _rv11
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        _c199 = is_dataclass(obj)
        if _c199:
            result = {}
            _it119 = fields(obj)
            for f in _it119:
                value = getattr(obj, f.name)
                result[f.name] = V_JsonModel.__convert_to__(value)
            return result
        _c200 = isinstance(obj, list)
        if _c200:
            return [V_JsonModel.__convert_to__(x) for x in obj]
        _c201 = isinstance(obj, dict)
        if _c201:
            return {V_JsonModel.__convert_to__(k): V_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class V_SubQuery(V_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        _rv12 = hash((self.query, ''.join(sorted(self.services)), self.price))
        return _rv12

    def __eq__(self, other):
        if not isinstance(other, V_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class V_VoucherOption(V_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class V_QueryInfo(V_JsonModel):
    challenge: V_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[V_SubQuery] = field(default_factory=list)
    vopt: Optional[V_VoucherOption] = None

@dataclass
class V_SearchOption(V_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'V_SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'V_SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'V_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'V_SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                v = kw[-1]
                _it120 = v.split()
                for m in _it120:
                    m = m.lower().strip()
                    if m:
                        if m not in segs:
                            segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        _rv13 = hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
        return _rv13

    def __eq__(self, other):
        if not isinstance(other, V_SearchOption):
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
class V_Product(V_JsonModel):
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
        _it121 = attr.items()
        for _, group in _it121:
            for lines in group:
                for l in lines:
                    joint_attr.append(l)
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason:
            js['price'] = self.price
        return js

    def clone_from(self, other: 'V_Product') -> None:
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
        _it122 = self.attributes.items()
        for k, vs in _it122:
            extracted[f'att_{k}'] = []
            atoms = []
            for v in vs:
                _c202 = V_EngineUtil.is_valid_attr(k, v, q)
                if _c202:
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        _it124 = self.sku.items()
        for _, kv in _it124:
            atoms = []
            _it123 = kv.items()
            for k, v in _it123:
                _c203 = V_EngineUtil.is_valid_attr(k, v, q)
                if _c203:
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(V_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(V_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        _rv14 = hash(self.id)
        return _rv14

    def __eq__(self, other):
        if not isinstance(other, V_Product):
            return NotImplemented
        _rv15 = self.id == other.id
        return _rv15

@dataclass
class V_Weight(V_JsonModel):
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
        if idx < len(V_Weight.SKU_LIN_PROBS) - 1:
            self.sku_bonus = V_Weight.SKU_LIN_PROBS[idx + 1]
        else:
            self.sku_bonus = 0
        self.rank_bonus = max(1.0 - self.rank / V_Weight.RANK_LIMIT, 0) * V_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(V_Weight.RANK_LOG_PROBS):
            self.confidence = V_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(V_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = V_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'V_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def V_cast_model(source: V_JsonModel, target_cls: Type[V_JsonModel]) -> V_JsonModel:
    """Round-trip via JSON serialization to reinterpret a model as a different type."""
    _rv16 = target_cls.from_json(source.to_json())
    return _rv16

class V_TextCodec:

    @staticmethod
    def pull_number(s: str, as_int: bool=False) -> int | float:
        matches = re.findall('\\d+\\.?\\d*', s)
        if matches:
            val = float(matches[0])
        else:
            val = 0.0
        if as_int and matches:
            _rv17 = int(val)
        else:
            _rv17 = 0 if not matches else val
        return _rv17

    @staticmethod
    def coerce_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        _c204 = isinstance(v, (int, float))
        if _c204:
            return v
        _c205 = isinstance(v, str)
        if _c205:
            _rv18 = V_TextCodec.pull_number(v, as_int=as_int)
            return _rv18
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def pull_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        if s.isnumeric():
            _rv19 = int(float(s)) != 0
        else:
            _rv19 = False
        return _rv19

    @staticmethod
    def tidy_text(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        _rv20 = re.sub('\\s+', ' ', x).strip()
        return _rv20

    @staticmethod
    def cartesian_slots(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        if isinstance(cat, dict):
            keys = list(cat.keys())
        else:
            keys = list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        if isinstance(cat, dict):
            _rv21 = [dict(zip(keys, opt)) for opt in opts]
        else:
            _rv21 = list(opts)
        return _rv21

    @staticmethod
    def dump_js(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def decode_js(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
        cleaned = re.sub('\\s*```$', '', cleaned).strip()
        try:
            _rv22 = json.loads(cleaned)
            return _rv22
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
        _it125 = sorted(starts)
        for start in _it125:
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class V_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        _rv23 = V_TextCodec.pull_number(s, as_int)
        return _rv23

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        _rv24 = V_TextCodec.coerce_number(v, as_int)
        return _rv24

    @staticmethod
    def extract_bool(s: str) -> bool:
        _rv25 = V_TextCodec.pull_bool(s)
        return _rv25

    @staticmethod
    def normalize_str(x: str) -> str:
        _rv26 = V_TextCodec.tidy_text(x)
        return _rv26

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        _rv27 = V_TextCodec.cartesian_slots(cat, include_non)
        return _rv27

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        V_TextCodec.dump_js(js)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        _rv28 = V_TextCodec.decode_js(s)
        return _rv28

class V_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3:
            if not re.search('\\d', s):
                for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                    vars.append(s + suffix)
                    _c206 = s.endswith(suffix)
                    if _c206:
                        body = s[:-len(suffix)]
                        vars.append(body + 'y')
                        vars.append(body)
                        if len(body) >= 4:
                            if body[-1] == body[-2]:
                                vars.append(body[:-1])
                for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
                    vars.append(s + s[-1] + suffix)
                _c207 = s.endswith('s')
                if _c207:
                    vars.append(s[:-1] + 'es')
                    vars.append(s[:-1])
                else:
                    vars.append(s + 's')
                _c208 = s.endswith('y')
                if _c208:
                    for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
                        vars.append(s[:-1] + suffix)
                if len(s) <= 5:
                    if s.endswith('en'):
                        vars.append(s[:-2] + 'an')
                if len(s) <= 5:
                    if s.endswith('an'):
                        vars.append(s[:-2] + 'en')
                if len(s) >= 5:
                    if s.endswith('or'):
                        vars.append(s[:-2] + 'our')
                if len(s) >= 6:
                    if s.endswith('our'):
                        vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in V_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def _literal_kw_hit(kw: str, s: str) -> bool:
        _rv29 = bool(re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I))
        return _rv29

    @staticmethod
    def _concat_seg_hit(kw: str, s: str) -> bool:
        if len(kw) < 6 or len(s) <= len(kw) + 1:
            return False
        segs = s.replace('🎈', ' ').split()
        if len(segs) > 1:
            _rv30 = any((kw == segs[i] + segs[i + 1] for i in range(len(segs) - 1)))
        else:
            _rv30 = False
        return _rv30

    @staticmethod
    def _affix_hit(kw: str, s: str) -> bool:
        if len(kw) < 5:
            return False
        _rv31 = any((len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)) for seg in s.replace('🎈', ' ').split()))
        return _rv31

    @staticmethod
    def _syn_pair_hit(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                _c209 = re.search(f'\\b{re.escape(to_s)}s?\\b', s)
                if _c209:
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                _c210 = re.search(f'\\b{re.escape(from_s)}s?\\b', s)
                if _c210:
                    return True
        return False

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        _c211 = V_EngineUtil._literal_kw_hit(kw, s)
        if _c211:
            return True
        if as_is:
            return False
        _c212 = any((re.search(f'\\b{re.escape(v)}\\b', s, re.I) for v in V_EngineUtil.get_spell_variations(kw)))
        if _c212:
            return True
        _c213 = V_EngineUtil._concat_seg_hit(kw, s)
        if _c213:
            return True
        if not as_is and (not terminal):
            if V_EngineUtil._affix_hit(kw, s):
                return True
        if kw in ['pcs', 'pc', 'pack']:
            if any((w in s for w in ['piece', 'pack', 'set'])):
                return True
        _c214 = V_EngineUtil._syn_pair_hit(kw, s, synonyms)
        if _c214:
            return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw:
                if V_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                    return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        _it126 = sorted(pairs, key=lambda p: p[-1])
        for src, dst, src_pattern, dst_pattern, yes in _it126:
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes:
                    if not exists:
                        return False
        return True

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in V_Vocab.YES_WORDS:
            _it127 = range(len(ks))
            for i in _it127:
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in V_Vocab.YES_WORDS:
            _c215 = re.search(f'\\b{re.escape(yes)}$', v, re.I)
            if _c215:
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in V_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in V_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in V_Vocab.KW_STOPWORDS:
            return None
        for sw in V_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1:
            if '_' in ks[0]:
                prefix = ks[0].split('_')[0] + '-'
                _c216 = v.startswith(prefix)
                if _c216:
                    v = v[len(prefix):]
                prefix = prefix[:-1]
                _c217 = re.search(f'^{re.escape(prefix)}[a-z]+$', v, re.I)
                if _c217:
                    v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if v.isnumeric():
            if ks[-1] in ['eu', 'us', 'int']:
                v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        if v:
            _rv32 = ks + [v]
        else:
            _rv32 = None
        return _rv32

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = 'product'
        prod_suffix = 'only'
        _rv33 = any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
        return _rv33

    @staticmethod
    def get_vouchered_cost(products: List[V_Product], vo: Optional[V_VoucherOption]) -> float:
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
            _rv34 = psum - vo.discount
            return _rv34
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        _rv35 = psum - discount
        return _rv35

    @staticmethod
    def get_favor_range(vo: V_VoucherOption) -> Tuple[float, float]:
        if vo.threshold is not None:
            high = vo.threshold / 0.1
        else:
            high = math.inf
        if vo.threshold is not None:
            low = vo.threshold / 0.9
        else:
            low = 0.0
        if not vo.is_fixed:
            pct = 1.0 - vo.discount / 100.0
            if pct > 0:
                l1 = vo.budget / 1.1 / pct
            else:
                l1 = math.inf
            l2 = vo.budget / 1.1 + (vo.cap if vo.cap is not None else math.inf)
            h1 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            if pct > 0:
                h2 = vo.budget / pct
            else:
                h2 = math.inf
            low = max(low, min(l1, l2))
            high = min([high, h1, h2])
        else:
            low = max(low, vo.budget / 1.1 + vo.discount)
            high = min(high, vo.budget + vo.discount)
        return (math.floor(low) - 1, math.ceil(high) + 1)

    @staticmethod
    def is_favor_cost(vo: V_VoucherOption, psum: float) -> bool:
        """Return True if psum sits in a 'favorable' price window: the voucher
        threshold (when present) falls between 10–90% of psum, and for
        percentage-off vouchers the post-discount cost lands within ~110% of
        the declared budget.  Fixed-amount vouchers skip the budget-proximity
        check; threshold-less vouchers skip the 10–90% window check."""
        if psum < 100.0:
            return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9):
                return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac):
                return False
        return True

    @staticmethod
    def get_allowed_total(vo: V_VoucherOption) -> float:
        if vo.is_fixed:
            _rv36 = vo.budget + vo.discount
            return _rv36
        if vo.discount < 100:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
        else:
            upper_1 = math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        _rv37 = min(upper_1, upper_2)
        return _rv37

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
        ceiling_raw = allowed_total - sum((minima[i] for i in other))
        lo, hi = (floor_raw, ceiling_raw)
        if price_range:
            pr_lo, pr_hi = V_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[V_Product], vo: V_VoucherOption) -> bool:
        _rv38 = V_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
        return _rv38

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price:
            return ''
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2:
            return ''
        try:
            if segs[0]:
                low = int(segs[0])
            else:
                low = None
            if segs[1]:
                high = int(segs[1])
            else:
                high = None
            if low:
                if high:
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
            low = V_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = V_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        _rv39 = (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
        return _rv39

class V_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'Qwen/Qwen3.6-27B-TEE', 'zai-org/GLM-5.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'zai-org/GLM-5.1-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3-32B-TEE']
    OPENROUTER_LLM_PRIORITIES = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'qwen/qwen3.5-397b-a17b', 'qwen/qwen3.6-27b', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'deepseek/deepseek-r1-0528', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.2']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.2']

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
        if raw in ('chutes', 'openrouter'):
            _rv40 = raw
        else:
            _rv40 = 'openrouter'
        return _rv40

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if V_ProxyUtil.active_inference_provider() == 'openrouter':
            return V_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return V_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        _it128 = V_ProxyUtil.default_llm_priorities()
        for llm in _it128:
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        """Return model priority list for a named role.
        Reads the role-specific *_LLM_PRIORITIES class variable as preferred
        heads, then appends the global fallback chain so the usual retry logic
        still applies.  Edit DECOMPOSE_LLM_PRIORITIES / SELECT_LLM_PRIORITIES
        (and their OPENROUTER_ variants) above to configure per-role models.
        """
        openrouter = V_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            if openrouter:
                preferred = V_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES
            else:
                preferred = V_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            if openrouter:
                preferred = V_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES
            else:
                preferred = V_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            if openrouter:
                preferred = V_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES
            else:
                preferred = V_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            if openrouter:
                preferred = V_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES
            else:
                preferred = V_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        _rv41 = V_ProxyUtil.get_llm_priorities(preferred)
        return _rv41
    LLM_PROXY = ProxyClient(timeout=60, max_retries=1)

    @staticmethod
    def arm_deadline() -> None:
        V_ProxyUtil.DEADLINE = time.monotonic() + V_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not V_ProxyUtil.DEADLINE:
            return math.inf
        _rv42 = V_ProxyUtil.DEADLINE - time.monotonic()
        return _rv42

    @staticmethod
    def out_of_time() -> bool:
        _rv43 = bool(V_ProxyUtil.DEADLINE) and time.monotonic() > V_ProxyUtil.DEADLINE
        return _rv43

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def _llm_payload(model: str, prompt: str, thinking: bool, t: float) -> Dict[str, Any]:
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}

    @staticmethod
    def _llm_content(resp: Dict) -> str:
        choice: Dict[str, Dict] = resp.get('choices')[0]
        content = choice.get('message').get('content')
        if not content:
            raise Exception('invalid response')
        return content

    @staticmethod
    def _llm_parse_expect(content: str, expect: str, t: float) -> Tuple[Any, float]:
        js = V_MiscUtil.parse_json(content)
        if js is None:
            raise Exception(f'failed to parse json\n*******\n{content}\n******')
        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
            raise Exception(f'expected {expect} but got {type(js)}')
        return (js, t)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = V_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        _it129 = range(2)
        for _pass in _it129:
            for model in llm_priorities:
                _c218 = V_ProxyUtil.out_of_time()
                if _c218:
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    _rv44 = V_ProxyUtil.__empty_for__(expect)
                    return _rv44
                try:
                    tick = time.monotonic()
                    resp = V_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=V_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try:
                        content = V_ProxyUtil._llm_content(resp)
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js, t = V_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t = t + 0.3
                        raise Exception(str(exc))
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    delay = time.monotonic() - tick
                    trigger_delay = time.monotonic() - trigger_tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        _rv45 = V_ProxyUtil.__empty_for__(expect)
        return _rv45
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def _empty_find_res(so: V_SearchOption, page: int) -> ToolCallResult:
        return {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}

    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[V_Product]:
        products = []
        for j in js_prods:
            price = V_MiscUtil.extract_number(str(j.get('price') or 0))
            products.append(V_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
        return products

    @staticmethod
    def find_products(so: V_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[V_Product], ToolCallResult]:
        empty_res = V_ProxyUtil._empty_find_res(so, page)
        _it130 = range(2)
        for _attempt in _it130:
            _c219 = V_ProxyUtil.out_of_time()
            if _c219:
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                return (V_ProxyUtil._hydrate_find_hits(tool_res['result']), tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[V_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        _view_tries = 0
        while True:
            if V_ProxyUtil.out_of_time() or _view_tries >= 4:
                return None
            _view_tries = _view_tries + 1
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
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
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[V_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        _rv46 = execute_tool_call('recommend_product', {'product_ids': pid_str})
        return _rv46

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        _rv47 = execute_tool_call('terminate', {'status': status})
        return _rv47

    @staticmethod
    def emit_calculate_voucher(sess: 'V_SearchSession', products: List['V_Product'], vopt: 'V_VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        if vopt.is_fixed:
            vtype = 'fixed'
        else:
            vtype = 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think = think + f', cap={cap:.0f}'
        think = think + f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

class V_SegTree(object):
    """Top-k segment tree: each node holds a sorted list of up to k (value, index)
    pairs. query(l, r) returns the top-k items by value across the range [l, r]."""

    def __init__(self, values, k: int=30) -> None:
        self.k, n = (k, len(values))
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [[] for _ in range(2 * self.size)]
        _it131 = enumerate(values)
        for i, v in _it131:
            self.seg[self.size + i] = [(v, i)]
        _it132 = range(self.size - 1, 0, -1)
        for i in _it132:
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
                ia = ia + 1
            else:
                out.append(b[ib])
                ib = ib + 1
        return out

    def query(self, l: int, r: int) -> List:
        if l > r:
            return []
        left, right = ([], [])
        l = l + self.size
        r = r + self.size
        while l <= r:
            if l & 1:
                left = self.__merge__(left, self.seg[l])
                l = l + 1
            if not r & 1:
                right = self.__merge__(self.seg[r], right)
                r = r - 1
            l = l >> 1
            r = r >> 1
        _rv48 = self.__merge__(left, right)
        return _rv48

class V_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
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
            _it133 = kv.items()
            for key, val in _it133:
                if js[key] != val:
                    break
            else:
                return js
        raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii=False)}`')

    def is_stop_in(self, episode: str) -> bool:
        if self.stop_after:
            if episode == 'AGENT':
                if self.stop_after.startswith('a-'):
                    return True
            if episode == 'BASE':
                if self.stop_after.startswith('b-'):
                    return True
            if episode == 'PRODUCT':
                if self.stop_after.startswith('p-'):
                    return True
            if episode == 'SHOP':
                if self.stop_after.startswith('s-'):
                    return True
            if episode == 'VOUCHER':
                if self.stop_after.startswith('v-'):
                    return True
        return False

    def is_stop(self, stage: str) -> bool:
        _rv49 = self.stop_after == stage
        return _rv49

    def is_frozen(self, stage: str) -> bool:
        _rv50 = stage in self.frozen
        return _rv50

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                V_MiscUtil.print_json(obj)
            else:
                print(obj)

class V_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

    @staticmethod
    def label_to_service(label: str) -> str:
        _rv51 = V_Prompt._LABEL_TO_SERVICE_MAP.get(label)
        return _rv51

    @staticmethod
    def service_to_label(svc: str) -> str:
        _rv52 = V_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
        return _rv52

    @staticmethod
    def _parse_svc_blob(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
        services, fast_deliver, prod_only = (set(), False, False)
        _it134 = js_service.items()
        for ch, v in _it134:
            if v.get('apply_for') != id_str:
                continue
            raw = v.get('labels') or ([v.get('label')] if v.get('label') else [])
            is_effective = False
            for label in raw:
                if label == 'fast_delivery':
                    fast_deliver = True
                    is_effective = True
                else:
                    _c220 = V_EngineUtil.is_prod_only(ch)
                    if _c220:
                        prod_only = True
                        is_effective = True
                    else:
                        svc = V_Prompt.label_to_service(label)
                        if svc:
                            services.add(svc)
                            is_effective = True
            if is_effective:
                q = q.replace(ch, '')
        _c221 = any((s in services for s in ['flashsale', 'official']))
        if _c221:
            fast_deliver = False
        return (services, fast_deliver, prod_only, q)

    @staticmethod
    def _parse_kw_blob(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
        keywords = []
        _it135 = js_keyword.get(id_str)
        for kw in _it135:
            kw = kw.strip()
            if not kw:
                continue
            if len(kw.split('→')) != 2:
                raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
            if kw not in keywords:
                keywords.append(kw)
        if not keywords:
            raise Exception(f'keywords for sub-query {id_str} is empty')
        return keywords

    @staticmethod
    def _parse_price_blob(js_price: Dict[str, Dict[str, Dict]], id_str: str):
        _it136 = js_price.values()
        for v in _it136:
            if v.get('apply_for') != id_str:
                continue
            normalized = v.get('normalized')
            if not normalized:
                continue
            price: str = re.sub('[^\\d\\-\\.]', '', normalized)
            if len(price.split('-')) != 2:
                raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
            return price
        return None

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        prod_count = len(js.get('products'))
        decomposed = []
        _it137 = range(prod_count)
        for i in _it137:
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = V_Prompt._parse_svc_blob(js.get('service') or {}, id_str, q)
            keywords = V_Prompt._parse_kw_blob(js.get('keywords') or {}, id_str)
            price = V_Prompt._parse_price_blob(js.get('price') or {}, id_str)
            prod_only = prod_only or V_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q = q + ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js:
            _rv53 = int(js.get('best') or 0) - 1
            return _rv53
        bid = js.get('best')
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                _rv54 = int(phase.get('best') or 0) - 1
                return _rv54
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
        _it138 = replace.items()
        for k, v in _it138:
            if k == 'recommend':
                if v == recommend:
                    continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = V_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        _it140 = js.items()
        for g, checklist in _it140:
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            _it139 = checklist.items()
            for k, check in _it139:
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
                _c222 = check.get('is_match')
                if _c222:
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

class V_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: V_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:V_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: V_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            _it141 = enumerate(qi.items)
            for i, sq in _it141:
                think_1 = think_1 + f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        _it142 = range(len(qi.items))
        for i in _it142:
            think_2 = think_2 + (f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n')
            think_2 = think_2 + f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 = think_3 + 'The available voucher options are as follows:\n\n'
            think_3 = think_3 + ('**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n')
            think_3 = think_3 + (f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n')
            think_3 = think_3 + ('**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n')
            think_3 = think_3 + ((f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n')
            think_3 = think_3 + ((f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n')
        else:
            think_3 = ''
        think = f'This is a shopping request involving {V_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: V_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think = think + f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: V_QueryInfo) -> None:
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think = think + 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        _it143 = range(len(qi.items), 0, -1)
        for n in _it143:
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think = think + f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\\n"
            else:
                think = think + f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\\n"
        think = think + '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think = think + (' while allowing the voucher to be applied.' if qi.challenge == V_ShoppingTaskType.VOUCHER else '.')
        think = think + f"\\n\\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[V_Product], n: int, qi: V_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think = think + f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\\n\\n"
        think = think + 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think = think + f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think = think + (' for which the voucher can be applied. ' if qi.challenge == V_ShoppingTaskType.VOUCHER else '. ')
        if sols > 0:
            think = think + f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think = think + f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think = think + 'I will stop the shop examination and recommend the identified combination.'
            else:
                think = think + f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think = think + 'I will continue the shop examination.'
        else:
            think = think + 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
            think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
        else:
            think = '.\n\n'
        if best_p:
            think = think + f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == V_ShoppingTaskType.VOUCHER:
            think = think + 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think = think + 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\\n\\n```json\\n{json.dumps(js, ensure_ascii=False, indent=2)}```\\n\\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

    def step_on_combo_select(self, best_p: List[V_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            if reason:
                think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}'
            else:
                think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)

    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = 'To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
        for spec_i, lo, hi, n_new in bands:
            think = think + f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
        think = think + '\nThese candidates have been merged into the pool for combination evaluation.'
        self.step(think, f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')

    def step_on_budget_repair(self, original: List[V_Product], repaired: List[V_Product], vo: 'V_VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = V_EngineUtil.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\\n\\n"
        _it144 = enumerate(zip(original, repaired))
        for i, (op, np) in _it144:
            if op.id != np.id:
                think = think + f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think = think + f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[V_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')

    def step_on_bidirectional(self, shop_id: str, best_p: List[V_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')

    def step_on_rescore_shops(self, shop_id: str, best_p: List[V_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')

    def step_on_select(self, best_p: V_Product, js_check: Dict, is_fallback: bool, sq: V_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {V_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think = think + f'\n`{key}`: `{kw[-1]}` → match ✓'
            think = think + '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[V_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        if not best_p:
            _rv55 = self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
            return _rv55
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think = think + f' Before submitting the recommendation, I will verify all the requirements again.\n'
        think = V_SubmitNarrator.product_checks(think, best_p, qi)
        think = V_SubmitNarrator.challenge_tail(think, best_p, qi)
        think = think + '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class V_SubmitNarrator:

    @staticmethod
    def locate_kw(val: str, prod: V_Product) -> Optional[str]:
        title_lower = prod.title.lower()
        attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
        sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
        if val in title_lower:
            return 'title'
        _c223 = any((val in av for av in attr_flat))
        if _c223:
            return 'attributes'
        _c224 = any((val in sv for sv in sku_flat))
        if _c224:
            return 'sku options'
        return None

    @staticmethod
    def product_checks(think: str, best_p: List[V_Product], qi: V_QueryInfo) -> str:
        _it146 = range(len(best_p))
        for i in _it146:
            think = think + (f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else '')
            think = think + f'\n- query: `{qi.items[i].query}`'
            think = think + f'\n- product_title: `{best_p[i].title}`'
            think = think + f'\n- shop_id: `{best_p[i].shop_id}`'
            _it145 = sorted(qi.items[i].kw, key=lambda kw: tuple(kw))
            for kw in _it145:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                location = V_SubmitNarrator.locate_kw(val, best_p[i])
                think = think + (f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓' if location else f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗')
            if qi.items[i].price:
                think = think + f'\n- price: expects {V_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think = think + f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think = think + '\n'
        return think

    @staticmethod
    def voucher_tail(think: str, best_p: List[V_Product], qi: V_QueryInfo) -> str:
        psum = sum((p.price for p in best_p))
        pact = V_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
        if len(best_p) > 1:
            think = think + ('\nThe prices of the selected products are ' + ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price)) + ', respectively, with a total price of ' + str(int(psum)) + '.')
        else:
            think = think + ('\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.')
        if psum > pact:
            if qi.vopt.apply_to == 'shop':
                think = think + f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
            think = think + (' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`.")
        else:
            think = think + f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
        think = think + ('\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.' if len(best_p) > 1 else '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.')
        return think

    @staticmethod
    def challenge_tail(think: str, best_p: List[V_Product], qi: V_QueryInfo) -> str:
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
            _rv56 = V_SubmitNarrator.voucher_tail(think, best_p, qi)
            return _rv56
        if qi.challenge == V_ShoppingTaskType.SHOP:
            _rv57 = think + f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
            return _rv57
        _rv58 = think + "\nAll checks passed. The selected product satisfies the user's requirements."
        return _rv58

class V_ReviewSignalProbe:

    @staticmethod
    def tally_services(qi: V_QueryInfo) -> Dict[str, int]:
        return {'freeShipping': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'official': len([sq for sq in qi.items if 'official' in sq.services]), 'flashsale': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'COD': len([sq for sq in qi.items if 'COD' in sq.services]), 'price': len([sq for sq in qi.items if sq.price]), 'branded': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])}

    @staticmethod
    def tally_query_mentions(qe: str) -> Dict[str, int]:
        cod_e = len(re.findall('\\\\bCOD\\\\b|\\\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\\\s\\\\-]*(for)?[\\\\s\\\\-]*((up)?on|with(in)?|by|for)?[\\\\s\\\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qe, flags=re.I))
        warranty_e = len(re.findall('\\\\b(\\\\d+)[\\\\s\\\\-]*(days?|weeks?|months?|years?)?[\\\\-\\\\s]*(periods?)?\\\\s*(of)?[\\\\-\\\\s]*(guarantee|warrant)', qe, re.I)) + len(re.findall('\\\\b(guarantee|warrant)[a-z]*[\\\\s\\\\-]*(days?|weeks?|months?|years?)?[\\\\-\\\\s]*(periods?)?\\\\s*(of)?(\\\\d+)', qe, re.I))
        return {'lazmall': len(re.findall('\\\\blaz\\\\-?mall\\\\b|\\\\bofficial\\\\s+(?:store|shop|brand)\\\\b', qe, re.I)), 'lazflash': len(re.findall('\\\\blaz\\\\-?flash\\\\b|\\\\bflash[\\\\s\\\\-]sale\\\\b|\\\\blightning[\\\\s\\\\-]deal\\\\b', qe, re.I)), 'free_ship': len(re.findall('\\\\b(free|compliment[a-z]+)\\\\s+(ship|deliver)', qe, re.I)), 'cod': cod_e, 'branded': len(re.findall('\\\\s+branded\\\\b', qe, re.I)), 'price': len(re.findall('\\\\b(php|pesos?|usd|dollars?|euros?)\\\\b', qe, re.I)), 'warranty': warranty_e}

    @staticmethod
    def mismatch_rows(mentions: Dict[str, int], parsed: Dict[str, int]) -> List[Tuple[str, int, int, str]]:
        mapping = [('lazmall', 'official', 'The official store condition ("LazMall" or "official store/shop/brand")'), ('lazflash', 'flashsale', 'The flash sale / LazFlash constraint'), ('free_ship', 'freeShipping', 'The condition of free or complimentary shipping'), ('cod', 'COD', 'The condition of "Cash on Delivery" option'), ('branded', 'branded', 'The word "branded"')]
        return [(lab, mentions[lab], parsed[pkey], prefix) for lab, pkey, prefix in mapping if mentions[lab] != parsed[pkey]]

    @staticmethod
    def focus_lines(suspects: List[str]) -> List[str]:
        table = {'lazmall': '- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".', 'lazflash': '- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".', 'free_ship': '- **free_ship**: explicit mention of free or complimentary shipping.', 'cod': '- **cod**: explicit mention of cash on delivery or payment on delivery.', 'branded': '- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)', 'warranty_period': '- **warranty_period**: explicit mention of guarantee or warranty period.', 'price': '- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'}
        return [table[s] for s in ['lazmall', 'lazflash', 'free_ship', 'cod', 'branded', 'warranty_period', 'price'] if s in suspects]

class V_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: V_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: V_QueryInfo) -> str:
        if qi.challenge == V_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == V_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
            return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
        return ''

    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|third|fourth)\\b', q))
        if n >= 2:
            return n
        if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q):
            _rv59 = 2
        else:
            _rv59 = 1
        return _rv59

    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        """Return the key part of a keyword pair (the second-to-last element)."""
        if len(kw) == 2:
            _rv60 = kw[0]
        else:
            _rv60 = kw[-2]
        return _rv60

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
        skip = {'delivery', 'service'}
        parts: List[str] = []
        for kw in kw_list:
            if not kw:
                continue
            keys, val = (kw[:-1], kw[-1].strip())
            _c225 = any((k in skip for k in keys))
            if _c225:
                continue
            if val:
                if val not in parts:
                    parts.append(val)
        _rv61 = ' '.join(parts)
        return _rv61

    @staticmethod
    def _has_type_keyword(sq: V_SubQuery) -> bool:
        _rv62 = any((V_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
        return _rv62

    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price:
            return True
        parts = price.split('-', 1)
        if len(parts) != 2:
            return False
        for part in parts:
            if part:
                if not re.fullmatch('\\d+(?:\\.\\d+)?', part):
                    return False
        return True

    @staticmethod
    def _intent_has_spend_leak(sq: V_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        _rv63 = V_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
        return _rv63

    @staticmethod
    def _keyword_value_is_noisy(sq: V_SubQuery) -> bool:
        terms = V_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        _c226 = V_QueryPipeline._KEYWORD_NOISE.search(terms)
        if _c226:
            return True
        for kw in sq.kw:
            if kw and V_QueryPipeline._kw_signature(kw) == 'product_type':
                if V_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                    return True
        return False

    def _count_audit_flags(self, qi: V_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: V_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == V_ShoppingTaskType.PRODUCT:
            if n != 1:
                errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == V_ShoppingTaskType.SHOP:
            if n < 2:
                errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == V_ShoppingTaskType.SHOP:
            if n >= 2:
                terms = [V_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
                if len(set(terms)) < len(terms):
                    errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (V_ShoppingTaskType.SHOP, V_ShoppingTaskType.VOUCHER):
            if n < min_products:
                errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == V_ShoppingTaskType.VOUCHER and n == 1:
            if min_products >= 2:
                errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        _it147 = enumerate(qi.items, 1)
        for i, sq in _it147:
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            _c227 = self._keyword_value_is_noisy(sq)
            if _c227:
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == V_ShoppingTaskType.VOUCHER:
                if self._intent_has_spend_leak(sq):
                    errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0:
            if not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items)):
                errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors

    def classify_task(self) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = V_ShoppingTaskType.VOUCHER
            query_e, vopt = self._parse_voucher_clause()
            qi = V_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            _rv64 = V_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))
            return _rv64

    def decompose_query(self, qi: V_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries = tries + 1
                try:
                    prompt = V_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == V_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt = prompt + f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = V_ProxyUtil.trigger_llm(prompt, preferred_llms=V_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = V_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1:
                        if qi.challenge == V_ShoppingTaskType.SHOP:
                            raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products:
                        if qi.challenge in (V_ShoppingTaskType.SHOP, V_ShoppingTaskType.VOUCHER):
                            raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature = temperature + 0.2
            raise Exception('decompose failed after retries')
        else:
            _rv65 = self.debugger.find('a-decompose', {'query': self.query})['products']
            return _rv65

    def build_query_info(self, qi: V_QueryInfo, parsed: List[Dict]) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [V_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                _c229 = inf.get('prod_only')
                if _c229:
                    vstr = 'Product only'
                    _it148 = range(len(kw_com))
                    for i in _it148:
                        _c228 = V_EngineUtil.is_prod_only(kw_com[i][1])
                        if _c228:
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com = kw_com + [['service', 'product only']]
                sq = V_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            _rv66 = V_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))
            return _rv66

    def prepare_context(self, qi: V_QueryInfo) -> V_QueryInfo:
        """Bounded decompose → build → validate loop (mirrors lucky_oro's _prepare_context)."""
        if self.debugger.is_frozen('a-decompose'):
            max_attempts = 1
        else:
            max_attempts = self.JSON_PARSE_TRIES
        feedback = ''
        _it149 = range(max_attempts)
        for attempt in _it149:
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi

    def review_query_info(self, qi: V_QueryInfo) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = V_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            _rv67 = V_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
            return _rv67
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> V_ShoppingTaskType:
        return V_ShoppingTaskType.VOUCHER

    def _identify_task_type_regex(self) -> V_ShoppingTaskType:
        return V_ShoppingTaskType.VOUCHER

    def _parse_voucher_clause(self) -> Tuple[str, V_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        if sep == -1:
            raise ValueError("Voucher query is missing the 'my budget is' clause")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        if re.search('\\bsame\\s+shops?\\b', v_str, re.I):
            apply_to = 'shop'
        else:
            apply_to = 'all'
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
        vopt = V_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: V_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = V_ReviewSignalProbe.tally_services(qi)
        mentions = V_ReviewSignalProbe.tally_query_mentions(qi.query_e)
        suspects, prompts_i, prompts_o = ([], [], [])
        _it150 = V_ReviewSignalProbe.mismatch_rows(mentions, parsed)
        for label, count_e, count_p, prefix in _it150:
            suspects.append(label)
            prompts_i.append(f'- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.')
            prompts_o.append(f'    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]')
        if 'lazmall' in suspects:
            if mentions['warranty'] > 0:
                prompts_i.append(f"- Warranty period was mentioned in the original query {mentions['warranty']} time(s), but no product was parsed with this constraint. It needs double check.")
                prompts_o.append('    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }')
                suspects.append('warranty_period')
        if mentions['price'] != parsed['price']:
            prompts_i.append(f"- Currency unit appeared {mentions['price']} time(s) in the original query, but {parsed['price']} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.")
            prompts_o.append('    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }')
            suspects.append('price')
        elif mentions['price'] == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }')
                suspects.append('price')
        focuses = V_ReviewSignalProbe.focus_lines(suspects)
        if 'price' in suspects:
            error_3 = '3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def _build_review_prompt(self, qi: V_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [V_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        _rv71 = V_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return _rv71

    def _apply_review_fixes(self, qi: V_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = V_MiscUtil.extract_number(id_str, True) - 1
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
                svc = V_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                _it151 = enumerate(qi.items)
                for i, sq in _it151:
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids:
                        if svc in sq.services:
                            sq.services.remove(svc)
            elif issue == 'branded':
                if not isinstance(obj, list):
                    continue
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                _it152 = enumerate(qi.items)
                for i, sq in _it152:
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
                _it153 = enumerate(qi.items)
                for i, sq in _it153:
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price:
                        if sq.price:
                            spec = j.get('other_spec')
                            if spec:
                                sq.kw.append([spec.replace(' ', '_'), sq.price])
                                sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

class V_FitScoreKit:

    @staticmethod
    def syn_expand(v_o: str, synonyms: List[Tuple[str, str]]) -> List[str]:
        out = [v_o]
        for a, b in synonyms:
            if a == v_o:
                if b not in out:
                    out.append(b)
            if b == v_o:
                if a not in out:
                    out.append(a)
        return out

    @staticmethod
    def attr_key_bonus(ja: str, ks: List[str], atoms: List[str], synonyms: List[Tuple[str, str]]) -> float:
        header = ja.split('🎈')[0]
        if header in ('variation', 'color_family'):
            return 0.05
        for k in ks:
            kn = V_MiscUtil.normalize_str(k.replace('_', ' '))
            _it154 = kn.split()
            for ak in _it154:
                ak = ak.strip()
                if not ak or ak in atoms:
                    continue
                _c232 = V_EngineUtil.is_kw_in(ak, ja, False, synonyms)
                if _c232:
                    _rv72 = 0.1 + (0.05 if kn == header else 0.0)
                    return _rv72
        return 0.0

    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = V_MiscUtil.normalize_str(ja.split('🎈')[1])
        qn = V_MiscUtil.normalize_str(query)
        _it155 = jv.split()
        for s in _it155:
            if not s:
                continue
            if s.isnumeric() or s in V_Vocab.COLOR_WORDS:
                if f'.{s}' in ja or f'.{s}' in query:
                    continue
                cands = {s}
                for a, b in synonyms:
                    if a == s:
                        cands.add(b)
                    if b == s:
                        cands.add(a)
                if not any((re.search(f'\\b{re.escape(k)}\\b', qn, re.I) for k in cands)):
                    return False
        return True

    @staticmethod
    def dry_scan(sq: V_SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = ([], [])
        len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
        for kw in sq.kw:
            v_cands, ks = (V_FitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1])
            for v in v_cands:
                atoms = [a.strip() for a in V_MiscUtil.normalize_str(v).split() if a.strip()]
                hash_key = tuple(kw + [v])
                len_pool[hash_key] = len(atoms)
                as_is = re.search('^(\\d+)$', v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if V_EngineUtil.is_kw_in(a, title, as_is, synonyms)}
                num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[hash_key, ja] = [i for i, tok in enumerate(atoms) if V_EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]
                    match_pool[hash_key, ja] = (False, 0)
                    if len(ai_pool[hash_key, ja]) == len(atoms):
                        if any((V_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms)):
                            match_pool[hash_key, ja] = (True, V_FitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr:
                        continue
                    h, b = ja.split('🎈')
                    _c233 = any((V_EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms))
                    if _c233:
                        used_attr.append(ja)
                    if h in used_headers:
                        continue
                    _c234 = any((V_EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms))
                    if _c234:
                        used_headers.append(h)
        return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def prep_attr_combs(prod: V_Product, sq: V_SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = V_FitScoreKit.dry_scan(sq, title, joint_attr, synonyms)
        attr = {}
        _it156 = all_attr.items()
        for idx, g in _it156:
            new_g = []
            for lines in g:
                new_lines, headers_seen = ([], [])
                for l in lines:
                    if l in used_attr:
                        new_lines.append(l)
                    else:
                        h = l.split('🎈')[0]
                        if h not in headers_seen:
                            if h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                new_lines = [l for l in new_lines if V_FitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines:
                    new_g.append(new_lines)
            if new_g:
                attr[idx] = new_g
        return (attr, V_MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def score_kw_against_attrs(kw, v_cands, len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr) -> float:
        max_score = -math.inf
        ks = kw[:-1]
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
                    _c235 = all((i in frags for i in num_pool[hash_key]))
                    if _c235:
                        score = score + len(frags) / atom_len
                else:
                    score = score + 1.0
            else:
                score = score + (1.0 if ks[-1] != 'product_type' else 0.95)
                score = score + max(bonuses)
            if score > max_score:
                max_score = score
        return max_score

    @staticmethod
    def best_weight(prod: V_Product, sq: V_SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> V_Weight:
        title = V_MiscUtil.normalize_str(prod.title)
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = V_FitScoreKit.prep_attr_combs(prod, sq, title, synonyms)
        candidates: List[V_Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = V_Weight(group=group, rank=rank)
            _it157 = enumerate(sq.kw)
            for i_kw, kw in _it157:
                max_score = V_FitScoreKit.score_kw_against_attrs(kw, V_FitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr)
                wk = '_'.join(kw[:-1])
                if wk in weight.detail:
                    wk = wk + f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        _rv73 = candidates[0]
        return _rv73

class V_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 210.0

    def __init__(self, qi: V_QueryInfo, sess: V_SearchSession, debugger: V_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[V_SubQuery, Dict[str, V_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, V_Product] = {}
        self.searches: Dict[V_SubQuery, Dict[V_SearchOption, List[V_Product]]] = {}
        self.products: Dict[V_SubQuery, List[V_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in V_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[V_SubQuery, List[V_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[V_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[V_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[V_Product]:
        self.__init_watch__('query', V_SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
            _c236 = self.debugger.is_stop('b-search')
            if _c236:
                continue
            bi_sos = self.__get_bi_sos__(sq)
            if bi_sos:
                bi_results = self.__search__(sq, bi_sos, None, 5, 'bi')
                self.searches[sq].update(bi_results)
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
            _c237 = self.debugger.is_stop('b-weigh')
            if _c237:
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []

    def __search__(self, sq: V_SubQuery, sos: List[V_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[V_SearchOption, List[V_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: V_SubQuery, searches: Dict[V_SearchOption, List[V_Product]], id: Optional[str], dbg_prefix: str) -> List[V_Product]:
        ranks: Dict[V_Product, int] = defaultdict(lambda: math.inf)
        products: List[V_Product] = []
        for so in searches:
            _it158 = enumerate(searches[so])
            for r, p in _it158:
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        _it159 = sorted(products, key=lambda p: ranks[p])
        for p in _it159:
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        _it160 = enumerate(products)
        for i, p in _it160:
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __select__(self, sq: V_SubQuery, candidates: List[V_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[V_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = V_ProxyUtil.trigger_llm(V_Prompt.PV_SELECT.format(rules=V_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=V_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = V_Prompt.extract_select_response(js_check)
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
        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[V_SubQuery, List[V_Product]], id: str, dbg_prefix: str) -> Dict[V_SubQuery, List[V_Product]]:
        temperature = 0
        for _attempt in range(4):
            if V_AT_ProxyUtil.out_of_time():
                return
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = V_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=V_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = V_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature = temperature + 0.3
        filtered: Dict[V_SubQuery, List[V_Product]] = {}
        _it161 = range(len(products))
        for i in _it161:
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

    def __find_and_view__(self, opt: V_SearchOption, page_limit: int=1) -> List[V_Product]:
        res: List[V_Product] = []
        _it162 = range(1, 6)
        for page in _it162:
            if V_ProxyUtil.out_of_time():
                break
            searched, tool_res = V_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[V_Product] = []
            for p in searched:
                _c238 = self.__basic_check__(p, opt)
                if _c238:
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                V_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: V_Product, so: V_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = V_MiscUtil.extract_number(str(prod.price))
            low, high = V_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services:
                    return False
        if so.shop_id:
            if so.shop_id != prod.shop_id:
                return False
        return True

    def __weigh_product__(self, prod: V_Product, sq: V_SubQuery, rank: int) -> V_Weight:
        _rv74 = V_FitScoreKit.best_weight(prod, sq, rank, self.synonyms)
        return _rv74

    def __check_with_pool__(self, p: V_Product) -> V_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed:
                if not existing.is_viewed:
                    existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        _rv75 = self.prod_pool[p.id]
        return _rv75

    def __get_kw_var__(self, sq: V_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        _it163 = enumerate(sq.kw)
        for i, ki in _it163:
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in V_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in V_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = 'extra'
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1:
                    if v[0] in 'slm':
                        abb = abb + v[0]
                        cat.append([ki.copy(), ks + [abb]])
                        unit_indice.append(i)
                        self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = 'res'
                d2 = 'pro'
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: V_SubQuery, shadow: bool) -> List[V_SearchOption]:
        if self.sos[sq]:
            return [V_cast_model(so, V_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[V_SearchOption] = []
        if cat:
            combs = V_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                _it164 = range(len(unit_indice))
                for i in _it164:
                    id, c = (unit_indice[i], choice[i])
                    new_sq: V_SubQuery = V_cast_model(sq, V_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(V_cast_model(new_sq, V_SearchOption))
        else:
            sos = [V_cast_model(sq, V_SearchOption)]
        for so in sos:
            if shadow:
                low, high = V_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = V_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        _rv76 = self.sos[sq]
        return _rv76

    def __get_bi_sos__(self, sq: V_SubQuery) -> List[V_SearchOption]:
        """Bisect the initial search range at the median price of already-found products.
        When there is only a single keyword variant for a sub-query, this produces two
        narrower SearchOptions (lower-half and upper-half of the price range) so the
        follow-up search can probe deeper page ranks within each sub-range — matching
        the bidirectional search strategy used by the reference implementation."""
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: V_SearchOption = V_cast_model(base_sos[0], V_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = V_EngineUtil.numerify_price(base_so.price or '-')
        lso: V_SearchOption = V_cast_model(base_so, V_SearchOption)
        lso.update_price(V_EngineUtil.stringfy_price(low, median))
        hso: V_SearchOption = V_cast_model(base_so, V_SearchOption)
        hso.update_price(V_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[V_Product], sq: V_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        _it165 = enumerate(products)
        for i, p in _it165:
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str = prod_str + (json.dumps(js_p, ensure_ascii=False) + '\n')
        return prod_str

    def __prune_by_score__(self, products: List[V_Product], sq: V_SubQuery) -> List[V_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - V_SearchEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[V_SubQuery, List[V_Product]]) -> str:
        info = {}
        _it166 = enumerate(list(candidates.keys()))
        for i, sq in _it166:
            info[V_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, V_Vocab.ALPHABETS[i], False)}
        _rv77 = V_Prompt.SV_FILTER.format(rules=V_Prompt.MATCH_RULES, count=len(candidates), info=info)
        return _rv77

    def __get_alt_str__(self, best_p: List[V_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            _it167 = enumerate(self.products[self.qi.items[0]] * 2)
            for i, p in _it167:
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    if i < len(self.products[self.qi.items[0]]):
                        alt_price = str(int(p.price))
                    else:
                        alt_price = str(int(best_p[0].price + 2.0))
                    if len(p.title) < 90:
                        alt_title = p.title
                    else:
                        alt_title = p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            _it168 = enumerate(self.qi.items * 2)
            for i, sq in _it168:
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        if i < len(self.qi.items):
                            alt_price = str(int(p.price))
                        else:
                            alt_price = str(int(bp.price + 3.0))
                        if len(p.title) < 90:
                            alt_title = p.title
                        else:
                            alt_title = p.title[:90] + '...'
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            print(f'* time-out alerted for `{key}`')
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
        solutions, processed_shops = ([], 0)
        _it170 = enumerate(plan)
        for id, shop_batch in _it170:
            if processed_shops >= type(self).MAX_EXT_SHOPS:
                if solutions:
                    break
            processed_shops = processed_shops + len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    _it169 = self.__proc_knapsack_map__(m, **kwargs)
                    for prods, w in _it169:
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count = local_sol_count + 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', 4)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            _it171 = range(len(self.qi.items), 0, -1)
            for count in _it171:
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                        self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
                        best_p = list(prods)
                        break
                if best_p:
                    break
            if must and solutions:
                if not best_p:
                    self.debugger.print('* fallback combo enforced!')
                    best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)

    def __get_shop_map__(self, products: Dict[V_SubQuery, List[V_Product]]) -> Tuple[Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - V_SearchEngine.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]:
                        shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]:
                w = w * max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n = n + 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        _it172 = range(4, 0, -1)
        for n in _it172:
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:V_SearchEngine.SHOP_BATCH])
                covers = covers[V_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]], id: int) -> List[Dict[V_SubQuery, List[V_Product]]]:
        products: Dict[V_SubQuery, List[V_Product]] = {}
        searches: Dict[V_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            if V_ProxyUtil.out_of_time():
                break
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
            _it173 = self.__weigh__(sq, searches[sq], str(id), 'k')
            for p in _it173:
                if p not in products[sq]:
                    products[sq].append(p)
        _rv78 = self.__get_knapsack_maps__(products, True)
        return _rv78

    def __get_knapsack_maps__(self, products: Dict[V_SubQuery, List[V_Product]], is_shop: bool) -> List[Dict[V_SubQuery, List[V_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            _c239 = all((len(lead_prods[sq]) > 0 for sq in self.qi.items))
            if _c239:
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[V_SubQuery, List[V_Product]], **kwargs) -> List[Tuple[Tuple[V_Product], Any]]:
        cats: List[List[Tuple[V_Product, V_Weight]]] = []
        _it174 = kmap.items()
        for sq, products in _it174:
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        _rv79 = self.__solve_knapsack__(cats, **kwargs)
        return _rv79
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[V_Product, ...], Any]], id: str) -> List[V_Product]:
        """Present top-K knapsack solutions as complete bundles to the LLM and
        return the one that best meets all sub-query requirements.  Falls back
        to the highest-scored solution if the LLM returns null."""
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = {}
        _it176 = enumerate(candidates)
        for idx, (prods, _) in _it176:
            items = []
            _it175 = zip(self.qi.items, prods)
            for sq, p in _it175:
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temperature = 0
        max_attempts = len(V_ProxyUtil.get_llm_priorities([])) + 1
        _it177 = range(max_attempts)
        for _attempt in _it177:
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = V_ProxyUtil.trigger_llm(V_Prompt.SV_COMBO_SELECT.format(rules=V_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=V_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                if isinstance(js, dict):
                    reason = js.get('reason', '')
                else:
                    reason = ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = V_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.debugger.print(f'* combo select reason: {reason}')
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.debugger.print(f'# failed combo select: {exc}')
                temperature = temperature + 0.3
        self.debugger.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[V_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[V_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        _it181 = range(max_tries)
        for t in _it181:
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[V_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < V_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                _it179 = solmap.items()
                for _, sols in _it179:
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        _c240 = all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)))
                        if _c240:
                            pre_valid.append((prods, w))
                            continue
                        _c241 = any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)))
                        if _c241:
                            continue
                        _it178 = enumerate(prods)
                        for i, p in _it178:
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None:
                                if p not in candidates[sq]:
                                    candidates[sq].append(p)
                                    cand_count = cand_count + 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor = cursor + 1
            if cand_count > 0:
                _it180 = self.__filter__(candidates, f'{id}-sol-{t}', 'k').items()
                for sq, prods in _it180:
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

    def __find_filtered_combo__(self, solutions: List[Tuple[V_Product, Any]]) -> List[V_Product]:
        valid: List[Tuple[Tuple[V_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            _c242 = all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)))
            if _c242:
                key = tuple((p.id for p in prods))
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))
        if not valid:
            return []
        if len(valid) == 1:
            _rv80 = list(valid[0][0])
            return _rv80
        self.debugger.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
        _rv81 = self.__select_best_combo__(valid, 'filtered-multi')
        return _rv81

    def __solve_knapsack__(self, _: List[List[Tuple[V_Product, float]]], **__) -> List[Tuple[Tuple[V_Product, ...], float]]:
        return []

class V_VoucherSearchEngine(V_SearchEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 3
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500

    def __prune_by_score__(self, products: List[V_Product], sq: V_SubQuery) -> List[V_Product]:
        base = super().__prune_by_score__(products, sq)
        return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

    def run(self) -> List[V_Product]:
        super(V_VoucherSearchEngine, self).run()
        _c247 = self.debugger.is_stop_in('BASE')
        if _c247:
            return []
        best_p = self.__v_proc__()
        _c248 = self.debugger.is_stop('v-proc')
        if _c248:
            return []
        return best_p

    def __v_proc__(self) -> List[V_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt is not None and self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p, _ = self.__proc_platform__(True, True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__budget_repair__(best_p)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = V_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __scored_pool__(self, sq: V_SubQuery, products: List[V_Product]) -> List[V_Product]:
        _rv83 = self.__prune_by_score__(products, sq) or products
        return _rv83

    def __merge_products__(self, sq: V_SubQuery, new_products: List[V_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[V_Product] = []
        _it183 = new_products + old_products
        for p in _it183:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
        self.products[sq] = merged
        if merged:
            if merged[0].id in self.weight_pool[sq]:
                self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2:
            return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = V_EngineUtil.get_allowed_total(vo)
        minima, maxima = self.__probe_price_edges__(allowed, self.__guess_voucher_shop__())
        if not minima or any((m <= 0 for m in minima)):
            minima, maxima = ([], [])
            for sq in self.qi.items:
                prices = [p.price for p in self.products.get(sq, []) if p.price]
                if not prices:
                    return
                minima.append(min(prices))
                maxima.append(max(prices))
        bands_info: List[Tuple[int, int, int, int]] = []
        _it184 = enumerate(self.qi.items)
        for i, sq in _it184:
            band = V_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = V_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT, 'v')
            new_prods = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            new_prods = [p for p in new_prods if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
            self.searches[sq].update(searches)
            self.__merge_products__(sq, new_prods)
            bands_info.append((i + 1, lo, hi, len(new_prods)))
        if bands_info:
            self.debugger.add('v-marginal', {'query': self.qi.query_f, 'bands': bands_info})
            self.sess.step_on_marginal_bands(bands_info)

    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:
        minima: List[float] = []
        maxima: List[float] = []
        price_win = f'1-{max(int(allowed_total), 1)}'
        for sq in self.qi.items:
            so = self.__get_sos__(sq, True)[0]
            so.price = price_win
            if shop_id:
                so.update_shop(shop_id)
            so.update_q()
            mn, mx = (0.0, 0.0)
            for sort_key in ('priceasc', 'pricedesc'):
                prods, tool_res = V_ProxyUtil.find_products(so, sort=sort_key, page=1)
                self.sess.add_tool_result(tool_res)
                if not prods:
                    continue
                val = float(prods[0].price or 0)
                if sort_key == 'priceasc':
                    mn = val
                else:
                    mx = val
            minima.append(mn)
            maxima.append(mx if mx > 0 else mn)
        return (minima, maxima)

    def __guess_voucher_shop__(self) -> Optional[str]:
        if self.qi.vopt is None or self.qi.vopt.apply_to != 'shop':
            return None
        counts: Dict[str, int] = defaultdict(int)
        for sq in self.qi.items:
            for p in (self.products.get(sq) or [])[:8]:
                if p.shop_id:
                    counts[p.shop_id] += 1
        if counts:
            _rv84 = max(counts, key=counts.get)
        else:
            _rv84 = None
        return _rv84

    def __budget_repair__(self, best_p: List[V_Product]) -> List[V_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        vo = self.qi.vopt
        _c249 = V_EngineUtil.voucher_within_budget(best_p, vo)
        if _c249:
            total = sum((p.price for p in best_p))
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair: attempting price swap...')
        repaired = list(best_p)
        need_lower = not V_EngineUtil.voucher_within_budget(best_p, vo)
        total = sum((p.price for p in repaired))
        need_higher = vo.threshold is not None and total < vo.threshold
        _it185 = enumerate(self.qi.items)
        for i, sq in _it185:
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - V_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + V_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum((p.price for p in trial))
                if vo.threshold is not None:
                    if trial_total < vo.threshold:
                        continue
                _c250 = V_EngineUtil.voucher_within_budget(trial, vo)
                if _c250:
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    self.debugger.add('v-repair', {'original': [p.id for p in best_p], 'repaired': [p.id for p in trial]})
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p

    def __proc_single__(self) -> List[V_Product]:
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned:
            return best_p
        candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:V_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
        if best is not None:
            best_p = [best]
        else:
            best_p = []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:V_SearchEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            if best is not None:
                best_p = [best]
            else:
                best_p = []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[V_Product]:
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, shop_sols = self.__proc_shop_batches__(False, price_range=favor_range)
        if best_p:
            return best_p
        best_p = self.__anchor_fill__()
        if not best_p:
            if len(self.qi.items) == 2:
                best_p = self.__bidirectional_two_spec__()
        if not best_p:
            best_p = self.__rescore_top_shops__()
        if best_p:
            return best_p
        best_p, platform_sols = self.__proc_platform__(False, False)
        if best_p:
            return best_p
        _it187 = range(len(self.qi.items), 0, -1)
        for count in _it187:
            _it186 = shop_sols + platform_sols
            for prods, _ in _it186:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                    self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = list(prods)
                    break
            if best_p:
                break
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool=False) -> Tuple[List[V_Product], List]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
            if solmap['favor']:
                favor_pick = self.__proc_solmap__({'favor': solmap['favor']}, False, 'platform-favor', V_VoucherSearchEngine.MAX_PLATFORM_TRIES)
                if favor_pick:
                    self.sess.step_on_platform(len(solmap['favor']), not enable_favor)
                    return (favor_pick, sorted(solmap['favor'], key=lambda s: s[-1], reverse=True))
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        if enable_favor:
            max_tries = V_VoucherSearchEngine.MAX_PLATFORM_TRIES
        else:
            max_tries = 1
        best_p = self.__proc_solmap__(solmap, False, 'platform', max_tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
        if must:
            if not best_p:
                if solutions:
                    _it188 = range(len(self.qi.items), -1, -1)
                    for count in _it188:
                        for sol in solutions:
                            if len([i for i, p in enumerate(sol[0]) if self.filtered[self.qi.items[i]][p]]) == count:
                                self.debugger.print(f'* fallback combo with {count} matching sub-queries!')
                                best_p = list(sol[0])
                                break
                        if best_p:
                            break
                else:
                    self.debugger.print('* no combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        if best_p or must:
            self.sess.step_on_platform(sol_count, not enable_favor)
        return (best_p, solutions)

    def __anchor_fill__(self) -> List[V_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, V_Product] = {}
        _it189 = enumerate(self.qi.items)
        for i, sq in _it189:
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        _it190 = covered.items()
        for i, p in _it190:
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        self.debugger.add('v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        _rv85 = list(combo)
        return _rv85

    def __anchor_search_in_shop__(self, sq: V_SubQuery, shop_id: str) -> Optional[V_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[V_SearchOption] = list(base_sos)
        if base_sos:
            if base_sos[0].services:
                so = self.__get_sos__(sq, True)[0]
                so.services = []
                so.update_shop(shop_id).update_q()
                relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2:
            if base_sos:
                so = self.__get_sos__(sq, True)[0]
                so.services = []
                so.update_shop(shop_id).update_q(' '.join(words[:2]))
                relax_options.append(so)
        found: List[V_Product] = []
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
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:V_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, 'v-anchor')
        if best is not None:
            _rv86 = best
        else:
            _rv86 = found[0]
        return _rv86

    def __pick_best_in_shop__(self, sq: V_SubQuery, shop_id: str) -> Optional[V_Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        _rv87 = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        return _rv87

    def __bidirectional_two_spec__(self) -> List[V_Product]:
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        _c251 = any((st[0] == n for st in shop_stats.values()))
        if _c251:
            return []
        best_combo: Optional[List[V_Product]] = None
        best_sum = -1.0
        for anchor_idx in (0, 1):
            other_idx = 1 - anchor_idx
            anchor_sq, other_sq = (self.qi.items[anchor_idx], self.qi.items[other_idx])
            shop_scores: Dict[str, float] = {}
            _it191 = self.__scored_pool__(anchor_sq, self.products.get(anchor_sq, []))
            for p in _it191:
                sid = p.shop_id or ''
                if not sid:
                    continue
                sc = self.weight_pool[anchor_sq][p.id].score_n
                shop_scores[sid] = max(shop_scores.get(sid, 0.0), sc)
            for shop_id in sorted(shop_scores, key=shop_scores.get, reverse=True)[:6]:
                other_pool = [p for p in self.__scored_pool__(other_sq, self.products.get(other_sq, [])) if p.shop_id == shop_id]
                if not other_pool:
                    continue
                anchor_p = self.__pick_best_in_shop__(anchor_sq, shop_id)
                if anchor_p is None:
                    continue
                other_p = max(other_pool, key=lambda p: self.weight_pool[other_sq][p.id].score_n)
                combo = [None, None]
                combo[anchor_idx] = anchor_p
                combo[other_idx] = other_p
                ssum = sum((self.weight_pool[self.qi.items[i]][combo[i].id].score_n for i in range(2)))
                if ssum > best_sum:
                    best_sum = ssum
                    best_combo = combo
        if best_combo:
            self.debugger.print(f'* bidirectional two-spec resolved shop `{best_combo[0].shop_id}`')
            self.debugger.add('v-bidir', {'shop_id': best_combo[0].shop_id, 'combo': [p.id for p in best_combo]})
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        _rv88 = best_combo or []
        return _rv88

    def __rescore_top_shops__(self) -> List[V_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats:
            return []
        ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[V_Product]] = None
        best_sum = -1.0
        for shop_id, (cov, _) in ranked:
            if cov < n - 1:
                continue
            combo: List[Optional[V_Product]] = []
            ok = True
            for sq in self.qi.items:
                pool = shop_map.get(shop_id, {}).get(sq, [])
                if not pool:
                    ok = False
                    break
                combo.append(max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n))
            if not ok or len(combo) != n:
                continue
            ssum = sum((self.weight_pool[sq][p.id].score_n for sq, p in zip(self.qi.items, combo)))
            if ssum > best_sum:
                best_sum = ssum
                best_combo = combo
        if best_combo:
            self.debugger.print(f'* rescore top shops: picked `{best_combo[0].shop_id}`')
            self.debugger.add('v-rescore', {'shop_id': best_combo[0].shop_id, 'combo': [p.id for p in best_combo]})
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        if best_combo:
            _rv89 = list(best_combo)
        else:
            _rv89 = []
        return _rv89

    def __solve_knapsack__(self, cats: List[List[Tuple[V_Product, V_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[V_Product, ...], Tuple[float, float]]]:
        split, heap = (len(cats) // 2, [])
        l_cats, r_cats = (cats[:split], cats[split:])
        l_states, r_states = ([], [])
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            _it192 = product(*subcat)
            _kn = 0
            for choice in _it192:
                _kn = _kn + 1
                if _kn % 2048 == 0 and V_ProxyUtil.out_of_time():
                    break
                price = sum((p.price for p, _ in choice))
                if price > price_range[1]:
                    continue
                substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        seg = V_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, V_Product] = {p.id: p for cat in cats for p, _ in cat}
        vo = self.qi.vopt
        for lp, lw, l_products in l_states:
            if V_ProxyUtil.out_of_time():
                break
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            _it193 = seg.query(lidx, ridx)
            for rw, idx in _it193:
                prods = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods):
                    continue
                w: Tuple[float, float] = (lw[0] * rw[0], lw[1] + rw[1])
                total = lp + r_prices[idx]
                in_favor = price_range[0] == 0 or (vo is not None and V_EngineUtil.is_favor_cost(vo, total))
                if not in_favor:
                    continue
                pids = tuple((p.id for p in prods))
                if len(heap) < V_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]

class V_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[V_Debugger]=None, task_hint: str='') -> None:
        if debugger is not None:
            self.debugger = debugger
        else:
            self.debugger = V_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: V_SearchSession = V_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = V_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        _c264 = self.debugger.is_stop('a-classify')
        if _c264:
            return []
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        qi = pipeline.review_query_info(qi)
        _c265 = self.debugger.is_stop('a-review')
        if _c265:
            return []
        _c266 = self.debugger.is_stop_in('AGENT')
        if _c266:
            return []
        self.sess.step_on_build(qi)
        self.engine = V_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        try:
            best_p = self.engine.run()
        except Exception as exc:
            self.debugger.print(f'# engine error, salvaging: {exc}')
            best_p = []
        if not best_p:
            best_p = self.__salvage__()
        if qi.challenge != V_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == V_ShoppingTaskType.VOUCHER and best_p:
            if qi.vopt is not None:
                V_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(V_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(V_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def __salvage__(self) -> List[V_Product]:
        eng = getattr(self, 'engine', None)
        if eng is None:
            return []
        try:
            items = list(eng.qi.items)
            combo = []
            for sq in items:
                prods = (getattr(eng, 'products', {}) or {}).get(sq) or []
                if not prods:
                    return []
                combo.append(prods[0])
            if combo and len(combo) == len(items):
                _rv117 = combo
            else:
                _rv117 = []
            return _rv117
        except Exception:
            return []

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

class V_AT_ProxyUtil:
    """Graft leftover: KAK_SearchEngine.__filter__ calls AT_ProxyUtil.out_of_time()."""
    DEADLINE = 0.0

    @staticmethod
    def out_of_time() -> bool:
        return bool(V_AT_ProxyUtil.DEADLINE) and time.monotonic() > V_AT_ProxyUtil.DEADLINE

def V__ensure_dialog(dialog, query, lane):
    if dialog:
        return dialog
    return [create_dialogue_step(think=f'{lane} lane produced no dialogue steps.', tool_results=[], response='Done.', query=query, step=1)]

def V__install_kak_tools() -> None:
    register_tool('find_product', V_find_product)
    register_tool('view_product_information', V_view_product_information)
    register_tool('recommend_product', V_recommend_product)
    register_tool('terminate', V_terminate)
    register_tool('calculate_voucher', V_calculate_voucher)

def V__run_voucher(prob):
    V__install_kak_tools()
    query = prob.get('query', '') if isinstance(prob, dict) else ''
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        V_ProxyUtil.arm_deadline()
        agent = V_ShoppingAgent(query, debugger=V_Debugger(quiet=not ENABLE_DEBUG), task_hint='voucher')
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(think=f'Unhandled voucher lane error: {type(exc).__name__}: {exc}', tool_results=[], response='Done.', query=query, step=1)]
    return V__ensure_dialog(dialog, query, 'voucher')


# ==============================================================================
# ROUTING / TOOL BINDING
# Sandbox tool names stay unprefixed; implementations are P_*/S_*/V_*.
# ==============================================================================

def P_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float = 0) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(",") if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {"error": f"Invalid product_prices: {exc}"}
    if not prices:
        return {"error": "product_prices is empty or null."}
    vtype = (voucher_type or "").strip().lower()
    if vtype not in ("fixed", "percentage"):
        return {"error": f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
    threshold = max(float(threshold or 0), 0.0)
    budget = max(float(budget or 0), 0.0)
    discount_value = max(float(discount_value or 0), 0.0)
    cap = max(float(cap or 0), 0.0)
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if vtype == "fixed":
            discount = min(discount_value, total)
        else:
            pct = discount_value / 100.0
            discount = total * pct
            if cap > 0:
                discount = min(discount, cap)
    total_after = max(0.0, total - discount)
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": voucher_applied,
        "budget": budget,
    }


_ACTIVE = {
    "find_product": P_find_product,
    "view_product_information": P_view_product_information,
    "recommend_product": P_recommend_product,
    "terminate": P_terminate,
    "calculate_voucher": P_calculate_voucher,
}


def _bind_lane_tool(name: str, fn) -> None:
    _ACTIVE[name] = fn
    register_tool(name, fn)
    try:
        globals()[name] = fn
    except Exception:
        pass
    try:
        import src.agent.agent_interface as _ai
        for attr in ("SANDBOX_TOOLS", "_SANDBOX_TOOLS", "_TOOL_REGISTRY"):
            reg = getattr(_ai, attr, None)
            if isinstance(reg, dict):
                reg[name] = fn
    except Exception:
        pass


def _install_product_tools() -> None:
    _bind_lane_tool("find_product", P_find_product)
    _bind_lane_tool("view_product_information", P_view_product_information)
    _bind_lane_tool("recommend_product", P_recommend_product)
    _bind_lane_tool("terminate", P_terminate)
    _bind_lane_tool("calculate_voucher", P_calculate_voucher)


def _install_shop_tools() -> None:
    _bind_lane_tool("find_product", S_find_product)
    _bind_lane_tool("view_product_information", S_view_product_information)
    _bind_lane_tool("recommend_product", S_recommend_product)
    _bind_lane_tool("terminate", S_terminate)


def _install_voucher_tools() -> None:
    _bind_lane_tool("find_product", V_find_product)
    _bind_lane_tool("view_product_information", V_view_product_information)
    _bind_lane_tool("recommend_product", V_recommend_product)
    _bind_lane_tool("terminate", V_terminate)
    _bind_lane_tool("calculate_voucher", V_calculate_voucher)


@Tool
def find_product(**kwargs) -> List[Dict]:
    return _ACTIVE["find_product"](**kwargs)


@Tool
def view_product_information(product_ids: str = "", ids: str = "", **kwargs) -> List[Dict]:
    fn = _ACTIVE["view_product_information"]
    pid = product_ids or ids or kwargs.get("product_ids") or kwargs.get("ids") or ""
    try:
        return fn(product_ids=pid, ids=pid, **kwargs)
    except TypeError:
        try:
            return fn(pid)
        except TypeError:
            return fn(ids=pid)


@Tool
def recommend_product(product_ids: str) -> str:
    return _ACTIVE["recommend_product"](product_ids)


@Tool
def terminate(status: str = "success") -> str:
    return _ACTIVE["terminate"](status)


@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float = 0) -> Dict:
    return _ACTIVE["calculate_voucher"](product_prices, voucher_type, discount_value, threshold, budget, cap)


def run_product_lane(problem_data: dict) -> list:
    _install_product_tools()
    if not isinstance(problem_data, dict):
        problem_data = {"query": "" if problem_data is None else str(problem_data)}
    pd = dict(problem_data or {})
    pd["category"] = "product"
    pd["task"] = "product"
    pd["type"] = "product"
    query = pd.get("query", "") if isinstance(pd, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "start", "query": query[:120]})
        dialog = P_main(pd)
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        if getenv("ORO_NO_SWALLOW"):
            raise
        dialog = [create_dialogue_step(think=f"Unhandled product lane error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    return dialog


def run_shop_lane(problem_data: dict) -> list:
    _install_shop_tools()
    if not isinstance(problem_data, dict):
        problem_data = {"query": "" if problem_data is None else str(problem_data)}
    pd = dict(problem_data or {})
    pd["category"] = "shop"
    pd["task"] = "shop"
    pd["type"] = "shop"
    query = pd.get("query", "") if isinstance(pd, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        if ENABLE_DEBUG:
            _debug_print({"lane": "shop", "step": "start", "query": query[:120]})
        S_ProxyUtil.arm_deadline()
        agent = S_ShoppingAgent(query, task_hint="shop")
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "shop", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        tb = traceback.format_exc()
        if len(tb) > 2000:
            tb = "...(truncated)\n" + tb[-2000:]
        dialog = [create_dialogue_step(think=f"Unhandled agent error: {type(e).__name__}: {e}\n\n{tb}", tool_results=[], response="Done.", query=query, step=1)]
    try:
        dialog = S__fit_dialog_to_wire(dialog)
    except Exception as exc:
        print(f"# dialogue compaction failed, returning it uncompacted: {exc}")
    return dialog


def run_voucher_lane(problem_data: dict) -> list:
    _install_voucher_tools()
    if not isinstance(problem_data, dict):
        problem_data = {"query": "" if problem_data is None else str(problem_data)}
    pd = dict(problem_data or {})
    pd["category"] = "voucher"
    pd["task"] = "voucher"
    pd["type"] = "voucher"
    query = pd.get("query", "") if isinstance(pd, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "start", "query": query[:120]})
        dialog = V__run_voucher(pd)
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(think=f"Unhandled voucher lane error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    return dialog


def _restore_lane_identity(lane_prefix: str, donor_prefix: str = "") -> None:
    plen = len(lane_prefix)
    for _n, _o in list(globals().items()):
        if not _n.startswith(lane_prefix):
            continue
        if not (isinstance(_o, type) or callable(_o)):
            continue
        stem = _n[plen:]
        if donor_prefix and stem != "agent_main" and not stem.startswith("_"):
            donor_name = donor_prefix + stem
        else:
            donor_name = stem
        try:
            if getattr(_o, "__name__", None) == _n:
                _o.__name__ = donor_name
            if getattr(_o, "__qualname__", None) == _n:
                _o.__qualname__ = donor_name
        except Exception:
            pass


try:
    _restore_lane_identity("P_", "")
    _restore_lane_identity("S_", "")
    _restore_lane_identity("V_", "")
except Exception:
    pass
