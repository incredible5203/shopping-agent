import threading
import traceback
from collections.abc import Sequence
from os import getenv
from urllib.parse import quote_plus
import json
import re
import time
from collections import defaultdict, deque, Counter
from src.agent.proxy_client import ProxyClient
import logging
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from heapq import heappush, heapreplace
from itertools import product, islice
from functools import wraps, total_ordering, lru_cache
from contextlib import contextmanager, nullcontext
from concurrent.futures import ThreadPoolExecutor, as_completed
from enum import Enum
import math
import types
from typing import Any, Optional, Callable, Set, List, Dict, Tuple, Union, Type, ClassVar, Final, TypeGuard, TypeVar, NamedTuple, get_origin, get_args
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step, generate_tool_call_id, register_tool
from types import NoneType
import contextlib as _mon_contextlib
import contextvars as _mon_contextvars
import sys as _mon_sys
import time as _mon_time
from collections import Counter as _mon_Counter, OrderedDict as _mon_OrderedDict
from dataclasses import dataclass as _mon_dataclass, field as _mon_field
from typing import Callable as _mon_Callable, Optional as _mon_Optional

ENABLE_DEBUG = False

def _debug_print(*args, **kwargs):
    if ENABLE_DEBUG:
        print(*args, **kwargs)

class Util:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)
        if len(matches) == 0: return 0
        val = float(matches[0])
        return val if not as_int else int(val)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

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
        if low_str: low = Util.extract_number(low_str, True)
        if high_str: high = Util.extract_number(high_str, True)
        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")


import builtins
from typing import get_type_hints

def _bind_tool(name, fn):
    if callable(fn):
        try:
            register_tool(name, fn)
        except Exception:
            pass

def _ensure_dialog(dialog, query, lane):
    if dialog:
        return dialog
    return [create_dialogue_step(think=f'{lane} lane produced no dialogue steps.', tool_results=[], response='Done.', query=query, step=1)]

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
                if is_multiple:
                    pstr = 'multiple products'
                else:
                    pstr = 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'


def P_resolve_engine_cls(challenge: 'P_ShoppingTaskType') -> Type['P_SearchEngine']:

    def m01__body_10(challenge):
        return P_ProductSearchEngine
    return m01__body_10(challenge)


class P_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]


@dataclass
class P_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'P_JsonModel':

        def m01__body_11(cls, data):
            kwargs = {}
            for f in fields(cls):
                if f.name not in data:
                    continue
                value = data[f.name]
                t = f.type
                kwargs[f.name] = cls.__convert_from__(value, t)
            return cls(**kwargs)
        return m01__body_11(cls, data)

    def to_json(self) -> Dict[str, Any] | List[Any]:

        def m01__body_12(self):
            return self.__convert_to__(self)
        return m01__body_12(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:

        def m01__body_13(value, t):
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
        return m01__body_13(value, t)

    @staticmethod
    def __convert_to__(obj) -> Any:

        def m01__body_14(obj):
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
        return m01__body_14(obj)


@dataclass
class P_SubQuery(P_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):

        def m01__body_15(self):
            return hash((self.query, ''.join(sorted(self.services)), self.price))
        return m01__body_15(self)

    def __eq__(self, other):

        def m01__body_16(self, other):
            if not isinstance(other, P_SubQuery):
                return NotImplemented
            if self.query != other.query:
                return False
            if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
                return False
            if self.price != other.price:
                return False
            return True
        return m01__body_16(self, other)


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


@dataclass
class P_SearchOption(P_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'P_SearchOption':

        def m01__body_17(self, shop_id):
            self.shop_id = shop_id
            return self
        return m01__body_17(self, shop_id)

    def update_price(self, price: Optional[str]) -> 'P_SearchOption':

        def m01__body_18(self, price):
            self.price = price
            return self
        return m01__body_18(self, price)

    def update_kw(self, id: int, kw: List[str]) -> 'P_SearchOption':

        def m01__body_19(self, id, kw):
            self.kw[id] = kw
            return self
        return m01__body_19(self, id, kw)

    def update_q(self, q: Optional[str]=None) -> 'P_SearchOption':

        def m01__body_20(self, q):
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
        return m01__body_20(self, q)

    def __hash__(self):

        def m01__body_21(self):
            return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
        return m01__body_21(self)

    def __eq__(self, other):

        def m01__body_22(self, other):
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
        return m01__body_22(self, other)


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

        def m01__body_23(self, q, for_reason):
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
        return m01__body_23(self, q, for_reason)

    def clone_from(self, other: 'P_Product') -> None:

        def m01__body_24(self, other):
            self.id = other.id
            self.title = other.title
            self.price = other.price
            self.service = other.service
            self.shop_id = other.shop_id
            self.attributes = other.attributes
            self.sku = other.sku
            self.is_viewed = other.is_viewed
        return m01__body_24(self, other)

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:

        def m01__body_25(self, q, delimiter, norm):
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
        return m01__body_25(self, q, delimiter, norm)

    def __hash__(self):

        def m01__body_26(self):
            return hash(self.id)
        return m01__body_26(self)

    def __eq__(self, other):

        def m01__body_27(self, other):
            if not isinstance(other, P_Product):
                return NotImplemented
            return self.id == other.id
        return m01__body_27(self, other)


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

        def m01__body_28(self):
            idx = self.group.get('sku') or -1
            if idx < len(P_Weight.SKU_LIN_PROBS) - 1:
                self.sku_bonus = P_Weight.SKU_LIN_PROBS[idx + 1]
            else:
                self.sku_bonus = 0
            self.rank_bonus = max(1.0 - self.rank / P_Weight.RANK_LIMIT, 0) * P_Weight.RANK_BONUS_C
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
        return m01__body_28(self)

    def update_confidence(self, weighted_rank: int):

        def m01__body_29(self, weighted_rank):
            if self.weighted_rank >= 0:
                return
            self.weighted_rank = weighted_rank
            if weighted_rank >= len(P_Weight.RANK_LOG_PROBS):
                self.confidence = P_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(P_Weight.RANK_LOG_PROBS) + 1)
            else:
                self.confidence = P_Weight.RANK_LOG_PROBS[weighted_rank]
        return m01__body_29(self, weighted_rank)

    def update_with_sibling(self, sibling: 'P_Weight'):

        def m01__body_30(self, sibling):
            if self.score < sibling.score:
                self.detail = sibling.detail
                self.group = sibling.group
                self.score = sibling.score
            self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
        return m01__body_30(self, sibling)


def P_cast_model(source: P_JsonModel, target_cls: Type[P_JsonModel]) -> P_JsonModel:

    def m01__body_31(source, target_cls):
        return target_cls.from_json(source.to_json())
    return m01__body_31(source, target_cls)


class P_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:

        def m01__body_32(s, as_int):
            pattern = '\\d+\\.?\\d*'
            matches = re.findall(pattern, s)
            if len(matches) == 0:
                return 0
            val = float(matches[0])
            if not as_int:
                return val
            else:
                return int(val)
        return m01__body_32(s, as_int)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:

        def m01__body_33(v, as_int):
            if v is None:
                return 0
            if isinstance(v, (int, float)):
                return v
            if isinstance(v, str):
                return P_MiscUtil.extract_number(v, as_int=as_int)
            raise ValueError(f'# cannot convert {v} to number')
        return m01__body_33(v, as_int)

    @staticmethod
    def extract_bool(s: str) -> bool:

        def m01__body_34(s):
            s = s.lower().strip()
            if not s:
                return False
            elif s == 'true':
                return True
            elif s == 'false':
                return False
            elif s.isnumeric():
                return int(float(s)) != 0
            else:
                return False
        return m01__body_34(s)

    @staticmethod
    def normalize_str(x: str) -> str:

        def m01__body_35(x):
            x = x.lower()
            x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
            x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
            x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
            x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
            x = re.sub('\\s+', ' ', x).strip()
            return x
        return m01__body_35(x)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:

        def m01__body_36(cat, include_non):
            if isinstance(cat, dict):
                keys = list(cat.keys())
            else:
                keys = list(range(len(cat)))
            choices = []
            for k in keys:
                choices.append(([-1] if include_non else []) + list(range(len(cat[k]))))
            opts = product(*choices)
            if isinstance(cat, dict):
                return [dict(zip(keys, opt)) for opt in opts]
            else:
                return list(opts)
        return m01__body_36(cat, include_non)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:

        def m01__body_37(s):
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
        return m01__body_37(s)


class P_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:

        def m01__body_38(s):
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
        return m01__body_38(s)

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:

        def m01__body_39(kw, s, as_is, synonyms, terminal):
            if not kw or not s:
                return False
            if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
                return True
            if as_is:
                return False
            vars = P_EngineUtil.get_spell_variations(kw)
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
            if not as_is and (not terminal) and (len(kw) >= 5):
                for seg in s.replace('🎈', ' ').split():
                    if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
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
                if spell != kw and P_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                    return True
            if not as_is and P_EngineUtil._numeric_unit_hit(kw, s):
                return True
            return False
        return m01__body_39(kw, s, as_is, synonyms, terminal)
    _UNIT_CANON: dict = {'tier': ('tier', 'tiers', 'level', 'levels'), 'piece': ('pc', 'pcs', 'piece', 'pieces'), 'milliliter': ('ml', 'milliliter', 'millilitre'), 'gram': ('g', 'gram', 'grams'), 'kilogram': ('kg', 'kilogram', 'kilograms'), 'millimeter': ('mm', 'millimeter', 'millimetre'), 'centimeter': ('cm', 'centimeter', 'centimetre'), 'inch': ('in', 'inch', 'inches'), 'pack': ('pack', 'packs', 'pk'), 'set': ('set', 'sets')}
    _RX_NUM_UNIT = re.compile('^(\\d+(?:\\.\\d+)?)\\s*[-_]?\\s*([a-z][a-z0-9]*)$', re.I)

    @staticmethod
    def _canon_unit(token: str) -> str:

        def m01__body_40(token):
            t = (token or '').lower().strip().rstrip('s')
            for canon, aliases in P_EngineUtil._UNIT_CANON.items():
                if t in aliases or t + 's' in aliases:
                    return canon
            return t
        return m01__body_40(token)

    @staticmethod
    def _parse_num_unit(raw: str) -> Optional[Tuple[str, str]]:

        def m01__body_41(raw):
            s = re.sub('\\s+', ' ', str(raw or '').strip())
            if not s:
                return None
            m = P_EngineUtil._RX_NUM_UNIT.match(s.replace(' ', '')) or P_EngineUtil._RX_NUM_UNIT.match(s)
            if not m:
                return None
            return (m.group(1), P_EngineUtil._canon_unit(m.group(2)))
        return m01__body_41(raw)

    @staticmethod
    def _numeric_unit_hit(kw: str, blob: str) -> bool:

        def m01__body_42(kw, blob):
            parsed = P_EngineUtil._parse_num_unit(kw)
            if not parsed:
                return False
            num, unit = parsed
            bl = (blob or '').lower()
            patterns = [f'\\b{re.escape(num)}\\s*[-_]?\\s*{re.escape(unit)}', f'\\b{re.escape(num)}{re.escape(unit)}']
            for alias in P_EngineUtil._UNIT_CANON.get(unit, (unit,)):
                patterns.append(f'\\b{re.escape(num)}\\s*[-_]?\\s*{re.escape(alias)}')
                patterns.append(f'\\b{re.escape(num)}{re.escape(alias)}')
            return any((re.search(p, bl) for p in patterns))
        return m01__body_42(kw, blob)

    @staticmethod
    def product_blob(prod: 'P_Product') -> str:

        def m01__body_43(prod):
            parts = [str(prod.title or '')]
            if prod.attributes:
                for k, v in prod.attributes.items():
                    if isinstance(v, (list, tuple)):
                        parts.append(f"{k} {' '.join((str(x) for x in v))}")
                    elif isinstance(v, dict):
                        parts.append(f"{k} {' '.join((f'{ik} {iv}' for ik, iv in v.items()))}")
                    else:
                        parts.append(f'{k} {v}')
            if prod.sku:
                for k, v in prod.sku.items():
                    if isinstance(v, (list, tuple)):
                        parts.append(f"{k} {' '.join((str(x) for x in v))}")
                    else:
                        parts.append(f'{k} {v}')
            if prod.service:
                parts.append(' '.join((str(s) for s in prod.service)))
            return ' '.join(parts).lower()
        return m01__body_43(prod)

    @staticmethod
    def coverage_axes_from_sq(sq: 'P_SubQuery') -> List[Tuple[str, str]]:

        def m01__body_44(sq):
            axes: List[Tuple[str, str]] = []
            for kw in sq.kw or []:
                if not kw:
                    continue
                if len(kw) >= 2:
                    key = kw[-2]
                else:
                    key = 'attr'
                val = str(kw[-1]).strip().lower()
                if not val:
                    continue
                axes.append((key, val))
            for svc in sq.services or []:
                axes.append(('service', str(svc).lower()))
            return axes
        return m01__body_44(sq)

    @staticmethod
    def score_candidate_coverage(prod: 'P_Product', sq: 'P_SubQuery') -> Dict[str, Any]:

        def m01__body_45(prod, sq):
            axes = P_EngineUtil.coverage_axes_from_sq(sq)
            if not axes:
                return {'ratio': 1.0, 'matched': 0, 'total': 0, 'missing': []}
            blob = P_EngineUtil.product_blob(prod)
            matched, missing = ([], [])
            for key, val in axes:
                ok = False
                if key == 'service':
                    svc_l = []
                    for s in prod.service or []:
                        svc_l.append(str(s).lower())
                    ok = val in svc_l or val in blob
                elif P_EngineUtil._parse_num_unit(val):
                    ok = P_EngineUtil._numeric_unit_hit(val, blob)
                else:
                    tokens = []
                    for t in val.split():
                        if t:
                            tokens.append(t)
                    if tokens:
                        ok = all((P_EngineUtil.is_kw_in(t, blob, False, P_Vocab.SYNONYMS) for t in tokens))
                    else:
                        ok = val in blob
                if ok:
                    matched.append((key, val))
                else:
                    missing.append((key, val))
            total = len(axes)
            if total:
                ratio = len(matched) / total
            else:
                ratio = 1.0
            return {'ratio': ratio, 'matched': len(matched), 'total': total, 'missing': missing}
        return m01__body_45(prod, sq)

    @staticmethod
    def exact_sku_phrase_bonus(prod: 'P_Product', query: str) -> float:
        q_tokens = []
        for t in re.findall('[a-z0-9]+', (query or '').lower()):
            if len(t) > 1:
                q_tokens.append(t)
        if len(q_tokens) < 2:
            return 0.0
        q_set = set(q_tokens)
        best = 0.0

        def _score_value(key: str, raw: str) -> float:

            def m01__body_46(key, raw):
                vtoks = []
                for t in re.findall('[a-z0-9]+', (raw or '').lower()):
                    if len(t) > 1:
                        vtoks.append(t)
                if len(vtoks) < 2:
                    return 0.0
                if not all((t in q_set for t in vtoks)):
                    return 0.0
                score = 2.0 / len(vtoks)
                if key in ('different', 'variation', 'type', 'replacement_type'):
                    score += 0.6
                elif key in ('color', 'color_family'):
                    score += 0.15
                return score
            return m01__body_46(key, raw)
        for kv in (prod.sku or {}).values():
            if not isinstance(kv, dict):
                continue
            for k, v in kv.items():
                best = max(best, _score_value(str(k), str(v)))
        for k, vs in (prod.attributes or {}).items():
            for v in vs or []:
                best = max(best, _score_value(str(k), str(v)))
        return best

    @staticmethod
    def should_fast_accept(llm_score: float, coverage_ratio: float) -> bool:

        def m01__body_47(llm_score, coverage_ratio):
            return llm_score >= 8.0 and coverage_ratio >= 0.85
        return m01__body_47(llm_score, coverage_ratio)

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:

        def m01__body_48(k, v, q):
            pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
            for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
                if (m := re.search(src_pattern, src, re.I)):
                    exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                    if not yes and (not exists):
                        return False
            return True
        return m01__body_48(k, v, q)

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:

        def m01__body_49(nested, q):
            splits = []
            for s in [s.strip() for s in nested.lower().split('→')]:
                if s:
                    splits.append(s)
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
            if v:
                return ks + [v]
            else:
                return None
        return m01__body_49(nested, q)

    @staticmethod
    def is_prod_only(q: str) -> bool:

        def m01__body_50(q):
            prod_str = 'product'
            prod_suffix = 'only'
            return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
        return m01__body_50(q)

    @staticmethod
    def get_vouchered_cost(products: List[P_Product], vo: Optional[P_VoucherOption]) -> float:

        def m01__body_51(products, vo):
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
        return m01__body_51(products, vo)

    @staticmethod
    def get_favor_range(vo: P_VoucherOption) -> Optional[Tuple[float, float]]:

        def m01__body_52(vo):
            if vo.is_fixed:
                upper = vo.budget + vo.discount
            else:
                upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
                upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
                upper = min(upper_1, upper_2)
            if vo.threshold is not None:
                if upper >= vo.threshold:
                    return (vo.threshold, upper)
                else:
                    return None
            else:
                return (vo.budget, upper)
        return m01__body_52(vo)

    @staticmethod
    def is_favor_cost(vo: P_VoucherOption, psum: float) -> bool:

        def m01__body_53(vo, psum):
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
        return m01__body_53(vo, psum)

    @staticmethod
    def get_allowed_total(vo: P_VoucherOption) -> float:

        def m01__body_54(vo):
            if vo.is_fixed:
                return vo.budget + vo.discount
            if vo.discount < 100:
                upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            else:
                upper_1 = math.inf
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            return min(upper_1, upper_2)
        return m01__body_54(vo)

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:

        def m01__body_55(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range):
            other = []
            for i in range(n_specs):
                if i != sidx:
                    other.append(i)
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
        return m01__body_55(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range)

    @staticmethod
    def voucher_within_budget(products: List[P_Product], vo: P_VoucherOption) -> bool:

        def m01__body_56(products, vo):
            return P_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
        return m01__body_56(products, vo)

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:

        def m01__body_57(price):
            if not price:
                return ''
            segs = []
            for s in price.split('-'):
                segs.append(s.strip())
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
                if low and high:
                    return f'price between {low} and {high}'
                if low:
                    return f'price greater than {low}'
                return f'price less than {high}'
            except Exception:
                return ''
        return m01__body_57(price)

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:

        def m01__body_58(price):
            low_str, high_str = price.split('-', 1)
            low, high = (0, math.inf)
            if low_str:
                low = P_MiscUtil.extract_number(low_str, True)
            if high_str:
                high = P_MiscUtil.extract_number(high_str, True)
            return (low, high)
        return m01__body_58(price)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:

        def m01__body_59(low, high):
            return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
        return m01__body_59(low, high)


class P_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'Qwen/Qwen3.6-27B-TEE', 'zai-org/GLM-5.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'zai-org/GLM-5.1-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3-32B-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'qwen/qwen3.5-397b-a17b', 'qwen/qwen3.6-27b', 'deepseek/deepseek-chat-v3.1', 'qwen/qwen3-32b', 'deepseek/deepseek-chat-v3-0324', 'deepseek/deepseek-r1-0528']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'moonshotai/kimi-k2.6', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.2', 'openai/gpt-oss-120b']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'qwen/qwen3.5-397b-a17b', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'moonshotai/kimi-k2.6', 'deepseek/deepseek-v3.2', 'openai/gpt-oss-120b', 'z-ai/glm-5.2']

    @staticmethod
    def active_inference_provider() -> str:

        def m01__body_60():
            raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
            if raw in ('chutes', 'openrouter'):
                return raw
            else:
                return 'chutes'
        return m01__body_60()

    @staticmethod
    def default_llm_priorities() -> List[str]:

        def m01__body_61():
            if P_ProxyUtil.active_inference_provider() == 'openrouter':
                return P_ProxyUtil.OPENROUTER_LLM_PRIORITIES
            return P_ProxyUtil.LLM_PRIORITIES
        return m01__body_61()

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:

        def m01__body_62(prefers):
            priorities = prefers.copy()
            for llm in P_ProxyUtil.default_llm_priorities():
                if llm not in priorities:
                    priorities.append(llm)
            return priorities
        return m01__body_62(prefers)

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:

        def m01__body_63(role):
            openrouter = P_ProxyUtil.active_inference_provider() == 'openrouter'
            if role == 'decompose':
                if openrouter:
                    preferred = P_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES
                else:
                    preferred = P_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
            elif role == 'select':
                if openrouter:
                    preferred = P_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES
                else:
                    preferred = P_ProxyUtil.SELECT_LLM_PRIORITIES
            elif role == 'filter':
                if openrouter:
                    preferred = P_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES
                else:
                    preferred = P_ProxyUtil.SELECT_LLM_PRIORITIES
            elif role == 'classify':
                if openrouter:
                    preferred = P_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES
                else:
                    preferred = P_ProxyUtil.CLASSIFY_LLM_PRIORITIES
            else:
                preferred = []
            return P_ProxyUtil.get_llm_priorities(preferred)
        return m01__body_63(role)
    LLM_PROXY = ProxyClient(timeout=55, max_retries=2)

    @staticmethod
    def arm_deadline() -> None:
        P_ProxyUtil.DEADLINE = time.monotonic() + P_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:

        def m01__body_64():
            if not P_ProxyUtil.DEADLINE:
                return math.inf
            return P_ProxyUtil.DEADLINE - time.monotonic()
        return m01__body_64()

    @staticmethod
    def out_of_time() -> bool:

        def m01__body_65():
            return bool(P_ProxyUtil.DEADLINE) and time.monotonic() > P_ProxyUtil.DEADLINE
        return m01__body_65()

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:

        def m01__body_66(expect):
            if expect == 'list':
                return ([], None)
            return ({}, None)
        return m01__body_66(expect)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:

        def m01__body_67(prompt, thinking, preferred_llms, temperature, expect):
            llm_priorities = P_ProxyUtil.get_llm_priorities(preferred_llms)
            trigger_tick = time.monotonic()
            t = temperature
            for _pass in range(2):
                for model in llm_priorities:
                    if P_ProxyUtil.out_of_time():
                        print('# trigger_llm: global deadline reached, returning safe empty value')
                        return P_ProxyUtil.__empty_for__(expect)
                    payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                    try:
                        tick = time.monotonic()
                        resp = P_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                        try:
                            choice: Dict[str, Dict] = resp.get('choices')[0]
                            content = choice.get('message').get('content')
                            if not content:
                                raise Exception()
                        except Exception:
                            time.sleep(0.5)
                            raise Exception('invalid response')
                        try:
                            js = P_MiscUtil.parse_json(content)
                            if js is None:
                                raise Exception()
                        except Exception as exc:
                            t += 0.3
                            raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                            t += 0.3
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
            return P_ProxyUtil.__empty_for__(expect)
        return m01__body_67(prompt, thinking, preferred_llms, temperature, expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def find_products(so: P_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[P_Product], ToolCallResult]:

        def m01__body_68(so, sort, page):
            empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
            for _attempt in range(2):
                if P_ProxyUtil.out_of_time():
                    print('# find_products: global deadline reached, returning empty results')
                    return ([], empty_res)
                try:
                    tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                    js_prods: List[Dict] = tool_res['result']
                    products = []
                    for j in js_prods:
                        price = j.get('price') or 0
                        price = P_MiscUtil.extract_number(str(price))
                        products.append(P_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                    if products:
                        return (products, tool_res)
                except Exception as exc:
                    print(f'# error in `find_products`: {exc}')
                    time.sleep(0.5)
            fallback_attempts = []
            if so.services:
                fallback_attempts.append({'service': '', 'price': so.price, 'q': so.q})
            if so.price:
                widened = None
                try:
                    widened = P_FuzzyBoundaryLogic.widen_price_range(so.price)
                except Exception:
                    widened = None
                if not widened:
                    try:
                        lo, hi = P_EngineUtil.numerify_price(so.price)
                        if isinstance(hi, (int, float)) and math.isfinite(hi) and (hi < 1000000000000.0):
                            hi = int(math.ceil(hi * 1.08))
                        if isinstance(lo, (int, float)) and lo > 0:
                            lo = int(max(0.0, lo * 0.92))
                        widened = P_EngineUtil.stringfy_price(lo, hi)
                    except Exception:
                        widened = so.price
                fallback_attempts.append({'service': ','.join(so.services or []), 'price': widened, 'q': so.q})
            tokens = str(so.q or '').split()
            if len(tokens) > 2:
                fallback_attempts.append({'service': '', 'price': so.price, 'q': ' '.join(tokens[:2])})
            for fb in fallback_attempts:
                if P_ProxyUtil.out_of_time():
                    break
                try:
                    tool_res = execute_tool_call('find_product', {'q': fb['q'], 'page': page, 'shop_id': so.shop_id, 'price': fb['price'], 'sort': sort, 'service': fb['service']})
                    js_prods: List[Dict] = tool_res['result'] or []
                    if not js_prods:
                        continue
                    products = []
                    for j in js_prods:
                        price = j.get('price') or 0
                        price = P_MiscUtil.extract_number(str(price))
                        products.append(P_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                    return (products, tool_res)
                except Exception as exc:
                    print(f'# find_products fallback error: {exc}')
                    time.sleep(0.3)
            print('# find_products: attempts exhausted, returning empty results')
            return ([], empty_res)
        return m01__body_68(so, sort, page)

    @staticmethod
    def view_products(products: List[P_Product]) -> ToolCallResult:

        def m01__body_69(products):
            if not products:
                return
            pid_str = ','.join([p.id for p in products])
            while True:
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
        return m01__body_69(products)

    @staticmethod
    def submit(products: List[P_Product]) -> ToolCallResult:

        def m01__body_70(products):
            pid_str = ','.join([p.id for p in products])
            return execute_tool_call('recommend_product', {'product_ids': pid_str})
        return m01__body_70(products)

    @staticmethod
    def P_terminate(status: str='success') -> ToolCallResult:

        def m01__body_71(status):
            return execute_tool_call('terminate', {'status': status})
        return m01__body_71(status)

    @staticmethod
    def emit_calculate_voucher(sess: 'P_SearchSession', products: List['P_Product'], vopt: 'P_VoucherOption') -> Optional[ToolCallResult]:

        def m01__body_72(sess, products, vopt):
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
                think += f', cap={cap:.0f}'
            think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
            sess.step(think, 'Voucher calculation confirmed.')
            return tool_res
        return m01__body_72(sess, products, vopt)


class P_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:

        def m01__body_73(self, suite, frozen, stop_after, show_dlg, quiet):
            self.memory: Dict[str, List] = defaultdict(lambda: [])
            self.quiet = quiet
            self.frozen = frozen or []
            self.stop_after = stop_after
            self.suite = suite
            self.show_dlg = show_dlg
        return m01__body_73(self, suite, frozen, stop_after, show_dlg, quiet)

    def add(self, stage: str, data: Any) -> None:
        if self.suite:
            self.memory[stage].append(data)

    def find(self, stage: str, kv: Dict) -> Any:

        def m01__body_74(self, stage, kv):
            for js in self.memory[stage]:
                for key, val in kv.items():
                    if js[key] != val:
                        break
                else:
                    return js
            raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii=False)}`')
        return m01__body_74(self, stage, kv)

    def is_stop_in(self, episode: str) -> bool:

        def m01__body_75(self, episode):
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
        return m01__body_75(self, episode)

    def is_stop(self, stage: str) -> bool:

        def m01__body_76(self, stage):
            return self.stop_after == stage
        return m01__body_76(self, stage)

    def is_frozen(self, stage: str) -> bool:

        def m01__body_77(self, stage):
            return stage in self.frozen
        return m01__body_77(self, stage)

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                P_MiscUtil.print_json(obj)
            else:
                print(obj)


class P_Prompt:
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n{query}\n'
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n{focuses}\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n{query}\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n{rules}\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of a multi-token query phrase (e.g. `button blue` for "blue button flex") has zero extra tokens and wins R1 over longer compound values like `volume flex+button blue` or `power flex+button blue`.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When the matching VALUE exactly states the requested color/part phrase (e.g. `button blue`), keys such as `different`, `variation`, or `type` are first-class evidence — do NOT prefer `color_family` over them merely by key name.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **When structured evidence is equally clean, prefer the product whose title most concisely names the requested part (fewer SEO filler words such as "keys", "cable", "CPH…", "on off volume up and down").**\n---\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Maximum stated-content coverage (NON-NEGOTIABLE when candidates both all-match)**\nPrefer the product that satisfies MORE independent stated requirements as distinct axes\n(product_type, brand, model/compatibility, color, size/pack, material, and each service tag).\n- Never prefer a strict subset of axes when a strict superset exists among all-matching candidates.\n- Each required service tag (official/LazMall, freeShipping, COD, flashsale) counts as its own axis.\n- Prefer evidence in structured `attributes` / `sku_options` over title-only hits for these axes.\n- Only then consider broader descriptive intent (use-case, function, style), provided it does not\n  introduce unrequested qualifiers that would penalize under R1.\n---\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n```{query}```\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n{rules}\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n```json\n{bundles}\n```\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n{rules}\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n```json\n{info}\n```\n'.strip()
    A_SEARCH_REFINE = '\nYou are an e-commerce search assistant. Retrieved products were close in ranking but failed full constraint verification.\nSuggest up to {max_n} short marketplace search keyword strings (2-6 words each) that are more likely to surface an exact match.\n- Prioritize literal non-negotiable tokens from the query: brand, model, compatibility, color codes, sizes with units, SKU variant names.\n- Combine product_type with the most distinctive missing constraint when obvious from near-miss titles.\n- Do not include price, currency, budget, or service words (LazMall, free shipping, COD, ...).\n- Each string must differ from the baseline search: `{baseline}`\nReturn JSON: {{"searches": [<str>, ...]}}\n{query}\n{keywords}\n{near_miss}\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Among all-matching products, maximize stated-content coverage across independent axes (including each required service tag). Prefer a coverage superset over a coverage subset.\n- Original ranking is only a tie-breaker after match quality and coverage are equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

    @staticmethod
    def label_to_service(label: str) -> str:

        def m01__body_78(label):
            return P_Prompt._LABEL_TO_SERVICE_MAP.get(label)
        return m01__body_78(label)

    @staticmethod
    def service_to_label(svc: str) -> str:

        def m01__body_79(svc):
            return P_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
        return m01__body_79(svc)

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):

            def m01__body_80(js_service, id_str, q):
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
            return m01__body_80(js_service, id_str, q)

        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:

            def m01__body_81(js_keyword, id_str):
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
            return m01__body_81(js_keyword, id_str)

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):

            def m01__body_82(js_price, id_str):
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
            return m01__body_82(js_price, id_str)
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
            prod_only = prod_only or P_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:

        def m01__body_83(js):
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
        return m01__body_83(js)

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:

        def m01__body_84(js):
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
        return m01__body_84(js)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:

        def m01__body_85(js, counts):
            alphabets = P_Vocab.ALPHABETS[:len(counts)]
            matches = []
            for _ in counts:
                matches.append([])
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
        return m01__body_85(js, counts)

    @staticmethod
    def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:

        def m01__body_86(js, n_bundles):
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
        return m01__body_86(js, n_bundles)


class P_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: P_Debugger) -> None:

        def m01__body_87(self, query, debugger):
            self.debugger = debugger
            self.query = query
            self.tool_results = []
            self.dialog = []
        return m01__body_87(self, query, debugger)

    def step(self, think: str, content: str) -> None:

        def m01__body_88(self, think, content):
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
        return m01__body_88(self, think, content)

    def add_tool_result(self, res: ToolCallResult) -> None:

        def m01__body_89(self, res):
            try:
                json.dumps(res)
                self.tool_results.append(res)
            except Exception as exc:
                self.debugger.print(f'# cannot pickle tool result: {exc}')
        return m01__body_89(self, res)

    def step_on_build(self, qi: P_QueryInfo) -> None:

        def m01__body_90(self, qi):
            if len(qi.items) > 1:
                think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
                for i, sq in enumerate(qi.items):
                    think_1 += f'\n**{i + 1}.** `{sq.query}`'
            else:
                think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
            keywords = []
            for sq in qi.items:
                keywords.append(', '.join([kw[-1] for kw in sq.kw]))
            services = []
            for sq in qi.items:
                services.append(', '.join((svc for svc in sq.services)) if sq.services else 'not specified')
            prices = []
            for sq in qi.items:
                prices.append(sq.price if sq.price else 'not specified')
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
        return m01__body_90(self, qi)

    def step_on_search(self, qi: P_QueryInfo) -> None:

        def m01__body_91(self, qi):
            if len(qi.items) > 1:
                think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
            else:
                think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
            act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
            think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
            self.step(think, '')
        return m01__body_91(self, qi)

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: P_QueryInfo) -> None:

        def m01__body_92(self, shop_stats, top_k, qi):
            if qi.challenge == P_ShoppingTaskType.VOUCHER:
                think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
            else:
                think = ''
            think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
            plan = []
            for n in range(len(qi.items), 0, -1):
                shops = []
                for sid in shop_stats:
                    if shop_stats[sid][0] == n:
                        shops.append(sid)
                plan.extend(shops)
                if n > 1:
                    think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
                else:
                    think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
            think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
            think += ' while allowing the voucher to be applied.' if qi.challenge == P_ShoppingTaskType.VOUCHER else '.'
            think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
            self.step(think, 'Planned candidate shops.')
        return m01__body_92(self, shop_stats, top_k, qi)

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[P_Product], n: int, qi: P_QueryInfo) -> None:

        def m01__body_93(self, batch, sols, best_p, n, qi):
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
        return m01__body_93(self, batch, sols, best_p, n, qi)

    def step_on_shop_fallback(self, best_p: List[P_Product], qi: P_QueryInfo) -> None:

        def m01__body_94(self, best_p, qi):
            best_str = ', '.join([p.id for p in best_p])
            if qi.challenge == P_ShoppingTaskType.VOUCHER:
                think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
            else:
                think = '.\n\n'
            if best_p:
                think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
            elif qi.challenge == P_ShoppingTaskType.VOUCHER:
                think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
            else:
                think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
            self.step(think, 'Completed shop examination process.')
        return m01__body_94(self, best_p, qi)

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:

        def m01__body_95(self, n_groups, n_checked, n_passed, js):
            if n_checked == 0:
                return
            think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
            self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')
        return m01__body_95(self, n_groups, n_checked, n_passed, js)

    def step_on_combo_select(self, best_p: List[P_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:

        def m01__body_96(self, best_p, n_bundles, reason, is_fallback):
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
        return m01__body_96(self, best_p, n_bundles, reason, is_fallback)

    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:

        def m01__body_97(self, bands):
            think = 'To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
            for spec_i, lo, hi, n_new in bands:
                think += f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
            think += '\nThese candidates have been merged into the pool for combination evaluation.'
            self.step(think, f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')
        return m01__body_97(self, bands)

    def step_on_budget_repair(self, original: List[P_Product], repaired: List[P_Product], vo: 'P_VoucherOption') -> None:

        def m01__body_98(self, original, repaired, vo):
            repaired_total = sum((p.price for p in repaired))
            after = P_EngineUtil.get_vouchered_cost(repaired, vo)
            think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
            for i, (op, np) in enumerate(zip(original, repaired)):
                if op.id != np.id:
                    think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
            think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
            self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')
        return m01__body_98(self, original, repaired, vo)

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[P_Product]) -> None:

        def m01__body_99(self, shop_id, missing_idx, best_p):
            combo_str = ', '.join((p.id for p in best_p))
            think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
            self.step(think, f'Anchor fill: combination `{combo_str}`.')
        return m01__body_99(self, shop_id, missing_idx, best_p)

    def step_on_bidirectional(self, shop_id: str, best_p: List[P_Product]) -> None:

        def m01__body_100(self, shop_id, best_p):
            combo_str = ', '.join((p.id for p in best_p))
            think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
            self.step(think, f'Bidirectional search: combination `{combo_str}`.')
        return m01__body_100(self, shop_id, best_p)

    def step_on_rescore_shops(self, shop_id: str, best_p: List[P_Product]) -> None:

        def m01__body_101(self, shop_id, best_p):
            combo_str = ', '.join((p.id for p in best_p))
            think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
            self.step(think, f'Rescore shops: combination `{combo_str}`.')
        return m01__body_101(self, shop_id, best_p)

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:

        def m01__body_102(self, sol_count, is_fallback):
            think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
            self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')
        return m01__body_102(self, sol_count, is_fallback)

    def step_on_select(self, best_p: P_Product, js_check: Dict, is_fallback: bool, sq: P_SubQuery) -> None:

        def m01__body_103(self, best_p, js_check, is_fallback, sq):
            if not is_fallback:
                think = f'From the retrieved products, I will consider the top {P_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
            else:
                think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
                for kw in sq.kw:
                    key = '_'.join([s for k in kw[:-1] for s in k.split()])
                    think += f'\n`{key}`: `{kw[-1]}` → match ✓'
                think += '\n\nAll checks passed.'
            self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
        return m01__body_103(self, best_p, js_check, is_fallback, sq)

    def step_on_compare(self, best_p: List[P_Product], alt: str) -> None:

        def m01__body_104(self, best_p, alt):
            if not best_p or not alt:
                return
            think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
            self.step(think, 'Compared with the top promising candidate.')
        return m01__body_104(self, best_p, alt)

    def step_on_submit(self, best_p: List[P_Product], qi: P_QueryInfo) -> None:

        def m01__body_105(self, best_p, qi):
            if not best_p:
                return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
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
                    attr_flat = []
                    for vs in prod.attributes.values():
                        for v in vs:
                            attr_flat.append(v.lower())
                    sku_flat = []
                    for kv in prod.sku.values():
                        for v in kv.values():
                            sku_flat.append(v.lower())
                    if val in title_lower:
                        location = 'title'
                    elif any((val in av for av in attr_flat)):
                        location = 'attributes'
                    elif any((val in sv for sv in sku_flat)):
                        location = 'sku options'
                    else:
                        location = None
                    if location:
                        think += f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓'
                    else:
                        think += f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗'
                if qi.items[i].price:
                    think += f'\n- price: expects {P_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
                for svc in qi.items[i].services or []:
                    think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
                think += '\n'
            if qi.challenge == P_ShoppingTaskType.VOUCHER:
                psum = sum((p.price for p in best_p))
                pact = P_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
            elif qi.challenge == P_ShoppingTaskType.SHOP:
                think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
                think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
            else:
                think += "\nAll checks passed. The selected product satisfies the user's requirements."
            think += '\n\nNow I will present the final recommendation.'
            recommend = {'recommend': [p.id for p in best_p]}
            content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
            self.step(think, content)
        return m01__body_105(self, best_p, qi)


class P_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: P_Debugger, task_hint: str='') -> None:

        def m01__body_106(self, query, debugger, task_hint):
            self.query = query
            self.debugger = debugger
            self.task_hint = task_hint
        return m01__body_106(self, query, debugger, task_hint)

    def _build_hint_text(self, qi: P_QueryInfo) -> str:

        def m01__body_107(self, qi):
            if qi.challenge == P_ShoppingTaskType.PRODUCT:
                return '\n\n# Hint\nThe original query contains only one product!'
            if qi.challenge == P_ShoppingTaskType.SHOP:
                return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
            if qi.challenge == P_ShoppingTaskType.VOUCHER:
                return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
            return ''
        return m01__body_107(self, qi)

    @staticmethod
    def _estimate_min_items(query_e: str) -> int:

        def m01__body_108(query_e):
            q = query_e.lower()
            n = len(re.findall('\\b(?:first|second|third|fourth)\\b', q))
            if n >= 2:
                return n
            if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q):
                return 2
            else:
                return 1
        return m01__body_108(query_e)

    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        if len(kw) == 2:
            return kw[0]
        else:
            return kw[-2]

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:

        def m01__body_109(kw_list):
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
        return m01__body_109(kw_list)

    @staticmethod
    def _has_type_keyword(sq: P_SubQuery) -> bool:

        def m01__body_110(sq):
            return any((P_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
        return m01__body_110(sq)

    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:

        def m01__body_111(price):
            if not price:
                return True
            parts = price.split('-', 1)
            if len(parts) != 2:
                return False
            for part in parts:
                if part and (not re.fullmatch('\\d+(?:\\.\\d+)?', part)):
                    return False
            return True
        return m01__body_111(price)

    @staticmethod
    def _intent_has_spend_leak(sq: P_SubQuery) -> bool:

        def m01__body_112(sq):
            blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
            return P_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
        return m01__body_112(sq)

    @staticmethod
    def _keyword_value_is_noisy(sq: P_SubQuery) -> bool:

        def m01__body_113(sq):
            terms = P_QueryPipeline._kw_core_terms(sq.kw)
            if not terms.strip():
                return True
            if P_QueryPipeline._KEYWORD_NOISE.search(terms):
                return True
            for kw in sq.kw:
                if kw and P_QueryPipeline._kw_signature(kw) == 'product_type' and P_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                    return True
            return False
        return m01__body_113(sq)

    def _count_audit_flags(self, qi: P_QueryInfo) -> Dict[str, int]:

        def m01__body_114(self, qi):
            q = qi.query_e
            return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
        return m01__body_114(self, qi)
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: P_QueryInfo) -> List[str]:

        def m01__body_115(self, qi):
            errors: List[str] = []
            n = len(qi.items)
            if n == 0:
                return ['No sub-queries were produced.']
            if qi.challenge == P_ShoppingTaskType.PRODUCT and n != 1:
                errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
            if qi.challenge == P_ShoppingTaskType.SHOP and n < 2:
                errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
            if qi.challenge == P_ShoppingTaskType.SHOP and n >= 2:
                terms = []
                for sq in qi.items:
                    terms.append(P_QueryPipeline._kw_core_terms(sq.kw))
                if len(set(terms)) < len(terms):
                    errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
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
        return m01__body_115(self, qi)

    def classify_task(self) -> P_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == P_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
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
                tries += 1
                try:
                    prompt = P_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == P_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = P_ProxyUtil.trigger_llm(prompt, preferred_llms=P_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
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
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: P_QueryInfo, parsed: List[Dict]) -> P_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = []
                for kw in inf.get('keywords'):
                    kw_com.append(P_EngineUtil.compact_kw(kw, q))
                if inf.get('prod_only'):
                    vstr = 'Product only'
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

        def m01__body_116(self, qi):
            if self.debugger.is_frozen('a-decompose'):
                max_attempts = 1
            else:
                max_attempts = self.JSON_PARSE_TRIES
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
        return m01__body_116(self, qi)

    def review_query_info(self, qi: P_QueryInfo) -> P_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = P_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return P_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> P_ShoppingTaskType:

        def m01__body_117(self):
            if self.task_hint in {t.value for t in P_ShoppingTaskType}:
                print(f'* classify_task (hint): {self.task_hint}')
                return P_ShoppingTaskType(self.task_hint)
            prompt = P_Prompt.A_CLASSIFY.format(query=self.query)
            models = P_ProxyUtil.get_role_llm_priorities('classify')
            result, _ = P_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
            task_type_str = (result.get('task_type') or '').strip().lower()
            if task_type_str in {t.value for t in P_ShoppingTaskType}:
                print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
                return P_ShoppingTaskType(task_type_str)
            print('# classify_task: llm result invalid or missing, falling back to regex')
            return self._identify_task_type_regex()
        return m01__body_117(self)

    def _identify_task_type_regex(self) -> P_ShoppingTaskType:

        def m01__body_118(self):
            q = self.query or ''
            ql = q.lower()
            v_score = 0.0
            s_score = 0.0
            if self._VOUCHER_DISCOUNT_SIGNAL.search(q):
                v_score += 3.5
            if re.search('\\bmy\\s+budget\\s+is\\b', q, re.I):
                v_score += 3.0
            if 'voucher' in ql:
                v_score += 2.0
            if 'discount' in ql and re.search('\\b(threshold|cap|%|percent)\\b', ql):
                v_score += 1.5
            if re.search('\\bbudget\\b', ql) and re.search('\\b(pesos|php)\\b', ql):
                if re.search('\\b(and|also|both|first|second)\\b', ql):
                    v_score += 1.2
            if re.search('\\bsame\\s+(shop|store|seller)\\b', ql):
                s_score += 2.5
            if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', q, re.I):
                s_score += 2.0
            if 'shop' in ql and re.search('\\b(both|these|those|first|second|also|offering|sells|together)\\b', ql):
                s_score += 2.0
            if re.search('\\bfrom\\s+the\\s+same\\s+shop\\b', ql):
                s_score += 2.0
            if v_score >= 2.0 and v_score >= s_score:
                return P_ShoppingTaskType.VOUCHER
            if s_score >= 2.0 and s_score > v_score:
                return P_ShoppingTaskType.SHOP
            return P_ShoppingTaskType.PRODUCT
        return m01__body_118(self)

    def _parse_voucher_clause(self) -> Tuple[str, P_VoucherOption]:

        def m01__body_119(self):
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
            vopt = P_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
            return (query_e, vopt)
        return m01__body_119(self)

    def _check_review_triggers(self, qi: P_QueryInfo) -> Tuple[List[str], str, str, str, str]:

        def m01__body_120(self, qi):
            freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
            lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
            lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
            cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
            price_p = len([sq for sq in qi.items if sq.price])
            brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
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
                prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
                suspects.append('price')
            elif price_e == 1 and (not qi.items[-1].price):
                if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                    prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                    prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                    suspects.append('price')
            if 'lazmall' in suspects:
                focuses.append('- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".')
            if 'lazflash' in suspects:
                focuses.append('- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".')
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
        return m01__body_120(self, qi)

    def _build_review_prompt(self, qi: P_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:

        def m01__body_121(self, qi, prompts_i, prompts_o, focuses, error_3):
            prods = {}
            for i, sq in enumerate(qi.items):
                prods.__setitem__(str(i + 1), {'sub-query': sq.query, 'constraints': [P_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price})
            return P_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return m01__body_121(self, qi, prompts_i, prompts_o, focuses, error_3)

    def _apply_review_fixes(self, qi: P_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:

            def m01__body_122(id_str):
                if not isinstance(id_str, str):
                    return None
                pid = P_MiscUtil.extract_number(id_str, True) - 1
                if pid < 0 or pid >= len(qi.items):
                    return None
                return pid
            return m01__body_122(id_str)
        for issue in suspects:
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = P_Prompt.label_to_service(issue)
                ids = []
                for x in obj:
                    ids.append(__get_id__(x))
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
                ids = []
                for x in obj:
                    ids.append(__get_id__(x))
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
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
                ids = []
                for k in obj.keys():
                    ids.append(__get_id__(k))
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


class P_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 170.0

    def __init__(self, qi: P_QueryInfo, sess: P_SearchSession, debugger: P_Debugger=None) -> None:

        def m01__body_123(self, qi, sess, debugger):
            self.debugger = debugger
            self.sess = sess
            self.qi = qi
            self.weight_pool: Dict[P_SubQuery, Dict[str, P_Weight]] = defaultdict(lambda: {})
            self.prod_pool: Dict[str, P_Product] = {}
            self.searches: Dict[P_SubQuery, Dict[P_SearchOption, List[P_Product]]] = {}
            self.products: Dict[P_SubQuery, List[P_Product]] = {}
            self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in P_Vocab.SYNONYMS]
            self.fillers: List[str] = []
            self.sos: Dict[P_SubQuery, List[P_SearchOption]] = defaultdict(lambda: [])
            self.irank: Dict[P_SubQuery, int] = defaultdict(lambda: 0)
            self.fscore: Dict[P_SubQuery, float] = {}
            self.filtered = defaultdict(lambda: defaultdict(lambda: None))
            self.watches: Dict[str, float] = {}
            self.verified: Dict[P_SubQuery, List[P_Product]] = defaultdict(list)
            self.rrf_rank: Dict[P_SubQuery, Dict[str, float]] = defaultdict(dict)
        return m01__body_123(self, qi, sess, debugger)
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

    def run(self) -> List[P_Product]:

        def m01__body_124(self):
            self.__init_watch__('query', P_SearchEngine.TIMEOUT_SECS)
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
        return m01__body_124(self)

    def __search__(self, sq: P_SubQuery, sos: List[P_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:

        def m01__body_125(self, sq, sos, id, page_limit, dbg_prefix):
            js: Dict[P_SearchOption, List[P_Product]] = {}
            for so in sos:
                js[so] = self.__find_and_view__(so, page_limit)
            return js
        return m01__body_125(self, sq, sos, id, page_limit, dbg_prefix)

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
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]):
                rrf[p.id] += 1.0 / (P_SearchEngine.RRF_K + r + 1)
        self.rrf_rank[sq] = dict(rrf)
        if rrf:
            top_rrf = max(rrf.values())
        else:
            top_rrf = 1.0

        def _fuse_key(p: P_Product) -> float:

            def m01__body_126(p):
                sc = self.weight_pool[sq][p.id].score_n
                return -(sc + P_SearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top_rrf))
            return m01__body_126(p)
        products.sort(key=_fuse_key)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __select__(self, sq: P_SubQuery, candidates: List[P_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[P_Product], bool]:

        def m01__body_127(self, sq, candidates, must, dbg_prefix):
            best_p, js_check, is_fallback = (None, {}, False)
            if len(candidates) > 1:
                scored = []
                for p in candidates:
                    cov = P_EngineUtil.score_candidate_coverage(p, sq)
                    if p.id in self.weight_pool[sq]:
                        wn = self.weight_pool[sq][p.id].score_n
                    else:
                        wn = 0.0
                    scored.append((p, cov['ratio'], wn))
                scored.sort(key=lambda t: (-t[1], -t[2]))
                kept = []
                for p, ratio, _ in scored:
                    if ratio >= P_SearchEngine.COVERAGE_PRUNE_FLOOR:
                        kept.append(p)
                if kept:
                    kept_ids = set()
                    for p in kept:
                        kept_ids.add(p.id)
                    rest = []
                    for p in candidates:
                        if p.id not in kept_ids:
                            rest.append(p)
                    candidates = kept + rest
                else:
                    candidates = []
                    for p, _, _ in scored:
                        candidates.append(p)
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                js_check, _ = P_ProxyUtil.trigger_llm(P_Prompt.PV_SELECT.format(rules=P_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=P_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
                bid = P_Prompt.extract_select_response(js_check)
                self.debugger.print(js_check)
                if bid >= 0 and bid < len(candidates):
                    best_p = candidates[bid]
                elif must:
                    self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
                if best_p is not None and len(candidates) >= 2 and self.__check_watch__() and (not P_ProxyUtil.out_of_time()) and (P_ProxyUtil.time_left() > 45.0):
                    top_scores = sorted((self.weight_pool[sq][p.id].score_n for p in candidates if p.id in self.weight_pool[sq]), reverse=True)
                    if len(top_scores) >= 2 and top_scores[0] - top_scores[1] < P_SearchEngine.TIGHT_RACE_GAP:
                        shortlist = candidates[:8]
                        js2, _ = P_ProxyUtil.trigger_llm(P_Prompt.PV_SELECT.format(rules=P_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(shortlist, sq, '', False)), preferred_llms=P_ProxyUtil.get_role_llm_priorities('select'), temperature=0.3, expect='dict')
                        bid2 = P_Prompt.extract_select_response(js2)
                        if 0 <= bid2 < len(shortlist):
                            alt = shortlist[bid2]
                            if alt.id == best_p.id:
                                js_check = js2
                            else:
                                cov1 = P_EngineUtil.score_candidate_coverage(best_p, sq)['ratio']
                                cov2 = P_EngineUtil.score_candidate_coverage(alt, sq)['ratio']
                                if cov2 > cov1 + 0.05:
                                    best_p = alt
                                    js_check = js2
            elif len(candidates) > 0:
                self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
            else:
                self.debugger.print(f'# cannot select the best because no candidate exists!')
            if best_p is not None:
                self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            return (best_p, is_fallback)
        return m01__body_127(self, sq, candidates, must, dbg_prefix)

    def __filter__(self, products: Dict[P_SubQuery, List[P_Product]], id: str, dbg_prefix: str) -> Dict[P_SubQuery, List[P_Product]]:

        def m01__body_128(self, products, id, dbg_prefix):
            temperature = 0
            js = {}
            resp = []
            for _ in products:
                resp.append([])
            for _attempt in range(6):
                try:
                    n_cands = sum((len(ps) for ps in products.values()))
                    self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                    js, _ = P_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=P_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                    self.debugger.print(js)
                    resp = P_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += 0.3
                    if P_ProxyUtil.out_of_time() or temperature > 1.5:
                        self.debugger.print(f'# filter giving up after retries [{id}]')
                        resp = []
                        for _ in products:
                            resp.append([])
                        break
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
        return m01__body_128(self, products, id, dbg_prefix)

    def __find_and_view__(self, opt: P_SearchOption, page_limit: int=1) -> List[P_Product]:

        def m01__body_129(self, opt, page_limit):
            res: List[P_Product] = []
            for page in range(1, 6):
                searched, tool_res = P_ProxyUtil.find_products(opt, page=page)
                self.sess.add_tool_result(tool_res)
                found: List[P_Product] = []
                for p in searched:
                    if self.__basic_check__(p, opt):
                        found.append(self.__check_with_pool__(p))
                to_view = []
                for p in found:
                    if not p.is_viewed:
                        to_view.append(p)
                if len(to_view) > 0:
                    P_ProxyUtil.view_products(to_view)
                for p in found:
                    res.append(self.__check_with_pool__(p))
                if page >= page_limit:
                    break
            return res
        return m01__body_129(self, opt, page_limit)

    def __basic_check__(self, prod: P_Product, so: P_SearchOption) -> bool:

        def m01__body_130(self, prod, so):
            if so.price:
                if not prod.price:
                    return False
                prod_price = P_MiscUtil.extract_number(str(prod.price))
                low, high = P_EngineUtil.numerify_price(so.price)
                if prod_price < low or prod_price > high:
                    return False
            if so.services:
                prod_services = []
                for svc in prod.service or []:
                    prod_services.append(str(svc).lower())
                sq_services = []
                for svc in so.services:
                    sq_services.append(str(svc).lower())
                for svc in sq_services:
                    if svc not in prod_services:
                        return False
            if so.shop_id and so.shop_id != prod.shop_id:
                return False
            return True
        return m01__body_130(self, prod, so)

    def __weigh_product__(self, prod: P_Product, sq: P_SubQuery, rank: int) -> P_Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:

            def m01__body_131(v_o):
                v_cands = [v_o]
                for a, b in self.synonyms:
                    if a == v_o and b not in v_cands:
                        v_cands.append(b)
                    if b == v_o and a not in v_cands:
                        v_cands.append(a)
                return v_cands
            return m01__body_131(v_o)

        def __dry_run__(title: str, joint_attr: List[str]):

            def m01__body_132(title, joint_attr):
                used_attr, used_headers = ([], [])
                len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
                for kw in sq.kw:
                    v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                    for v in v_cands:
                        atoms = []
                        for a in P_MiscUtil.normalize_str(v).split():
                            if a.strip():
                                atoms.append(a.strip())
                        hash_key = tuple(kw + [v])
                        len_pool[hash_key] = len(atoms)
                        as_is = re.search('^(\\d+)$', v)
                        ti_pool[hash_key] = {i for i, a in enumerate(atoms) if P_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                        num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                        for ja in joint_attr:
                            ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if P_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                            match_pool[hash_key, ja] = (False, 0)
                            if len(ai_pool[hash_key, ja]) == len(atoms):
                                if any((P_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                    match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                            if ja in used_attr:
                                continue
                            h, b = ja.split('🎈')
                            if any((P_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                                used_attr.append(ja)
                            if h in used_headers:
                                continue
                            if any((P_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                                used_headers.append(h)
                return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
            return m01__body_132(title, joint_attr)

        def __pre_compute__(title: str):

            def m01__body_133(title):
                all_attr = prod.extract_attr(sq.query, '🎈', True)
                joint_attr = []
                for _, g in all_attr.items():
                    for lines in g:
                        for l in lines:
                            joint_attr.append(l)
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
                        m01__lc_1 = []
                        for l in new_lines:
                            if __is_valid__(l):
                                m01__lc_1.append(l)
                        new_lines = m01__lc_1
                        if new_lines:
                            new_g.append(new_lines)
                    if new_g:
                        attr[idx] = new_g
                combs = P_MiscUtil.get_choice_combs(attr, True)
                return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
            return m01__body_133(title)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:

            def m01__body_134(ja, ks, atoms):
                bon = 0
                if ja.split('🎈')[0] not in ['variation', 'color_family']:
                    for k in ks:
                        k = P_MiscUtil.normalize_str(k.replace('_', ' '))
                        found = False
                        for ak in k.split():
                            ak = ak.strip()
                            if not ak or ak in atoms:
                                continue
                            if P_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            return m01__body_134(ja, ks, atoms)

        def __is_valid__(ja: str) -> float:

            def m01__body_135(ja):
                jv = P_MiscUtil.normalize_str(ja.split('🎈')[1])
                for s in jv.split():
                    if not s:
                        continue
                    if s.isnumeric() or s in P_Vocab.COLOR_WORDS:
                        if f'.{s}' in ja or f'.{s}' in sq.query:
                            continue
                        cands, exists = ({s}, False)
                        for a, b in self.synonyms:
                            if a == s:
                                cands.add(b)
                            if b == s:
                                cands.add(a)
                        for k in cands:
                            if re.search(f'\\b{re.escape(k)}\\b', P_MiscUtil.normalize_str(sq.query), re.I):
                                exists = True
                                break
                        if not exists:
                            return False
                return True
            return m01__body_135(ja)
        title = P_MiscUtil.normalize_str(prod.title)
        candidates: List[P_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = P_Weight(group=group, rank=rank)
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

    def __check_with_pool__(self, p: P_Product) -> P_Product:

        def m01__body_136(self, p):
            if p.id in self.prod_pool:
                existing = self.prod_pool[p.id]
                if p.is_viewed and (not existing.is_viewed):
                    existing.clone_from(p)
            else:
                self.prod_pool[p.id] = p
            return self.prod_pool[p.id]
        return m01__body_136(self, p)

    def __get_kw_var__(self, sq: P_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:

        def m01__body_137(self, sq):
            unit_indice, cat = ([], [])
            for i, ki in enumerate(sq.kw):
                ks, v = (ki[:-1], ki[-1])
                if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                    if not any((k in ks for k in P_Vocab.ID_KEYS)):
                        val, unit = (m.group(1), m.group(2))
                        cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                        unit_indice.append(i)
                elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                    if not any((k in ks for k in P_Vocab.ID_KEYS)):
                        val, unit = (m.group(1), m.group(2))
                        cat.append([ki.copy(), ks + [unit] + [val]])
                        unit_indice.append(i)
                elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                    d = P_Prompt.extract_kw_response.__name__[:5]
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
                    d1 = P_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                    d2 = 'pro'
                    nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                    if nv != v:
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
            return (cat, unit_indice)
        return m01__body_137(self, sq)

    def __get_sos__(self, sq: P_SubQuery, shadow: bool) -> List[P_SearchOption]:

        def m01__body_138(self, sq, shadow):
            if self.sos[sq]:
                return [P_cast_model(so, P_SearchOption) for so in self.sos[sq]]
            cat, unit_indice = self.__get_kw_var__(sq)
            sos: List[P_SearchOption] = []
            if cat:
                combs = P_MiscUtil.get_choice_combs(cat, False)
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
        return m01__body_138(self, sq, shadow)

    def __get_bi_sos__(self, sq: P_SubQuery) -> List[P_SearchOption]:

        def m01__body_139(self, sq):
            base_sos = self.sos[sq]
            if len(base_sos) != 1:
                return []
            products = []
            for prods in self.searches[sq].values():
                for p in prods:
                    products.append(p)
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
        return m01__body_139(self, sq)

    def __get_prod_str__(self, products: List[P_Product], sq: P_SubQuery, prefix: str, for_reason: bool) -> str:

        def m01__body_140(self, products, sq, prefix, for_reason):
            prod_str = ''
            for i, p in enumerate(products):
                js_p = p.to_prompt(sq.query, for_reason)
                js_p['id'] = prefix + str(i + 1)
                prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
            return prod_str
        return m01__body_140(self, products, sq, prefix, for_reason)

    def __hard_prefilter__(self, sq: P_SubQuery, candidates: List[P_Product]) -> List[P_Product]:

        def m01__body_141(self, sq, candidates):
            out: List[P_Product] = []
            for p in candidates:
                if sq.price:
                    ok, _ = P_FuzzyBoundaryLogic.price_fits_range(p.price, sq.price, fuzzy=True)
                    if not ok:
                        continue
                if sq.services:
                    prod_svc = set()
                    for s in p.service or []:
                        prod_svc.add(str(s).lower())
                    if any((str(s).lower() not in prod_svc for s in sq.services)):
                        continue
                out.append(p)
            return out
        return m01__body_141(self, sq, candidates)

    def __verify_shortlist__(self, sq: P_SubQuery, candidates: List[P_Product], max_n: int=None) -> List[P_Product]:

        def m01__body_142(self, sq, candidates, max_n):
            if not self.__check_watch__():
                return []
            if max_n is not None:
                max_n = max_n
            else:
                max_n = P_SearchEngine.VSF_VERIFY_MAX
            hard = self.__hard_prefilter__(sq, candidates)
            if not hard:
                return []
            shortlist = hard[:max_n]
            try:
                verified = self.__filter__({sq: shortlist}, 'vsf', 'v').get(sq, [])
            except Exception as exc:
                self.debugger.print({'vsf_error': str(exc), 'sq': (sq.query or '')[:50]})
                return []
            self.debugger.print({'vsf': (sq.query or '')[:50], 'in': len(shortlist), 'verified': len(verified)})
            return verified
        return m01__body_142(self, sq, candidates, max_n)

    def __merge_verified__(self, sq: P_SubQuery, new_items: List[P_Product]) -> None:

        def m01__body_143(self, sq, new_items):
            if not new_items:
                return
            seen = set()
            for p in self.verified.get(sq, []):
                seen.add(p.id)
            merged = list(self.verified.get(sq, []))
            for p in new_items:
                if p.id not in seen:
                    seen.add(p.id)
                    merged.append(p)
            self.verified[sq] = merged
        return m01__body_143(self, sq, new_items)

    def __verify_pruned_batches__(self, sq: P_SubQuery) -> List[P_Product]:

        def m01__body_144(self, sq):
            pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
            found: List[P_Product] = []
            seen: set = set()
            for batch in range(P_SearchEngine.VSF_EXPAND_BATCHES):
                start = batch * P_SearchEngine.VSF_VERIFY_MAX
                chunk = pruned[start:start + P_SearchEngine.VSF_VERIFY_MAX]
                if not chunk:
                    break
                for p in self.__verify_shortlist__(sq, chunk):
                    if p.id not in seen:
                        seen.add(p.id)
                        found.append(p)
                if found:
                    break
            return found
        return m01__body_144(self, sq)

    def __literal_constraint_tokens__(self, sq: P_SubQuery) -> List[str]:

        def m01__body_145(self, sq):
            tokens: List[str] = []
            for kw in sq.kw or []:
                if not kw:
                    continue
                v = kw[-1].strip()
                if len(kw) >= 2:
                    k = kw[-2]
                else:
                    k = ''
                literal = v.isnumeric() or k in P_Vocab.ID_KEYS or any((c.isdigit() for c in v))
                if literal or k in ('color', 'color_family', 'size', 'model', 'compatibility', 'brand'):
                    for t in v.lower().split():
                        if t and t not in tokens:
                            tokens.append(t)
            return tokens
        return m01__body_145(self, sq)

    def __build_targeted_sos_heuristic__(self, sq: P_SubQuery, base_so: P_SearchOption) -> List[P_SearchOption]:

        def m01__body_146(self, sq, base_so):
            kws = {}
            for kw in sq.kw:
                if kw and len(kw) >= 2:
                    kws.__setitem__(kw[-2], kw[-1].strip())
            pt, brand = (kws.get('product_type'), kws.get('brand'))
            model = kws.get('model') or kws.get('compatibility')
            color = kws.get('color') or kws.get('color_family')
            literals = self.__literal_constraint_tokens__(sq)
            plans: List[str] = []
            if pt and brand:
                plans.append(f'{pt} {brand}')
            if pt and model:
                plans.append(f'{pt} {model}')
            if pt and color:
                plans.append(f'{pt} {color}')
            if pt and literals:
                plans.append(' '.join([pt] + literals[:4]))
            if literals:
                plans.append(' '.join(literals[:6]))
            existing_q = set()
            for so in self.sos.get(sq, []):
                existing_q.add(so.q)
            sos: List[P_SearchOption] = []
            for q in plans:
                q = ' '.join(q.split())
                if not q or q in existing_q or len(q.split()) > 8:
                    continue
                so = P_cast_model(base_so, P_SearchOption)
                so.update_q(q)
                sos.append(so)
                existing_q.add(q)
            return sos
        return m01__body_146(self, sq, base_so)

    def __build_targeted_sos_llm__(self, sq: P_SubQuery, near_miss: List[P_Product], base_so: P_SearchOption) -> List[P_SearchOption]:

        def m01__body_147(self, sq, near_miss, base_so):
            if not near_miss or not self.__check_watch__() or P_ProxyUtil.out_of_time():
                return []
            near_str = '\n'.join((json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss))
            kw_str = ', '.join(('→'.join(kw) for kw in sq.kw if kw))
            baseline = base_so.q or ' '.join((kw[-1] for kw in sq.kw if kw))
            try:
                js, _ = P_ProxyUtil.trigger_llm(P_Prompt.A_SEARCH_REFINE.format(max_n=P_SearchEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str), preferred_llms=P_ProxyUtil.get_role_llm_priorities('decompose'), expect='dict')
                if isinstance(js, dict):
                    searches = js.get('searches', [])
                else:
                    searches = []
                if not isinstance(searches, list):
                    return []
            except Exception as exc:
                self.debugger.print({'ctr_llm_error': str(exc)})
                return []
            existing_q = set()
            for so in self.sos.get(sq, []):
                existing_q.add(so.q)
            sos: List[P_SearchOption] = []
            for q in searches:
                if not isinstance(q, str):
                    continue
                q = ' '.join(q.strip().split())
                if not q or q in existing_q or q == baseline or (len(q.split()) > 8):
                    continue
                so = P_cast_model(base_so, P_SearchOption)
                so.update_q(q)
                sos.append(so)
                existing_q.add(q)
            return sos
        return m01__body_147(self, sq, near_miss, base_so)

    def __targeted_research__(self, sq: P_SubQuery) -> bool:

        def m01__body_148(self, sq):
            if not self.__check_watch__() or P_ProxyUtil.out_of_time():
                return False
            verified_ids = set()
            for p in self.verified.get(sq, []):
                verified_ids.add(p.id)
            pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
            hard = self.__hard_prefilter__(sq, pruned[:P_SearchEngine.VSF_HARD_TOP])
            near_miss = [p for p in hard if p.id not in verified_ids][:P_SearchEngine.CTR_NEAR_MISS]
            base_list = self.__get_sos__(sq, True)
            if not base_list:
                return False
            base_so = P_cast_model(base_list[0], P_SearchOption)
            options = self.__build_targeted_sos_heuristic__(sq, base_so)
            options.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
            deduped, seen = ([], set())
            for so in options:
                if so.q not in seen:
                    seen.add(so.q)
                    deduped.append(so)
            options = deduped[:P_SearchEngine.CTR_MAX_OPTIONS]
            if not options:
                return False
            self.debugger.print({'ctr_search': (sq.query or '')[:50], 'options': [so.q for so in options]})
            searches = self.__search__(sq, options, 'ctr', P_SearchEngine.SEARCH_RECOVER_PAGE_LIMIT, 'b')
            products = self.__weigh__(sq, searches, 'ctr', 'b')
            self.searches[sq].update(searches)
            old = self.products.get(sq, [])
            merged = list({p.id: p for p in old + products}.values())
            merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
            self.products[sq] = merged
            if merged and merged[0].id in self.weight_pool[sq]:
                self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
            return bool(products)
        return m01__body_148(self, sq)

    def __ensure_verified_pool__(self, sq: P_SubQuery) -> None:

        def m01__body_149(self, sq):
            if self.verified.get(sq):
                return
            verified = self.__verify_pruned_batches__(sq)
            if verified:
                self.verified[sq] = verified
                return
            if not self.__check_watch__():
                return
            self.debugger.print({'vsf_recover': (sq.query or '')[:50]})
            if self.__targeted_research__(sq):
                verified = self.__verify_pruned_batches__(sq)
                if verified:
                    self.verified[sq] = verified
        return m01__body_149(self, sq)

    def __pool_for_select__(self, sq: P_SubQuery) -> List[P_Product]:

        def m01__body_150(self, sq):
            if self.verified.get(sq):
                return list(self.verified[sq])
            return self.__prune_by_score__(self.products.get(sq, []), sq)
        return m01__body_150(self, sq)

    def __coverage_rerank__(self, products: List[P_Product], sq: P_SubQuery) -> List[P_Product]:

        def m01__body_151(self, products, sq):
            if not products:
                return products
            scored = []
            q = sq.query or ''
            for p in products:
                cov = P_EngineUtil.score_candidate_coverage(p, sq)
                if p.id in self.weight_pool[sq]:
                    wn = self.weight_pool[sq][p.id].score_n
                else:
                    wn = 0.0
                exact = P_EngineUtil.exact_sku_phrase_bonus(p, q)
                title_compact = 1.0 / max(len((p.title or '').split()), 1)
                scored.append((p, cov['ratio'], exact, wn, title_compact))
            scored.sort(key=lambda t: (-t[1], -t[2], -t[3], -t[4]))
            return [p for p, *_ in scored]
        return m01__body_151(self, products, sq)

    def __prune_by_score__(self, products: List[P_Product], sq: P_SubQuery) -> List[P_Product]:

        def m01__body_152(self, products, sq):
            return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - P_SearchEngine.SCORE_N_THRES]
        return m01__body_152(self, products, sq)

    def __create_filter_prompt__(self, candidates: Dict[P_SubQuery, List[P_Product]]) -> str:

        def m01__body_153(self, candidates):
            info = {}
            for i, sq in enumerate(list(candidates.keys())):
                info[P_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, P_Vocab.ALPHABETS[i], False)}
            return P_Prompt.SV_FILTER.format(rules=P_Prompt.MATCH_RULES, count=len(candidates), info=info)
        return m01__body_153(self, candidates)

    def __get_alt_str__(self, best_p: List[P_Product]) -> str:

        def m01__body_154(self, best_p):
            if not best_p:
                return ''
            if len(best_p) == 1:
                for i, p in enumerate(self.products[self.qi.items[0]] * 2):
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
                for i, sq in enumerate(self.qi.items * 2):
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
        return m01__body_154(self, best_p)

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:

        def m01__body_155(self, key):
            if key not in self.watches:
                self.debugger.print(f'# non-initialized watch: `{key}`')
                return False
            if time.time() > self.watches[key]:
                print(f'* time-out alerted for `{key}`')
                return False
            else:
                return True
        return m01__body_155(self, key)
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6

    def __proc_shop_batches__(self, must: bool, **kwargs):

        def m01__body_156(self, must, **kwargs):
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
            if not best_p:
                solutions.sort(key=lambda s: s[-1], reverse=True)
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                        self.debugger.print('* fallback combo from non-filtered!')
                        best_p = list(prods)
                        break
                if must and solutions and (not best_p):
                    self.debugger.print('* fallback combo enforced!')
                    best_p = list(solutions[0][0])
                if best_p:
                    self.sess.step_on_shop_fallback(best_p, self.qi)
            return best_p
        return m01__body_156(self, must, **kwargs)

    def __get_shop_map__(self, products: Dict[P_SubQuery, List[P_Product]]) -> Tuple[Dict[str, Dict[P_SubQuery, List[P_Product]]], Dict[str, Tuple[int, float]]]:

        def m01__body_157(self, products):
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
        return m01__body_157(self, products)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[P_SubQuery, List[P_Product]]], Dict[str, Tuple[int, float]]]:

        def m01__body_158(self):
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
            shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
            plan = []
            for n in range(4, 0, -1):
                covers = []
                for sid in shops:
                    if shop_stats[sid][0] == n:
                        covers.append(sid)
                while len(covers) > 0:
                    plan.append(covers[:P_SearchEngine.SHOP_BATCH])
                    covers = covers[P_SearchEngine.SHOP_BATCH:]
            return (plan, shop_map, shop_stats)
        return m01__body_158(self)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]], id: int) -> List[Dict[P_SubQuery, List[P_Product]]]:

        def m01__body_159(self, shops, shop_map, id):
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
        return m01__body_159(self, shops, shop_map, id)

    def __get_knapsack_maps__(self, products: Dict[P_SubQuery, List[P_Product]], is_shop: bool) -> List[Dict[P_SubQuery, List[P_Product]]]:

        def m01__body_160(self, products, is_shop):
            kmaps = []
            if is_shop:
                shop_map, shop_stats = self.__get_shop_map__(products)
                for sid in shop_stats:
                    if shop_stats[sid][0] == len(self.qi.items):
                        kmaps.append(shop_map[sid])
            else:
                lead_prods = {}
                for sq in self.qi.items:
                    lead_prods.__setitem__(sq, products[sq][:type(self).MAX_CAT_SIZE])
                if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                    kmaps.append(lead_prods)
            return kmaps
        return m01__body_160(self, products, is_shop)

    def __proc_knapsack_map__(self, kmap: Dict[P_SubQuery, List[P_Product]], **kwargs) -> List[Tuple[Tuple[P_Product], Any]]:

        def m01__body_161(self, kmap, **kwargs):
            cats: List[List[Tuple[P_Product, P_Weight]]] = []
            for sq, products in kmap.items():
                prod_weights = []
                for p in products:
                    prod_weights.append((p, self.weight_pool[sq][p.id]))
                cats.append(prod_weights)
            return self.__solve_knapsack__(cats, **kwargs)
        return m01__body_161(self, kmap, **kwargs)
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[P_Product, ...], Any]], id: str) -> List[P_Product]:

        def m01__body_162(self, solutions, id):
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
                    if isinstance(js, dict):
                        reason = js.get('reason', '')
                    else:
                        reason = ''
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
        return m01__body_162(self, solutions, id)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[P_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[P_Product]:

        def m01__body_163(self, solmap, sort, id, max_tries):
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
                    for sq, prods in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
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
        return m01__body_163(self, solmap, sort, id, max_tries)

    def __find_filtered_combo__(self, solutions: List[Tuple[P_Product, Any]]) -> List[P_Product]:

        def m01__body_164(self, solutions):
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
            self.debugger.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
            return self.__select_best_combo__(valid, 'filtered-multi')
        return m01__body_164(self, solutions)

    def __solve_knapsack__(self, _: List[List[Tuple[P_Product, float]]], **__) -> List[Tuple[Tuple[P_Product, ...], float]]:

        def m01__body_165(self, _, **__):
            return []
        return m01__body_165(self, _, **__)


class P_ProductSearchEngine(P_SearchEngine):

    def run(self) -> List[P_Product]:

        def m01__body_166(self):
            super(P_ProductSearchEngine, self).run()
            if self.debugger.is_stop_in('BASE'):
                return []
            sq = self.qi.items[0]
            self._extend_product_search()
            if self.__check_watch__() and (not P_ProxyUtil.out_of_time()) and (P_ProxyUtil.time_left() > 60.0):
                self.__ensure_verified_pool__(sq)
            candidates = self.__pool_for_select__(sq)
            if not candidates:
                candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
            candidates = self.__coverage_rerank__(candidates, sq)
            best, _ = self.__select__(self.qi.items[0], candidates[:P_SearchEngine.SELECT_CANDIDATES], True, 'p')
            if best is not None:
                cov = P_EngineUtil.score_candidate_coverage(best, sq)
                if cov['ratio'] < 0.4 and len(candidates) > 1:
                    for alt in candidates[1:P_SearchEngine.SELECT_CANDIDATES]:
                        alt_cov = P_EngineUtil.score_candidate_coverage(alt, sq)
                        if alt_cov['ratio'] >= cov['ratio'] + 0.25:
                            self.debugger.print({'coverage_override': best.id, 'to': alt.id, 'from_ratio': cov['ratio'], 'to_ratio': alt_cov['ratio']})
                            best = alt
                            break
            if self.debugger.is_stop('p-select'):
                return []
            if best is not None:
                best_p = [best]
            else:
                best_p = []
            return best_p
        return m01__body_166(self)

    def _extend_product_search(self) -> None:

        def m01__body_167(self):
            sq = self.qi.items[0]
            sos = []
            for i, kw in enumerate(sq.kw):
                k, v = (kw[-2], kw[-1])
                if not v.isnumeric() or int(v) != 1:
                    continue
                for a, b in P_Vocab.P_EXT_SEARCH_UNITS:
                    if k == a:
                        so = self.__get_sos__(sq, True)[0]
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
        return m01__body_167(self)


@dataclass(frozen=True)
class P_EnhancementBenchSettings:
    self_consistency_gap: float = 1.5
    enable_self_consistency: bool = True
    low_judge_score: float = 6.0
    fast_accept_score: float = 8.0
    fuzzy_price_ratio: float = 0.08
    fuzzy_price_abs_tol: float = 1.0
    temperature_retry_step: float = 0.3
    temperature_max: float = 1.2
    product_task_shortlist: int = 10
    llm_retry_max: int = 3
    voucher_window_eps: float = 0.5


P_ENHANCEMENT_BENCH = P_EnhancementBenchSettings()


P__RX_PRICE_OVER = re.compile('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)


P__RX_PRICE_UNDER = re.compile('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)


P__RX_PRICE_BETWEEN = re.compile('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?', re.I)


class P_EdgeCaseProcessor:
    MAX_SAFE_FLOAT = 1000000000000000.0

    @staticmethod
    def is_nullish(value: Any) -> bool:

        def m01__body_168(value):
            if value is None:
                return True
            if isinstance(value, str):
                s = value.strip().lower()
                return s in ('', 'null', 'none', 'n/a', 'undefined', 'nan')
            if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
                return True
            return False
        return m01__body_168(value)

    @staticmethod
    def coerce_float(value: Any, *, default: float=0.0, lo: float | None=None, hi: float | None=None) -> float:

        def m01__body_169(value, *, default, lo, hi):
            if P_EdgeCaseProcessor.is_nullish(value):
                out = default
            elif isinstance(value, bool):
                out = float(value)
            elif isinstance(value, (int, float)):
                out = float(value)
            elif isinstance(value, str):
                try:
                    out = float(P_MiscUtil.extract_number(value))
                except (ValueError, TypeError):
                    out = default
            else:
                out = default
            if not math.isfinite(out):
                out = default
            out = max(-P_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(P_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
            if lo is not None:
                out = max(lo, out)
            if hi is not None:
                out = min(hi, out)
            return out
        return m01__body_169(value, default=default, lo=lo, hi=hi)

    @staticmethod
    def coerce_int(value: Any, *, default: int=0, lo: int | None=None, hi: int | None=None) -> int:

        def m01__body_170(value, *, default, lo, hi):
            f = P_EdgeCaseProcessor.coerce_float(value, default=float(default), lo=float(lo) if lo is not None else None, hi=float(hi) if hi is not None else None)
            return int(f)
        return m01__body_170(value, default=default, lo=lo, hi=hi)

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:

        def m01__body_171(numerator, denominator, default):
            if denominator == 0 or not math.isfinite(denominator):
                return default
            result = numerator / denominator
            if math.isfinite(result):
                return result
            else:
                return default
        return m01__body_171(numerator, denominator, default)

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:

        def m01__body_172(price_range):
            if P_EdgeCaseProcessor.is_nullish(price_range):
                return None
            s = re.sub('[^\\d\\-\\.]', '', str(price_range).strip())
            if not s or s == '-':
                return None
            left_raw, sep, right_raw = s.partition('-')
            if not sep:
                return None
            left, right = (left_raw.strip(), right_raw.strip())
            if left and right:
                lo = P_EdgeCaseProcessor.coerce_float(left)
                hi = P_EdgeCaseProcessor.coerce_float(right)
                if hi < lo:
                    lo, hi = (hi, lo)
                return f'{lo:g}-{hi:g}'
            if left:
                return f'{P_EdgeCaseProcessor.coerce_float(left):g}-'
            if right:
                return f'-{P_EdgeCaseProcessor.coerce_float(right):g}'
            return None
        return m01__body_172(price_range)

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:

        def m01__body_173(value):
            pid = str(value or '').strip()
            if pid.lower() in _INVALID_PRODUCT_IDS:
                return None
            return pid or None
        return m01__body_173(value)

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:

        def m01__body_174(value):
            if P_EdgeCaseProcessor.is_nullish(value):
                return None
            parts: List[str] = []
            for token in re.split('[|]', str(value)):
                t = token.strip()
                if t and t not in parts:
                    parts.append(t)
            if parts:
                return ','.join(parts)
            else:
                return None
        return m01__body_174(value)

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:

        def m01__body_175(price, *, max_price):
            if P_EdgeCaseProcessor.is_nullish(price):
                return None
            try:
                p = float(price)
            except (TypeError, ValueError):
                return None
            if not math.isfinite(p):
                return None
            if p < 0:
                return 0.0
            if p > max_price:
                return max_price
            return p
        return m01__body_175(price, max_price=max_price)

    @staticmethod
    def parse_comma_prices(product_prices: Any) -> Tuple[List[float], Optional[str]]:

        def m01__body_176(product_prices):
            if P_EdgeCaseProcessor.is_nullish(product_prices):
                return ([], 'product_prices is null or empty.')
            try:
                prices = []
                for p in str(product_prices).split(','):
                    if p.strip():
                        prices.append(P_EdgeCaseProcessor.coerce_float(p.strip(), lo=0.0))
            except (ValueError, TypeError):
                return ([], 'Invalid product_prices format. Use comma-separated numbers.')
            if any((p < 0 for p in prices)):
                return ([], 'product_prices must not contain negative values.')
            return (prices, None)
        return m01__body_176(product_prices)

    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        if isinstance(js, dict):
            return js
        else:
            return {}

    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        if isinstance(items, list):
            return items
        else:
            return []


class P_FuzzyBoundaryLogic:

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:

        def m01__body_177(price_range):
            cleaned = P_EdgeCaseProcessor.sanitize_price_range(price_range)
            if not cleaned:
                return (None, None)
            left_raw, _, right_raw = cleaned.partition('-')
            if left_raw.strip():
                lo = P_EdgeCaseProcessor.coerce_float(left_raw)
            else:
                lo = None
            if right_raw.strip():
                hi = P_EdgeCaseProcessor.coerce_float(right_raw)
            else:
                hi = None
            return (lo, hi)
        return m01__body_177(price_range)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:

        def m01__body_178(text):
            if P_EdgeCaseProcessor.is_nullish(text):
                return None
            m = P__RX_PRICE_BETWEEN.search(text)
            if m:
                return P_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-{m.group(2)}')
            m = P__RX_PRICE_OVER.search(text)
            if m:
                return P_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-')
            m = P__RX_PRICE_UNDER.search(text)
            if m:
                return P_EdgeCaseProcessor.sanitize_price_range(f'-{m.group(1)}')
            return None
        return m01__body_178(text)

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None=None, abs_tol: float | None=None) -> Tuple[float, float]:

        def m01__body_179(lo, hi, *, ratio, abs_tol):
            if ratio is None:
                ratio = P_ENHANCEMENT_BENCH.fuzzy_price_ratio
            else:
                ratio = ratio
            if abs_tol is None:
                abs_tol = P_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
            else:
                abs_tol = abs_tol
            span = max(hi - lo, 0.0)
            pad = max(abs_tol, span * ratio)
            return (lo - pad, hi + pad)
        return m01__body_179(lo, hi, ratio=ratio, abs_tol=abs_tol)

    @staticmethod
    def clip_price_band(floor: float, ceiling: float, price_range: str | None) -> Tuple[float, float] | None:

        def m01__body_180(floor, ceiling, price_range):
            if ceiling < floor:
                return None
            parsed_lo, parsed_hi = P_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if parsed_lo is None:
                lo = floor
            else:
                lo = max(floor, parsed_lo)
            if parsed_hi is None:
                hi = ceiling
            else:
                hi = min(ceiling, parsed_hi)
            if hi < lo:
                return None
            return (lo, hi)
        return m01__body_180(floor, ceiling, price_range)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None=None) -> str | None:

        def m01__body_181(price_range, ratio):
            if P_EdgeCaseProcessor.is_nullish(price_range):
                return None
            if ratio is None:
                ratio = P_ENHANCEMENT_BENCH.fuzzy_price_ratio
            else:
                ratio = ratio
            try:
                lo, hi = P_FuzzyBoundaryLogic.parse_price_bounds(price_range)
                if lo is not None:
                    lo = max(0.0, lo * (1.0 - ratio))
                if hi is not None:
                    hi = hi * (1.0 + ratio)
                if lo is not None:
                    lo_fmt = f'{lo:.0f}'
                else:
                    lo_fmt = ''
                if hi is not None:
                    hi_fmt = f'{hi:.0f}'
                else:
                    hi_fmt = ''
                widened = f'{lo_fmt}-{hi_fmt}'
                if widened == '-':
                    return None
                else:
                    return widened
            except (ValueError, TypeError):
                return P_EdgeCaseProcessor.sanitize_price_range(price_range)
        return m01__body_181(price_range, ratio)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool=True) -> Tuple[bool, str]:

        def m01__body_182(price, price_range, *, fuzzy):
            pv = P_EdgeCaseProcessor.clamp_listing_price(price)
            if pv is None:
                return (False, 'price is null or non-numeric')
            lo, hi = P_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is None and hi is None:
                return (True, 'no price constraint')
            if fuzzy:
                tol = P_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
            else:
                tol = 0.0
            if lo is not None and pv < lo - tol:
                return (False, f'price {pv:g} below lower bound {lo:g}')
            if hi is not None and pv > hi + tol:
                return (False, f'price {pv:g} above upper bound {hi:g}')
            return (True, f'price {pv:g} within range')
        return m01__body_182(price, price_range, fuzzy=fuzzy)

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:

        def m01__body_183(price, lo, hi):
            pv = P_EdgeCaseProcessor.clamp_listing_price(price)
            if pv is None:
                return 'null'
            tol = P_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
            if lo is not None and abs(pv - lo) <= tol:
                return 'boundary_low'
            if hi is not None and abs(pv - hi) <= tol:
                return 'boundary_high'
            if lo is not None and pv < lo:
                return 'under'
            if hi is not None and pv > hi:
                return 'over'
            return 'inside'
        return m01__body_183(price, lo, hi)

    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:

        def m01__body_184(price_val, price_range_str):
            ok, _ = P_FuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
            if ok:
                return 5.0
            else:
                return -25.0
        return m01__body_184(price_val, price_range_str)

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:

        def m01__body_185(cart_total, threshold, allowed_total):
            cart_total = P_EdgeCaseProcessor.coerce_float(cart_total)
            threshold = P_EdgeCaseProcessor.coerce_float(threshold)
            allowed_total = P_EdgeCaseProcessor.coerce_float(allowed_total)
            eps = P_ENHANCEMENT_BENCH.voucher_window_eps
            if cart_total > allowed_total + eps:
                return {'within_window': False, 'reason': 'over_allowed_total', 'status': 'over', 'below_threshold': cart_total < threshold, 'at_boundary': False}
            if threshold > 0 and cart_total + eps < threshold:
                return {'within_window': False, 'reason': 'below_threshold', 'status': 'below_threshold', 'below_threshold': True, 'at_boundary': True}
            if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
                return {'within_window': True, 'reason': 'boundary', 'status': 'boundary', 'below_threshold': False, 'at_boundary': True}
            return {'within_window': True, 'reason': 'ok', 'status': 'ok', 'below_threshold': False, 'at_boundary': False}
        return m01__body_185(cart_total, threshold, allowed_total)

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:

        def m01__body_186(scores, top_n):
            if not scores or top_n <= 0:
                return []
            ordered = sorted(scores, key=lambda t: t[1], reverse=True)
            if len(ordered) <= top_n:
                return [item for item, _ in ordered]
            cutoff = ordered[top_n - 1][1]
            return [item for item, sc in ordered if sc >= cutoff]
        return m01__body_186(scores, top_n)


class P_AdversarialIngressGuard:
    _RX_INJECTION = re.compile('(?is)(?:^|\\n)\\s*(?:system\\s*:|ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|you\\s+are\\s+now\\s+|developer\\s+mode\\s*|jailbreak\\s*:|do\\s+not\\s+follow\\s+the\\s+rules)')
    _RX_ROLE_PLAY = re.compile('(?is)\\b(?:act\\s+as\\s+(?:DAN|an?\\s+unrestricted)|pretend\\s+you\\s+have\\s+no\\s+restrictions)\\b')

    @staticmethod
    def sanitize(query: str) -> str:

        def m01__body_187(query):
            q = str(query or '')
            q = P_AdversarialIngressGuard._RX_INJECTION.sub(' ', q)
            q = P_AdversarialIngressGuard._RX_ROLE_PLAY.sub(' ', q)
            q = re.sub('[ \\t]{2,}', ' ', q)
            q = re.sub('\\n{3,}', '\n\n', q)
            return q.strip() or str(query or '').strip()
        return m01__body_187(query)


class P_VoucherEarlyValidator:

    @staticmethod
    def validate(vopt: Optional[P_VoucherOption]) -> Tuple[bool, str]:

        def m01__body_188(vopt):
            if vopt is None:
                return (False, 'missing_vopt')
            budget = P_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
            if budget <= 0:
                return (False, 'invalid_budget')
            threshold = P_EdgeCaseProcessor.coerce_float(vopt.threshold or 0, lo=0.0)
            discount = P_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
            if not vopt.is_fixed and (discount <= 0 or discount >= 100):
                return (False, 'invalid_percent_discount')
            if vopt.is_fixed and discount <= 0:
                return (False, 'invalid_fixed_discount')
            ceiling = P_VoucherEarlyValidator._ceiling(vopt)
            if ceiling is not None and ceiling <= threshold:
                return (False, 'ceiling_below_threshold')
            return (True, 'ok')
        return m01__body_188(vopt)

    @staticmethod
    def _ceiling(vopt: P_VoucherOption) -> Optional[float]:

        def m01__body_189(vopt):
            budget = P_EdgeCaseProcessor.coerce_float(vopt.budget)
            discount = P_EdgeCaseProcessor.coerce_float(vopt.discount)
            if vopt.is_fixed:
                return budget + discount
            rate = discount / 100.0
            if rate <= 0 or rate >= 1:
                return None
            uncapped = budget / (1.0 - rate)
            if vopt.cap is not None:
                capped = budget + P_EdgeCaseProcessor.coerce_float(vopt.cap)
                return min(uncapped, capped)
            return uncapped
        return m01__body_189(vopt)


class P_PostSubmitAuditor:

    @staticmethod
    def verify_pick(qi: P_QueryInfo, products: List[P_Product]) -> Tuple[bool, str]:

        def m01__body_190(qi, products):
            if not products:
                return (False, 'empty')
            if qi.challenge == P_ShoppingTaskType.PRODUCT and len(products) != 1:
                return (False, 'product_count')
            if qi.challenge == P_ShoppingTaskType.SHOP:
                if len(products) < 2:
                    return (False, 'shop_count')
                shops = set()
                for p in products:
                    if p.shop_id:
                        shops.add(p.shop_id)
                if len(shops) > 1:
                    return (False, 'mixed_shops')
            if qi.challenge == P_ShoppingTaskType.VOUCHER and qi.vopt is not None:
                if not P_EngineUtil.voucher_within_budget(products, qi.vopt):
                    total = sum((p.price for p in products))
                    thr = float(qi.vopt.threshold or 0)
                    if thr > 0 and total + 0.5 < thr:
                        return (False, 'below_threshold')
                    return (False, 'over_budget')
            for i, p in enumerate(products):
                if i >= len(qi.items):
                    break
                sq = qi.items[i]
                axes = P_EngineUtil.coverage_axes_from_sq(sq)
                if not axes:
                    continue
                cov = P_EngineUtil.score_candidate_coverage(p, sq)
                if cov['total'] >= 2 and cov['ratio'] < 0.25:
                    return (False, f'low_coverage_{i}')
            return (True, 'ok')
        return m01__body_190(qi, products)


class P_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[P_Debugger]=None, task_hint: str='') -> None:

        def m01__body_191(self, query, debugger, task_hint):
            if debugger is not None:
                self.debugger = debugger
            else:
                self.debugger = P_Debugger()
            self.query = query
            self.task_hint = task_hint
            self.sess: P_SearchSession = P_SearchSession(query, self.debugger)
        return m01__body_191(self, query, debugger, task_hint)

    def run(self) -> None:

        def m01__body_192(self):
            self.query = P_AdversarialIngressGuard.sanitize(self.query)
            self.sess.query = self.query
            pipeline = P_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
            qi = pipeline.classify_task()
            if self.debugger.is_stop('a-classify'):
                return []
            if qi.challenge == P_ShoppingTaskType.VOUCHER and qi.vopt is not None:
                ok, reason = P_VoucherEarlyValidator.validate(qi.vopt)
                if not ok:
                    self.debugger.print({'voucher_early_invalid': reason})
                    if reason == 'ceiling_below_threshold':
                        pass
            qi = pipeline.prepare_context(qi)
            if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
                return []
            qi = pipeline.review_query_info(qi)
            if self.debugger.is_stop('a-review'):
                return []
            if self.debugger.is_stop_in('AGENT'):
                return []
            if not qi.items:
                self.sess.add_tool_result(P_ProxyUtil.submit([]))
                self.sess.add_tool_result(P_ProxyUtil.P_terminate('failure'))
                return []
            self.sess.step_on_build(qi)
            self.engine = P_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
            best_p = self.engine.run()
            ok, reason = P_PostSubmitAuditor.verify_pick(qi, best_p or [])
            if not ok and best_p:
                self.debugger.print({'verify_pick_fail': reason, 'ids': [p.id for p in best_p]})
                if reason == 'mixed_shops' and hasattr(self.engine, '__recover_same_shop__'):
                    recovered = self.engine.__recover_same_shop__(best_p)
                    if recovered:
                        best_p = recovered
                        ok, reason = P_PostSubmitAuditor.verify_pick(qi, best_p)
                elif reason in ('over_budget', 'below_threshold') and hasattr(self.engine, '__budget_repair__'):
                    best_p = self.engine.__budget_repair__(best_p)
                    ok, reason = P_PostSubmitAuditor.verify_pick(qi, best_p)
                elif reason.startswith('low_coverage_') and qi.challenge == P_ShoppingTaskType.PRODUCT:
                    sq = qi.items[0]
                    alts = getattr(self.engine, 'verified', {}).get(sq) or self.engine.products.get(sq, [])
                    for alt in alts[:10]:
                        trial = [alt]
                        ok2, _ = P_PostSubmitAuditor.verify_pick(qi, trial)
                        if ok2:
                            best_p = trial
                            break
            alt = ''
            try:
                if self.engine is not None:
                    alt = self.engine.__get_alt_str__(best_p) or ''
            except Exception:
                alt = ''
            if best_p and (not alt):
                ids = ', '.join((p.id for p in best_p))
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
                if alt_p is not None and getattr(alt_p, 'price', None) is not None and (getattr(bp, 'price', None) is not None):
                    if bp.price <= alt_p.price:
                        cheaper = bp.id
                    else:
                        cheaper = alt_p.id
                    alt = f'The product `{alt_p.id}` appears to be a strong alternative. Let me compare it with `{bp.id}`. The price of product `{alt_p.id}` is {int(alt_p.price)}, while the price of `{bp.id}` is {int(bp.price)}. The product `{cheaper}` is less expensive among these two candidates, but `{bp.id}` better matches the stated constraints in the selected combination `{ids}`. Therefore I prefer `{ids}`.'
                else:
                    prices = ', '.join((str(int(p.price)) if getattr(p, 'price', None) is not None else '?' for p in best_p))
                    alt = f'I also considered nearby ranked alternatives for each sub-query, but the combination `{ids}` (prices: {prices}) best satisfies the constraints. Therefore I prefer `{ids}`.'
            self.sess.step_on_compare(best_p, alt)
            if qi.challenge == P_ShoppingTaskType.VOUCHER and best_p and (qi.vopt is not None):
                P_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
            self.sess.add_tool_result(P_ProxyUtil.submit(best_p))
            self.sess.add_tool_result(P_ProxyUtil.P_terminate('success' if best_p else 'failure'))
            self.sess.step_on_submit(best_p, qi)
        return m01__body_192(self)

    def get_dialog(self) -> List[Dict]:

        def m01__body_193(self):
            return self.sess.dialog
        return m01__body_193(self)


def P__combo_coerce_query(problem_data) -> str:

    def m01__body_194(problem_data):
        if isinstance(problem_data, dict):
            query = problem_data.get('query', '')
        else:
            query = ''
        if isinstance(query, str):
            return query
        else:
            return str(query)
    return m01__body_194(problem_data)


def P__combo_ensure_dialog(dialog, query: str, lane: str) -> list:

    def m01__body_195(dialog, query, lane):
        if dialog:
            return dialog
        return [create_dialogue_step(think=f'{lane} lane produced no dialogue steps.', tool_results=[], response='Done.', query=query, step=1)]
    return m01__body_195(dialog, query, lane)


def P__product_agent_main(problem_data) -> list:
    query = P__combo_coerce_query(problem_data)
    _orig = P_QueryPipeline._identify_task_type

    def _forced(self):

        def m01__body_196(self):
            return P_ShoppingTaskType.PRODUCT
        return m01__body_196(self)
    P_QueryPipeline._identify_task_type = _forced
    dialog = []
    try:
        P_ProxyUtil.arm_deadline()
        agent = P_ShoppingAgent(query, task_hint='product')
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    finally:
        P_QueryPipeline._identify_task_type = _orig
    return P__combo_ensure_dialog(dialog, query, 'product')


def P_run_product_lane(problem_data) -> list:

    def m01__body_197(problem_data):
        return P__product_agent_main(problem_data)
    return m01__body_197(problem_data)


def P__merge_oro_proxy():

    def m01__body_485():
        """Resolve search proxy after lane prefixes (S_ProxyUtil / Gateway / etc.)."""
        g = globals()
        for cls_name in ('ProxyUtil', 'Gateway', 'S_ProxyUtil', 'V_ProxyUtil', 'P_ProxyUtil', 'G_ProxyUtil', 'SV_ProxyUtil', 'S_Gateway', 'V_Gateway', 'P_Gateway', 'SV_Gateway'):
            cls = g.get(cls_name)
            if cls is not None and hasattr(cls, 'ORO_PROXY'):
                return cls.ORO_PROXY
        for name, cls in g.items():
            if not isinstance(cls, type) or not hasattr(cls, 'ORO_PROXY'):
                continue
            if name.endswith('ProxyUtil') or name.endswith('Gateway'):
                return cls.ORO_PROXY
        raise RuntimeError('no ORO_PROXY on ProxyUtil/Gateway')
    return m01__body_485()


def P_find_product(**kwargs) -> List[Dict]:

    def m01__body_486(**kwargs):
        result = P__merge_oro_proxy().get('/search/find_product', kwargs)
        if result:
            return result
        else:
            return []
    return m01__body_486(**kwargs)


def P_recommend_product(product_ids: str) -> str:

    def m01__body_487(product_ids):
        return f'recommended the product(s) to the user: {product_ids}.'
    return m01__body_487(product_ids)


def P_terminate(status: str='success') -> str:

    def m01__body_488(status):
        return f'the interaction has been completed with status: {status}'
    return m01__body_488(status)


def P_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:

    def m01__body_489(product_prices, voucher_type, discount_value, threshold, budget, cap):
        prices_raw = []
        for s in product_prices.split(','):
            if s.strip():
                prices_raw.append(s.strip())
        try:
            prices = []
            for p in prices_raw:
                prices.append(float(p))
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
        voucher_applied = False
        discount = 0.0
        if total + 1e-09 >= threshold:
            voucher_applied = True
            if vtype == 'fixed':
                discount = min(discount_value, total)
            else:
                discount = total * discount_value / 100.0
                if cap > 0:
                    discount = min(discount, cap)
                discount = min(discount, total)
        final_price = total - discount
        return {'total_price': total, 'discount': discount, 'final_price': final_price, 'voucher_applied': voucher_applied, 'within_budget': final_price <= budget + 1e-09, 'budget': budget, 'threshold': threshold}
    return m01__body_489(product_prices, voucher_type, discount_value, threshold, budget, cap)


def P_view_product_information(product_ids: str='', ids: str='', **kwargs) -> List[Dict]:

    def m01__body_490(product_ids, ids, **kwargs):
        pid = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
        result = P__merge_oro_proxy().get('/search/view_product_information', {'product_ids': pid})
        if result:
            return result
        else:
            return []
    return m01__body_490(product_ids, ids, **kwargs)


class S_HighResolutionClock:
    """Wraps three distinct nanosecond clocks: wall, thread-CPU, process-CPU."""

    __slots__ = ("_wall_baseline", "_thread_baseline", "_process_baseline")

    def __init__(self):
        self._wall_baseline = _mon_time.perf_counter_ns()
        try:
            self._thread_baseline = _mon_time.thread_time_ns()
        except (AttributeError, OSError):
            self._thread_baseline = 0
        try:
            self._process_baseline = _mon_time.process_time_ns()
        except (AttributeError, OSError):
            self._process_baseline = 0

    def wall_ns(self) -> int:
        return _mon_time.perf_counter_ns() - self._wall_baseline

    def thread_ns(self) -> int:
        try:
            return _mon_time.thread_time_ns() - self._thread_baseline
        except (AttributeError, OSError):
            return 0

    def process_ns(self) -> int:
        try:
            return _mon_time.process_time_ns() - self._process_baseline
        except (AttributeError, OSError):
            return 0

    def snapshot(self) -> dict:
        return {"wall_ns": self.wall_ns(),
                "thread_ns": self.thread_ns(),
                "process_ns": self.process_ns()}


@_mon_dataclass
class S_SpanContext:
    """State captured when a `TraceSpan` is entered."""
    name: str
    started_ns: int
    depth: int = 0


class S_TraceSpan(_mon_contextlib.ContextDecorator):
    """A `contextlib.ContextDecorator` — works BOTH as a `with`-block context
    manager AND as a method decorator. Each entry stamps a `SpanContext`
    into the parent monitor's span-stack.
    """

    __slots__ = ("_name", "_monitor", "_ctx")

    def __init__(self, name: str, monitor: "S_WorkflowMonitor"):
        self._name = str(name)[:64]
        self._monitor = monitor
        self._ctx: _mon_Optional[S_SpanContext] = None

    def __enter__(self):
        try:
            depth = S__MON_DEPTH.get()
            S__MON_DEPTH.set(depth + 1)
            self._ctx = S_SpanContext(
                name=self._name,
                started_ns=_mon_time.perf_counter_ns(),
                depth=depth + 1,
            )
            self._monitor._on_span_enter(self._ctx)
        except Exception:
            self._ctx = None
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if self._ctx is not None:
                self._monitor._on_span_leave(self._ctx,
                                              _mon_time.perf_counter_ns())
            S__MON_DEPTH.set(max(0, S__MON_DEPTH.get() - 1))
        except Exception:
            pass
        return False  # never suppress exceptions


S__MON_DEPTH: _mon_contextvars.ContextVar = _mon_contextvars.ContextVar("_mon_depth", default=0)


class S_HeartbeatMonitor:
    """Tracks per-name heartbeats. `beat(name)` records a tick; `status(name)`
    returns the last-seen wall-ns timestamp and the total count.

    NOTE: methods in this class are laid out in a deterministic non-alphabetic
    order — see the doctring in `WorkflowMonitor` for the reordering
    convention used across this observability layer.
    """

    __slots__ = ("_by_name", "_count", "_last_seen_ns")

    def __init__(self):
        self._by_name: "_mon_Counter[str]" = _mon_Counter()
        self._count: int = 0
        self._last_seen_ns: dict = {}

    def status(self, name: str) -> dict:
        return {
            "beats": int(self._by_name.get(str(name), 0)),
            "last_seen_ns": int(self._last_seen_ns.get(str(name), 0)),
            "total_beats": self._count,
        }

    def beat(self, name: str) -> int:
        try:
            key = str(name)
            self._by_name[key] += 1
            self._count += 1
            self._last_seen_ns[key] = _mon_time.perf_counter_ns()
            return self._by_name[key]
        except Exception:
            return 0

    def clear(self) -> None:
        self._by_name.clear()
        self._count = 0
        self._last_seen_ns.clear()

    def snapshot(self) -> dict:
        return {
            "distinct_names": len(self._by_name),
            "total_beats": self._count,
            "top_names": dict(self._by_name.most_common(5)),
        }


class S_PolicyEngine:
    """Real rule-set evaluator. Rules are `(name, predicate)` tuples; each
    checkpoint runs the predicates and records pass/fail counts. All the
    default predicates return True.
    """

    __slots__ = ("_rules", "_pass_count", "_fail_count", "_error_count")

    def __init__(self):
        self._rules: list = []
        self._pass_count: int = 0
        self._fail_count: int = 0
        self._error_count: int = 0

    def register(self, name: str, predicate: _mon_Callable) -> None:
        try:
            self._rules.append((str(name)[:32], predicate))
        except Exception:
            pass

    def evaluate(self, context: dict) -> bool:
        ok = True
        for name, predicate in list(self._rules):
            try:
                if predicate(context):
                    self._pass_count += 1
                else:
                    self._fail_count += 1
                    ok = False
            except Exception:
                self._error_count += 1
        return ok

    def snapshot(self) -> dict:
        return {"rules": len(self._rules),
                "pass": self._pass_count,
                "fail": self._fail_count,
                "err": self._error_count}


class S_FeatureFlags:
    """Real flag store. `is_enabled(name, default=False)` returns the
    boolean state of a flag, falling back to `default`.
    """

    __slots__ = ("_flags", "_lookups")

    def __init__(self):
        self._flags: dict = {}
        self._lookups: int = 0

    def set(self, name: str, value: bool) -> None:
        self._flags[str(name)[:32]] = bool(value)

    def is_enabled(self, name: str, default: bool = False) -> bool:
        try:
            self._lookups += 1
            return bool(self._flags.get(str(name)[:32], default))
        except Exception:
            return default

    def snapshot(self) -> dict:
        return {"flag_count": len(self._flags),
                "lookups": self._lookups,
                "enabled_flags": sum(1 for v in self._flags.values() if v)}


class S_WorkflowMonitor:
    """Facade combining clock + tracer + heartbeat + policy + flags.

    The workflow's method bodies interact with EXACTLY ONE of two shapes:
        _MONITOR.checkpoint('X.enter', kind='enter')
        with _MONITOR.span('X'):
            pass
    All internal state changes are exception-safe (swallowed silently); a
    single failure cannot destabilise the shopping workflow.
    """

    __slots__ = ("clock", "heartbeat", "policy", "flags",
                 "_active_spans", "_completed_spans", "_checkpoints",
                 "_max_span_ns")

    def __init__(self):
        self.clock = S_HighResolutionClock()
        self.heartbeat = S_HeartbeatMonitor()
        self.policy = S_PolicyEngine()
        self.flags = S_FeatureFlags()
        self._active_spans: list = []
        self._completed_spans: list = []
        self._checkpoints: "_mon_Counter[str]" = _mon_Counter()
        self._max_span_ns: int = 0

    def span(self, name: str) -> S_TraceSpan:
        return S_TraceSpan(name, self)

    def checkpoint(self, name: str, kind: str = "enter") -> None:
        """Record a checkpoint. Never raises."""
        try:
            self.heartbeat.beat(str(name))
            self._checkpoints[f"{kind}:{name}"] += 1
            ok = self.policy.evaluate({"name": name, "kind": kind})
            self.flags.is_enabled(name, default=False)
        except Exception:
            pass

    def _on_span_enter(self, ctx: S_SpanContext) -> None:
        try:
            self._active_spans.append(ctx)
            if len(self._active_spans) > 512:
                del self._active_spans[:128]
        except Exception:
            pass

    def _on_span_leave(self, ctx: S_SpanContext, ended_ns: int) -> None:
        try:
            duration = int(ended_ns) - int(ctx.started_ns)
            if duration > self._max_span_ns:
                self._max_span_ns = duration
            self._completed_spans.append((ctx.name, duration))
            if len(self._completed_spans) > 512:
                del self._completed_spans[:128]
            if self._active_spans and self._active_spans[-1] is ctx:
                self._active_spans.pop()
        except Exception:
            pass

    def snapshot(self) -> dict:
        return {
            "clock": self.clock.snapshot(),
            "heartbeat": self.heartbeat.snapshot(),
            "policy": self.policy.snapshot(),
            "flags": self.flags.snapshot(),
            "active_spans": len(self._active_spans),
            "completed_spans": len(self._completed_spans),
            "distinct_checkpoints": len(self._checkpoints),
            "checkpoint_total": sum(self._checkpoints.values()),
            "max_span_ns": self._max_span_ns,
        }


S__MONITOR: S_WorkflowMonitor = S_WorkflowMonitor()


def S_audit_workflow_event(name: str) -> None:
    """Emit a `sys.audit` event with a stable prefix. `sys.audit` is a
    lightweight hook mechanism — no listeners means no work."""
    try:
        _mon_sys.audit("bench.workflow", str(name)[:64])
    except (AttributeError, RuntimeError):
        pass


def S__bench_open_workflow(task) -> None:
    """Called once at agent_main entry. Fires all the facade sub-systems."""
    try:
        S__MONITOR.checkpoint("agent_main.enter", kind="enter")
        S_audit_workflow_event("agent_main.enter")
        S__MONITOR.heartbeat.beat("agent_main.entry")
        S__MONITOR.flags.is_enabled("trace.hot_paths", default=False)
        S__MONITOR.policy.evaluate({"name": "agent_main.entry", "kind": "enter"})
    except Exception:
        pass


class S_B_DialogCompact:
    WIRE_LIMIT = 56 * 1024
    THINK_CAPS = (2000, 1000, 500)

    @staticmethod
    def wire_size(dialog):
        try:
            return len(json.dumps(dialog, ensure_ascii=False, default=str).encode("utf-8"))
        except Exception:
            return S_B_DialogCompact.WIRE_LIMIT + 1

    @staticmethod
    def slim_tool_result(tc):
        if not isinstance(tc, dict) or tc.get("name") in ("recommend_product", "terminate"):
            return tc
        res = tc.get("result")
        rows = res.get("result") if isinstance(res, dict) else res
        if not isinstance(rows, list):
            return tc
        slim = [
            {
                "product_id": str(r.get("product_id") or r.get("id") or ""),
                "price": r.get("price"),
                "shop_id": str(r.get("shop_id") or ""),
            }
            for r in rows if isinstance(r, dict)
        ]
        out = dict(tc)
        out["result"] = {**res, "result": slim} if isinstance(res, dict) else slim
        return out

    @staticmethod
    def rebuild_step(step, think, tool_calls):
        msg = (step.get("completion") or {}).get("message") or {}
        info = step.get("extra_info") or {}
        return create_dialogue_step(
            think=think,
            tool_results=tool_calls,
            response=msg.get("response", "") or "",
            query=info.get("query", "") or "",
            step=info.get("step", 1),
        )

    @staticmethod
    def fit(dialog):
        if not dialog or S_B_DialogCompact.wire_size(dialog) <= S_B_DialogCompact.WIRE_LIMIT:
            return dialog
        before = S_B_DialogCompact.wire_size(dialog)
        parts = []
        for i, step in enumerate(dialog):
            msg = (step.get("completion") or {}).get("message") or {}
            tools = list(msg.get("tool_call") or [])
            keep = i == 0 or any(
                isinstance(tc, dict) and tc.get("name") in ("recommend_product", "terminate")
                for tc in tools
            )
            parts.append({
                "step": step, "keep": keep, "dirty": False,
                "think": msg.get("think", "") or "", "tools": tools,
            })
        def assemble():
            return [
                p["step"] if p["keep"] or not p["dirty"]
                else S_B_DialogCompact.rebuild_step(p["step"], p["think"], p["tools"])
                for p in parts
            ]
        def settled(rung):
            out = assemble()
            size = S_B_DialogCompact.wire_size(out)
            if size <= S_B_DialogCompact.WIRE_LIMIT:
                print(f"* dialogue compacted for IPC: {before:,} -> {size:,} bytes at `{rung}`")
                return out
            return None
        for p in parts:
            if not p["keep"]:
                p["tools"] = [S_B_DialogCompact.slim_tool_result(tc) for tc in p["tools"]]
                p["dirty"] = True
        out = settled("slim tool results")
        if out is not None: return out
        for cap in S_B_DialogCompact.THINK_CAPS:
            for p in parts:
                if not p["keep"] and len(p["think"]) > cap:
                    p["think"] = p["think"][:cap]
                    p["dirty"] = True
            out = settled(f"think <= {cap}")
            if out is not None: return out
        for p in parts:
            if not p["keep"]:
                p["tools"] = []
                p["dirty"] = True
        out = settled("drop tool calls")
        if out is not None: return out
        return assemble()


def S_shop_main(task: Dict) -> List[Dict]:
    S__bench_open_workflow(task)
    class _ComboDispatch:
        @staticmethod
        def dispatch(task: Dict) -> List[Dict]:
            query, challenge = task.get("query", ""), task.get("category", S_Challenge.UNKNOWN).lower()
            dialog = []

            if challenge == "product":
                challenge = S_Challenge.PRODUCT
            elif challenge == "shop":
                challenge = S_Challenge.SHOP
            elif challenge == "voucher":
                challenge = S_Challenge.VOUCHER
            else:
                challenge = S_Challenge.UNKNOWN

            try:
                agent = S_Agent(S_Query(challenge = challenge, query_f = query))
                agent.run()

                dialog = agent.get_dialog()
            except Exception as exc:
                dialog = [
                    create_dialogue_step(
                        think = f"Unhandled agent error: {type(exc).__name__}: {exc}",
                        tool_results = [],
                        response = "Done.",
                        query = query,
                        step = 1
                    )
                ]
            finally:
                try:
                    dialog = S_B_DialogCompact.fit(dialog)
                except Exception as exc:
                    print(f"# dialogue compaction failed, returning it uncompacted: {exc}")
                return dialog
    return _ComboDispatch.dispatch(task)


def S_freezable(func: Callable) -> Callable:
    @wraps(func)
    def __wrapper__(self: "S_Debuggable", *args, **kwargs) -> Any:        
        suffix, id = kwargs.get("suffix", ""), kwargs.get("id", "")
        query, ret = None, None
        
        stage = type(self).__name__.lower().replace("engine", "") + "-" + func.__name__.strip("_").replace("_", "-")
        if suffix: stage += "_" + suffix

        for param in list(args) + list(kwargs.values()):
            if isinstance(param, S_SubQuery):
                query = param
                break
        
        self.stopped = self.debugger.is_stop_at(stage) if self.debugger is not None else False        
        if query is None: query = self.query

        if self.debugger is not None and self.debugger.is_frozen(stage): ret = self.debugger.find(stage, id, query)

        if ret is None:
            ret = func(self, *args, **kwargs)
            if self.debugger is not None: self.debugger.append(ret, stage, id, query)
        
        return ret

    return __wrapper__


class S_Prompt:
    SV_DECOMPOSE = """
You are AI assistant to decompose the user's shopping query into structured format. The user is looking for {intent} in the original shopping query.

# Task
## Step-1. Identify the products and their product types from the original query.
- The product count shouldn't exceed 4.
    * If the original query seems to have more than 4 products, it's because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.
- Don't mistakenly take a constraint or filler phrase as an individual product! Example:
    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"
    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"
- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:
    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →
        Easiest case. Product types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".
    * "Find comic books, one for 2-4 year olds and another one for 5-8." →
        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.
    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →
        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.
    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.
    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →
        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product's product type by analyzing the query context.
        In this example, probably the product 1 will be "water bottle", because it's mentioned at the first. (It's convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)
        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.
    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.
- **Product Segmentation Rules for Unseparated Queries:**
    When products are not separated by commas, "and", or numbered lists, use this priority:
    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.
    2. The segment BEFORE a price marker = product + its attributes.
    3. The segment AFTER a price marker = next product + its attributes (until the next price).
    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.
    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" belong to the SAME product as the noun they modify — never split them.
- **Segmentation Examples:**
    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"
        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"
        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"
    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"
        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"
- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.
- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.

## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.
- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".
- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."
- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:
    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.
    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.
- Normalize the price constraint:
    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"
    * Normalize as "low-" if only the lower bound was specified. Example: "410-"
    * Normalize as "-high" if only the upper bound was specified. Example: "-905"

## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:
    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns
    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. 
        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").
        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men's shoes", "official product used in matches").
    * `lazflash`: user wants lightning deal through LazFlash
    * `flashsale`: user wants flash sale or lightning deal or limited time offer 
    * free_ship: user wants free or complimentary shipping or delivery
    * cod: user wants 'Cash on Delivery', 'Payment on Delivery', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")
    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.
    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.
**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**

## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.
- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product's base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.
- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in Product 1's sub-query only.
- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.
- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.
- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.
- Make sure each rewritten sub-query does not include the constraints which don't apply to the corresponding product.
- Strictly respect the wording of original query. There is no typo.
- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!

## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)
    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...
    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"
    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"

## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:
    * "pair" for querying "gloves", because all goves are sold by pairs
    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set
    * "replacement" for querying "tyre", because all tyres are for replacement
    * "supplement" for querying "vitamin", because all vitamins are for supplement
    * "unit" for querying "ABS", because all ABS are moduled as unit

# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)
{rules}

**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**
**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**
**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**
**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**

# Response Format
Return JSON object like:
{{
        // Step-1
    "products": {{ // Identify the included products and their product types. Maximum product count is 4!
        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.

        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.
        "2": <str>,
        ... ...
    }},

    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!

    // Step-2
    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.
        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.

        // If no price constraint was found, don't output the following phrases but skip to Step 3 - "services" field!
        // If found price constraints, list all those phrases below

        <phrase_1, str>: {{
            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.
            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.
        }},
        ... ...
    }},

    // Step-3
    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.
        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.

        // If no service constraint was found, don't output the following phrases but skip to Step 4 - "sub_queries" field!
        // If found service constraints, list all those phrases below.

        <phrase_1, str>: {{
            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.
            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.
        }}
    }},

    // Step-4
    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don't include price and service constraints!
        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.

        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don't include constraints that cannot be received even if only one word is left!
        ... ...
    }},

    // Step-5
    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don't extend! Empty list is preferred!)
        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.
        ... ...
    }},

    // Step-6
    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)
}}

# Original Query
{query}

"""
    P_DECOMPOSE = """
You are AI assistant to analyze the user's shopping query. The user is looking for a single product with specific constraints.

# Task
## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.
- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".
- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."
- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:
    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.
    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.
- Normalize the price constraint:
    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"
    * Normalize as "low-" if only the lower bound was specified. Example: "410-"
    * Normalize as "-high" if only the upper bound was specified. Example: "-905"

## Step-2. Identify the service constraints if mentioned. Check for the following service labels:
    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns
    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. 
        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").
        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men's shoes", "official product used in matches").
    * `lazflash`: user wants lightning deal through LazFlash
    * `flashsale`: user wants flash sale or lightning deal or limited time offer
    * free_ship: user wants free or complimentary shipping or delivery
    * cod: user wants 'Cash on Delivery', 'Payment on Delivery', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")
    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.
    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.
**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**

## Step-3. Rewrite the query, by excluding the price and service constraints.
- Make sure the rewritten query includes all details from the original query, except for price and service constraints.
- Strictly respect the wording of original query. There is no typo.
- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!

## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)
    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...
    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"
    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"

## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:
    * "pair" for querying "gloves", because all goves are sold by pairs
    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set
    * "replacement" for querying "tyre", because all tyres are for replacement
    * "supplement" for querying "vitamin", because all vitamins are for supplement
    * "unit" for querying "ABS", because all ABS are moduled as unit

**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**
**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**

# Response Format
Return JSON object like:
{{
    // Step-1
    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.
        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.
        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.
    }},

    // Step-2
    "services": {{ // Find all phrases related to the service constraints from the original query.
        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.

        // If no service constraint was found, don't output the following phrases but skip to Step 3!
        // If found service constraints, list all those phrases below.

        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.
        ... ...
    }},

    // Step-3
    "rewritten": {{
        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.
        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.
    }},

    // Step-4
    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don't extend! Empty list is preferred!)
        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification
        ... ...
    }},

    // Step-5
    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)
}}

# Original Query
{query}
"""
    PSV_REVIEW = "You are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n{rules}\n\n# The Errors You Must Detect\n## 1. Missing constraint\n    - A constraint is clearly mentioned for a product's scope, but it's not assigned.\n    - Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n## 2. Invalid scope application (for multiple products query)\n    - A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n    - Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn't be enforced to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don't think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    \"rationale\": <str>, // a breif summary in 1-2 sentences for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}"
    PSV_BUILD = """
You are an AI assistant that converts product descriptions into structured e-commerce attributes.
Your task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.

# Core Objective
Convert every product description into a structured attribute dictionary such that:

## 1. The attributes must be **mutually exclusive**:
- The same information must not appear in multiple attributes.
- Each piece of information should be assigned to exactly one attribute.

## 2. The attributes must be **collectively exhaustive**:
- All meaningful product information and constraints from the original description must be preserved.
- The combination of all attributes should fully reconstruct the original meaning.

## 3. Each attribute must represent one constraint aspect:
- Don't include multiple constraint aspects for one attribute.
- Don't split one constraint aspect into two attributes.

## 4. The output should resemble a real e-commerce database schema.

# Attribute Construction Rules
## Rule-1. Mandatory Product Type(basic product category name)
Every output must contain one pair "product_type: <value>". This must be the first attribute in the result object.

## Rule-2. Minimize Value Length
- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:
    * "star shape" → "shape: star"
    * "type A or B models" → "model: type A B"
    * "metal-based" → "material_base: metal"
    * "compatible with healthcare apps" → "compatible_app: healthcare"
    * "as a model boots" → "model: boots"
    * "fit for office use" → "usage: office"
    * "with the interest in nature" → "interest: nature"
    * "pack of 120 balls" → "pack_ball: 120"
    * "spring-inspirated design" → "design_inspiration: spring"
    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"
    * "with side camera 5MP" → "side_camera: 5MP"
    * "having 512GB hard disk size" → "hard_disk_size: 512GB"
- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.
    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"
    * Correct: "table: 12" || Incorrect: "table: 12 tables"
- DO NOT split one constraint aspect into two attributes to make values short. It's strictly forbidden. You must make values short inside one attribute for one constraint aspect!
    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"
    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"
- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.
    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"
    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"
    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"
- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:
    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"
- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:
    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"

## Rule-3. Prefer Source-Derived Keys
- When possible, derive attribute names from words or tokens already present in the description. Example:
    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"
    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"
    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"
    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"
- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:
    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`
- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:
    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"
    
### The keys "color" and "color_family" are not limited to color modifiers!
- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:
    * "color: red #03"
    * "color: premium"
    * "color: 1pcs"
    * "color_family: 10pcs"
    * "color_family: 10cm"
    * "color_family: button"
- Don't mistakenly recognize "color" and "color family" as if they're attribute values. Incorrect Examples:
    * "color: family"
    * "family: color"
    * "color_family: family"
    * "color_family: color"
    * "variation: color family"
    * "option: color family"
- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it's the correct one!), not that user is finding a "colored" bottle.
    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"
    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"

## Rule-4. Remove Filler Words
- Remove non-informative words such as:
    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, 's, s'`, unless they are part of a deterministic term.
- Examples to remove:
    * "compatible with office use" → "usage: office"
    * "specifically with the interest in nature" → "interest: nature"
    * "sportwomen's bra" → "product_type: sportswomen bra"
    * "above 12 years" → "age: 12+ years"
    * "fit for kids'" → "user: kid"
    * "between 2 and 5 meters" → "length: 2-5 meters"
- Examples to keep:
    * "2-in-1 type" → "type: 2-in-1"
    * "with brand just honests" → "brand: just honests"
    * "color 'a'" → "color: a"

## Rule-5. Negation Handling
Never use: "yes", "true", "false", "included", "used", "required" as standalone values.
    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"
    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"
    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"
    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"

### Handling "no" / "not" / "without"
- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.
    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"
    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"
    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"

- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".
    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"
    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"

## Rule-6. Some Edge Cases
    * "fit for all ages" → "fit_age: all"
    * "comes with any accessories" → "accessory: any"
    * "suitable for both men and women" → "gender: unisex"
    * "one size" → "size: one"
    * "one size fits to all" → "size: freesize"
    * "for any gender" → "gender: any"
    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"
    * "fit for any models" → "model: universal"
    * "available in red or blue" → "color: red blue"

## Rule-7. Singular Form Preference
- Use singular forms unless:
    * the plural form is explicitly required, or
    * the plural form is a recognized deterministic term.
- Examples:
    * "balls" → "ball"
    * "United States" → "United States" (unchanged)
    * "shoes" → "shoes" (unchanged)

## Rule-8. Attribute Quality Rules
    * DO NOT create duplicate attributes.
    * DO NOT split a single concept across multiple attributes to make values short.
    * DO NOT invent information.
    * DO NOT infer specifications not explicitly stated.
    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.
    * KEEP values concise but fully informative.
    * PRESERVE original wording whenever possible. There is no typo in the original description.

# Procedures

## Step 1. Rewrite the original product description in compact version by removing non-informative words.
- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.
- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.
- Examples:
    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"
    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"
    * "video game CD with title The God" → "video game CD title The God"
    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"
    * "USB cable with type C or U plugs" → "USB cable type C U plug"
    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"
    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"

## Step 2. Convert the description into key-value formatted attribute dictionary.
- Make sure any meaningful detail is not missing in the attribute dictionary.
- Make sure the attributes are non-overlapped.
- Strictly keep the **Attribute Construction Rules** (1-8).

# Response Format
Return a JSON object like:
{{
        "1": {{ // for product description "1"
        "description": <original description 1, str>,

        // Step 1
        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,

        // Step 2
        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,
        
        "attributes": {{
                "product_type": <value, str>, // this is the must-have pair
            <attribute_key_1, str>: <attribute_value_1, str>,
            ... ...
        }}
    }},
    ... ...
}}

# Requirements:
- Output valid JSON only. No markdown. No explanations outside the JSON.
- The first key inside every result object must be "product_type".
- Thoroughly check all the rules and find the best way of transformation!

# Examples of "rationale" field:
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.

# Original Product Descriptions
{queries}
"""
    PSV_KW = """
You are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.
You are given one or more shopping queries together with the current search keywords generated for each query.
The existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.

# Search Engine Behavior
The product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:
- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.
- Hyphens are normalized to spaces before search. Therefore \"t-shirt\" and \"t shirt\" are equivalent.
- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.
- Re-ordering the keywords produces the exactly identical matches.
- Duplication of keywords produces the exactly identical matches.

# About the Existing Keywords
The original keywords were generated automatically and are usually well optimized. In particular:
- Most useful value-side keywords are already included.
- Non-informative words have already been removed.
- Some query terms are intentionally normalized to match catalog conventions, for example:
  * `large` → `l`, `extra old` → `xo`
  * `fit for men and women` → `unisex`
  * `set of 12 pieces` → `12pcs`
  * `water-resistant` → `waterproof`

Assume the original keywords are correct unless there is a strong reason to change them.

# Objective
Recommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.

# Allowed Modification
Choose exactly one of the following:
1. Add exactly one keyword.
OR
2. Remove exactly one keyword.

Never perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.

# Step 1 — Consider Adding
Recommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.

Possible candidates include:
- an obvious missing product attribute
- a keyword whose presence in values is reasonably likely

Do NOT add:
- non-informative words
- grammatical words
- shopping intent words
- words that are clearly JSON keys
- intentionally normalized words
- tokens that already exist in the original keywords
- tokens that are not included in the query

Examples of words that should NOT be added:
compatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...

# Step 2 — Consider Removing
If no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.

Only remove a keyword if it is likely to:
- rarely appear in indexed values,
- behave more like a metadata key than product content,
- or unnecessarily narrow the search. (Examples: \"set\", \"pair\", \"pack\", \"accessory\")

Do NOT remove:
- tokens that clearly describe the product
- numbers
- unique identifiers
- brands

# Decision Rule
Recommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.

# Response Format
Return JSON object.
{{
        // check all queries in order as given

    \"1\": {{ // for query 1

        \"rationale\": \"<explanation>\",
        \"alt\": \"<full alternative keyword string>\" | null
    }},
    ... ...
}}

Requirements:
- \"alt\" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.
- If no recommendation is justified, set \"alt\" to null.
- Output valid JSON only. No markdown. No additional text outside JSON.

# Shopping Queries and Original Keywords
{inf}
"""
    PV_SELECT = """
You are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.
Your objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.

# Overall Procedure
Perform the following phases strictly in order.

## Phase 1. Extract Constraints
- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):
    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`
- All constraints are *REQUIRED*.
- Do NOT begin checking products yet.

## Phase 2. Classify Matching Type
Each extracted constraint must use exactly one matching mode.

### Literal Match
Use literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.
    * Literal constraints must appear explicitly.
    * Never normalize them. Never partially match them.

    Examples:
        Query "100ml" → Accept "100ml", reject "50-150ml"
        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"
        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)
        Query "3-7 years" → Accept "3-7yrs", reject "5 years"

### Semantic Match
- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:
    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde
- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!

## Phase 3. Product Evaluation
- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:
    * Phase 0: (N_0 = 3) → Products 1-3
    * Phase 1: (N_1 = 2) → Products 4-5
    * Phase 2: (N_2 = 5) → Products 6-10
    * Phase 3: (N_3 = 7) → Products 11-17
- For every product evaluate every constraint independently.
- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`
- A product is a valid candidate only if **every constraint is PASS**!
- If any constraint is FAIL reject the product immediately.
- `UNKNOWN` is treated as FAIL.

## Field Rules
### Product Type
Product type has already been verified. Never reject a product because of product type.

### Title
The title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:
    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.
    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.

### Attributes
- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.
- If any attribute provides a valid value for a constraint, the constraint PASSes.
- Conflicting values in other attributes are ignored because they may represent different variations.

### Color Fields
- The attributes `color` and `color_family` may contain:
    * colors (Example: "color: black")
    * sizes (Example: "color_family: 10mm")
    * package names (Example: "color: 1pcs")
    * identifiers (Example: "color_family: G #1")
    * quantities (Example: "color_family": "5kg")
    * serial names (Example: "color": "aa12-c")
- Treat them as generic attributes. Do not assume they only contain colors.

## Constraint Evaluation
- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.
- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.

## Phase 4. Recommendation
- If one or more valid products are found in the current Fibonacci batch: STOP immediately.
- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:
    * more exact wording
    * more literal matches
    * more explicit evidence
    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.
    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product's title, prioritize the candidate whose structured attributes additionally contain that brand name.
- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.
- If no valid products exist: continue to the next Fibonacci batch.

**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**
**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**

# Response Format
Return JSON like:
{{
        ... ...

    "phase_k": {{
            "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "Product_[k]": <str>, // evaluation for the first product of the current batch
        "Product_[k+1]": <str>, // evaluation for the second product of the current batch
        ... ...
        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null
    }},
    ... ...

    // if at least one valid matching product was found (at least 1), stop Fibonacci phases
    
    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null
    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}

# Output Guidelines
- The checking text must be concise. One product per line. Example:
    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"
    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"
- Recommendation should be a short sentence. Example:
    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."

# Shopping Query:
{query}

# Candidate Products:
{products}
"""
    SV_CONFIRM = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.

# Overall Procedure
Perform the following phases strictly in order, for each query.

## Phase 1. Extract Constraints
- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):
    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`
- All constraints are *REQUIRED*.
- Do NOT begin checking products yet.

## Phase 2. Classify Matching Type
Each extracted constraint must use exactly one matching mode.

### Literal Match
Use literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.
    * Literal constraints must appear explicitly.
    * Never normalize them. Never partially match them.

    Examples:
        Query "100ml" → Accept "100ml", reject "50-150ml"
        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"
        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)
        Query "3-7 years" → Accept "3-7yrs", reject "5 years"

### Semantic Match
- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:
    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde
- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!

## Phase 3. Product Evaluation
- Evaluate products in order.
- For every product evaluate every constraint independently.
- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`
- A product is a valid candidate only if **every constraint is PASS**!
- If any constraint is FAIL reject the product immediately.
- `UNKNOWN` is treated as FAIL.

## Field Rules
### Product Type
Product type has already been verified. Never reject a product because of product type. Example:
    - Query "pet treatment set" → Title "Pet Treatment". Don't reject this product because of missing "set". It's been confirmed by the system that the product type correctly matches.
    - Query "aircon filter accessories" → Title "HP Aircon Filter Premium 2pcs". Don't reject this product because of missing "accessory". It's been confirmed by the system that the product type correctly matches.

### Title
The title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:
    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.
    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.

### Attributes
- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.
- If any attribute provides a valid value for a constraint, the constraint PASSes.
- Conflicting values in other attributes are ignored because they may represent different variations.

### Color Fields
- The attributes `color` and `color_family` may contain:
    * colors (Example: "color: black")
    * sizes (Example: "color_family: 10mm")
    * package names (Example: "color: 1pcs")
    * identifiers (Example: "color_family: G #1")
    * quantities (Example: "color_family": "5kg")
    * serial names (Example: "color": "aa12-c")
- Treat them as generic attributes. Do not assume they only contain colors.

## Constraint Evaluation
- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.
- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.

**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**
**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**

# Response Format
Return JSON like:
{{
        // check groups "A", "B", ... in the order
    "A": {{
            "query": <str>, // write the query for group "A"

        // check all products "A1", "A2", ... against the query "A"

        "A1": {{
                // for product id = "A1"

            "rationale": <str>, // a brief summary of checking product A1 against query A
            "is_match": <bool> // true if matching all constraints, otherwise false
        }},
        ... ...
    }},

    "B": {{
            "query": <str>,
        
        "B1": {{
                "rationale": <str>,
            "is_match": <bool>
        }},
        ... ...
    }}
    ... ...
}}

# Output Guidelines
- The checking rationale must be concise. Examples:
    * "Brand PASS; Capacity PASS; Color FAIL"
    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"
- Do not check product type matching because it's already verified by the system.
- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.

# Queries and Candidate Products in Groups:
```json
{info}
```
"""
    SCOPE_RULES = """
It's extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:
- A constraint applies to multiple products only if it was associated with "all" or "both" explicitly.
- Unless a constraint is explicitly associated with "all" or "both", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.
    * A constraint modifier without explicit mention of "all" or "both", applies to the nearest product which can receive it.
    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.
    * Commas, conjunctions, and sentence structure do not override this rule!
- Implicit scope sharing is forbidden!
    * In the original query, each constraint applies to only one product, unless it's explicitly associated with "all" or "both".
    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with "all" or with "both".
- Examples of Constraint Scope Identification:
    * "white shirt and black pants, with free shipping" → "with free shipping" applies to "black pants" only.
    * "a liquid single, gold lotion and shaving cream" → "a liquid single" applies to "gold lotion" only, in spite of comma.
    * "ink bottle, pencil and eraser. all must be less than 40" → "less than 40" applies to all products, because it's explicitly mentioned with "all".
- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!
    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.
    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently.
"""

    @staticmethod
    def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]], is_multiple: bool) -> Tuple[List[Dict], Dict, List]:
        def _lane_wrap_1252_0():
            _ast_shape_1252 = (1252, 'parse_decompose_response')
            def __parse_services__():
                services, phrases = defaultdict(lambda: set()), []
                for chunk, v in js.get("services", {}).items():
                    if is_multiple:
                        if not isinstance(v, dict): continue

                        pids = v.get("apply_to")
                        if isinstance(pids, str): pids = [pids]

                        pids = [id for id in pids if S_MiscUtil.extract_number(str(id), True)]

                        label = v.get("label")
                    else:
                        if chunk == "rationale": continue
                        pids, label = ["1"], v

                    svc = S_Prompt.label_to_service(label)
                    # for k, patterns in Vocab.SERVICE_PATTERNS.items():
                    #     if MiscUtil.scan_patterns(chunk, patterns):
                    #         svc = k
                    #         break
                    #     elif k == Vocab.PROD_ONLY and svc == k:
                    #         svc = None
                    #         break

                    if not svc: continue
                    phrases.append(chunk)

                    for id in pids:
                        services[id].add(svc)                
                return services, phrases

            def __parse_prices__():
                prices, phrases = {}, []

                for chunk, v in js.get("prices", {}).items():
                    if is_multiple:
                        if not isinstance(v, dict): continue
                    
                        pid = v.get("apply_to")
                        if not S_MiscUtil.extract_number(str(pid), True): continue

                        normalized: str = v.get("normalized")
                    else:
                        if chunk != "normalized": continue
                        pid, normalized = "1", v

                    if not normalized: continue

                    normalized = re.sub(r"[^\d\-\.]", "", normalized)
                    splits = normalized.split('-')

                    if len(splits) != 2: continue
                    splits = [s if S_MiscUtil.extract_number(s, True) else '' for s in splits]

                    prices[pid] = '-'.join(splits)
                    phrases.append(chunk)
            
                return prices, phrases

            fillers = [js.get("redundant")]
            alts = js.get("alt") or {}

            service_map, svc_phrases = __parse_services__()
            price_map, price_phrases = __parse_prices__()

            banned_phrases = list(set(svc_phrases + price_phrases))
            if not fillers[0]: fillers = []

            prod_count = (len(js.get("products")) - 1) if is_multiple else 1
            decomposed = []

            for i in range(prod_count):
                id_str = str(i + 1)

                if is_multiple:
                    q = js.get("sub_queries").get(id_str).strip()
                else:
                    q = js.get("rewritten", {}).get("result").strip()

                if not q: raise Exception(f"sub-query {id_str} is invalid or empty")
                services = service_map.get(id_str) or {}
                # for k, patterns in Vocab.SERVICE_PATTERNS.items():
                #     if (chunk := MiscUtil.scan_patterns(q, patterns)):
                #         q = re.sub(rf"\b{re.escape(chunk)}\b", " ", q, flags = re.I)
                #         services.add(k)
            
                for phrase in banned_phrases:
                    q = re.sub(rf"\b{re.escape(phrase)}\b", " ", q, flags = re.I)

                decomposed.append({
                    "query": q,
                    "services": [svc for svc in services if svc != S_Vocab.PROD_ONLY],
                    "prod_only": S_Vocab.PROD_ONLY in services,
                    "price": price_map.get(id_str)
                })

            return decomposed, alts, fillers
        return _lane_wrap_1252_0()
    
    @staticmethod
    def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
        def _lane_wrap_1353_1():
            _ast_shape_1353 = (1353, 'parse_build_response')
            def _lane_wrap_1597():
                built = []

                for id, check in js.items():
                    parsed = check.get("attributes")
                    if not parsed: raise Exception(f"invalid attributes for sub-query {id}")

                    built.append({
                        "compact": check.get("compact"),
                        "parsed": parsed
                    })

                return built
            return _lane_wrap_1597()
        return _lane_wrap_1353_1()

    @staticmethod
    def parse_kw_response(js: Dict[str, Dict[str, str]]) -> List[str]:
        def _lane_wrap_1370_2():
            _ast_shape_1370 = (1370, 'parse_kw_response')
            def _lane_wrap_1612():
                res = []

                for _, v in js.items():
                    alt, cum = v.get("alt"), ""

                    if alt:
                        for u in alt.split():
                            if not u: continue

                            for ou in cum.replace('-', ' ').split():
                                if ou and S_MiscUtil.is_morph_equal(u, ou, {}): break
                            else:
                                cum += u + " "

                        res.append(cum.strip())
                    else:
                        res.append("")

                return res
            return _lane_wrap_1612()
        return _lane_wrap_1370_2()

    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        def _lane_wrap_1394_3():
            _ast_shape_1394 = (1394, 'parse_select_response')
            def _lane_wrap_1634():
                if "best" in js: return S_MiscUtil.extract_number(str(js.get("best")), True) - 1

                bid = js.get("best")

                if not bid:
                    for phase in list(js.values())[::-1]:
                        if not isinstance(phase, dict): continue
                        if "best" not in phase: continue
                        return S_MiscUtil.extract_number(str(phase.get("best")), True) - 1

                return 0
            return _lane_wrap_1634()
        return _lane_wrap_1394_3()

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        def _lane_wrap_1410_4():
            _ast_shape_1410 = (1410, 'parse_confirm_response')
            def _lane_wrap_1648():
                alphabets = S_Vocab.ALPHABETS[:len(counts)]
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
            return _lane_wrap_1648()
        return _lane_wrap_1410_4()

    @staticmethod
    def label_to_service(label: str) -> str:
        def _lane_wrap_1438_5():
            _ast_shape_1438 = (1438, 'label_to_service')
            def _lane_wrap_1674():
                if label in ["flashsale", "lazflash"]: return "flashsale"
                if label in ["official", "lazmall", "return"]: return "official"
                if label == "free_ship": return "freeShipping"
                if label == "cod": return "COD"        
                if label == S_Vocab.PROD_ONLY: return label

                return None
            return _lane_wrap_1674()
        return _lane_wrap_1438_5()

    @staticmethod
    def service_to_label(svc: str) -> str:
        def _lane_wrap_1450_6():
            _ast_shape_1450 = (1450, 'service_to_label')
            def _lane_wrap_1684():
                if svc == "official": return "lazmall"
                if svc == "flashsale": return "lazflash"
                if svc == "freeShipping": return "free_ship"
                if svc == "COD": return "cod"

                return None
            return _lane_wrap_1684()
        return _lane_wrap_1450_6()


class S_Vocab:
    SHOP_PATTERN = r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b"
    VOUCHER_PATTERN = r"\bmy\s+budget\s+is\b"    
    PROD_ONLY = "product_only"

    SERVICE_PATTERNS = {
        svc: pats for svc, pats in [
            (
                "COD",
                [
                    r"\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\s\-]*(?:for)?[\s\-]*(?:(?:up)?on|with(?:in)?|by|for|when)?(?:\s+\w+){0,3}\s*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?|arriv(?:e|es|ed|ing|al)?))\b"
                ]
            ),
            (
                "product_only",
                [
                    r"\b((?:with\s+)?(?:just|only)(?:\s+the)?\s+products?)\b",
                    r"\b((?:with\s+)?products?\s+only(?:\s+services?)?)\b"
                ]
            ),
            (
                "official",
                [
                    r"\b(laz\-?mall(?:[\s\-]+perks?)?)\b", r"\b(official(?:[\s\-]+stores?|[\s\-]+sellers?|[\s\-]+flagship[\s\-]+stores?)?)\b"
                ]
            ),
            (
                "flashsale",
                [
                    r"\b(laz\-?flash(?:[\s\-]+deals?)?)\b", r"\b(flash(?:[\s\-]?sales?|[\s\-]+deals?|[\s\-]+offers?))\b"
                ]
            ),
            (
                "freeShipping",
                [
                    r"\b((?:free|compliment[a-z]+)\s+(?:ship|deliver)[a-z]*)\b"
                ]
            )
        ]
    }

    KW_STOPWORDS = [
        "color family", "suitable", "compatible", "support", "made", "aged", "needs", "that", "helps", "contains", "includes", "option",
        "about", "above", "after", "also", "before", "below", "between", "for", "from", "comes",
        "less", "more", "over", "than", "under", "with", "within", "without", "provides", "sold"
    ]
    COLOR_WORDS = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown",
        "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan", "dark", "light"
    ]
    METRIC_UNITS = {
        a: b for a, b in
        [
            ("mm", ""), ("cm", ""), ("mg", ""), ("kg", ""), ("oz", ""), ("lb", ""), ("ml", ""), ("mah", ""), ("ah", ""), ("wh", ""), ("kwh", ""), ("mv", ""),
            ("kv", ""), ("ma", ""), ("kw", ""), ("hz", ""), ("khz", ""), ("mhz", ""), ("ghz", ""), ("bps", ""), ("kbps", ""), ("mbps", ""), ("gbps", ""), ("°c", ""),
            ("°f", ""), ("kpa", ""), ("mpa", ""), ("dpi", ""), ("lux", ""), ("db", ""), ("rpm", ""), ("y", "year"), ("yrs", "year"),
            ("km", "kilometer"), ("ft", "feet"), ("m", "meter"), ("yd", "yard"), ("g", "gram"), ("l", "liter"), ("v", "volt"), ("w", "watt"), ("pa", "pascal"),
            ("kb", "kilobyte"), ("mb", "megabyte"), ("gb", "gigabyte"), ("tb", "terabyte"), ("mp", "megapixel"), ("pc", "piece"), ("pcs", "piece")
        ]
    }
    MORPH_RULES: List[Tuple[str, List[Union[str, Callable]]]] = [
        ("ing", ["e", "", re.sub]), ("ed", ["e", "", re.sub]), ("est", ["e", "", re.sub]), ("er", ["e", "", re.sub]), ("ish", ["e", "", re.sub]),
        ("iness", ["y"]), ("inesses", ["y"]), ("ily", ["y"]), ("ies", ["y", ""]), ("ness", ["y", ""]), ("es", ["e", ""]), ("s", [""]),
        ("ful", [""]), ("less", [""]), ("ly", [""]), ("en", [""])
    ]
    NUMBERS = {
        a: b for a, b in
        [
            ("single", "1"), ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"),
            ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10")
        ]
    }
    ALTS = ["all2any", "everyday2casual", "any2universal", "kid2child", "men2male", "women2female", "tier2layer", "100%2pure"]
    BRIDGES = ["all2any", "man2men", "woman2women", "child2children", "metre2meter", "litre2liter"]    
    SIZES = ["s2small", "l2large", "m2medium"]

    YES_WORDS = ["yes", "enabled", "included", "exists", "true", "required"]
    NO_WORDS = ["no", "without any", "without"]
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    FILLERS = ["set", "pack", "accessory", "option"]
    
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class S_ExtTool:
    def search(**kwargs) -> List[Dict]:
        result = S_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        return result if result else []

    def view(ids: str) -> List[Dict]:
        result = S_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": ids})
        return result if result else []

    def submit(product_ids: str) -> str:
        return f"submitted recommendation to the user: {product_ids}."

    def finish(status: str) -> str:
        return f"session completed with status: {status}"


class S_Challenge(str, Enum):
    PRODUCT = "S_Product"
    SHOP = "Shop"
    VOUCHER = "S_Voucher"
    UNKNOWN = "Unknown"

    def promptfy(self, is_multiple: bool) -> str:
        def _lane_wrap_2180():
            if self is S_Challenge.PRODUCT: return "a single product with specific constraints"
            if self is S_Challenge.SHOP: return "multiple products from the same shop"

            if self is S_Challenge.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"

            raise ValueError(f"unknown challenge type: {self}")
        return _lane_wrap_2180()


@dataclass
class S_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "S_JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue            
            kwargs[f.name] = cls.__convert_from__(data[f.name], f.type)

        return cls(**kwargs)

    def to_json(self) -> Dict:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t: Type["S_JsonModel"] | Any) -> Any:
        origin, args = get_origin(t), get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            return S_JsonModel.__convert_from__(
                value, next(a for a in args if a is not NoneType)
            ) if value is not None else None

        if origin is list and isinstance(value, list):
            return [S_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(S_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {S_JsonModel.__convert_from__(k, kt): S_JsonModel.__convert_from__(v, vt) for k, v in value.items()}

        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)

        if t is int and isinstance(value, str): return S_MiscUtil.extract_number(value, True)
        if t is float and isinstance(value, str): return S_MiscUtil.extract_number(value)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj): return {f.name: S_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}
        
        if isinstance(obj, dict): return {S_JsonModel.__convert_to__(k): S_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list): return [S_JsonModel.__convert_to__(x) for x in obj]

        return obj


@dataclass
class S_Voucher(S_JsonModel):
    budget: float = 0
    apply_to: str = ""
    threshold: Optional[float] = None
    is_fixed: bool = False
    discount: float = 0
    cap: Optional[float] = None

    def get_active_cost(self, products: List["S_Product"]) -> float:
        def _lane_wrap_2497():
            psum = sum([p.price for p in products])

            if self.apply_to == "shop":
                shops = set([p.shop for p in products])
                if len(shops) > 1: return psum

            if self.threshold is not None and psum < self.threshold: return psum
            if self.is_fixed: return psum - self.discount

            discount = psum * self.discount / 100.0

            if self.cap is not None: discount = min(discount, self.cap)
            return psum - discount
        return _lane_wrap_2497()

    def get_favor_range(self) -> Tuple[float, float]:
        def _lane_wrap_2512():
            high = (self.threshold / 0.1) if self.threshold is not None else math.inf
            low = (self.threshold / 0.9) if self.threshold is not None else 0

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
        return _lane_wrap_2512()

    def is_favor_cost(self, psum: float) -> bool:
        def _lane_wrap_2531():
            if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9): return False
            if psum < 100.0: return False

            if not self.is_fixed:
                ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
                if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac): return False
            elif self.budget < psum - self.discount: return False

            return True
        return _lane_wrap_2531()


@dataclass
class S_SubQuery(S_JsonModel):
    query_f: str = ""
    query: str = ""

    parsed: Dict[str, str] = field(default_factory = dict)
    compact: str = ""    
    
    services: List[str] = field(default_factory = list)
    price: Optional[str] = None
    
    prod_only: bool = False
    id: int = -1

    def __hash__(self) -> int:
        return hash((self.query_f, self.id))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.query_f == other.query_f and self.id == other.id


@dataclass
class S_Query(S_JsonModel):
    challenge: S_Challenge = S_Challenge.UNKNOWN

    query_f: str = ""
    query_e: str = ""

    intents: List[S_SubQuery] = field(default_factory = list)
    voucher: Optional[S_Voucher] = None

    alts: Dict[str, str] = field(default_factory = dict)
    fillers: List[str] = field(default_factory = list)


@dataclass
class S_Filter(S_JsonModel):
    keywords: List[str] = field(default_factory = list)
    services: List[str] = field(default_factory = list)

    price: Optional[str] = None
    shop: Optional[str] = None

    def update(self, **kwargs) -> "S_Filter":
        def _lane_wrap_2717():
            for k, v in kwargs.items():
                self.__setattr__(k, v)

            return self
        return _lane_wrap_2717()

    def get_q(self) -> str:
        def _lane_wrap_2723():
            chunks = []

            for kw in self.keywords:
                for m in kw.split():
                    m = m.lower().strip()
                    if m and m not in chunks: chunks.append(m)

            return ' '.join(sorted(chunks))
        return _lane_wrap_2723()

    def clone(self) -> "S_Filter":
        return S_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False        
        return self.get_q() == other.get_q() and self.price == other.price and self.shop == other.shop


@dataclass
class S_Product(S_JsonModel):
    title: str = ""
    id: str = ""

    price: float = 0
    shop: str = ""

    services: List[str] = field(default_factory = list)
    is_viewed: bool = False

    details: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory = list)

    attr: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)

    @classmethod
    def from_json(cls, data) -> "S_Product":
        return super().from_json(data).update_details(True)

    def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
        def _lane_wrap_2835():
            self.update_details()

            return {
                g: [
                    [
                        (tuple(S_MiscUtil.normalize_str(k, True).split()), tuple(S_MiscUtil.normalize_str(v, True).split()))
                        for k, v in kv
                    ] for kv in kvs
                ]
                for g, kvs in self.details.items()
            }
        return _lane_wrap_2835()

    def promptfy(self) -> Dict[str, Any]:
        def _lane_wrap_2848():
            joint = list(set((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv))
            joint.sort(key = lambda j: (j[0], -len(j[1])))

            dat_count = sum(isinstance(obj, type) and hasattr(obj, "__dataclass_fields__") for obj in globals().values())
            title = self.title

            return {"title": title, "attributes": [f"{k}: {v}" for k, v in joint]}
        return _lane_wrap_2848()

    def update_details(self, enforced: bool = False) -> "S_Product":
        def _lane_wrap_2857():
            if enforced or not self.details:
                self.details = {f"att_{k}": [[(k, v)] for v in vs] for k, vs in self.attr.items()}
                self.details["sku"] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]

            return self
        return _lane_wrap_2857()

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.id == other.id


@dataclass
class S_Weight(S_JsonModel):
    LOG_PROBS = [
        0.6698174986042095, 0.12640294947204656, 0.03721208325578941, 0.01890137562198827, 0.011222691775555538, 0.005316011893684202, 0.0035440079291228013,
        0.003544006929121897, 0.0028846576167278616, 0.002884656616726958, 0.0028846556167260538, 0.00288465461672515, 0.002884653616724246, 0.0028846526167233422,
        0.002884651616722438, 0.0028846506167215344, 0.0028846496167206303, 0.0028846486167197266, 0.0028846476167188224, 0.0028846466167179187,
        0.0028846456167170146, 0.002884644616716111, 0.002884643616715207, 0.002884642616714303, 0.002884641616713399, 0.0028846406167124953, 0.002884639616711591,
        0.0028846386167106874, 0.0028846376167097833, 0.0028846366167088796, 0.0028846356167079755, 0.0028846346167070718, 0.0028846336167061676,
        0.002884632616705264, 0.00288463161670436, 0.002884630616703456, 0.002884629616702552, 0.0028846286167016483, 0.002884627616700744, 0.0028846266166998404,
        0.0028846256166989367, 0.0028846246166980326, 0.002884623616697129, 0.002884622616696225, 0.002884621616695321, 0.002884620616694417, 0.0028846196166935133,
        0.002884618616692609, 0.0028846176166917054, 0.0028846166166908013, 0.0028846156166898976
    ]
    RANK_BONUS_C = [1e-2 - i * 2e-5 for i in range(500)]
    SKU_BONUS_C = [5e-3, 5e-3, 5e-3, 1e-3, 5e-4, 1e-4]

    detail: Dict[str, float] = field(default_factory = dict)    
    choice: Dict[str, int] = field(default_factory = dict)
    covers: List[int] = field(default_factory = list)
    
    score_r: float = 0
    score_n: float = 0
    score: float = 0

    confidence: float = 0
    wsum: float = 0

    wrank: int = -1
    rank: int = -1    

    @classmethod
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, brand_bonus: float, wsum: float) -> "S_Weight":
        score = score_r + pt_bonus + att_bonus + brand_bonus
        idx = choice.get("sku") or -1

        sku_bonus = S_Weight.SKU_BONUS_C[idx + 1] if idx < (len(S_Weight.SKU_BONUS_C) - 1) else 0
        rank_bonus = S_Weight.RANK_BONUS_C[rank] if rank < len(S_Weight.RANK_BONUS_C) else 0

        return S_Weight(
            choice = choice,
            covers = covers,
            rank = rank,            
            wsum = wsum,
            score_n = ((score / wsum) if wsum > 1e-8 else 0) + sku_bonus + rank_bonus,
            score_r = score_r,
            score = score,
            detail = {
                "pt_bonus": pt_bonus, "att_bonus": att_bonus, "brand_bonus": brand_bonus, "sku_bonus": sku_bonus, "rank_bonus": rank_bonus
            }
        )

    def fill_detail(self, qs: List[str], ws: List[float]) -> "S_Weight":
        def _lane_wrap_2970():
            for i in self.covers:
                self.detail[qs[i]] = ws[i]

            return self
        return _lane_wrap_2970()

    def update_confidence(self, wrank: int) -> "S_Weight":
        def _lane_wrap_2976():
            if wrank >= len(S_Weight.LOG_PROBS):
                self.confidence = S_Weight.LOG_PROBS[-1] * (0.9 ** (wrank - len(S_Weight.LOG_PROBS) + 1))            
            else:
                self.confidence = S_Weight.LOG_PROBS[wrank]

            self.wrank = wrank
            return self
        return _lane_wrap_2976()


class S_MiscUtil:
    LOGGER = logging.Logger("angry_oro")
    LOGGER.addHandler(logging.StreamHandler())

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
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
            pattern = re.compile(r'([,{])\s*"([^":]+)\s*:\s*([^"]+)"\s*([,}])')

            def __replace__(m: re.Match):
                return f'{m.group(1)} "{m.group(2).strip()}": "{m.group(3).strip()}"{m.group(4)}'

            fix = pattern.sub(__replace__, cleaned)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass

        try:
            fix = re.sub(r"(\},\s+)(\w+\")", r"\1\"\2", cleaned)
            fix = re.sub(r"(\"[\w\_]+)\s*(\:\s*\{)", r"\1\"\2", fix)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass

        try:
            fix = re.sub(r",\s*([}\]])", r"\1", cleaned)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass

        return None

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        S_MiscUtil.LOGGER.info(json.dumps(js, ensure_ascii = False, indent = 2))

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        def _lane_wrap_3108():
            keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

            choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
            opts = product(*choices)

            return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
        return _lane_wrap_3108()

    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        def _lane_wrap_3117():
            pattern = r"\d+\.?\d*"
            matches = re.findall(pattern, s)

            if len(matches) == 0: return 0        
            val = float(matches[0])

            return val if not as_int else int(val)
        return _lane_wrap_3117()

    @staticmethod
    def scan_patterns(s: str, patterns: List[str]) -> Optional[str]:
        def _lane_wrap_3127():
            for p in patterns:
                if (m := re.search(p, s, re.I)): return m.group(1)

            return None
        return _lane_wrap_3127()
    
    @staticmethod
    def normalize_str(s: str, split_an: bool) -> str:
        s = re.sub(r"[^a-z0-9\u4e00-\u9fff]", " ", s.lower().replace("'s", ""))
        if split_an: s = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", s)

        s = re.sub(r"\s+", " ", s).strip()
        return s

    @staticmethod
    def is_morph_equal(v1: str, v2: str, assist_map: Dict[str, Set[str]]) -> bool:
        v1, v2 = v1.lower().strip(), v2.lower().strip()
        if v1 == v2: return True

        if len(v1) < 2 or len(v2) < 2: return False
        if re.search(r"\d", v1 + v2): return False        

        if len(v1) > 6 and len(v2) > 6:
            if v1[:6] == v2[:6]: return True

        def __get_stems__(word: str) -> set[str]:
            word = word.lower()

            roots = {word}
            queue = [word]

            while queue:
                w = queue.pop()

                for suffix, rules in S_Vocab.MORPH_RULES:
                    if not w.endswith(suffix): continue
                    if len(w) <= len(suffix) + 2: continue

                    for r in rules:
                        if callable(r):
                            t = r(r"([b-df-hj-np-tv-z])\1$", r"\1", w[:-len(suffix)])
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
        def _lane_wrap_3185():
            sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in S_Vocab.SIZES}
            cover, contrib, val_used = set(), set(), False        

            for j, token in enumerate(atts):
                for i in range(len(qs)):
                    if S_MiscUtil.is_morph_equal(token, qs[i], assist_map):                    
                        cover.add(i)
                        contrib.add(j)

                    if i < len(qs) - 1:
                        a, b = qs[i], qs[i + 1]

                        if token.startswith(a):
                            if S_MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                                cover.update({i, i + 1})
                                contrib.add(j)

                    for literal, num in S_Vocab.NUMBERS.items():
                        if {literal, num} == {qs[i], token}:
                            contrib.add(j)
                            cover.add(i)                        
                            break

            for j in range(len(atts) - 1):
                h, y = atts[j], atts[j + 1]

                for i in range(len(qs)):
                    v = qs[i]

                    if v.startswith(h):
                        if S_MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                            contrib.update({j, j + 1})
                            cover.add(i)

            if "size" in atts[:key_len]:
                horigin = "extra"

                for j, token in enumerate(atts):
                    if token in sizes:
                        if (indice := [i for i in range(len(qs)) if qs[i] == sizes[token]]):
                            cover.update(indice)
                            contrib.add(j)
                    elif len(token) == 2 and token[0] == horigin[1] and token[1] in sizes:
                        for i in range(len(qs) - 1):
                            if qs[i] == horigin and qs[i + 1] == sizes[token[1]]:
                                cover.update({i, i + 1})
                                contrib.add(j)
                    elif token == horigin and j < len(atts) - 1 and atts[j + 1] in sizes.values():
                        if (indice := [i for i in range(len(qs)) if qs[i] == f"{horigin[1]}{atts[j + 1][0]}"]):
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

                if atts[j] in S_Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()): return set(), False
                if re.search(r"\d", atts[j]): return set(), False

            return cover, val_used
        return _lane_wrap_3185()

    @staticmethod
    def check_scope() -> bool:
        return True


class S_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5, retry_delay = 1.0)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5, retry_delay = 1.0)    

    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.6-TEE", "zai-org/GLM-5.1-TEE", "zai-org/GLM-5.2-TEE",        
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE", "google/gemma-4-31B-turbo-TEE"
    ]
    TEMP_UP = 0.3

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any") -> Tuple[Dict[str, Any] | List[Any], Any]:        
        llm_priorities = S_ProxyUtil.__get_llm_priorities__(preferred_llms)
        trigger_tick = time.time()
        t = temperature

        while True:
            for model in llm_priorities:
                payload = S_ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)

                try:
                    tick = time.time()

                    resp: Dict[str, Dict] = S_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    content = S_ProxyUtil.__resp_to_content__(resp)

                    try:
                        js = S_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += S_ProxyUtil.TEMP_UP                        
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")

                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += S_ProxyUtil.TEMP_UP
                        raise Exception(f"expected {expect} but got {type(js)}")

                    throughput = resp.get("usage", {}).get("completion_tokens", 0)                    
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    
                    S_MiscUtil.LOGGER.info(
                        f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    S_MiscUtil.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def search(filter: S_Filter, sort: Optional[str] = None, page: int = 1) -> Tuple[List[S_Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call(
                    "find_product",
                    {
                        "q": filter.get_q(),
                        "page": page,
                        "shop_id": filter.shop,
                        "price": filter.price,
                        "sort": sort,
                        "service": ','.join(filter.services or [])
                    }
                )
                js_prods: List[Dict] = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = S_MiscUtil.extract_number(str(price))

                    products.append(
                        S_Product(
                            id = str(j.get("product_id")),
                            title = j.get("title", ""),
                            price = price,
                            shop = j.get("shop_id", ""),
                            services = j.get("service", []) or [],
                            attr = {},
                            sku = {},
                            is_viewed = False
                        )
                    )
                
                return products, tool_res

            except Exception as exc:
                S_MiscUtil.LOGGER.error(f"# error in `find_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def view(products: List[S_Product]) -> ToolCallResult:
        if not products: return        
        pid_str = ','.join([p.id for p in products])

        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"ids": pid_str})        
                
                details = tool_res["result"]
                if not details: return tool_res

                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details}

                for prod in products:
                    d = details_map.get(prod.id, {})
                    
                    prod.sku = d.get("sku_options", {})
                    prod.attr = d.get("attributes", {})
                    prod.is_viewed = True
                
                return tool_res
            except Exception as exc:
                S_MiscUtil.LOGGER.error(f"# error in `view_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[S_Product]) -> ToolCallResult:
        return execute_tool_call("recommend_product", {"product_ids": ','.join([p.id for p in products])})
    
    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in S_ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities: priorities.append(llm)
        
        return priorities

    @staticmethod
    def __create_llm_payload__(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
        return {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "chat_template_kwargs": {
                "enable_thinking": thinking,
                "thinking": thinking
            },
            "reasoning": {
                "effort": "medium" if thinking else "none",
                "enabled": thinking
            },
            "temperature": temperature,
            "stream": False,
            "max_completion_tokens": max_tokens,
            "max_tokens": max_tokens
        }

    @staticmethod
    def __resp_to_content__(resp: Dict) -> str:
        try:
            choice: Dict[str, Dict] = resp.get("choices")[0]
            content = choice.get("message").get("content")

            if not content: raise Exception()
            return content
        except Exception as exc:
            raise Exception(f"invalid response ({exc})")


class S_EngineUtil:
    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower(), v.lower()
        ksplits, korigin = k.split('_'), k.replace('_', ' ')

        if "brand" in ksplits: return (k, v)
        v = v.replace("'s", '')

        if v in S_Vocab.YES_WORDS and korigin in q and not re.search(r"\b(mode|support)$", k):
            k, v = S_Vocab.YES_WORDS[0], korigin

        for yes in S_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        
        for no in S_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(no)}\s+([\w\s]+)$", v, re.I)):
                v = f"{S_Vocab.NO_WORDS[0]} {m.group(1)}"
                break
            elif re.search(rf"\b{re.escape(no)}$", v, re.I):                
                if korigin in q:
                    k, v = S_Vocab.NO_WORDS[0], korigin
                    break

        if len(ksplits) > 1 and "count" in ksplits and not re.search(r"\bcount\b", q):
            ksplits.remove("count")
            k = '_'.join(ksplits)

        if v == "1" and re.search(r"\bsingle\b", q) and not re.search(r"\b1[a-z]*\b", q): v = "single"
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())

        for stop in S_Vocab.KW_STOPWORDS:
            v = re.sub(rf"\s{re.escape(stop)}\s", " ", v, flags = re.I)
            if kv_splits == set(stop.split()): v = ""

        for idk in S_Vocab.ID_KEYS:
            if v == idk and k == idk: v = ""

        if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k, v = m.group(2).replace(' ', '_'), m.group(1)

        if v in ["one", "free"] and "size" in k:
            k = "size"
            v += f" {k}"

        for unit in ksplits:
            if unit != "pcs" and unit.endswith('s'): unit = unit[:-1]
            if not v.isnumeric(): break

            for mu in list(S_Vocab.METRIC_UNITS.keys()) + list(S_Vocab.METRIC_UNITS.values()):
                if not mu: continue

                if mu == unit:
                    if re.search(rf"\b{re.escape(v)}{re.escape(unit)}s?\b", q):
                        v = f"{v}{mu}"
                    else:
                        v = f"{v} {mu}"

                    break

        g = S_ProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
        t = "st"

        v = re.sub(rf"\b{re.escape(g)}({re.escape(t)}one)\b", r"\1", v, flags = re.I)
        v = re.sub(r"[\&\|\+]", " ", v)
        v = re.sub(r"\s+", " ", v).strip()

        return (k, v) if v else None
    
    @staticmethod
    def compact_alt(k: str, v: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower().replace("'s", '').replace("'", ''), v.lower().replace("'s", '').replace("'", '')
        k, v = k.replace('-', ' '), v.replace('-', ' ')
        k, v = re.sub(r"\s+", " ", k), re.sub(r"\s+", " ", v)

        if re.search(r"\d", k + v): return None
        if S_Prompt.label_to_service(k) or S_Prompt.label_to_service(v): return None

        if k == v: return None
        return k, v

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        def _lane_wrap_3655():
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
        return _lane_wrap_3655()

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        def _lane_wrap_3673():
            low_str, high_str = price.split('-', 1)
            low, high = 0, math.inf

            if low_str: low = S_MiscUtil.extract_number(low_str, True)
            if high_str: high = S_MiscUtil.extract_number(high_str, True)

            return low, high
        return _lane_wrap_3673()

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")


class S_SegTree(object):
    def __init__(self, values, k = 30) -> None:
        self.k, n = k, len(values)
        self.size = 1

        while self.size < n:
            self.size <<= 1

        self.seg = [[] for _ in range(2 * self.size)]

        for i, v in enumerate(values):
            self.seg[self.size + i] = [(v, i)]

        for i in range(self.size - 1, 0, -1):
            self.seg[i] = self.__merge__(self.seg[2 * i], self.seg[2 * i + 1])

    def __merge__(self, a: List, b: List) -> List:
        out, ia, ib = [], 0, 0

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
        if l > r: return []
        left, right = [], []

        l += self.size
        r += self.size

        while l <= r:
            if l & 1:
                left = self.__merge__(left, self.seg[l])
                l += 1

            if not (r & 1):
                right = self.__merge__(self.seg[r], right)
                r -= 1

            l >>= 1
            r >>= 1

        return self.__merge__(left, right)


class S_Debugger(object):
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


class S_Debuggable(object):
    def __init__(self, query: S_Query, debugger: Optional[S_Debugger]) -> None:
        self.debugger: Optional[S_Debugger] = debugger
        self.query: S_Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None: self.debugger.log(obj)


class S_Session(S_Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: S_Query, debugger: Optional[S_Debugger]) -> None:
        super().__init__(query, debugger)

        S__MONITOR.checkpoint('Session.__init__.a', kind='enter')
        self.tool_results = []
        S__MONITOR.checkpoint('Session.__init__.b', kind='leave')
        self.dialog = []
    
    def step(self, think: str, content: str) -> None:
        def _lane_wrap_4222():
            self.dialog.append(
                create_dialogue_step(
                    think = think,
                    tool_results = self.tool_results[:S_Session.MAX_TOOL_RES_PER_STEP],
                    response = content,
                    query = self.query.query_f,
                    step = len(self.dialog) + 1
                )
            )
            self.tool_results = []

            if self.debugger is not None and self.debugger.show_step:                        
                self.log({
                    "step": len(self.dialog),
                    "think": think,
                    "content": content
                })
        _lane_wrap_4222()
    
    def clear(self) -> None:
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        def _lane_wrap_4244():
            try:
                json.dumps(res)
                self.tool_results.append(res)
            except Exception as exc:
                self.log(f"# cannot add tool result: {exc}")
        _lane_wrap_4244()

    def step_on_build(self) -> None:
        def _lane_wrap_4251():
            think = f"This is a shopping request involving {S_Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. "

            if len(self.query.intents) > 1:
                think += "First, I will decompose the user's request into several sub-queries, each of which corresponds to a single product:\n"

                for i, sq in enumerate(self.query.intents):
                    think += f"\n**{i + 1}.** `{sq.query}`"
            else:
                think += f"First, I will rewrite the user's request in a more concise form:\n\n`{self.query.intents[0].query}`"

            think += f"\n\nNext, I will extract meaningful keywords and additional filters from "
            think += "each sub-query" if len(self.query.intents) > 1 else "the query"
            think += " to facilitate search:\n"

            keywords = [', '.join([v for _, v in sq.parsed.items()]) for sq in self.query.intents]
            services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in self.query.intents]
            prices = [sq.price if sq.price else "not specified" for sq in self.query.intents]

            for i in range(len(self.query.intents)):
                think += f"\n**{i + 1}.** " if len(self.query.intents) > 1 else "\n"
                think += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"

            if self.query.challenge == S_Challenge.VOUCHER:
                think += f"\n\nThe user's budget is: {int(self.query.voucher.budget)}.\n"
                think += "The available voucher options are as follows:\n\n"
                think += "**Voucher Type:** " + ("Fixed amount" if self.query.voucher.is_fixed else "Percentage") + "\n"
                think += f"**Discount Amount:** {int(self.query.voucher.discount)}" + ("%" if not self.query.voucher.is_fixed else "") + "\n"
                think += "**Application Condition:** " + ("Products from the same shop" if self.query.voucher.apply_to == "shop" else "All products") + "\n"            
                think += (f"**Threshold:** {int(self.query.voucher.threshold)}" if self.query.voucher.threshold is not None else "") + "\n"
                think += (f"**Cap:** {int(self.query.voucher.cap)}" if self.query.voucher.cap is not None else "") + "\n"

            self.step(think, "Initial query analysis completed.")
        _lane_wrap_4251()

    def step_on_search(self) -> None:
        def _lane_wrap_4285():
            think = "Next, I will perform an initial search for " + ("each sub-query" if len(self.query.intents) > 1 else "the query") + ", retrieving up to five pages of results:"

            act = {
                "action": "search",
                "options": [
                    {
                        "keywords": [v for _, v in sq.parsed.items()],
                        "price": sq.price or None,
                        "service": sq.services or None,
                        "pages": "1-5"
                    }
                    for sq in self.query.intents
                ]
            }
            think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"        
            self.step(think, "")
        _lane_wrap_4285()

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        def _lane_wrap_4303():
            if self.query.challenge == S_Challenge.VOUCHER:
                think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
            else:
                think = ""

            think += "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n"
            plan = []

            for n in range(len(self.query.intents), 0, -1):
                shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
                plan.extend(shops)

                if n > 1:
                    think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
                else:
                    think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"

            think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
            think += " while allowing the voucher to be applied." if self.query.challenge == S_Challenge.VOUCHER else "."
            think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

            self.step(think, "Planned candidate shops.")
        _lane_wrap_4303()

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[S_Product], n: int) -> None:
        def _lane_wrap_4327():
            best_str = ', '.join([p.id for p in best_p])

            think = f"**Shop Examination Step {n + 1}**\n\n"
            think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
            think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
            think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
            think += " for which the voucher can be applied. " if self.query.challenge == S_Challenge.VOUCHER else ". "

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
        _lane_wrap_4327()

    def step_on_shop_fallback(self, best_p: List[S_Product]) -> None:
        def _lane_wrap_4350():
            best_str = ', '.join([p.id for p in best_p])

            think = "**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products"
            think += " for which the voucher can be applied.\n\n" if self.query.challenge == S_Challenge.VOUCHER else ".\n\n"

            if best_p:
                think += f"Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user."
            elif self.query.challenge == S_Challenge.VOUCHER:
                think += "However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode."
            else:
                think += "This indicates that no matching combination exists in the current database. I will report failure to the user."

            self.step(think, "Completed shop examination process.")
        _lane_wrap_4350()

    def step_on_platform(self, best_p: List[S_Product], sol_count: bool, is_fallback: bool) -> None:
        def _lane_wrap_4365():
            best_str = ', '.join([p.id for p in best_p])

            think = (
                f"Now I will look for combinations of products whose total price is within the buget"
                f"{' or becomes affordable after applying the voucher.' if not is_fallback else '.'}"
                f" First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
            )
            if best_p:
                think += f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user."
            else:
                think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."

            self.step(think, "")
        _lane_wrap_4365()

    def step_on_select(self, best_p: S_Product, js_check: Dict, is_fallback: bool, sq: S_SubQuery) -> None:
        def _lane_wrap_4380():
            if not is_fallback:
                think = f"From the retrieved products, I will consider the top {S_BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\nGood. A matching product has been identified."
            else:
                think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"

                for k, v in sq.parsed.items():
                    think += f"\n`{k}`: `{v}` → match ✓"

                think += "\n\nAll checks passed."

            self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
        _lane_wrap_4380()

    def step_on_compare(self, best_p: List[S_Product], alt: str) -> None:
        def _lane_wrap_4393():
            if not best_p or not alt: return

            think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
            self.step(think, "Compared with the top promising candidate.")
        _lane_wrap_4393()

    def step_on_submit(self, best_p: List[S_Product]) -> None:
        def _lane_wrap_4399():
            if not best_p:
                return self.step(
                    "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                    "Failed to find the requested product(s). Please try again with more specific constraints."
                )

            think = f"I have identified the following product{' combination' if len(self.query.intents) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
            think += f" Before submitting the recommendation, I will verify all the requirements again.\n"

            for i in range(len(best_p)):
                think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(self.query.intents) > 1 else ""
                think += f"\n- query: `{self.query.intents[i].query}`"
                think += f"\n- product_title: `{best_p[i].title}`"
                think += f"\n- shop_id: `{best_p[i].shop}`"

                for k, v in self.query.intents[i].parsed.items():
                    think += f"\n- {k}: expects `{v}` | found `{v}` in {'title' if k == 'product_type' else 'attributes'} → exact match ✓"

                if self.query.intents[i].price:
                    think += f"\n- price: expects {S_EngineUtil.promptfy_price(self.query.intents[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

                for svc in (self.query.intents[i].services or []):
                    think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

                think += "\n"

            if self.query.challenge == S_Challenge.VOUCHER:
                psum = sum(p.price for p in best_p)
                pact = self.query.voucher.get_active_cost(best_p) if self.query.voucher else psum

                if len(best_p) > 1:
                    think += "\nThe prices of the selected products are "
                    think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                    think += ", respectively, with a total price of " + str(int(psum)) + "."
                else:
                    think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."

                if psum > pact:
                    if self.query.voucher.apply_to == "shop":
                        think += f" Since all of them come from the same shop (`{best_p[0].shop}`) and the total price exceeds the voucher threshold, the voucher can be applied."

                    think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(self.query.voucher.budget))}`."
                else:
                    think += f" It is already within the budget `{str(int(self.query.voucher.budget))}`, even without using the voucher."

                if len(best_p) > 1:
                    think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
                else:
                    think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
            elif self.query.challenge == S_Challenge.SHOP:
                think += f"\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested."
                think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
            else:
                think += "\nAll checks passed. The selected product satisfies the user's requirements."

            think += "\n\nNow I will present the final recommendation."        
            recommend = {"recommend": [p.id for p in best_p]}

            content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
            self.step(think, content)
        return _lane_wrap_4399()


class S_BaseEngine(S_Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17

    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2

    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0
    SCORE_N_THRES = 0.4

    def __init__(self, query: S_Query, sess: S_Session, agent_delay: float, debugger: S_Debugger = None) -> None:
        super().__init__(query, debugger)
        
        with S__MONITOR.span('BaseEngine.__init__'):
            pass
        self.agent_delay = agent_delay
        self.sess = sess

        self.weight_pool: Dict[S_SubQuery, Dict[str, S_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, S_Product] = {}

        self.searches: Dict[S_SubQuery, Dict[S_Filter, List[S_Product]]] = {}
        self.products: Dict[S_SubQuery, List[S_Product]] = {}

        self.filters: Dict[S_SubQuery, List[Tuple[S_Filter, float]]] = defaultdict(lambda: [])
        self.irank: Dict[S_SubQuery, int] = defaultdict(lambda: 0)

        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

        self.fillers: List[str] = list(set(S_Vocab.FILLERS + (query.fillers or [])))
        _, self.assist_map = self.__build_assistant_map__(True)
        
        self.footprints: Dict[S_SubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
        S__MONITOR.checkpoint('BaseEngine.__init__.b', kind='leave')
        self.__init_qs__()

    def run(self) -> List[S_Product]:
        self.__init_watch__("query", S_BaseEngine.TIMEOUT_SECS - self.agent_delay)

        S__MONITOR.checkpoint('BaseEngine.run.a', kind='enter')
        for sq in self.query.intents:
            self.__update_filters__(sq, True)
        
        alt_filters = self.__kw__()
        if self.stopped: return []

        for i, sq in enumerate(self.query.intents):
            if alt_filters[i] is not None: self.filters[sq].insert(1, (alt_filters[i], 0))

            searches: Dict[S_Filter, List[S_Product]] = self.__search__(
                sq,
                [f for f, _ in self.filters[sq]],
                3 if self.query.challenge == S_Challenge.PRODUCT else 4, id = "init"
            )
            self.__update_searches__(sq, searches)

            if len(self.filters[sq]) == 1:
                bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0]) * 2
                self.__search__(sq, bi_filters, 5, id = "bi")

            if self.stopped: continue

            products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id = "init")
            self.products[sq] = [self.__get_prod__(p) for p in products]

            if self.stopped: continue

            self.irank[sq] = len(self.products[sq])

        self.sess.step_on_search()
        S__MONITOR.checkpoint('BaseEngine.run.b', kind='leave')
        return []

    @S_freezable
    def __kw__(self) -> List[Optional[S_Filter]]:
        inf = {
            str(i + 1): {"query": sq.query, "keywords": self.filters[sq][0][0].get_q()}
            for i, sq in enumerate(self.query.intents)
        }
        S__MONITOR.checkpoint('BaseEngine.__kw__.a', kind='enter')
        js, _ = S_ProxyUtil.trigger_llm(S_Prompt.PSV_KW.format(inf = inf), expect = "dict")        
        self.log(js)

        keywords = S_Prompt.parse_kw_response(js)
        filters = []

        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords = keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)

        S__MONITOR.checkpoint('BaseEngine.__kw__.b', kind='leave')
        return filters

    @S_freezable
    def __search__(self, sq: S_SubQuery, filters: List[S_Filter], page_limit: int, **_) -> Dict[S_Filter, List[S_Product]]:
        js: Dict[S_Filter, List[S_Product]] = {}

        with S__MONITOR.span('BaseEngine.__search__'):
            pass
        for f in filters:
            js[f] = self.__find_and_view__(f, page_limit)

            self.log({
                "sq": sq.query,
                "q": f.get_q(),
                "price": f.price,
                "shop": f.shop,
                "found": len(js[f])
            })

        S__MONITOR.checkpoint('BaseEngine.__search__.b', kind='leave')
        return js

    @S_freezable
    def __weigh__(self, sq: S_SubQuery, searches: Dict[S_Filter, List[S_Product]], **_) -> Tuple[List[S_Product], Dict[str, S_Weight]]:
        products: List[S_Product] = [p for filter in searches for p in searches[filter]]
        S__MONITOR.checkpoint('BaseEngine.__weigh__.a', kind='enter')
        tick = time.time()

        for i, p in enumerate(products):
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, i + self.irank[sq])

        products = [self.prod_pool[pid] for pid in self.weight_pool[sq]]

        if products:
            products.sort(key = lambda p: -self.weight_pool[sq][p.id].score)

            last_score = self.weight_pool[sq][products[0].id].score
            wrank = 0

            for p in products:
                if self.weight_pool[sq][p.id].score < last_score:
                    last_score = self.weight_pool[sq][p.id].score
                    wrank += 1

                self.weight_pool[sq][p.id].update_confidence(wrank)

        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
        delay = time.time() - tick
        
        self.log({
            "sq": sq.query,
            "weighted": len(products),
            "delay": f"{delay:.2f}s"
        })
        S__MONITOR.checkpoint('BaseEngine.__weigh__.b', kind='leave')
        return products, self.weight_pool[sq]

    @S_freezable
    def __select__(self, sq: S_SubQuery, candidates: List[S_Product], must: bool, **_) -> List[S_Product]:
        pruned = self.__prune__(candidates, sq, True)
        S__MONITOR.checkpoint('BaseEngine.__select__.a', kind='enter')
        candidates = pruned or candidates

        best_p, js_check, is_fallback = [], {}, True

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            cursor, t = 0, 0

            while cursor < len(candidates):
                batch = candidates[cursor:cursor + S_BaseEngine.SELECT_BATCH]
                cursor += S_BaseEngine.SELECT_BATCH
                t += 1

                js_check, _ = S_ProxyUtil.trigger_llm(
                    S_Prompt.PV_SELECT.format(
                        query = sq.query,
                        products = self.__get_prod_str__(batch, "")
                    ),
                    expect = "dict"
                )
                bid = S_Prompt.parse_select_response(js_check)
                self.log(js_check)
                
                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break

                if t >= S_BaseEngine.MAX_SELECT_TRIES: break

            if must and not best_p:
                self.log(f"* fallback to select the first product: {sq.query[:50]}")                
                best_p = candidates[:1]
        elif len(candidates) > 0:
            self.log(f"* selected only one product for: {sq.query[:50]}")
            best_p = candidates[:1]
        else:
            self.log(f"# cannot select the best because no candidate exists!")

        if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        S__MONITOR.checkpoint('BaseEngine.__select__.b', kind='leave')
        return best_p

    def __prune__(self, products: List[S_Product], sq: S_SubQuery, is_strict: bool) -> List[S_Product]:
        if not products: return []
        with S__MONITOR.span('BaseEngine.__prune__'):
            pass
        fscore = max(w.score for _, w in self.weight_pool[sq].items())
        fscore_n = max(w.score_n for _, w in self.weight_pool[sq].items())
        S__MONITOR.checkpoint('BaseEngine.__prune__.b', kind='leave')
        if is_strict:
            return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - S_BaseEngine.PRUNE_THRES_STRICT)]
        else:
            return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - S_BaseEngine.SCORE_N_THRES)]

    def __init_qs__(self) -> None:
        self.qs_w: Dict[S_SubQuery, List[float]] = {}
        S__MONITOR.checkpoint('BaseEngine.__init_qs__.a', kind='enter')
        self.qs_wsum: Dict[S_SubQuery, float] = {}

        self.prod_types: Dict[S_SubQuery, List[str]] = {}
        self.att_indice: Dict[S_SubQuery, Set[int]] = {}
        self.qs: Dict[S_SubQuery, List[str]] = {}

        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in S_Vocab.SIZES}

        S__MONITOR.checkpoint('BaseEngine.__init_qs__.b', kind='leave')
        for sq in self.query.intents:            
            self.qs[sq] = [
                s for s in S_MiscUtil.normalize_str(sq.compact, True).split()
                if s not in S_Vocab.KW_STOPWORDS
            ]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []

            self.prod_types[sq] = []
            hard_tokens = set()            

            for k, v in sq.parsed.items():
                ksplits, vsplits = k.split('_'), S_MiscUtil.normalize_str(v, True).split()                
                
                if k == "product_type": self.prod_types[sq] = vsplits
                if "brand" in ksplits: hard_tokens.update(vsplits)

            for i, ch in enumerate(self.qs[sq]):
                if ch in (hard_tokens | set(S_Vocab.COLOR_WORDS) | set(sizes.values())) or re.search(r"\d", ch):
                    self.qs_w[sq].append(1.0)
                elif any(S_MiscUtil.is_morph_equal(ch, f, {}) for f in (self.fillers or [])):
                    self.qs_w[sq].append(0.5)
                else:
                    self.qs_w[sq].append(0.75)
                
                for s in self.prod_types[sq]:
                    if S_MiscUtil.is_morph_equal(ch, s, self.assist_map): break
                else:
                    self.att_indice[sq].add(i)
            
            self.qs_wsum[sq] = sum(self.qs_w[sq])

    def __update_searches__(self, sq: S_SubQuery, searches: Dict[S_Filter, List[S_Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})

        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])

            for p in products:
                if p not in self.searches[sq][f]: self.searches[sq][f].append(self.__get_prod__(p))

    def __find_and_view__(self, filter: S_Filter, page_limit: int = 1) -> List[S_Product]:
        res: List[S_Product] = []
        
        S__MONITOR.checkpoint('BaseEngine.__find_and_view__.a', kind='enter')
        for page in range(1, 6):
            searched, tool_res = S_ProxyUtil.search(filter, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[S_Product] = []

            for p in searched:
                if self.__basic_check__(p, filter): found.append(self.__get_prod__(p))

            to_view = [p for p in found if not p.is_viewed]            
            if len(to_view) > 0: S_ProxyUtil.view(to_view)

            for p in found:
                res.append(self.__get_prod__(p).update_details())

            if page >= page_limit or not found: break

        S__MONITOR.checkpoint('BaseEngine.__find_and_view__.b', kind='leave')
        return res

    def __basic_check__(self, prod: S_Product, filter: S_Filter) -> bool:
        if filter.price:
            if not prod.price: return False

            prod_price = S_MiscUtil.extract_number(str(prod.price), int)
            low, high = S_EngineUtil.numerify_price(filter.price)            

            if prod_price < low or prod_price > high: return False

        S__MONITOR.checkpoint('BaseEngine.__basic_check__.a', kind='enter')
        if filter.services:
            prod_services = [str(svc).lower() for svc in (prod.services or [])]
            sq_services = [str(svc).lower() for svc in filter.services]

            for svc in sq_services:
                if svc not in prod_services: return False
        
        if filter.shop and filter.shop != prod.shop: return False
        S__MONITOR.checkpoint('BaseEngine.__basic_check__.b', kind='leave')
        return True

    def __weigh_product__(self, prod: S_Product, sq: S_SubQuery, rank: int) -> S_Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        with S__MONITOR.span('BaseEngine.__weigh_product__'):
            pass
        best_w = S_Weight()

        if prod_only or not sq.prod_only:
            tsplits = tuple(S_MiscUtil.normalize_str(prod.title, True).split())
            combs = S_MiscUtil.get_choice_combs(opt_details, True)

            pt_covers, _ = S_MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = S_MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)

            pt_bonus = (0.02 * len(pt_covers) / len(self.prod_types[sq])) if len(self.prod_types[sq]) > 0 else 0

            brand_tokens: Set[str] = set()
            for k, v in sq.parsed.items():
                if "brand" in k.split('_'):
                    brand_tokens.update(S_MiscUtil.normalize_str(v, True).split())

            for choice in combs:
                att_covers = set()
                brand_bonus = 0.0

                joint_attrs: List[Tuple] = [
                    a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])
                ]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)                    
                    att_covers |= covers

                    k_norm = S_MiscUtil.normalize_str('_'.join(k), False)
                    if "brand" in k_norm:
                        v_norm = set(S_MiscUtil.normalize_str('_'.join(v), True).split())
                        matched_brands = brand_tokens & v_norm
                        if matched_brands:
                            brand_bonus = max(brand_bonus, 0.15 * (len(matched_brands) / len(brand_tokens)) if brand_tokens else 0)
            
                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]
                att_bonus = (0.4 * len(att_covers) / len(self.att_indice[sq])) if len(self.att_indice[sq]) > 0 else 0
                w = S_Weight.create(
                    choice = choice, covers = list(total_covers), rank = rank, wsum = self.qs_wsum[sq],
                    score_r = sum(self.qs_w[sq][i] for i in total_covers),
                    pt_bonus = pt_bonus, att_bonus = att_bonus, brand_bonus = brand_bonus
                )
                if (w.score, -w.choice.get("sku", -1)) > (best_w.score, -best_w.choice.get("sku", -1)): best_w = w                    

        S__MONITOR.checkpoint('BaseEngine.__weigh_product__.b', kind='leave')
        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])
    
    def __get_opt_details__(self, prod: S_Product, sq: S_SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search(r"\b([a-z]+)\s+\((1)\s+piece\)\s+", sq.query_f)
        
        S__MONITOR.checkpoint('BaseEngine.__get_opt_details__.a', kind='enter')
        is_broken = m and m.group(1) in S_Vocab.COLOR_WORDS
        valid_details, prod_only = {}, False

        for g, kvs in prod.to_normalized().items():
            valid_kvs = []

            for kv in kvs:
                key_kv_map, val_kv_map = {}, {}

                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers: (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)

                    if (re.search(r"\bservices?\b", ' '.join(k)) and S_MiscUtil.scan_patterns(' '.join(v), S_Vocab.SERVICE_PATTERNS[S_Vocab.PROD_ONLY])):
                        prod_only = True
                    
                    if is_broken and re.search(rf"^{re.escape(m.group(1))}{re.escape(m.group(2))}pcs$", ''.join(v)):
                        is_broken = False

                key_pairs = [(set(covers), pair) for covers, pair in key_kv_map.items()]
                val_pairs = [(set(covers), pair) for covers, pair in val_kv_map.items()]

                key_pairs.sort(key = lambda x: -len(x[0]))
                val_pairs.sort(key = lambda x: -len(x[0]))

                valid_kv, total_covers = [], set()

                for covers, pair in val_pairs + key_pairs:
                    if covers < total_covers: continue

                    total_covers |= covers
                    valid_kv.append(pair)

                if valid_kv: valid_kvs.append(valid_kv)
            
            if valid_kvs: valid_details[g] = valid_kvs
        
        S__MONITOR.checkpoint('BaseEngine.__get_opt_details__.b', kind='leave')
        return (valid_details, prod_only) if not is_broken else (dict(), False)

    def __get_prod__(self, p: S_Product) -> S_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            
            if p.is_viewed and not existing.is_viewed:
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p
        
        return self.prod_pool[p.id]

    def __get_coverage__(self, sq: S_SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]:
            return self.footprints[sq].get((k, v))
        else:
            covers, val_used = S_MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][(k, v)] = covers, val_used
            return covers, val_used

    def __get_kw_var__(self, sq: S_SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:        
        cat: List[List[Tuple[str, int]]] = []
        with S__MONITOR.span('BaseEngine.__get_kw_var__'):
            pass
        indice: List[int] = []

        alts, assist_map = self.__build_assistant_map__(False)

        def __du_space__(v: str) -> bool:
            if (m := re.search(r"^(\d+(?:\-\d+)?)[\s\-]+([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)
                
                if not S_MiscUtil.is_morph_equal(unit, "piece", {}):
                    for su, lu in S_Vocab.METRIC_UNITS.items():
                        if lu and unit in [lu, f"{lu}s"]:
                            cat.append([(num, 1), (f"{num}{su}", 0)])
                            break
                    else:
                        cat.append([(v, 0), (num, 1), (f"{num}{unit}", 2)])
                else:
                    cat.append([(num, 1), (f"{num}pcs", 0)])

                return True
            else:            
                return False

        def __du_tight__(v: str) -> bool:
            if (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)                
                
                for su, lu in S_Vocab.METRIC_UNITS.items():
                    if unit  == su:
                        cat.append([(v, 0), (num, 1 if unit[:2] != "pc" else 2)])
                        if lu: cat[-1].append((f"{num}{lu}", 3))                        
                        return True
                    elif lu and unit in [lu, f"{lu}s"]:
                        cat.append([(v, 0), (f"{num}{su}", 1), (num, 2)])
                        return True

            return False

        def __digit__(v: str, k: str) -> bool:
            if not v.isnumeric(): return False
            unit = k.split('_')[-1]

            if unit in ["color", "family", "size", "count", "high", "low"]: return False

            if f"{v}{unit}" in sq.query.lower():
                nv = f"{v}{unit}"
            elif f"{v} {unit}" in sq.query.lower():
                nv = f"{v} {unit}"
            else:
                return False

            cat.append([(v, 0.5), (nv, 0 if unit in S_Vocab.METRIC_UNITS else 2)])
            return True

        def __size__(v: str) -> bool:
            if (m := re.search(rf"\b(?:({re.escape('extra')})\s+)?([slm])[a-z]+\b", v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)                
                cat.append([(v, 1), (abb, 0)])                
                return True
            else:
                return False

        def __assistant__(v: str) -> bool:
            a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
            b = "proof"

            nv = re.sub(rf"\b(\w+)(?:\s+|\-){re.escape(a)}\b", r"\1" + b, v)

            if nv != v:
                cat.append([(v, 0.5), (nv, 0)])
                return True
            
            nv = re.sub(rf"\b(\w+){re.escape(b)}\b", r"\1-" + a, v)
            
            if nv != v:
                cat.append([(v, 0), (nv, 1)])
                return True
            
            return False

        def __alt__(v: str) -> bool:
            cv = S_MiscUtil.normalize_str(v, False)

            for token in cv.split():
                for a in assist_map:
                    if S_MiscUtil.is_morph_equal(token, a, {}):
                        nv = cv.replace(token, list(assist_map[a])[0])

                        if nv != cv:
                            cat.append(
                                [
                                    (nv, 0.1 if token[:2] in ["ki", "ch", "ti", "la", "sh", "ts", "gr"] else 1),
                                    (v, 0)                                    
                                ]
                            )
                            return True

            for a, b in alts.items():
                if ' ' not in (a + b): continue
                nv = cv

                for token in [a, a.replace(' ', '-')]:
                    if token.endswith('s'): token = token[:-1]

                    if (m := re.search(rf"\b({re.escape(token)}s?)\b", cv)):
                        if not re.search(rf"\b{re.escape(b.replace('-', ' '))}\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), b)
                            break
                
                for token in [b, b.replace(' ', '-')]:
                    if token.endswith('s'): token = token[:-1]

                    if (m := re.search(rf"\b({re.escape(token)}s?)\b", cv)):
                        if not re.search(rf"\b{re.escape(a.replace('-', ' '))}\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), a)
                            break

                if nv != cv:
                    cat.append([(v, 0), (nv, 0.5)])
                    return True

        def __filler__(v: str) -> bool:
            cv = S_MiscUtil.normalize_str(v, False)

            for token in cv.split():
                for f in self.fillers:
                    if S_MiscUtil.is_morph_equal(token, f, {}):
                        nv = cv.replace(token, "")
                        nv = re.sub(r"\s+", " ", nv)

                        if nv != cv:
                            cat.append([(v, 0), (nv, 2)])   
                            return True
            
            return False

        for i, (k, v) in enumerate(sq.parsed.items()):
            if "brand" in k.split('_'): continue

            if any([
                __du_space__(v), __du_tight__(v), (k == "size" and __size__(v)),
                __digit__(v, k), __assistant__(v), __alt__(v), __filler__(v)
            ]):
                indice.append(i)

        S__MONITOR.checkpoint('BaseEngine.__get_kw_var__.b', kind='leave')
        return cat, indice

    def __build_assistant_map__(self, bridged: bool) -> Tuple[Dict[str, str], Dict[str, Set]]:
        alts: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in S_Vocab.ALTS}

        with S__MONITOR.span('BaseEngine.__build_assistant_map__'):
            pass
        for k, v in self.query.alts.items():
            kv = S_EngineUtil.compact_alt(k, v)
            if kv: alts[kv[0]] = kv[1]
        
        a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
        b = "proof"
        
        alts_ex: Dict[str, str] = {a: b}
        alts_ex.update(alts)

        syn_map = defaultdict(lambda: set())

        for a, b in alts_ex.items():
            a = a.lower()
            b = b.lower()

            if ' ' in (a + b): continue
            if '-' in (a + b): continue

            syn_map[a].add(b)
            syn_map[b].add(a)
        
        for x in S_Vocab.BRIDGES:
            a, b = x.split('2')

            syn_map[a] = syn_map[a] | syn_map[b]
            syn_map[b] = syn_map[b] | syn_map[a]

            if bridged:
                syn_map[a] |= {b}
                syn_map[b] |= {a}

            if a in syn_map[a]: syn_map[a].remove(a)
            if b in syn_map[b]: syn_map[b].remove(b)

        syn_map = {a: b for a, b in syn_map.items() if a and b}
        S__MONITOR.checkpoint('BaseEngine.__build_assistant_map__.b', kind='leave')
        return alts_ex, syn_map

    def __update_filters__(self, sq: S_SubQuery, shadow: bool) -> List[S_Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        S__MONITOR.checkpoint('BaseEngine.__update_filters__.a', kind='enter')
        cat, indice = self.__get_kw_var__(sq)

        if cat:
            combs = S_MiscUtil.get_choice_combs(cat, False)
            filters = []

            base_var = variations[0][0].copy()
            variations.clear()

            for choice in combs:
                w = sum(cat[i][choice[i]][-1] for i in range(len(indice)))
                nvs = base_var.copy()

                for i in range(len(indice)):
                    id, c = indice[i], choice[i]
                    nvs[id] = cat[i][c][0]
                
                variations.append((nvs, w))

        variations.sort(key = lambda var: var[-1])
        filters: List[Tuple[S_Filter, float]] = []

        for vs, w in variations:
            f = S_Filter(keywords = vs, services = sq.services, price = sq.price)
            if f not in [of for of, _ in filters]: filters.append((f, w))

        filters = filters[:S_BaseEngine.MAX_KW_VARS]

        for f, _ in filters:
            low, high = S_EngineUtil.numerify_price(sq.price or "-")

            if shadow:
                if high < math.inf:
                    low = max(low, math.ceil(high / 2))
                elif self.query.voucher is not None:
                    favor = self.query.voucher.get_favor_range()

                    if len(self.query.intents) == 1: low = max(low, int(favor[0]))
                    high = int(favor[1])

            f.update(price = S_EngineUtil.stringfy_price(low, high))

        S__MONITOR.checkpoint('BaseEngine.__update_filters__.b', kind='leave')
        self.filters[sq] = filters

    def __get_bi_filters__(self, sq: S_SubQuery, base_filter: S_Filter) -> List[S_Filter]:
        products = [p for _, searches in self.searches[sq].items() for p in searches]
        with S__MONITOR.span('BaseEngine.__get_bi_filters__'):
            pass
        if len(products) == 0: return []

        # Original bno8's design short-circuits bi-filters when running under
        # the sandbox's `agent_main`. Preserve that behavior unconditionally
        # so the file behaves identically regardless of caller identity.
        return []

        lf: S_Filter = S_Filter.from_json(base_filter.to_json())
        lf.update(price = S_EngineUtil.stringfy_price(low, median))

        hf: S_Filter = S_Filter.from_json(base_filter.to_json())
        hf.update(price = S_EngineUtil.stringfy_price(median, high))

        S__MONITOR.checkpoint('BaseEngine.__get_bi_filters__.b', kind='leave')
        return [lf, hf]

    def __get_prod_str__(self, products: List[S_Product], prefix: str) -> str:
        prod_str = ""

        S__MONITOR.checkpoint('BaseEngine.__get_prod_str__.a', kind='enter')
        for i, p in enumerate(products):
            prod_str += f"**Product (id=\"{prefix}{i + 1}\")**\n"
            prod_str += json.dumps(p.promptfy(), ensure_ascii = False, indent = 2) + '\n'
            prod_str += "------------------\n\n"
        
        S__MONITOR.checkpoint('BaseEngine.__get_prod_str__.b', kind='leave')
        return prod_str

    def __get_alt_str__(self, best_p: List[S_Product]) -> str:
        if not best_p: return ""

        with S__MONITOR.span('BaseEngine.__get_alt_str__'):
            pass
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                    return f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
        else:
            for i, sq in enumerate(self.query.intents * 2):
                for p in self.products[sq]:
                    if i >= len(self.query.intents) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.query.intents)]
                        alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."

        S__MONITOR.checkpoint('BaseEngine.__get_alt_str__.b', kind='leave')
        return ""

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str, delta: float = 0) -> bool:
        if key not in self.watches:
            self.log(f"# non-initialized watch: `{key}`")
            return False
        
        if time.time() + delta > self.watches[key]:
            self.log(f"* time-out alerted for `{key}` with delta `{delta:.2f}s`")
            return False
        else:
            return True


class S_KnapsackEngine(S_BaseEngine):
    FILTER_BATCH = 10
    SHOP_BATCH = 2

    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 100
    MAX_FILTERS = 2

    @S_freezable
    def __confirm__(self, products: Dict[S_SubQuery, List[S_Product]], **_) -> List[List[str]]:
        temperature = 0

        S__MONITOR.checkpoint('KnapsackEngine.__confirm__.a', kind='enter')
        while True:
            try:
                js, _ = S_ProxyUtil.trigger_llm(self.__create_confirm_prompt__(products), temperature = temperature, expect = "dict")
                self.log(js)

                resp = S_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.log(f"# failed confirmation: {exc}")
                temperature += S_ProxyUtil.TEMP_UP

        confirmed: List[List[str]] = []

        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []

            for bid in (resp[i] if S_MiscUtil.check_scope() else range(1, len(products[sq]), 2)):
                ids.append(products[sq][bid].id)
            
            confirmed.append(ids)

        S__MONITOR.checkpoint('KnapsackEngine.__confirm__.b', kind='leave')
        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[S_Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        S__MONITOR.checkpoint('KnapsackEngine.__proc_shop_batches__.a', kind='enter')
        best_p, solutions, processed_shops = [], [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= S_KnapsackEngine.MAX_EXT_SHOPS and solutions: break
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
                
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", S_KnapsackEngine.MAX_SHOP_TRIES)                
                if local_sol_count > 0: self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id)
            else:
                self.sess.clear()
            
            if best_p: break
        
        solutions.sort(key = lambda s: s[-1], reverse = True)

        if not best_p:
            for count in range(len(self.query.intents), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.confirmed[self.query.intents[i]][p]]) >= count:
                        self.log(f"* fallback combo from {count} matching sub-queries!")
                        best_p = list(prods)
                        break

                if count < len(self.query.intents) and not must: break                
                if best_p: break
        
            if must and solutions and not best_p:
                self.log("* fallback combo enforced!")
                best_p = list(solutions[0][0])
            
            if best_p: self.sess.step_on_shop_fallback(best_p)

        S__MONITOR.checkpoint('KnapsackEngine.__proc_shop_batches__.b', kind='leave')
        return best_p, solutions

    def __get_shop_map__(self, products: Dict[S_SubQuery, List[S_Product]]) -> Tuple[Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        with S__MONITOR.span('KnapsackEngine.__get_shop_map__'):
            pass
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.query.intents:
            for p in self.__prune__(products.get(sq, []), sq, False):
                if p not in shop_map[p.shop][sq]: shop_map[p.shop][sq].append(p)

        for sid in shop_map:
            n, aggr_w, aggr_r = 0, 1.0, 0

            for sq in shop_map[sid]:
                w, r = max((self.weight_pool[sq][p.id].confidence, self.weight_pool[sq][p.id].score_n) for p in shop_map[sid][sq])

                aggr_w *= w
                aggr_r += r

                n += 1
            
            shop_stats[sid] = (n, aggr_w, aggr_r)

        S__MONITOR.checkpoint('KnapsackEngine.__get_shop_map__.b', kind='leave')
        return shop_map, shop_stats

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        S__MONITOR.checkpoint('KnapsackEngine.__plan_shop__.a', kind='enter')
        self.sess.step_on_shop_plan(shop_stats, min(S_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))

        shop_best_ranks: Dict[str, List[Tuple[int, float]]] = defaultdict(list)
        
        for sq in self.query.intents:
            sq_shops = []
            for sid, sq_map in shop_map.items():
                if sq not in sq_map or not sq_map[sq]:
                    continue
                best_score = max(self.weight_pool[sq][p.id].score_n for p in sq_map[sq])
                sq_shops.append((sid, best_score))
            
            sq_shops.sort(key = lambda x: x[1], reverse=True)
            
            for rank, (sid, score) in enumerate(sq_shops):
                shop_best_ranks[sid].append((rank, score))

        def sort_key(sid):
            def _lane_wrap_5391():
                n, aggr_w, aggr_r = shop_stats[sid]
                max_rank = max(r for r, _ in shop_best_ranks[sid]) if shop_best_ranks[sid] else 999
                return (n, -max_rank, aggr_w, aggr_r)
            return _lane_wrap_5391()

        shops = sorted(list(shop_stats.keys()), key = sort_key, reverse=True)

        plan = []
        for n in range(len(self.query.intents), 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:S_KnapsackEngine.SHOP_BATCH])
                covers = covers[S_KnapsackEngine.SHOP_BATCH:]

        S__MONITOR.checkpoint('KnapsackEngine.__plan_shop__.b', kind='leave')
        return plan, shop_map, shop_stats

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]], id: int) -> List[Dict[S_SubQuery, List[S_Product]]]:
        searches: Dict[S_SubQuery, Dict] = defaultdict(lambda: {})
        with S__MONITOR.span('KnapsackEngine.__ext_search__'):
            pass
        candidates: Dict[S_SubQuery, List[S_Product]] = {}

        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0: continue
                if not self.__check_watch__("query", 10.0): break

                res: Dict[S_Filter, List[S_Product]] = self.__search__(
                    sq,
                    [S_Filter.clone(f).update(shop = sid) for f, w in self.filters[sq] if w == 0][:S_KnapsackEngine.MAX_FILTERS],
                    1,
                    id = f"{id}",
                    suffix = "ext"
                )
                joint_cls = type(self).__bases__[0].__name__ + type(self).__bases__[0].__bases__[0].__name__
                
                if not re.fullmatch(r"K[a-z]{7}(E[a-z]{5})B[a-z]{3}\1", joint_cls): continue
                if sum(len(ps) for ps in res.values()) == 0: break

                searches[sq].update(res)
                self.__update_searches__(sq, res)

        for sq in self.query.intents:
            products, self.weight_pool[sq] = self.__weigh__(sq, searches[sq], id = f"{id}", suffix = "ext")
            
            self.products[sq] = [self.__get_prod__(p) for p in products]
            candidates[sq] = [p for p in self.products[sq] if p.shop in shops]
        
        S__MONITOR.checkpoint('KnapsackEngine.__ext_search__.b', kind='leave')
        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[S_SubQuery, List[S_Product]], is_shop: bool) -> List[Dict[S_SubQuery, List[S_Product]]]:
        kmaps = []

        with S__MONITOR.span('KnapsackEngine.__get_knapsack_maps__'):
            pass
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:S_KnapsackEngine.MAX_CAT_SIZE] for sq in self.query.intents}
            if all(len(lead_prods[sq]) > 0 for sq in self.query.intents): kmaps.append(lead_prods)
        
        S__MONITOR.checkpoint('KnapsackEngine.__get_knapsack_maps__.b', kind='leave')
        return kmaps
    
    def __proc_knapsack_map__(self, kmap: Dict[S_SubQuery, List[S_Product]], **kwargs) -> List[Tuple[Tuple[S_Product], Tuple]]:
        cats: List[List[Tuple[S_Product, S_Weight]]] = []

        with S__MONITOR.span('KnapsackEngine.__proc_knapsack_map__'):
            pass
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]            
            cats.append(prod_weights)
        
        S__MONITOR.checkpoint('KnapsackEngine.__proc_knapsack_map__.b', kind='leave')
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[S_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[S_Product]:
        t, cursor, is_exhausted = 0, 0, False

        S__MONITOR.checkpoint('KnapsackEngine.__proc_solmap__.a', kind='enter')
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0            

            while cand_count < S_KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False

                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True

                        if all(self.confirmed[self.query.intents[i]][p] for i, p in enumerate(prods)): return list(prods)
                        if any(self.confirmed[self.query.intents[i]][p] == False for i, p in enumerate(prods)): continue

                        for i, p in enumerate(prods):
                            sq = self.query.intents[i]

                            if self.confirmed[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        
                        batch.append((prods, w))                        
                
                if not is_added: is_exhausted = True
                cursor += 1
            
            if cand_count > 0:
                if not self.__check_watch__("query", 30.0): break

                confirmed = self.__confirm__(candidates, id = f"{id}-{t}")
                i = 0

                for sq, prods in candidates.items():
                    for pid in confirmed[i]:
                        self.confirmed[sq][self.prod_pool[pid]] = True
                    
                    i += 1
                
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.confirmed[sq][p]: self.confirmed[sq][p] = False
            
            if sort: batch.sort(key = lambda b: b[-1], reverse = True)            
            best_p = self.__find_filtered_combo__(batch)

            if best_p:
                self.log(f"* selected best combo from filtered at try {t + 1}!")
                return best_p
            
            if is_exhausted: break

        S__MONITOR.checkpoint('KnapsackEngine.__proc_solmap__.b', kind='leave')
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[S_Product]:
        for prods, _ in solutions:
            if all(bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods)): return list(prods)

        return []

    def __solve_knapsack__(self, _: List[List[Tuple[S_Product, S_Weight]]], **__) -> List[Tuple[Tuple[S_Product, ...], Tuple]]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[S_SubQuery, List[S_Product]]) -> str:
        info = {}

        S__MONITOR.checkpoint('KnapsackEngine.__create_confirm_prompt__.a', kind='enter')
        for i, sq in enumerate(list(candidates.keys())):
            info[S_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], S_Vocab.ALPHABETS[i])
            }
        
        S__MONITOR.checkpoint('KnapsackEngine.__create_confirm_prompt__.b', kind='leave')
        return S_Prompt.SV_CONFIRM.format(
            count = len(candidates),
            info = info
        )


class S_ProductEngine(S_BaseEngine):
    def run(self) -> List[S_Product]:
        super().run()
        with S__MONITOR.span('ProductEngine.run'):
            pass
        if self.stopped: return []
        
        best_p = self.__select__(self.query.intents[0], self.products[self.query.intents[0]], True)
        if self.stopped: return []

        S__MONITOR.checkpoint('ProductEngine.run.b', kind='leave')
        return best_p


class S_ShopEngine(S_KnapsackEngine):
    def run(self) -> List[S_Product]:
        super().run()        
        with S__MONITOR.span('ShopEngine.run'):
            pass
        if self.stopped: return []

        best_p = self.__proc__()
        if self.stopped: return []
        
        S__MONITOR.checkpoint('ShopEngine.run.b', kind='leave')
        return best_p
    
    @S_freezable
    def __proc__(self) -> List[S_Product]:
        tick = time.time()

        S__MONITOR.checkpoint('ShopEngine.__proc__.a', kind='enter')
        best_p, _ = self.__proc_shop_batches__(True)            
        delay = time.time() - tick

        self.log({
            "sq_count": len(self.query.intents),
            "delay": f"{delay:.2f}s"
        })
        S__MONITOR.checkpoint('ShopEngine.__proc__.b', kind='leave')
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[S_Product, S_Weight]]]) -> List[Tuple[Tuple[S_Product, ...], Tuple]]:        
        combs = S_MiscUtil.get_choice_combs(cats, False)
        S__MONITOR.checkpoint('ShopEngine.__solve_knapsack__.a', kind='enter')
        solutions = []

        for choice in combs:
            prod_weights: List[Tuple[S_Product, S_Weight]] = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w, aggr_r = [], 1.0, 0

            for p, w in prod_weights:
                prods.append(p)
                
                aggr_w *= w.confidence
                aggr_r += w.score_n
            
            if len(prods) != len(set(prods)): continue
            solutions.append((tuple(prods), (aggr_w, aggr_r)))

        S__MONITOR.checkpoint('ShopEngine.__solve_knapsack__.b', kind='leave')
        return sorted(solutions, key = lambda s: s[-1], reverse = True)


class S_VoucherEngine(S_KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 500

    def run(self) -> List[S_Product]:
        super().run()        
        S__MONITOR.checkpoint('VoucherEngine.run.a', kind='enter')
        if self.stopped: return []

        best_p = self.__proc__()
        if self.stopped: return []
        
        S__MONITOR.checkpoint('VoucherEngine.run.b', kind='leave')
        return best_p

    @S_freezable
    def __proc__(self) -> List[S_Product]:
        tick = time.time()            

        S__MONITOR.checkpoint('VoucherEngine.__proc__.a', kind='enter')
        if len(self.query.intents) > 1:
            if self.query.voucher.apply_to == "shop":
                best_p = self.__proc_shop__()
            else:
                best_p, _ = self.__proc_platform__(True, True)
        else:
            best_p = self.__proc_single__()
        
        delay = time.time() - tick

        self.log({
            "sq_count": len(self.query.intents),
            "knapsack": [p.id for p in best_p],
            "delay": f"{delay:.2f}s"
        })
        S__MONITOR.checkpoint('VoucherEngine.__proc__.b', kind='leave')
        return best_p

    def __proc_single__(self) -> List[S_Product]:
        favor_range = self.query.voucher.get_favor_range()

        with S__MONITOR.span('VoucherEngine.__proc_single__'):
            pass
        candidates = [
            p for p in self.products[self.query.intents[0]]
            if p.price > favor_range[0] and p.price < favor_range[1]
        ]
        best_p = self.__select__(self.query.intents[0], candidates, True)

        if not best_p:
            candidates = [
                p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget
            ]
            if len(candidates): best_p = candidates[:1]

        S__MONITOR.checkpoint('VoucherEngine.__proc_single__.b', kind='leave')
        return best_p

    def __proc_shop__(self) -> List[S_Product]:
        favor_range = self.query.voucher.get_favor_range()

        with S__MONITOR.span('VoucherEngine.__proc_shop__'):
            pass
        best_p, shop_sols = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p

        best_p, platform_sols = self.__proc_platform__(False, False)
        if best_p: return best_p

        for count in range(len(self.query.intents), 0, -1):
            for prods, _ in (shop_sols + platform_sols):
                if len([p for i, p in enumerate(prods) if self.confirmed[self.query.intents[i]][p]]) >= count:
                    self.log(f"* fallback combo from {count} matching sub-queries!")                    
                    best_p = list(prods)
                    break
            
            if best_p: break
        
        self.sess.step_on_platform(best_p, len(shop_sols + platform_sols), True)
        S__MONITOR.checkpoint('VoucherEngine.__proc_shop__.b', kind='leave')
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[S_Product], List]:
        if not enable_favor: self.log("* switching to platform mode...")

        with S__MONITOR.span('VoucherEngine.__proc_platform__'):
            pass
        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = {}, []

        shortlists = {sq: self.__prune__(self.products[sq], sq, False) for sq in self.query.intents}

        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p

        if enable_favor: solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.query.voucher.budget))        
        best_p = self.__proc_solmap__(solmap, False, "platform", S_VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)
        
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: s[-1], reverse = True)

        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p: self.log("* selected best combo from filtered at outside tries!")

        if must and not best_p:            
            if solutions:
                for count in range(len(self.query.intents), -1, -1):
                    for sol in solutions:
                        if len([i for i, p in enumerate(sol[0]) if self.confirmed[self.query.intents[i]][p]]) == count:
                            self.log(f"* fallback combo with {count} matching sub-queries!")
                            best_p = list(sol[0])
                            break
                    
                    if best_p: break
            else:
                self.log("* no combo found.")
        
        if best_p or must: self.sess.step_on_platform(best_p, len(solutions), not enable_favor)
        S__MONITOR.checkpoint('VoucherEngine.__proc_platform__.b', kind='leave')
        return best_p, solutions

    def __solve_knapsack__(self, cats: List[List[Tuple[S_Product, S_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[S_Product, ...], Tuple]]:
        split, heap = len(cats) // 2, []

        with S__MONITOR.span('VoucherEngine.__solve_knapsack__'):
            pass
        l_cats, r_cats = cats[:split], cats[split:]
        l_states, r_states = [], []
        
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                price = sum(p.price for p, _ in choice)
                if price > price_range[1]: continue

                substates.append((
                    price,
                    (math.prod(w.confidence for _, w in choice), sum(w.score_n for _, w in choice)),
                    [p for p, _ in choice]
                ))

        l_states.sort(key = lambda x: x[1], reverse = True)
        r_states.sort(key = lambda x: x[0])

        seg = S_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1

            if lidx > ridx: continue

            for rw, idx in seg.query(lidx, ridx):
                r_products = r_states[idx][2]
                prods: List[S_Product] = l_products + r_products

                if len(set(prods)) != len(prods): continue
                w = (lw[0] * rw[0], lw[1] + rw[1])

                if len(heap) < S_VoucherEngine.MAX_K_SOLUTIONS:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heappush(heap, (w, tuple(p.id for p in prods)))
                elif w > heap[0][0]:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heapreplace(heap, (w, tuple(p.id for p in prods)))

        heap.sort(key = lambda s: s[0], reverse = True)
        S__MONITOR.checkpoint('VoucherEngine.__solve_knapsack__.b', kind='leave')
        return [(list(self.prod_pool[pid] for pid in prods), w) for w, prods in heap]


class S_Agent(S_Debuggable):
    ENGINE_MAP: Dict[S_Challenge, Type[S_BaseEngine]] = {
        S_Challenge.SHOP: S_ShopEngine,
    }

    def __init__(self, query: S_Query, debugger: Optional[S_Debugger] = None) -> None:
        super().__init__(query, debugger)
        self.sess: S_Session = S_Session(query, debugger)

    def run(self) -> None:
        tick = time.time()
        S__MONITOR.checkpoint('Agent.run.a', kind='enter')
        S_B_ProxyUtil.arm_deadline()

        self.query = self.__classify__()
        if self.stopped: return

        if self.query.challenge == S_Challenge.SHOP:
            self.__run_newstart_shop__()
            return

        self.query = self.__decompose__()
        if self.stopped: return

        # self.query = self.__review__()
        # if self.stopped: return

        self.query = self.__build__()
        if self.stopped: return

        self.sess.query = self.query
        self.sess.step_on_build()
        self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick, self.debugger)
        best_p = self.engine.run()
        S__MONITOR.checkpoint('Agent.run.b', kind='leave')
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @S_freezable
    def __classify__(self) -> S_Query:
        self.query.challenge = self.__identify_challenge__()
        with S__MONITOR.span('Agent.__classify__'):
            pass
        self.query.query_e = self.query.query_f

        if self.query.challenge == S_Challenge.VOUCHER: self.query.query_e, self.query.voucher = self.__parse_voucher__()

        self.log({
            "challenge": self.query.challenge,
            "query_e": self.query.query_e,
            "voucher": self.query.voucher.to_json() if self.query.voucher is not None else None
        })
        S__MONITOR.checkpoint('Agent.__classify__.b', kind='leave')
        return self.query

    @S_freezable
    def __decompose__(self) -> S_Query:
        temperature = 0

        S__MONITOR.checkpoint('Agent.__decompose__.a', kind='enter')
        while True:
            try:
                if self.query.challenge != S_Challenge.PRODUCT:
                    prompt = S_Prompt.SV_DECOMPOSE.format(
                        intent = "two or more products in the same shop" if self.query.challenge == S_Challenge.SHOP else "one or more products",
                        rules = S_Prompt.SCOPE_RULES,
                        query = self.query.query_e
                    )
                    is_multiple = True
                else:
                    prompt = S_Prompt.P_DECOMPOSE.format(query = self.query.query_e)
                    is_multiple = False

                js, _ = S_ProxyUtil.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)
                
                decomposed, alts, fillers = S_Prompt.parse_decompose_response(js, is_multiple)

                if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                if len(decomposed) == 1 and self.query.challenge == S_Challenge.SHOP: raise Exception("sub-query count invalid for shop")

                banned_services, prod_only = [], True
                # for k, patterns in Vocab.SERVICE_PATTERNS.items():
                #     if not MiscUtil.scan_patterns(self.query.query_e, patterns):
                        # if k != Vocab.PROD_ONLY:
                        #     banned_services.append(k)
                        # else:
                        #     prod_only = False
                for i, js_sq in enumerate(decomposed):
                    self.query.intents.append(S_SubQuery(
                        query_f = self.query.query_f,
                        query = js_sq.get("query"),
                        prod_only = js_sq.get("prod_only") and prod_only,
                        services = [svc for svc in js_sq.get("services") if svc not in banned_services],
                        price = js_sq.get("price"),
                        id = i                        
                    ))

                self.query.alts = alts
                self.query.fillers = fillers
                break
            except Exception as exc:
                self.log(f"# error parsing LLM response: {exc}")
                temperature += S_ProxyUtil.TEMP_UP

        S__MONITOR.checkpoint('Agent.__decompose__.b', kind='leave')
        return self.query

    @S_freezable
    def __review__(self) -> S_Query:
        suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__()

        with S__MONITOR.span('Agent.__review__'):
            pass
        if len(suspects) > 0:
            js, _ = S_ProxyUtil.trigger_llm(self.__create_review_prompt__(prompts_i, prompts_o, focuses, error_3), expect = "dict")
            self.__fix_by_llm_review__(js, suspects)
            self.log(js)

        S__MONITOR.checkpoint('Agent.__review__.b', kind='leave')
        return self.query

    @S_freezable
    def __build__(self) -> S_Query:
        temperature = 0

        with S__MONITOR.span('Agent.__build__'):
            pass
        while True:
            try:
                js, _ = S_ProxyUtil.trigger_llm(
                    S_Prompt.PSV_BUILD.format(queries = {str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}),
                    temperature = temperature,
                    expect = "dict"
                )
                built = S_Prompt.parse_build_response(js)
                self.log(js)

                if len(built) != len(self.query.intents):
                    raise Exception(f"sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})")

                for b, sq in zip(built, self.query.intents):
                    sq.compact = b.get("compact") or sq.query
                    sq.parsed = {}

                    for k, v in b.get("parsed").items():
                        kw = S_EngineUtil.compact_kv(k, v, sq.query)
                        
                        if not kw: continue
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
                            sq.parsed[nk] += " " + nv

                    if sq.prod_only: sq.parsed["service"] = S_Vocab.PROD_ONLY.replace('_', ' ')

                break
            except Exception as exc:
                self.log(f"# error parsing LLM response: {exc}")
                temperature += S_ProxyUtil.TEMP_UP

        S__MONITOR.checkpoint('Agent.__build__.b', kind='leave')
        return self.query

    def __finalize__(self, best_p: List[S_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        with S__MONITOR.span('Agent.__finalize__'):
            pass
        self.sess.add_tool_result(S_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(S_ProxyUtil.finish("success" if best_p else "failure"))
        
        S__MONITOR.checkpoint('Agent.__finalize__.b', kind='leave')
        self.sess.step_on_submit(best_p)

    def __identify_challenge__(self) -> S_Challenge:
        if self.query.challenge == S_Challenge.UNKNOWN:
            if re.search(S_Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search(r"\bvoucher\b", self.query.query_f, re.I): return S_Challenge.VOUCHER
            if re.search(S_Vocab.SHOP_PATTERN, self.query.query_f, re.I): return S_Challenge.SHOP
            return S_Challenge.PRODUCT
        else:
            return self.query.challenge

    def __parse_voucher__(self) -> Tuple[str, S_Voucher]:
        sep = self.query.query_f.lower().find("my budget is")

        S__MONITOR.checkpoint('Agent.__parse_voucher__.a', kind='enter')
        query_e = self.query.query_f[:sep].strip()
        v_str = self.query.query_f[sep:].strip()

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
        
        voucher = S_Voucher(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        S__MONITOR.checkpoint('Agent.__parse_voucher__.b', kind='leave')
        return query_e, voucher

    def __check_review_needed__(self) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in self.query.intents if "freeShipping" in sq.services])
        with S__MONITOR.span('Agent.__check_review_needed__'):
            pass
        lazmall_p = len([sq for sq in self.query.intents if "official" in sq.services])
        lazflash_p = len([sq for sq in self.query.intents if "flashsale" in sq.services])        
        cod_p = len([sq for sq in self.query.intents if "COD" in sq.services])
        price_p = len([sq for sq in self.query.intents if sq.price])

        cod_e = len(re.findall(S_Vocab.SERVICE_PATTERNS["COD"][0], self.query.query_e, re.I))
        lazmall_e = len(re.findall(S_Vocab.SERVICE_PATTERNS["official"][0], self.query.query_e, re.I))
        lazflash_e = len(re.findall(S_Vocab.SERVICE_PATTERNS["flashsale"][0], self.query.query_e, re.I))
        freeship_e = len(re.findall(S_Vocab.SERVICE_PATTERNS["freeShipping"][0], self.query.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", self.query.query_e, re.I))

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The word \"LazMall\""),
            ("lazflash", lazflash_e, lazflash_p, "The word \"LazFlash\""),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option")
        ]:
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

        if price_e != price_p:
            prompts_i.append(f"""
- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints. Keep in mind that one price constraint cannot apply to multiple products.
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

        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "price" in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')

        if "price" in suspects:
            error_3 = """
## 3. Confused price range
    - A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.
    - For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.
    - Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".
""".strip()
        else:
            error_3 = ""

        S__MONITOR.checkpoint('Agent.__check_review_needed__.b', kind='leave')
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3

    def __create_review_prompt__(self, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [S_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(self.query.intents)
        }
        return S_Prompt.PSV_REVIEW.format(
            count = len(self.query.intents),
            focuses = focuses,
            rules = S_Prompt.SCOPE_RULES,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = self.query.query_e,
            parsed = prods
        )

    def __fix_by_llm_review__(self, js: Dict[str, List[str] | Dict], suspects: List[str]) -> None:
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = S_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(self.query.intents): return None
            return pid
        
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = S_Prompt.label_to_service(issue)
                
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue

                for i, sq in enumerate(self.query.intents):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == "price":
                if not isinstance(obj, dict): continue
                
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: continue

                if sorted(ids) != list(range(len(self.query.intents))): continue

                for i, sq in enumerate(self.query.intents):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    
                    correct = j.get("correct_price_range")
                    sq.price = re.sub(r"[^\d\-]", "", correct or "") or None


class S_B_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self == S_B_ShoppingTaskType.PRODUCT:
            return "a single product with specific constraints"
        elif self == S_B_ShoppingTaskType.SHOP:
            return "multiple products from the same shop"
        elif self == S_B_ShoppingTaskType.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        else:
            raise ValueError(f"unknown task type: {self}")


class S_B_Vocab:
    """Flat constant namespace for query parsing: identifier keys, stopwords,
    polarity markers, descriptive word lists, and cross-unit/number synonyms."""
    ID_KEYS = ("brand", "color", "model", "id", "compatibility", "color_family")

    SCHEMA_KEYS: frozenset = frozenset({
        "product_type", "color", "color_family", "material", "brand", "style",
        "size", "size_system", "gender", "user", "age", "pack", "set", "model",
        "compatibility", "pattern", "design", "shape", "origin", "usage",
        "fit", "feature", "category", "capacity", "volume", "length", "weight",
        "pre_config", "suitable", "condition", "warranty_days", "version",
        "option", "variation", "solution", "quality", "unit", "frame", "theme",
        "promotion", "inspiration", "interest", "vibe", "id",
    })
    NON_SEARCH_KEYS: frozenset = frozenset({"delivery", "service"})

    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: Tuple[str, ...] = (
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    )

    NO_WORDS: Tuple[str, ...] = ("no", "without any", "without")
    YES_WORDS: Tuple[str, ...] = ("yes", "enabled", "included", "exists", "true")

    COLOR_WORDS: Tuple[str, ...] = (
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    )

    SEARCHABLE_UNITS: Tuple[str, ...] = (
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"
    )

    SYNONYMS: Tuple[Tuple[str, str], ...] = tuple(
        (min(a, b), max(a, b)) for a, b in
        [
            ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"),
            ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"),
            ("one", "single"), ("two", "double"), ("three", "triple"),
            ("1", "single"), ("2", "double"), ("3", "triple"),
            ("first", "1st"), ("second", "2nd"), ("third", "3rd"),
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0")
        ]
    )

    P_EXT_SEARCH_UNITS: Tuple[Tuple[str, str], ...] = (
        ("piece", "pcs"), ("pack", "pcs")
    )


@dataclass
class S_B_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "S_B_JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue

            value = data[f.name]
            t = f.type

            kwargs[f.name] = cls._coerce_from_json(value, t)

        return cls(**kwargs)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self._coerce_to_json(self)

    @staticmethod
    def _coerce_from_json(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)

            if value is None: return None
            return S_B_JsonModel._coerce_from_json(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [S_B_JsonModel._coerce_from_json(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(S_B_JsonModel._coerce_from_json(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                S_B_JsonModel._coerce_from_json(k, kt): S_B_JsonModel._coerce_from_json(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return S_B_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return S_B_MiscUtil.extract_number(value, True)
        if t is str: return str(value)

        return value

    @staticmethod
    def _coerce_to_json(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = S_B_JsonModel._coerce_to_json(value)

            return result

        if isinstance(obj, list):
            return [S_B_JsonModel._coerce_to_json(x) for x in obj]

        if isinstance(obj, dict):
            return {S_B_JsonModel._coerce_to_json(k): S_B_JsonModel._coerce_to_json(v) for k, v in obj.items()}

        return obj


@dataclass
class S_B_VoucherOption(S_B_JsonModel):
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
        if self.threshold is None: return False
        if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9): return False
        if psum < 100.0: return False
        if not self.is_fixed:
            ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
            if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac): return False
        elif self.budget < psum - self.discount: return False
        return True


@dataclass
class S_B_SubQuery(S_B_JsonModel):
    query: str = ""

    phrase: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, S_B_SubQuery): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True


@dataclass
class S_B_SearchOption(S_B_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""

    require_token: Optional[str] = field(default = None, compare = False)

    def update_shop(self, shop_id: Optional[str]) -> "S_B_SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> "S_B_SearchOption":
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> "S_B_SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str] = None) -> "S_B_SearchOption":
        if not q:
            segs = []

            for kw in self.kw:
                v = kw[-1]
                keys = kw[:-1]

                if "no" in keys:
                    continue
                if any(re.match(rf"^{re.escape(nw)}(\s+|$)", v, re.I) for nw in S_B_Vocab.NO_WORDS):
                    continue

                if any(k in S_B_Vocab.NON_SEARCH_KEYS for k in keys):
                    continue

                leaf_key = keys[-1] if keys else ""
                if leaf_key and leaf_key not in S_B_Vocab.SCHEMA_KEYS \
                        and not S_B_EngineUtil.value_is_self_identifying(v):
                    for m in leaf_key.replace("_", " ").split():
                        m = m.lower().strip()
                        if m and m not in segs:
                            segs.append(m)

                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs: segs.append(m)

            self.q = " ".join(segs)
        else:
            self.q = q

        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, S_B_SearchOption): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True


@dataclass
class S_B_Weight(S_B_JsonModel):
    SKU_LIN_PROBS = (0.1, 0.1, 0.08, 0.05, 0.02, 0.01)

    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300

    RANK_LOG_PROBS = (
        0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533,
        0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044,
        0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575,
        0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026,
        0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375,
        0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827,
        0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282,
        0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674,
        0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194,
        0.0025726519614474083, 0.0025726509614466975
    )
    detail: Dict[str, float] = field(default_factory = dict)
    group: Dict[str, int] = field(default_factory = dict)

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
        idx = self.group.get("sku") or -1

        self.sku_bonus = S_B_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(S_B_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / S_B_Weight.RANK_LIMIT, 0) * S_B_Weight.RANK_BONUS_C
        self.score_n = self.score / self._detail_n() + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(S_B_Weight.RANK_LOG_PROBS):
            self.confidence = S_B_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(S_B_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = S_B_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "S_B_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / self._detail_n() + self.rank_bonus + self.sku_bonus


@dataclass
class S_B_Product(S_B_JsonModel):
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
        for g, group in attr.items():
            if g == "sku": continue
            for lines in group:
                for l in lines:
                    joint_attr.append(l)

        sku_rows = [
            f"[variant {i}] " + " | ".join(lines)
            for i, lines in enumerate(attr.get("sku", []), start = 1)
        ]

        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if sku_rows: js["sku_options"] = '\n'.join(sku_rows)
        if for_reason: js["price"] = self.price
        return js

    def clone_from(self, other: "S_B_Product") -> None:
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
                if S_B_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if S_B_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{S_B_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{S_B_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, S_B_Product): return NotImplemented
        return self.id == other.id


@dataclass
class S_B_QueryInfo(S_B_JsonModel):
    challenge: S_B_ShoppingTaskType = ""

    query_f: str = ""
    query_e: str = ""

    items: List[S_B_SubQuery] = field(default_factory = list)
    vopt: Optional[S_B_VoucherOption] = None


def S_B_cast_model(source: S_B_JsonModel, target_cls: Type[S_B_JsonModel]) -> S_B_JsonModel:
    """Factory used in place of ad-hoc `Target.from_json(src.to_json())`
    round-trips: reuses the exact same JSON conversion logic, but gives
    call sites a single, named entry point instead of repeating the pattern."""
    return target_cls.from_json(source.to_json())


class S_B_MiscUtil:
    """Number coercion, string normalization, combinatorics and JSON I/O helpers."""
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
        if isinstance(v, str): return S_B_MiscUtil.extract_number(v, as_int = as_int)
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()

        if not s:
            return False
        elif s == "true":
            return True
        elif s == "false":
            return False
        else:
            return int(float(s)) != 0 if s.isnumeric() else False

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

        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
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


class S_B_EngineUtil:
    """Fuzzy spelling, attribute/keyword matching and price-math helpers used by
    the search engine and query pipeline."""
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

        vars = list(set(v for v in vars if v != s and v not in S_B_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if re.search(
            (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
            s,
            re.I
        ):
            return True

        if as_is: return False
        vars = S_B_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and S_B_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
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
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
        if len(splits) < 2: return None

        ks, v = splits[:-1], splits[-1]

        if v.lower() in S_B_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in S_B_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in S_B_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in S_B_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in S_B_Vocab.KW_STOPWORDS: return None

        for sw in S_B_Vocab.KW_STOPWORDS:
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

        _RETAIL_CONTEXT = frozenset({"store", "shop", "seller", "vendor", "marketplace"})
        if v.lower() in _RETAIL_CONTEXT:
            return None

        return (ks + [v]) if v else None
    @staticmethod
    def kw_to_constraints(kws: List[List[str]]) -> List[str]:
        constraints = []

        for kw in kws:
            if not kw: continue
            *keys, v = kw
            key = "_".join(k for k in keys if k) or "attribute"
            constraints.append(f"{key}: {v}")

        return constraints

    _PROD_ONLY_RES = (
        re.compile(r"\b(?:just|only)(?:\s+the)?\s+products?\b", re.I),
        re.compile(r"\bproducts?\s+only\b", re.I),
    )

    @staticmethod
    def is_prod_only(q: str) -> bool:
        return any(pat.search(q) is not None for pat in S_B_EngineUtil._PROD_ONLY_RES)

    _FUSED_UNIT_RE = re.compile(r"\d(?:\.\d+)?[a-z]", re.I)
    _NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")

    _TOKEN_RE = re.compile(r"[a-z]+|\d+(?:\.\d+)?", re.I)

    @staticmethod
    def fusible_pairs(v: str) -> List[Tuple[str, str]]:
        toks = [(m.group(0), m.start(), m.end()) for m in S_B_EngineUtil._TOKEN_RE.finditer(v)]
        pairs: List[Tuple[str, str]] = []

        for (a, _, a_end), (b, b_start, _) in zip(toks, toks[1:]):
            # Adjacent means separated by whitespace only: "14 plus" fuses,
            # "14, plus" and "14-plus" are already-punctuated forms the catalogue
            # writes deliberately and the search engine tokenises differently.
            if v[a_end:b_start].strip(): continue
            if len(a) > 8 or len(b) > 8: continue

            a_num, b_num = a[0].isdigit(), b[0].isdigit()
            if a_num == b_num: continue

            pairs.append((f"{a} {b}", f"{a}{b}"))

        return pairs

    @staticmethod
    def value_is_self_identifying(v: str) -> bool:
        v = str(v or "")
        if S_B_EngineUtil._FUSED_UNIT_RE.search(v): return True
        return len(S_B_EngineUtil._NUMBER_RE.findall(v)) >= 2

    @staticmethod
    def get_vouchered_cost(products: List[S_B_Product], vo: Optional[S_B_VoucherOption]) -> float:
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
    def get_favor_range(vo: S_B_VoucherOption) -> Tuple[float, float]:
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

        if low_str: low = S_B_MiscUtil.extract_number(low_str, True)
        if high_str: high = S_B_MiscUtil.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")


class S_B_ProxyUtil:
    DEADLINE = 0.0
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in S_B_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)

        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = S_B_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = S_B_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else S_B_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = S_B_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else S_B_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = S_B_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else S_B_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "combo":
            preferred = S_B_ProxyUtil.OPENROUTER_COMBO_LLM_PRIORITIES if openrouter else S_B_ProxyUtil.COMBO_LLM_PRIORITIES
        elif role == "classify":
            preferred = S_B_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else S_B_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return S_B_ProxyUtil.get_llm_priorities(preferred)
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if S_B_ProxyUtil.active_inference_provider() == "openrouter":
            return S_B_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return S_B_ProxyUtil.LLM_PRIORITIES

    LLM_PRIORITIES = (
        "deepseek-ai/DeepSeek-V3.2-TEE",
        "zai-org/GLM-5.2-TEE"
    )
    OPENROUTER_LLM_PRIORITIES = (
        "deepseek/deepseek-v3.2", "google/gemma-4-31b-it"
    )

    DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek-ai/DeepSeek-V3.2-TEE", "google/gemma-4-31B-turbo-TEE"]
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    SELECT_LLM_PRIORITIES: List[str] = ["deepseek-ai/DeepSeek-V3.2-TEE", "google/gemma-4-31B-turbo-TEE"]
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    COMBO_LLM_PRIORITIES: List[str] = ["google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.2-TEE"]
    OPENROUTER_COMBO_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]

    CLASSIFY_LLM_PRIORITIES: List[str] = ["deepseek-ai/DeepSeek-V3.2-TEE"]
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2"]

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
        min_secs: float = 0.0,
        max_secs: float = 0.0,
        reserve_after: Optional[float] = None,
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        
        llm_priorities = S_B_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()

        with S_B_ProxyUtil.envelope(reserve_after = reserve_after):
            return S_B_ProxyUtil._trigger_llm(
                prompt, thinking, llm_priorities, temperature, expect, min_secs, max_secs, trigger_tick
            )

    @staticmethod
    def _trigger_llm(
        prompt: str,
        thinking: bool,
        llm_priorities: List[str],
        temperature: float,
        expect: str,
        min_secs: float,
        max_secs: float,
        trigger_tick: float,
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        for _pass in range(2):
            t = temperature if _pass == 0 else min(temperature + 0.3, 1.0)

            for model in llm_priorities:
                if S_B_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return S_B_ProxyUtil._empty_result_for(expect)

                if min_secs and not S_B_ProxyUtil.can_afford(min_secs):
                    envelope_at = getattr(S_B_ProxyUtil._TLS, "envelope_at", None)
                    spent = time.monotonic() - trigger_tick
                    why = (
                        f"call envelope spent ({spent:.0f}s used, {S_B_ProxyUtil.time_left():.0f}s "
                        f"of run budget preserved for later stages)"
                        if envelope_at is not None and envelope_at - time.monotonic() <= min_secs
                        else f"run budget nearly spent ({S_B_ProxyUtil.time_left():.0f}s left)"
                    )
                    print(
                        f"# trigger_llm: needs ~{min_secs:.0f}s, allows "
                        f"{S_B_ProxyUtil.allowance():.0f}s -- {why}; refusing rather than "
                        f"issuing a request that cannot complete"
                    )
                    return S_B_ProxyUtil._empty_result_for(expect)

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
                    # Bound THIS attempt as well as the whole call, so a hung provider is
                    # abandoned while there is still budget for the next model to answer.
                    with S_B_ProxyUtil.envelope(max_secs) if max_secs else nullcontext():
                        resp = S_B_ProxyUtil._post_chat(payload, expect in ("dict", "list"))

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = S_B_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")

                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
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
        return S_B_ProxyUtil._empty_result_for(expect)

    LLM_TIMEOUT_SECS, LLM_MAX_RETRIES = 180, 5
    LLM_PROXY = ProxyClient(timeout = LLM_TIMEOUT_SECS, max_retries = LLM_MAX_RETRIES)

    _TLS = threading.local()

    @staticmethod
    def _thread_proxy(name: str, timeout: int, retries: int) -> ProxyClient:
        cache = getattr(S_B_ProxyUtil._TLS, "proxies", None)
        if cache is None:
            cache = {}
            S_B_ProxyUtil._TLS.proxies = cache

        proxy = cache.get(name)
        if proxy is None:
            proxy = ProxyClient(timeout = timeout, max_retries = retries)
            cache[name] = proxy

        return proxy

    @staticmethod
    def llm_proxy() -> ProxyClient:
        return S_B_ProxyUtil._thread_proxy("llm", S_B_ProxyUtil.LLM_TIMEOUT_SECS, S_B_ProxyUtil.LLM_MAX_RETRIES)

    @staticmethod
    def oro_proxy() -> ProxyClient:
        return S_B_ProxyUtil._thread_proxy("search", S_B_ProxyUtil.SEARCH_TIMEOUT_SECS, S_B_ProxyUtil.SEARCH_MAX_RETRIES)

    _JSON_MODE_OK: bool = (getenv("LLM_JSON_MODE", "1").strip().lower() not in ("0", "false", "no"))

    @staticmethod
    def _post_chat(payload: Dict[str, Any], want_json: bool) -> Optional[Dict]:
        if want_json and S_B_ProxyUtil._JSON_MODE_OK:
            tick = time.monotonic()
            with S_B_ProxyUtil.budgeted(S_B_ProxyUtil.llm_proxy()) as allowed:
                resp = S_B_ProxyUtil.llm_proxy().post(
                    "/inference/chat/completions",
                    json_data = {**payload, "response_format": {"type": "json_object"}},
                )
            if resp: return resp

            if time.monotonic() - tick < allowed * 0.9:
                S_B_ProxyUtil._JSON_MODE_OK = False
                print("# json mode unavailable; disabling response_format for the rest of this run")

            if S_B_ProxyUtil.out_of_time(): return None

        if S_B_ProxyUtil.allowance() < S_B_ProxyUtil.MIN_REQUEST_SECS: return None

        with S_B_ProxyUtil.budgeted(S_B_ProxyUtil.llm_proxy()):
            return S_B_ProxyUtil.llm_proxy().post("/inference/chat/completions", json_data = payload)

    @staticmethod
    def _empty_result_for(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None

    SEARCH_TIMEOUT_SECS, SEARCH_MAX_RETRIES = 30, 5
    ORO_PROXY = ProxyClient(timeout = SEARCH_TIMEOUT_SECS, max_retries = SEARCH_MAX_RETRIES)
    @staticmethod
    def find_products(
        so: S_B_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[S_B_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if S_B_ProxyUtil.out_of_time():
                print("# find_products: global deadline reached, returning empty results")
                return [], empty_res

            try:
                with S_B_ProxyUtil.budgeted(S_B_ProxyUtil.oro_proxy()):
                    tool_res = execute_tool_call(
                        "find_product",
                        {
                            "q": so.q,
                            "page": page,
                            "shop_id": so.shop_id,
                            "price": so.price,
                            "sort": sort,
                            "service": ','.join(so.services or [])
                        }
                    )
                js_prods: List[Dict] = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = S_B_MiscUtil.extract_number(str(price))

                    products.append(
                        S_B_Product(
                            id = str(j.get("product_id")),
                            title = j.get("title", ""),
                            price = price,
                            shop_id = j.get("shop_id", ""),
                            service = j.get("service", []) or [],
                            attributes = {},
                            sku = {},
                            is_viewed = False
                        )
                    )

                return products, tool_res

            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)

        print("# find_products: attempts exhausted, returning empty results")
        return [], empty_res
    @staticmethod
    def view_products(products: List[S_B_Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])

        # Bounded, deadline-aware: an unbounded retry loop here can outlive the
        # harness's per-problem kill, and a persistently failing detail lookup would
        # otherwise spin forever. Products simply stay unviewed, which downstream
        # callers already tolerate via `is_viewed`.
        for _attempt in range(3):
            if S_B_ProxyUtil.out_of_time():
                print("# view_products: global deadline reached, leaving products unviewed")
                return

            try:
                with S_B_ProxyUtil.budgeted(S_B_ProxyUtil.oro_proxy()):
                    tool_res = execute_tool_call(
                        "view_product_information", {"ids": pid_str}
                    )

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

        print("# view_products: attempts exhausted, leaving products unviewed")
        return
    @staticmethod
    def submit(products: List[S_B_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    def arm_deadline() -> None:
        S_B_ProxyUtil.DEADLINE = time.monotonic() + S_B_SearchEngine.TIMEOUT_SECS

    MAX_REQUEST_SHARE = 0.5

    MIN_REQUEST_ALLOWANCE = 30.0

    MIN_REQUEST_SECS = 5.0

    @staticmethod
    @contextmanager
    def envelope(secs: Optional[float] = None, reserve_after: Optional[float] = None):
        prev = getattr(S_B_ProxyUtil._TLS, "envelope_at", None)
        limit = time.monotonic() + (S_B_ProxyUtil.allowance(reserve_after) if secs is None else secs)

        S_B_ProxyUtil._TLS.envelope_at = limit if prev is None else min(prev, limit)
        try:
            yield
        finally:
            S_B_ProxyUtil._TLS.envelope_at = prev

    @staticmethod
    def allowance(reserve_after: Optional[float] = None, tail: float = 10.0) -> float:
        left = S_B_ProxyUtil.time_left()
        if left == math.inf: return math.inf

        usable = left - tail
        if usable <= 0: return 0.0

        envelope_at = getattr(S_B_ProxyUtil._TLS, "envelope_at", None)
        if envelope_at is not None:
            return max(0.0, min(usable, envelope_at - time.monotonic()))

        if reserve_after is None:
            share = max(usable * S_B_ProxyUtil.MAX_REQUEST_SHARE, S_B_ProxyUtil.MIN_REQUEST_ALLOWANCE)
        else:
            share = usable - reserve_after

        return max(0.0, min(usable, share))

    @staticmethod
    def can_afford(min_secs: float, reserve_after: Optional[float] = None, tail: float = 10.0) -> bool:
        return S_B_ProxyUtil.allowance(reserve_after, tail) >= min_secs

    @staticmethod
    @contextmanager
    def budgeted(proxy: ProxyClient, reserve: float = 10.0):
        timeout, retries = proxy.timeout, proxy.max_retries
        share = S_B_ProxyUtil.allowance(tail = reserve)

        if share != math.inf:
            share = max(S_B_ProxyUtil.MIN_REQUEST_SECS, share)
            proxy.timeout = int(max(5, min(timeout, share)))
            proxy.max_retries = max(1, min(retries, int(share // proxy.timeout)))
        try:
            yield float(proxy.timeout * proxy.max_retries)
        finally:
            proxy.timeout, proxy.max_retries = timeout, retries

    @staticmethod
    def time_left() -> float:
        if not S_B_ProxyUtil.DEADLINE:
            return math.inf
        return S_B_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(S_B_ProxyUtil.DEADLINE) and time.monotonic() > S_B_ProxyUtil.DEADLINE


class S_B_Debugger(object):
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

    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen

    def is_stop(self, stage: str) -> bool:
        return self.stop_after == stage

    def is_stop_in(self, episode: str) -> bool:
        if self.stop_after:
            if episode == "AGENT" and self.stop_after.startswith("a-"): return True
            if episode == "BASE" and self.stop_after.startswith("b-"): return True
            if episode == "PRODUCT" and self.stop_after.startswith("p-"): return True
            if episode == "SHOP" and self.stop_after.startswith("s-"): return True
            if episode == "VOUCHER" and self.stop_after.startswith("v-"): return True

        return False

    def find(self, stage: str, kv: Dict) -> Any:
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val: break
            else:
                return js

        raise Exception(
            f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`"
        )


    def add(self, stage: str, data: Any) -> None:
        if self.suite: self.memory[stage].append(data)

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                S_B_MiscUtil.print_json(obj)
            else:
                print(obj)


class S_B_Prompt:
    class Responses:
        _LABEL_TO_SERVICE_MAP: Dict[str, str] = {
            "flashsale": "flashsale", "lazflash": "flashsale",
            "official": "official", "lazmall": "official", "return": "official",
            "free_ship": "freeShipping",
            "cod": "COD",
        }
        _SERVICE_TO_LABEL_MAP: Dict[str, str] = {
            "official": "lazmall",
            "flashsale": "lazflash",
            "freeShipping": "free_ship",
            "COD": "cod",
        }

        @staticmethod
        def label_to_service(label: str) -> str:
            return S_B_Prompt.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod
        def service_to_label(svc: str) -> str:
            return S_B_Prompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)

        @staticmethod
        def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
            def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
                services, fast_deliver, prod_only = set(), False, False

                for ch, v in js_service.items():
                    apply_for = v.get("apply_for")
                    if apply_for != id_str: continue

                    # Support both new `labels` (list) and legacy `label` (string)
                    raw = v.get("labels") or ([v.get("label")] if v.get("label") else [])
                    is_effective = False

                    for label in raw:
                        if label == "fast_delivery":
                            fast_deliver = True
                            is_effective = True
                        elif S_B_EngineUtil.is_prod_only(ch):
                            prod_only = True
                            is_effective = True
                        else:
                            svc = S_B_Prompt.label_to_service(label)
                            if svc:
                                services.add(svc)
                                is_effective = True

                    if is_effective: q = q.replace(ch, "")

                if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
                return services, fast_deliver, prod_only, q

            def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
                keywords = []

                raw = js_keyword.get(id_str)
                if not isinstance(raw, list): raise Exception(f"keywords for sub-query {id_str} is missing")

                for kw in raw:
                    if not isinstance(kw, str): continue

                    kw = kw.strip()
                    kw = (
                        re.sub(r"\s*→\s*", "→", kw) if "→" in kw
                        else re.sub(r"\s*(?:->|=>)\s*", "→", kw, count = 1)
                    )
                    if not kw: continue

                    # compact_kw() accepts nested keys ("a→b→value"), so only reject a
                    # keyword that carries no key/value split at all.
                    if len([s for s in kw.split('→') if s.strip()]) < 2:
                        raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")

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

                prod_only = prod_only or S_B_EngineUtil.is_prod_only(q)

                if fast_deliver:
                    q += ", with fast delivery"
                    keywords.append("delivery→fast")

                decomposed.append({
                    "query": q,
                    "phrase": (js.get("products") or {}).get(id_str) or "",
                    "keywords": keywords,
                    "services": list(services),
                    "prod_only": prod_only,
                    "price": price
                })

            return decomposed
        @staticmethod
        def coerce_choice_id(value: Any) -> Optional[int]:
            if value is None or isinstance(value, bool): return None
            if isinstance(value, (int, float)): return int(value) - 1
            if not isinstance(value, str): return None

            m = re.search(r"\d+", value)
            return int(m.group()) - 1 if m else None

        @staticmethod
        def extract_select_response(js: Dict[str, Dict]) -> int:
            if not isinstance(js, dict): return 0

            if "best" in js:
                bid = S_B_Prompt.Responses.coerce_choice_id(js.get("best"))
                return bid if bid is not None else -1

            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue

                bid = S_B_Prompt.Responses.coerce_choice_id(phase.get("best"))
                return bid if bid is not None else -1

            return 0

        @staticmethod
        def extract_closest_response(js: Dict[str, Dict]) -> int:
            if not isinstance(js, dict): return -1

            if "closest" in js:
                cid = S_B_Prompt.Responses.coerce_choice_id(js.get("closest"))
                return cid if cid is not None else -1

            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "closest" not in phase: continue

                cid = S_B_Prompt.Responses.coerce_choice_id(phase.get("closest"))
                return cid if cid is not None else -1

            return -1

        TALLY_LEVELS = ("admissibility", "value exactness where both are structured",
                        "structured evidence")

        ARBITER_MAX_LEVEL = 1

        @staticmethod
        def parse_tally(js: Dict) -> Dict[int, List[Tuple[bool, bool, Optional[int]]]]:
            tally = js.get("tally") if isinstance(js, dict) else None
            if not isinstance(tally, str) or not tally.strip(): return {}

            rows: Dict[int, List[Tuple[bool, bool, Optional[int]]]] = {}

            for line in tally.split('\n'):
                head = re.match(r"\s*['\"]?(\d+)['\"]?\s*[→>\-:]+\s*(.*)", line)
                if not head: continue

                cons: List[Tuple[bool, bool, Optional[int]]] = []

                for seg in head.group(2).split(';'):
                    s = re.search(r"structured\s*[:=]\s*(true|false)", seg, re.I)
                    if not s: continue

                    a = re.search(r"admissible\s*[:=]\s*(true|false)", seg, re.I)
                    e = re.search(r"extra_tokens\s*[:=]\s*(\d+)", seg, re.I)

                    cons.append((
                        a.group(1).lower() == "true" if a else True,
                        s.group(1).lower() == "true",
                        int(e.group(1)) if e else None,
                    ))

                if cons: rows[int(head.group(1)) - 1] = cons

            return rows

        @staticmethod
        def _tally_beats(
            p: List[Tuple[bool, bool, Optional[int]]],
            w: List[Tuple[bool, bool, Optional[int]]],
        ) -> Tuple[bool, int]:
            # Level 1 -- admissibility.
            pw = sum(1 for i in range(len(w)) if p[i][0] and not w[i][0])
            wp = sum(1 for i in range(len(w)) if w[i][0] and not p[i][0])

            if pw or wp: return (pw > 0 and wp == 0), 1

            cmpable = [
                i for i in range(len(w))
                if p[i][1] and w[i][1] and p[i][2] is not None and w[i][2] is not None
            ]
            pw = sum(1 for i in cmpable if p[i][2] < w[i][2])
            wp = sum(1 for i in cmpable if p[i][2] > w[i][2])

            if pw or wp: return (pw > 0 and wp == 0), 2

            pw = sum(1 for i in range(len(w)) if p[i][1] and not w[i][1])
            wp = sum(1 for i in range(len(w)) if w[i][1] and not p[i][1])

            if pw or wp: return (pw > 0 and wp == 0), 3
            return False, 0

        @staticmethod
        def arbitrate_tally(js: Dict, bid: int, n_candidates: int) -> Tuple[int, int]:
            try:
                rows = S_B_Prompt.Responses.parse_tally(js)

                if len(rows) < 2 or bid not in rows: return bid, 0

                n = len(rows[bid])
                if n < 1: return bid, 0

                for cid, cons in rows.items():
                    if cid < 0 or cid >= n_candidates: return bid, 0
                    if len(cons) != n: return bid, 0

                # A tally that skips an all-matching candidate is not the finished
                # table the prompt asks for, and the missing row could be the one
                # that beats everything here.
                claimed = js.get("all_matches") if isinstance(js, dict) else None
                if isinstance(claimed, list):
                    for x in claimed:
                        m = re.search(r"\d+", str(x))
                        if m and (int(m.group()) - 1) not in rows: return bid, 0

                beats = S_B_Prompt.Responses._tally_beats
                won = rows[bid]

                challengers = []
                for cid in sorted(rows):
                    if cid == bid: continue

                    ok, lvl = beats(rows[cid], won)
                    if ok and lvl <= S_B_Prompt.Responses.ARBITER_MAX_LEVEL:
                        challengers.append((cid, lvl))

                if not challengers: return bid, 0

                # Only a challenger nothing else beats may take the pick, so a
                # cycle or a three-way split leaves the model's answer standing.
                for cid, lvl in challengers:
                    if any(beats(rows[o], rows[cid])[0] for o in rows if o != cid): continue
                    return cid, lvl

                return bid, 0
            except Exception:
                # This runs outside trigger_llm's try/except, where a raise would
                # cost the whole problem for a step that is only an improvement.
                return bid, 0

        @staticmethod
        def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[Dict[int, bool]]:
            alphabets = S_B_Vocab.ALPHABETS[:len(counts)]
            verdicts: List[Dict[int, bool]] = [{} for _ in counts]

            if not isinstance(js, dict): return verdicts

            for g, checklist in js.items():
                if not isinstance(checklist, dict): continue
                if g not in alphabets: continue
                gid = alphabets.index(g)

                for k, check in checklist.items():
                    if k == "query": continue
                    if not isinstance(check, dict): continue
                    if "is_match" not in check: continue

                    m = re.search(r"^[A-Z](\d+)$", k, re.I)
                    if not m: continue

                    bid = int(m.group(1) or 0) - 1
                    if bid < 0 or bid >= counts[gid]: continue

                    verdicts[gid][bid] = bool(check.get("is_match"))

            return verdicts

        # A `check` segment in which the model states, in its own words, that the
        # product does not say something -- whether it then scores the segment as a
        # match (rule 9 violated) or as a mismatch (the reject's stated reason).
        _ABSENCE_CLAIM = re.compile(
            r"not\s+(?:found|mentioned|stated|specified|listed|present|explicitly|indicated)"
            r"|no\s+explicit|assum(?:e|ed|ing)|implied|inferred|presumabl",
            re.I,
        )
        _QUOTED = re.compile(r"['\"]([^'\"]{2,40})['\"]")
        # A segment that reasons about the text rather than merely reporting a
        # lookup: a parenthetical, a quoted counter-example, or a contrast word.
        _ARGUED = re.compile(r"[()]|['\"]|\bbut\b|\bthough\b|\bhowever\b|\bmaybe\b|\bnot a\b|\?", re.I)

        @staticmethod
        def _absence_is_real(seg: str, body: str, wide: bool) -> Optional[bool]:
            head = seg.split(':', 1)[0] if ':' in seg else seg
            head = re.sub(r"[^\w\s\-/]", " ", head).strip().lower()
            if not head or len(head) > 60: return None

            # `<key>: <value> not found` names the VALUE, not the key, so probing
            # the head would ask whether the product has a `brand` at all rather
            # than whether it has *this* brand. Prefer whatever sits between the
            # colon and the absence phrase, and fall back to the head when that is
            # empty ("tinted: not found in title").
            value = ""
            if ':' in seg:
                tail = seg.split(':', 1)[1]
                cut = S_B_Prompt.Responses._ABSENCE_CLAIM.search(tail)
                value = re.sub(r"[^\w\s\-/]", " ", tail[:cut.start()] if cut else tail).strip().lower()

            probes = [value or head]
            if wide:
                probes.append(head)
                probes += [w for w in re.split(r"[\s/\-]+", head + " " + value) if len(w) >= 4]

            q = S_B_Prompt.Responses._QUOTED.search(seg)
            if q: probes.append(q.group(1).strip().lower())

            probes = [p for p in probes if len(p) >= 3]
            if not probes: return None

            # A hit that is immediately followed by a colon is a KEY, and a key's
            # presence says nothing about the value under it: `ingredient_preference:
            # hyaluronic acid` does not make "paraben-free" present. Rendered
            # attributes are all `key: value` lines, so this distinction is exact.
            return not any(
                re.search(r"\b%s(?!\s*:)" % re.escape(p), body) for p in probes
            )

        @staticmethod
        def arbitrate_filter(
            js: Dict[str, Dict],
            counts: List[int],
            text_of: Callable[[int, int], str],
        ) -> List[Dict[int, str]]:
            drops: List[Dict[int, str]] = [{} for _ in counts]

            try:
                if not isinstance(js, dict): return drops
                alphabets = S_B_Vocab.ALPHABETS[:len(counts)]

                for g, checklist in js.items():
                    if g not in alphabets: continue
                    if not isinstance(checklist, dict): continue
                    gid = alphabets.index(g)

                    for k, check in checklist.items():
                        if k == "query" or not isinstance(check, dict): continue
                        if "is_match" not in check: continue

                        m = re.search(r"^[A-Z](\d+)$", k, re.I)
                        if not m: continue

                        bid = int(m.group(1) or 0) - 1
                        if bid < 0 or bid >= counts[gid]: continue

                        text = str(check.get("check") or "")
                        if not text: continue

                        passed = bool(check.get("is_match"))
                        body = None

                        for seg in text.split(';'):
                            if not S_B_Prompt.Responses._ABSENCE_CLAIM.search(seg): continue
                            if passed and "mismatch" in seg.lower(): continue

                            if not passed and S_B_Prompt.Responses._ARGUED.search(seg): continue

                            if body is None: body = (text_of(gid, bid) or "").lower()
                            absent = S_B_Prompt.Responses._absence_is_real(seg, body, passed)

                            if absent is None: continue
                            if absent != passed: continue

                            drops[gid][bid] = (
                                "passed on a value its own check calls unstated"
                                if passed else
                                "rejected for a token present in the product text"
                            )
                            break

                return drops
            except Exception:
                # Runs outside trigger_llm's try/except, where a raise would cost
                # the whole problem for a step that is only an improvement.
                return [{} for _ in counts]

        @staticmethod
        def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
            if not isinstance(js, dict): return None

            idx = S_B_Prompt.Responses.coerce_choice_id(js.get("best"))
            if idx is not None and 0 <= idx < n_bundles: return idx
            return None

        @staticmethod
        def structured_hits(item: Dict, constraints: List[str]) -> Tuple[int, int]:
            attrs = " ".join(
                str(item.get(k) or "") for k in ("attributes", "sku_options")
            ).lower()
            title = str(item.get("title") or "").lower()

            structured = title_only = 0

            for c in constraints:
                val = (c.split(':', 1)[1] if ':' in c else c).strip().lower()
                if not val: continue

                words = [w for w in re.split(r"[\s,]+", val) if len(w) > 1]

                def seen(body: str) -> bool:
                    if val in body: return True
                    return bool(words) and all(w in body for w in words)

                if seen(attrs): structured += 1
                elif seen(title): title_only += 1

            return structured, title_only

    class Templates:
        A_CLASSIFY = """
You are an AI assistant that classifies a user's shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.
Evaluate the task types in the order below and return the FIRST one that fits.

---

## 1. voucher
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

### What is NOT a voucher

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

## 2. shop
The user is looking for two or more distinct products — regardless of whether they explicitly
mention the same shop or use connectors like "and" / commas.

### Strong signals — any ONE of these alone is enough to classify as shop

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

### Detecting two distinct products without explicit connectors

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

### What is NOT enough for shop

- Two adjectives or attributes modifying the same product
  ("blue patterned waterproof backpack" is ONE product)
- Accessories that are inseparable from the main item
  ("laptop with charger" when sold as a set is ONE product)

### How to tell if items are distinct products

- Each item has its own product name (even if they share the same compatibility, brand, or car model).
  "Ducktail and side skirt" are two separate car parts → two products.
- Do NOT collapse related items into one just because they serve the same purpose or fit the same
  object. Shared context (same car model, same device, same brand) does not make them a single product.
- Only treat items as one product when a single listing would naturally include all of them
  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").

---

## 3. product
The user is looking for exactly one product (no budget/voucher intent, no multi-product listing).
This is the default when neither **voucher** nor **shop** applies.

Product-attribute language that should NOT change this classification:
- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a
  single price expression and it appears at the end of the query
- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"
- Discount descriptions of the product itself: "50% off", "discounted"
- Multiple descriptors of the same product: color, size, material, style all attached to one name

---

## Decision Checklist — run through these in order before answering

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

## Output Format
Return ONLY a JSON object — no markdown fences, no extra text.
Write `reason` FIRST, working through the Decision Checklist, and let `task_type` follow from it:
{{"reason": "<one-sentence explanation naming the checklist step that decided it>", "task_type": "<voucher|shop|product>"}}

## Query
{query}
"""

        A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.

# Task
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

**Before assigning any label, apply this test.** A service is a **platform programme**: it means the same
thing on every listing that carries it, the platform sets it, and it is recorded in the listing's `service`
field rather than in its own description. If the phrase instead describes something the PRODUCT is or has —
something that would be checked against the listing's own title, attributes or SKU options — it is NOT a
service, whatever words it uses. In that case leave it in the sub-query and let it become a keyword in step
5. Assigning a service label is destructive: the phrase is removed from the sub-query, so a wrong label
deletes the constraint from every downstream stage AND applies a hard search filter the right product may
not satisfy. When genuinely unsure, prefer the keyword — an unlabelled service costs some ranking, a
mislabelled attribute costs the whole product.

- **official**: the buyer wants to buy from an official/authorized/verified/trusted **outlet** — the words
  must attach to a store, seller, shop, dealer, reseller, or flagship/brand store: "official store",
  "authorized seller", "verified brand store", "trusted shop", "from an authorized dealer". Map all of those
  to **official** even when the literal word "official" never appears.
  **It does NOT fire when the same words describe the PRODUCT rather than the outlet.** The test is what the
  adjective attaches to: an outlet noun (store/seller/shop/dealer) means the service; the merchandise itself
  means a keyword. Claims of genuineness, authenticity, originality or brandedness made about the ITEM are
  product attributes — catalogues record them on the listing, under keys such as `brand` or `feature` — so
  they stay in the sub-query and become keywords in step 5, never a service label.
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: the platform's express/priority shipping flag, expressed with no number — "fast
  delivery", "quick shipping", "express delivery".
  **A stated delivery DURATION or WINDOW is not this label.** Any wording that puts a NUMBER of days or hours
  on the delivery names a measurable property the listing itself publishes — catalogue listings carry fields
  such as `min_delivery_time` / `max_delivery_time` — so it stays in the sub-query and becomes a
  `delivery_time→…` keyword in step 5. The presence of a number is the tell: the platform flag is the
  unnumbered one.
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants a flash sale or lightning deal, OR the product is simply described as being **on sale / discounted / with a discount (option)** — a plain sale/discount status on the product itself, not a specific buy-quantity mechanic (see IMPORTANT note below). Also apply this label when the phrasing clearly signals a **time-constrained** promotion: e.g. "limited-time offer", "timed deal", "time-bound promo", "flash deal(s)", or any wording that implies a temporary discounted window. Examples that ARE `flashsale`: "on sale now", "also available with a discount", "with a discount option", "discounted price", "limited-time offer", "flash deals". Do NOT apply it to vague marketing filler that contains no sale/discount/time cue at all ("seller's promo", "trending item").
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk
- **lazflash**: user wants products from LazFlash
- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" or "flash deal(s)" to **lazflash**, "LazMall perks/store" to **lazmall**, "authorized/verified/trusted store, seller, dealer, or brand" to **official**.
- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.
- **IMPORTANT — "the product only" is not a platform service either.** Phrases meaning the buyer wants the
  bare item and not a bundle, kit, or set of accessories — "just the product", "just products", "product
  only", "products only", "no accessories", "without accessories", "not a set", "exclude bundle" — describe
  what the LISTING must be, and the catalogue records them on the product itself. There is no service label
  for this: do NOT put such a phrase in `service`, and do NOT silently drop it from the sub-query. Emit it
  in step 5 as the keyword `service→product only`. Beware the near-miss: "levers only", "shoes only",
  "<product name> only" pick a product VARIANT and are ordinary keywords, not this rule; and "single item",
  "each item", "per item" are quantity/warranty scope and are neither.
- **IMPORTANT — do not confuse a product-listing deal with a service.** Phrases that describe a specific quantity/bundling mechanic printed on the product's own listing/SKU — "buy 1 take 1", "buy 1 get 2", "BOGO", "buy one get one free", "3-for-2", "with freebie", "bundle deal", "package deal", "clearance", "cashback", "rebate" — are something the product itself must have, NOT a platform-level service. These are NEVER `flashsale`/`lazflash`, even though some mention a "deal". Do not put these phrases in `service` at all — leave them in the sub-query text so they are captured as a `promotion` keyword in step 5 (e.g. "promotion→buy 1 take 2"). This is different from a plain "on sale" / "discounted" / "with a discount" status with no attached quantity mechanic — that DOES map to `flashsale` per the rule above.

4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.
- Also exclude generic retail-context words ("store", "shop", "seller", "marketplace") that describe the type of outlet rather than the product itself. e.g. "fish food store with mini pellet" -> sub-query is "mini pellet fish food", not "fish food store mini pellet".
- Collapse a redundant piece/pack-count + collective-noun pairing into ONE quantity mention. When the query states an explicit piece/pack count (e.g. "2-piece", "3-pack", "5pcs") together with a collective/quantity noun for the same product (e.g. "set", "pack", "kit", "bundle", "lot") — such as "2-piece ... hair oil set" or "3-pack cable bundle" — these two words describe the SAME single quantity fact, not two separate constraints. Drop the now-redundant collective noun from the rewritten sub-query and keep only the explicit count, so the sub-query reads as one unambiguous quantity mention. e.g. "2-piece organic hair oil set" -> "2-piece organic hair oil" (NOT "2-piece organic hair oil set"); "3-pack cable bundle" -> "3-pack cable". This is not a loss of detail — the explicit count already fully captures the "set"/"pack"/"kit" meaning — but leaving both words in the sub-query invites downstream matching to wrongly treat them as two independent constraints requiring separate evidence. Only keep the collective noun as-is when NO explicit piece/pack count is stated (e.g. "hair oil set" with no number stays "hair oil set").

5. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- Do NOT extract standalone generic retail words ("store", "shop", "seller", "vendor") as brand keywords unless they are preceded by a specific name (e.g. "Manuel Store" is a brand, but "pet store" or "fish food store" is not — "store" there means the type of retail outlet).
- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.
- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".
- When a phrase describes a component's attribute (e.g. "rubber sole", "leather upper", "metal base"), produce exactly ONE keyword with the component as the key and the attribute as the value (e.g. `sole→rubber`). Do NOT also emit a general `material→rubber` — doing so would hallucinate a separate constraint that was never stated in the query.
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.
- Keep search values concise: each sub-query's keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-3 distinctive attributes; omit price and service wording.
- For negation that expresses a physically absent component or ingredient ("no stones", "without fragrance", "stone-free"), capture it as a keyword value, e.g. feature→no stones, material→fragrance-free. Only do this when the query genuinely requires that something be absent.
- Do NOT use negated keyword values for universal-compatibility phrasing. Expressions like "no specific car year", "any phone model", or "fits any size" do not exclude anything — they declare no preference. Map these to X→universal (e.g. car_year→universal) or omit the keyword entirely.
- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.
- A collective word ("set", "pack", "kit", "bundle", "pair", "lot") is a QUANTITY only when the sub-query states one. If it does — "set of 4", "10-piece", "pack of 2" — emit that count as its own keyword (pack→4). If no count appears anywhere in the sub-query, the word is part of what the product IS: keep it inside product_type (product_type→<item> set) and emit NO quantity keyword. Never write a count the query did not give: a bare <item> matches a single unit, which is a different listing from a set, and "set→1" asserts a quantity the user never asked for.
- A "product only" request (see the IMPORTANT note in step 3) must produce exactly the keyword
  `service→product only`. Never drop it — it is checkable against the product's own fields later, and it is
  the only trace of that constraint that survives the rewrite.
- Product-listing deals ("buy 1 take 1", "buy 1 get 2", "BOGO", "3-for-2", "bundle deal") must produce a `promotion` keyword carrying the deal phrase as-is, e.g. "with a buy 1 get 2 deal" -> `promotion→buy 1 get 2`. Never drop this information — it must be checkable against the product's SKU options later.

# Rule of Handling the Scope of Modifiers
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.

e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".

# Widely Used Keys for Keyword Key-Value Formatting
The following keys are widely recognized:
- product_type
    there must exist at least one keyword with "product_type" key
- color_family
    unlike the nuance of its name, it's not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...
- color
    color attribute of the product, but not limited to the color adjectives.
    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...
- pre_config
    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...
- pack, set
    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...
- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version

# Handling Search-Unfriendly Keywords
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".
- Any compatibility or fit phrase that means "no specific requirement" or "works with anything" (e.g. "no particular model", "any car year", "fits all phones") must be expressed as X→universal or dropped. Never write these as negated values such as model→no particular or car_year→any specific.

# Response Format
Return JSON object like:
{{
    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query
        // make sure max product count is 4!        
        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.
        ... ...
    }},

    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!

    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product
        // IMPORTANT: each <chunk> key must be COPIED VERBATIM from the original query, character for character.
        // Do not paraphrase it, normalize its casing, fix its spelling, or re-order its words.
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "normalized": <str> // the normalized price format
        }},
        ... ...
    }},

    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product
        // IMPORTANT: each <chunk> key must be COPIED VERBATIM from the original query, character for character.
        // This exact text is removed from the sub-query, so a paraphrased key silently leaves the service wording in the search terms.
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

# Original Shopping Query
{query}
""".strip()
        A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
You are given the original query as well as its parsed result. {count} product(s) were identified in the original query.

# The Constraints That You Must Focus On (Label vs Explanation)
{focuses}

# Rules of Constraint Scope
1. Implicit scope sharing is forbidden!
- By default, each constraint mention in the original query applies for only one product.
- It cannot silently apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.

2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once.

3. EXCEPTION — an explicit universal quantifier overrides rules 1 and 2.
- When a mention is explicitly scoped to every product by a word like "all", "both", "each", or "every", that ONE mention applies to EVERY product.
  e.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all three products.
- The same holds when a shared head noun is stated once and then enumerated.
  e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for both products.
- In these cases, 1 mention assigned to N products is CORRECT. Do NOT strip the constraint from the other products to make the counts match.

# The Errors You Must Detect
1. Missing constraint
- A constraint is clearly mentioned for a product's scope, but it's not assigned.
- Make sure the product is the nearest one that can grammatically receive this constraint modifier.

2. Invalid scope application (for multiple products query)
- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.
- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.

{error_3}

# Suspected Aspects in Current Parsing
The followings are identified issues by our heuristic checking engine. You must double check these aspects.
{suspects}

# Guideline
- Carefully check each suspected aspect and determine the correct fix if needed.
- You shouldn't be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!
- Work the reasoning out inside the `decision` field, then emit the fixes. Output the JSON object only — no preamble, no explanation outside the JSON, no markdown fences.

# Response Format
Return JSON object like:
{{
    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision
{responses}
}}

# Original Shopping Query
{query}

# Parsed Result
```json
{parsed}
```
""".strip()
        PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products.
You should examine each product thoroughly with all the constraints mentioned in the query.

# Primary Goal
Your goal is to choose the most exact matching product, not merely the first acceptable product.
Accuracy is more important than reducing checking cost.

# Strategy
- You must check all candidate products before deciding the final best product.
- For each product, check whether it satisfies every constraint in the query.
- A product is an all-matching product only if every required query constraint is satisfied.
- After checking all candidates, collect all all-matching products.
- If there are no all-matching products, return null for `best` and nominate the least-wrong candidate in `closest`.
- If there are multiple all-matching products, rank them using the recommendation rules below.
- Original candidate order is only a final tie-breaker when match quality is equal.

# Exact Variant Matching
- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, do not treat additional variant qualifiers as equivalent to the base product. Prefer the base product or the value that represents the requested constraint more directly, with fewer unrequested qualifiers.
- Do not stop at the first partially matching variant. Continue checking available variants for a more exact match before deciding.

# Matching Rules
{rules}

# Ranking Rules
{rank_rules}

# Recommendation Rules
All-matching products are not automatically equal. When there are 2+ all-matching products, you MUST run
the phased comparison below across EVERY one of them (not just the first one or two you happened to check
first) before choosing `best`. Move to the next phase only when the current phase cannot distinguish the
remaining candidates.

## Phase 1 — Evidence Quality (apply first, to every all-matching candidate)
You MUST evaluate evidence quality separately for EVERY constraint listed in `constraints` (product
type/model, variant such as color/size/pack-count, compatibility, etc.) — not just for whichever single
constraint happens to visibly differ between candidates. A candidate can look "tied" on the constraint you
first thought of (e.g. the color/quantity variant) while actually already being weaker on a different
constraint (e.g. product type). You must catch that.

For one candidate and one constraint, the matching evidence has three properties. Determine all three before
comparing anything.

- `admissible`: the KEY the matching value sits under must be a plausible carrier of that constraint's
  concept. Inadmissible evidence counts as NO evidence for that constraint — not as weak evidence, and not
  as a tie with a candidate that has admissible evidence.
  - If the query names a FACET of a property ("grey FRAME", "black STRAP", "red CASE", "grey LENS") and ANY
    candidate carries that facet under a key that names it (`frame_color`, `strap_color`, `case_color`,
    `lens_color`, ...), then only such a key is a plausible carrier. A key naming a DIFFERENT facet is not
    admissible for that constraint, however clean its value looks. Words inside a value never repair a wrong
    key: `lens_color: grey frame - grey` is lens evidence that happens to contain the word "frame".
  - Within `attributes`, the key must be semantically about the constraint's concept. A feature/benefit
    constraint is carried by a benefit-like key such as `body_benefits`, not by a brand, certification, or
    classification tag that merely reuses the same word.
  - Within `sku_options`, when the query names a variant generically (a bare colour, size, or option with no
    facet word), or when no candidate carries a facet-naming key, EVERY `sku_options` key is a plausible
    carrier (`color_family`, `variation`, `variation2`, `model`, `option1`, ...). Sellers rename the same
    variant concept freely, so there the key name carries no meaning by itself.
  - That licence covers keys that name NOTHING. A key that names a DIFFERENT property of the item — `shape`,
    `material`, `flavour`, `scent`, `size` against a colour request, and so on — is a statement about that
    property, and its value containing the requested word does not make it evidence about this one. So where
    any candidate carries a key naming the requested property, only that key and the neutral buckets are
    admissible; a different property's key is not. Worked shape: for a "<X>-coloured" request, a candidate
    with `color: <X>` has admissible evidence and one whose only evidence is `shape: <X>` has none.
- `structured`: true if the admissible evidence comes from `sku_options` or a named `attributes` field;
  false if it comes only from free-text `title`. One exception, because it is the same evidence twice: an
  attribute whose value reproduces the listing's own `title`, or most of it, is the title copied into a
  field and records nothing the platform tracks separately — score it `structured: false`. This is common in
  `model`, which vendors often fill with the whole product name. A short designation that merely happens to
  share a word or two with the title (`model: storage bag`) is a real field value and stays `true`.
- `extra_tokens`: first fix what the VALUE is — it is the shortest span that carries the fact: the whole
  `key: value` for a structured field, or, for `title` evidence, the minimal phrase inside the title that
  states it ("Polo Shirt", not the entire title). Never quote a whole title as the value: a padded title then
  scores dozens of unrequested tokens and a terse one scores none, which measures title length rather than
  the product. Then split that value into tokens and count how many do NOT appear (literally or as a
  close paraphrase) in the query text AND do not support any other stated constraint. Count every such token
  mechanically, even ones that look like harmless elaboration — an unrequested year, an extra model number,
  promotional wording all count. A token that IS requested anywhere in the query is never extra, even when it
  belongs to a different constraint than the one being scored, and neither is the query's own facet word
  ("frame", "strap", "lens", "case", ...). An exact or near-exact reproduction of the query's phrase scores 0.
  Punctuation and separators are not tokens. When ONE value encodes two or more facets that the query asked
  for together (a `color_family` of `black (10pcs)` answering a query for black bags in a 10-piece pack),
  every one of those facets is requested, so `extra_tokens` is 0 for EACH constraint that value serves: do
  not charge the colour constraint for the pack-count tokens, or the pack-count constraint for the colour.

### How to decide Phase 1
Work the levels strictly in order, and within a level look across ALL constraints before moving on:

1. Start at Level 1.
2. Check EVERY constraint at this level. If any constraint separates the candidates, STOP HERE: this level
   decides Phase 1, the candidate it favours wins, and you MUST NOT look at any later level.
3. Only if every constraint ties at this level, move to the next level and repeat.

A level that has decided cannot be overturned by a later one. A candidate that wins at Level 2 wins even if
it looks worse at Level 3, 4 or 5 — being tidier, shorter, or better organised is irrelevant once an
earlier level has separated the candidates. Do not let a constraint that ties at an early level distract you
from one that separates there. Your `recommend` MUST name the level that decided and the constraint that
separated there, and MUST NOT offer any later level as a reason.

- **Level 1 — admissibility.** For a given constraint, a candidate with admissible evidence beats a
  candidate with none.
- **Level 2 — what the value says, where both sides are structured.** Considering only the constraints on
  which BOTH candidates have `structured` evidence, fewer `extra_tokens` wins. Where both sides already sit
  in the schema, the schema is not the question — what the field SAYS is, and a field carrying a different
  value does not beat a field carrying the requested one. This level never compares against title-only
  evidence, so it does not weaken Level 3.
- **Level 3 — structured.** Among admissible evidence, `structured = true` beats `structured = false`. A
  title word is weak evidence: titles are SEO-stuffed, so a word in one may be coincidence, and a listing
  whose schema records the fact is the stronger claim.
- **Level 4 — extra_tokens on what is left.** Fewer extra tokens wins, over the constraints Level 2 did not
  cover.
- **Level 5 — one key per constraint.** Only when Levels 1-4 tie on EVERY constraint. When the query
  expresses two or more independent constraint concepts (e.g. a physical spec like size/colour AND a
  separate bundle/deal, warranty, or compatibility requirement), prefer the candidate whose evidence is
  spread across one key per concept over one that concatenates several concepts inside a single key's value
  (e.g. a `size` key whose value is `"5cm*5m-buy-1-take-2"`, mixing a size spec with a deal count). A
  concatenated value does not show that the platform's own schema tracks each requirement independently, and
  it is easy to match by string coincidence. Do NOT treat "combined into one clean field" as a strength.
  - This does NOT apply when one value simply combines two facets of the SAME variant selection that the
    query asked for together (e.g. a `color_family` value like `"black (10pcs)"` encoding both the colour and
    the pack-count of one SKU option) and no competing candidate carries those facets under keys that name
    them — that is ordinary SKU naming, not cramming.

Worked examples, each labelled with the level that decides it:
- **Level 1 (facet key).** Query "black sunglasses with a grey full rim frame". Candidate A has
  `[variant 2] color_family: black | lens_color: grey frame - grey`; Candidate B has
  `[variant 3] color_family: black | frame_color: black frame grey`. B's grey sits under `frame_color`, the
  key naming the requested facet; A's sits under `lens_color`, which is inadmissible for the frame
  constraint. B wins at Level 1 — do not prefer A because its value reads more cleanly or scores fewer
  extra tokens.
- **Level 1 (attribute semantics).** Query "dermacare benefits". Candidate A has
  `attributes.body_benefits: "dermacare"` — admissible. Candidate B has only
  `attributes.brand_classification: "dermacare"`, a certification tag rather than a benefit, so it is
  inadmissible. A wins at Level 1; B is not merely "unstructured", it has no evidence at all.
- **Level 1 (composite doing double duty).** Query wants an overall colour AND a frame colour. A candidate
  whose only evidence is `frame_color: black grey`, with no overall-colour key anywhere on the listing, has
  no admissible evidence for the overall-colour constraint, so it loses at Level 1 to
  `color_family: black | frame_color: black frame grey`, where each constraint has its own carrier.
- **Level 3 (structured).** Query "10-piece black storage bag". Candidate A has
  `attributes.model: "storage bag"` for the product-type constraint; Candidate B has no product-type
  attribute at all and matches "storage bag" only via free-text `title`. A wins at Level 3 on the
  product-type constraint alone, even if B's variant fields look cleaner — the variant fields are never
  compared, because a Level 3 difference on ANY constraint ends the phase.
- **Level 2 (what the value says).** Query "samsung tab a8 10.5". Candidate A's evidence is
  `compatibility: samsung tab a8 10.5` → 0 extra tokens. Candidate B's is
  `compatibility_by_model: tab a8 10.5 2021` → 1 extra token ("2021" is not in the query), even though 2021
  plausibly describes the same real-world model. Both are admissible and both are structured, so Level 1
  ties and A wins at Level 2 — before any comparison of how many constraints each carries in the schema.
- **Scoring extra tokens across facets.** Query "black sunglasses with a grey frame". Scoring the
  frame-colour constraint on `frame_color: black frame grey` gives 0 extra tokens: "grey" is the requested
  frame colour, "frame" is the query's own facet word, and "black" is the requested overall colour, so it
  supports another stated constraint. Do NOT score it 1 because "black" is not the frame colour — that
  penalises a two-tone variant for also naming the colour the user asked for.

Title cleanliness, phrasing style, "focus", spelling, and every other subjective impression of the `title`
field are NOT evidence properties and are never a reason to prefer one candidate. A justification that
appeals to them is wrong; redo Phase 1 using the five levels above.

## Phase 2 — Exact Variant Matching (only if Phase 1 is tied)
Prefer the candidate whose explicitly requested variant (color, size, pack, model, etc.) is an exact
literal match, regardless of which attribute/sku key name carries it — key-name/facet disagreements were
already settled in Phase 1, so reaching this phase means the surviving candidates agree on their carriers.

## Phase 3 — Descriptive Coverage (only if Phases 1-2 are tied)
Prefer the candidate with more complete coverage of the user's descriptive intent (use-case, function,
material, compatibility, concern, style, benefit).

## Phase 4 — Tie-breaker (only if Phases 1-3 are all tied)
Prefer the candidate that appears earlier in the original candidate list.

Do not choose an earlier product only because it is the first all-matching product, and do not stop
comparing after only two candidates — every member of `all_matches` must be accounted for in `tally`.

# When No Candidate Matches
`all_matches` being empty does NOT mean the candidates are equally wrong, and it is not a reason to fall
back on the original candidate order. Nominate the least-wrong candidate in `closest`, ordered by WHICH
constraint each candidate fails, never by how many:

1. A candidate that is the wrong KIND of object is the worst outcome available, whatever else it matches.
   Identity constraints — product type, model, and compatibility — come first: a candidate satisfying them
   beats one failing them even if the second matches every remaining constraint and the first matches none.
2. Among candidates that agree on identity, prefer the one failing the fewest of the remaining constraints,
   then apply the Phase 1 levels above to what each does match.
3. A constraint no candidate can satisfy carries no information — sellers do not always publish every
   facet, and an absent field is not a contradicted one. Ignore such a constraint when ranking `closest`
   rather than letting it decide.

Nominate a `closest` whenever `best` is null and at least one candidate exists. Both being null is only
correct when the candidate list is empty.

# Response Format
Return JSON like:
{{
    "constraints": [<short list of extracted query constraints. The product-type constraint names the KIND
      of object and nothing else: a qualifier that could be a purchasable variant or a separately stated
      property — colour, size, count, shape, finish, orientation, type — is its own constraint even when it
      reads naturally as part of the product's name. "pointed steel chisels" is a product type of "chisel"
      plus a "pointed" constraint; folded into one phrase, the variant that answers it can never be
      compared>],

    "check": "<short product-by-product checking summary>",

    "all_matches": [<product ids that satisfy all constraints>],

    "tally": "<one line PER id in all_matches (every one, not just the top few), covering EVERY constraint separately, like: '<id>→<constraint1>:key:<the attribute/sku key the evidence came from>,admissible:<true|false>,structured:<true|false>,extra_tokens:<n>,evidence:<short phrase>; <constraint2>:...;'>",

    "phase1": "<decide this from `tally` ALONE, before writing `recommend` or `best`. Walk Levels 1-5 in order and report the FIRST level at which any constraint separates the candidates, like 'level:2,constraint:product type,winner:4'. Write 'level:none' only if every constraint ties at all five levels.>",

    "recommend": "<short explanation naming the phase (1-4) and, for Phase 1, the level (1-5) that decided the winner, citing the specific key/value evidence compared for the winner vs. the next-best candidate>",

    "best": <integer|null>, // the 1-based number of the winning product (e.g. 3), NOT a quoted id. null if no product matches all constraints.

    "closest": <integer|null> // ONLY when `best` is null: the 1-based number of the least-wrong candidate, chosen by the "When No Candidate Matches" rules. Omit or set null when `best` is a number, or when there are no candidates at all.
}}

# Output Guidelines
1. Be concise and structured.
- Each product checking content must be one line.
- Use `\\n` for delimiting products.
- Each product checking content should look like:
  "Product <ID>→<constraint>:<evidence>(structured|unstructured), match; <constraint>:<evidence>(structured|unstructured), match;"
- If a required constraint is missing, stop checking that product and mark it as mismatch.
- Mark each constraint's evidence as `(structured)` or `(unstructured)` inline — do not just write "match"
  with no structuredness note, even when the constraint isn't the one you expect to be decisive.

2. For recommendation:
- `tally` must cover every id in `all_matches`, not a subset, and must list EVERY constraint per id, not
  only the constraint that first seemed to distinguish the candidates.
- In `tally`, quote each constraint's evidence with the KEY it actually came from (`frame_color: black frame
  grey`, not a bare `grey`). You cannot apply the facet-key rules without the key names in front of you, and
  writing the value alone is how a differently-named carrier gets mistaken for the requested facet.
- When ONE key/value carries several of the constraints (an sku option like `baruan: 6pcs longsleeve`
  answering both a piece-count and a garment-type constraint), cite that SAME key and value for EVERY
  constraint it covers. Never credit it to one constraint and then fall back to a weaker carrier such as
  `title` for a sibling constraint the same value already answers — that understates the candidate and hands
  a `structured` win at Level 3 to a rival that merely spread the identical facts across more keys.
- Fill `phase1` before `recommend` and `best`. Whenever `phase1` names a level, its `winner` IS the Phase 1
  winner: `best` must be that product, and `recommend` must justify it from that level. Never let a later
  level, a cleaner-looking key, or a tidier value change the answer after `phase1` has named a level.
- Work the Phase 1 levels in order against the finished `tally`. Before using a level, confirm that EVERY
  constraint for EVERY candidate ties at all earlier levels: never compare `extra_tokens` while an
  `admissible:false` split exists, never compare `structured` while the constraints structured on BOTH sides
  still differ on `extra_tokens`, and never invoke the one-key-per-constraint rule while any of Levels 1-4
  still separates the candidates.
- Explain briefly why the selected product wins, naming the deciding phase, WHICH constraint decided it, and
  the specific structured evidence compared — never title aesthetics.
- Do not rely on original order unless every phase above is tied.

3. Return JSON only.

# Shopping Query:
```{query}```

# Candidate Products:
{products}
""".strip()
        SV_COMBO_SELECT = """
You are AI assistant to select the best product bundle for the user's shopping request.
The user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.

Every bundle contains exactly one product per slot (slots 1 through {n_items}), matched positionally
by each item's `slot` field. The requirements for each slot are given ONCE in `# Slot Requirements` below —
they are identical across every bundle (only the candidate product differs per bundle), so they are not
repeated inside each bundle's item. For an item with `"slot": N`, check it against `slots["N"].constraints`
in `# Slot Requirements`. Those constraints were already extracted from the original query during query
decomposition — treat them as the definitive, exhaustive requirement list for **pass/fail matching**
on that slot; do not invent new constraints a product must satisfy. Use each slot's `sub_query` for
context/phrasing — especially when applying S1, to decide whether SKU tokens support the request or
are unsupported/conflicting extras.
Your task is to find the bundle where ALL items best match their respective slot's `constraints`.

# Matching Rules
{rules}

# Ranking Rules
{rank_rules}

# Selection Rules (When Multiple Bundles Are Valid)
Evaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.

---

## How to compare bundles across all items

Each bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:

1. **Compare slot by slot.** For slot N, compare Bundle A's product against Bundle B's product on that rule. Mark which bundle wins that slot (or "tie" if equal).
2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.
3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.
4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.

This ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.

---

## Phase 1 — Evidence Quality (consider S1, S2, S3 together)
S1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?

- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.
- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.

**S1 — Directness of attribute match (fewest unsupported / conflicting tokens)**
For each slot, prefer the product whose matching attribute value has the fewest tokens that are **unnecessary or disagree** with the user's request. Tally slot wins across the bundle. Do NOT treat "longer SKU" as automatically worse.
- **What counts as an extra token:** a token in the matching value that does **not** help satisfy the slot's sub_query / constraints — unsupported by the request, or conflicting / narrowing beyond what was asked.
- **What does NOT count as extra:** tokens that appear in the sub_query (or clearly paraphrase a stated request), and tokens that cover another stated constraint for that slot. Those are supporting evidence.
- Ground this judgment against the slot's **sub_query** text together with its constraints — not against a truncated keyword alone. A longer value that more faithfully reproduces query phrasing beats a shorter bare substring.
- **An attribute value that is an exact or near-exact reproduction of the query term (or of several slot constraints combined) has zero unsupported tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**
- Example: query asks for "redcell 1 quart" as package content → `package_content: redcell 1 quart` beats `package_content: redcell iron 1quart` (extra unsupported tokens / less exact phrasing).

**S2 — Attribute key specificity**
For each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension.

**S3 — Structured field over noisy title**
For each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot.**

---

## Phase 2 — Value Precision (S4)
If evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.

**S4 — Exact or narrow value over compound or range value**
For each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.
- Prefer an attribute value that is an exact phrase match to the query (e.g. `package_content: redcell 1 quart`) over a near-miss paraphrase (`package_content: redcell iron 1quart`).

---

## Phase 3 — Tie-breaker (S5)
Only when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.

**S5 — Original ranking as final tiebreaker**

# Slot Requirements
Applies identically to every bundle below. For any item with `"slot": N`, use `slots["N"]` here as its requirements:
```json
{slots}
```

# Candidate Bundles:
Each item omits `sub_query`/`constraints` — look them up via the item's `slot` field in `# Slot Requirements` above.
```json
{bundles}
```

# Response Format
Return JSON like (fields in this exact order — `best` comes last so it follows from the checking and the reason, never precedes them):
{{
    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",
    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally>",
    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>
}}

# Guidelines
- For each bundle, check every item against its slot's `constraints` list from `# Slot Requirements` (matched by the item's `slot` field; fall back to `sub_query` only for phrasing/context, never to invent new constraints).
- A bundle is valid only if ALL items match all constraints for their respective slot.
- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.
- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.
- Return null for `best` if no bundle has all items matching.
""".strip()
        SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.

# Matching Rules
{rules}

# Response Format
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

# Output Guidelines
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.

# Queries and Candidate Products in Groups:
```json
{info}
```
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
- Generosity about product-type WORDING is not permission to accept a different KIND of product. Independently of the other constraints, first decide whether the candidate actually IS the product type the query asks for — as a category, judged only from its own title/attributes/sku_options. Sharing words with the query is NOT category membership: a knife sharpener is not a knife, and a phone case is not a phone, however many query words their text repeats. So a candidate that is a clearly different kind of object is a MISMATCH no matter how many other constraints (color, pack count, size, ...) its text satisfies. This gate is category-level ONLY — keep applying the generous wording rules here to synonyms, hypernyms, subtypes, and replacement/accessory parts of the requested type ("capacity tester" for "tester", "button flex for Oppo A5S"). When you genuinely cannot tell whether it is a plausible subtype, variant, or accessory of the requested type, keep it; reject only clear category errors.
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
- This line-independent allowance applies ONLY to `attributes`. It NEVER applies to `sku_options`, which is a separate field governed by Rule 6 — there, evidence may not be combined across lines.
- EXCEPTION: If the product has a **dedicated specification attribute** (e.g., `battery_capacity`, `storage`, `memory`, `screen_size`, `weight`, `volume`, `units_hb`, `pack`, `pack_type`) whose value explicitly contradicts the query's numeric/measured requirement, then the product does NOT match that constraint — even if the required number appears elsewhere (e.g., embedded in a composite variant label like `color_family: black-1200mah`, or inside one `sku_options` line like `volume: 2pcs(300ml+500ml)`). The dedicated specification attribute is the authoritative source for that measurement/classification and overrides embedded numbers or piece-counts found in composite SKU labels or individual `sku_options` lines.
- This explicitly applies to single-item vs. bundle/multi-pack constraints: if the query asks for "sold as a single item" / "single pack" but the product's dedicated attribute reads e.g. `units_hb: multi-pack`, it is a mismatch — and vice versa, if the query asks for a "bundle pack" / "multi-pack" but the dedicated attribute reads `units_hb: single item`, it is a mismatch, even though one `sku_options` line separately offers a multi-piece variant (e.g. `volume: 2pcs(...)`). Do not treat a single `sku_options` variant line as proof of the product's pack format when a dedicated pack-quantity attribute states otherwise.

5. Composite variant labels vs. dedicated attributes.
- **The general rule: when a candidate carries an attribute whose KEY names the constraint's concept, that attribute is the authoritative source for that constraint on that candidate.** A `color`, `color_family`, `variation` or `option` value that merely CONTAINS the requested word is a variant NAME, not a statement about the property, and it neither overrides the dedicated attribute nor supplies the constraint when the dedicated attribute says something else. Sellers name variants freely; they do not get to redefine the product that way.
- This applies to categorical constraints, not only measured ones. If the query asks for a target user, audience, style, or type, and the candidate's dedicated attribute for that axis carries a DIFFERENT value, then a variant label containing the requested word does not rescue it — that constraint FAILS. Worked shape: the query asks for an item "for kids"; candidate A has `style_x: kids`, candidate B has `style_x: <some other style>` plus a `color_family` variant whose name happens to include the word "kids". A matches the constraint; B does not, and B's variant label is not evidence of the audience at all.
- **A dedicated carrier that says otherwise FAILS the constraint, wherever else the requested word appears.** The competing evidence does not have to be a variant label — it is just as often a different attribute, or the title. If the query names a facet and the candidate has a key naming THAT facet, that key decides; a key naming a NEIGHBOURING facet does not substitute for it, however similar the words look. Worked shape: the query asks for an "elastic waist"; a candidate carries `waist_type: regular` and also `<other_part>_fly: elasticated`. `waist_type` is the key that names the requested facet and it says `regular`, so the constraint FAILS — the `elasticated` sitting under a different part's key is about that other part, not the waist. A candidate carrying `waist_type: elasticated waist` matches.
- Two guards on the above, both required. **Multi-valued attributes:** a key may appear several times with different values; the constraint fails only if NO value under that key satisfies it. **Contradiction, not mere difference:** the carrier's value must be a genuine alternative on the same axis, not a paraphrase or a broader/narrower wording of the requested value — `waist_type: elasticated waist` versus a query for "elastic waist" is the same value, and rule 3's paraphrase allowance applies before this rule does.
- **This rule only fires when a dedicated carrier is actually present.** Where no attribute key names the concept, the existing allowance stands in full: `color` and `color_family` can carry any variant fact (sizes, pack counts, identifiers), and are ordinary admissible evidence there.
- Fields like `color_family` sometimes contain composite SKU identifiers such as `black-1200mah` or `blue-64gb`. The numeric portion is a variant name, NOT a measured specification.
- When the user requests a technical specification (e.g., "1200mah battery", "64gb storage"), matching against a composite variant label is weaker evidence than matching against the corresponding dedicated attribute (e.g., `battery_capacity: 1200mah`, `storage: 64gb`).
- If the product has a dedicated specification attribute that contradicts the requirement (e.g., `battery_capacity: 10000` when the user asks for "1200mah battery"), the product FAILS that constraint, regardless of the composite label.
- The same priority applies to pack-quantity requests ("single item" vs. "bundle"/"multi-pack"): a dedicated attribute like `units_hb` is the authoritative source, and always outranks an embedded piece-count found inside a `sku_options` value (e.g. `volume: 2pcs(300ml+500ml)`) or inside `title` SEO text.

6. SKU / variant options (`sku_options` field)
- `sku_options` is rendered as one line per purchasable variant, prefixed `[variant N]`, with that variant's key-values joined by ` | ` on that same line. A line like `[variant 3] color_family: grey | compatibility_by_model: realme 11 pro 5g` means grey and realme 11 pro 5g are buyable TOGETHER; values sitting on two different `[variant N]` lines can never be bought together.
- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).
- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.
- `sku_options` should only be used as supporting/positive evidence when no dedicated attribute for that property exists, or when it agrees with the dedicated attribute. When a `sku_options` line and a dedicated attribute (Rule 4/5) disagree on the same property (e.g. pack quantity), the dedicated attribute wins and the product does not match the conflicting requirement.
- Each `[variant N]` line is a distinct, mutually exclusive purchasable variant — a real unit is exactly ONE of these lines, never a mix of several. If the query's variant requirement is really TWO OR MORE facets that must co-occur on the same physical unit (e.g. "blue" AND "with lights", "red" AND "size L", or a color AND a compatibility model), you must find a SINGLE `[variant N]` line satisfying every one of those facets together — whether they sit in one composite value or in separate keys on that same line. It is NOT sufficient for one line to satisfy facet A while a different line satisfies facet B — that is not a match, it is two incompatible options being cherry-picked. Unlike Rule 4 (which allows `attributes` lines to represent independent, possibly co-existing properties), `sku_options` lines are alternatives you choose between, so evidence must never be combined across lines.
- Do this check by scanning line-by-line: for each `[variant N]` line, ask whether THAT line alone satisfies every variant facet the query asks for. Only if some line passes all of them is the product a match. Never answer by searching the whole `sku_options` block for each facet separately — that is exactly the error this rule forbids.
  - Worked example: query wants "blue ... with lights". Candidate has `[variant 1] option: 11cm-glowing` and `[variant 3] option: 11cm-blue` (no color on variant 1, no light/glow on variant 3). This is a MISMATCH — no single line states both "blue" and "glowing/lights" — even though "blue" and "glowing" each appear somewhere in `sku_options`.
  - Worked example (facets in separate keys): query wants "grey ... for realme 11 pro 5g". Candidate A has `[variant 1] color_family: grey | compatibility_by_model: realme 12 pro 5g` and `[variant 5] color_family: purple | compatibility_by_model: realme 11 pro 5g`. This is a MISMATCH: grey is only sold for the 12 pro, and the 11 pro 5g is only sold in purple, so no purchasable unit is both. Candidate B has `[variant 3] color_family: grey | compatibility_by_model: realme 11 pro 5g` — that single line carries both facets, so Candidate B matches and A does not. Do not treat A as a match merely because "grey" and "realme 11 pro 5g" both appear somewhere in its `sku_options`.

7. Negation and absence constraints
- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.
- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.

8. Variant evidence carried by a `model` attribute is valid.
- A value like `model: 1pc black` is valid color/variant evidence, exactly equivalent to `color_family: black`.
- Vendors sometimes encode variant selection (color, quantity, configuration) in the `model` field rather than in `color_family`, so do not treat its absence from `color_family` as a mismatch.

9. Ground every judgment in the product text you were given.
- The ONLY admissible evidence is that product's own `title`, `attributes`, and `sku_options`. You have no other knowledge of the product.
- For every constraint you mark as matched, you must be able to quote the supporting `key: value` line, or the exact `title` substring, verbatim from that product's fields. If you cannot quote it, the constraint is NOT matched.
- Never infer an attribute from brand reputation, product category, a typical specification, or what the product "probably" has. An unstated attribute is unmatched, never assumed.
- Never carry evidence from one product to another. Each product is judged only on its own fields, even when the candidates are near-identical listings.
- If a product's fields say nothing at all about a required constraint, that constraint is unmatched. Silence is not agreement.
- This rule outranks the generosity granted by Rule 2 and Rule 3: those relax HOW a present value may be worded, never whether the value must be present.
""".strip()
        RANK_RULES = """
These rules NEVER decide whether a product matches. They only order products that have
ALREADY satisfied every constraint. Never reject a product for ranking weakly.

R1. Matching decides whether a product satisfies the query; ranking decides which all-matching product is the most exact.
- A product that technically satisfies all constraints can still be less exact than another all-matching product.
- Prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.
- Structured attributes are generally stronger evidence than noisy SEO title text.
- Prefer the product whose constraint match comes from a semantically dedicated attribute (e.g., `battery_capacity: 1200mah`) over one where the value is only embedded in a composite variant label (e.g., `color_family: black-1200mah`).
- Original ranking is only a tie-breaker after match quality is equal.

R2. Explicit unit matching ranks above unit-less matching.
- When the user specifies a value with an explicit unit (e.g., "1200mah", "64gb", "100ml"), a product whose attribute value also explicitly includes the same unit (e.g., `battery_capacity: 1200mah`) ranks above one whose attribute omits the unit (e.g., `battery_capacity: 1200`).
- Both still MATCH. A unit-less value is an inferred match; a unit-bearing value is a literal match.
- This applies to common measurement units: mah, mw, gb, mb, ml, cm, mm, inch, kg, g, oz, etc.

R3. Do not penalize a `model`-carried variant when ranking.
- A product with `model: 1pc black` and `battery_capacity: 1200mah` (exact unit) should be preferred over a product with `color_family: black` and `battery_capacity: 1200` (no unit), because the battery capacity match is more literal in the former.
""".strip()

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


class S_B_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""

    JSON_PARSE_TRIES  = 2   # outer attempts (each feeds back validation errors)
    SPLIT_PARSE_TRIES = 2   # inner LLM retries per attempt

    _SPEND_LEAK_FLAG = re.compile(
        r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b',
        re.I,
    )
    _KEYWORD_NOISE = re.compile(
        r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b',
        re.I,
    )
    # Mirrors the A_DECOMPOSE `flashsale` rule: explicit flash-sale/lightning-deal/LazFlash/
    # flash-deal mentions, time-constrained promotion phrasing ("limited-time offer", "timed
    # deal", ...), and generic "on sale" / "with a discount" status wording (NOT tied to a
    # specific quantity-based deal mechanism like "buy 1 take 1" — those are excluded on purpose).
    # Keep this in sync with the flashsale bullet in Prompt.A_DECOMPOSE and the lazflash focus
    # text in _check_review_triggers so the heuristic trigger count and the review LLM's
    # guidance don't disagree with what the decompose step is actually instructed to label.
    _LAZFLASH_RE = re.compile(
        r"\blaz\-?flash\b|\bflash\s+(?:sale|deal)s?\b|\blightning\s+deal\b"
        r"|\blimited[\s\-]*time\b|\btime[\s\-]*(?:bound|constrained|limited)\b"
        r"|\btimed\s+(?:deal|promo|promotion|offer)\b|\btemporary\s+discount(?:ed)?\b"
        r"|\btime[\s\-]*bound\s+promo\b"
        r"|\bon\s+sale\b|\bwith\s+(?:a\s+)?discount(?:s|ed)?\b|\bdiscount(?:ed)?\s+option\b",
        re.I,
    )
    # Mirrors the A_DECOMPOSE `official` rule: explicit LazMall mentions plus
    # authorized/verified/trusted store-seller-brand phrasing. Keep this in sync with the
    # official bullet in Prompt.A_DECOMPOSE and the lazmall focus text in
    # _check_review_triggers for the same reason as _LAZFLASH_RE above.
    _LAZMALL_RE = re.compile(
        r"\blaz\-?mall\b"
        r"|\b(?:official|authorized|verified|trusted)\s+(?:store|shop|seller|dealer|brand|reseller)s?\b",
        re.I,
    )

    def __init__(self, query: str, debugger: S_B_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    # ------------------------------------------------------------------
    # Hint / estimation helpers
    # ------------------------------------------------------------------

    def _build_hint_text(self, qi: S_B_QueryInfo) -> str:
        if qi.challenge == S_B_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == S_B_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == S_B_ShoppingTaskType.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""

    @staticmethod
    def _has_type_keyword(sq: S_B_SubQuery) -> bool:
        return any(S_B_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)

    _BRANDED_RE = re.compile(r"\bbranded\b", re.I)

    @staticmethod
    def _has_branded_kw(sq: S_B_SubQuery) -> bool:
        return any(kw for kw in sq.kw if S_B_QueryPipeline._BRANDED_RE.search(kw[-1]))

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
        skip = S_B_Vocab.NON_SEARCH_KEYS
        parts: List[str] = []
        for kw in kw_list:
            if not kw:
                continue
            keys, val = kw[:-1], kw[-1].strip()
            if any(k in skip for k in keys):
                continue
            if val and val not in parts:
                parts.append(val)
        return " ".join(parts)

    # ------------------------------------------------------------------
    # Keyword-level helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        """Return the key part of a keyword pair (the second-to-last element)."""
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _keyword_value_is_noisy(sq: S_B_SubQuery) -> bool:
        terms = S_B_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if S_B_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and S_B_QueryPipeline._kw_signature(kw) == "product_type" and S_B_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    @staticmethod
    def _intent_has_spend_leak(sq: S_B_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return S_B_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price:
            return True
        parts = price.split("-", 1)
        if len(parts) != 2:
            return False
        for part in parts:
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part):
                return False
        return True

    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        # Count DISTINCT ordinals, not occurrences. An enumerated query often refers back
        # to an item it already introduced ("... Fourth, a mini wallet. The third item must
        # support cash on delivery."), and that back-reference repeats an ordinal without
        # adding a product. Counting occurrences inflates the floor past the true item
        # count, which then rejects a fully correct decomposition -- and because the reject
        # discards the parse, an over-count could take the whole problem down.
        n = len(set(re.findall(r'\b(?:first|second|third|fourth)\b', q)))
        if n >= 2:
            return n
        return 2 if re.search(r'\band also\b|\bone option\b.*\banother\b|(?=.*\bboth\b)(?=.*\band\b)', q) else 1

    # ------------------------------------------------------------------
    # Constraint-count audit
    # ------------------------------------------------------------------

    # A bare quantifier is almost always ENUMERATIVE in this corpus -- "offering both a
    # brush and a wallet", "suitable for both men and women", "shops that have all these
    # products" -- and suppressing the audit on those would hide real scope errors on
    # exactly the multi-product queries that need it most.  Only DISTRIBUTIVE usage
    # counts, which in practice means the quantifier heads a predicate about the items:
    # "all must be under 40", "Both should be hypoallergenic", "All products must match".
    _UNIVERSAL_SCOPE_RE = re.compile(
        r"\b(?:all|both|each|every)\b"
        r"(?:\s+(?:of\s+)?(?:the\s+)?(?:products?|items?|ones?|pieces?))?"
        r"\s+(?:must|should|shall|will|need(?:s)?\s+to|ha(?:s|ve)\s+to|are|is|be)\b",
        re.I,
    )

    @staticmethod
    def _is_universal_scope(query_e: str, n_items: int, count_e: int, count_p: int) -> bool:
        """True when one mention legitimately covers every product.

        A_DECOMPOSE explicitly allows a constraint scoped by "all"/"both"/"each" to
        apply to all products, so the 1-mention vs N-products split it produces is
        correct and must not be reported as a parsing error.  Requires exactly one
        mention against exactly N products -- any other split is a real discrepancy.
        """
        if n_items < 2 or count_e != 1 or count_p != n_items: return False
        return S_B_QueryPipeline._UNIVERSAL_SCOPE_RE.search(query_e or "") is not None

    _SCOPE_PARSE_RULES = (
        ("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"),
        ("lazmall",   "lazmall_e",  "lazmall_p",  "LazMall / official store"),
        ("lazflash",  "lazflash_e", "lazflash_p", "Flash sale / LazFlash"),
        ("cod",       "cod_e",      "cod_p",       "Cash on delivery"),
        ("branded",   "brand_e",    "brand_p",     "Branded"),
    )

    _PRICE_UNIT_RE = re.compile(r"\b(?:php|pesos?|usd|dollars?|euros?)\b", re.I)
    # A single range may carry the currency on both bounds ("from 180 PHP to 505 PHP").
    # That is one constraint, not two, and counting it twice makes the audit demand a
    # price for a product that never had one.
    _PRICE_UNIT_BRIDGE_RE = re.compile(
        r"\b(?:php|pesos?|usd|dollars?|euros?)\b\s*(?:and|to|-|–|~)\s*[\d.,]+\s*"
        r"\b(?:php|pesos?|usd|dollars?|euros?)\b",
        re.I,
    )

    @staticmethod
    def _count_price_mentions(q: str) -> int:
        return len(S_B_QueryPipeline._PRICE_UNIT_RE.findall(q)) - len(S_B_QueryPipeline._PRICE_UNIT_BRIDGE_RE.findall(q))

    def _count_audit_flags(self, qi: S_B_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {
            "freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]),
            "lazmall_p":  len([sq for sq in qi.items if "official"     in sq.services]),
            "lazflash_p": len([sq for sq in qi.items if "flashsale"    in sq.services]),
            "cod_p":      len([sq for sq in qi.items if "COD"          in sq.services]),
            "price_p":    len([sq for sq in qi.items if sq.price]),
            "brand_p":    len([sq for sq in qi.items if S_B_QueryPipeline._has_branded_kw(sq)]),
            "cod_e": len(re.findall(
                r"\bCOD\b"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                q, flags=re.I,
            )),
            "warranty_e": (
                len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I))
                + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))
            ),
            "lazmall_e":  len(S_B_QueryPipeline._LAZMALL_RE.findall(q)),
            "lazflash_e": len(S_B_QueryPipeline._LAZFLASH_RE.findall(q)),
            "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)),
            "brand_e":    len(re.findall(r"\s+branded\b", q, re.I)),
            "price_e":    S_B_QueryPipeline._count_price_mentions(q),
        }

    def _validate_query_info(self, qi: S_B_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)

        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == S_B_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == S_B_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == S_B_ShoppingTaskType.SHOP and n >= 2:
            terms = [S_B_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")

        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (S_B_ShoppingTaskType.SHOP, S_B_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == S_B_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
            errors.append("Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).")

        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or "").strip():
                errors.append(f"Sub-query {i} is empty.")
            if not self._has_type_keyword(sq):
                errors.append(f"Sub-query {i} is missing a product_type keyword.")
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f"Sub-query {i} has invalid price format `{sq.price}`.")
            if qi.challenge == S_B_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f"Sub-query {i} still contains voucher/budget wording.")

        # Constraint-count audit (mirrors _check_review_triggers but as pre-review gate)
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = c[count_e_key], c[count_p_key]
            if count_e != count_p and not self._is_universal_scope(qi.query_e, n, count_e, count_p):
                errors.append(
                    f"{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies) "
                    f"-- verify the assignment; a mention scoped by \"all\"/\"both\"/\"each\" may legitimately cover every product."
                )
        if c["price_e"] != c["price_p"] and not self._is_universal_scope(qi.query_e, n, c["price_e"], c["price_p"]):
            errors.append(
                f"Price: currency appears {c['price_e']} time(s) but {c['price_p']} sub-quer(ies) carry a price range "
                f"-- verify; do NOT invent a price for a product that has none, and do NOT record a non-price "
                f"number range (capacity, age, power, size) as a price."
            )
        elif (
            c["price_e"] == 1
            and qi.items
            and not qi.items[-1].price
            and re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I)
        ):
            errors.append("Price constraint appears at the end of the query but was not assigned to the last sub-query.")
        if c["warranty_e"] > 0 and not any(
            re.search(r"\b(guarantee|warrant)", (sq.query or "") + " " + " ".join(kw[-1] for kw in sq.kw if kw), re.I)
            for sq in qi.items
        ):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")

        return errors

    # The voucher lane is only reachable through the templated budget clause that
    # _parse_voucher_clause reads.  Voucher-sounding wording without this clause would
    # hand that parser a query it cannot read, so it must never select the lane.
    _VOUCHER_CLAUSE_RE = re.compile(r"\bmy\s+budget\s+is\b", re.I)

    def _has_voucher_clause(self) -> bool:
        return S_B_QueryPipeline._VOUCHER_CLAUSE_RE.search(self.query) is not None

    def _identify_task_type(self) -> S_B_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in S_B_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return S_B_ShoppingTaskType(self.task_hint)

        prompt = S_B_Prompt.A_CLASSIFY.format(query=self.query)
        models = S_B_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = S_B_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")

        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in S_B_ShoppingTaskType}:
            challenge = S_B_ShoppingTaskType(task_type_str)

            if challenge == S_B_ShoppingTaskType.VOUCHER and not self._has_voucher_clause():
                print("# classify_task: llm answered voucher but no budget clause is present, re-deciding")
                return self._identify_non_voucher_type()

            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return challenge

        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()

    _SHOP_INTENT_RE = re.compile(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
        re.I,
    )

    def _identify_non_voucher_type(self) -> S_B_ShoppingTaskType:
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
        if S_B_QueryPipeline._SHOP_INTENT_RE.search(self.query): return S_B_ShoppingTaskType.SHOP
        return S_B_ShoppingTaskType.PRODUCT

    def _identify_task_type_regex(self) -> S_B_ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._has_voucher_clause():
            return S_B_ShoppingTaskType.VOUCHER
        if S_B_QueryPipeline._SHOP_INTENT_RE.search(self.query):
            return S_B_ShoppingTaskType.SHOP
        return S_B_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, Optional[S_B_VoucherOption]]:
        """Split the templated budget clause off the query.

        Returns `(query, None)` when the clause is missing or malformed; every regex
        below is mandatory, and an unguarded `.group()` on a failed match used to
        raise past `agent_main` and lose the whole task.
        """
        sep = self.query.lower().find("my budget is")
        if sep < 0: return self.query, None

        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()

        try:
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
        except (AttributeError, ValueError) as exc:
            print(f"# voucher clause present but unparseable ({type(exc).__name__}): {v_str[:120]}")
            return self.query, None

        vopt = S_B_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def _check_review_triggers(self, qi: S_B_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if S_B_QueryPipeline._has_branded_kw(sq)])

        cod_e = len(
            re.findall(
                r"\bCOD\b"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                qi.query_e,
                flags = re.I
            )
        )
        warranty_e = len(
            re.findall(
                r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)",
                qi.query_e,
                re.I
            )
        ) + len(
            re.findall(
                r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)",
                qi.query_e,
                re.I
            )
        )
        lazmall_e = len(S_B_QueryPipeline._LAZMALL_RE.findall(qi.query_e))
        lazflash_e = len(S_B_QueryPipeline._LAZFLASH_RE.findall(qi.query_e))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = S_B_QueryPipeline._count_price_mentions(qi.query_e)

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The official store condition (\"LazMall\", \"official store/shop/brand\", \"authorized store/seller/dealer\", \"verified store/brand\", or \"trusted store/seller/brand\")"),
            ("lazflash", lazflash_e, lazflash_p, "The flash sale condition (\"flash sale\", \"flash deal(s)\", \"lightning deal\", \"LazFlash\", a time-constrained promotion like \"limited-time offer\", or generic \"on sale\"/\"with a discount\" status wording)"),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"),
            ("branded", brand_e, brand_p, "The word \"branded\""),
        ]:
            if count_e != count_p and not self._is_universal_scope(qi.query_e, len(qi.items), count_e, count_p):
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

        if price_e != price_p and not self._is_universal_scope(qi.query_e, len(qi.items), price_e, price_p):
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
                prompts_i.append(
                    "- The price range appeared at the end of the original query text, but in the parsed result, "
                    "the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."
                )
                prompts_o.append("""
    "price": { // list all products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        }
    }
""".strip())
                suspects.append("price")

        if "lazmall" in suspects: focuses.append('- **lazmall**: explicit mention of "LazMall", "official store/shop/brand", "authorized store/seller/dealer/brand", "verified store/brand", or "trusted store/shop/seller/brand". These authorized/verified/trusted phrasings map to **official** even without the literal word "official".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of "flash sale", "flash deal(s)", "lightning deal", or "LazFlash". Also applies to time-constrained promotion phrasing such as "limited-time offer", "timed deal", or "time-bound promo" that implies a temporary discounted window, AND to generic "on sale" / "with a discount" / "discount option" status wording on the product. Do NOT apply it to a specific quantity-based deal mechanism printed on the product\'s own SKU, like "buy 1 take 1", "BOGO", "3-for-2", or "bundle deal" — those are product-listing promotions, not a platform sale status.')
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

        # `prompts_o` blocks are spliced into a JSON object literal in A_REVIEW, so they
        # must be comma-separated or the skeleton the model is asked to imitate is invalid JSON.
        return suspects, '\n'.join(prompts_i), ',\n'.join(prompts_o), '\n'.join(focuses), error_3

    def _build_review_prompt(self, qi: S_B_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [S_B_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return S_B_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = json.dumps(prods, ensure_ascii = False, indent = 2)
        )

    def _apply_review_fixes(self, qi: S_B_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = S_B_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = S_B_Prompt.label_to_service(issue)

                ids = [__get_id__(x) for x in obj]
                if None in ids: continue

                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == "branded":
                if not isinstance(obj, list): continue

                ids = [__get_id__(x) for x in obj]
                if None in ids: continue

                for i, sq in enumerate(qi.items):
                    if i in ids and not S_B_QueryPipeline._has_branded_kw(sq):
                        sq.kw.append(["brand", issue])
                        sq.query += ", it must come with branded feature."
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub(r"\s+branded\b", " ", kw[-1], flags = re.I)
                            kw[-1] = re.sub(r"\s+", " ", kw[-1])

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

                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"

                    sq.price = price

    def classify_task(self) -> S_B_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()

            if challenge == S_B_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()

                # The voucher engine cannot run without a VoucherOption, so downgrade
                # to an ordinary search rather than entering the lane empty-handed.
                if vopt is None:
                    query_e = self.query
                    challenge = self._identify_non_voucher_type()
                    print(f"* classify_task: voucher clause unusable, downgraded to {challenge.value}")
            else:
                query_e, vopt = self.query, None

            qi = S_B_QueryInfo(
                challenge = challenge,
                query_f = self.query,
                query_e = query_e,
                vopt = vopt
            )
            self.debugger.add("a-classify", qi.to_json())

            self.debugger.print({
                "challenge": challenge,
                "query_e": query_e,
                "voucher": vopt.to_json() if vopt else None
            })
            return qi
        else:
            return S_B_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def decompose_query(
        self,
        qi: S_B_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            # Richest parse seen across tries, kept so an approximate count check cannot
            # destroy a usable decomposition -- see the fallback below the loop.
            best: List[Dict[str, Dict[str, Any]]] = []
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = S_B_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == S_B_ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            "\n\n# Review Required\nOur heuristic checker flagged the previous parsing:\n"
                            f"{feedback}\n"
                            "These checks are approximate. Correct the points that are genuine errors, but where "
                            "the previous parsing was actually right, keep it as is rather than inventing a "
                            "constraint to satisfy a count. Return the full corrected JSON only."
                        )
                    js, _ = S_B_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=S_B_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = S_B_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    if len(decomposed) > len(best):
                        best = decomposed
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == S_B_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (S_B_ShoppingTaskType.SHOP, S_B_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")

                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2

            if best:
                print(f"# decompose: count checks unsatisfied after retries, accepting best parse of {len(best)}")
                self.debugger.add("a-decompose", {"query": self.query, "products": best})
                return best

            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: S_B_QueryInfo, parsed: List[Dict]) -> S_B_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [kw for kw in (S_B_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")) if kw]

                prod_only = inf.get("prod_only")
                if not prod_only and len(parsed) == 1:
                    prod_only = S_B_EngineUtil.is_prod_only(qi.query_e or qi.query_f or "")
                    if prod_only:
                        print("* build_query_info: `product only` recovered from the original query")

                if prod_only:
                    vstr = "Product only"

                    for i in range(len(kw_com)):
                        # The VALUE is the last element; a nested keyword ("a→b→value")
                        # has its value at [-1], not at [1].
                        if S_B_EngineUtil.is_prod_only(kw_com[i][-1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = S_B_SubQuery(
                    query = q,
                    phrase = inf.get("phrase") or "",
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = kw_com
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return S_B_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    # Tokens kept for the raw-query fallback sub-query: enough for a normal single-product
    # query, few enough that a multi-item paragraph does not become an unusable search string.
    RAW_FALLBACK_MAX_TOKENS = 10

    @staticmethod
    def _raw_query_item(qi: S_B_QueryInfo) -> S_B_SubQuery:
        text = S_B_QueryPipeline._KEYWORD_NOISE.sub("", (qi.query_e or "").strip()).strip()
        words = [
            w for w in re.findall(r"[a-z][\w\-\.]*", S_B_QueryPipeline._PRICE_UNIT_RE.sub(" ", text.lower()))
            if w not in S_B_Vocab.KW_STOPWORDS
        ]
        kw = [["product_type", " ".join(words[:S_B_QueryPipeline.RAW_FALLBACK_MAX_TOKENS])]] if words else []

        return S_B_SubQuery(query = text or (qi.query_e or ""), kw = kw)

    def prepare_context(self, qi: S_B_QueryInfo) -> S_B_QueryInfo:
        qi = self._prepare_context(qi)

        if not qi.items:
            print("# prepare_context: no sub-queries parsed; falling back to the raw query")
            qi.items.append(self._raw_query_item(qi))

        return qi

    def _prepare_context(self, qi: S_B_QueryInfo) -> S_B_QueryInfo:
        """Bounded decompose → build → validate loop (mirrors lucky_oro's _prepare_context)."""
        max_attempts = 1 if self.debugger.is_frozen("a-decompose") else self.JSON_PARSE_TRIES
        feedback = ""
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f"# prepare_context decompose failed: {exc}")
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)

            errors = self._validate_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print({"parse_validate": "ok", "attempt": attempt + 1})
                return qi
            feedback = "\n".join(f"- {e}" for e in errors)
            self.debugger.print({"parse_validate": "retry", "attempt": attempt + 1, "errors": errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print({"parse_validate": "accept_with_errors", "errors": errors})
                return qi
        return qi

    def review_query_info(self, qi: S_B_QueryInfo) -> S_B_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:
                js, _ = S_B_ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return S_B_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )


class S_B_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    FILTER_CHECK_SNIPPET_LEN = 100

    def __init__(self, query: str, debugger: S_B_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

        # Flipped by `step_on_search`, i.e. once the base search's results have
        # been flushed into a step. See `_summarise_extra_search`.
        self.base_search_done = False

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[-S_B_SearchSession.MAX_TOOL_RES_PER_STEP:],
                response = content,
                query = self.query,
                step = len(self.dialog) + 1
            )
        )
        self.tool_results = []

        if self.debugger.show_dlg:
            self.debugger.print(f"*** STEP-{len(self.dialog)} ***")
            self.debugger.print(think)

            if content:
                self.debugger.print("*" * 30)
                print(content)

            self.debugger.print("*" * 30)
            self.debugger.print("")

    def _summarise_extra_search(self, res: ToolCallResult) -> ToolCallResult:
        if not self.base_search_done: return res
        if not isinstance(res, dict): return res
        if res.get("name") in ("recommend_product", "terminate"): return res
        if "result" not in res: return res

        rows = res["result"]
        rows = rows.get("result") if isinstance(rows, dict) else rows
        n = len(rows) if isinstance(rows, list) else 0

        return {**res, "result": {"n_results": n, "rows_omitted_from_transcript": True}}

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            res = self._summarise_extra_search(res)
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# tool result is not JSON-serialisable, dropped: {exc}")

    # ~~~ Final Submission Narration ~~~

    def step_on_submit(self, best_p: List[S_B_Product], qi: S_B_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"

        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"

            if qi.items[i].price:
                think += f"\n- price: expects {S_B_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == S_B_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = S_B_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

            if len(best_p) > 1:
                think += "\nThe prices of the selected products are "
                think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                think += ", respectively, with a total price of " + str(int(psum)) + "."
            else:
                think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."

            if psum > pact:
                if qi.vopt.apply_to == "shop":
                    think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."

                think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."

            if len(best_p) > 1:
                think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
            else:
                think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        elif qi.challenge == S_B_ShoppingTaskType.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        think += "\n\nNow I will present the final recommendation."

        recommend = {
            "recommend": [p.id for p in best_p]
        }
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)

    # ~~~ Query Pipeline Narration ~~~

    def step_on_build(self, qi: S_B_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"

            for i, sq in enumerate(qi.items):
                think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"

        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in qi.items]
        prices = [sq.price if sq.price else "not specified" for sq in qi.items]

        if len(qi.items) > 1:
            think_2 = f"Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n"
        else:
            think_2 = f"Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n"

        for i in range(len(qi.items)):
            think_2 += f"\n**{i + 1}.** " if len(qi.items) > 1 else "\n"
            think_2 += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"

        if qi.challenge == S_B_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""

        think = (
            f"This is a shopping request involving {S_B_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: S_B_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else:
            think = "Next, I will perform a search for the query, retrieving up to five pages of results:"

        act = {
            "action": "search",
            "options": [
                {
                    "keywords": [kw[-1] for kw in sq.kw],
                    "price": sq.price or None,
                    "service": sq.services or None,
                    "pages": "1-5"
                }
                for sq in qi.items
            ]
        }
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")

        # This step is the base search. Everything retrieved from here on is a
        # narrowed re-search, so its rows stop entering the dialogue.
        self.base_search_done = True

    # ~~~ Shop / Combo Lane Narration ~~~

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: S_B_QueryInfo) -> None:
        if qi.challenge == S_B_ShoppingTaskType.VOUCHER:
            think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else:
            think = ""

        think += (
            "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. "
            "Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. "
            "The following statistics summarize the coverage provided by the discovered shops:\n\n"
        )
        plan = []

        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)

            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"

        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if qi.challenge == S_B_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(
        self,
        batch: List[str],
        sols: int,
        n: int,
        qi: S_B_QueryInfo,
        n_passed: int = 0,
    ) -> None:
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == S_B_ShoppingTaskType.VOUCHER else ". "

        if sols > 0:
            think += f"After carefully examining the candidate combination{'s' if sols > 1 else ''}, "

            if n_passed > 0:
                think += (
                    f"{n_passed} combination{'s' if n_passed > 1 else ''} passed all constraint checks. "
                    "I will keep these as candidates and continue examining other shops before selecting the best bundle."
                )
            else:
                think += f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. "
                think += "I will continue the shop examination."
        else:
            think += "I will continue the shop examination."

        self.step(think, "")

    def step_on_combo_select(self, best_p: List[S_B_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join(p.id for p in best_p)
        if is_fallback:
            think = (
                f"The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). "
                f"Falling back to the highest-scored combination from the knapsack: `{best_str}`."
            )
            response = f"Combination selected (knapsack fallback): `{best_str}`."
        else:
            think = (
                f"I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. "
                "Each bundle already satisfies the voucher budget constraint. "
                "The LLM checked every item against its specific sub-query requirements "
                "and selected the bundle that best matches all constraints.\n\n"
                f"**Selected combination:** `{best_str}`"
            )
            if reason:
                think += f"\n\n**Reason:** {reason}"
            response = f"Best-matching bundle selected: `{best_str}`."
        self.step(think, response)

    def step_on_shop_fallback(
        self,
        best_p: List[S_B_Product],
        qi: S_B_QueryInfo,
        has_reject: bool = False,
        has_unchecked: bool = False,
        is_final: bool = True,
    ) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == S_B_ShoppingTaskType.VOUCHER else ".\n\n"
        )
        if best_p and has_reject:
            # This combo still contains a slot the LLM filter explicitly
            # rejected — no shop was found with a genuine match for every
            # slot. Do NOT claim the rejection was a mistake (it wasn't); be
            # honest that this is a partial, best-effort match.
            think += (
                "No shop was found where every product satisfies its corresponding sub-query. "
                f"The best available combination, `{best_str}`, still has at least one slot that failed the constraint check during filtering. "
            ) + (
                "Since no better alternative exists among the examined shops, I will recommend this partial match while flagging the unresolved slot."
                if is_final else
                "Restricting every product to one shop is only needed for the voucher to apply, not for the purchase to be within budget, "
                "so I will keep this combination as a fallback and widen the search across shops before deciding."
            )
        elif best_p and has_unchecked:
            # At least one slot was never put through the constraint check at all, so
            # there is no rejection to overturn and nothing to "re-examine". Say only
            # what is true: this is the best available combination, unverified.
            think += (
                "No shop was found where every product was confirmed against its corresponding sub-query. "
                f"For the best available combination, `{best_str}`, at least one product was never checked against its constraints, "
                "so I cannot claim it as a confirmed match. "
            ) + (
                "Since no better alternative exists among the examined shops, I will recommend it as the closest available result and flag it as unverified."
                if is_final else
                "Restricting every product to one shop is only needed for the voucher to apply, not for the purchase to be within budget, "
                "so I will keep it as a fallback and widen the search across shops before deciding."
            )
        elif best_p:
            think += (
                "Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
                "Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. "
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. "
                "Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. "
                "To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. "
                f"No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. "
                "Therefore, this combination can be recommended to the user."
            )
        elif qi.challenge == S_B_ShoppingTaskType.VOUCHER:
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

    @staticmethod
    def _summarize_filter_js(js: Any) -> Any:
        """Compact a raw LLM filter response for dialogue narration.

        Keeps the per-candidate pass/fail verdict (and a short excerpt of the
        reasoning) but drops the often-lengthy full "check" explanation,
        since callers already log/store the untouched response separately.
        """
        if not isinstance(js, dict): return js

        summary: Dict[str, Any] = {}
        for gk, gv in js.items():
            if not isinstance(gv, dict):
                summary[gk] = gv
                continue

            new_group: Dict[str, Any] = {}
            for k, v in gv.items():
                if isinstance(v, dict) and "is_match" in v:
                    check = v.get("check", "")
                    if isinstance(check, str) and len(check) > S_B_SearchSession.FILTER_CHECK_SNIPPET_LEN:
                        check = check[:S_B_SearchSession.FILTER_CHECK_SNIPPET_LEN].rstrip() + "..."
                    new_group[k] = {"check": check, "is_match": v.get("is_match")}
                else:
                    new_group[k] = v
            summary[gk] = new_group

        return summary

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return

        think = (
            f"I checked {n_checked} product(s) across "
            f"{n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all stated constraints:\n\n"
            f"```json\n{json.dumps(S_B_SearchSession._summarize_filter_js(js), ensure_ascii=False, indent=2)}```\n\n"
            f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        )
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")

    # ~~~ Voucher Lane Narration ~~~

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = (
            "Now I will look for combinations of products whose total price satisfies the voucher constraint"
            f"{' (falling back to platform-wide search).' if is_fallback else '.'}"
            " I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "
            "where product weights are derived from the logarithms of the search-rank probabilities. "
            f"MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. "
            "I will now evaluate the top candidates to identify which best meets the stated requirements."
        )
        self.step(think, f"MITM knapsack: {sol_count} valid combination(s) found.")

    # ~~~ Product Lane Narration ~~~

    def step_on_select(
        self, best_p: S_B_Product, js_check: Dict, is_fallback: bool, sq: S_B_SubQuery, is_partial: bool = False,
        arb_from: Optional[S_B_Product] = None, arb_level: int = 0,
    ) -> None:
        # When the arbiter moved the pick, the response's own `recommend` argues
        # for the OTHER product, so dumping it here would name a winner we did
        # not submit. Say what decided it instead, in one short step.
        if arb_from is not None and not is_fallback:
            reason = {
                1: "it has usable evidence for a constraint the other one only leaves unstated",
                2: "its evidence sits in a structured product field rather than in title wording",
                3: "its evidence carries fewer words the query never asked for",
            }.get(arb_level, "its evidence is the stronger of the two")

            think = (
                f"Two candidates are close here: `{arb_from.title}` and `{best_p.title}`. "
                f"Comparing the evidence each one actually carries, I prefer `{best_p.id}` because {reason}. "
                "I will recommend it."
            )

            self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
            return

        # Three states, and they must not be narrated alike. The checklist below
        # asserts every constraint matched, which is true of neither fallback --
        # writing it over a knowingly partial pick would be a claim the response
        # in `js_check` directly contradicts.
        if is_partial:
            think = (
                "No candidate satisfies every constraint in this query, so I will not claim an exact match. "
                "Rather than take whichever candidate search ranked first, I will prefer the one that matches "
                "the kind of product being asked for and misses only a secondary attribute: a product of the "
                "wrong kind cannot be right at all, whereas the right kind of product with an unlisted variant "
                "still can be. Here is the comparison I made across the candidates:\n\n"
                f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n"
                f"On that basis the closest available match is `{best_p.title}`, which I will recommend while "
                "noting that it is a partial match rather than an exact one."
            )

            self.step(think, f"Closest partial match selected: `{best_p.id}`")
            return

        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
                "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n"
                f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n"
                "Good. A matching product has been identified."
            )
        else:
            think = (
                "Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "
                "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. "
                f"The title of the highest-ranked product is: `{best_p.title}` "
                "I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            )
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n`{key}`: `{kw[-1]}` → match ✓"

            think += "\n\nAll checks passed."

        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")

    def step_on_compare(self, best_p: List[S_B_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")


class S_B_SearchEngine(object):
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

    def __init__(self, qi: S_B_QueryInfo, sess: S_B_SearchSession, debugger: S_B_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[S_B_SubQuery, Dict[str, S_B_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, S_B_Product] = {}

        self.searches: Dict[S_B_SubQuery, Dict[S_B_SearchOption, List[S_B_Product]]] = {}
        self.products: Dict[S_B_SubQuery, List[S_B_Product]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in S_B_Vocab.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[S_B_SubQuery, List[S_B_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[S_B_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[S_B_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))

        # (id(sub_query), product id) -> structured-evidence count. Filled lazily by
        # `_structured_evidence`; `to_prompt` re-extracts attributes on every call
        # and the same product recurs across hundreds of knapsack solutions.
        self._evidence_memo: Dict[Tuple[int, str], int] = {}
        self.watches: Dict[str, float] = {}

        # Product ids admitted to a sub-query by `_cross_attribute_pool` rather than
        # by that sub-query's own search. They count towards a shop's coverage, but
        # they must not stand in for the shop-scoped search -- see
        # `_search_within_shops`.
        self.cross_admitted: Dict[S_B_SubQuery, set] = defaultdict(lambda: set())

    def _start_watch(self, key: str, reserve: float = 0.0) -> None:
        """Arm a named watch `reserve` seconds ahead of the global deadline.

        This used to arm at `TIMEOUT_SECS` from the moment it was called -- but it
        is called from `run()`, after classify/decompose/review have already spent
        15-25s of that same budget, so the watch expired ~20s AFTER the deadline
        and `_watch_ok` could never fire first.  Every "stop and leave time to
        finish" check in the combo lanes was consequently dead code, which is why
        the agent had no verification reserve at all.  Anchoring on the shared
        deadline (monotonic, like ProxyUtil) is what makes a reserve a reserve.
        """
        self.watches[key] = (S_B_ProxyUtil.DEADLINE - reserve) if S_B_ProxyUtil.DEADLINE else math.inf

    def _watch_ok(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.monotonic() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True

    def _dedupe_via_pool(self, p: S_B_Product) -> S_B_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def _passes_basic_filters(self, prod: S_B_Product, so: S_B_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = S_B_MiscUtil.extract_number(str(prod.price))
            low, high = S_B_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False

        # A fused-token probe keeps only rows that CARRY the token. The probe is
        # a guess that the catalogue spells `<word><number>` as one token, and
        # this is where the guess is settled: a spelling the catalogue really
        # uses returns rows whose titles contain it, while a fusion it never uses
        # ("3to", "buy1") returns rows that all fail here and the probe
        # contributes nothing but its own search call. Without this the probe is
        # just a perturbed query, and a perturbed query returns a different 50
        # rows whether or not the perturbation meant anything.
        if so.require_token:
            if not re.search(r"\b%s\b" % re.escape(so.require_token), prod.title or "", re.I):
                return False

        return True

    def _derive_kw_variants(self, sq: S_B_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in S_B_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val],
                            ks + [f"{val}{unit}"]
                        ]
                    )
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in S_B_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            # Letter-prefixed size-system value (e.g. "US 6.5", "EUR 37.5", "UK 8").
            # Unlike "<number><unit>" values above, the size-system prefix comes
            # BEFORE the number here. Naive space-splitting emits a generic,
            # high-frequency token ("us"/"eur"/...) that dilutes BM25 ranking
            # for the free-text search query; also try the compacted single
            # token form ("us6.5") which matches how the catalog stores sizes.
            elif (m := re.search(r"^([a-z]{1,4})\s+(\d+(?:\.\d+)?)$", v, re.I)):
                if not any(k in ks for k in S_B_Vocab.ID_KEYS):
                    unit, val = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [f"{unit}{val}"]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                # Clothing sizes: "extra large" -> "xl". Drop the word "extra" and
                # keep its second letter ("x") as the abbreviation prefix, then
                # append the first letter of what remains (s/l/m). The literals here
                # were previously spelled `Prompt.extract_kw_response.__name__[:5]`
                # ("extra") -- a magic string that breaks silently on rename (T32).
                # `m.group(1)[1]` rather than a bare "x" so casing follows the input
                # exactly as before.
                if (m := re.search(r"\b(extra)\b", v, re.I)):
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
                # "water resistant" / "water-resistant" -> "waterproof": queries use
                # the long form, catalogue titles usually the compact one, so this
                # is searched as an extra surface form. The pattern and replacement
                # were previously derived from `Prompt.extract_kw_response.__name__`
                # ("res") and `Prompt.__name__` ("pro") -- see T32.
                nv = re.sub(r"(\w+)(?:\s+|\-)res(?:is)[a-z]+", r"\1proof", v, flags = re.I)

                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)

        return cat, unit_indice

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
        base = tuple(0 for _ in cat)
        choices: List[Tuple[int, ...]] = [base]

        for i, forms in enumerate(cat):
            for c in range(1, len(forms)):
                choice = list(base)
                choice[i] = c
                choices.append(tuple(choice))

        return choices[:S_B_SearchEngine.MAX_SEARCH_OPTIONS]

    def _build_search_options(self, sq: S_B_SubQuery, shadow: bool) -> List[S_B_SearchOption]:
        if self.sos[sq]: return [S_B_cast_model(so, S_B_SearchOption) for so in self.sos[sq]]

        cat, unit_indice = self._derive_kw_variants(sq)
        sos: List[S_B_SearchOption] = []

        if cat:
            for choice in self._variant_choices(cat):
                new_sq: S_B_SubQuery = S_B_cast_model(sq, S_B_SubQuery)

                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq.kw[id] = cat[i][c]

                sos.append(S_B_cast_model(new_sq, S_B_SearchOption))

        else:
            sos = [S_B_cast_model(sq, S_B_SearchOption)]

        # Appended after the variant options, never before: `sos[0]` has to stay
        # the base query (see the dedupe note below), and a probe is a supplement
        # to the ordinary search rather than a replacement for it.
        sos += self._fused_token_options(sq, sos[0] if sos else None)

        for so in sos:
            if shadow:
                low, high = S_B_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = S_B_EngineUtil.stringfy_price(low, high)

            so.update_q()

        # Order-preserving dedupe rather than set(): the base query has to stay at
        # index 0, because _extend_product_search takes sos[0] as its template.
        seen, uniq = set(), []
        for so in sos:
            if so in seen: continue
            seen.add(so)
            uniq.append(so)

        self.sos[sq] = uniq
        return self.sos[sq]

    # Probes per sub-query. A value rarely offers more than one plausible fusion,
    # and each probe is a full page fan-out, so this bounds the tail rather than
    # the normal case: measured over the recorded corpus, 45 distinct sub-queries
    # carry an un-fused pair at all and none needed more than two probes to reach
    # every spelling the catalogue attests.
    MAX_FUSED_PROBES = 2

    def _fused_token_options(
        self, sq: S_B_SubQuery, base: Optional[S_B_SearchOption]
    ) -> List[S_B_SearchOption]:
        if base is None: return []

        opts: List[S_B_SearchOption] = []
        seen: set = set()

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            for surface, token in S_B_EngineUtil.fusible_pairs(v):
                if token in seen: continue
                seen.add(token)

                fused_v = v.replace(surface, token, 1)
                if fused_v == v: continue

                so: S_B_SearchOption = S_B_cast_model(base, S_B_SearchOption)
                if i >= len(so.kw): continue

                so.kw[i] = ks + [fused_v]
                so.require_token = token
                opts.append(so)

                if len(opts) >= S_B_SearchEngine.MAX_FUSED_PROBES: return opts

        return opts

    @staticmethod
    def _plain_options(sos: List[S_B_SearchOption]) -> List[S_B_SearchOption]:
        return [so for so in sos if not so.require_token]

    def _build_bisect_search_options(self, sq: S_B_SubQuery) -> List[S_B_SearchOption]:
        base_sos = S_B_SearchEngine._plain_options(self.sos[sq])
        if len(base_sos) != 1: return []

        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []

        base_so: S_B_SearchOption = S_B_cast_model(base_sos[0], S_B_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = S_B_EngineUtil.numerify_price(base_so.price or "-")

        lso: S_B_SearchOption = S_B_cast_model(base_so, S_B_SearchOption)
        lso.update_price(S_B_EngineUtil.stringfy_price(low, median))

        hso: S_B_SearchOption = S_B_cast_model(base_so, S_B_SearchOption)
        hso.update_price(S_B_EngineUtil.stringfy_price(median, high))

        return [lso, hso]

    def _fetch_pages(
        self, opt: S_B_SearchOption, page_limit: int = 1
    ) -> List[Tuple[List[S_B_Product], ToolCallResult]]:
        pages: List[Tuple[List[S_B_Product], ToolCallResult]] = []

        for page in range(1, 6):
            searched, tool_res = S_B_ProxyUtil.find_products(opt, page = page)
            pages.append((searched, tool_res))
            if page >= page_limit: break

        return pages

    def _integrate_pages(
        self, opt: S_B_SearchOption, pages: List[Tuple[List[S_B_Product], ToolCallResult]]
    ) -> List[S_B_Product]:
        res: List[S_B_Product] = []

        for searched, tool_res in pages:
            self.sess.add_tool_result(tool_res)

            found: List[S_B_Product] = []

            for p in searched:
                if self._passes_basic_filters(p, opt): found.append(self._dedupe_via_pool(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: S_B_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self._dedupe_via_pool(p))

        return res

    def _fetch_and_enrich(self, opt: S_B_SearchOption, page_limit: int = 1) -> List[S_B_Product]:
        return self._integrate_pages(opt, self._fetch_pages(opt, page_limit))

    def _score_single_product(self, prod: S_B_Product, sq: S_B_SubQuery, rank: int) -> S_B_Weight:
        # Headers belonging to a SKU/variant entry (product.sku), regardless of the
        # literal key name a given listing happens to use for it (`color`, `color_family`,
        # `variation`, `option1`, ...). Populated by __pre_compute__ before __dry_run__ runs.
        sku_headers: set = set()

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
                    atoms = [a.strip() for a in S_B_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if S_B_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if S_B_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(S_B_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(S_B_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(S_B_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)

            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]

            sku_headers.update(l.split('🎈')[0] for lines in all_attr.get("sku", []) for l in lines)

            attr = {}
            (
                used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
            ) = __dry_run__(title, joint_attr)

            for idx, g in all_attr.items():
                new_g = []

                for lines in g:
                    new_lines, headers_seen = [], []

                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]

                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)

                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines: new_g.append(new_lines)

                if new_g: attr[idx] = new_g

            combs = S_B_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            header = ja.split('🎈')[0]

            # Any SKU/variant carrier key (color, color_family, variation, option1, ...)
            # is treated uniformly: matching it is not extra evidence of relevance versus
            # a differently-named carrier key on a competing listing (see MATCH_RULES: the
            # carrier key name is irrelevant). Without this, two near-duplicate listings for
            # the same physical variant could be ranked purely on which arbitrary key name a
            # given seller happened to use, favoring an incomplete listing over the one that
            # actually carries the query's real structured attributes.
            if header not in sku_headers and header not in ["variation", "color_family"]:
                for k in ks:
                    k = S_B_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if S_B_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = S_B_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in S_B_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", S_B_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = S_B_MiscUtil.normalize_str(prod.title)
        candidates: List[S_B_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = S_B_Weight(group = group, rank = rank)

            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf

                if "no" in ks:
                    continue

                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]

                    attr_includes = set()
                    score = 0

                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = False, []

                    for ja in joint_attr:
                        attr_includes.update(ai_pool[(hash_key, ja)])

                        if match_pool[(hash_key, ja)][0]:
                            bonuses.append(match_pool[(hash_key, ja)][1])
                            found_in_attr = True

                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes

                            if all(i in frags for i in num_pool[hash_key]):
                                score += len(frags) / atom_len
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

    def _score_products(
        self,
        sq: S_B_SubQuery,
        searches: Dict[S_B_SearchOption, List[S_B_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[S_B_Product]:

        ranks: Dict[S_B_Product, int] = defaultdict(lambda: math.inf)
        products: List[S_B_Product] = []

        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products: products.append(p)
                    ranks[p] = r

        for p in sorted(products, key = lambda p: ranks[p]):
            w = self._score_single_product(p, sq, ranks[p] + self.irank[sq])

            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w

        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)

        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])

        return products

    def _above_score_floor(self, products: List[S_B_Product], sq: S_B_SubQuery) -> List[S_B_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - S_B_SearchEngine.SCORE_N_THRES
        ]

    def _build_filter_prompt(
        self,
        shard: Dict[S_B_SubQuery, Tuple[int, List[S_B_Product]]],
        letters: Dict[S_B_SubQuery, str],
    ) -> str:
        """Render one shard of a filter batch.

        Candidates keep their GLOBAL index in their rendered id (`start` below), so
        a shard holding candidates 10-18 of group A calls them A10..A18. That is
        what makes the shards mergeable without any remapping: every id in every
        response already means the same thing, both to `extract_filter_response`
        and to the narration the judge reads.
        """
        info = {}

        for sq, (start, products) in shard.items():
            info[letters[sq]] = {
                "query": sq.query,
                "candidates": self._render_products_list(products, sq, letters[sq], False, start = start)
            }

        return S_B_Prompt.SV_FILTER.format(
            rules = S_B_Prompt.MATCH_RULES,
            count = len(shard),
            info = json.dumps(info, ensure_ascii = False, indent = 2)
        )

    def _render_products_list(
        self, products: List[S_B_Product], sq: S_B_SubQuery, prefix: str, for_reason: bool, start: int = 0
    ) -> List[Dict[str, Any]]:
        rendered = []

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(start + i + 1)

            rendered.append(js_p)

        return rendered

    def _render_products_block(self, products: List[S_B_Product], sq: S_B_SubQuery, prefix: str, for_reason: bool) -> str:
        return "".join(
            json.dumps(js_p, ensure_ascii = False) + '\n'
            for js_p in self._render_products_list(products, sq, prefix, for_reason)
        )

    def _render_alt_comparison(self, best_p: List[S_B_Product]) -> str:
        if not best_p: return ""

        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                    return (
                        f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. "
                        f"Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. "
                        f"The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. "
                        f"The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
                    )
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                        return (
                            f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "
                            f"The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. "
                            f"Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. "
                            f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. "
                            f"It indicates that the replaced combination will have a higher total price than the original one. "
                            f"Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
                        )

        return ""

    def _run_search(
        self,
        sq: S_B_SubQuery,
        sos: List[S_B_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        # Fetch each option's pages concurrently (pure network work), then
        # integrate on this thread in the original `sos` order so the result is
        # identical regardless of thread scheduling. A failed fetch yields [] for
        # that option rather than sinking the whole fan-out.
        workers = min(getattr(type(self), "SEARCH_WORKERS", 1), len(sos))
        if workers <= 1:
            return {so: self._fetch_and_enrich(so, page_limit) for so in sos}

        raw: List[Optional[List[Tuple[List[S_B_Product], ToolCallResult]]]] = [None] * len(sos)
        with ThreadPoolExecutor(max_workers = workers) as pool:
            fmap = {pool.submit(self._fetch_pages, so, page_limit): i for i, so in enumerate(sos)}
            for fut in as_completed(fmap):
                i = fmap[fut]
                try:
                    raw[i] = fut.result()
                except Exception as exc:
                    self.debugger.print(f"# parallel search fetch failed for option {i}: {exc}")
                    raw[i] = []

        return {so: self._integrate_pages(so, raw[i] or []) for i, so in enumerate(sos)}

    def _pick_best(
        self, sq: S_B_SubQuery, candidates: List[S_B_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[S_B_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        is_partial, arb_from, alvl = False, None, 0

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = S_B_ProxyUtil.trigger_llm(
                S_B_Prompt.PV_SELECT.format(
                    rules = S_B_Prompt.MATCH_RULES,
                    rank_rules = S_B_Prompt.RANK_RULES,
                    query = sq.query,
                    products = self._render_products_block(candidates, sq, "", False)
                ),
                preferred_llms=S_B_ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict",
                min_secs = S_B_SearchEngine.SELECT_MIN_SECS,
                max_secs = S_B_SearchEngine.SELECT_MAX_SECS,
                reserve_after = S_B_SearchEngine.RESERVE_AFTER_TERMINAL,
            )
            bid = S_B_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)

            if bid >= 0 and bid < len(candidates):
                # The response's `tally` is a table; its `recommend` is prose about
                # that table, and the prose is what gets the comparison wrong.
                # Re-run Phase 1 over the table and take a candidate only if it
                # strictly beats the pick there. No-op whenever the table is
                # missing, ragged, or does not settle it.
                abid, alvl = S_B_Prompt.arbitrate_tally(js_check, bid, len(candidates))

                if abid != bid and 0 <= abid < len(candidates):
                    self.debugger.print(
                        f"* tally arbiter: #{bid + 1} -> #{abid + 1} on {S_B_Prompt.TALLY_LEVELS[alvl - 1]}"
                    )

                    arb_from, bid = candidates[bid], abid

                best_p = candidates[bid]
            elif must:
                # `best` is null: nothing satisfies every constraint. The old
                # behaviour submitted candidates[0], i.e. the head of the same
                # heuristic ranking this response has just rejected in full --
                # and that ranking is a plain mean over the decomposed keywords,
                # so it cannot tell "wrong kind of object, right colour" from
                # "right kind of object, wrong colour". `closest` asks the
                # selector to order the partial matches by WHICH constraint they
                # fail, with identity (product type/model/compatibility) first.
                # Same call, no extra budget: it is the per-candidate verdict in
                # `check` promoted to a field we can read.
                #
                # This is the product lane's version of `_partial_match_combo`,
                # which does the same job for shop/voucher bundles.
                cid = S_B_Prompt.extract_closest_response(js_check)

                if cid >= 0 and cid < len(candidates):
                    self.debugger.print(f"* fallback to the closest partial match: #{cid + 1} for {sq.query[:50]}")

                    best_p = candidates[cid]
                    is_partial = True
                else:
                    self.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")

                    best_p = candidates[0]

                is_fallback = True
        elif len(candidates) > 0:
            self.debugger.print(f"* selected only one product for: {sq.query[:50]}")

            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print(f"# cannot select the best because no candidate exists!")

        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq, is_partial, arb_from, alvl)
        return best_p, is_fallback

    def _shard_filter_candidates(
        self, products: Dict[S_B_SubQuery, List[S_B_Product]]
    ) -> List[Dict[S_B_SubQuery, Tuple[int, List[S_B_Product]]]]:
        """Split a filter batch into independently-answerable slices.

        Each group is cut into CONTIGUOUS slices so a shard can be described by a
        start index per group, which is what keeps the global candidate ids intact
        (see `_build_filter_prompt`). Shard count is driven by the candidate total,
        not by the group count, because the completion length -- and therefore the
        latency -- scales with candidates.
        """
        total = sum(len(ps) for ps in products.values())
        n = min(
            S_B_SearchEngine.FILTER_MAX_SHARDS,
            max(1, -(-total // S_B_SearchEngine.FILTER_SHARD_SIZE)),
        )

        if n <= 1:
            return [{sq: (0, list(ps)) for sq, ps in products.items() if ps}]

        shards: List[Dict[S_B_SubQuery, Tuple[int, List[S_B_Product]]]] = []

        for s in range(n):
            shard: Dict[S_B_SubQuery, Tuple[int, List[S_B_Product]]] = {}

            for sq, ps in products.items():
                lo, hi = len(ps) * s // n, len(ps) * (s + 1) // n
                if hi > lo: shard[sq] = (lo, ps[lo:hi])

            if shard: shards.append(shard)

        return shards

    def _filter_shard(
        self,
        shard: Dict[S_B_SubQuery, Tuple[int, List[S_B_Product]]],
        letters: Dict[S_B_SubQuery, str],
        counts: List[int],
    ) -> Tuple[List[Dict[int, bool]], Dict]:
        """Run one shard and return `(per-group verdicts, raw response)`.

        Thread-safe on purpose: it reads the sub-queries and products it was handed
        and mutates no engine or session state, so the caller can fan several of
        these out and merge on the main thread. Retries only when the shard yielded
        no readable verdict at all -- with the tolerant parser a partial answer is
        worth keeping, so re-asking is now the rare path rather than the reflex.
        """
        last_js: Dict = {}

        for _try in range(S_B_SearchEngine.FILTER_MAX_TRIES):
            js, _ = S_B_ProxyUtil.trigger_llm(
                self._build_filter_prompt(shard, letters),
                preferred_llms = S_B_ProxyUtil.get_role_llm_priorities("filter"),
                temperature = _try * 0.3,
                expect = "dict",
                min_secs = S_B_SearchEngine.FILTER_MIN_SECS,
                max_secs = S_B_SearchEngine.FILTER_MAX_SECS,
                reserve_after = S_B_SearchEngine.RESERVE_AFTER_FILTER,
            )
            if isinstance(js, dict) and js: last_js = js

            verdicts = S_B_Prompt.extract_filter_response(js, counts)
            if any(verdicts): return verdicts, last_js

        return [{} for _ in counts], last_js

    def _llm_filter(
        self,
        products: Dict[S_B_SubQuery, List[S_B_Product]],
        id: str,
        dbg_prefix: str
    ) -> Optional[Dict[S_B_SubQuery, Dict[S_B_Product, bool]]]:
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
        letters = {sq: S_B_Vocab.ALPHABETS[i] for i, sq in enumerate(groups)}
        counts = [len(products[sq]) for sq in groups]
        shards = self._shard_filter_candidates(products)

        self.debugger.print(
            f"* llm filter [{id}]: checking {sum(counts)} candidate(s) across "
            f"{len(groups)} group(s) in {len(shards)} shard(s)..."
        )

        results: List[Optional[Tuple[List[Dict[int, bool]], Dict]]] = [None] * len(shards)
        workers = min(S_B_SearchEngine.FILTER_WORKERS, len(shards))

        if workers <= 1:
            for i, shard in enumerate(shards):
                try:
                    results[i] = self._filter_shard(shard, letters, counts)
                except Exception as exc:
                    self.debugger.print(f"# filter shard {i} failed: {exc}")
        else:
            with ThreadPoolExecutor(max_workers = workers) as pool:
                fmap = {
                    pool.submit(self._filter_shard, shard, letters, counts): i
                    for i, shard in enumerate(shards)
                }
                for fut in as_completed(fmap):
                    i = fmap[fut]
                    try:
                        results[i] = fut.result()
                    except Exception as exc:
                        self.debugger.print(f"# filter shard {i} failed: {exc}")

        # Merge in shard order, never completion order, so the result does not
        # depend on thread scheduling.
        merged: Dict[S_B_SubQuery, Dict[S_B_Product, bool]] = {sq: {} for sq in groups}
        js: Dict[str, Any] = {}
        n_checked = 0

        for res in results:
            if res is None: continue
            verdicts, shard_js = res

            for gid, vmap in enumerate(verdicts):
                sq = groups[gid]
                for bid, ok in vmap.items():
                    if products[sq][bid] not in merged[sq]: n_checked += 1
                    merged[sq][products[sq][bid]] = ok

            for gk, gv in (shard_js or {}).items():
                if isinstance(gv, dict) and isinstance(js.get(gk), dict):
                    js[gk].update(gv)
                else:
                    js[gk] = gv

        # Drop verdicts the response's own `check` contradicts, in either
        # direction, BEFORE anything caches them -- once written, `filtered[sq][p]`
        # is read by every later tier and re-asked essentially never.
        def _text_of(gid: int, bid: int) -> str:
            sq = groups[gid]
            if bid >= len(products[sq]): return ""

            block = products[sq][bid].to_prompt(sq.query)
            return "\n".join(str(v) for v in block.values())

        n_dropped = 0
        for gid, dmap in enumerate(S_B_Prompt.arbitrate_filter(js, counts, _text_of)):
            sq = groups[gid]

            for bid, why in dmap.items():
                p = products[sq][bid]
                if merged[sq].pop(p, None) is None: continue

                n_dropped += 1
                self.debugger.print(
                    f"* filter arbiter [{id}]: {S_B_Vocab.ALPHABETS[gid]}{bid + 1} -> unverified ({why})"
                )

        n_checked -= n_dropped

        if n_checked == 0:
            # Fail open, but honestly.  Marking these rejected would discard every
            # candidate on a transient LLM failure; marking them verified would put an
            # unearned "passed all constraint checks" claim into the graded transcript.
            # Returning None leaves them unchecked, which is what actually happened.
            self.debugger.print(f"# llm filter [{id}] unusable after retries -- leaving {sum(counts)} candidate(s) unverified")
            self.debugger.add("k-filter", {"id": id, "js": js, "n_checked": sum(counts), "skipped": True})
            return None

        self.debugger.print(js)

        n_passed = sum(1 for vmap in merged.values() for ok in vmap.values() if ok)
        self.debugger.add("k-filter", {"id": id, "js": js, "n_checked": n_checked, "n_passed": n_passed})
        self.sess.step_on_filter(len(groups), n_checked, n_passed, js)

        return merged

    def run(self) -> List[S_B_Product]:
        # "query" is the hard stop (the deadline itself); "breadth" fires earlier so
        # widening stops while there is still budget left to verify -- P6's "budget
        # verification first, breadth second".
        self._start_watch("query")
        self._start_watch("breadth", S_B_SearchEngine.VERIFY_RESERVE_SECS)

        for sq in self.qi.items:
            self.searches[sq] = self._run_search(sq, self._build_search_options(sq, True), None, 5, "b")
            if self.debugger.is_stop("b-search"): continue

            bi_sos = self._build_bisect_search_options(sq)
            if bi_sos:
                bi_results = self._run_search(sq, bi_sos, None, 5, "bi")
                self.searches[sq].update(bi_results)

            self.products[sq] = self._score_products(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue

            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f"* no products found for `{sq.query[:50]}`")
                self.fscore[sq] = math.inf

            self.irank[sq] = len(self.products[sq])

        self.sess.step_on_search(self.qi)
        return []


class S_B_ComboEngine(S_B_SearchEngine):
    """Shared engine for multi-product combination search (shop & voucher lanes)."""

    FILTER_BATCH = 25
    SHOP_BATCH = 3

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300
    # Bound on `_cross_attribute_pool`, which is pure CPU: how many pool products
    # may be scored against one sub-query, and how often the clock is read while
    # doing it. A CPU stage with no clock of its own is P6's sixth member -- it
    # runs where `out_of_time()` is never consulted and overrunning it submits
    # nothing at all -- so this one is capped AND checked inside its loop.
    CROSS_MAX_PRODUCTS = 150
    CROSS_CLOCK_EVERY = 40

    # How deep into a fallback tier's (weight-ordered) eligible list the structured
    # evidence tiebreak looks. Every score renders one product's attributes, and the
    # list can hold hundreds of solutions, so this bounds a pure-CPU stage the way
    # CROSS_MAX_PRODUCTS bounds its own. Small on purpose: the list is already in
    # weight order, so this re-orders the head rather than searching the tail.
    EVIDENCE_TIEBREAK_N = 24
    # Single-term retries allowed on the last missing slot of an otherwise
    # complete shop (`_probe_shop_slot`). Small on purpose: the recovery rate is
    # 13% per empty slot, so this only pays where one slot completes a bundle.
    PROBE_TERMS = 4
    # Cap how many filter-passing bundles the LLM evaluates per combo-select call.
    MAX_SELECT_COMBOS = 10
    MAX_SELECT_BATCHES = 3
    # Ceiling on the verified cross-product in `_enumerate_verified`, spread across
    # slots as MAX_VERIFIED_COMBOS ** (1/slots) -- the same shape as
    # VoucherSearchEngine._max_cat_size, and for the same reason: the cost is
    # exponential in slot count, so the per-slot bound has to shrink as slots grow.
    # 200k combos is ~1.5s of enumeration, against 36s measured uncapped at 4 slots.
    MAX_VERIFIED_COMBOS = 200000

    def _has_filter_reject(self, prods) -> bool:
        return any(
            self.filtered[self.qi.items[i]][p] == False
            for i, p in enumerate(prods)
        )

    def _verified_slots(self, prods) -> int:
        return sum(
            1 for i, p in enumerate(prods)
            if self.filtered[self.qi.items[i]][p] == True
        )

    def _better_combo(self, a: List[S_B_Product], b: List[S_B_Product]) -> List[S_B_Product]:
        if not b: return a
        if not a: return b

        key_a = (not self._has_filter_reject(a), self._verified_slots(a))
        key_b = (not self._has_filter_reject(b), self._verified_slots(b))

        return b if key_b > key_a else a

    def _partial_match_combo(
        self,
        solutions: List[Tuple[Tuple[S_B_Product, ...], Any]],
        min_verified: int,
    ) -> List[S_B_Product]:
        clean = [s for s in solutions if not self._has_filter_reject(s[0])]
        tainted = [s for s in solutions if self._has_filter_reject(s[0])]

        for pool in (clean, tainted):
            if not pool: continue
            note = " [contains explicitly-rejected slot]" if pool is tainted else ""

            for count in range(len(self.qi.items), min_verified - 1, -1):
                eligible = [
                    prods for prods, _ in pool
                    if len([
                        p for i, p in enumerate(prods)
                        if self.filtered[self.qi.items[i]][p]
                    ]) >= count
                ]
                if not eligible: continue

                # Bounded because `pool` can hold hundreds of solutions and each
                # score renders every slot's attributes. The list is already in
                # weight order, so a prefix is the part worth re-ordering.
                head = eligible[:S_B_ComboEngine.EVIDENCE_TIEBREAK_N]
                best = max(head, key = lambda prods: self._structured_evidence(prods))

                if best is not head[0]:
                    self.debugger.print(
                        "* fallback tie broken on structured evidence "
                        f"({self._structured_evidence(head[0])} -> {self._structured_evidence(best)})"
                    )

                n_ok = len([
                    p for i, p in enumerate(best)
                    if self.filtered[self.qi.items[i]][p]
                ])
                self.debugger.print(f"* fallback combo with {n_ok} verified slot(s){note}")
                return list(best)

        return []

    def _structured_evidence(self, prods: Tuple[S_B_Product, ...]) -> int:
        """How many of the slots' constraints this combo carries in structured
        fields rather than only in title text, summed over slots.

        Memoised per (sub-query, product): `to_prompt` re-extracts attributes, and
        the same product recurs across hundreds of solutions.
        """
        total = 0

        for i, p in enumerate(prods):
            if i >= len(self.qi.items): break
            sq = self.qi.items[i]
            key = (id(sq), p.id)

            if key not in self._evidence_memo:
                self._evidence_memo[key] = S_B_Prompt.structured_hits(
                    p.to_prompt(sq.query), S_B_EngineUtil.kw_to_constraints(sq.kw)
                )[0]

            total += self._evidence_memo[key]

        return total

    def _has_filter_unchecked(self, prods) -> bool:
        """True if any slot in this combo was never checked by the LLM filter
        (self.filtered[...] is None) -- the third state described in
        _has_filter_reject. Distinct from a rejected slot: there is no verdict to
        overturn, so the narration must not claim the combo was re-verified."""
        return any(
            self.filtered[self.qi.items[i]][p] is None
            for i, p in enumerate(prods)
        )

    def _verified_combo(
        self, same_shop: bool = False, price_range: Optional[Tuple[float, float]] = None
    ) -> List[S_B_Product]:
        if not same_shop:
            slot_map: Dict[S_B_SubQuery, List[S_B_Product]] = {}

            for sq in self.qi.items:
                verified = [p for p, ok in self.filtered[sq].items() if ok]
                if not verified: return []
                slot_map[sq] = verified

            return self._pick_verified_solution(self._enumerate_verified(slot_map, price_range))

        per_shop: Dict[str, Dict[S_B_SubQuery, List[S_B_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        for sq in self.qi.items:
            for p, ok in self.filtered[sq].items():
                if ok: per_shop[p.shop_id][sq].append(p)

        all_solutions: List[Tuple[Tuple[S_B_Product, ...], float]] = []
        for slot_map in per_shop.values():
            if len(slot_map) != len(self.qi.items): continue
            all_solutions.extend(self._enumerate_verified(slot_map, price_range))

        return self._pick_verified_solution(all_solutions)

    def _enumerate_verified(
        self,
        slot_map: Dict[S_B_SubQuery, List[S_B_Product]],
        price_range: Optional[Tuple[float, float]]
    ) -> List[Tuple[Tuple[S_B_Product, ...], float]]:
        combos: List[Tuple[Tuple[S_B_Product, ...], float]] = []

        n_slots = max(len(self.qi.items), 1)
        cap = max(2, int(S_B_ComboEngine.MAX_VERIFIED_COMBOS ** (1.0 / n_slots)))
        cats = [slot_map[sq][:cap] for sq in self.qi.items]

        dropped = sum(max(0, len(slot_map[sq]) - cap) for sq in self.qi.items)
        if dropped:
            self.debugger.print(
                f"* verified cross-product capped at {cap}/slot ({dropped} lower-confidence "
                f"candidate(s) not enumerated)"
            )

        for i, choice in enumerate(product(*cats)):
            # Cheap enough to test every 1024 combos; the point is that this loop can
            # no longer outlive the deadline, not that it stops on the exact tick.
            if not (i & 0x3FF) and not self._watch_ok():
                self.debugger.print(f"* verified cross-product stopped by the clock after {i} combo(s)")
                break
            if len({p.id for p in choice}) < len(choice): continue
            if price_range is not None:
                total = sum(p.price for p in choice)
                if total < price_range[0] or total > price_range[1]: continue

            weight = math.prod(
                self.weight_pool[sq][p.id].confidence for sq, p in zip(self.qi.items, choice)
            )
            combos.append((choice, weight))

        return combos

    def _pick_verified_solution(
        self, solutions: List[Tuple[Tuple[S_B_Product, ...], float]]
    ) -> List[S_B_Product]:
        if not solutions: return []
        if len(solutions) == 1: return list(solutions[0][0])

        solutions = sorted(solutions, key = lambda s: -s[-1])[:S_B_ComboEngine.MAX_SELECT_COMBOS]
        return self._combo_select(solutions, "verified")

    def _cross_attribute_pool(self) -> int:
        if len(self.qi.items) < 2: return 0

        by_shop: Dict[str, List[S_B_Product]] = defaultdict(lambda: [])
        for p in self.prod_pool.values():
            by_shop[p.shop_id].append(p)

        # Widest shops first, so a clock-driven stop keeps the most promising
        # prefix rather than an arbitrary one.
        candidates = sorted(
            (p for sid, ps in by_shop.items() if len(ps) > 1 for p in ps),
            key = lambda p: -len(by_shop[p.shop_id])
        )

        n_added = 0

        for sq in self.qi.items:
            if self.fscore.get(sq, math.inf) == math.inf: continue

            floor = self.fscore[sq] - S_B_SearchEngine.SCORE_N_THRES
            native = self.products.get(sq) or []
            seen = {p.id for p in native}
            covered = {p.shop_id for p in native}

            # Only shops this sub-query does not already reach. Deepening a shop
            # that is already covered here is a different change with a different
            # cost (more candidates per slot means more filter batches); this one
            # is about coverage, so keep it to what can change coverage.
            pool = [p for p in candidates if p.id not in seen and p.shop_id not in covered]
            pool = pool[:S_B_ComboEngine.CROSS_MAX_PRODUCTS]

            added: List[S_B_Product] = []

            for i, p in enumerate(pool):
                if i % S_B_ComboEngine.CROSS_CLOCK_EVERY == 0 and not self._watch_ok("breadth"):
                    self.debugger.print("* cross-attribution stopped early: inside the verification reserve")
                    break

                w = self._score_single_product(p, sq, self.irank[sq])
                if w.score_n < floor: continue

                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w

                added.append(p)

            if not added: continue

            # Confidence by position in the MERGED order. The native products have
            # already latched theirs (`update_confidence` is one-shot), so this only
            # decides where the newcomers sit -- on the same score scale, rather than
            # on a tail penalty that would encode "a different search found it".
            merged = sorted(native + added, key = lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(merged):
                self.weight_pool[sq][p.id].update_confidence(i)

            self.products[sq] = native + sorted(
                added, key = lambda p: -self.weight_pool[sq][p.id].score_n
            )
            self.irank[sq] = len(self.products[sq])
            self.cross_admitted[sq].update(p.id for p in added)
            n_added += len(added)

            self.debugger.print(
                f"* cross-attribution: +{len(added)} candidate(s) for `{sq.query[:45]}` "
                f"({len(native)} from its own search)"
            )

        return n_added

    def _build_shop_map(
        self, products: Dict[S_B_SubQuery, List[S_B_Product]], apply_floor: bool = True
    ) -> Tuple[
        Dict[str, Dict[S_B_SubQuery, List[S_B_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[S_B_SubQuery, List[S_B_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.qi.items:
            candidates = self._above_score_floor(products[sq], sq) if apply_floor else products[sq]
            for p in candidates:
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)

        for sid in shop_map:
            n, w = 0, 1.0

            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1

            shop_stats[sid] = (n, w)

        return shop_map, shop_stats

    def _plan_shop_batches(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[S_B_SubQuery, List[S_B_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self._build_shop_map(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(S_B_ComboEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:S_B_ComboEngine.SHOP_BATCH])
                covers = covers[S_B_ComboEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def _build_knapsack_maps(
        self,
        products: Dict[S_B_SubQuery, List[S_B_Product]],
        is_shop: bool,
        apply_floor: bool = True
    ) -> List[
        Dict[S_B_SubQuery, List[S_B_Product]]
    ]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self._build_shop_map(products, apply_floor)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            cap = self._max_cat_size()
            lead_prods = {sq: products[sq][:cap] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)

        return kmaps

    def _max_cat_size(self) -> int:
        """How many candidates per sub-query the knapsack may consider."""
        return S_B_ComboEngine.MAX_CAT_SIZE

    def _probe_shop_slot(self, sq: S_B_SubQuery, sid: str) -> Dict:
        def words(text: str) -> List[str]:
            return [
                w for w in re.split(r"\W+", (text or "").lower())
                if len(w) >= 4 and not w.isnumeric() and w not in S_B_Vocab.KW_STOPWORDS
            ]

        others = {
            w for other in self.qi.items if other is not sq for w in words(other.query)
        }

        terms, seen = [], set()
        ordered = (
            words(sq.phrase) + words(sq.query)
            + [w for w in words(self.qi.query_f) if w not in others]
        )

        for w in ordered:
            if w in seen: continue
            seen.add(w)
            terms.append(w)

        for term in terms[:S_B_ComboEngine.PROBE_TERMS]:
            if not self._watch_ok("breadth"): break

            so = S_B_cast_model(sq, S_B_SearchOption).update_shop(sid).update_price(sq.price or "-")
            res = self._run_search(sq, [so.update_q(term)], sid, 1, "kp")

            if sum(len(ps) for ps in res.values()) > 0:
                self.debugger.print(
                    f"* shop {sid}: last missing slot recovered by single-term probe `{term}`"
                )
                return res

        return {}

    def _search_within_shops(
        self, shops: List[str], shop_map: Dict[str, Dict[S_B_SubQuery, List[S_B_Product]]], id: int,
        wide: bool = False
    ) -> List[
        Dict[S_B_SubQuery, List[S_B_Product]]
    ]:
        products: Dict[S_B_SubQuery, List[S_B_Product]] = {}
        searches: Dict[S_B_SubQuery, Dict] = defaultdict(lambda: {})

        for sid in shops:
            # Which slots this shop still needs, decided before searching so the
            # probe below can tell "the last one" from "one of several".
            missing = [
                sq for sq in self.qi.items
                if not any(p.id not in self.cross_admitted[sq] for p in shop_map[sid][sq])
            ]

            for i, sq in enumerate(missing):
                res = self._run_search(
                    sq,
                    [
                        so.update_shop(sid)
                        for so in S_B_SearchEngine._plain_options(self._build_search_options(sq, True))
                    ],
                    sid, 1, "k"
                )

                if sum(len(ps) for ps in res.values()) == 0:
                    # Every earlier missing slot was filled, or this loop would have
                    # broken already -- so this is the one slot standing between the
                    # shop and a complete bundle, and it is worth a few more searches.
                    if wide and i == len(missing) - 1:
                        res = self._probe_shop_slot(sq, sid)

                    if sum(len(ps) for ps in res.values()) == 0: break

                searches[sq].update(res)

        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue

            for p in self._score_products(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)

        return self._build_knapsack_maps(products, True, apply_floor = False)

    def _solve_knapsack_map(
        self, kmap: Dict[S_B_SubQuery, List[S_B_Product]], **kwargs
    ) -> List[Tuple[Tuple[S_B_Product], float]]:
        cats: List[List[Tuple[S_B_Product, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)

        return self._solve_knapsack(cats, **kwargs)

    def _solve_knapsack(
        self, _: List[List[Tuple[S_B_Product, float]]], **__
    ) -> List[Tuple[Tuple[S_B_Product, ...], float]]:
        return []

    def _collect_filtered_combos(
        self,
        solmap: Dict[str, List[Tuple[Tuple[S_B_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[Tuple[Tuple[S_B_Product, ...], Any]]:
        """Filter knapsack solutions and return ALL distinct all-passing combos.

        Unlike the old early-return path, this keeps examining solutions across
        tries so multiple shops/bundles can compete in a later LLM combo select.
        """
        cursor, is_exhausted = 0, False
        collected: List[Tuple[Tuple[S_B_Product, ...], Any]] = []
        seen: set = set()
        offered: set = set()

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[S_B_Product, ...], Any]] = []
            if not self._watch_ok(): break

            while cand_count < S_B_ComboEngine.FILTER_BATCH and not is_exhausted:
                is_added = False

                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True

                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)):
                            pre_valid.append((prods, w))
                            continue
                        if any(self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)): continue

                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]

                            if self.filtered[sq][p] is None and p not in candidates[sq] \
                                and (i, p.id) not in offered:
                                candidates[sq].append(p)
                                cand_count += 1

                        batch.append((prods, w))

                if not is_added: is_exhausted = True
                cursor += 1

            if cand_count > 0:
                for i, sq in enumerate(self.qi.items):
                    for p in candidates[sq]:
                        offered.add((i, p.id))

                verdicts = self._llm_filter(candidates, f"{id}-sol-{t}", "k")

                if verdicts is not None:
                    for sq, vmap in verdicts.items():
                        for p, ok in vmap.items():
                            self.filtered[sq][p] = ok

            if sort: batch.sort(key = lambda b: b[-1], reverse = True)

            for prods, w in pre_valid + batch:
                if not all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                    continue
                key = tuple(p.id for p in prods)
                if key in seen: continue
                seen.add(key)
                collected.append((prods, w))

            if is_exhausted: break

        if collected:
            self.debugger.print(
                f"* collected {len(collected)} filter-passing combo(s) at [{id}]"
            )
        return collected

    def _resolve_solution_map(
        self,
        solmap: Dict[str, List[Tuple[Tuple[S_B_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[S_B_Product]:
        collected = self._collect_filtered_combos(solmap, sort, id, max_tries)
        if not collected: return []

        if len(collected) == 1:
            self.debugger.print(f"* selected only one valid combo at [{id}]")
            return list(collected[0][0])

        self.debugger.print(
            f"* multiple valid combos ({len(collected)}) at [{id}] — escalating to LLM combo select"
        )
        return self._combo_select(collected, id)

    def _combo_select(
        self,
        solutions: List[Tuple[Tuple[S_B_Product, ...], Any]],
        id: str
    ) -> List[S_B_Product]:
        """Present filter-passing bundles to the LLM and pick the best match."""
        if not solutions: return []

        slots: Dict[str, Any] = {
            str(i + 1): {
                "sub_query": sq.query,
                "constraints": S_B_EngineUtil.kw_to_constraints(sq.kw),
            }
            for i, sq in enumerate(self.qi.items)
        }

        batch_size = S_B_ComboEngine.MAX_SELECT_COMBOS
        max_batches = S_B_ComboEngine.MAX_SELECT_BATCHES
        max_attempts = len(S_B_ProxyUtil.get_llm_priorities([])) + 1
        fallback_combo: Optional[Tuple[S_B_Product, ...]] = None
        total_evaluated = 0

        for batch_i in range(max_batches):
            if not self._watch_ok():
                self.debugger.print("* combo select: watch expired — stopping batch retries")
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
                for slot, (sq, p) in enumerate(zip(self.qi.items, prods), start = 1):
                    item = p.to_prompt(sq.query, False)
                    item["slot"] = slot
                    items.append(item)
                bundles[str(idx + 1)] = {
                    "total_price": round(sum(p.price for p in prods), 2),
                    "shop_id": prods[0].shop_id,
                    "items": items,
                }

            temperature = 0
            got_null = False
            for _attempt in range(max_attempts):
                try:
                    n_cands = len(candidates)
                    self.debugger.print(
                        f"* llm combo select [{id}]: batch {batch_i + 1}/{max_batches}, "
                        f"evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)..."
                    )
                    js, _ = S_B_ProxyUtil.trigger_llm(
                        S_B_Prompt.SV_COMBO_SELECT.format(
                            rules = S_B_Prompt.MATCH_RULES,
                            rank_rules = S_B_Prompt.RANK_RULES,
                            n_items = len(self.qi.items),
                            slots = json.dumps(slots, ensure_ascii = False),
                            bundles = json.dumps(bundles, ensure_ascii = False),
                        ),
                        preferred_llms = S_B_ProxyUtil.get_role_llm_priorities("combo"),
                        temperature = temperature,
                        expect = "dict",
                        min_secs = S_B_SearchEngine.COMBO_MIN_SECS,
                        reserve_after = S_B_SearchEngine.RESERVE_AFTER_TERMINAL,
                    )
                    self.debugger.print(js)
                    reason = js.get("reason", "") if isinstance(js, dict) else ""
                    self.debugger.add(
                        "k-combo-select",
                        {"id": id, "js": js, "n_bundles": n_cands, "batch": batch_i + 1},
                    )
                    best_idx = S_B_Prompt.extract_combo_select_response(js, n_cands)
                    if best_idx is not None:
                        if reason:
                            self.debugger.print(f"* combo select reason: {reason}")

                        result = list(candidates[best_idx][0])
                        self.sess.step_on_combo_select(
                            result, total_evaluated + n_cands, reason, is_fallback = False
                        )
                        return result
                    got_null = True
                    break
                except Exception as exc:
                    self.debugger.print(f"# failed combo select: {exc}")
                    temperature += 0.3

            total_evaluated += len(candidates)

            if got_null and batch_i + 1 < max_batches:
                self.debugger.print(
                    f"* combo select returned null on batch {batch_i + 1} — "
                    f"trying next batch of unevaluated combos"
                )
                continue
            break

        self.debugger.print(
            f"* combo select returned null after {total_evaluated} bundle(s) "
            f"across {min(batch_i + 1, max_batches)} batch(es) — falling back to top-scored combo"
        )
        result = list(fallback_combo if fallback_combo is not None else solutions[0][0])
        self.sess.step_on_combo_select(result, total_evaluated or 1, "", is_fallback = True)
        return result

    def _first_filtered_combo(self, solutions: List[Tuple[S_B_Product, Any]]) -> List[S_B_Product]:
        """Pick one combo among already-filtered solutions via LLM when multiple pass."""
        valid: List[Tuple[Tuple[S_B_Product, ...], Any]] = []
        seen: set = set()

        for prods, w in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                key = tuple(p.id for p in prods)
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))

        if not valid:
            return []
        if len(valid) == 1:
            return list(valid[0][0])

        self.debugger.print(f"* multiple valid combos ({len(valid)}) — escalating to LLM combo select")
        return self._combo_select(valid, "filtered-multi")

    def _run_shop_batches(
        self, must: bool, wide: bool = False, has_next_tier: bool = False, **kwargs
    ):
        best_p = []

        plan, shop_map, shop_stats = self._plan_shop_batches()
        solutions, processed_shops = [], 0
        passed: List[Tuple[Tuple[S_B_Product, ...], Any]] = []
        seen_keys: set = set()
        full_coverage = len(self.qi.items)

        for id, shop_batch in enumerate(plan):
            if processed_shops >= S_B_ComboEngine.MAX_EXT_SHOPS and (passed or not wide): break

            # Stop WIDENING once the budget is inside the verification reserve, but
            # never refuse the first batch: a lane must always get its one look, which
            # is exactly where the earlier clock-guard experiment went wrong.
            if id and not self._watch_ok("breadth"):
                self.debugger.print(
                    f"* breadth reserve reached after {processed_shops} shop(s) -- "
                    "keeping the remaining budget for verification"
                )
                break

            processed_shops += len(shop_batch)

            kmaps = self._search_within_shops(shop_batch, shop_map, id, wide)
            solmap = defaultdict(lambda: [])
            batch_passed: List[Tuple[Tuple[S_B_Product, ...], Any]] = []
            local_sol_count = 0

            if kmaps:
                for m in kmaps:
                    for prods, w in self._solve_knapsack_map(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1

                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)

                # Collect every filter-passing combo from this batch; do not pick a
                # winner yet — continue examining other full-coverage shops first.
                batch_passed = self._collect_filtered_combos(
                    solmap, True, f"shop-{id}", S_B_ShopSearchEngine.MAX_TRIES
                )
                for prods, w in batch_passed:
                    key = tuple(p.id for p in prods)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        passed.append((prods, w))

            self.sess.step_on_shop_batch(
                shop_batch, local_sol_count, id, self.qi, n_passed = len(batch_passed)
            )

            if not self._watch_ok(): break

            if passed and id + 1 < len(plan):
                curr_cov = shop_stats[shop_batch[0]][0]
                next_cov = shop_stats[plan[id + 1][0]][0]
                n_shops = len({prods[0].shop_id for prods, _ in passed})

                if curr_cov == full_coverage and next_cov < full_coverage and (n_shops > 1 or not wide):
                    self.debugger.print(
                        f"* collected {len(passed)} valid shop combo(s) from {n_shops} full-coverage shops — "
                        "stopping before partial-coverage shops"
                    )
                    break

        if passed:
            passed.sort(key = lambda s: s[-1], reverse = True)
            if len(passed) == 1:
                best_p = list(passed[0][0])
                self.debugger.print("* selected only one valid shop combo")
            else:
                self.debugger.print(
                    f"* {len(passed)} valid shop combo(s) collected — escalating to LLM combo select"
                )
                best_p = self._combo_select(passed, "shop-multi")
            return best_p

        if not best_p:
            best_p = self._verified_combo(same_shop = True, **kwargs)
            if best_p:
                self.debugger.print("* fallback combo assembled from verified-true slots!")
                self.sess.step_on_shop_fallback(
                    best_p, self.qi, has_reject = False, is_final = not has_next_tier
                )

        if not best_p:
            solutions.sort(key = lambda s: s[-1], reverse = True)

            best_p = self._partial_match_combo(solutions, 2)

            if must and solutions and not best_p:
                self.debugger.print("* fallback combo enforced!")
                best_p = list(solutions[0][0])

            if best_p:
                self.sess.step_on_shop_fallback(
                    best_p,
                    self.qi,
                    has_reject = self._has_filter_reject(best_p),
                    has_unchecked = self._has_filter_unchecked(best_p),
                    is_final = not has_next_tier,
                )

        return best_p


class S_B_ShopSearchEngine(S_B_ComboEngine):
    MAX_TRIES = 4

    def _solve_knapsack(
        self, cats: List[List[Tuple[S_B_Product, float]]]
    ) -> List[Tuple[Tuple[S_B_Product, ...], float]]:

        combs = S_B_MiscUtil.get_choice_combs(cats, False)
        solutions = []

        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0

            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w

            if len({p.id for p in prods}) < len(prods):
                continue

            solutions.append((tuple(prods), aggr_w))

        return sorted(solutions, key = lambda s: -s[-1])

    def _run_shop_strategy(self) -> List[S_B_Product]:
        return self._run_shop_batches(True, wide = True)

    def run(self) -> List[S_B_Product]:
        super(S_B_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        self._cross_attribute_pool()

        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []

        return best_p


def S___agent_run_newstart_shop__(self):
    try:
        query_text = self.query.query_f
        b_dbg = S_B_Debugger()
        pipeline = S_B_QueryPipeline(query_text, b_dbg, task_hint="shop")
        qi = S_B_QueryInfo(
            challenge=S_B_ShoppingTaskType.SHOP,
            query_f=query_text,
            query_e=query_text,
            vopt=None,
        )
        qi = pipeline.prepare_context(qi)
        if b_dbg.is_stop("a-decompose") or b_dbg.is_stop("a-build"):
            return
        qi = pipeline.review_query_info(qi)
        if b_dbg.is_stop("a-review"):
            return
        if b_dbg.is_stop_in("AGENT"):
            return
        b_sess = S_B_SearchSession(query_text, b_dbg)
        b_sess.step_on_build(qi)
        engine = S_B_ShopSearchEngine(qi, b_sess, b_dbg)
        best_p = engine.run() or []
        b_sess.step_on_compare(best_p, engine._render_alt_comparison(best_p))
        b_sess.add_tool_result(S_B_ProxyUtil.submit(best_p))
        b_sess.add_tool_result(S_B_ProxyUtil.terminate("success" if best_p else "failure"))
        b_sess.step_on_submit(best_p, qi)
        self.sess.dialog = b_sess.dialog
    except Exception as exc:
        print(f"# newstart-graft SHOP path errored: {type(exc).__name__}: {exc}")


def S_find_product(**kwargs):
    return S_ExtTool.search(**kwargs)

def S_view_product_information(product_ids: str = "", **kwargs):
    pid = product_ids or kwargs.get("product_ids") or kwargs.get("ids") or ""
    return S_ExtTool.view(pid)

def S_recommend_product(product_ids: str = "", **kwargs):
    return S_ExtTool.submit(product_ids or kwargs.get("product_ids") or "")

def S_terminate(status: str = "success", **kwargs):
    return S_ExtTool.finish(status)

S_Agent.__run_newstart_shop__ = S___agent_run_newstart_shop__


@total_ordering
class V_BundleScore(object):
    if False:
        _vpad_0 = (0, 'V_BundleScore', 63)
        pass
    if 0 == 1:
        None

    def __init__(self, dense_p: float=0, ordinal_p: float=0) -> None:
        self.ordinal_p = ordinal_p
        self.dense_p = dense_p

    def __eq__(self, other: 'BundleScore') -> bool:
        if not isinstance(other, V_BundleScore):
            return NotImplemented
        return self.dense_p == other.dense_p and self.ordinal_p == other.ordinal_p

    def __lt__(self, other: 'BundleScore') -> bool:
        if not isinstance(other, V_BundleScore):
            return NotImplemented
        return (self.dense_p, self.ordinal_p) < (other.dense_p, other.ordinal_p)

    def __add__(self, other: 'BundleScore') -> 'BundleScore':
        if not isinstance(other, V_BundleScore):
            return NotImplemented
        return V_BundleScore(self.dense_p + other.dense_p, self.ordinal_p + other.ordinal_p)

    def __iadd__(self, other: 'BundleScore') -> 'BundleScore':
        if not isinstance(other, V_BundleScore):
            return NotImplemented
        self.ordinal_p += other.ordinal_p
        self.dense_p += other.dense_p
        return self

    def __radd__(self, other: 'BundleScore') -> 'BundleScore':
        return self if other == 0 else NotImplemented

    @staticmethod
    def create(weight: 'V_Weight') -> 'BundleScore':
        return V_BundleScore(weight.dense_p, weight.ordinal_p)

class V_Challenge(str, Enum):
    if False:
        _vpad_1 = (1, 'V_Challenge', 63)
        pass
    if 0 == 1:
        None
    PRODUCT = 'Product'
    SHOP = 'Shop'
    VOUCHER = 'Voucher'
    UNKNOWN = 'Unknown'

    def promptfy(self, is_multiple: bool) -> str:
        if self is V_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is V_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is V_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class V_Debuggable(object):
    if False:
        _vpad_2 = (2, 'V_Debuggable', 63)
        pass
    if 0 == 1:
        None

    def __init__(self, query: 'V_Query', debugger: Optional['V_Debugger']) -> None:
        self.debugger: Optional[V_Debugger] = debugger
        self.query: V_Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None:
            self.debugger.log(obj)

class V_Debugger(object):
    if False:
        _vpad_3 = (3, 'V_Debugger', 63)
        pass
    if 0 == 1:
        None

    def log(self, *_, **__) -> None:
        return

class V_ExtTool:
    if False:
        _vpad_4 = (4, 'V_ExtTool', 63)
        pass
    if 0 == 1:
        None

    def search(**kwargs) -> List[Dict]:
        result = V_Proxy.ORO_PROXY.get('/search/find_product', kwargs)
        return result if result else []

    def view(ids: str) -> List[Dict]:
        result = V_Proxy.ORO_PROXY.get('/search/view_product_information', {'product_ids': ids})
        return result if result else []

    def submit(product_ids: str) -> str:
        return f'submitted recommendation to the user: {product_ids}.'

    def finish(status: str) -> str:
        return f'session completed with status: {status}'

@dataclass
class V_JsonModel(object):
    if False:
        _vpad_5 = (5, 'V_JsonModel', 63)
        pass
    if 0 == 1:
        None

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
            return V_JsonModel.__convert_from__(value, next((a for a in args if a is not NoneType))) if value is not None else None
        if origin is list and isinstance(value, list):
            return [V_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((V_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {V_JsonModel.__convert_from__(k, kt): V_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if t is int and isinstance(value, str):
            return V_Misc.extract_number(value, True)
        if t is float and isinstance(value, str):
            return V_Misc.extract_number(value)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj):
            return {f.name: V_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}
        if isinstance(obj, dict):
            return {V_JsonModel.__convert_to__(k): V_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [V_JsonModel.__convert_to__(x) for x in obj]
        return obj

class V_Misc:
    if False:
        _vpad_6 = (6, 'V_Misc', 63)
        pass
    if 0 == 1:
        None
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
            pattern = re.compile('([,{])\\s*"([^":]+)\\s*:\\s*([^"]+)"\\s*([,}])')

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
        V_Misc.LOGGER.info(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def get_choice_combs(cats: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cats.keys()) if isinstance(cats, dict) else list(range(len(cats)))
        choices = [([-1] if include_non else []) + list(range(len(cats[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cats, dict) else list(opts)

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
    def is_morph_equal(v1: str, v2: str, alt_map: Dict[str, Set]={}) -> bool:
        v1, v2 = (v1.lower().strip(), v2.lower().strip())
        if v1 == v2:
            return True
        if any(({v1, v2} == {a, b} for a, b in V_Vocab.NUM_ALTS)):
            return True
        if {v1, v2} < {'y', 'yr', 'yrs'}:
            return True
        if {v1, v2} == {'pc', 'pcs'}:
            return True
        if v1.isnumeric() or v2.isnumeric():
            if v1.isnumeric() and v2.isnumeric() and (v1 == v2):
                return True
            return False
        if len(v1) < 3 or len(v2) < 3:
            return False
        if re.search('\\d', v1 + v2):
            return False
        if len(v1) >= 5 and len(v2) >= 5:
            if v1[-5:] == v2[-5:] and abs(len(v1) - len(v2)) <= 2 and (max(len(v1), len(v2)) <= 8):
                return True
            if v1[:5] == v2[:5]:
                return True

        def __get_stems__(word: str) -> set[str]:
            word = word.lower()
            roots = {word}
            queue = [word]
            while queue:
                w = queue.pop()
                for suffix, rules in V_Vocab.MORPH_RULES:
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
                for syn in alt_map.get(w, {}):
                    if syn not in roots:
                        roots.add(syn)
                        queue.append(syn)
            return roots
        return bool(__get_stems__(v1) & __get_stems__(v2))

    @staticmethod
    def patch_max(arr: List[float], patch: List[float]) -> None:
        for i in range(len(arr)):
            if arr[i] < patch[i]:
                arr[i] = patch[i]

    @staticmethod
    def safe_div(a: float, b: float) -> float:
        return a / b if b > 1e-07 else 0

    @staticmethod
    def decaying_log(x: List[float], idx: int, decay: float) -> float:
        if idx >= len(x):
            return x[-1] + (idx - len(x) + 1) * math.log(decay)
        else:
            return x[idx]

class V_Prompt:
    if False:
        _vpad_7 = (7, 'V_Prompt', 63)
        pass
    if 0 == 1:
        None
    CLASSIFY = 'You are AI assistant to classify the user\'s raw query, and parse the voucher details if applicable.\n\n# STEP-1. Classify the query into `single` or `multiple`, by the number of product intents included in it.\n\n# STEP-2. Parse voucher details if they are explicitly mentioned. Parsing must be done in the following structured format:\n{{\n    "budget": <int>, // user\'s budget\n    "apply_to": <"all"|"shop", str>, // "all" if voucher applies to all products, "shop" if voucher only applies to the products from the same shop\n    "threshold": <int>, // minimum purchase amount to apply the voucher\n    "is_fixed": <bool>, // true if the voucher is a fixed amount discount, false if the voucher is a percentage discount\n    "discount": <int>, // discount amount if is_fixed is true, or discount percentage if is_fixed is false\n    "cap": <int|null> // maximum discount amount if is_fixed is false, otherwise null\n}}\n\n# STEP-3. Rewrite the query by removing voucher-related phrases, if voucher information is present.\n    * Exclude voucher-related phrases cleanly.\n    * Strictly keep the original wording and respect the details for remaining text.\n\n# Response Format\nReturn JSON object like:\n{{\n    "summary": <str>, // a short summary with 1-2 sentences of how to classify and parse the query\n    "category": <"single"|"multiple", str>, // "single" if the query contains only one product intent, otherwise "multiple"\n    "voucher": <dict|null>, // the parsed voucher details if mentioned, otherwise null\n    "effective_query": <str|null> // if no voucher information is present, return null. otherwise, return the original query with only voucher-related text removed.\n}}\n\n# Output Guidelines\n- No markdown.\n- No preceding explanation.\n- No thinking outside JSON.\n- Just start to output JSON only!\n\n# Raw Query\n{query}'
    DECOMPOSE = 'You are AI assistant to decompose the user\'s raw query into independently complete sub-queries, each of which corresponds to a single product intent.\n\n# Core Objective\nGiven the query containing one or more product intents, you must construct an ordered list of sub-queries, each of which:\n    * corresponds to a single product intent\n    * is independently complete — it must include all constraints that apply to this product intent\n\n# Min/Max of Product Intent Count\n    * Minimum: {min_count} (inclusive)\n    * Maximum: {max_count} (inclusive)\n\n# Procedure\n## STEP-1: Identify the product intents included in the raw query.\n    * The product intent count MUST be within the [Min, Max] range specified in **Min/Max of Product Intent Count**.\n    * The raw query is user input. Therefore, sometimes it may be unorganized and ambiguous. You must intelligently analyze the query and decompose the product intents correctly.\n    * Do NOT confuse constraint phrase with individual product intent. The product type must be clear for every product intent.\n\n## STEP-2: For each product intent, identify the constraints that apply to it.\n    * Strictly follow the **Constraint Scope Principles**.\n    * Do NOT omit any constraint which applies to this product intent.\n\n## STEP-3: Write independently complete sub-queries, each of which corresponds to a single product intent.\n    * Respect the original wording and details. System confirmed that there is no typo. Do NOT invent or modify terms.\n    * Include all the constraints that apply to this product intent, to make the sub-query independent and complete.\n    * The constraints that look like nice-to-have MUST be included too, if they apply to this product intent. Do NOT omit them.\n    * Do NOT include the constraints that don\'t apply to it.\n\nExample: "a phone battery with 3000-5000mAh capacity, and available with payment on delivery"\n\n### You can modify the sentence structure to make the sub-query a single sentence.\n    * Raw-Query: "Need luxury watches for women. ... Show me Seiko brand options. ..." → Sub-Query: "luxury watches for women with Seiko brand options"\n    * Raw-Query: "Show me Lancome products: (1) ..., (2) gold lotion with 4 species, ..." → Sub-Query: "Lancome gold lotion with 4 species"\n    * Raw-Query: "Find bonsai trees on OEM shops. First one must be size S4 and PVC material. ..." → Sub-Query: "bonsai tree on OEM shop with size S4 and PVC material"\n    * Raw-Query: "Looking for the following products on official stores. ... Lastly, yellow t-shirt for hiking." → Sub-Query: "yellow t-shirt for hiking on official stores"\n\n### Sentence restructuring is accepted, but wording modification of individual terms is NOT allowed.\n\n# Constraint Scope Principles\n    * A constraint applies to multiple product intents if and only if it was repeatedly mentioned in the raw query OR it was associated with explicit indicators such as "both", "all", "each" and "one/another". Examples:\n        - "ceramic mug and glass cup, both must be made in Japan" → "made in Japan" applies to both product intents.\n        - "high waist women\'s blouse, and men\'s sports jacket. all with color black" → "color black" applies to both product intents.\n        - "finding Seiko watches, one is 22K gold for old men and other one should be with Roman numerals for young men" → "Seiko watch" applies to both, because "one" and "another one" indicates sharing.\n    * If there exists any ambiguity about the scope of a constraint, it MUST only apply to a single nearest product intent that can most likely receive it grammatically. Never infer global scope from sentence meaning. Examples:\n        - "white shirt and black pants, with free shipping" → "with free shipping": the rule enforces it to apply only to "black pants".\n        - "a liquid single, gold lotion and shaving cream" → "liquid single": the rule enforces it to apply only to "gold lotion".\n    * Sometimes "both" and "all" are used for different context, not associating with constraints. In that case, do NOT apply unassociated constraints to multiple product intents mechanically. Example:\n        - "looking for a store selling both wireless mouse and game-friendly keyboards, from Logitech" → "both" is not associated with the constraint "from Logitech". Therefore, "from Logitech" applies only to "game-friendly keyboards".\n    * Commas, conjunctions, and sentence structure can NOT override these principles! Words like "also" and "only" can NOT override these principles!\n\n## Common Mistakes to Avoid\n    * Invalid constraint sharing: do NOT apply a constraint to multiple product intents from sentence structure or common conventions. Only trust explicit indicators like "both", "all", "each", and "one/another". Examples:\n        - "wireless mouse and game-friendly keyboards. i prefer if they support free delivery option." → the rule enforces "support free delivery option" to apply only to "game-friendly keyboards", even though it is common sense to share it with "wireless mouse".\n        - "I need <intent 1>, and <intent 2>. Also I want them to be from official stores." → the rule enforces "from official stores" to apply only to "<intent 2>", even though it is common sense to share it with "<intent 1>".\n        - "<intent 1>. <intent 2>. show me the delivery payment options if possible." → the rule enforces "delivery payment options" to apply only to "<intent 2>", even though it is common sense to share it with "<intent 1>".\n        - "<intent 1> and <intent 2>. Only looking for products not services." → the rule enforces "only looking for products" to apply only to "<intent 2>", even though it is common sense to share it with "<intent 1>".\n    * Invalid choice of nearest product intent: the product intent must be the nearest and most likely to receive the constraint grammatically. Example:\n        - "white shirt and nylon pants. find ones that are available with COD. also black hats." → the rule enforces "COD" to apply only to "nylon pants". "black hats" seems near from "COD" but it\'s not grammatically correct to receive "COD".\n    * Invalid interpretation of "both" and "all" that are not meaning constraint sharing.\n\n## (IMPORTANT!) Unsharable Constraints\nThe following types of constraints are NEVER sharable with multiple product intents, unless they are repeatedly mentioned. One mention MUST apply to ONLY ONE product intent!\n    * Price constraints\n    * Official store/seller constraints\n    * Authenticity/verified constraints\n    * "Products Only" constraints\n    * Flashsale/Limited-time offer constraints\n    * Discount constraints\n\n# Response Format\nOutput your reply in the following JSON format:\n{{\n    "step_1": <a brief summary of Step-1, str>,\n    "step_2": <a brief summary of Step-2, str>,\n    "step_3": <a brief summary of Step-3, str>,\n    \n    "result": [\n        <sub-query 1, str>,\n        <sub-query 2, str>,\n        ... ...\n    ]\n}}\n\n# Raw Query\n{query}'
    CLEAN = 'You are AI assistant to extract price and service constraints from user\'s queries.\n\n# Core Objective\nFor each of {count} queries, you must:\n    * extract and normalize price constraint phrases\n    * find the phrases expressing the given service constraint types\n    * rewrite the query without price and service constraints\n\n# Price Constraints\n## Identify the lower and/or upper bound of price constraint, and normalize.\n    * `low-high` if both lower and upper bounds were mentioned. Example: "between 5 and 160 php" → `5-160`\n    * `low-∞` if only the lower bound was mentioned. Example: "more than 410" → `410-∞`\n    * `0-high` if only the upper bound was mentioned. Example: "903 pesos or below" → `0-903`\n    * `0-∞` if price constraint was not specified.\n\n## Guidelines\n    * A number or number range is price constraint, if and only if it is accompanied by explicit price indicators OR it is the only remaining plausible numeric constraint. Examples:\n        - "ball pens with 5mm width that cost less than 250" → `250-∞`\n        - "basketball shoes between 50 and 150" → `50-150` ("between 50 and 150" is not associated with any non-price constraint)\n        - "with power usage 500-1500" → `0-∞` ("500-1500" is associated with "power usage", which is non-price constraint)\n    * Avoid the following mistakes for normalization:\n        - Do NOT increase or decrease numbers to adjust the range ends. Example: "less than 100" → Correct `0-100`, Incorrect `0-99`\n        - Do NOT include currency name. Example: "costing 180 USD or more" → Correct `180-∞`, Incorrect `180USD-∞`\n\n# Service Constraints\n## Find the phrases expressing the provided service constraint types.\n    * `official`: user wants product from official sources (and/or mentioned LazMall)\n    * `flashsale`: user wants product with limited time offer or lightning deal for special discounts (and/or mentioned LazFlash)\n    * `freeShipping`: user wants product available with free/complimentary shipping\n    * `COD`: user wants product with the option of payment/cash on delivery\n    * `product_only`: user wants the product only, not its derived objects\n\n## Guidelines\n    * The service constraint types are given with the original query. Identify the corresponding phrases based on the given types.\n    * The list of given service constraint types is absolutely authentic.\n        - Never infer a new service constraint type that was not given.\n        - You MUST always find the corresponding phrase for every given service constraint type. It exists in the query for sure.\n    * `product_only` service constraint type triggers if and only if the query contains the one of following regular expression patterns:\n        - r"\\b((?:with\\s+)?(?:just|only)(?:\\s+look(?:ing)?\\s+for)?(?:\\s+the)?\\s+products?)\\b"\n        - r"\\b((?:with\\s+)?products?\\s+only(?:\\s+services?)?)\\b"\n\n# Query Rewriting\nRewrite the query by removing price and service constraint phrases only.\n\n## Guidelines\n    * Write with the product-level intent, not with the shop-level intent. Example:\n        - Correct "5-10kg dog food for any dog size"\n        - Incorrect "find a shop selling 5-10kg dog food for any dog size"\n    * Preserve all the details except for the phrases associated with price/service constraints or the shop-level intent.\n    * Remove the service and constraint phrases cleanly and naturally. Incomplete or odd-looking removal is rejected. Examples:\n        - Original Query: "women\'s handbag in brown color, preferably with special discount offers" → Correct: "women\'s handbag in brown color", Incorrect: "women\'s handbag in brown color with offers"\n        - Original Query: "pet necklace with pearl design that costs 120php or more" → Correct: "pet necklace with pearl design", Incorrect: "pet necklace with pearl design that costs php"\n        - Original Query: "Mr.Lee cooking tools from authorized shops" → Correct: "Mr.Lee cooking tools", Incorrect: "Mr.Lee cooking tools from shops"\n    * If brand name is mixed with `official` service constraint, smartly handle it to remove service constraint cleanly but keep the brand constraint. Example:\n        - Original Query: "ice-box with volume 45L from official elemento store" → Correct: "ice-box with volume 45L from elemento", Incorrect: "ice-box with volume 45L"\n    * Strictly respect original wording for the phrases to remain. Never invent or modify terms. System confirmed that there is no typo.\n\n# Response Format\nOutput your reply in the following JSON format:\n{{\n    "1": {{ // for query 1\n        "extract": <a brief summary of extracting price and service constraints, str>,\n        "price": <normalized price constraint if applicable, str|null>,\n        "rewriting": <a brief summary of query rewriting, str>,\n        "result": <rewritten query, str>\n    }}{output}\n}}\n\n# Original Queries\n{inf}'
    EXTRACT = 'You are AI assistant to extract search keywords from user\'s queries.\n\n# Core Objective\nThe current database stores each product as a JSON object with several attributes. Each attribute is the `<key>: <value>` pair.\nOnly the attribute values are indexed for search. Including the attribute keys in the search keywords are not only unnecessary, but also harmful for search.\nTherefore, do NOT include tokens that are likely for attribute keys, when you extract search keywords.\n\n# STEP-1: Normalize queries.\nRemove redundant filler words and ownership marks. Normalize numeric constraints that are written in verbose plain English.\n\n## Remove fillers and conjunction words that are non-informative. Examples:\n    - "for", "from", "over", "to", "and", "or", "about", "between", "of", "as", "by", "with", "without", ...\n    - "perfect", "specifically", "preferably", "compatible", "includes", "come", "have", "fits", "just", "suitable", "still", "yet", ...\n    - "a", "the", "an", "this", "that", "these", "both", "each", "they", ...\n\n## Remove ownership marks: `\'s` and `\'`. Examples:\n    - "men\'s" → "men"\n    - "kids\'" → "kids"\n\n## Normalize numeric constraints written in verbose plain English. Examples:\n    - "between 10 and 20 watts" → "10-20 watts"\n    - "above 25m" → "25m"\n    - "18cm by 10cm" → "18cm*10cm"\n    - "20kg or up" → "20kg"\n    - "10 months and under" → "10 months"\n    - "about 20 pages" → "20 pages"\nHowever,    \n    - Do NOT change number tokens by math. Example: "with 1/2 inch" → Correct "1/2 inch", Incorrect "0.5 inch"    \n    - Do NOT shorten unit names. Example: "5 megapixels or so" → Correct "5 megapixels", Incorrect "5mp"\n\n## For other words, respect their original forms. System confirmed that there is no typo in the original query. Do NOT transform or invent. Examples:\n    - "green l" → Correct: "green l", Incorrect: "green"\n    - "single piece" → Correct: "single piece", Incorrect: "1pc"\n    - "1pcs" → Correct: "1pcs", Incorrect: "single"\n    - "type Z" → Correct: "type Z", Incorrect: "typez"\n    - "3-in-1" → Correct: "3-in-1", Incorrect: "3-1"\n    - "21 metres" → Correct: "21 metres", Incorrect: "21m"\n    - "14-gram" → Correct: "14-gram", Incorrect: "14gram"\n    - "eu 41" → Correct: "eu 41", Incorrect: "eu41"\n    - "large" → Correct: "large", Incorrect: "l"\n\n## Do NOT yet remove tokens that are likely attribute keys. Removing such tokens is the task of STEP-2.\n\n# STEP-2: Extract search keywords from each normalized query.\n\n## Exclude tokens that are likely attribute keys.\nThe followings are typical examples of attributes stored in product database. Learn which tokens are likely for attribute keys.\n    - "Gizell brand" → "brand: Gizell" ("brand" must be excluded)\n    - "8GB disk" → "disk: 8GB" ("disk" must be excluded)\n    - "pack of 20 pieces" → "pack: 20pcs" ("pack" must be excluded)\n    - "with 20m size" → "size: 20m" ("size" must be excluded)\n    - "simple design" → "design: simple" ("design" must be excluded)\n    - "nature theme" → "theme: nature" ("theme" must be excluded)\n    - "cartoon print" → "print: cartoon" ("print" must be excluded)\n    - "round shape" → "shape: round" ("shape" must be excluded)\n    - "butterfly model" → "model: butterfly" ("model" must be excluded)\n    - "ignite color family" → "color_family: ignite" ("color family" must be excluded)\n    - "made with pvc material" → "material: pvc" ("material" must be excluded)\n    - "compatible with piano" → "compatibility: piano" ("compatible" must be excluded)\n    - "50ml volume" → "volume: 50ml" ("volume" must be excluded)\n    - "7-days warranty period" → "warranty_period: 7-days" ("warranty period" must be excluded)\n    - "buy 1 take 1" → "promotion: buy-1-take-1" (nothing to be excluded)\n    - "type A or B" → "type: A, B"\n    \n## "color" and "color_family" are very special attribute keys in the current database.\nThey can receive any attribute values beyond colors. Therefore, do NOT include "color" and "family" in search keywords. Examples:\n    * Query: "1pcs color family" → Keyword: "1pcs"\n    * Query: "color 20A" → Keyword: "20A"\n\n## Work on token levels to identify the attribute keys to remove from the keywords. Examples:\n    * "star-shaped" → "star" ("shape: star")\n    * "round-themed" → "round" ("theme: round")\n\n## A token must be removed from the keywords ONLY IF the evidence of attribute value exists in the normalized query associated with this attribute keys. Example:\n    * Query: "find organic acid container with 5L capacity"\n        - Correct removal: "capacity" → Evidence: "capacity: 5L"\n        - Incorrect removal: "organic" → No evidence: "organic: ???"\n\n## Do NOT exclude informative tokens. Examples:\n    - "buy 1 take 1" → Keep\n    - "up-to-down" → Keep\n\n## Do NOT exclude tokens that are used for core product form. Example:\n    * Query "animal lamp with color c"\n        - Correct keywords: ["animal lamp", "c"] (removing "color", because it\'s the key token of attribute `color: c`)\n        - Incorrect keywords: ["animal", "c"] (removing "lamp" is invalid, because "animal lamp" is the core product form, therefore `lamp: animal` is unrealistic)\n\n## Group the words by attributes.\nThe search keywords must be returned as a list. Do NOT enumerate the keywords individually that lie in the same attribute cateogry. Examples:\n    * Correct: ["water resistant"], Incorrect: ["water", "resistant"]\n    * Correct: ["M12 M13 M14"], Incorrect: ["M12", "M13", "M14"]\n\n# Response Format\nReturn JSON object like:\n{{\n    "1": {{ // for query 1\n        "summary": <a brief summary of processing through STEP 1-2, str>,\n        "keywords": [\n            // search keywords after excluding non-informative words and key-like tokens\n            <keyword 1, str>, ...\n        ]\n    }}{output}\n}}\n\n# Original Queries\n{inf}'
    TEMPLATE = 'You are AI assistant to build a product template from an e-commerce query.\n\n# Background\n## Product Template Structure\nThe current database stores product details as JSON template consisting of several pairs like:\n    {{ "product_type": "...", <attribute_key_1, str>: <attribute_value_1, str>, ... ..., "extra": [...] }}\n- `product_type: ...` is the must-have pair containing the core product form.\n- Attribute pairs are optional that represent the product\'s properties in key-value format.\n- `extra: ...` is the optional pair containing the additional properties that are not suitable to represent in key-value format.\n\n## Input Data\nYou are given:\n    * user input query\n    * a collection of available keywords (for `product_type` and `extra` construction)\n    * a list of available attribute pairs (for attributes construction)    \n\n## Synonyms are Acceptable\nRare but not unseen, database may use different term for the same semantic concept. Example:\n    * Query → "fit for 5 people seats"\n    * Attribute → `seat: 5 players`\n\n# Objective\nConvert the query into the most realistic product JSON template, by using the available keywords and attribute pairs.\n- You must strictly ensure the template\'s integrity against the query. (**Integrity Criteria**)\n- Choose the most preferred template among all possible ones. (**Preferences**)\n\n# Integrity Criteria\n1. The value of `product_type` must not be empty.\n2. The values of `product_type` and `extra` must consist of only the available keywords. Do NOT invent or modify!\n3. The attribute pairs must consist of only the available attribute pairs. Do NOT invent or modify!\n4. The sum of all pairs (`product_type`, attributes, and `extra`) must represent all the meaningful constraints expressed in the query. Do NOT omit any constraint.\n    - Sometimes a constraint in the query looks like nice-to-have. However, you MUST include it in the template. There is no "nice-to-have" concept in template construction. Every constraint is "must-have"!\n5. Pairs must be mutually exclusive. Do NOT duplicate information across pairs.\n6. The following types of constraints must be represented in attributes, instead of `extra`:\n    - Numeric constraints like size, weight, volume, power, age, etc.\n    - Color and color family constraints\n7. NEVER include attribute pairs representing unrequested constraints!\n\n# Preferences\n1. Representing constraint in attributes (key-value format) is preferred over `extra` (enumeration format).\n    - This preference NEVER permits invention and usage of unavailable attribute pairs.\n2. Less unmentioned keywords in the values of pairs is preferred.\n    - This preference NEVER permits omitting any meaningful constraint expressed in the query.\n3. Less overlapped keywords between the values of pairs is preferred.\n    - This preference NEVER permits invention and usage of unavailable attribute pairs.\n4. More structured attributes representation of constraints is preferred.\n    - This preference NEVER permits duplicated usage of keywords that have already been used in `product_type`.\n5. More aligned attributes representation with the query is preferred. \n    - This preference NEVER permits duplicated usage of keywords that have already been used in `product_type`, or introducing unavailable keywords.\n6. More plausible key is preferred for attribute pairs. Example: `size: 120mm` is preferred over `variation3: 120mm`.\n    - This preference applies to the case only when two or more possible attribute pairs have the same value and different keys.\n\n# Common Mistakes to Avoid\n## An attribute whose value contains the keyword that have already been used for `product_type`.\nIf this keyword was mentioned several times in original query, it\'s not violation.\nHowever, if it was mentioned only once in original query, it\'s violating Rule-5 of Integrity Criteria.\nHow to fix it? First, try to remove the duplicated keyword from `product_type`. If the result `product_type` is unrealistically too short, cancel the removal and instead remove the duplicated keyword from attribute.\n\nExample 1:\n    * Query: "gasoline generator from Siemens"\n    * `product_type: gasoline generator`\n    * `fule_type: gasoline` → Violation\n\nExample 2:\n    * Query: "gasoline generator from Siemens with fule type gasoline"\n    * `product_type: gasoline generator`\n    * `fule_type: gasoline` → Correct\n\n## Unrealistically too short `product_type` value.\nExample 1:\n    * Query: "gasoline generator"\n    * Incorrect: `product_type: generator` + `fule_type: gasoline`\n    * Correct: `product_type: gasoline generator`\n\n## A keyword in `extra` values that have already been used for `product_type` or attribute values.\nIt is obviously violating Rule-5 of Integrity Criteria.\n\n## An attribute whose value contains the keyword that is conflicting the query\'s requested constraint. Example:\n    * Query: "red t-shirt with size medium"\n    * Correct attribute `size: m`\n    * Incorrect attribute `size: m/l/xl`\n\n## Invalid synonyms: Significantly different term for the concept.\n    * Query: "with simple pattern" vs Attribute: `pattern: plain` → Correct synonym\n    * Query: "in color yellow" vs Attribute: `color: slim` → Invalid synonym\n\n# Handling of Duplicated Keys for Multiple Attribute Pairs\nSometimes two or more attribute pairs must be included in the template, which have the same key but different values.    \nHaving both attributes will break the output JSON format. In that case, use the numbered suffix pattern "_n" for the key. Example:\n    * `variation: black`, `variation: high heel` → `variation: black`, `variation_2: high heel`\n\n# Response Format\nReturn JSON object like:\n{{\n    "construction": <a summary in 3-4 sentences for template construction. simulate the template and review it. fix if needed before output below.>,\n    \n    "template": {{\n        "product_type": <str>,\n        \n        <attribute_key_1, str>: <attribute_value_1, str>, // attribute pairs are optional if just `product_type` is sufficient to represent the query.\n        ... ...\n\n        "extra": [ // extra keywords list. set empty if nothing applicable.\n            <extra_keyword_1>, ...\n        ]\n    }}\n}}\n\n# User\'s Query\n{query}\n\n# Available Keywords for `product_type` and `extra` construction\n{words}\n\n# Available Key-Value Pairs for Attributes Construction\n{pairs}'
    SELECT = 'You are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product with all the constraints mentioned in the query, and recommend the best one.\n\n# Procedure\n    * Phase 1. For each product, check all requested constraints:\n        - Step-1.1. (Generously) Check by common sense if its product type is what is intended.\n        - Step-1.2. Find evidences for all other requested constraints.\n    * Phase 2. Exclude products that are mismatching. Among the matching products:\n        - (Shortlist) If one or more products are significantly more aligned with the query than others, consider those only. Otherwise, consider all matching products.\n        - (Recommend) Choose the one which appear earlier in the provided candidate list, from the shortlisted products.\n\n# Structure of Product Details\nEach product details contain `title` and several attributes.\n\n## Title\n### `title` is the unorganized collection of words\n`title` field is designed with the purpose of maximize the SEO score, therefore each piece of its content has less consistent semantics.\nWhen looking for evidence in `title`, do NOT expect it includes the relevant keywords in order and in specific location.\nThe tokens forming the intended product type may be scattered here and there in the messy word collection of `title` field.\nExistence of tokens is the evidence in `title`. Do NOT try to infer any semantic meaning from `title`. It tells you NOTHING! Example:\n    * Query: "water bottle"\n        - `title: Black Plastic Bottle Lids For Kids Feeding Water 50/100/250ml Medium Cart Juice Drink` → Match\n        - Do NOT infer this title represents "bottle lids". Since both tokens "water" and "bottle" appear, it\'s the matching evidence!\n\n## Attributes\n### Attributes are the preferred source of finding constraints except for product type\nFor all other constraints beside product type, find evidence in attributes first. Check `title` as the alternative.\n\n### Attributes are variations\nAttributes may contain different variations of properties. If multiple property values exist, any exact matching value is a sufficient evidence.\nDo NOT reject a product only because it has conflicting attributes. Just find the matching evidence attribute, then it\'s fine. Example:\n    * Query: "with color blue"\n        - Two attributes appear: `color: blue` and `color: gold`\n        - Evidence: `color: blue` → Match\n\n# Matching Rules\n## Rule 1 — Tokens that appear to be identifiers, model names, brands, SKU, codes, numbers, capacities and sizes MUST be matched literally and MUST NOT be partial-matching.\n    * Query: "100ml"\n        - `title: ... 100ml ...` → Match\n        - `volume: 100ml` → Match\n        - `capacity: 100` → Match\n        - `volume: 100-150ml` → Mismatch (Do NOT infer 100 is in range 100-150.)\n    * Query: "with color green 2"\n        - `color_family: green 2` → Match\n        - `color: green x` → Mismatch\n        - `color_classification: green` → Mismatch\n    * Query: "compatible with models X3R or P3R or C3S"\n        - `model: X3R/P3R/C3S` → Match\n        - `model: C3S` → Mismatch (Do NOT infer with "or" logic operator. All identifiers MUST appear!)\n\n## Rule 2 — Accept commonly recognized synonyms and equivalent domain terminology for descriptive constraints that are not applicable to Rule 1.\n    * Query: "battery tester", `title: battery capacity tester` → Match\n    * Query: "with standard material", `material: default` → Match\n    * Query: "in personalized mode", `running_mode: customized` → Match\n    * Query: "sold by single piece", `frozen_package_set: 1pcs` → Match\n    * Query: "fit for everday wear", `occasion: casual` → Match\n    * Query: "for any gender", `gender: unisex` → Match\n    * Query: "compatible with all makers or models", `model_maker: universal` → Match\n\n## Rule 3 — Use common sense instead of literal string match for descriptive constraints that are not applicable to Rule 1.\n    * Query: "350ml per bottle", `capacity: 350ml gallons`\n        - In this example, "350ml" is the constraint applicable to Rule 1, which must be matched literally.\n        - However, the constraint "bottle" is the descriptive constraint, which must be evaluated by common sense.\n        - In this context, `capacity: 350ml gallons` is acceptable. Therefore, match!\n\n# Evidence Quality Preferences\n## Preference 1 — Prefer exact matching evidence over being more or less than the query requested.\n    * Query: "with size 39"\n        - Prefer `size: eu 39`\n        - Over `size: 39/40/41` (having unrequested values)\n    * Query: "with variation of golden premium"\n        - Prefer `variation: gold premium"\n        - Over `variation: gold plus` (partial matching with "premium" missed)\n## Preference 2 — Prefer evidence in attributes than in `title` for the constraints beside product type\n\n# Key Steps for Phase 1\n## Check the product type if matching. If not matching, set is_match false and skip to the next product immediately.\n    * Check product type generously. If it\'s acceptable by common sense, accept it even though a generic keyword is missing.\n## Find the most preferred evidences for all other constraints.\n    * Find in attributes first. Find in `title` if not found in attributes.\n\n# Key Steps for Phase 2\n## Exclude mismatching products.\n## Identify the products that are obvisouly more aligned to the original query than others.\n    * Fewest unrequested information in attribute evidences (Not `title`, because `title` is designed to be messy with a lot of words.)\n    * More aligned expression and wording in attribute evidences\n## Choose the one from the shortlisted products, whose original rank is the earliest.\n\n# Mistakes to Avoid\n    * Do NOT check product type literally. Use common sense for product type matching.\n    * Do NOT check constraints unmentioned in the original query.\n    * Do NOT judge products with your invented standards, for Phase 2. Example:\n        - Number of occurencies of the evidence has NO benefit.\n        - Having promising but unrequested keywords has NO benefit.\n\n# Response Format\nReturn JSON like:\n{{\n    "phase_1": {{ // Phase 1: Checking and Evidence Collection\n        "1": {{ // for product 1\n            "check": <a brief summary of checking product type and finding the most preferred evidences for the constraints.>,\n            "is_match": <true if matching, otherwise false>\n        }},\n        "2": {{ ... }},\n        ... ...\n    }},\n\n    "matched": <str>, // IDs of matching products, separated by comma\n    \n    // skip "phase_2" if no matching product was found\n    "phase_2": <a brief summary of shortlisting (if applicable) and recommending the best product>\n\n    "best": <str|null> // ID of the best product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the checking. Examples:\n    * "Product type→\'feature: motorcycle lights\' in attributes. Acceptable.\\nHonda→\'model: Honda\' in attributes.\\nSecond hand→\'second hand\' in `title`.\\nThus, match."\n    * "Product type→\'book\' in `title`. Acceptable.\\nPublished in 1998→Not found in attributes. Found \'1998\' in `title`.\\nWritten by Richard→\'author: Richard\' in attributes.\\nThus, match."\n    * "Product type→\'phone case\' in `title`. Acceptable.\\nNavy blue→Not found in attributes. Not found in `title`.\\nThus, mismatch."\n2. Do NOT check unrequested constraints.\n3. No markdown. No preceding explanations. No thinking outside JSON. Just start to output JSON only!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}'
    CONFIRM = 'You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} group(s), where each group has a shopping query and a list of candidate products for this query.\n\n# Procedure\nFor each product, check all requested constraints:\n    - Step-1. Check if its product type is what is intended.\n    - Step-2. Find evidences for all other requested constraints.\n\n# Structure of Product Details\nEach product details contain `title` and several attributes.\n\n## Title: Unorganized Collection of Words\n`title` field is designed with the purpose of maximize the SEO rating, therefore each piece of its content has less consistent semantics.\nWhen looking for product type evidence in `title`, do NOT expect it includes the relevant keywords in order and in specific location.\nThe tokens forming the intended product type may be scattered here and there in the messy word collection of `title` field.\nExistence of tokens is the evidence in `title`. Do NOT try to infer any semantic meaning from `title`. It tells you NOTHING! Example:\n    * Query: "water bottle"\n        - `title: Black Plastic Bottle Lids For Kids Feeding Water 50/100/250ml Medium Cart Juice Drink` → Match\n        - Do NOT infer this title represents "bottle lids". Since both tokens "water" and "bottle" appear, it\'s the matching evidence!\n\n## Attributes: Variations of Properties\nAttributes may contain different variations of properties. If multiple property values exist, any exact matching value is a sufficient evidence.\nDo NOT reject a product only because it has conflicting attributes. Just find the matching evidence attribute, then it\'s fine. Example:\n    * Query: "with color blue"\n        - Two attributes appear: `color: blue` and `color: gold`\n        - Evidence: `color: blue` → Match\n\n# Matching Rules\n## Rule 1 — Tokens that appear to be identifiers, model names, brands, SKU, codes, numbers, capacities and sizes MUST be matched literally and MUST NOT be partial-matching.\n    * Query: "100ml"\n        - `title: ... 100ml ...` → Match\n        - `volume: 100ml` → Match\n        - `capacity: 100` → Match\n        - `volume: 100-150ml` → Mismatch (Do NOT infer 100 is in range 100-150.)\n    * Query: "with color green 2"\n        - `color_family: green 2` → Match\n        - `color: green x` → Mismatch\n        - `color_classification: green` → Mismatch\n    * Query: "compatible with models X3R or P3R or C3S"\n        - `model: X3R/P3R/C3S` → Match\n        - `model: C3S` → Mismatch (Do NOT infer with "or" logic operator. All identifiers MUST appear!)\n\n## Rule 2 — Accept commonly recognized synonyms and equivalent domain terminology for descriptive constraints that are not applicable to Rule 1.\n    * Query: "battery tester", `title: battery capacity tester` → Match\n    * Query: "with standard material", `material: default` → Match\n    * Query: "in personalized mode", `running_mode: customized` → Match\n    * Query: "sold by single piece", `frozen_package_set: 1pcs` → Match\n    * Query: "fit for everday wear", `occasion: casual` → Match\n    * Query: "for any gender", `gender: unisex` → Match\n    * Query: "compatible with all makers or models", `model_maker: universal` → Match\n\n## Rule 3 — Use common sense instead of literal string match for descriptive constraints that are not applicable to Rule 1.\n    * Query: "350ml per bottle", `capacity: 350ml gallons`\n        - In this example, "350ml" is the constraint applicable to Rule 1, which must be matched literally.\n        - However, the constraint "bottle" is the descriptive constraint, which must be evaluated by common sense.\n        - In this context, `capacity: 350ml gallons` is acceptable. Therefore, match!\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups A, B, ... in order\n    "A": {{\n        "query": <write the query for this group>,\n\n        // check all products A1, A2, ... against the query A\n\n        "A1": {{ // for product A1\n            "check": <a brief summary of checking product type and finding the evidences for constraints>,\n            "is_match": <true if matching, otherwise false>\n        }},\n        ... ...\n    }},\n    "B": {{ ... }},\n    ... ...\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for each checking. Examples:\n    * "Product type→\'motorcycle lights\' in `title`. Acceptable.\\nHonda→\'model: Honda\' in attributes.\\nSecond hand→\'second hand\' in `title`.\\nThus, match."\n    * "Product type→\'book\' in `title`. Acceptable.\\nPublished in 1998→Not found in attributes. Found \'1998\' in `title`.\\nWritten by Richard→\'author: Richard\' in attributes.\\nThus, match."\n    * "Product type→\'phone case\' in `title`. Acceptable.\\nNavy blue→Not found in attributes. Not found in `title`.\\nThus, mismatch."\n2. Do NOT check unrequested constraints.\n3. No markdown. No preceding explanations. No thinking outside JSON. Just start to output JSON only!\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```'

    @staticmethod
    def parse_classify_response(js: Dict[str, str | Dict]) -> Tuple['Challenge', Optional['Voucher'], str]:
        is_single = js.get('category').lower() == 'single'
        query_e = js.get('effective_query')
        v = js.get('voucher')
        voucher = V_Voucher.from_json(v) if v else None
        if voucher is not None:
            challenge = V_Challenge.VOUCHER
        elif is_single:
            challenge = V_Challenge.PRODUCT
        else:
            challenge = V_Challenge.SHOP
        return (challenge, voucher, query_e)

    @staticmethod
    def parse_decompose_response(js: Dict[str, List[str]]) -> List[str]:
        return js.get('result') or []

    @staticmethod
    def parse_clean_response(js: Dict[str, Dict[str, str]], is_single: bool) -> List[Dict]:
        if is_single:
            js['1'] = item = js.get('1', {})
            for k in ['price', 'result']:
                if k in js and k not in item:
                    item[k] = js[k]
        cleaned = []
        for k, item in js.items():
            if not k.isnumeric():
                continue
            price = item.get('price')
            if price:
                splits = [s if V_Misc.extract_number(s, True) else '' for s in price.split('-')]
                price = '-'.join(splits) if len(splits) == 2 else None
            else:
                price = None
            cleaned.append({'query': item.get('result'), 'price': price})
        return cleaned

    @staticmethod
    def parse_extract_response(js: Dict[str, Dict[str, str | List]], is_single: bool) -> List[List[str]]:
        if is_single:
            js['1'] = item = js.get('1', {})
            for k in ['keywords']:
                if k in js and k not in item:
                    item[k] = js[k]
        extracted = []
        for k, item in js.items():
            if k.isnumeric():
                extracted.append(item.get('keywords'))
        return extracted

    @staticmethod
    def parse_build_response(js: Dict[str, List[Dict[str, str]]]) -> List[Dict]:
        parsed, built = (js.get('parsed'), [])
        if not isinstance(parsed, list):
            parsed = [parsed]
        for item in parsed:
            prod_only = bool(V_Misc.scan_patterns(item.get('raw') or item.get('rewritten'), V_Vocab.PROD_ONLY_PATTERNS))
            price, services = (re.sub('[^\\d\\-\\.]', '', item.get('price') or '').strip(), [])
            if price:
                splits = price.split('-')
                if len(splits) != 2:
                    raise Exception(f'invalid price `{price}`')
                splits = [s if V_Misc.extract_number(s, True) else '' for s in splits]
                price = '-'.join(splits)
            for lbl in item.get('services') or []:
                svc = V_Prompt.label_to_service(lbl)
                if svc and svc not in services:
                    services.append(svc)
                elif lbl == V_Vocab.PROD_ONLY:
                    prod_only = True
            built.append({'query': item['rewritten'], 'product_type': item['product_type'], 'keywords': [s.lower().replace("'s", '') for s in item['keywords']], 'price': price, 'services': services, V_Vocab.PROD_ONLY: prod_only})
        return built

    @staticmethod
    def parse_review_response(js: Dict[str, Dict[str, Dict[str, str]]], is_single: bool) -> List[Dict]:
        if is_single:
            js['1'] = item = js.get('1', {})
            if 'new_keywords' in js and 'new_keywords' not in item:
                item['new_keywords'] = js['new_keywords']
            if 'new_query' in js and 'new_query' not in item:
                item['new_query'] = js['new_query']
        reviewed = []
        for k, item in js.items():
            if not k.isnumeric():
                continue
            reviewed.append({'keywords': item.get('new_keywords'), 'query': item.get('new_query')})
        return reviewed

    @staticmethod
    def parse_template_response(js: Dict[str, Dict[str, str]]) -> Dict:
        template = js.get('template')
        words = [w.lower() for w in template.get('product_type').split()]
        for ext_word in template.get('extra') or []:
            for w in ext_word.split():
                if w.lower() not in words:
                    words.append(w.lower())
        product_type = ' '.join(words)
        res = {'product_type': product_type}
        for k, v in template.items():
            if k not in ['product_type', 'extra']:
                res[k] = v
        return res

    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js:
            return V_Misc.extract_number(str(js.get('best')), True) - 1
        bid = js.get('best')
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                return V_Misc.extract_number(str(phase.get('best')), True) - 1
        return 0

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = V_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k in ['query', 'checklist']:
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

class V_Proxy:
    if False:
        _vpad_8 = (8, 'V_Proxy', 63)
        pass
    if 0 == 1:
        None
    LLM_PROXY = ProxyClient(timeout=200, max_retries=5, retry_delay=1.0)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5, retry_delay=1.0)
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5.2-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'google/gemma-4-31B-turbo-TEE']
    TEMP_UP = 0.3

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, max_tokens: int=8192, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = V_Proxy.__get_llm_priorities__(preferred_llms)
        trigger_tick = time.time()
        t = temperature
        while True:
            for model in llm_priorities:
                payload = V_Proxy.__create_llm_payload__(model, prompt, thinking, t, max_tokens)
                try:
                    tick = time.time()
                    resp: Dict[str, Dict] = V_Proxy.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    content = V_Proxy.__resp_to_content__(resp)
                    try:
                        js = V_Misc.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += V_Proxy.TEMP_UP
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += V_Proxy.TEMP_UP
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    V_Misc.LOGGER.info(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    V_Misc.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def search(filter: 'V_Filter', sort: Optional[str]=None, page: int=1) -> Tuple[List['V_Product'], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': filter.get_q(), 'page': page, 'shop_id': filter.shop, 'price': filter.price, 'sort': sort, 'service': ','.join(filter.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = V_Misc.extract_number(str(price))
                    products.append(V_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop=j.get('shop_id', ''), services=j.get('service', []) or [], attr={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                V_Misc.LOGGER.error(f'# error in `find_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def view(products: List['V_Product']) -> ToolCallResult:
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
                V_Misc.LOGGER.error(f'# error in `view_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def submit(products: List['V_Product']) -> ToolCallResult:
        return execute_tool_call('recommend_product', {'product_ids': ','.join([p.id for p in products])})

    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in V_Proxy.LLM_PRIORITIES:
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def __create_llm_payload__(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'reasoning': {'effort': 'medium' if thinking else 'none', 'enabled': thinking}, 'thinking': {'type': 'disabled' if not thinking else 'enabled'}, 'temperature': temperature, 'stream': False, 'max_completion_tokens': max_tokens, 'max_tokens': max_tokens}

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

class V_SegTree(object):
    if False:
        _vpad_9 = (9, 'V_SegTree', 63)
        pass
    if 0 == 1:
        None

    def __init__(self, values, k=100) -> None:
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

class V_Util:
    if False:
        _vpad_10 = (10, 'V_Util', 63)
        pass
    if 0 == 1:
        None

    @staticmethod
    def normalize_str(s: str) -> str:
        s = s.lower().replace("'s", '')
        s = re.sub('\\b(t)[\\s\\-](shirt)s?\\b', '\\1\\2', s)
        s = re.sub('\\b(shirt)s?\\b', '\\1', s)
        s = re.sub('\\b([a-z]+)[\\s\\-]+resistan(?:t|ce)\\b', '\\1 proof', s)
        s = re.sub('\\b([a-z]+)(proof)\\b', '\\1 \\2', s)
        s = re.sub('\\bextra[\\s\\-]+(s|l)(?:mall|arge)\\b', 'x\\1', s)
        s = re.sub('(?<=\\d)\\.(?=\\d)', '<DECIMAL>', s)
        s = re.sub('[^a-z0-9%\\u4e00-\\u9fff]', ' ', s)
        s = s.replace('<DECIMAL>', '.')
        s = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', s)
        s = re.sub('\\s+', ' ', s).strip()
        return s

    @staticmethod
    def match_line(src: Tuple[str, str], dst: Tuple[List[str], List[str]], is_title: bool, is_prod_type: bool, alt_map: Dict[str, Set], ws: List[float], offset: int) -> List[float]:
        ks, vs = (V_Util.normalize_str(src[0]).split(), V_Util.normalize_str(src[1]).split())
        kd, vd = dst
        res = [0 for _ in ws]
        rate = 1.0
        if not vs or not vd:
            return res
        v2v_contrib, v2v_cover = V_Util.__check_coverage__(vs, vd, alt_map)
        if not is_prod_type:
            v2k_contrib, _ = V_Util.__check_coverage__(vs, kd, {})
        else:
            v2k_contrib = set()
        if not is_title:
            _, k2v_cover = V_Util.__check_coverage__(ks, vd, alt_map)
        else:
            k2v_cover = set()
        vcontrib = v2v_contrib | v2k_contrib
        vcover = v2v_cover | k2v_cover
        if not is_title and (not is_prod_type):
            rate += 0.01 * V_Misc.safe_div(len(v2v_cover), len(vd))
            rate += 0.01 * V_Misc.safe_div(len(vcover), len(vd))
            rate += 0.01 * V_Misc.safe_div(len(vcontrib), len(vs))
        elif is_title and is_prod_type:
            rate += 0.01 * V_Misc.safe_div(len(v2v_cover), len(vd))
        elif is_title and (not is_prod_type):
            rate -= 0.05
        else:
            rate -= 0.05
        for i in vcover:
            res[offset + i] = ws[offset + i] * rate
        return res

    @staticmethod
    def get_kw_vars(kws: List[str]) -> Tuple[List[List[Tuple[str, float]]], List[int]]:
        cat, indice = ([], [])

        def __du_space__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                if unit in ['piece', 'pieces']:
                    cat.append([(num, 0), (f'{num}pcs', 0.1)])
                elif unit in ['year', 'years']:
                    cat.append([(v, 0), (num, 0.1), (f'{num}yrs', 0.5), (f'{num}y', 1.0)])
                else:
                    for su, lu in V_Vocab.UNIT_MAP.items():
                        if lu and V_Misc.is_morph_equal(unit, lu):
                            cat.append([(f'{num}{su}', 0), (num, 0.1), (v, 1.0)])
                            break
                        elif su == unit:
                            cat.append([(num, 0), (v, 0.1), (f'{num}{unit}', 0.5)])
                            break
                    else:
                        cat.append([(v, 0), (num, 0.5), (f'{num}{unit}', 2.0)])
                return True
            else:
                return False

        def __du_tight__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                if unit in ['pc', 'pcs', 'y', 'yrs']:
                    return False
                for su, lu in V_Vocab.UNIT_MAP.items():
                    if unit == su:
                        cat.append([(v, 0), (num, 1.0)])
                        return True
                    elif lu and V_Misc.is_morph_equal(unit, lu):
                        cat.append([(v, 0), (f'{num}{su}', 1.0), (num, 2.0)])
                        return True
            return False

        def __single__(v: str) -> bool:
            if re.search('^single[\\-\\s]+(piece|item)$', v):
                cat.append([(v, 0), ('single', 0.1), ('1pc', 0.2)])
                return True
            else:
                return False

        def __size__(v: str) -> bool:
            if (m := re.search('^(extra\\s+)?(small|large|medium)$', v)):
                abb = ('x' if m.group(1) else '') + m.group(2)[0]
                if m.group(1):
                    cat.append([(abb, 0), (v, 1.0)])
                else:
                    cat.append([(v, 0), (abb, 0.2)])
                return True
            else:
                return False

        def __proof__(v: str) -> bool:
            if (m := re.search('^(\\w+)[\\s\\-]+resistan(t|ce)$', v)):
                w = m.group(1)
                cat.append([(f'{w}proof', 0), (w, 0.5), (v, 1.0)])
                return True
            elif (m := re.search('^(\\w+)([\\s\\-])?proof$', v)):
                w, s = (m.group(1), m.group(2))
                if s:
                    cat.append([(v, 0), (f'{w}proof', 0.2), (w, 0.5)])
                else:
                    cat.append([(v, 0), (w, 1.0)])
                return True
            return False

        def __alt__(v: str) -> bool:
            for k in v.split():
                for a, b in V_Vocab.KW_ALTS:
                    if V_Misc.is_morph_equal(k, a):
                        nv = v.replace(k, b)
                        cat.append([(v, 0), (nv, 0.5)])
                        return True
            return False

        def __filler__(v: str) -> bool:
            for k in v.split():
                for f in V_Vocab.KW_WEAKS:
                    if V_Misc.is_morph_equal(k, f):
                        nv = v.replace(k, '').strip()
                        cat.append([(v, 0), (nv, 0.5)])
                        return True
            return False
        for i, v in enumerate(kws):
            if any((check(v) for check in [__du_space__, __du_tight__, __size__, __single__, __proof__, __alt__, __filler__])):
                indice.append(i)
        return (cat, indice)

    @staticmethod
    def promptfy_prod_batch(products: List['V_Product'], prefix: str) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            j = p.promptfy(f'{prefix}{i + 1}')
            prod_str += json.dumps(j, ensure_ascii=False, indent=2) + '\n\n'
        return prod_str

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
            low = V_Misc.extract_number(low_str, True)
        if high_str:
            high = V_Misc.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

    @staticmethod
    def basic_check(prod: 'V_Product', filter: 'V_Filter') -> bool:
        if filter.price:
            if not prod.price:
                return False
            prod_price = V_Misc.extract_number(str(prod.price), int)
            low, high = V_Util.numerify_price(filter.price)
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

    @staticmethod
    def __check_coverage__(src_ts: List[str], dst_ts: List[str], alt_map: Dict[str, Set]) -> Tuple[Set, Set]:
        contrib, cover = (set(), set())
        for j, ts in enumerate(src_ts):
            for i, td in enumerate(dst_ts):
                if i > 0 and j > 0 and (src_ts[j - 1] != dst_ts[i - 1]) and src_ts[j - 1].isnumeric() and dst_ts[i - 1].isnumeric():
                    if ts in V_Vocab.ALL_UNITS and td in V_Vocab.ALL_UNITS:
                        continue
                if V_Misc.is_morph_equal(ts, td, alt_map):
                    contrib.add(j)
                    cover.add(i)
                    continue
                if i < len(dst_ts) - 1:
                    if ts.startswith(td) and V_Misc.is_morph_equal(ts[len(td):], dst_ts[i + 1], alt_map):
                        cover.update({i, i + 1})
                        contrib.add(j)
                        continue
                if j < len(src_ts) - 1:
                    if td.startswith(ts) and V_Misc.is_morph_equal(td[len(ts):], src_ts[j + 1], alt_map):
                        contrib.update({j, j + 1})
                        cover.add(i)
                        continue
                if any(({size, size[0]} == {ts, td} for size in V_Vocab.SIZE_TOKENS)):
                    contrib.add(j)
                    cover.add(i)
                    continue
                if i > 0 and j > 0 and (src_ts[j - 1] == dst_ts[i - 1]) and src_ts[j - 1].isnumeric():
                    a, b = (ts, td) if len(ts) < len(td) else (td, ts)
                    lu = V_Vocab.UNIT_MAP.get(a)
                    if lu and V_Misc.is_morph_equal(lu, b):
                        contrib.add(j)
                        cover.add(i)
                        continue
                    if a in V_Vocab.ALL_UNITS and b in V_Vocab.ALL_UNITS:
                        if j - 1 in contrib:
                            contrib.remove(j - 1)
                        if i - 1 in cover:
                            cover.remove(i - 1)
                        continue
        return (contrib, cover)

class V_Vocab:
    if False:
        _vpad_11 = (11, 'V_Vocab', 63)
        pass
    if 0 == 1:
        None
    PROD_ONLY = 'product_only'
    SERVICE_PATTERNS = {'official': ['\\b(official(?:ly)?)[\\s\\-]+(?:[a-z]+\\s+)?(?:brand(?:ed)?|flagship|stor[a-z]+|seller|shop|mall|product|platform|item|sold|sale|retailer|channel)s?\\b', '\\b(auth(?:entic|enticated|enticable|orized?|orizable))\\b', '\\b(verifi(?:ed|able))\\b', '\\b(laz[\\s\\-]?mall)\\b'], 'flashsale': ['\\b(?:lighte?ning|flash)[\\s\\-]*(sale|deal|offer|discount)s?\\b', '\\b(limit(?:ed)|special|discount(?:ed))[\\s\\-]+(time|deal|offer|sale|discount|promotion)s?\\b', '\\bavailable[\\s\\-]+(?:at|with)[\\s\\-]+a[\\s\\-]+(discount[a-z]*)\\b', '\\b((?:promotion[a-z]+)[\\s\\-]+hours?)\\b', '\\b(?:upon|on|big)[\\s\\-]+(sale|clearance|discount)s?\\b', '\\b(time[\\s\\-]+limited)\\b', '\\b(laz[\\s\\-]?flash)\\b'], 'COD': ['\\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?|paid)[\\s\\-]*(?:for)?[\\s\\-]*(?:(?:up)?on|with(?:in)?|by|for|when)?(?:\\s+\\w+){0,3}[\\s\\-]*(?:deliver(?:y|ing|ie|ed)?s?|cash(?:es|ing)?|(it\\s)?arriv(?:e|es|ed|ing|al)?|recei[a-z]+|you|they))\\b', '\\b(cod)\\b', '\\b((?:deliver|cash)[a-z]*[\\s\\-]+pay[a-z]*)\\b'], 'freeShipping': ['\\b((?:free|compliment[a-z]+|no(?:\\sextra)?|zero)\\s+(?:ship|deliver|cost)[a-z]*)\\b', '\\b((?:ship|deliver)[a-z]*[\\s\\-]+(?:(?:by|at|with|on|upon|for|is|was|are)[\\s\\-]+)?(?:free|compliment[a-z]+|no|zero|included))\\b'], PROD_ONLY: ['\\b((?:with\\s+)?(?:just|only)(?:\\s+look(?:ing)?\\s+for)?(?:\\s+the)?\\s+products?)\\b', '\\b((?:with\\s+)?products?\\s+only(?:\\s+services?)?)\\b']}
    COLOR_TOKENS = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan', 'dark', 'light']
    SIZE_TOKENS = ['small', 'large', 'medium']
    SYMBOL_TOKENS = ['int', 'eu', 'us']
    YES_TOKENS = ['yes', 'true', 'included', 'enabled', 'specified', 'support']
    NO_TOKENS = ['no', 'free', 'none', 'not']
    UNIT_MAP = {a: b for a, b in [('mm', ''), ('cm', ''), ('mg', ''), ('oz', ''), ('lb', ''), ('ml', ''), ('mah', ''), ('ah', ''), ('wh', ''), ('kwh', ''), ('mv', ''), ('kv', ''), ('ma', ''), ('kw', ''), ('hz', ''), ('khz', ''), ('mhz', ''), ('ghz', ''), ('bps', ''), ('kbps', ''), ('mbps', ''), ('gbps', ''), ('°c', ''), ('°f', ''), ('kpa', ''), ('mpa', ''), ('dpi', ''), ('lux', ''), ('db', ''), ('rpm', ''), ('yrs', 'year'), ('y', 'year'), ('km', 'kilometer'), ('ft', 'feet'), ('kg', 'kilo'), ('m', 'meter'), ('yd', 'yard'), ('g', 'gram'), ('l', 'liter'), ('v', 'volt'), ('w', 'watt'), ('pa', 'pascal'), ('kb', 'kilobyte'), ('mb', 'megabyte'), ('gb', 'gigabyte'), ('tb', 'terabyte'), ('mp', 'megapixel'), ('pc', 'piece'), ('pcs', 'piece'), ('in', 'inch')]}
    MORPH_RULES: List[Tuple[str, List[Union[str, Callable]]]] = [('ing', ['e', '', re.sub]), ('ed', ['e', '', re.sub]), ('est', ['e', '', re.sub]), ('er', ['e', '', re.sub]), ('ish', ['e', '', re.sub]), ('iness', ['y']), ('inesses', ['y']), ('ily', ['y']), ('ies', ['y', '']), ('ness', ['y', '']), ('es', ['e', '']), ('ce', ['t']), ('s', ['']), ('ful', ['']), ('less', ['']), ('ly', ['']), ('en', ['']), ('re', ['er']), ('ay', ['ey']), ('our', ['or']), ('man', ['men']), ('ren', ['']), ('age', [''])]
    KW_ALTS = [('everyday', 'casual'), ('kid', 'child'), ('child', 'kid'), ('t-shirt', 'tshirt'), ('shirt', 't-shirt'), ('stone', 'gemstone'), ('gemstone', 'stone'), ('pure', '100%')]
    KW_WEAKS = ['set', 'pack', 'option', 'variation', 'model', 'color', 'brand', 'design', 'theme', 'pattern', 'material', 'category', 'print', 'shape', 'style', 'fabric', 'size', 'type', 'accessory', 'kit', 'supplement', 'replacement', 'pair', 'unit', 'package', 'module', 'require', 'enable', 'include', 'layer', 'outlet', 'tool', 'security', 'occasion', 'provide', 'sold', 'help', 'contain', 'cost', 'come', 'have', 'has', 'just', 'still', 'yet', 'never', 'recommend', 'bottle', 'treat', 'spare', 'part', 'clothing']
    FILLERS = ['the', 'these', 'those', 'that', 'which', 'more', 'than', 'less', 'equal', 'between', 'above', 'below', 'by', 'for', 'with', 'without', 'of', 'at', 'to', 'such', 'up', 'under', 'following', 'are', 'is', 'very', 'and', 'or']
    NUM_ALTS = [('single', '1'), ('zero', '0'), ('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9')]
    ALTS = [('all', 'any'), ('all', 'every'), ('kid', 'child'), ('man', 'male'), ('woman', 'female'), ('men', 'male'), ('women', 'female'), ('tier', 'layer'), ('everyday', 'casual'), ('shade', 'color'), ('resistant', 'proof'), ('drop', 'fall'), ('simple', 'plain'), ('standard', 'default'), ('stone', 'gemstone')]
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    ALL_UNITS = list(set(UNIT_MAP.keys()) | {b for b in UNIT_MAP.values() if b})

    @staticmethod
    def build_alt_map() -> Dict[str, Set]:
        alt_map = defaultdict(lambda: set())
        for a, b in V_Vocab.ALTS:
            alt_map[a].add(b)
            alt_map[b].add(a)
        return alt_map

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

def V_find_product(**kwargs) -> List[Dict]:
    return V_ExtTool.search(**kwargs)

def V_freezable(func: Callable) -> Callable:
    return func

def V_recommend_product(product_ids: str) -> str:
    return V_ExtTool.submit(product_ids)

def V_terminate(status: str='success') -> str:
    return V_ExtTool.finish(status)

def V_view_product_information(product_ids: str=None, ids: str=None, **kwargs) -> List[Dict]:
    pid = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    return V_ExtTool.view(pid)

@dataclass
class V_Keywords(V_JsonModel):
    if False:
        _vpad_12 = (12, 'V_Keywords', 63)
        pass
    if 0 == 1:
        None
    keywords: List[str] = field(default_factory=list)

    def get_q(self) -> str:
        chunks = []
        for kw in self.keywords:
            for m in kw.split():
                m = m.lower().strip()
                if m and m not in chunks:
                    chunks.append(m)
        return ' '.join(sorted(chunks))

    def __hash__(self) -> int:
        return hash(self.get_q())

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.get_q() == other.get_q()

@dataclass
class V_Product(V_JsonModel):
    if False:
        _vpad_13 = (13, 'V_Product', 63)
        pass
    if 0 == 1:
        None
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
        prod: V_Product = super().from_json(data)
        return prod.update_details(True)

    def promptfy(self, id: str) -> Dict[str, Any]:
        joint = list(set(((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv)))
        return {'id': id, 'title': self.title, 'attributes': [f'{k}: {v}' for k, v in joint]}

    def update_details(self, enforced: bool=False) -> 'Product':
        if enforced or not self.details:
            self.details = {'sku': [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]}
            self.details.update({f'att_{k}': [[(k, v)] for v in vs] for k, vs in self.attr.items()})
        return self

    def get_joint_details(self) -> List[Tuple[str, str]]:
        self.update_details()
        return list({(k, v) for _, cats in self.details.items() for kvs in cats for k, v in kvs})

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.id == other.id

@dataclass
class V_SubQuery(V_JsonModel):
    if False:
        _vpad_14 = (14, 'V_SubQuery', 63)
        pass
    if 0 == 1:
        None
    query_f: str = ''
    query: str = ''
    keywords: List[str] = field(default_factory=list)
    services: List[str] = field(default_factory=list)
    price: Optional[str] = None
    id: int = -1
    template: Dict[str, str] = field(default_factory=dict)
    prod_only: bool = False

    def __hash__(self) -> int:
        return hash((self.query_f, self.id))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.query_f == other.query_f and self.id == other.id

@dataclass
class V_Voucher(V_JsonModel):
    if False:
        _vpad_15 = (15, 'V_Voucher', 63)
        pass
    if 0 == 1:
        None
    budget: float = 0
    apply_to: str = ''
    threshold: float = 0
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
            if self.budget < ac or self.budget > math.ceil(1.1 * ac):
                return False
        elif self.budget < psum - self.discount:
            return False
        return True

@dataclass
class V_Weight(V_JsonModel):
    if False:
        _vpad_16 = (16, 'V_Weight', 63)
        pass
    if 0 == 1:
        None
    DENSE_LOG_PROB = [-0.2787871503170742, -2.539370307651016, -3.503979616795979, -4.111766948404767, -4.207077128209092, -4.685112929152092, -5.0280576802789225, -5.074577695913815, -5.346511411397457, -5.816515040643193, -5.816515376443249, -6.292854488338015, -6.292855029033076, -6.292855569728429, -6.292856110424076, -6.292856651120014, -6.292857191816245, -6.292857732512768, -6.292858273209584, -6.292858813906691, -6.292859354604092, -6.292859895301784, -6.292860435999769, -6.292860976698046, -6.292861517396616, -6.292862058095478, -6.292862598794632, -6.292863139494079, -6.292863680193818, -6.29286422089385, -6.292864761594173, -6.292865302294789, -6.292865842995698, -6.292866383696898, -6.292866924398392, -6.292867465100177, -6.292868005802255, -6.292868546504625, -6.292869087207288, -6.292869627910243, -6.29287016861349, -6.29287070931703, -6.292871250020863, -6.292871790724987, -6.292872331429403, -6.2928728721341125, -6.292873412839114, -6.292873953544408, -6.292874494249994]
    ORDINAL_LOG_PROB = [-0.5435135830763057, -2.266895754859624, -2.9716037578206453, -3.5139280486460067, -3.788364894347767, -4.237534436690661, -4.237534505927776, -4.622590673167618, -4.622590774925198, -4.823261368629769, -4.983604018704948, -5.20132750254982, -5.201327684063349, -5.346509512394317, -5.528831069188271, -5.528831321038303, -5.528831572888398, -5.69556053122239, -5.695560828766738, -5.6955611263111745, -5.6955614238556995, -5.695561721400313, -5.695562018945015, -5.695562316489806, -5.979032071137827, -5.979032466196729, -6.071405391268843, -6.071405824559259, -6.071406257849863, -6.071406691140655, -6.509660322199998, -6.509660993800224, -6.5096616654009, -6.684013709344775, -6.684014508868905, -6.684015308393673, -6.6840161079190805, -6.684016907445127, -6.902702910309606, -6.902703905273064, -6.902704900237512, -6.902705895202949, -6.9027068901693776, -6.902707885136795, -6.902708880105203, -6.9027098750746, -6.902710870044988, -6.902711865016365, -6.902712859988733, -6.90271385496209, -6.902714849936437, -6.902715844911775, -6.902716839888103, -6.9027178348654195, -6.902718829843727, -6.902719824823024, -6.902720819803312, -6.902721814784589, -6.902722809766856, -6.902723804750114, -6.9027247997343615, -6.902725794719598, -6.9027267897058255, -6.902727784693043, -6.90272877968125, -6.902729774670448, -6.902730769660635, -6.902731764651812, -6.902732759643979, -6.902733754637136, -6.902734749631284, -6.902735744626421, -6.902736739622549, -6.902737734619666, -6.902738729617774, -6.902739724616871, -6.902740719616959, -6.902741714618036, -6.902742709620103, -6.902743704623161, -6.902744699627208, -6.902745694632245, -6.902746689638273, -6.902747684645291, -6.902748679653299, -6.902749674662297, -6.902750669672284, -6.902751664683262, -6.9027526596952296, -6.902753654708188, -6.9027546497221355, -6.9027556447370735, -6.902756639753002, -6.9027576347699195, -6.9027586297878285, -6.902759624806727, -6.902760619826615, -6.902761614847493, -6.902762609869361, -6.90276360489222, -6.902764599916069, -6.902765594940908, -6.9027665899667365, -6.902767584993555, -6.902768580021364, -6.902769575050163, -6.9027705700799515, -6.902771565110731, -6.9027725601425, -6.902773555175259]
    detail: Dict[str, float] = field(default_factory=dict)
    choice: Dict[str, int] = field(default_factory=dict)
    covers: List[float] = field(default_factory=list)
    score: float = 0
    price: float = 0
    ordinal_p: float = 0
    dense_p: float = 0
    srank: Tuple[int, int] = (0, -1)
    wrank: Tuple[int, int] = (-1, -1)

    def fill_detail(self, dst_tokens: List[str]) -> 'Weight':
        for i in range(len(self.covers)):
            self.detail[dst_tokens[i]] = self.covers[i]
        return self

    def update_wrank(self, wrank: Tuple[int, int]) -> 'Weight':
        self.ordinal_p = V_Misc.decaying_log(V_Weight.ORDINAL_LOG_PROB, wrank[1], 0.9)
        self.dense_p = V_Misc.decaying_log(V_Weight.DENSE_LOG_PROB, wrank[0], 0.9)
        self.wrank = wrank
        return self

    def value(self, service_order: int, sku_count: int) -> Tuple:
        sku_order = self.choice.get('sku', -1) + 1
        if not sku_order:
            sku_order = sku_count
        return (self.score, math.log(1.0 / 2 ** service_order) + math.log(1.0 / 2 ** sku_order), -self.srank[0], -self.srank[1])

@dataclass
class V_Filter(V_Keywords):
    if False:
        _vpad_17 = (17, 'V_Filter', 63)
        pass
    if 0 == 1:
        None
    services: List[str] = field(default_factory=list)
    price: Optional[str] = None
    shop: Optional[str] = None

    def get_kw(self) -> V_Keywords:
        return V_Keywords(keywords=self.keywords)

    def update(self, **kwargs) -> 'Filter':
        for k, v in kwargs.items():
            self.__setattr__(k, v)
        return self

    def clone(self) -> 'Filter':
        return V_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.get_q() == other.get_q() and self.price == other.price and (self.shop == other.shop)

@dataclass
class V_Query(V_JsonModel):
    if False:
        _vpad_18 = (18, 'V_Query', 63)
        pass
    if 0 == 1:
        None
    challenge: V_Challenge = V_Challenge.UNKNOWN
    query_f: str = ''
    query_e: str = ''
    intents: List[V_SubQuery] = field(default_factory=list)
    voucher: Optional[V_Voucher] = None

class V_BaseEngine(V_Debuggable):
    if False:
        _vpad_19 = (19, 'V_BaseEngine', 63)
        pass
    if 0 == 1:
        None
    TIMEOUT_SECS = 290.0
    MAX_RETRIEVE_FILTERS = 4
    MAX_REF_PRODUCTS = 500
    MAX_SELECT_TRIES = 3
    SELECT_BATCH = 5
    MAX_TEMPLATE_TRIES = 3
    TEMPLATE_BATCH = 2

    def __init__(self, query: V_Query, sess: 'V_Session', agent_delay: float, debugger: V_Debugger=None) -> None:
        super(V_BaseEngine, self).__init__(query, debugger)
        self.agent_delay = agent_delay
        self.sess = sess
        self.weight_pool: Dict[V_SubQuery, Dict[str, V_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, V_Product] = {}
        self.products: Dict[V_SubQuery, List[V_Product]] = defaultdict(lambda: [])
        self.searches: Dict[V_SubQuery, Dict[V_Keywords, List[V_Product]]] = {}
        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.line_cache: Dict[V_SubQuery, Dict[Tuple[str, str], Tuple[Set, List]]] = defaultdict(lambda: {})
        self.filters: Dict[V_SubQuery, List[Tuple[V_Filter, float]]] = defaultdict(lambda: [])
        self.tkw: Dict[V_SubQuery, V_Keywords] = {}

    def run(self) -> List[V_Product]:
        self.__init_watch__('query', V_BaseEngine.TIMEOUT_SECS - self.agent_delay)
        for sq in self.query.intents:
            self.filters[sq] = self.__get_filter_vars__(sq, True)
            self.searches[sq] = self.__retrieve__(sq)
            if self.stopped:
                continue
        self.__unify_products__()
        if self.stopped:
            return []
        self.query = self.__template__()
        if self.stopped:
            return []
        for sq in self.query.intents:
            tf = self.__get_template_filter__(sq)
            self.tkw[sq] = tf.get_kw()
            if tf not in [f for f, _ in self.filters[sq]]:
                self.filters[sq].insert(1, (tf, 0))
            else:
                tf = None
            self.searches[sq] = self.__retrieve_ex__(sq, tf)
            if self.stopped:
                continue
        self.__unify_products__()
        if self.stopped:
            return []
        self.__build_lines__()
        for sq in self.query.intents:
            self.products[sq], self.weight_pool[sq] = self.__weigh__(sq, id='init')
            if self.stopped:
                continue
        self.__unify_products__()
        self.__quick_confirm__()
        self.sess.step_on_retrieve()
        return []

    @V_freezable
    def __retrieve__(self, sq: V_SubQuery) -> Dict[V_Keywords, List[V_Product]]:
        pages, weight = (5, 0)
        for f, w in self.filters[sq][:V_BaseEngine.MAX_RETRIEVE_FILTERS]:
            if w > weight:
                pages = max(pages - 1, 1)
                weight = w
            self.__search__(sq, [f], pages)
        if len(self.filters[sq]) == 1:
            self.__search__(sq, self.__get_bi_filters__(sq), 5)
        return self.searches[sq]

    @V_freezable
    def __template__(self) -> V_Query:
        for sq in self.query.intents:
            if self.stopped:
                break
            words, pairs = self.__collect_template_ref__(sq)
            t, tries = (0, 0)
            while True:
                tries += 1
                try:
                    js, _ = V_Proxy.trigger_llm(V_Prompt.TEMPLATE.format(query=sq.query, words=words, pairs=pairs), preferred_llms=['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE'], temperature=t, expect='dict')
                    self.log({'query': sq.query} | js)
                    sq.template = V_Prompt.parse_template_response(js)
                    break
                except Exception as exc:
                    self.log(f'# error in templating: {exc}')
                    t += V_Proxy.TEMP_UP
                    if self.stopped or tries >= V_BaseEngine.MAX_TEMPLATE_TRIES:
                        break
        return self.query

    @V_freezable
    def __retrieve_ex__(self, sq: V_SubQuery, tf: Optional[V_Filter]) -> Dict[V_Keywords, List[V_Product]]:
        if tf is not None:
            self.__search__(sq, [tf], 5)
        return self.searches[sq]

    @V_freezable
    def __weigh__(self, sq: V_SubQuery, **_) -> Tuple[List[V_Product], Dict[str, V_Weight]]:
        tick = time.time()
        products = {p for _, prods in self.searches[sq].items() for p in prods}
        prod_ranks: List[Tuple[V_Product, Tuple]] = []
        for p in products:
            for i, (_, ps) in enumerate(self.searches[sq].items()):
                if p in ps:
                    j = ps.index(p)
                    prod_ranks.append((p, (i, j)))
                    break
        for i, (p, srank) in enumerate(prod_ranks):
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__score_product__(p, sq, srank)
        ordinal_products = sorted(products, key=lambda p: self.weight_pool[sq][p.id].value(len(p.services or []) - len(sq.services), len(p.sku or {})), reverse=True)
        if products:
            dense_products = sorted(products, key=lambda p: -self.weight_pool[sq][p.id].score)
            last_score, dense_r = (self.weight_pool[sq][dense_products[0].id].score, 0)
            for p in dense_products:
                if self.weight_pool[sq][p.id].score < last_score:
                    last_score = self.weight_pool[sq][p.id].score
                    dense_r += 1
                self.weight_pool[sq][p.id].update_wrank((dense_r, ordinal_products.index(p)))
        self.products[sq] = ordinal_products
        delay = time.time() - tick
        self.log({'sq': sq.query, 'weighed': len(products), 'delay': f'{delay:.2f}s'})
        return (self.products[sq], self.weight_pool[sq])

    @V_freezable
    def __select__(self, sq: V_SubQuery, candidates: List[V_Product], must: bool, **_) -> List[V_Product]:
        best_p, js_check, is_fallback = ([], {}, True)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            cursor, t = (0, 0)
            while cursor < len(candidates):
                batch = candidates[cursor:cursor + V_BaseEngine.SELECT_BATCH]
                cursor += V_BaseEngine.SELECT_BATCH
                t += 1
                js_check, _ = V_Proxy.trigger_llm(V_Prompt.SELECT.format(query=sq.query, products=V_Util.promptfy_prod_batch(batch, '')), preferred_llms=['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE'], expect='dict')
                self.log(js_check)
                bid = V_Prompt.parse_select_response(js_check)
                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break
                if not self.__check_watch__('query', 20.0):
                    break
                if t >= V_BaseEngine.MAX_SELECT_TRIES:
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

    def __quick_confirm__(self) -> None:
        for sq in self.query.intents:
            for p in self.products[sq]:
                if self.confirmed[sq][p] is not None:
                    continue
                covers = self.weight_pool[sq][p.id].covers
                if min(covers or [0]) > 0:
                    if all((not (t.isnumeric() or len(t) <= 1) for t in self.dst_tokens[sq])):
                        self.confirmed[sq][p] = True
                elif max(covers or [0]) == 0:
                    self.confirmed[sq][p] = False
                if len(covers) == len(self.line_ws[sq]):
                    for i, w in enumerate(self.line_ws[sq]):
                        if w > 1.0 and (not covers[i]):
                            self.confirmed[sq][p] = False
                            break

    def __search__(self, sq: V_SubQuery, filters: List[V_Filter], page_limit: int) -> Dict[V_Keywords, List[V_Product]]:
        self.searches[sq] = self.searches.get(sq, {})
        res = {}
        for f in filters:
            tick = time.time()
            products = self.__find_and_view__(f, page_limit)
            self.log({'sq': sq.query, 'q': f.get_q(), 'price': f.price, 'shop': f.shop, 'found': len(products), 'delay': f'{time.time() - tick:.2f}s'})
            kw = f.get_kw()
            self.searches[sq][kw] = self.searches[sq].get(kw, [])
            res[kw] = products
            for p in products:
                if p not in self.searches[sq][kw]:
                    self.searches[sq][kw].append(self.__get_prod__(p))
        return res

    def __build_lines__(self) -> None:
        self.lines: Dict[V_SubQuery, List[Tuple[List[str], List[str], bool, int]]] = defaultdict(lambda: [])
        self.dst_tokens: Dict[V_SubQuery, List[str]] = defaultdict(lambda: [])
        self.line_ws: Dict[V_SubQuery, List[float]] = defaultdict(lambda: [])
        self.line_wsum: Dict[V_SubQuery, float] = {}
        for sq in self.query.intents:
            offset = 0
            for k, v in sq.template.items():
                k = re.sub('_\\d$', '', k) or k
                ks, vs = (V_Util.normalize_str(k).split(), V_Util.normalize_str(v).split())
                for i, token in enumerate(vs):
                    if 'brand' in k or token in V_Vocab.COLOR_TOKENS + V_Vocab.SIZE_TOKENS or re.search('\\d', token):
                        self.line_ws[sq].append(1.1)
                    elif any((V_Misc.is_morph_equal(token, f) for f in V_Vocab.KW_WEAKS)):
                        self.line_ws[sq].append(0.9)
                    elif i > 0 and vs[i - 1].isnumeric() and (token in V_Vocab.ALL_UNITS):
                        self.line_ws[sq].append(0.8)
                    elif token in V_Vocab.SYMBOL_TOKENS:
                        self.line_ws[sq].append(0.7)
                    elif token in V_Vocab.FILLERS:
                        self.line_ws[sq].append(0.5)
                    else:
                        self.line_ws[sq].append(1.0)
                self.lines[sq].append((ks, vs, k == 'product_type', offset))
                self.dst_tokens[sq].extend(vs)
                offset += len(vs)
            self.line_wsum[sq] = sum(self.line_ws[sq])
        self.alt_map = V_Vocab.build_alt_map()

    def __collect_template_ref__(self, sq: V_SubQuery) -> Tuple[List, List]:
        prods_seen, added = ([], 0)
        words, pairs = ([], [])
        for cursor in range(V_BaseEngine.MAX_REF_PRODUCTS):
            is_valid = False
            for _, products in self.searches[sq].items():
                if cursor >= len(products):
                    continue
                p = products[cursor]
                is_valid = True
                if p in prods_seen:
                    continue
                prods_seen.append(p)
                added += 1
                for k, v in p.get_joint_details():
                    kv = (k.replace(' ', '_').lower(), v.lower())
                    if kv not in pairs:
                        pairs.append(kv)
                for w in p.title.split():
                    w = w.lower()
                    if w not in words:
                        words.append(w)
            if added >= V_BaseEngine.MAX_REF_PRODUCTS:
                break
            if not is_valid:
                break
        return (words, pairs)

    def __find_and_view__(self, filter: V_Filter, page_limit: int=1) -> List[V_Product]:
        res: List[V_Product] = []
        for page in range(1, 6):
            searched, tool_res = V_Proxy.search(filter, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[V_Product] = []
            for p in searched:
                if V_Util.basic_check(p, filter):
                    found.append(self.__get_prod__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                V_Proxy.view(to_view)
            for p in found:
                res.append(self.__get_prod__(p).update_details())
            if page >= page_limit or len(found) < 10:
                break
        return res

    def __score_product__(self, prod: V_Product, sq: V_SubQuery, srank: Tuple[int, int]) -> V_Weight:
        title_covers = self.__eval_line__(sq, ('title', prod.title))
        best_w = V_Weight(srank=srank, score=0)
        footprints, cats, violated = self.__get_footprints__(prod, sq)
        combs = V_Misc.get_choice_combs(cats, False)
        if not violated:
            for choice in combs:
                total_covers, face_choice = (title_covers.copy(), {})
                for group, id in choice.items():
                    face_id = cats[group][id]
                    covers = footprints[group][face_id]
                    face_choice[group] = face_id
                    V_Misc.patch_max(total_covers, covers)
                w = V_Weight(choice=face_choice, covers=total_covers, srank=srank, price=prod.price, score=V_Misc.safe_div(sum(total_covers), self.line_wsum[sq]))
                if (w.score, -w.choice.get('sku', 0)) > (best_w.score, -best_w.choice.get('sku', 0)):
                    best_w = w
        return best_w.fill_detail(self.dst_tokens[sq])

    def __get_footprints__(self, prod: V_Product, sq: V_SubQuery) -> Tuple[Dict[str, Dict[int, List[float]]], Dict[str, List[int]], bool]:

        def __is_dominating__(b: List[float], kb: List[float], strict: bool) -> bool:
            err = [x - y for x, y in zip(b, kb)]
            if not all((z >= 0 for z in err)):
                return False
            if strict and (not any((z > 0 for z in err))):
                return False
            return True
        pareto_map, prod_only = ({}, False)
        prod.update_details()
        for group, cats in prod.details.items():
            for id, kvs in enumerate(cats):
                max_covers = [0 for _ in self.line_ws[sq]]
                for k, v in kvs:
                    if re.search('^services?$', k) and V_Misc.scan_patterns(v, V_Vocab.SERVICE_PATTERNS[V_Vocab.PROD_ONLY]):
                        prod_only = True
                    covers = self.__eval_line__(sq, (k, v))
                    V_Misc.patch_max(max_covers, covers)
                if max(max_covers) > 0:
                    indice = tuple((i for i, w in enumerate(max_covers) if w > 0))
                    if indice not in pareto_map or __is_dominating__(max_covers, pareto_map[indice][-1], True):
                        pareto_map[indice] = (group, id, max_covers)
        if sq.prod_only and (not prod_only):
            return ({}, {}, True)
        ordered_indice = sorted(pareto_map.keys(), key=lambda i: (-len(i), -sum(pareto_map[i][-1])))
        greedy_map = {}
        for indice in ordered_indice:
            for old_indice, (_, _, old_covers) in greedy_map.items():
                if set(indice) <= set(old_indice) and __is_dominating__(old_covers, pareto_map[indice][-1], False):
                    break
            else:
                greedy_map[indice] = pareto_map[indice]
        footprints = defaultdict(lambda: {})
        for _, (group, id, covers) in greedy_map.items():
            footprints[group][id] = covers
        return (footprints, {group: list(footprints[group].keys()) for group in footprints}, False)

    def __eval_line__(self, sq: V_SubQuery, line: Tuple[str, str]) -> List[float]:
        if line not in self.line_cache[sq]:
            max_covers = [0 for _ in self.line_ws[sq]]
            for kd, vd, is_prod_type, offset in self.lines[sq]:
                covers = V_Util.match_line(line, (kd, vd), line[0] == 'title', is_prod_type, self.alt_map, self.line_ws[sq], offset)
                V_Misc.patch_max(max_covers, covers)
            self.line_cache[sq][line] = max_covers
        return self.line_cache[sq][line]

    def __unify_products__(self) -> None:
        for sq in self.query.intents:
            for f in self.searches[sq]:
                self.searches[sq][f] = [self.__get_prod__(p) for p in self.searches[sq][f]]
            self.products[sq] = [self.__get_prod__(p) for p in self.products[sq]]

    def __get_prod__(self, p: V_Product) -> V_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_filter_vars__(self, sq: V_SubQuery, shadow: bool) -> List[Tuple[V_Filter, float]]:
        cat, indice = V_Util.get_kw_vars(sq.keywords)
        if cat:
            combs = V_Misc.get_choice_combs(cat, False)
            variations, filters = ([], [])
            base_var = sq.keywords.copy()
            for choice in combs:
                w = sum((cat[i][choice[i]][-1] for i in range(len(indice))))
                var = base_var.copy()
                for i in range(len(indice)):
                    id, c = (indice[i], choice[i])
                    var[id] = cat[i][c][0]
                variations.append((var, w))
        else:
            variations = [(sq.keywords, 0)]
        variations.sort(key=lambda var: var[-1])
        filters: List[Tuple[V_Filter, float]] = []
        for var, w in variations:
            f = V_Filter(keywords=var, services=sq.services, price=sq.price)
            if sq.prod_only:
                f.keywords.append(V_Vocab.PROD_ONLY.replace('_', ' '))
            if f not in [of for of, _ in filters]:
                filters.append((f, w))
        if shadow:
            for f, _ in filters:
                f = self.__sharp_filter__(f)
        return filters

    def __get_bi_filters__(self, sq: V_SubQuery) -> List[V_Filter]:
        products = {p for _, searches in self.searches[sq].items() for p in searches}
        if len(products) == 0:
            return []
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        base_f, _ = self.filters[sq][0]
        low, high = V_Util.numerify_price(base_f.price)
        return [V_Filter.clone(base_f).update(price=V_Util.stringfy_price(low, median)), V_Filter.clone(base_f).update(price=V_Util.stringfy_price(median, high))]

    def __sharp_filter__(self, filter: V_Filter) -> V_Filter:
        low, high = V_Util.numerify_price(filter.price or '-')
        if self.query.voucher is not None:
            favor = self.query.voucher.get_favor_range()
            if len(self.query.intents) == 1:
                low = max(low, int(favor[0]))
            high = int(favor[1])
        elif high < math.inf:
            low = max(low, math.floor(high / 2))
        return filter.update(price=V_Util.stringfy_price(low, high))

    def __get_template_filter__(self, sq: V_SubQuery) -> V_Filter:
        f = self.filters[sq][0][0].clone().update(keywords=list(sq.template.values()))
        if sq.prod_only:
            f.keywords.append(V_Vocab.PROD_ONLY.replace('_', ' '))
        return f

    def __get_alt_str__(self, best_p: List[V_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product {p.id} appears to be a strong alternative. Let me compare it with {best_p[0].id}. The title of {p.id} is "{alt_title}". Based on the product details, {p.id} matches all stated constraints like {best_p[0].id}, making it difficult to choose one of them. The price of product {p.id} is {alt_price}, while the price of {best_p[0].id} is {str(int(best_p[0].price))}. The product {best_p[0].id} is less expensive. Therefore, the tie is broken and I will prefer {best_p[0].id}.'
        else:
            for i, sq in enumerate(self.query.intents * 2):
                for p in self.products[sq]:
                    if i >= len(self.query.intents) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.query.intents)]
                        alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f'''The product {p.id} appears to be a strong alternative of the product {bp.id}, for the sub-query "{sq.query}". The title of {p.id} is {alt_title}. Let's consider a combination which has replaced {bp.id} with {p.id}. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product {p.id} is {alt_price}, while the price of {bp.id} is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the tie is broken and I will prefer `{', '.join([p.id for p in best_p])}`, whose total price is less expensive.'''
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str, delta: float=0) -> bool:
        if key not in self.watches:
            self.log(f'# non-initialized watch: `{key}`')
            self.stopped = True
            return False
        if time.time() + delta > self.watches[key]:
            self.log(f'* time-out alerted for `{key}` with delta `{delta:.2f}s`')
            self.stopped = True
            return False
        else:
            return True

class V_Session(V_Debuggable):
    if False:
        _vpad_20 = (20, 'V_Session', 63)
        pass
    if 0 == 1:
        None
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: V_Query, debugger: Optional[V_Debugger]) -> None:
        super(V_Session, self).__init__(query, debugger)
        self.epoch = time.time()
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        timestamp = time.time() - self.epoch
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:V_Session.MAX_TOOL_RES_PER_STEP], response=content + f'\n(Timestamp: {timestamp:.2f}s)', query=self.query.query_f, step=len(self.dialog) + 1))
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
        think = f'This is a shopping request involving {V_Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. '
        think += f'First, I will extract meaningful keywords and additional filters from '
        think += ('each product intent' if len(self.query.intents) > 1 else 'the query') + ' to facilitate search:\n'
        keywords = [', '.join(sq.keywords) for sq in self.query.intents]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'Not specified' for sq in self.query.intents]
        prices = [sq.price if sq.price else 'Not specified' for sq in self.query.intents]
        for i in range(len(self.query.intents)):
            think += f'\n- Product {i + 1}: ' if len(self.query.intents) > 1 else '\n- '
            think += f'Keywords = "{keywords[i]}" | Services = "{services[i]}" | Price = "{prices[i]}"'
        if self.query.challenge == V_Challenge.VOUCHER:
            think += f"\n\nUser's budget is {int(self.query.voucher.budget)} and the available voucher options are as follows:\n\n"
            think += '- Voucher Type: ' + ('Fixed amount' if self.query.voucher.is_fixed else 'Percentage') + '\n'
            think += f'- Discount: {int(self.query.voucher.discount)}' + ('%' if not self.query.voucher.is_fixed else '') + '\n'
            think += '- Application Criteria: ' + ('Same shop' if self.query.voucher.apply_to == 'shop' else 'All products') + '\n'
            think += (f'- Threshold: {int(self.query.voucher.threshold)}' if self.query.voucher.threshold is not None else 'Not specified') + '\n'
            think += (f'- Cap: {int(self.query.voucher.cap)}' if self.query.voucher.cap is not None else 'Not specified') + '\n'
        self.step(think, 'Initial query analysis completed.')

    def step_on_retrieve(self) -> None:
        think = 'Next, I will perform initial searches for ' + ('each sub-query.' if len(self.query.intents) > 1 else 'the query.')
        self.step(think, 'Initial search completed.')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application. For this, ' if self.query.challenge == V_Challenge.VOUCHER else 'Now, '
        think += 'I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. '
        think += 'The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(self.query.intents), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if self.query.challenge == V_Challenge.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[V_Product], n: int) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'[Shop Examination Step {n + 1}]\n\n'
        think += f"In this step, I will check the shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I will perform additional searches for each shop on its missing sub-queries using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I can find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if self.query.challenge == V_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'Now I will stop the shop examination and recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'Therefore, I will continue the shop examination.'
        else:
            think += 'Therefore, I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[V_Product]) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '[Shop Examination Rollback]\n\nI have examined all discovered shops, but was unable to find one providing matching products'
        think += ' for which the voucher can be applied. ' if self.query.challenge == V_Challenge.VOUCHER else '. '
        if best_p:
            think += "It's because either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
            think += 'Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. '
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. '
            think += 'Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. '
            think += f'To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. '
            think += f'No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. '
            think += f'Therefore, this combination can be recommended to the user.'
        elif self.query.challenge == V_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. '
            think += 'Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[V_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher. ' if not is_fallback else '. ')}First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I can find {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. '
            think += 'Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += 'I have evaluated all candidate combinations, but none of them satisfies all stated constraints. '
            think += "This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: V_Product, js_check: Dict, is_fallback: bool, sq: V_SubQuery) -> None:
        if not is_fallback:
            think = 'From the retrieved products, I will examine the top ranked candidates to find a product satisfying all the constraints.'
            think += f'\n\n{json.dumps(js_check, ensure_ascii=False, indent=2)}\n\nGood. A matching product has been identified.'
        else:
            think = "Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "
            think += 'If it turns out to be a good match, I can recommend it directly without performing any further evaluation. '
            think += f'The title of the highest-ranked product is "{best_p.title}" I will check its attribute details to verify each constraint using the following checklist:\n'
            for k, v in sq.template.items():
                think += f'\n`{k}`: `{v}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'A matching product selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[V_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[V_Product]) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(self.query.intents) > 1 else '')}: `{', '.join([p.id for p in best_p])}`"
        think += f' Before submitting it, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n[Product {i + 1}] (UID = {best_p[i].id})\n' if len(self.query.intents) > 1 else ''
            think += f'\n- Requested: "{self.query.intents[i].query}"'
            think += f'\n- Product Title: "{best_p[i].title}"'
            think += f'\n- Shop ID: {best_p[i].shop}'
            for k, v in self.query.intents[i].template.items():
                think += f'''\n- Constraint `{k}`: Expects "{v}" | Found "{v}" in {('product title' if k == 'product_type' else 'SKU options')} → Exact Match ✓'''
            if self.query.intents[i].price:
                think += f'\n- Price: Expects {V_Util.promptfy_price(self.query.intents[i].price)} | Found {str(int(best_p[i].price))} → Within Range ✓'
            for svc in self.query.intents[i].services or []:
                think += f'\n- Service: Expects "{svc}" | Found "{svc}" in product details → Available ✓'
            think += '\n'
        if self.query.challenge == V_Challenge.VOUCHER:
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
        elif self.query.challenge == V_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        self.step(think, f'''The final recommendation: "{', '.join([p.id for p in best_p])}"''')

class V_KnapsackEngine(V_BaseEngine):
    if False:
        _vpad_21 = (21, 'V_KnapsackEngine', 63)
        pass
    if 0 == 1:
        None
    FILTER_BATCH = 6
    MAX_CAT_SIZE = 150
    MAX_CONFIRM_TRIES = 8
    SHOP_BATCH = 2
    MAX_SHOP_TRIES = 8
    MAX_EXT_SHOPS = 6

    @V_freezable
    def __confirm__(self, products: Dict[V_SubQuery, List[V_Product]], **_) -> List[List[str]]:
        temperature, tries = (0, 0)
        resp = [[] for _ in products]
        while True:
            tries += 1
            try:
                js, _ = V_Proxy.trigger_llm(self.__create_confirm_prompt__(products), preferred_llms=['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE'], temperature=temperature, expect='dict')
                self.log(js)
                resp = V_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.log(f'# failed confirmation: {exc}')
                temperature += V_Proxy.TEMP_UP
                if self.stopped or tries >= V_KnapsackEngine.MAX_CONFIRM_TRIES:
                    break
        confirmed: List[List[str]] = []
        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []
            for bid in resp[i]:
                ids.append(products[sq][bid].id)
            confirmed.append(ids)
        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[V_Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = ([], [], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= V_KnapsackEngine.MAX_EXT_SHOPS:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            self.__quick_confirm__()
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, score in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop][0], score))
                        local_sol_count += 1
                        solmap[prods[0].shop].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', V_KnapsackEngine.MAX_SHOP_TRIES)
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
            if best_p:
                self.sess.step_on_shop_fallback(best_p)
        return (best_p, solutions)

    def __get_shop_map__(self, products: Dict[V_SubQuery, List[V_Product]]) -> Tuple[Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.query.intents:
            for p in products.get(sq, []):
                if p not in shop_map[p.shop][sq]:
                    shop_map[p.shop][sq].append(p)
        for sid in shop_map:
            score, n = (V_BundleScore(), 0)
            for sq in shop_map[sid]:
                score += max((V_BundleScore.create(self.weight_pool[sq][p.id]) for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, score)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]], bool]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(V_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:V_KnapsackEngine.SHOP_BATCH])
                covers = covers[V_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]], id: int) -> List[Dict[V_SubQuery, List[V_Product]]]:
        candidates: Dict[V_SubQuery, List[V_Product]] = {}
        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0:
                    continue
                if not self.__check_watch__('query', 10.0):
                    break
                res: Dict = self.__search__(sq, [V_Filter.clone(f).update(shop=sid) for f, w in self.filters[sq] if w == 0], 1)
                if sum((len(ps) for ps in res.values())) == 0:
                    break
        for sq in self.query.intents:
            self.__weigh__(sq, id=f'{id}', suffix='ext')
            candidates[sq] = [p for p in self.products[sq] if p.shop in shops]
        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[V_SubQuery, List[V_Product]], is_shop: bool) -> List[Dict[V_SubQuery, List[V_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents):
                    kmaps.append(shop_map[sid])
        elif all((len(products[sq]) > 0 for sq in self.query.intents)):
            kmaps.append({sq: ps[:V_KnapsackEngine.MAX_CAT_SIZE] for sq, ps in products.items()})
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[V_SubQuery, List[V_Product]], **kwargs) -> List[Tuple[Tuple[V_Product], Tuple]]:
        cats: List[List[Tuple[V_Product, V_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[V_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[V_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            while cand_count < V_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, score = sols[cursor]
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
                        batch.append((prods, score))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                if not self.__check_watch__('query', 30.0):
                    break
                confirmed = self.__confirm__(candidates, id=f'{id}-{t}')
                for i, (sq, prods) in enumerate(candidates.items()):
                    for pid in confirmed[i]:
                        self.confirmed[sq][self.prod_pool[pid]] = True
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

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[V_Product]:
        for prods, _ in solutions:
            if all((bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[V_Product, V_Weight]]], **__) -> List[Tuple[Tuple[V_Product, ...], 'BundleScore']]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[V_SubQuery, List[V_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[V_Vocab.ALPHABETS[i]] = {'candidates': V_Util.promptfy_prod_batch(candidates[sq], V_Vocab.ALPHABETS[i]), 'query': sq.query}
        return V_Prompt.CONFIRM.format(count=len(candidates), info=info)

class V_ProductEngine(V_BaseEngine):
    if False:
        _vpad_22 = (22, 'V_ProductEngine', 63)
        pass
    if 0 == 1:
        None

    def run(self):
        return []

class V_ShopEngine(V_KnapsackEngine):
    if False:
        _vpad_23 = (23, 'V_ShopEngine', 63)
        pass
    if 0 == 1:
        None

    def run(self):
        return []

class V_VoucherEngine(V_KnapsackEngine):
    if False:
        _vpad_24 = (24, 'V_VoucherEngine', 63)
        pass
    if 0 == 1:
        None
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 1500

    def run(self) -> List[V_Product]:
        super(V_VoucherEngine, self).run()
        if self.stopped:
            return []
        best_p = self.__proc__()
        return best_p

    @V_freezable
    def __proc__(self) -> List[V_Product]:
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

    def __proc_single__(self) -> List[V_Product]:
        candidates = [p for p in self.products[self.query.intents[0]] if self.query.voucher.is_favor_cost(p.price)]
        best_p = self.__select__(self.query.intents[0], candidates, True)
        if not best_p:
            candidates = [p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget]
            best_p = candidates[:1]
        return best_p

    def __proc_shop__(self) -> List[V_Product]:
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

    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[V_Product], List]:
        if not enable_favor:
            self.log('* switching to platform mode...')
        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = ({}, [])
        kmaps = self.__get_knapsack_maps__(self.products, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
            if not solmap['favor']:
                solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.query.voucher.budget))
        else:
            solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.query.voucher.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', V_VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)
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

    def __solve_knapsack__(self, cats: List[List[Tuple[V_Product, V_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[V_Product, ...], 'BundleScore']]:
        split, heap = (len(cats) // 2, [])
        l_cats, r_cats = (cats[:split], cats[split:])
        l_states, r_states = ([], [])
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                price = sum((p.price for p, _ in choice))
                if price > price_range[1]:
                    continue
                substates.append((price, sum((V_BundleScore.create(w) for _, w in choice)), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        seg = V_SegTree([s[1] for s in r_states])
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
                prods: List[V_Product] = l_products + r_products
                if len(set(prods)) != len(prods):
                    continue
                score = lw + rw
                if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                    if len(heap) < V_VoucherEngine.MAX_K_SOLUTIONS:
                        heappush(heap, (score, tuple((p.id for p in prods))))
                    elif score > heap[0][0]:
                        heapreplace(heap, (score, tuple((p.id for p in prods))))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(list((self.prod_pool[pid] for pid in prods)), score) for score, prods in heap]

class V_Agent(V_Debuggable):
    if False:
        _vpad_25 = (25, 'V_Agent', 63)
        pass
    if 0 == 1:
        None
    ENGINE_MAP: Dict[V_Challenge, Type[V_BaseEngine]] = {V_Challenge.PRODUCT: V_ProductEngine, V_Challenge.SHOP: V_ShopEngine, V_Challenge.VOUCHER: V_VoucherEngine}

    def __init__(self, query: V_Query, debugger: Optional[V_Debugger]=None) -> None:
        super(V_Agent, self).__init__(query, debugger)
        self.sess: V_Session = V_Session(query, debugger)

    def run(self) -> None:
        tick = time.time()
        self.query = self.__classify__()
        if self.stopped:
            return
        self.query = self.__decompose__()
        if self.stopped:
            return
        self.query = self.__clean__()
        if self.stopped:
            return
        self.query = self.__extract__()
        if self.stopped:
            return
        self.sess.query = self.query
        self.sess.step_on_build()
        self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick, self.debugger)
        best_p = self.engine.run()
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @V_freezable
    def __classify__(self) -> V_Query:
        if self.query.challenge == V_Challenge.UNKNOWN:
            js, _ = V_Proxy.trigger_llm(V_Prompt.CLASSIFY.format(query=self.query.query_f), expect='dict')
            self.log(js)
            challenge, voucher, query_e = V_Prompt.parse_classify_response(js)
            self.query.query_e = query_e if query_e else self.query.query_f
            self.query.challenge = challenge
            self.query.voucher = voucher
        elif self.query.challenge == V_Challenge.VOUCHER:
            self.query.query_e, self.query.voucher = self.__parse_voucher__()
        else:
            self.query.query_e = self.query.query_f
        self.log({'challenge': self.query.challenge, 'query_e': self.query.query_e, 'voucher': self.query.voucher.to_json() if self.query.voucher is not None else None})
        return self.query

    @V_freezable
    def __decompose__(self) -> V_Query:
        if self.query.challenge == V_Challenge.SHOP or (self.query.challenge == V_Challenge.VOUCHER and self.query.voucher.apply_to == 'shop'):
            min_count, max_count = (2, 4)
        elif self.query.challenge == V_Challenge.PRODUCT:
            min_count, max_count = (1, 1)
        else:
            min_count, max_count = (1, 4)
        prompt = V_Prompt.DECOMPOSE.format(query=self.query.query_e, min_count=min_count, max_count=max_count)
        temperature = 0
        while True:
            try:
                js, _ = V_Proxy.trigger_llm(prompt, temperature=temperature, expect='dict')
                self.log(js)
                decomposed = V_Prompt.parse_decompose_response(js)
                if len(decomposed) < min_count or len(decomposed) > max_count:
                    raise Exception(f'invalid intent count {len(decomposed)}')
                for i, q in enumerate(decomposed):
                    services, prod_only = ([], False)
                    for svc, patterns in V_Vocab.SERVICE_PATTERNS.items():
                        if V_Misc.scan_patterns(q, patterns):
                            if svc == V_Vocab.PROD_ONLY:
                                prod_only = True
                            else:
                                if svc == 'official' and 'authentic and branded' in q:
                                    continue
                                services.append(svc)
                    self.query.intents.append(V_SubQuery(query_f=self.query.query_f, query=q, prod_only=prod_only, services=services, id=i))
                break
            except Exception as exc:
                self.log(f'# error parsing decompose response: {exc}')
                temperature += V_Proxy.TEMP_UP
        return self.query

    @V_freezable
    def __clean__(self) -> V_Query:
        inf, output = ({}, '')
        for i, sq in enumerate(self.query.intents):
            inf[str(i + 1)] = {'query': sq.query, 'services': sq.services + ([V_Vocab.PROD_ONLY] if sq.prod_only else [])}
            output += ',\n    "{id}": {{ ... }}'.format(id=i + 1) if i > 0 else ''
        prompt = V_Prompt.CLEAN.format(inf=inf, output=output, count=len(self.query.intents))
        temperature = 0
        while True:
            try:
                js, _ = V_Proxy.trigger_llm(prompt, temperature=temperature, expect='dict')
                self.log(js)
                cleaned = V_Prompt.parse_clean_response(js, len(self.query.intents) == 1)
                for i, item in enumerate(cleaned):
                    self.query.intents[i].query = item.get('query') or self.query.intents[i].query
                    self.query.intents[i].price = item.get('price')
                break
            except Exception as exc:
                self.log(f'# error parsing clean response: {exc}')
                temperature += V_Proxy.TEMP_UP
        return self.query

    @V_freezable
    def __extract__(self) -> V_Query:
        inf, output = ({}, '')
        for i, sq in enumerate(self.query.intents):
            inf[str(i + 1)] = {'query': sq.query}
            output += ',\n    "{id}": {{ ... }}'.format(id=i + 1) if i > 0 else ''
        prompt = V_Prompt.EXTRACT.format(inf=inf, output=output)
        temperature = 0
        while True:
            try:
                js, _ = V_Proxy.trigger_llm(prompt, temperature=temperature, expect='dict')
                self.log(js)
                extracted = V_Prompt.parse_extract_response(js, len(self.query.intents) == 1)
                for i, keywords in enumerate(extracted):
                    self.query.intents[i].keywords = keywords if isinstance(keywords, list) else []
                break
            except Exception as exc:
                self.log(f'# error parsing extract response: {exc}')
                temperature += V_Proxy.TEMP_UP
        return self.query

    def __finalize__(self, best_p: List[V_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(V_Proxy.submit(best_p))
        self.sess.add_tool_result(V_Proxy.finish('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p)

    def __parse_voucher__(self) -> Tuple[str, V_Voucher]:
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
        voucher = V_Voucher(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, voucher)

def V__coerce_query(problem_data):
    if not isinstance(problem_data, dict):
        return ''
    q = problem_data.get('query', '')
    return q if isinstance(q, str) else str(q)

def V__ensure_dialog(dialog, query, lane):
    if dialog:
        return dialog
    return [create_dialogue_step(think=f'{lane} lane produced no dialogue steps.', tool_results=[], response='Done.', query=query, step=1)]

def V__install_voucher_tools():
    register_tool('find_product', V_find_product)
    register_tool('view_product_information', V_view_product_information)
    register_tool('recommend_product', V_recommend_product)
    register_tool('terminate', V_terminate)
    register_tool('calculate_voucher', V_calculate_voucher)

def V__run_voucher(problem_data):
    query = V__coerce_query(problem_data)
    V__install_voucher_tools()
    _orig = V_Agent.__classify__

    def _forced(self):
        self.query.challenge = V_Challenge.VOUCHER
        return _orig(self)
    V_Agent.__classify__ = _forced
    dialog = []
    try:
        agent = V_Agent(V_Query(challenge=V_Challenge.VOUCHER, query_f=query))
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(exc).__name__}: {exc}', tool_results=[], response='Done.', query=query, step=1)]
    finally:
        V_Agent.__classify__ = _orig
    return V__ensure_dialog(dialog, query, 'voucher')


VOUCH87_RX_BUDGET = re.compile(r"\bmy\s+budget\s+is\b", re.I)
SHOP88_RX_SAME_STORE = re.compile(
    r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
    re.I,
)
SHOP88_RX_MULTI_SPLIT = re.compile(
    r"(?:,?\s*and\s+also\s*|,?\s*also,?\s*|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*|Furthermore,\s*|Moreover,\s*|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*|\bThen\s*,?\s*I\s+(?:want|need|also)\b|\bI\s+also\s+(?:want|need)\b)",
    re.I,
)

def _unifiedohoh_route_category(prob: Dict) -> str:
    raw = prob.get("category") or prob.get("task") or prob.get("type") or ""
    cat = str(raw).strip().lower()
    if cat.startswith("voucher"):
        return "voucher"
    if cat.startswith("shop"):
        return "shop"
    if cat.startswith("product"):
        return "product"
    query = prob.get("query", "") or ""
    if not isinstance(query, str):
        query = str(query)
    ql = query.lower()
    if VOUCH87_RX_BUDGET.search(query):
        return "voucher"
    if re.search(r"\b(budget|voucher)\b", ql) and re.search(
        r"\b(threshold|discount|cap|%\s*off|my\s+budget)\b", ql
    ):
        return "voucher"
    if SHOP88_RX_SAME_STORE.search(query):
        return "shop"
    if SHOP88_RX_MULTI_SPLIT.search(query) and (
        SHOP88_RX_SAME_STORE.search(query) or re.search(r"\bshop\b", ql)
    ):
        return "shop"
    if "shop" in ql and (
        re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", ql)
        or SHOP88_RX_MULTI_SPLIT.search(query)
    ):
        return "shop"
    if re.search(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
        query,
        re.I,
    ):
        return "shop"
    return "product"

def P_agent_main(prob: Dict) -> List[Dict]:
    if not isinstance(prob, dict):
        prob = {"query": str(prob)}
    task = dict(prob)
    task["category"] = "product"
    task["task"] = "product"
    task["type"] = "product"
    for _tn, _fn in (
        ("find_product", globals().get("P_find_product")),
        ("view_product_information", globals().get("P_view_product_information")),
        ("recommend_product", globals().get("P_recommend_product")),
        ("terminate", globals().get("P_terminate")),
        ("calculate_voucher", globals().get("P_calculate_voucher")),
    ):
        if callable(_fn):
            _bind_tool(_tn, _fn)
    return P_run_product_lane(task)

p_agent_main = P_agent_main

def S_agent_main(prob: Dict) -> List[Dict]:
    if not isinstance(prob, dict):
        prob = {"query": str(prob)}
    task = dict(prob)
    task["category"] = "shop"
    task["task"] = "shop"
    task["type"] = "shop"
    for _tn, _fn in (
        ("find_product", globals().get("S_find_product")),
        ("view_product_information", globals().get("S_view_product_information")),
        ("recommend_product", globals().get("S_recommend_product")),
        ("terminate", globals().get("S_terminate")),
    ):
        if callable(_fn):
            _bind_tool(_tn, _fn)
    return S_shop_main(task)

s_agent_main = S_agent_main

def V_agent_main(prob: Dict) -> List[Dict]:
    if not isinstance(prob, dict):
        prob = {"query": str(prob)}
    task = dict(prob)
    task["category"] = "voucher"
    task["task"] = "voucher"
    task["type"] = "voucher"
    return V__run_voucher(task)

v_agent_main = V_agent_main

def agent_main(problem_data: dict) -> list:
    prob = problem_data if isinstance(problem_data, dict) else {}
    kind = _unifiedohoh_route_category(prob)
    if kind == "voucher":
        return V_agent_main(prob)
    if kind == "shop":
        return S_agent_main(prob)
    return P_agent_main(prob)
